import json

import numpy as np

import pmem.baselines.rag as rag_mod
from pmem.baselines.rag import RAG, chunk_event
from pmem.events.schema import Event
from pmem.llm import BackendResponse, LLMClient
from pmem.memory.extract import extract

CFG = {"llm": {"model": "m", "budget_usd": 1.0, "budget_scope": "t", "no_sampling_params": ["m"]},
       "pricing": {"m": {"input": 1.0, "output": 2.0}}}


def ev(i, ts, body):
    return Event(event_id=i, repo="o/r", ts=ts, kind="comment", source_id="1", actor="a", authority=1, body=body)


def fake_embed(texts, model=None, query=False):
    out = []
    for t in texts:
        v = np.zeros(384, dtype=np.float32)
        for w in t.lower().split():
            v[hash(w) % 384] += 1
        out.append(v / (np.linalg.norm(v) or 1))
    return np.array(out)


def test_rag_never_returns_future_events(monkeypatch):
    monkeypatch.setattr(rag_mod, "embed", fake_embed)
    r = RAG(top_k=8, budget_tokens=2000)
    r.ingest(ev("old", "2026-01-01T00:00:00Z", "we use sqlite database"))
    r.ingest(ev("new", "2026-03-01T00:00:00Z", "we switched database to postgres database"))
    ctx = r.context_for("which database", "2026-02-01T00:00:00Z")
    assert ctx.source_event_ids == ["old"] and "postgres" not in ctx.text
    ctx2 = r.context_for("which database", "2026-03-01T00:00:00Z")
    assert set(ctx2.source_event_ids) == {"old", "new"}


def test_chunks_respect_size():
    e = ev("big", "2026-01-01T00:00:00Z", "x" * 5000)
    chunks = chunk_event(e, chunk_tokens=400)
    from pmem.baselines.base import CHARS_PER_TOKEN
    limit = int(400 * CHARS_PER_TOKEN)
    assert all(len(c) <= limit for c in chunks) and all(c.startswith("[big |") for c in chunks)
    assert sum(len(c.split("\n", 1)[1]) for c in chunks) == 5000


class SeqBackend:
    def __init__(self, texts):
        self.texts = list(texts)
        self.calls = 0

    def call(self, **kw):
        self.calls += 1
        return BackendResponse(self.texts.pop(0), 10, 5, "end_turn")


def test_extract_retries_once_then_rejects():
    good = json.dumps({"claims": [{"rtype": "decision", "entity": "db", "attribute": "choice", "value": "sqlite",
                                   "evidence_span": "use sqlite"}]})
    c = LLMClient(CFG, backend=SeqBackend(["not json", good]), db_path=":memory:")
    claims, info = extract(c, ev("e1", "2026-01-01T00:00:00Z", "we use sqlite"), [])
    assert [x.entity for x in claims] == ["db"] and not info["rejected"]
    c2 = LLMClient(CFG, backend=SeqBackend(["bad", '{"claims": [{"rtype": "oops"}]}']), db_path=":memory:")
    claims, info = extract(c2, ev("e2", "2026-01-01T00:00:00Z", "x"), [])
    assert claims == [] and info["rejected"]
