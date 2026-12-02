"""Scaling changes for long windows: capped entity-key list, parallel verify/relate, thread-safe client."""

from concurrent.futures import ThreadPoolExecutor

from fakes import fake_client
from pmem.events.schema import Event
from pmem.events.store import assign_seq
from pmem.memory.extract import build_messages, select_keys
from pmem.memory.pipeline import ReconciledMemory


def ev(i, body, ts=None):
    return Event(event_id=f"c{i}", repo="o/r", ts=ts or f"2026-01-{i + 1:02d}T00:00:00Z", kind="issue_opened",
                 source_id=str(i), actor="u", authority=3, title=f"t{i}", body=body)


def test_key_list_unchanged_below_cap_and_capped_above():
    e = ev(1, "We move the openapi schema generation to msgspec")
    few = ["a.b", "openapi.schema"]
    assert select_keys(few, e, 200) == few
    keys = [f"k{i}.x" for i in range(500)] + ["openapi.schema_generation", "msgspec.backend"]
    sel = select_keys(keys, e, 50)
    assert len(sel) == 50 and sel[:2] == ["openapi.schema_generation", "msgspec.backend"]  # 3 shared tokens, then 1
    assert sel[2:] == [f"k{i}.x" for i in range(499, 451, -1)]  # filled with the most recent keys
    assert "k0.x" not in build_messages(e, keys, 50)[0]["content"]


def run(workers):
    m = ReconciledMemory(fake_client(), workers=workers)
    evs = assign_seq([ev(i, f"FACT db=v{i % 3} FACT cache=c{i % 2}") for i in range(12)])
    for e in evs:
        m.ingest(e)
    return [(r["decision"], r["candidate_id"], r["relation"], r["agreement"]) for r in m.store.audit_rows()], \
        [(r.record_id, r.value, r.status) for r in m.store.current(("active", "proposed", "flagged", "superseded"))]


def test_parallel_reconciliation_matches_sequential():
    assert run(1) == run(4)


def test_client_is_thread_safe_and_counts_spend():
    c = fake_client()
    msgs = [[{"role": "user", "content": f"q{i}"}] for i in range(40)]
    with ThreadPoolExecutor(8) as p:
        list(p.map(lambda m: c.complete(m, tag="t", json_schema={"properties": {"supported": {}}}), msgs + msgs))
    rows = c.db.execute("SELECT COUNT(*), SUM(cached) FROM usage").fetchone()
    assert rows[0] == 80 and abs(c._inflight) < 1e-9
    assert abs(c.spent() - sum(r[0] for r in c.db.execute("SELECT cost_usd FROM usage WHERE cached=0"))) < 1e-12


def test_candidate_cap_keeps_newest_exact_matches():
    from pmem.memory.candidates import candidates
    from pmem.memory.extract import Claim
    from pmem.memory.schema import Record
    from pmem.memory.store import MemoryStore

    st = MemoryStore()
    for i in range(8):
        st.add(Record(record_id=st.new_id(), repo="r", rtype="decision", entity="db", attribute="choice", value=f"v{i}",
                      status="active", confidence=1.0, authority=3, valid_from="2026-01-01T00:00:00Z", created_seq=i,
                      created_ts="2026-01-01T00:00:00Z"), f"e{i}", "s", True, i)
    c = Claim(rtype="decision", entity="db", attribute="choice", value="x", evidence_span="s")
    assert len(candidates(st, c)) == 8
    assert [r.value for r in candidates(st, c, cap=3)] == ["v7", "v6", "v5"]
    st2 = {}
    candidates(st, c, cap=3, stats=st2)
    assert st2 == {"capped": True}
    candidates(st, c, cap=10, stats=st2)
    assert st2 == {"capped": False}
