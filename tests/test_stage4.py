import pytest

from fakes import fake_client
from pmem.events.schema import Event
from pmem.events.store import assign_seq
from pmem.memory.extract import Claim
from pmem.memory.pipeline import ReconciledMemory
from pmem.memory.rules import Decision, NewEvidence, OldRecord, decide, decide_llm_only
from pmem.memory.verify import verify

OLD = OldRecord(valid_from="2026-01-01T00:00:00Z", authority=3)
LATER = "2026-02-01T00:00:00Z"
EARLIER = "2025-12-01T00:00:00Z"


# ---------------------------------------------------------------- rules: every branch
@pytest.mark.parametrize("new,rel,agr,expected,reason", [
    (NewEvidence(LATER, 3), "unrelated", 1.0, Decision.ADD_NEW, "unrelated"),
    (NewEvidence(LATER, 3), "consistent", 1.0, Decision.ADD_EVIDENCE, "consistent"),
    (NewEvidence(LATER, 3), "supersedes", 1.0, Decision.SUPERSEDE, "all_conditions_met"),
    (NewEvidence(LATER, 4), "contradicts", 2 / 3, Decision.SUPERSEDE, "all_conditions_met"),
    (NewEvidence(LATER, 1), "supersedes", 1.0, Decision.ADD_PROPOSED, "not_merged"),
    (NewEvidence(EARLIER, 1), "contradicts", 1 / 3, Decision.ADD_PROPOSED, "not_merged"),
    (NewEvidence(EARLIER, 3), "supersedes", 1.0, Decision.FLAG, "not_later"),
    (NewEvidence(LATER, 2), "supersedes", 1.0, Decision.FLAG, "lower_authority"),
    (NewEvidence(LATER, 3), "supersedes", 1 / 3, Decision.FLAG, "low_confidence"),
    (NewEvidence(EARLIER, 2), "contradicts", 1 / 3, Decision.FLAG, "not_later,lower_authority,low_confidence"),
    (NewEvidence(OLD.valid_from, 3), "supersedes", 1.0, Decision.FLAG, "not_later"),  # equal ts is not later
])
def test_decide_branches(new, rel, agr, expected, reason):
    assert decide(new, OLD, rel, agr, tau=2 / 3) == (expected, reason)


def test_decide_rejects_unknown_relation():
    with pytest.raises(ValueError):
        decide(NewEvidence(LATER, 3), OLD, "maybe", 1.0, 0.5)


def test_llm_only_ablation():
    assert decide_llm_only("supersedes")[0] == Decision.SUPERSEDE
    assert decide_llm_only("contradicts")[0] == Decision.FLAG
    assert decide_llm_only("consistent")[0] == Decision.ADD_EVIDENCE
    assert decide_llm_only("unrelated")[0] == Decision.ADD_NEW


# ---------------------------------------------------------------- verify
def E(eid, ts, kind="comment", body="", title=None, diff=None, files=None, authority=2, src="1", parent=None, seq=0):
    return Event(event_id=eid, repo="o/r", ts=ts, kind=kind, source_id=src, actor="a", authority=authority,
                 title=title, body=body, diff=diff, files=files, parent_id=parent, seq=seq)


def C(span, value="x", entity="db"):
    return Claim(rtype="decision", entity=entity, attribute="choice", value=value, evidence_span=span)


def test_verify_text_and_code_paths():
    e = E("e", LATER, body="We will   use Postgres from now on.")
    assert verify(C("we will use postgres"), e, None, use_llm=False) == (True, "text_span")
    assert verify(C("we will use mysql"), e, None, use_llm=False) == (False, "span_not_found")
    assert verify(C("  "), e, None, use_llm=False) == (False, "empty_span")
    d = E("d", LATER, kind="commit", diff="diff --git a/src/db.py b/src/db.py\n+ENGINE = 'postgres'\n", files=["src/db.py"])
    assert verify(C("ENGINE = 'postgres'"), d) == (True, "code_span")
    assert verify(C("ENGINE = 'postgres'", value="set in src/other.py"), d) == (False, "file_not_in_event")
    assert verify(C("we will use postgres"), e, fake_client(supported=True)) == (True, "text_entailed")
    assert verify(C("we will use postgres"), e, fake_client(supported=False)) == (False, "not_entailed")


# ---------------------------------------------------------------- pipeline
def run(events, **kw):
    m = ReconciledMemory(fake_client(**kw))
    for e in assign_seq(events):
        m.ingest(e)
    return m


