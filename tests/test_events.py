import os
import subprocess
from pathlib import Path

import pytest

from pmem.events.github_fetch import RawCache
from pmem.events.normalize import NormalizeInput, normalize, truncate_diff, utc
from pmem.events.schema import Event
from pmem.events.store import EventStore, assign_seq

REPO = "o/r"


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


def _norm(raw, since="2026-01-02T00:00:00Z"):
    evs, _ = normalize(NormalizeInput(repo=REPO, raw_dir=raw, branch="main", since=since))
    return {e.event_id: e for e in evs}


def test_commit_time_is_merge_time_not_author_date(fixture_repo):
    raw, s = fixture_repo
    ev = _norm(raw)
    sq = ev[f"commit:{s['squash'][:12]}"]
    assert sq.ts == "2026-03-02T10:00:05Z"  # PR merged_at, not author date 2026-01-05
    assert sq.parent_id == "pr:1"
    assert sq.actor == "alice"  # from noreply email
    d = ev[f"commit:{s['direct'][:12]}"]
    assert d.ts == "2026-04-01T12:00:00Z"  # committer date, not author date 2026-02-01


def test_only_first_parent_commits(fixture_repo):
    raw, s = fixture_repo
    ev = _norm(raw)
    assert f"commit:{s['branch'][:12]}" not in ev
    assert f"commit:{s['merge'][:12]}" in ev
    assert f"commit:{s['base'][:12]}" not in ev  # before window


def test_pr_events_and_authority(fixture_repo):
    raw, s = fixture_repo
    ev = _norm(raw)
    assert ev["pr:1:opened"].authority == 1
    m = ev["pr:1:merged"]
    assert m.authority == 3 and m.actor == "maint" and m.diff and "b.txt" in m.files
    assert ev["pr:3:closed"].kind == "pr_closed"
    assert "pr:3:merged" not in ev
    assert ev[f"commit:{s['squash'][:12]}"].authority == 4


def test_issue_timeline_comments_bots_reviews(fixture_repo):
    raw, _ = fixture_repo
    ev = _norm(raw)
    kinds = sorted(e.kind for e in ev.values() if e.source_id == "4")
    assert kinds == ["comment", "issue_closed", "issue_closed", "issue_opened", "issue_reopened"]
    c = ev["issue:4:comment:100"]
    assert c.authority == 2 and c.edited
    assert not any("101" in k for k in ev)  # bot comment dropped
    assert ev["pr:1:review:7"].kind == "pr_review" and ev["pr:1:review:7"].authority == 2
    assert "pr:1:review:8" not in ev  # empty COMMENTED container


def _ev(i, ts):
    return Event(event_id=i, repo=REPO, ts=ts, kind="comment", source_id="1", actor="a", authority=1, body=i)


def test_seq_is_stable_for_equal_timestamps():
    a = [_ev("b", "2026-01-01T00:00:00Z"), _ev("a", "2026-01-01T00:00:00Z"), _ev("c", "2025-12-31T00:00:00Z")]
    order1 = [e.event_id for e in assign_seq(a)]
    order2 = [e.event_id for e in assign_seq(list(reversed(a)))]
    assert order1 == order2 == ["c", "a", "b"]


def test_as_of_filter(tmp_path):
    st = EventStore(tmp_path / "e.sqlite")
    st.write_all([_ev("x", "2026-01-01T00:00:00Z"), _ev("y", "2026-02-01T00:00:00Z"), _ev("z", "2026-02-01T00:00:00Z")])
    assert [e.event_id for e in st.events(REPO, "2026-01-15T00:00:00Z")] == ["x"]
    assert [e.event_id for e in st.events(REPO, "2026-02-01T00:00:00Z")] == ["x", "y", "z"]
    assert [e.event_id for e in st.events(REPO, "2026-02-01T00:00:00Z", as_of_seq=1)] == ["x", "y"]
    assert st.get("y", "2026-01-31T23:59:59Z") is None
    assert st.get("y", "2026-02-01T00:00:00Z") is not None
    assert [e.event_id for e in st.by_seq_range(REPO, 0, 3, "2026-01-15T00:00:00Z")] == ["x"]


def test_utc_and_truncation():
    assert utc("2026-11-11T13:01:01+01:00") == "2026-11-11T12:01:01Z"
    diff = "\n".join(["diff --git a/x b/x"] + ["+l"] * 300 + ["diff --git a/y b/y"] + ["+m"] * 10)
    t = truncate_diff(diff, per_file=200, per_event=800).splitlines()
    assert len(t) == 200 + 1 + 11 and "[truncated]" in t[200]
    t2 = truncate_diff(diff, per_file=1000, per_event=50).splitlines()
    assert len(t2) == 51 and "[truncated]" in t2[-1]
