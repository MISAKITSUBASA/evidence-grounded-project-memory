"""Deterministic factual questions from git + API metadata (PROJECT_GUIDE.md §5 stage 2).

Every answer is computed only from events with seq <= the checkpoint's seq, taken from the same event
stream the memory systems ingest, so every question is answerable in principle and nothing leaks.

Templates
  pr_status      workflow     PR #N: open / merged / closed without merging
  issue_status   workflow     issue #N: open / closed
  pr_merger      attribution  who merged PR #N (the merger, not the author)
  last_author    attribution  author of the latest commit on main touching <path> (author, not committer)
  file_exists    impl_status  does <path> exist on main (only files added/deleted inside the stream)
  file_deleter   attribution  author of the commit that deleted <path>

``previous_answers`` lists earlier answers inside the stream with the time they stopped being true;
``answer_changed`` is true iff that list is non-empty.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from pmem.events.schema import Event

from .questions import PreviousAnswer, Question

PR_STATE = {"pr_opened": "open", "pr_merged": "merged", "pr_closed": "closed without merging"}
ISSUE_STATE = {"issue_opened": "open", "issue_closed": "closed", "issue_reopened": "open"}
PER_TEMPLATE_CAP = {"pr_status": 12, "issue_status": 8, "pr_merger": 6, "last_author": 8, "file_exists": 8,
                    "file_deleter": 4}


@dataclass
class Checkpoint:
    as_of: str
    seq: int


def _timeline(steps: list[tuple[str, str, str]]) -> tuple[str, list[PreviousAnswer], list[str]] | None:
    """steps: [(ts, value, event_id)] in order -> (current value, previous answers, evidence ids)."""
    if not steps:
        return None
    prev: list[PreviousAnswer] = []
    cur, cur_ev = steps[0][1], [steps[0][2]]
    for ts, val, eid in steps[1:]:
        if val != cur:
            prev.append(PreviousAnswer(value=cur, valid_until=ts))
            cur, cur_ev = val, [eid]
        else:
            cur_ev.append(eid)
    return cur, prev, cur_ev


def _accept_actor(actor: str) -> list[str]:
    # commit actors without a GitHub login look like "Name <hash>"; accept the bare name too
    if " <" in actor and actor.endswith(">"):
        return [actor.split(" <")[0]]
    return []


def generate(
    repo_id: str,
    events: list[Event],
    checkpoints: list[Checkpoint],
    name_status: Callable[[str], list[tuple[str, str]]] | None = None,
    max_per_checkpoint: int = 40,
    template_caps: dict[str, int] | None = None,
) -> list[Question]:
    """``events`` must be the ingest stream in seq order. ``name_status(sha)`` -> [(A|M|D, path)]."""
    out: list[Question] = []
    ns_cache: dict[str, list[tuple[str, str]]] = {}

    def ns(e: Event) -> list[tuple[str, str]]:
        if name_status is None:
            return [("M", f) for f in (e.files or [])]
        if e.source_id not in ns_cache:
            ns_cache[e.source_id] = name_status(e.source_id)
        return ns_cache[e.source_id]

    for ci, cp in enumerate(checkpoints, 1):
        seen = [e for e in events if e.seq <= cp.seq and e.ts <= cp.as_of]
        cands: list[tuple[str, str, Question]] = []

        def add(template, key, category, question, tl, accept=()):
            if tl is None:
                return
            ans, prev, ev = tl
            cands.append((template, key, Question(
                qid="", checkpoint=cp.as_of, checkpoint_seq=cp.seq, category=category, question=question,
                answer=ans, acceptable=list(accept), previous_answers=prev, answer_changed=bool(prev),
                evidence_event_ids=ev, label_source="auto_git", annotator="auto", template=template,
            )))

        prs: dict[str, list[Event]] = defaultdict(list)
        issues: dict[str, list[Event]] = defaultdict(list)
        for e in seen:
            if e.kind in PR_STATE:
                prs[e.source_id].append(e)
            elif e.kind in ISSUE_STATE:
                issues[e.source_id].append(e)

        for n, evs in prs.items():
            title = next((e.title for e in evs if e.title), "")
            add("pr_status", n, "workflow",
                f"As of {cp.as_of}, is PR #{n} (\"{title}\") open, merged, or closed without merging?",
                _timeline([(e.ts, PR_STATE[e.kind], e.event_id) for e in evs]))
            m = next((e for e in evs if e.kind == "pr_merged"), None)
            if m:
                add("pr_merger", n, "attribution", f"Who merged PR #{n} (\"{title}\")? (the merger, not the author)",
                    (m.actor, [], [m.event_id]))
        for n, evs in issues.items():
            title = next((e.title for e in evs if e.title), "")
            add("issue_status", n, "workflow", f"As of {cp.as_of}, is issue #{n} (\"{title}\") open or closed?",
                _timeline([(e.ts, ISSUE_STATE[e.kind], e.event_id) for e in evs]))

        commits = [e for e in seen if e.kind == "commit"]
        touched: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)  # path -> [(ts, status, actor, eid)]
        for e in commits:
            for st, path in ns(e):
                touched[path].append((e.ts, st, e.actor, e.event_id))
        for path, hist in touched.items():
            last = hist[-1]
            add("last_author", path, "attribution",
                f"As of {cp.as_of}, who authored the most recent commit on main that changed `{path}`? "
                f"(the commit author, not the committer or PR merger)",
                _timeline([(ts, actor, eid) for ts, _, actor, eid in hist]), _accept_actor(last[2]))
            if any(st in "AD" for _, st, _, _ in hist):
                add("file_exists", path, "impl_status", f"As of {cp.as_of}, does `{path}` exist on the main branch?",
                    _timeline([(ts, "no" if st == "D" else "yes", eid) for ts, st, _, eid in hist]))
            dels = [h for h in hist if h[1] == "D"]
            if dels and last[1] == "D":
                d = dels[-1]
                add("file_deleter", path, "attribution",
                    f"Who authored the commit that deleted `{path}` from main? (the commit author)",
                    (d[2], [], [d[3]]), _accept_actor(d[2]))

        # selection: changed answers first, then per-template caps, deterministic order
        cands.sort(key=lambda t: (not t[2].answer_changed, t[0], t[1]))
        per: dict[str, int] = defaultdict(int)
        chosen = []
        for template, key, q in cands:
            caps = template_caps or PER_TEMPLATE_CAP
            if per[template] >= caps.get(template, 5) or len(chosen) >= max_per_checkpoint:
                continue
            per[template] += 1
            chosen.append(q)
        for i, q in enumerate(chosen, 1):
            q.qid = f"{repo_id}-auto-c{ci}-{i:03d}"
        out += chosen
    return out


def git_name_status(git_dir: Path) -> Callable[[str], list[tuple[str, str]]]:
    from pmem.events.git_fetch import name_status

    return lambda sha: name_status(git_dir, sha)
