import os
import subprocess

import pytest

from pmem.events.github_fetch import RawCache

def _git(cwd, *args, env=None):
    e = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", **(env or {})}
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True, env=e).stdout.strip()


def _commit(cwd, fname, msg, author_date, committer_date, email="alice@example.com"):
    (cwd / fname).write_text(f"{msg}\n")
    _git(cwd, "add", fname)
    _git(
        cwd, "commit", "-q", "-m", msg,
        env={
            "GIT_AUTHOR_NAME": "Alice", "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": author_date,
            "GIT_COMMITTER_NAME": "GitHub", "GIT_COMMITTER_EMAIL": "noreply@github.com",
            "GIT_COMMITTER_DATE": committer_date,
        },
    )
    return _git(cwd, "rev-parse", "HEAD")


@pytest.fixture
def fixture_repo(tmp_path):
    raw = tmp_path / "o__r"
    g = raw / "git"
    g.mkdir(parents=True)
    _git(g, "init", "-q", "-b", "main")
    base = _commit(g, "a.txt", "initial", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z")
    # squash-merged PR: written long before it landed
    squash = _commit(g, "b.txt", "Use SQLite (#1)", "2026-01-05T00:00:00Z", "2026-03-02T10:00:00Z",
                     email="123+alice@users.noreply.github.com")
    # feature branch merged with a merge commit: the branch commit must not appear
    _git(g, "checkout", "-q", "-b", "feat")
    branch_c = _commit(g, "c.txt", "wip on branch", "2026-03-03T00:00:00Z", "2026-03-03T00:00:00Z")
    _git(g, "checkout", "-q", "main")
    _git(g, "merge", "-q", "--no-ff", "-m", "Merge feat (#2)", "feat",
         env={"GIT_AUTHOR_NAME": "M", "GIT_AUTHOR_EMAIL": "m@x", "GIT_COMMITTER_NAME": "M", "GIT_COMMITTER_EMAIL": "m@x",
              "GIT_AUTHOR_DATE": "2026-03-04T00:00:00Z", "GIT_COMMITTER_DATE": "2026-03-04T00:00:00Z"})
    merge = _git(g, "rev-parse", "HEAD")
    # direct push: committer date is the landing time, author date earlier
    direct = _commit(g, "d.txt", "Revert \"Use SQLite\"", "2026-02-01T00:00:00Z", "2026-04-01T12:00:00Z")

    cache = RawCache(raw / "api")
    user = {"login": "alice", "type": "User"}
    pulls = [
        {"number": 1, "title": "Use SQLite", "body": "switch db", "created_at": "2026-01-05T00:00:00Z",
         "merged_at": "2026-03-02T10:00:05Z", "closed_at": "2026-03-02T10:00:05Z", "merge_commit_sha": squash,
         "user": user, "author_association": "CONTRIBUTOR", "merged_by": {"login": "maint"}},
        {"number": 2, "title": "Feat", "body": "", "created_at": "2026-03-03T00:00:00Z",
         "merged_at": "2026-03-04T00:00:00Z", "closed_at": "2026-03-04T00:00:00Z", "merge_commit_sha": merge,
         "user": user, "author_association": "MEMBER", "merged_by": {"login": "maint"}},
        {"number": 3, "title": "Try Postgres", "body": "", "created_at": "2026-03-10T00:00:00Z",
         "merged_at": None, "closed_at": "2026-03-11T00:00:00Z", "merge_commit_sha": "deadbeef",
         "user": user, "author_association": "CONTRIBUTOR", "merged_by": None},
    ]
    cache.put("pulls", 1, pulls)
    cache.mark_complete("pulls")
    cache.put("issues", 1, [
        {"number": 4, "title": "DB choice", "body": "which db?", "created_at": "2026-02-10T00:00:00Z",
         "closed_at": "2026-03-01T00:00:00Z", "user": {"login": "bob", "type": "User"}, "author_association": "NONE"},
        {"number": 1, "pull_request": {}, "title": "Use SQLite", "created_at": "2026-01-05T00:00:00Z", "user": user},
    ])
    cache.put("timeline/4", 1, [
        {"event": "closed", "id": 11, "created_at": "2026-02-20T00:00:00Z", "actor": {"login": "maint"}},
        {"event": "reopened", "id": 12, "created_at": "2026-02-25T00:00:00Z", "actor": {"login": "bob"}},
        {"event": "closed", "id": 13, "created_at": "2026-03-01T00:00:00Z", "actor": {"login": "maint"}},
    ])
    cache.mark_complete("timeline/4")
    cache.put("issue_comments", 1, [
        {"id": 100, "issue_url": "https://api.github.com/repos/o/r/issues/4", "created_at": "2026-02-11T00:00:00Z",
         "updated_at": "2026-02-12T00:00:00Z", "body": "Let's use SQLite", "user": {"login": "maint", "type": "User"},
         "author_association": "OWNER"},
        {"id": 101, "issue_url": "https://api.github.com/repos/o/r/issues/1", "created_at": "2026-01-06T00:00:00Z",
         "updated_at": "2026-01-06T00:00:00Z", "body": "coverage 90%", "user": {"login": "codecov[bot]", "type": "Bot"},
         "author_association": "NONE"},
    ])
    cache.put("pull_comments", 1, [])
    cache.put("reviews/1", 1, [
        {"id": 7, "state": "APPROVED", "body": "", "submitted_at": "2026-03-01T00:00:00Z",
         "user": {"login": "maint", "type": "User"}, "author_association": "MEMBER"},
        {"id": 8, "state": "COMMENTED", "body": "", "submitted_at": "2026-03-01T00:00:01Z",
         "user": {"login": "maint", "type": "User"}, "author_association": "MEMBER"},
    ])
    cache.mark_complete("reviews/1")
    return raw, dict(base=base, squash=squash, branch=branch_c, merge=merge, direct=direct)


