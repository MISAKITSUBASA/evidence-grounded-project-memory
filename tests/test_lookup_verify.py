"""Deterministic lookup (guardrail i) respects as_of; verifier scope flag switches what entailment reads."""

import pytest

from fakes import fake_client
from pmem.events.schema import Event
from pmem.events.store import assign_seq
from pmem.memory.extract import Claim
from pmem.memory.lookup import MetadataLookup
from pmem.memory.pipeline import ReconciledMemory
from pmem.memory.verify import ENTAIL_SYSTEM, ENTAIL_SYSTEM_EVENT, verify


def ev(eid, ts, kind, sid, actor, **kw):
    return Event(event_id=eid, repo="o/r", ts=ts, kind=kind, source_id=sid, actor=actor, authority=kw.pop("authority", 1),
                 **kw)


EVENTS = assign_seq([
    ev("pr:7:opened", "2026-01-01T00:00:00Z", "pr_opened", "7", "alice", title="Add cache"),
    ev("issue:3:opened", "2026-01-01T01:00:00Z", "issue_opened", "3", "carol", title="Bug"),
    ev("c1", "2026-01-02T00:00:00Z", "commit", "aaaaaaaaaaaa", "dave", files=["src/x.py"], authority=4),
    ev("pr:7:review:1", "2026-01-03T00:00:00Z", "pr_review", "7", "erin", title="[APPROVED]", parent_id="pr:7"),
    ev("pr:7:merged", "2026-01-04T00:00:00Z", "pr_merged", "7", "bob", title="Add cache", authority=3),
    ev("c2", "2026-01-04T00:00:00Z", "commit", "bbbbbbbbbbbb", "frank", files=["src/x.py"], parent_id="pr:7",
       authority=4),
    ev("issue:3:closed", "2026-01-05T00:00:00Z", "issue_closed", "3", "bob", title="Bug", parent_id="issue:3"),
])
NS = {"aaaaaaaaaaaa": [("A", "src/x.py")], "bbbbbbbbbbbb": [("D", "src/x.py")]}


def lookup_all():
    lk = MetadataLookup(lambda sha: NS[sha])
    for e in EVENTS:
        lk.ingest(e)
    return lk


def text(lk, q, as_of):
    return lk.render(q, as_of)


def test_lookup_pr_status_and_merger_respect_as_of():
    lk = lookup_all()
    t, ids = text(lk, "Is PR #7 open, merged, or closed? Who merged PR #7?", "2026-01-02T00:00:00Z")
    assert "PR #7 status as of 2026-01-02T00:00:00Z: open" in t and "opened by alice" in t
    assert "merged" not in t
    assert "bob" not in t and "erin" not in t  # merge and approval are after as_of
    assert ids == ["pr:7:opened"]
    t, ids = text(lk, "Who merged PR #7?", "2026-01-04T00:00:00Z")
    assert "status as of 2026-01-04T00:00:00Z: merged" in t and "merged by bob" in t and "approved by erin" in t
    assert "pr:7:merged" in ids and "pr:7:review:1" in ids


def test_lookup_issue_status_respects_as_of():
    lk = lookup_all()
    assert "Issue #3 status as of 2026-01-04T23:59:59Z: open" in text(lk, "is issue #3 open?", "2026-01-04T23:59:59Z")[0]
    t, ids = text(lk, "is issue #3 open?", "2026-01-05T00:00:00Z")
    assert "closed" in t and "issue:3:closed" in ids


def test_lookup_path_author_and_deleter_respect_as_of():
    lk = lookup_all()
    q = "Who authored the commit that deleted `src/x.py` from main?"
    t, ids = text(lk, q, "2026-01-03T00:00:00Z")
    assert "authored by dave" in t and "deleted" not in t and ids == ["c1"]
    t, ids = text(lk, q, "2026-01-04T00:00:00Z")
    assert "deleted from main by commit bbbbbbbbbb authored by frank" in t and "c2" in ids
    # file existence is out of scope: no path facts unless the question asks who
    assert text(lk, "Does `src/x.py` exist on main?", "2026-01-04T00:00:00Z") == ("", [])
    assert text(lk, "What does the project use for caching?", "2026-01-04T00:00:00Z") == ("", [])


def test_lookup_only_sees_ingested_events():
    lk = MetadataLookup()
    for e in EVENTS[:2]:
        lk.ingest(e)
    t, _ = text(lk, "Who merged PR #7?", "2030-01-01T00:00:00Z")  # far-future as_of, merge not ingested yet
    assert "open" in t and "bob" not in t


def test_reconciled_context_includes_lookup_and_nolookup_does_not():
    on = ReconciledMemory(fake_client(), lookup=MetadataLookup())
    off = ReconciledMemory(fake_client(), name="5_reconciled_nolookup")
    for e in EVENTS:
        on.ingest(e)
        off.ingest(e)
    b = on.context_for("Who merged PR #7?", "2026-01-04T00:00:00Z")
    assert "merged by bob" in b.text and "pr:7:merged" in b.source_event_ids
    assert "bob" not in off.context_for("Who merged PR #7?", "2026-01-04T00:00:00Z").text
    assert off.name == "5_reconciled_nolookup" and on.name == "5_reconciled"


