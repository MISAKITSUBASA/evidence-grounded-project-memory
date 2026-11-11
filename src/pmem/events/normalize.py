"""Raw API pages + local git -> Event rows (PROJECT_GUIDE.md §4.1, §5 1c).

Timestamp rules
  * commits: only the first-parent chain of the default branch. A commit that is the merge commit of a
    PR gets the PR's ``merged_at``; any other first-parent commit gets its committer date (the time it
    was written onto the branch). The author date is never used.
  * PRs: pr_opened (created_at), pr_merged (merged_at, carries the diff), pr_closed (closed_at, unmerged).
  * comments / reviews: created_at / submitted_at. Edited comments keep only the final text, edited=True.
  * ties are broken by event_id (see store.sort_key).

Authority: 4 commit on default branch, 3 pr_merged, 2 maintainer comment/review, 1 everything else.
Bot comments/reviews are dropped; bot commits are kept with actor_role=BOT.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .git_fetch import GitCommit, changed_files, commit_diff, first_parent_commits
from .github_fetch import RawCache
from .schema import MAINTAINER_ROLES, Event

MAX_LINES_PER_FILE = 200
MAX_LINES_PER_EVENT = 800
TRUNC = "[truncated]"
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([^@]+)@users\.noreply\.github\.com$", re.IGNORECASE)


def utc(ts: str) -> str:
    """Any ISO 8601 timestamp -> 'YYYY-MM-DDTHH:MM:SSZ' in UTC."""
    d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_bot(user: dict | None, extra: Iterable[str] = ()) -> bool:
    if not user:
        return False
    login = user.get("login") or ""
    return user.get("type") == "Bot" or login.endswith("[bot]") or login in set(extra)


def comment_authority(role: str | None) -> int:
    return 2 if role in MAINTAINER_ROLES else 1


def truncate_diff(diff: str, per_file: int = MAX_LINES_PER_FILE, per_event: int = MAX_LINES_PER_EVENT) -> str:
    """Keep at most ``per_file`` lines of each file's patch and ``per_event`` lines overall."""
    if not diff:
        return diff
    files: list[list[str]] = []
    for line in diff.splitlines():
        if line.startswith("diff --git ") or not files:
            files.append([])
        files[-1].append(line)
    out: list[str] = []
    for chunk in files:
        kept = chunk[:per_file]
        if len(chunk) > per_file:
            kept.append(f"{TRUNC} ({len(chunk) - per_file} more lines in this file)")
        if len(out) + len(kept) > per_event:
            room = per_event - len(out)
            out.extend(kept[: max(room, 0)])
            out.append(f"{TRUNC} (event diff limit {per_event} lines reached)")
            return "\n".join(out)
        out.extend(kept)
    return "\n".join(out)


def commit_actor(c: GitCommit) -> str:
    m = NOREPLY_RE.match(c.author_email or "")
    if m:
        return m.group(1)
    h = hashlib.sha1((c.author_email or "").lower().encode()).hexdigest()[:10]
    return f"{c.author_name} <{h}>"


def commit_is_bot(c: GitCommit) -> bool:
    return "[bot]" in c.author_name or "[bot]" in c.author_email


@dataclass
class NormalizeInput:
    repo: str
    raw_dir: Path  # data/raw/<owner>__<name>
    branch: str
    since: str  # keep events with ts >= since
    until: str | None = None  # and ts <= until (fetch time)
    bot_logins: list[str] = field(default_factory=list)
    with_diffs: bool = True


def _num_from_url(url: str) -> int:
    return int(url.rstrip("/").rsplit("/", 1)[-1])


