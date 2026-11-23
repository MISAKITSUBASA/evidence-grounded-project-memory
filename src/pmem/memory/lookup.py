"""Guardrail (i) at answer time: deterministic lookup over git and PR/issue metadata (PROJECT_GUIDE.md §5 stage 4).

Attribution questions (who authored / merged / approved / deleted) and PR/issue status questions are answered
from the event stream itself, not from LLM-extracted records. The lookup returns plain fact lines with the
event ids they come from; the answering model only phrases them (same prompt as every other configuration).

Time isolation: the lookup only holds events it has ingested (the eval loop feeds events in seq order up to
the checkpoint) and additionally drops every event with ``ts > as_of``. Commit ``ts`` is the merge time on
main (see events/normalize.py), so "latest commit touching X" means latest on main as of the checkpoint.

Scope: PR state / author / merger / approvers, issue state, latest commit author for a path, and the author of
the commit that deleted a path. File existence ("does X exist") is *not* answered here; that stays with memory.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Callable

from pmem.events.schema import Event

PR_STATE = {"pr_opened": "open", "pr_merged": "merged", "pr_closed": "closed without merging"}
ISSUE_STATE = {"issue_opened": "open", "issue_closed": "closed", "issue_reopened": "open"}

PR_RE = re.compile(r"\bPR\s*#(\d+)|\bpull request\s*#(\d+)", re.I)
ISSUE_RE = re.compile(r"\bissue\s*#(\d+)", re.I)
PATH_RE = re.compile(r"`([^`\s]+)`")
DELETE_RE = re.compile(r"\bdelet|\bremov", re.I)
WHO_RE = re.compile(r"\bwho\b|\bauthor|\bmerged by\b|\bapprov", re.I)


class MetadataLookup:
    def __init__(self, name_status: Callable[[str], list[tuple[str, str]]] | None = None):
        """``name_status(sha)`` -> [(A|M|D, path)] from git; without it, deletions cannot be identified."""
        self.name_status = name_status
        self.prs: dict[str, list[Event]] = defaultdict(list)
        self.issues: dict[str, list[Event]] = defaultdict(list)
        self.commits: list[Event] = []
        self._ns: dict[str, list[tuple[str, str]]] = {}

    def ingest(self, e: Event) -> None:
        if e.kind in PR_STATE or e.kind == "pr_review":
            self.prs[e.source_id].append(e)
        elif e.kind in ISSUE_STATE:
            self.issues[e.source_id].append(e)
        elif e.kind == "commit":
            self.commits.append(e)

    def _changes(self, e: Event) -> list[tuple[str, str]]:
        if self.name_status is None:
            return [("M", f) for f in (e.files or [])]
        if e.source_id not in self._ns:
            self._ns[e.source_id] = self.name_status(e.source_id)
        return self._ns[e.source_id]

    # ------------------------------------------------------------------ facts
    def pr_facts(self, n: str, as_of: str) -> list[tuple[str, list[str]]]:
        evs = [e for e in self.prs.get(n, []) if e.ts <= as_of]
        if not evs:
            return []
        out = []
        state_evs = [e for e in evs if e.kind in PR_STATE]
        if state_evs:
            last = state_evs[-1]
            out.append((f"PR #{n} status as of {as_of}: {PR_STATE[last.kind]} (since {last.ts})", [last.event_id]))
        opened = next((e for e in evs if e.kind == "pr_opened"), None)
        if opened:
            out.append((f"PR #{n} was opened by {opened.actor} at {opened.ts}", [opened.event_id]))
        merged = next((e for e in evs if e.kind == "pr_merged"), None)
        if merged:
            out.append((f"PR #{n} was merged by {merged.actor} at {merged.ts}", [merged.event_id]))
        appr = [e for e in evs if e.kind == "pr_review" and (e.title or "").upper() == "[APPROVED]"]
        if appr:
            out.append((f"PR #{n} was approved by {', '.join(dict.fromkeys(e.actor for e in appr))}",
                        [e.event_id for e in appr]))
        return out

    def issue_facts(self, n: str, as_of: str) -> list[tuple[str, list[str]]]:
        evs = [e for e in self.issues.get(n, []) if e.ts <= as_of]
        if not evs:
            return []
        last = evs[-1]
        out = [(f"Issue #{n} status as of {as_of}: {ISSUE_STATE[last.kind]} (since {last.ts}, by {last.actor})",
                [last.event_id])]
        opened = next((e for e in evs if e.kind == "issue_opened"), None)
        if opened:
            out.append((f"Issue #{n} was opened by {opened.actor} at {opened.ts}", [opened.event_id]))
        return out

    def path_facts(self, path: str, as_of: str, *, deletion: bool) -> list[tuple[str, list[str]]]:
        hist = [(e, st) for e in self.commits if e.ts <= as_of for st, p in self._changes(e) if p == path]
        if not hist:
            return []
        e, _ = hist[-1]
        pr = f", part of {e.parent_id.replace('pr:', 'PR #')}" if e.parent_id else ""
        out = [(f"Most recent commit on main changing `{path}` as of {as_of}: {e.source_id[:10]} authored by "
                f"{e.actor} at {e.ts}{pr}", [e.event_id])]
        if deletion:
            dels = [d for d, st in hist if st == "D"]
            if dels:
                d = dels[-1]
                out.append((f"`{path}` was deleted from main by commit {d.source_id[:10]} authored by {d.actor} "
                            f"at {d.ts}", [d.event_id]))
        return out

    def facts_for(self, question: str, as_of: str) -> list[tuple[str, list[str]]]:
        """Fact lines relevant to ``question`` using only events with ts <= as_of. Empty if out of scope."""
        out: list[tuple[str, list[str]]] = []
        for m in PR_RE.finditer(question):
            out += self.pr_facts(m.group(1) or m.group(2), as_of)
        for m in ISSUE_RE.finditer(question):
            out += self.issue_facts(m.group(1), as_of)
        if WHO_RE.search(question):  # path facts only for attribution questions (no file-existence answers)
            for m in PATH_RE.finditer(question):
                out += self.path_facts(m.group(1), as_of, deletion=bool(DELETE_RE.search(question)))
        return out

    def render(self, question: str, as_of: str) -> tuple[str, list[str]]:
        facts = self.facts_for(question, as_of)
        if not facts:
            return "", []
        lines = ["Deterministic lookup (git and PR/issue metadata). Each line starts with [events: ...], the "
                 "event_ids to cite for it:"]
        lines += [f"- [events: {', '.join(ids)}] {t}" for t, ids in facts]
        return "\n".join(lines), list(dict.fromkeys(i for _, ids in facts for i in ids))