# ---------------------------------------------------------------- verifier scope
E = ev("issue:9:opened", "2026-01-01T00:00:00Z", "issue_opened", "9", "u",
       title="Switch DB", body="We will use postgres. It replaces sqlite for production deployments.")
C = Claim(rtype="decision", entity="database", attribute="production", value="postgres replaces sqlite",
          evidence_span="We will use postgres.")


def _verify_request(scope):
    client = fake_client(supported=True)
    assert verify(C, E, client, scope=scope) == (True, "text_entailed")
    (system, user), = [c for c in client.backend.calls]
    return system, user


def test_verify_scope_span_sends_only_the_span():
    system, user = _verify_request("span")
    assert ENTAIL_SYSTEM.startswith(system) and "replaces sqlite for production" not in user


def test_verify_scope_event_sends_the_event_text():
    system, user = _verify_request("event")
    assert ENTAIL_SYSTEM_EVENT.startswith(system) and "replaces sqlite for production deployments" in user
    assert 'Quoted span: "We will use postgres."' in user


def test_verify_scope_keeps_verbatim_span_check_and_rejects_bad_scope():
    bad = C.model_copy(update={"evidence_span": "We will use mysql."})
    for scope in ("span", "event"):
        assert verify(bad, E, fake_client(), scope=scope) == (False, "span_not_found")
    with pytest.raises(ValueError):
        verify(C, E, fake_client(), scope="paragraph")


def test_verify_event_scope_truncates_long_events():
    long = E.model_copy(update={"body": E.body + " x" * 10_000})
    client = fake_client()
    verify(C, long, client, scope="event", max_event_chars=500)
    user = client.backend.calls[0][1]
    assert "[truncated]" in user and len(user) < 1000


def test_pipeline_passes_verify_scope():
    for scope in ("span", "event"):
        m = ReconciledMemory(fake_client(), verify_scope=scope)
        m.ingest(E.model_copy(update={"body": "FACT db=postgres"}))
        calls = [c for c in m.client.backend.calls if c[0].startswith("Decide whether the")]
        assert calls and all(("<event>" in u) == (scope == "event") for _, u in calls)


# ---------------------------------------------------------------- citation post-check
from pmem.qa.citations import check_citations  # noqa: E402


def test_citation_postcheck_keeps_only_context_event_ids():
    ctx = ["pr:7:merged", "c1"]
    r = check_citations(["pr:7:merged", "docs.preview_workflow.status", "c9", "pr:7:merged"], ctx)
    assert r["cited"] == ["pr:7:merged"] and r["cited_dropped"] == ["docs.preview_workflow.status", "c9"]
    assert r["citations_invalid"] is False


def test_citation_postcheck_normalizes_copied_header_only_to_context_ids():
    ctx = ["pr:7:merged"]
    r = check_citations(["[pr:7:merged | 2026-01-04T00:00:00Z | pr_merged | bob]", "pr:8:merged | 2026 | x"], ctx)
    assert r["cited"] == ["pr:7:merged"] and r["cited_normalized"] == 1 and r["cited_dropped"] == ["pr:8:merged | 2026 | x"]


def test_citation_postcheck_flags_when_nothing_survives_and_never_invents():
    r = check_citations(["minijinja.contrib_path.status", "r000012"], ["c1"])
    assert r == {"cited": [], "cited_dropped": ["minijinja.contrib_path.status", "r000012"], "cited_normalized": 0,
                 "citations_invalid": True}
    assert check_citations([], ["c1"])["citations_invalid"] is False  # no citation is not an invalid citation


def test_record_contexts_put_event_ids_first():
    m = ReconciledMemory(fake_client(), lookup=MetadataLookup())
    for e in EVENTS:
        m.ingest(e)
    m.ingest(E.model_copy(update={"body": "FACT db=postgres"}))
    t = m.context_for("what database? who merged PR #7?", "2026-01-05T00:00:00Z").text
    rec_lines = [l for l in t.splitlines() if l.startswith("- ")]
    assert rec_lines and all(l.startswith("- [events: ") for l in rec_lines)
    assert "Cite only those event_ids" in t and "r0000" not in t


# ---------------------------------------------------------------- 3L: RAG + the same lookup
def test_rag_lookup_prepends_same_facts_and_respects_as_of():
    from pmem.baselines.base import ContextBundle
    from pmem.baselines.rag_lookup import RAGLookup

    class StubRAG:
        def ingest(self, e):
            pass

        def context_for(self, q, as_of):
            return ContextBundle("[c1 | ts | commit | dave]\nchunk", ["c1"], 5)

    m = RAGLookup(StubRAG(), MetadataLookup())
    five = ReconciledMemory(fake_client(), lookup=MetadataLookup())
    for e in EVENTS:
        m.ingest(e)
        five.lookup.ingest(e)
    early = m.context_for("Who merged PR #7?", "2026-01-02T00:00:00Z")
    assert "bob" not in early.text and early.text.startswith("Deterministic lookup")
    late = m.context_for("Who merged PR #7?", "2026-01-04T00:00:00Z")
    assert late.text.startswith(five.lookup.render("Who merged PR #7?", "2026-01-04T00:00:00Z")[0])
    assert "merged by bob" in late.text and late.source_event_ids[-1] == "c1" and "pr:7:merged" in late.source_event_ids
    assert m.context_for("unrelated question", "2026-01-04T00:00:00Z").text.startswith("[c1")
