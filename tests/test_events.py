from pmem.events.normalize import NormalizeInput, normalize, truncate_diff, utc
from pmem.events.schema import Event
from pmem.events.store import EventStore, assign_seq

REPO = "o/r"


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