def test_supersede_keeps_old_record_and_explains_change():
    m = run([
        E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", body="FACT db=sqlite", authority=3),
        E("pr:2:merged", "2026-03-01T00:00:00Z", "pr_merged", body="FACT db=postgres", authority=3, src="2"),
    ])
    statuses = {r.value: r.status for r in m.store.current(("active", "superseded"))}
    assert statuses == {"sqlite": "superseded", "postgres": "active"}
    before = m.context_for("db choice", "2026-02-01T00:00:00Z").text
    after = m.context_for("db choice", "2026-04-01T00:00:00Z").text
    assert "sqlite" in before and "postgres" not in before and "SUPERSEDED" not in before
    assert "postgres" in after and "[SUPERSEDED at 2026-03-01T00:00:00Z] db / choice was: sqlite" in after
    assert [r["decision"] for r in m.store.audit_rows()] == ["ADD_NEW", "SUPERSEDE"]


def test_unmerged_pr_is_proposed_then_promoted_on_merge():
    m = run([
        E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", body="FACT db=sqlite", authority=3),
        E("pr:2:opened", "2026-02-01T00:00:00Z", "pr_opened", body="FACT db=postgres", authority=1, src="2"),
        E("pr:2:merged", "2026-03-01T00:00:00Z", "pr_merged", body="no facts here", authority=3, src="2"),
    ])
    pg = next(r for r in m.store.current(("active", "superseded", "proposed")) if r.value == "postgres")
    assert pg.status == "active"
    assert next(r for r in m.store.current(("superseded",)) if r.value == "sqlite").superseded_by == pg.record_id
    mid = m.context_for("db choice", "2026-02-15T00:00:00Z").text
    assert "[PROPOSED, not merged] db / choice: postgres" in mid and "] db / choice: sqlite" in mid
    decisions = [r["decision"] for r in m.store.audit_rows()]
    assert decisions == ["ADD_NEW", "ADD_PROPOSED", "PROMOTE", "PROMOTED_SUPERSEDE"]


def test_closed_pr_closes_its_proposed_records():
    m = run([
        E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", body="FACT db=sqlite", authority=3),
        E("pr:2:opened", "2026-02-01T00:00:00Z", "pr_opened", body="FACT db=postgres", authority=1, src="2"),
        E("pr:2:closed", "2026-03-01T00:00:00Z", "pr_closed", body="", authority=1, src="2"),
    ])
    pg = next(r for r in m.store.current(("superseded",)) if r.value == "postgres")
    assert pg.status_reason == "pr_closed" and pg.valid_to == "2026-03-01T00:00:00Z"
    assert next(r for r in m.store.current() if r.value == "sqlite").status == "active"
    # the rejected proposal stays visible as rejected (not as current state), citing the close event
    after = m.context_for("db choice", "2026-04-01T00:00:00Z")
    line = next(l for l in after.text.splitlines() if "postgres" in l)
    assert "[REJECTED PROPOSAL: PR #2 closed without merging at 2026-03-01T00:00:00Z]" in line
    assert "pr:2:closed" in line and "pr:2:closed" in after.source_event_ids
    before = m.context_for("db choice", "2026-02-15T00:00:00Z").text
    assert "[PROPOSED, not merged]" in before and "REJECTED" not in before


def test_low_authority_comment_cannot_supersede_and_verification_rejects():
    m = run([
        E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", body="FACT db=sqlite", authority=3),
        E("issue:9:comment:1", "2026-02-01T00:00:00Z", "comment", body="FACT db=mongo", authority=1, parent="issue:9"),
    ])
    assert next(r for r in m.store.current() if r.value == "sqlite").status == "active"
    assert next(r for r in m.store.current() if r.value == "mongo").status == "proposed"
    m2 = run([E("e", "2026-01-01T00:00:00Z", body="FACT db=sqlite")], supported=False)
    assert [r["decision"] for r in m2.store.audit_rows()] == ["REJECT"]


def test_maintainer_contradiction_with_lower_authority_is_flagged():
    m = run([
        E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", body="FACT db=sqlite", authority=3),
        E("pr:1:comment:5", "2026-02-01T00:00:00Z", "comment", body="FACT db=postgres", authority=2, parent="pr:1"),
    ], relation="contradicts")
    rows = m.store.audit_rows()
    assert rows[-1]["decision"] == "FLAG" and rows[-1]["reason"] == "lower_authority"
    assert "[UNRESOLVED CONFLICT]" in m.context_for("db choice", "2026-03-01T00:00:00Z").text


def test_time_isolation_config5():
    m = run([
        E("a", "2026-01-01T00:00:00Z", "pr_merged", body="FACT db=sqlite", authority=3),
        E("b", "2026-03-01T00:00:00Z", "pr_merged", body="FACT db=postgres FACT secret=later", authority=3, src="2"),
    ])
    ctx = m.context_for("db choice secret", "2026-02-01T00:00:00Z")
    assert "postgres" not in ctx.text and "later" not in ctx.text and "b" not in ctx.source_event_ids
