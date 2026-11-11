import json

import pytest

from pmem.llm import BackendResponse, BudgetExceeded, LLMClient, LLMRefusal, load_dotenv, price

CFG = {
    "llm": {"model": "m", "budget_usd": 1.0, "budget_scope": "t", "no_sampling_params": ["m"]},
    "pricing": {"m": {"input": 1.0, "output": 2.0, "long_context_threshold": 1000, "input_long": 10.0, "output_long": 20.0}},
}


class Fake:
    def __init__(self, text='{"a": 1}', it=100, ot=50, stop="end_turn"):
        self.calls = []
        self.text, self.it, self.ot, self.stop = text, it, ot, stop

    def call(self, **kw):
        self.calls.append(kw)
        return BackendResponse(self.text, self.it, self.ot, self.stop)


def mk(backend, cfg=CFG):
    return LLMClient(cfg, backend=backend, db_path=":memory:", run_id="r1")


MSG = [{"role": "user", "content": "hi"}]


def test_cache_hit_and_usage_log():
    f = Fake()
    c = mk(f)
    r1 = c.complete(MSG, tag="extract", json_schema={"type": "object"})
    r2 = c.complete(MSG, tag="extract", json_schema={"type": "object"})
    assert len(f.calls) == 1 and not r1.cached and r2.cached
    assert r1.parsed == {"a": 1} and r2.parsed == {"a": 1}
    assert r1.cost_usd == pytest.approx((100 * 1 + 50 * 2) / 1e6)
    u = c.usage_summary()["extract"]
    assert u["calls"] == 2 and u["cache_hits"] == 1 and u["cost_usd"] == pytest.approx(r1.cost_usd)
    assert c.spent() == pytest.approx(r1.cost_usd)  # cache hits cost nothing


def test_seed_and_temperature_in_key_but_temperature_not_sent():
    f = Fake()
    c = mk(f)
    c.complete(MSG, tag="relate", temperature=0.7, seed=1)
    c.complete(MSG, tag="relate", temperature=0.7, seed=2)
    c.complete(MSG, tag="relate", temperature=0.0, seed=1)
    assert len(f.calls) == 3
    assert all(call["temperature"] is None for call in f.calls)  # model "m" rejects sampling params


def test_budget_blocks_before_call():
    f = Fake(it=400_000, ot=0)
    cfg = {**CFG, "llm": {**CFG["llm"], "budget_usd": 0.5}}
    c = mk(f, cfg)
    c.complete(MSG, tag="x", max_tokens=10)  # costs 400k*10/1e6 = 4.0 (long-context rate)
    with pytest.raises(BudgetExceeded):
        c.complete([{"role": "user", "content": "other"}], tag="x", max_tokens=10)
    assert len(f.calls) == 1


def test_refusal_raises_and_is_not_cached():
    f = Fake(stop="refusal", text="")
    c = mk(f)
    with pytest.raises(LLMRefusal):
        c.complete(MSG, tag="x")
    with pytest.raises(LLMRefusal):
        c.complete(MSG, tag="x")
    assert len(f.calls) == 2


def test_price_long_context():
    assert price(CFG, "m", 2000, 0) == pytest.approx(2000 * 10 / 1e6)


def test_dotenv_does_not_override(tmp_path, monkeypatch):
    p = tmp_path / ".env"
    p.write_text("export FOO_TEST_KEY='abc'\nBAR_TEST_KEY=1\n")
    monkeypatch.setenv("BAR_TEST_KEY", "keep")
    monkeypatch.delenv("FOO_TEST_KEY", raising=False)
    load_dotenv(p)
    import os
    assert os.environ["FOO_TEST_KEY"] == "abc" and os.environ["BAR_TEST_KEY"] == "keep"
