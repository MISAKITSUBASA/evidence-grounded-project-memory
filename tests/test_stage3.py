import numpy as np
import pytest

import pmem.baselines.rag as rag_mod
from fakes import fake_client
from pmem.baselines.append_only import AppendOnly
from pmem.baselines.full_context import FullContext
from pmem.baselines.no_memory import NoMemory
from pmem.baselines.rag import RAG
from pmem.baselines.rolling_summary import RollingSummary
from pmem.eval.run import run
from pmem.events.schema import Event
from pmem.events.store import assign_seq
from pmem.memory.stream import ClaimStream
from pmem.qa.judge import grade, string_grade
from pmem.qa.questions import PreviousAnswer, Question


def ev(i, ts, body, kind="comment"):
    return Event(event_id=i, repo="o/r", ts=ts, kind=kind, source_id="1", actor="a", authority=2, body=body)


def fake_embed(texts, model=None, query=False):
    out = []
    for t in texts:
        v = np.zeros(384, dtype=np.float32)
        for w in t.lower().split():
            v[hash(w) % 384] += 1
        out.append(v / (np.linalg.norm(v) or 1))
    return np.array(out)


EVENTS = assign_seq([
    ev("e1", "2026-01-01T00:00:00Z", "We decided. FACT db=sqlite"),
    ev("e2", "2026-01-02T00:00:00Z", "chat"),
    ev("e3", "2026-03-01T00:00:00Z", "Switching. FACT db=postgres FACT secret=later"),
])
CP = "2026-02-01T00:00:00Z"


def systems(client):
    return [NoMemory(), FullContext(1000), RollingSummary(client, every=2), RAG(), AppendOnly(ClaimStream(client), embed_fn=fake_embed)]


@pytest.mark.parametrize("idx", range(5))
def test_time_isolation_every_config(idx, monkeypatch):
    """A fact that appears only after the checkpoint must never be in any configuration's context."""
    monkeypatch.setattr(rag_mod, "embed", fake_embed)
    s = systems(fake_client())[idx]
    for e in EVENTS:  # even if a system has ingested future events, as_of filtering must hide them
        s.ingest(e)
    ctx = s.context_for("which db does the project use", CP)
    assert "postgres" not in ctx.text and "secret" not in ctx.text
    assert "e3" not in ctx.source_event_ids


def test_rolling_summary_folds_pending_events_at_question_time():
    c = fake_client()
    s = RollingSummary(c, every=20)
    s.ingest(EVENTS[0])
    ctx = s.context_for("db?", CP)
    assert "sqlite" in ctx.text


def test_full_context_truncates_oldest():
    s = FullContext(max_tokens=60)
    for e in EVENTS:
        s.ingest(e)
    ctx = s.context_for("q", "2026-12-01T00:00:00Z")
    assert ctx.truncated and ctx.source_event_ids[-1] == "e3" and "e1" not in ctx.source_event_ids


def Q(**kw):
    base = dict(qid="q", checkpoint=CP, category="workflow", question="status?", answer="merged",
                previous_answers=[PreviousAnswer(value="open", valid_until=CP)], answer_changed=True,
                label_source="auto_git")
    return Question(**{**base, **kw})


def test_string_grading():
    q = Q()
    assert string_grade(q, "It was merged.") == "correct"
    assert string_grade(q, "open") == "stale"
    assert string_grade(q, "It was reopened") is None  # word boundary: 'reopened' is not 'open'
    assert string_grade(q, "was open, now merged") is None
    q2 = Q(answer="closed without merging", previous_answers=[])
    assert string_grade(q2, "Closed without merging") == "correct"
    assert grade(None, q, {"answer": "unknown", "unknown": True, "evidence_event_ids": []}) == ("abstain", "unknown_flag")
    assert grade(None, q, None)[0] == "incorrect"


def test_decision_questions_go_to_llm_judge():
    c = fake_client()
    q = Q(category="decision", label_source="manual", answer="postgres", previous_answers=[])
    assert grade(c, q, {"answer": "postgres", "unknown": False}) == ("incorrect", "llm")  # fake judge says incorrect


def test_run_writes_results_and_never_answers_from_future(tmp_path, monkeypatch):
    monkeypatch.setattr(rag_mod, "embed", fake_embed)
    c = fake_client()
    q = Q(question="which db", answer="sqlite", previous_answers=[], answer_changed=False, checkpoint=CP,
          checkpoint_seq=1, category="impl_status")
    mk = {"0_no_memory": NoMemory, "1_full_context": lambda: FullContext(1000),
          "2_rolling_summary": lambda: RollingSummary(c, every=2), "3_rag": RAG,
          "4_append_only": lambda: AppendOnly(ClaimStream(c), embed_fn=fake_embed)}
    summ = run("t", "o/r", EVENTS, [q], mk, c, c, out_root=tmp_path, log=lambda m: None)
    assert (tmp_path / "t" / "summary.json").exists() and (tmp_path / "t" / "config.json").exists()
    # fake answerer echoes memory: every config with memory finds 'sqlite', none mentions postgres
    for name in ["1_full_context", "2_rolling_summary", "3_rag", "4_append_only"]:
        assert summ[name]["accuracy"] == 1.0, name
    assert summ["0_no_memory"]["accuracy"] == 0.0


def test_unknown_flag_with_substantive_answer_is_graded():
    q = Q(answer="no", previous_answers=[PreviousAnswer(value="yes", valid_until=CP)])
    assert grade(None, q, {"answer": "No. The file was removed.", "unknown": True})[0] == "correct"
    assert grade(None, q, {"answer": "Unknown", "unknown": True})[0] == "abstain"


def test_full_context_exact_count_trims_when_estimate_is_low():
    # estimate says it fits, exact counter says it is 20% larger: oldest events must be dropped until it fits
    evs = assign_seq([ev(f"e{i}", f"2026-01-{i + 1:02d}T00:00:00Z", "x" * 200) for i in range(10)])
    from pmem.baselines.base import est_tokens
    total_est = sum(est_tokens(f"[{e.event_id} | {e.ts} | {e.kind} | {e.actor}]\n{e.text()}") for e in evs)
    counter = lambda text: int(len(text) / 2.1 * 1.2)  # noqa: E731
    s = FullContext(max_tokens=total_est + 5, token_counter=counter)
    for e in evs:
        s.ingest(e)
    ctx = s.context_for("q", "2026-12-01T00:00:00Z")
    assert ctx.truncated and ctx.tokens <= total_est + 5 and ctx.tokens == counter(ctx.text)
    assert ctx.source_event_ids[-1] == "e9" and "e0" not in ctx.source_event_ids
    # without the counter the (too low) estimate keeps everything
    s2 = FullContext(max_tokens=total_est + 5)
    for e in evs:
        s2.ingest(e)
    assert not s2.context_for("q", "2026-12-01T00:00:00Z").truncated


def test_budget_counts_only_uncached_calls():
    c = fake_client()
    msg = [{"role": "user", "content": "hello"}]
    r1 = c.complete(msg, tag="t")
    for _ in range(3):
        assert c.complete(msg, tag="t").cached
    logged = c.db.execute("SELECT SUM(cost_usd) FROM usage").fetchone()[0]
    assert logged == pytest.approx(4 * r1.cost_usd)  # cache hits are logged with their token cost...
    assert c.spent() == pytest.approx(r1.cost_usd)  # ...but only the miss counts against the budget
