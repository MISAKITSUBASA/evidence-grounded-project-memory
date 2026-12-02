"""The only LLM entry point (PROJECT_GUIDE.md §6.1).

* vendor-neutral ``complete(...)``; the Anthropic backend is one implementation
* SQLite disk cache keyed on (model, system, messages, temperature, max_tokens, seed, json_schema, effort)
* usage log: one row per call (tag, tokens, cost, latency, cache hit) -> cost metrics come from here
* hard budget: raises ``BudgetExceeded`` *before* a call that could push spend over the cap
* API key only from the environment (``ANTHROPIC_API_KEY``); ``load_dotenv`` may populate it from a
  git-ignored ``.env`` the user wrote themselves.

Sampling note: some models (e.g. claude-haiku-5-5) reject non-default ``temperature``. For those the
temperature is *not sent*; it is still part of the cache key, so "temperature 0" calls share a cache entry
and sampled calls are distinguished by ``seed``.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "default.yaml"


class BudgetExceeded(RuntimeError):
    pass


class LLMRefusal(RuntimeError):
    pass


@dataclass
class Result:
    text: str
    parsed: Any
    input_tokens: int
    output_tokens: int
    cost_usd: float
    cached: bool
    latency_s: float
    model: str
    stop_reason: str | None


@dataclass
class BackendResponse:
    text: str
    input_tokens: int
    output_tokens: int
    stop_reason: str | None


class Backend(Protocol):
    def call(
        self, *, model: str, system: str | None, messages: list[dict], max_tokens: int,
        temperature: float | None, json_schema: dict | None, effort: str | None,
    ) -> BackendResponse: ...


class AnthropicBackend:
    def __init__(self, max_retries: int = 5):
        import anthropic

        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Set it in your own terminal or in the git-ignored .env file "
                "(never paste it into chat)."
            )
        self.client = anthropic.Anthropic(api_key=key, max_retries=max_retries)  # SDK retries 429/5xx w/ backoff

    def call(self, *, model, system, messages, max_tokens, temperature, json_schema, effort):
        kwargs: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system:
            kwargs["system"] = system
        if temperature is not None:
            kwargs["temperature"] = temperature
        oc: dict[str, Any] = {}
        if effort:
            oc["effort"] = effort
        if json_schema:
            oc["format"] = {"type": "json_schema", "schema": json_schema}
        if oc:
            kwargs["output_config"] = oc
        r = self.client.messages.create(**kwargs)
        text = "".join(b.text for b in r.content if b.type == "text")
        return BackendResponse(text, r.usage.input_tokens, r.usage.output_tokens, r.stop_reason)


def count_tokens(text: str, model: str) -> int:
    """Exact input-token count of ``text`` as one user message (free endpoint, not billed, not budgeted)."""
    import anthropic

    c = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    base = c.messages.count_tokens(model=model, messages=[{"role": "user", "content": "x"}]).input_tokens
    return c.messages.count_tokens(model=model, messages=[{"role": "user", "content": text or "x"}]).input_tokens - base + 1


def load_config(path: Path | str = DEFAULT_CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text())


def load_dotenv(path: Path | str = ".env") -> None:
    """Populate unset env vars from a KEY=VALUE file. Never prints values."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().removeprefix("export ").strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def price(cfg: dict, model: str, input_tokens: int, output_tokens: int) -> float:
    p = cfg["pricing"][model]
    long_ = input_tokens > p.get("long_context_threshold", 10**12)
    pin = p["input_long"] if long_ else p["input"]
    pout = p["output_long"] if long_ else p["output"]
    return (input_tokens * pin + output_tokens * pout) / 1e6


SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, model TEXT, response TEXT, input_tokens INTEGER,
                                  output_tokens INTEGER, stop_reason TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS usage (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, run_id TEXT, scope TEXT, tag TEXT,
                                  model TEXT, input_tokens INTEGER, output_tokens INTEGER, cost_usd REAL,
                                  latency_s REAL, cached INTEGER, cache_key TEXT);
