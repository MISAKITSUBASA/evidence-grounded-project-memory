import json

from pmem.events.normalize import NormalizeInput, normalize
from pmem.events.schema import Event
from pmem.events.store import assign_seq
from pmem.qa.autolabel import Checkpoint, generate, git_name_status
from pmem.qa.questions import Question, dump, load


def ev(eid, ts, kind, src, actor="a", title="T", files=None):
    return Event(event_id=eid, repo="o/r", ts=ts, kind=kind, source_id=src, actor=actor, authority=1, title=title,
                 files=files)


def by_template(qs, t):
    return [q for q in qs if q.template == t]


def test_pr_status_changes_between_checkpoints_and_no_leak():
    evs = assign_seq([
        ev("pr:5:opened", "2026-01-01T00:00:00Z", "pr_opened", "5"),
        ev("pr:5:merged", "2026-01-10T00:00:00Z", "pr_merged", "5", actor="maint"),
        ev("pr:6:opened", "2026-01-20T00:00:00Z", "pr_opened", "6"),
    ])
    cps = [Checkpoint("2026-01-05T00:00:00Z", 0), Checkpoint("2026-01-31T00:00:00Z", 2)]
    qs = generate("x", evs, cps)
    c1 = [q for q in qs if q.checkpoint == cps[0].as_of]
    c2 = [q for q in qs if q.checkpoint == cps[1].as_of]
    # checkpoint 1: only PR 5, open; nothing about PR 6 or the merge
    assert [(q.template, q.answer) for q in c1] == [("pr_status", "open")]
    pr5 = next(q for q in c2 if q.template == "pr_status" and "#5" in q.question)
    assert pr5.answer == "merged" and pr5.answer_changed
    assert pr5.previous_answers[0].value == "open" and pr5.previous_answers[0].valid_until == "2026-01-10T00:00:00Z"
    assert pr5.evidence_event_ids == ["pr:5:merged"]
    assert next(q for q in c2 if q.template == "pr_merger").answer == "maint"
    assert c2[0].answer_changed  # changed answers are listed first


def test_file_questions_with_fake_name_status():
    evs = assign_seq([
        ev("commit:a", "2026-01-01T00:00:00Z", "commit", "a", actor="alice"),
        ev("commit:b", "2026-01-02T00:00:00Z", "commit", "b", actor="Bob <1234>"),
    ])
    ns = {"a": [("A", "x.py")], "b": [("D", "x.py")]}
    qs = generate("x", evs, [Checkpoint("2026-01-03T00:00:00Z", 1)], name_status=ns.get)
    fe = by_template(qs, "file_exists")[0]
    assert fe.answer == "no" and fe.previous_answers[0].value == "yes" and fe.category == "impl_status"
    la = by_template(qs, "last_author")[0]
    assert la.answer == "Bob <1234>" and la.acceptable == ["Bob"] and la.previous_answers[0].value == "alice"
    assert by_template(qs, "file_deleter")[0].answer == "Bob <1234>"


def test_autolabel_on_fixture_git_repo(fixture_repo, tmp_path):
    raw, s = fixture_repo
    evs, _ = normalize(NormalizeInput(repo="o/r", raw_dir=raw, branch="main", since="2026-01-02T00:00:00Z"))
    evs = assign_seq(evs)
    last = evs[-1]
    qs = generate("fx", evs, [Checkpoint(last.ts, last.seq)], name_status=git_name_status(raw / "git"))
    # squash-merged PR #1 added b.txt, authored by alice (from noreply email), merged by maint
    b = next(q for q in by_template(qs, "last_author") if "`b.txt`" in q.question)
    assert b.answer == "alice"
    assert next(q for q in by_template(qs, "pr_merger") if "#1" in q.question).answer == "maint"
    assert next(q for q in by_template(qs, "issue_status") if "#4" in q.question).answer == "closed"
    p = tmp_path / "q.jsonl"
    dump(qs, p)
    assert [q.qid for q in load(p)] == [q.qid for q in qs]
    assert all(Question(**json.loads(l)) for l in p.read_text().splitlines())
