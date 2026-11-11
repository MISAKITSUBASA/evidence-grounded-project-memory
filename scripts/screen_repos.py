#!/usr/bin/env python
"""Stage 1a: screen candidate GitHub repositories for the pilot / evaluation (PROJECT_GUIDE.md §5, 1a).

Usage:
    GITHUB_TOKEN must already be set in the environment (never pass it on the command line).
    python scripts/screen_repos.py owner/name [owner/name ...] [--months 12] [--out results/screening]
    python scripts/screen_repos.py --file candidates.txt

For every repo it reports, over the trailing window (default 12 months, by creation / commit date):
    commits            commits on the default branch (GraphQL history, committedDate >= since; all parents)
    prs, issues        PRs / issues created in the window
    comments           issue+PR conversation comments + PR reviews + PR review threads on those items
                       (review threads are a lower bound on inline review comments)
    comments_per_pr    (PR conversation comments + reviews + review threads) / prs
    revert_commits     commits whose headline contains "revert"
    revert_prs         PRs whose title contains "revert"
    reversal_titles    PR/issue titles matching decision-change keywords (switch to / replace / migrate / ...)
    maintainers        distinct non-bot logins that merged a PR in the window, or authored a PR/issue
                       with author_association OWNER / MEMBER / COLLABORATOR
    stars
    est_tokens         ~chars/4 over: PR/issue titles+bodies (exact), commit messages (exact),
                       comments (count x mean length of a sample of recent comments). Diffs are excluded.
    bot_comment_share  share of bot authors in the sampled comments

Read-only: only GET-style queries against public data. The token is read only from $GITHUB_TOKEN.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

GRAPHQL_URL = "https://api.github.com/graphql"
REST_URL = "https://api.github.com"
MAINTAINER_ASSOC = {"OWNER", "MEMBER", "COLLABORATOR"}
REVERT_RE = re.compile(r"\brevert", re.IGNORECASE)
REVERSAL_RE = re.compile(
    r"\b(revert|switch(?:ed|ing)? (?:to|from|back)|replac(?:e|es|ed|ing)|migrat(?:e|es|ed|ing|ion)"
    r"|instead of|deprecat(?:e|es|ed|ing|ion)|drop(?:s|ped|ping)? support|remov(?:e|es|ed|ing) support"
    r"|roll ?back|undo)\b",
    re.IGNORECASE,
)
CHARS_PER_TOKEN = 4.0


# --------------------------------------------------------------------------- pure helpers (unit-tested)


def is_bot(login: str | None, typename: str | None = None) -> bool:
    if typename == "Bot":
        return True
    if not login:
        return False
    return login.endswith("[bot]") or login.endswith("-bot")


def est_tokens(chars: float) -> int:
    return int(round(chars / CHARS_PER_TOKEN))


def window_start(now: dt.datetime, months: int) -> dt.datetime:
    return now - dt.timedelta(days=round(365 * months / 12))


def parse_ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class RepoStats:
    repo: str
    since: str
    stars: int = 0
    license: str | None = None
    language: str | None = None
    archived: bool = False
    commits: int = 0
    prs: int = 0
    prs_merged: int = 0
    issues: int = 0
    comments: int = 0
    comments_per_pr: float = 0.0
    revert_commits: int = 0
    revert_prs: int = 0
    reversal_titles: int = 0
    maintainers: int = 0
    est_events: int = 0
    est_tokens: int = 0
    tokens_per_event: float = 0.0
    bot_comment_share: float = 0.0
    sampled_comments: int = 0
    notes: list[str] = field(default_factory=list)


def aggregate(
    repo: str,
    since: dt.datetime,
    meta: dict[str, Any],
    commits: list[dict[str, Any]],
    prs: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    comment_sample: list[dict[str, Any]],
) -> RepoStats:
    """Combine raw GraphQL/REST nodes into one row. Items outside the window are ignored."""
    commits = [c for c in commits if parse_ts(c["committedDate"]) >= since]
    prs = [p for p in prs if parse_ts(p["createdAt"]) >= since]
    issues = [i for i in issues if parse_ts(i["createdAt"]) >= since]

    st = RepoStats(repo=repo, since=since.isoformat())
    st.stars = meta.get("stargazerCount", 0)
    st.license = (meta.get("licenseInfo") or {}).get("spdxId")
    st.language = (meta.get("primaryLanguage") or {}).get("name")
    st.archived = bool(meta.get("isArchived"))

    st.commits = len(commits)
    st.prs = len(prs)
    st.prs_merged = sum(1 for p in prs if p.get("mergedAt"))
    st.issues = len(issues)

    pr_comments = sum(
        p["comments"]["totalCount"] + p["reviews"]["totalCount"] + p["reviewThreads"]["totalCount"] for p in prs
    )
    issue_comments = sum(i["comments"]["totalCount"] for i in issues)
    st.comments = pr_comments + issue_comments
    st.comments_per_pr = round(pr_comments / st.prs, 2) if st.prs else 0.0

    st.revert_commits = sum(1 for c in commits if REVERT_RE.search(c.get("messageHeadline") or ""))
    st.revert_prs = sum(1 for p in prs if REVERT_RE.search(p.get("title") or ""))
    st.reversal_titles = sum(1 for x in prs + issues if REVERSAL_RE.search(x.get("title") or ""))

    maint: set[str] = set()
    for p in prs:
        mb = p.get("mergedBy") or {}
        if mb.get("login") and not is_bot(mb.get("login"), mb.get("__typename")):
            maint.add(mb["login"])
    for x in prs + issues:
        a = x.get("author") or {}
        if x.get("authorAssociation") in MAINTAINER_ASSOC and a.get("login") and not is_bot(
            a.get("login"), a.get("__typename")
        ):
            maint.add(a["login"])
    st.maintainers = len(maint)

    # Text volume
    text_chars = sum(len(x.get("title") or "") + len(x.get("body") or "") for x in prs + issues)
    text_chars += sum(len(c.get("message") or "") for c in commits)
    human = [c for c in comment_sample if not is_bot((c.get("user") or {}).get("login"), (c.get("user") or {}).get("type"))]
    st.sampled_comments = len(comment_sample)
    st.bot_comment_share = round(1 - len(human) / len(comment_sample), 3) if comment_sample else 0.0
    mean_comment_chars = (sum(len(c.get("body") or "") for c in comment_sample) / len(comment_sample)) if comment_sample else 0.0
    if not comment_sample and st.comments:
        st.notes.append("no comment sample; comment text not counted")
    text_chars += st.comments * mean_comment_chars
    st.est_tokens = est_tokens(text_chars)

    # Event count in the guide's sense: commit, pr_opened, pr_merged/closed, issue_opened, comment.
    pr_terminal = sum(1 for p in prs if p.get("mergedAt") or p.get("closedAt"))
    issue_closed = sum(1 for i in issues if i.get("closedAt"))
    st.est_events = st.commits + st.prs + pr_terminal + st.issues + issue_closed + st.comments
    st.tokens_per_event = round(st.est_tokens / st.est_events, 1) if st.est_events else 0.0
    return st


# --------------------------------------------------------------------------- network


class GitHub:
    def __init__(self, token: str, cache_dir: Path | None = None):
        import httpx

        self.client = httpx.Client(
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "pmem-screen-repos",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=60.0,
        )
        self.cache_dir = cache_dir

    def _wait_rate(self, headers: Any) -> None:
        rem = headers.get("x-ratelimit-remaining")
        reset = headers.get("x-ratelimit-reset")
        if rem is not None and int(rem) < 20 and reset:
            wait = max(0, int(reset) - int(time.time())) + 2
            print(f"  rate limit low ({rem}); sleeping {wait}s", file=sys.stderr)
            time.sleep(wait)

    def graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(5):
            r = self.client.post(GRAPHQL_URL, json={"query": query, "variables": variables})
            if r.status_code in (502, 503, 504) or r.status_code == 403 and "rate" in r.text.lower():
                time.sleep(2**attempt * 3)
                continue
            r.raise_for_status()
            self._wait_rate(r.headers)
            data = r.json()
            if data.get("errors"):
                msgs = "; ".join(e.get("message", "") for e in data["errors"])
                if "timeout" in msgs.lower() or "something went wrong" in msgs.lower():
                    time.sleep(2**attempt * 3)
                    continue
                raise RuntimeError(f"GraphQL error: {msgs}")
            return data["data"]
        raise RuntimeError("GraphQL request failed after retries")

    def rest(self, path: str, params: dict[str, Any]) -> Any:
        for attempt in range(5):
            r = self.client.get(REST_URL + path, params=params)
            if r.status_code in (502, 503, 504):
                time.sleep(2**attempt * 3)
                continue
            r.raise_for_status()
            self._wait_rate(r.headers)
            return r.json()
        raise RuntimeError("REST request failed after retries")


META_Q = """
query($owner:String!, $name:String!) {
  repository(owner:$owner, name:$name) {
    nameWithOwner stargazerCount isArchived createdAt pushedAt
    licenseInfo { spdxId } primaryLanguage { name }
    defaultBranchRef { name }
  }
}"""

COMMITS_Q = """
query($owner:String!, $name:String!, $since:GitTimestamp!, $after:String) {
  repository(owner:$owner, name:$name) {
    defaultBranchRef { target { ... on Commit {
      history(since:$since, first:100, after:$after) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes { oid committedDate messageHeadline message }
      }
    } } }
  }
}"""

PRS_Q = """
query($owner:String!, $name:String!, $after:String) {
  repository(owner:$owner, name:$name) {
    pullRequests(first:50, after:$after, orderBy:{field:CREATED_AT, direction:DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title body createdAt mergedAt closedAt authorAssociation
        author { __typename login } mergedBy { __typename login }
        comments { totalCount } reviews { totalCount } reviewThreads { totalCount }
      }
    }
  }
}"""

ISSUES_Q = """
query($owner:String!, $name:String!, $after:String) {
  repository(owner:$owner, name:$name) {
    issues(first:50, after:$after, orderBy:{field:CREATED_AT, direction:DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title body createdAt closedAt authorAssociation
        author { __typename login }
        comments { totalCount }
      }
    }
  }
}"""


def _paginate_desc(gh: GitHub, query: str, owner: str, name: str, key: str, since: dt.datetime) -> list[dict]:
    out: list[dict] = []
    after = None
    while True:
        conn = gh.graphql(query, {"owner": owner, "name": name, "after": after})["repository"][key]
        nodes = conn["nodes"]
        out.extend(nodes)
        if not nodes or parse_ts(nodes[-1]["createdAt"]) < since or not conn["pageInfo"]["hasNextPage"]:
            return out
        after = conn["pageInfo"]["endCursor"]


def fetch_repo(gh: GitHub, full: str, since: dt.datetime, comment_sample_pages: int = 3) -> tuple[dict, list, list, list, list]:
    owner, name = full.split("/", 1)
    meta = gh.graphql(META_Q, {"owner": owner, "name": name})["repository"]
    if meta is None:
        raise LookupError(f"{full}: not found")

    commits: list[dict] = []
    after = None
    since_s = since.strftime("%Y-%m-%dT%H:%M:%SZ")
    while True:
        h = gh.graphql(COMMITS_Q, {"owner": owner, "name": name, "since": since_s, "after": after})
        hist = h["repository"]["defaultBranchRef"]["target"]["history"]
        commits.extend(hist["nodes"])
        if not hist["pageInfo"]["hasNextPage"]:
            break
        after = hist["pageInfo"]["endCursor"]

    prs = _paginate_desc(gh, PRS_Q, owner, name, "pullRequests", since)
    issues = _paginate_desc(gh, ISSUES_Q, owner, name, "issues", since)

    # Sample of recent issue/PR conversation comments for mean length and bot share.
    sample: list[dict] = []
    for page in range(1, comment_sample_pages + 1):
        rows = gh.rest(
            f"/repos/{owner}/{name}/issues/comments",
            {"since": since_s, "sort": "created", "direction": "desc", "per_page": 100, "page": page},
        )
        sample.extend({"user": r.get("user"), "body": r.get("body")} for r in rows)
        if len(rows) < 100:
            break
    return meta, commits, prs, issues, sample


# --------------------------------------------------------------------------- output

COLUMNS = [
    "repo", "stars", "license", "language", "commits", "prs", "prs_merged", "issues", "comments",
    "comments_per_pr", "revert_commits", "revert_prs", "reversal_titles", "maintainers",
    "est_events", "est_tokens", "tokens_per_event", "bot_comment_share", "archived", "notes",
]


def to_markdown(rows: Iterable[RepoStats]) -> str:
    hdr = "| " + " | ".join(COLUMNS) + " |\n|" + "---|" * len(COLUMNS) + "\n"
    lines = []
    for r in rows:
        d = asdict(r)
        d["notes"] = "; ".join(d["notes"])
        lines.append("| " + " | ".join(str(d[c]) for c in COLUMNS) + " |")
    return hdr + "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repos", nargs="*", help="owner/name")
    ap.add_argument("--file", type=Path, help="file with one owner/name per line (# comments allowed)")
    ap.add_argument("--months", type=int, default=12)
    ap.add_argument("--out", type=Path, default=Path("results/screening"))
    args = ap.parse_args(argv)

    repos = list(args.repos)
    if args.file:
        repos += [l.split("#")[0].strip() for l in args.file.read_text().splitlines() if l.split("#")[0].strip()]
    if not repos:
        ap.error("no repositories given")

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print(
            "GITHUB_TOKEN is not set. Set it yourself in your terminal (do not paste it anywhere), e.g.\n"
            "  export GITHUB_TOKEN=$(gh auth token)\n"
            "then re-run this script.",
            file=sys.stderr,
        )
        return 2

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    since = window_start(now, args.months)
    gh = GitHub(token)
    rows: list[RepoStats] = []
    for full in repos:
        print(f"[screen] {full} since {since.date()} ...", file=sys.stderr)
        t0 = time.time()
        try:
            meta, commits, prs, issues, sample = fetch_repo(gh, full, since)
            st = aggregate(meta.get("nameWithOwner", full), since, meta, commits, prs, issues, sample)
            if meta.get("nameWithOwner") and meta["nameWithOwner"].lower() != full.lower():
                st.notes.append(f"requested as {full}")
        except Exception as e:  # keep screening the rest
            st = RepoStats(repo=full, since=since.isoformat(), notes=[f"ERROR: {e}"])
        rows.append(st)
        print(f"  done in {time.time() - t0:.0f}s: {st.commits} commits, {st.prs} PRs, {st.issues} issues", file=sys.stderr)

    out = args.out / now.strftime("%Y-%m-%dT%H%M%SZ")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "screen.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            d = asdict(r)
            d["notes"] = "; ".join(d["notes"])
            w.writerow({c: d[c] for c in COLUMNS})
    (out / "screen.md").write_text(
        f"Screening run {now.isoformat()} — window {args.months} months (since {since.date()}).\n\n" + to_markdown(rows)
    )
    (out / "screen.json").write_text(
        json.dumps({"run_at": now.isoformat(), "months": args.months, "rows": [asdict(r) for r in rows]}, indent=2)
    )
    print(to_markdown(rows))
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