"""


class LLMClient:
    def __init__(
        self,
        cfg: dict | None = None,
        *,
        backend: Backend | None = None,
        db_path: Path | str | None = None,
        run_id: str = "default",
    ):
        self.cfg = cfg or load_config()
        llm = self.cfg["llm"]
        self.model = llm["model"]
        self.budget = float(llm["budget_usd"])
        self.scope = llm.get("budget_scope", "default")
        self.no_sampling = set(llm.get("no_sampling_params", []))
        self.default_effort = llm.get("effort")
        self.run_id = run_id
        self._backend = backend
        path = str(db_path or llm.get("cache_path", "data/cache/llm.sqlite"))
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        # shared by worker threads (parallel relate/verify) and by other processes using the same cache file
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=120)
        self.db.executescript(SCHEMA)
        self._lock = threading.RLock()  # serializes cache/usage access and the budget gate
        self._inflight = 0.0  # worst-case cost of calls currently running in other threads

    @property
    def backend(self) -> Backend:
        if self._backend is None:
            self._backend = AnthropicBackend()
        return self._backend

    # ---------------------------------------------------------------- accounting
    def spent(self, scope: str | None = None) -> float:
        with self._lock:
            return self._spent(scope)

    def _spent(self, scope: str | None = None) -> float:
        r = self.db.execute(
            "SELECT COALESCE(SUM(cost_usd),0) FROM usage WHERE scope=? AND cached=0", (scope or self.scope,)
        ).fetchone()
        return float(r[0])

    def usage_summary(self, run_id: str | None = None) -> dict[str, dict]:
        q = ("SELECT tag, COUNT(*), SUM(cached), SUM(input_tokens), SUM(output_tokens), SUM(cost_usd*(1-cached)), "
             "AVG(latency_s) FROM usage")
        args: tuple = ()
        if run_id:
            q += " WHERE run_id=?"
            args = (run_id,)
        q += " GROUP BY tag"
        return {
            r[0]: {"calls": r[1], "cache_hits": r[2], "input_tokens": r[3], "output_tokens": r[4],
                   "cost_usd": round(r[5] or 0, 6), "mean_latency_s": round(r[6] or 0, 3)}
            for r in self.db.execute(q, args)
        }

    def _log(self, tag, model, it, ot, cost, lat, cached, key):
        with self._lock, self.db:
            self.db.execute(
                "INSERT INTO usage (ts, run_id, scope, tag, model, input_tokens, output_tokens, cost_usd, latency_s, "
                "cached, cache_key) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (dt.datetime.now(dt.timezone.utc).isoformat(), self.run_id, self.scope, tag, model, it, ot, cost, lat,
                 int(cached), key),
            )

    # ---------------------------------------------------------------- main entry
    def complete(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        seed: int = 0,
        json_schema: dict | None = None,
        tag: str,
        system: str | None = None,
        effort: str | None = None,
    ) -> Result:
        model = model or self.model
        effort = effort or self.default_effort
        key_obj = {"model": model, "system": system, "messages": messages, "temperature": temperature,
                   "max_tokens": max_tokens, "seed": seed, "json_schema": json_schema, "effort": effort}
        key = hashlib.sha256(json.dumps(key_obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

        with self._lock:
            row = self.db.execute(
                "SELECT response, input_tokens, output_tokens, stop_reason FROM cache WHERE key=?", (key,)
            ).fetchone()
        if row:
            text, it, ot, stop = row
            cost = price(self.cfg, model, it, ot)
            self._log(tag, model, it, ot, cost, 0.0, True, key)
            return Result(text, _parse(text, json_schema), it, ot, cost, True, 0.0, model, stop)

        # Budget gate: worst case of this call must fit.
        est_in = len(json.dumps(messages)) // 3 + len(system or "") // 3
        worst = price(self.cfg, model, est_in, max_tokens)
        with self._lock:
            spent = self._spent() + self._inflight
            if spent + worst > self.budget:
                raise BudgetExceeded(
                    f"budget {self.budget:.2f} USD (scope={self.scope}) would be exceeded: spent {spent:.4f} "
                    f"(incl. in-flight worst cases), worst case of next call {worst:.4f}"
                )
            self._inflight += worst
        try:
            r = self._call(model, system, messages, max_tokens, temperature, json_schema, effort)
        finally:
            with self._lock:
                self._inflight -= worst
        return self._finish(r, tag, model, key, json_schema)

    def _call(self, model, system, messages, max_tokens, temperature, json_schema, effort):
        t0 = time.time()
        r = self.backend.call(
            model=model, system=system, messages=messages, max_tokens=max_tokens,
            temperature=None if model in self.no_sampling else temperature,
            json_schema=json_schema, effort=effort,
        )
        r.latency_s = time.time() - t0  # type: ignore[attr-defined]
        return r

    def _finish(self, r, tag, model, key, json_schema) -> Result:
        lat = getattr(r, "latency_s", 0.0)
        cost = price(self.cfg, model, r.input_tokens, r.output_tokens)
        self._log(tag, model, r.input_tokens, r.output_tokens, cost, lat, False, key)
        if r.stop_reason == "refusal":
            raise LLMRefusal(f"model refused (tag={tag})")
        if r.stop_reason != "max_tokens":  # never cache truncated output
            with self._lock, self.db:
                self.db.execute(
                    "INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?,?,?)",
                    (key, model, r.text, r.input_tokens, r.output_tokens, r.stop_reason,
                     dt.datetime.now(dt.timezone.utc).isoformat()),
                )
        return Result(r.text, _parse(r.text, json_schema), r.input_tokens, r.output_tokens, cost, False, lat, model,
                      r.stop_reason)


def _parse(text: str, schema: dict | None) -> Any:
    if not schema:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None