def normalize(inp: NormalizeInput) -> tuple[list[Event], dict]:
    cache = RawCache(inp.raw_dir / "api")
    git_dir = inp.raw_dir / "git"
    repo = inp.repo
    events: list[Event] = []
    dropped = Counter()

    # ---- PRs
    pulls: dict[int, dict] = {}
    for page in cache.pages("pulls"):
        for p in page:
            pulls.setdefault(p["number"], p)
    issues: dict[int, dict] = {}
    pr_numbers = set(pulls)
    for page in cache.pages("issues"):
        for it in page:
            if "pull_request" in it:
                pr_numbers.add(it["number"])
            else:
                issues.setdefault(it["number"], it)

    merge_sha_to_pr = {p["merge_commit_sha"]: n for n, p in pulls.items() if p.get("merged_at") and p.get("merge_commit_sha")}

    # ---- commits (first-parent only)
    commits = first_parent_commits(git_dir, inp.branch, since=None) if (git_dir / ".git").exists() else []
    commit_by_sha = {c.sha: c for c in commits}
    for c in commits:
        pr = merge_sha_to_pr.get(c.sha)
        ts = utc(pulls[pr]["merged_at"]) if pr is not None else utc(c.committer_date)
        if ts < inp.since or (inp.until and ts > inp.until):
            continue
        bot = commit_is_bot(c)
        lines = c.message.splitlines()
        events.append(
            Event(
                event_id=f"commit:{c.sha[:12]}", repo=repo, ts=ts, kind="commit", source_id=c.sha,
                actor=commit_actor(c), actor_role="BOT" if bot else None, authority=4,
                title=lines[0] if lines else "", body="\n".join(lines[1:]).strip() or None,
                diff=truncate_diff(commit_diff(git_dir, c.sha)) if inp.with_diffs else None,
                files=changed_files(git_dir, c.sha) if inp.with_diffs else None,
                parent_id=f"pr:{pr}" if pr is not None else None,
            )
        )

    for n, p in pulls.items():
        user = p.get("user") or {}
        bot = is_bot(user, inp.bot_logins)
        role = "BOT" if bot else p.get("author_association")
        login = user.get("login") or "ghost"
        if bot:
            # Bot PRs (dependency bumps, pre-commit autoupdate): keep only the merge, which changes the code.
            dropped["bot_pr_opened_closed"] += 1
        else:
            events.append(
                Event(
                    event_id=f"pr:{n}:opened", repo=repo, ts=utc(p["created_at"]), kind="pr_opened", source_id=str(n),
                    actor=login, actor_role=role, authority=1, title=p.get("title"), body=p.get("body"),
                )
            )
        if p.get("merged_at"):
            sha = p.get("merge_commit_sha")
            on_branch = sha in commit_by_sha
            merger = (p.get("merged_by") or {}).get("login")
            events.append(
                Event(
                    event_id=f"pr:{n}:merged", repo=repo, ts=utc(p["merged_at"]), kind="pr_merged", source_id=str(n),
                    actor=merger or login, actor_role="BOT" if bot else None, authority=3, title=p.get("title"), body=p.get("body"),
                    diff=truncate_diff(commit_diff(git_dir, sha)) if (inp.with_diffs and on_branch) else None,
                    files=changed_files(git_dir, sha) if (inp.with_diffs and on_branch) else None,
                )
            )
        elif p.get("closed_at") and not bot:
            events.append(
                Event(
                    event_id=f"pr:{n}:closed", repo=repo, ts=utc(p["closed_at"]), kind="pr_closed", source_id=str(n),
                    actor=login, actor_role=role, authority=1, title=p.get("title"),
                )
            )

    # ---- issues + close/reopen from timelines
    for n, it in issues.items():
        user = it.get("user") or {}
        if is_bot(user, inp.bot_logins):
            dropped["bot_issue"] += 1
            continue
        events.append(
            Event(
                event_id=f"issue:{n}:opened", repo=repo, ts=utc(it["created_at"]), kind="issue_opened",
                source_id=str(n), actor=user.get("login") or "ghost", actor_role=it.get("author_association"),
                authority=1, title=it.get("title"), body=it.get("body"),
            )
        )
        tl_key = f"timeline/{n}"
        if cache.complete(tl_key):
            for page in cache.pages(tl_key):
                for ev in page:
                    if ev.get("event") in ("closed", "reopened"):
                        kind = "issue_closed" if ev["event"] == "closed" else "issue_reopened"
                        actor = (ev.get("actor") or {}).get("login") or "ghost"
                        events.append(
                            Event(
                                event_id=f"issue:{n}:{ev['event']}:{ev['id']}", repo=repo, ts=utc(ev["created_at"]),
                                kind=kind, source_id=str(n), actor=actor,
                                actor_role="BOT" if is_bot(ev.get("actor"), inp.bot_logins) else None,
                                authority=1, title=it.get("title"), parent_id=f"issue:{n}",
                            )
                        )
        elif it.get("closed_at"):
            events.append(
                Event(
                    event_id=f"issue:{n}:closed:final", repo=repo, ts=utc(it["closed_at"]), kind="issue_closed",
                    source_id=str(n), actor=((it.get("closed_by") or {}).get("login") or "ghost"),
                    authority=1, title=it.get("title"), parent_id=f"issue:{n}",
                )
            )

    # ---- conversation comments on issues and PRs
    seen = set()
    for page in cache.pages("issue_comments"):
        for c in page:
            if c["id"] in seen:
                continue
            seen.add(c["id"])
            if is_bot(c.get("user"), inp.bot_logins):
                dropped["bot_comment"] += 1
                continue
            n = _num_from_url(c["issue_url"])
            parent = f"pr:{n}" if n in pr_numbers else f"issue:{n}"
            role = c.get("author_association")
            events.append(
                Event(
                    event_id=f"{parent}:comment:{c['id']}", repo=repo, ts=utc(c["created_at"]), kind="comment",
                    source_id=str(n), actor=(c.get("user") or {}).get("login") or "ghost", actor_role=role,
                    authority=comment_authority(role), body=c.get("body"), parent_id=parent,
                    edited=c.get("updated_at") not in (None, c.get("created_at")),
                )
            )

    # ---- inline review comments
    seen = set()
    for page in cache.pages("pull_comments"):
        for c in page:
            if c["id"] in seen:
                continue
            seen.add(c["id"])
            if is_bot(c.get("user"), inp.bot_logins):
                dropped["bot_review_comment"] += 1
                continue
            n = _num_from_url(c["pull_request_url"])
            role = c.get("author_association")
            events.append(
                Event(
                    event_id=f"pr:{n}:review_comment:{c['id']}", repo=repo, ts=utc(c["created_at"]), kind="comment",
                    source_id=str(n), actor=(c.get("user") or {}).get("login") or "ghost", actor_role=role,
                    authority=comment_authority(role), body=c.get("body"), files=[c["path"]] if c.get("path") else None,
                    parent_id=f"pr:{n}", edited=c.get("updated_at") not in (None, c.get("created_at")),
                )
            )

    # ---- reviews (state + summary body). Empty COMMENTED reviews are just containers for inline comments.
    for n in sorted(pr_numbers):
        key = f"reviews/{n}"
        if not cache.complete(key):
            continue
        for page in cache.pages(key):
            for r in page:
                if not r.get("submitted_at") or is_bot(r.get("user"), inp.bot_logins):
                    continue
                body = (r.get("body") or "").strip()
                if r.get("state") == "COMMENTED" and not body:
                    continue
                role = r.get("author_association")
                events.append(
                    Event(
                        event_id=f"pr:{n}:review:{r['id']}", repo=repo, ts=utc(r["submitted_at"]), kind="pr_review",
                        source_id=str(n), actor=(r.get("user") or {}).get("login") or "ghost", actor_role=role,
                        authority=comment_authority(role), title=f"[{r.get('state')}]", body=body or None,
                        parent_id=f"pr:{n}",
                    )
                )

    # ---- window
    kept = [e for e in events if e.ts >= inp.since and (not inp.until or e.ts <= inp.until)]
    by_id: dict[str, Event] = {}
    for e in kept:
        by_id.setdefault(e.event_id, e)
    stats = {"dropped": dict(dropped), "out_of_window": len(events) - len(kept)}
    return list(by_id.values()), stats


def summarize(events: list[Event], chars_per_token: float = 4.0) -> dict:
    kinds = Counter(e.kind for e in events)
    ts = sorted(e.ts for e in events)
    chars = sum(len(e.text()) for e in events)
    return {
        "events": len(events),
        "by_kind": dict(sorted(kinds.items())),
        "first_ts": ts[0] if ts else None,
        "last_ts": ts[-1] if ts else None,
        "text_chars": chars,
        "est_tokens_chars_div_4": int(chars / chars_per_token),
    }
