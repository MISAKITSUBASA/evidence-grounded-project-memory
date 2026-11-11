"""Fetch issues / PRs / comments / reviews / timelines from the GitHub REST API (PROJECT_GUIDE.md §5 1b).

Every response page is stored verbatim under ``data/raw/<owner>__<name>/api/<endpoint>/page-NNNN.json``
and is never re-requested once it exists. All later steps read only this cache.

Read-only: GET requests on public data. The token is read only from ``$GITHUB_TOKEN``.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Iterator

API = "https://api.github.com"


def repo_dir(root: Path, repo: str) -> Path:
    return root / repo.replace("/", "__")


class RawCache:
    """Page-level cache of raw API responses."""

    def __init__(self, base: Path):
        self.base = base

    def path(self, key: str, page: int) -> Path:
        return self.base / key / f"page-{page:04d}.json"

    def get(self, key: str, page: int) -> Any | None:
        p = self.path(key, page)
        return json.loads(p.read_text()) if p.exists() else None

    def put(self, key: str, page: int, data: Any) -> None:
        p = self.path(key, page)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        tmp.replace(p)

    def pages(self, key: str) -> Iterator[Any]:
        d = self.base / key
        if not d.exists():
            return
        for p in sorted(d.glob("page-*.json")):
            yield json.loads(p.read_text())

    def complete(self, key: str) -> bool:
        return (self.base / key / "COMPLETE").exists()

    def mark_complete(self, key: str) -> None:
        (self.base / key).mkdir(parents=True, exist_ok=True)
        (self.base / key / "COMPLETE").write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


class GitHubREST:
    def __init__(self, token: str | None = None):
        import httpx

        token = token or os.environ.get("GITHUB_TOKEN")
        if not token:
            raise RuntimeError(
                "GITHUB_TOKEN is not set. Set it in your own terminal (do not paste it anywhere), "
                "e.g. `export GITHUB_TOKEN=$(gh auth token)`."
            )
        self.client = httpx.Client(
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "pmem-fetch",
            },
            timeout=60.0,
        )
        self.requests = 0

    def get(self, path: str, params: dict[str, Any]) -> Any:
        for attempt in range(6):
            r = self.client.get(API + path, params=params)
            self.requests += 1
            rem = r.headers.get("x-ratelimit-remaining")
            reset = r.headers.get("x-ratelimit-reset")
            if r.status_code in (403, 429) and rem == "0" and reset:
                wait = max(0, int(reset) - int(time.time())) + 2
                print(f"  rate limited; sleeping {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            if r.status_code in (403, 429) and r.headers.get("retry-after"):
                time.sleep(int(r.headers["retry-after"]) + 1)
                continue
            if r.status_code >= 500:
                time.sleep(3 * 2**attempt)
                continue
            if r.status_code == 404:
                return None
            r.raise_for_status()
            if rem is not None and int(rem) < 50 and reset:
                wait = max(0, int(reset) - int(time.time())) + 2
                print(f"  rate limit low ({rem}); sleeping {wait}s", file=sys.stderr)
                time.sleep(wait)
            return r.json()
        raise RuntimeError(f"GET {path} failed after retries")


def fetch_paged(
    gh: GitHubREST | None,
    cache: RawCache,
    key: str,
    path: str,
    params: dict[str, Any],
    stop=None,
) -> int:
    """Fetch all pages of ``path`` into ``cache[key]``. Existing pages are not re-requested.

    ``stop(page_rows)`` may return True to end pagination early (e.g. items older than the window).
    Returns the number of network requests made.
    """
    if cache.complete(key):
        return 0
    made = 0
    page = 1
    while True:
        rows = cache.get(key, page)
        if rows is None:
            if gh is None:
                raise RuntimeError(f"cache miss for {key} page {page} and no client")
            rows = gh.get(path, {**params, "per_page": 100, "page": page})
            made += 1
            if rows is None:
                rows = []
            cache.put(key, page, rows)
        if len(rows) < 100 or (stop and stop(rows)):
            break
        page += 1
    cache.mark_complete(key)
    return made


def fetch_repo(repo: str, raw_root: Path, since: str, gh: GitHubREST | None = None, details: bool = True) -> dict:
    """Fetch everything needed for normalization for items updated since ``since`` (ISO 8601)."""
    gh = gh or GitHubREST()
    cache = RawCache(repo_dir(raw_root, repo) / "api")
    stats: dict[str, int] = {}

    stats["issues"] = fetch_paged(
        gh, cache, "issues", f"/repos/{repo}/issues",
        {"state": "all", "since": since, "sort": "updated", "direction": "desc"},
    )
    stats["issue_comments"] = fetch_paged(
        gh, cache, "issue_comments", f"/repos/{repo}/issues/comments",
        {"since": since, "sort": "updated", "direction": "desc"},
    )
    stats["pulls"] = fetch_paged(
        gh, cache, "pulls", f"/repos/{repo}/pulls",
        {"state": "all", "sort": "updated", "direction": "desc"},
        stop=lambda rows: bool(rows) and rows[-1]["updated_at"] < since,
    )
    stats["pull_comments"] = fetch_paged(
        gh, cache, "pull_comments", f"/repos/{repo}/pulls/comments",
        {"since": since, "sort": "updated", "direction": "desc"},
    )

    if details:
        items = list(iter_issue_items(cache))
        pr_numbers = sorted({i["number"] for i in items if "pull_request" in i})
        n = 0
        for num in sorted({i["number"] for i in items}):
            n += fetch_paged(gh, cache, f"timeline/{num}", f"/repos/{repo}/issues/{num}/timeline", {})
        stats["timelines"] = n
        n = 0
        for num in pr_numbers:
            n += fetch_paged(gh, cache, f"reviews/{num}", f"/repos/{repo}/pulls/{num}/reviews", {})
        stats["reviews"] = n
    stats["total_requests"] = gh.requests
    return stats


def iter_issue_items(cache: RawCache) -> Iterator[dict]:
    seen: set[int] = set()
    for page in cache.pages("issues"):
        for it in page:
            if it["number"] not in seen:
                seen.add(it["number"])
                yield it

