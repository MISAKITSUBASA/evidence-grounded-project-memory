#!/usr/bin/env python
"""Estimate the LLM cost of replaying config (5) ingestion after a code change, without calling the API.

Works on a COPY of the LLM cache: hits are served as usual; a miss is not sent. It returns a neutral stand-in
(relate: unrelated, verify: supported, extract: no claims) and is counted and priced at its estimated input tokens
(CHARS_PER_TOKEN) plus the measured mean output tokens of that tag. Stand-ins steer later steps differently than real
answers would, so this is an estimate, not a bound.

    python scripts/dry_run_cost.py --repo python-sdk --window eval [--max-seq N] [--fixes F1,F2,F3,F4]
    python scripts/dry_run_cost.py --synth proj2 --variants full,A_llm_only
"""
import argparse
import json
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

from pmem.baselines.base import CHARS_PER_TOKEN
from pmem.events.store import EventStore
from pmem.llm import BackendResponse, LLMClient, load_config, price

OUT_TOK = {"relate": 22, "verify": 9, "extract": 120, "answer": 80, "judge": 10}


class DryBackend:
    def __init__(self):
        self.misses = Counter()
        self.est_in = Counter()

    def call(self, *, model, system, messages, max_tokens, temperature, json_schema, effort):
        props = (json_schema or {}).get("properties", {})
        tag = ("relate" if "relation" in props else "verify" if "supported" in props else
               "extract" if "claims" in props else "judge" if "label" in props else "answer")
        self.misses[tag] += 1
        self.est_in[tag] += int((len(json.dumps(messages)) + len(system or "")) / CHARS_PER_TOKEN)
        text = {"relate": {"relation": "unrelated"}, "verify": {"supported": True}, "extract": {"claims": []},
                "judge": {"label": "incorrect"}}.get(tag, {"answer": "unknown", "evidence_event_ids": [], "unknown": True})
        return BackendResponse(json.dumps(text), 0, 0, "end_turn")


def estimate(cfg, dry):
    model = cfg["llm"]["model"]
    # priced per call (mean input), so the long-context tier applies per request as it would when billed
    per = {t: round(dry.misses[t] * price(cfg, model, dry.est_in[t] // max(dry.misses[t], 1), OUT_TOK.get(t, 50)), 4)
           for t in dry.misses}
    return {"misses": dict(dry.misses), "est_usd": per, "total_usd": round(sum(per.values()), 4)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo")
    ap.add_argument("--window", default="eval")
    ap.add_argument("--max-seq", type=int)
    ap.add_argument("--fixes")
    ap.add_argument("--synth")
    ap.add_argument("--variants", default="full")
    ap.add_argument("--max-events", type=int, default=100)
    a = ap.parse_args()
    cfg = load_config()
    if a.fixes is not None:
        cfg["rule_fixes"] = [f for f in a.fixes.split(",") if f]
    tmp = Path(tempfile.mkdtemp()) / "llm.sqlite"
    src = sqlite3.connect(cfg["llm"].get("cache_path", "data/cache/llm.sqlite"))
    dst = sqlite3.connect(tmp)
    src.backup(dst)
    dst.close()
    dry = DryBackend()
    client = LLMClient(cfg, backend=dry, db_path=tmp, run_id="dry-run")
    import run_eval
    if a.repo:
        rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == a.repo)
        w = rc[a.window]
        evs = EventStore(Path("data/events") / f"{a.repo}.sqlite").by_seq_range(rc["name"], w["start_seq"],
                                                                              w["end_seq"] + 1, rc["fetched_at"])
        if a.max_seq:
            evs = [e for e in evs if e.seq <= a.max_seq]
        system = run_eval.make_systems(["5"], client, cfg, None, 6)["5_reconciled"]()
        for e in evs:
            system.ingest(e)
        res = {a.repo: estimate(cfg, dry)}
    else:
        import run_synth
        from pmem.memory.pipeline import ReconciledMemory
        from pmem.memory.stream import ClaimStream
        from pmem.synth.generate import load
        evs = load(Path("data/synth") / f"{a.synth}.jsonl")[: a.max_events]
        emb_sys = run_eval.make_systems(["4"], client, cfg)  # noqa: F841 (warms nothing; keeps imports uniform)
        from pmem.embed import embed
        emb = lambda t, query=False: embed(t, cfg["embedding_model"], query=query)  # noqa: E731
        res = {}
        for name, kw in run_synth.variants():
            if a.variants != "all" and name not in a.variants.split(","):
                continue
            before_m, before_i = Counter(dry.misses), Counter(dry.est_in)
            m = ReconciledMemory(client, ClaimStream(client), embed_fn=emb, repo=f"synth/{a.synth}",
                                 candidate_cap=cfg.get("relate_candidate_cap"), rule_fixes=cfg.get("rule_fixes"), **kw)
            for se in evs:
                m.ingest(se.event)
            d = DryBackend()
            d.misses, d.est_in = dry.misses - before_m, dry.est_in - before_i
            res[name] = estimate(cfg, d)
        res["all_variants"] = estimate(cfg, dry)
    print(json.dumps(res, indent=1))
    shutil.rmtree(tmp.parent, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
