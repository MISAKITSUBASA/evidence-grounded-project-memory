#!/usr/bin/env python
"""Fetch per-item details (issue timelines, PR reviews) only for items with activity in a time range.

Cheaper than ``fetch_repo.py`` without ``--no-details`` when only an evaluation window is needed: the issue/PR
lists and comment lists must already be cached. Timelines are fetched for issues (not PRs: normalization reads
close/reopen events only for issues) and reviews for PRs. Cached items are skipped, so it can be re-run.

    GITHUB_TOKEN=... python scripts/fetch_window_details.py modelcontextprotocol/python-sdk \
        --start 2026-01-16T09:54:54Z --end 2026-06-03T14:59:19Z
"""
import argparse
import sys
import time
from pathlib import Path

from pmem.events.github_fetch import GitHubREST, RawCache, fetch_paged, iter_issue_items, repo_dir


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    a = ap.parse_args()
    cache = RawCache(repo_dir(a.raw, a.repo) / "api")
    items = [i for i in iter_issue_items(cache)
             if i["created_at"] <= a.end and (i.get("closed_at") or i["updated_at"]) >= a.start]
    todo = [("timeline", i["number"]) for i in items if "pull_request" not in i]
    todo += [("reviews", i["number"]) for i in items if "pull_request" in i]
    todo = [(k, n) for k, n in todo if not cache.complete(f"{k}/{n}")]
    print(f"{len(items)} items active in range; {len(todo)} detail lists to fetch", flush=True)
    gh = GitHubREST()
    t0, made = time.time(), 0
    for j, (k, n) in enumerate(todo, 1):
        path = f"/repos/{a.repo}/issues/{n}/timeline" if k == "timeline" else f"/repos/{a.repo}/pulls/{n}/reviews"
        made += fetch_paged(gh, cache, f"{k}/{n}", path, {})
        if j % 50 == 0 or j == len(todo):
            el = time.time() - t0
            print(f"{j}/{len(todo)} done, {made} requests, {el:.0f}s, eta {el / j * (len(todo) - j):.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
