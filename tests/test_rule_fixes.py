"""Rule fixes F1-F4 (docs/method_notes.md §10): each changes the decision it targets, and turning it off restores
the old behaviour. Fake backend: one claim per 'FACT k=v'; relate says supersedes when values differ."""

from fakes import FakeBackend, CFG
from pmem.events.schema import Event
from pmem.events.store import assign_seq
from pmem.llm import LLMClient
from pmem.memory.pipeline import ReconciledMemory

ALL = ("F1", "F2", "F3", "F4")


def E(eid, ts, kind, body, src="1", authority=3, parent=None, actor="a"):
    return Event(event_id=eid, repo="o/r", ts=ts, kind=kind, source_id=src, actor=actor, authority=authority, body=body,
                 parent_id=parent)


def run(events, fixes=ALL, relation=None):
    m = ReconciledMemory(LLMClient(CFG, backend=FakeBackend(relation=relation), db_path=":memory:"), rule_fixes=fixes)
    for e in assign_seq(events):
        m.ingest(e)
    return m


def decisions(m):
    return [(r["event_id"], r["decision"], r["reason"]) for r in m.store.audit_rows()]


def test_f1_merge_and_own_commit_are_one_source():
    evs = [E("commit:abc", "2026-01-01T00:00:00Z", "commit", "FACT readme=v1", src="abc", authority=4, parent="pr:5"),
           E("pr:5:merged", "2026-01-01T00:00:00Z", "pr_merged", "FACT readme=v1frozen", src="5", authority=3)]
    on, off = run(evs), run(evs, fixes=("F2", "F3", "F4"))
    assert ("pr:5:merged", "ADD_EVIDENCE", "same_source") in decisions(on)
    assert not any(d == "FLAG" for _, d, _ in decisions(on))
    assert ("pr:5:merged", "FLAG", "not_later,lower_authority") in decisions(off)
    # a merge of a *different* PR is still compared normally
    other = run(evs[:1] + [E("pr:6:merged", "2026-02-01T00:00:00Z", "pr_merged", "FACT readme=v2", src="6", authority=3)])
    assert ("pr:6:merged", "FLAG", "lower_authority") in decisions(other)


def test_f2_merge_does_not_supersede_another_prs_proposal():
    evs = [E("pr:1:opened", "2026-01-01T00:00:00Z", "pr_opened", "FACT server=publicattr", src="1", authority=1),
           E("commit:r", "2026-01-02T00:00:00Z", "commit", "FACT server=renamed", src="r", authority=4, parent="pr:2")]
    on, off = run(evs), run(evs, fixes=("F1", "F3", "F4"))
    st_on = {r.value: r.status for r in on.store.current(("active", "proposed", "superseded"))}
    st_off = {r.value: r.status for r in off.store.current(("active", "proposed", "superseded"))}
    assert st_on == {"publicattr": "proposed", "renamed": "active"}
    assert ("commit:r", "ADD_NEW", "other_pr_proposal") in decisions(on)
    assert st_off == {"publicattr": "superseded", "renamed": "active"}
    # the PR's own merge may still promote/supersede as before
    own = run([evs[0], E("pr:1:merged", "2026-01-03T00:00:00Z", "pr_merged", "nothing", src="1", authority=3)])
    assert {r.value: r.status for r in own.store.current(("active",))} == {"publicattr": "active"}


def test_f3_close_also_closes_records_the_pr_added_evidence_to():
    evs = [E("issue:9:opened", "2026-01-01T00:00:00Z", "issue_opened", "FACT auth=strip", src="9", authority=1),
           E("pr:4:opened", "2026-01-02T00:00:00Z", "pr_opened", "FACT auth=strip", src="4", authority=1),
           E("pr:4:closed", "2026-01-03T00:00:00Z", "pr_closed", "", src="4", authority=1)]
    on, off = run(evs), run(evs, fixes=("F1", "F2", "F4"))
    r_on = next(r for r in on.store.current(("proposed", "superseded")) if r.value == "strip")
    r_off = next(r for r in off.store.current(("proposed", "superseded")) if r.value == "strip")
    assert r_on.status == "superseded" and r_on.status_reason == "pr_closed" and "pr:4:closed" in r_on.evidence
    assert r_off.status == "proposed"
    ctx = on.context_for("auth strip", "2026-02-01T00:00:00Z").text
    assert "[REJECTED PROPOSAL: PR #4 closed without merging at 2026-01-03T00:00:00Z]" in ctx


def test_f4_supersede_takes_same_entity_siblings_with_it():
    evs = [E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", "FACT readme=v1", src="1"),
           E("pr:2:merged", "2026-01-02T00:00:00Z", "pr_merged", "FACT readme=v1again", src="2"),
           E("pr:3:merged", "2026-01-05T00:00:00Z", "pr_merged", "FACT readme=v2", src="3")]
    # relation fixed to 'unrelated' would add siblings; use a backend that calls the 2nd claim unrelated, 3rd supersedes
    class B(FakeBackend):
        def call(self, **kw):
            content = kw["messages"][-1]["content"]
            if kw["system"] and kw["system"].startswith("You compare a new claim") and "v1again" in content.split("New claim", 1)[1]:
                import json
                from pmem.llm import BackendResponse
                return BackendResponse(json.dumps({"relation": "unrelated"}), 200, 10, "end_turn")
            return super().call(**kw)

    def go(fixes):
        m = ReconciledMemory(LLMClient(CFG, backend=B(), db_path=":memory:"), rule_fixes=fixes)
        for e in assign_seq(evs):
            m.ingest(e)
        return {r.value: r.status for r in m.store.current(("active", "superseded"))}, decisions(m)
    st_on, d_on = go(ALL)
    st_off, _ = go(("F1", "F2", "F3"))
    assert st_on == {"v1": "superseded", "v1again": "superseded", "v2": "active"}
    assert any(reason.startswith("sibling_of:") for _, _, reason in d_on)
    assert sorted(st_off.values()) == ["active", "active", "superseded"]  # one stale v1 record left active


def test_5r_context_has_records_then_raw_chunks_within_budget():
    from pmem.baselines.base import ContextBundle
    from pmem.memory.hybrid import MemoryRAG

    class StubRAG:
        budget = 1000

        def ingest(self, e):
            pass

        def context_for(self, q, as_of):
            return ContextBundle("[pr:1:merged | ts | pr_merged | a]\nraw text", ["pr:1:merged"], 10)

    mem = ReconciledMemory(LLMClient(CFG, backend=FakeBackend(), db_path=":memory:"), budget_tokens=1000)
    h = MemoryRAG(mem, StubRAG())
    for e in assign_seq([E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", "FACT db=sqlite")]):
        h.ingest(e)
    b = h.context_for("db choice", "2026-02-01T00:00:00Z")
    assert b.text.index("db / choice: sqlite") < b.text.index("Raw event excerpts")
    assert b.source_event_ids == ["pr:1:merged"]
