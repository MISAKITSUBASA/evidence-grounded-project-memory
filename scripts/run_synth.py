#!/usr/bin/env python
"""Stage 5: generate synthetic histories (no cost) and, optionally, run config (5) and its ablations on them.

    python scripts/run_synth.py --generate                      # data/synth/*.jsonl, seed from configs/default.yaml
    python scripts/run_synth.py --eval proj1 --max-events 100   # real LLM run, pilot scale

Variants: full (rules, tau=2/3, 3 samples), A_llm_only, B_no_verify, C_tau{0.4,0.6,0.8,1.0} with 5 samples.
"""
import argparse
import json
import sys
from pathlib import Path

from pmem.embed import embed
from pmem.llm import LLMClient, load_config, load_dotenv
from pmem.memory.pipeline import ReconciledMemory
from pmem.memory.stream import ClaimStream
from pmem.synth.generate import generate, load, write
from pmem.synth.score import score

OUT = Path("data/synth")


def variants():
    yield "full", dict(rule_mode="rules", verify_evidence=True, tau=2 / 3, n_samples=3)
    yield "A_llm_only", dict(rule_mode="llm_only", verify_evidence=True, tau=2 / 3, n_samples=3)
    yield "B_no_verify", dict(rule_mode="rules", verify_evidence=False, tau=2 / 3, n_samples=3)
    for t in (0.4, 0.6, 0.8, 1.0):
        yield f"C_tau{t}", dict(rule_mode="rules", verify_evidence=True, tau=t, n_samples=5)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--projects", type=int, default=6)
    ap.add_argument("--eval")
    ap.add_argument("--max-events", type=int, default=100)
    ap.add_argument("--variants", default="all")
    a = ap.parse_args()
    cfg = load_config()
    if a.generate:
        projects = generate(a.projects, seed=cfg.get("seed", 0))
        write(projects, OUT)
        print(json.dumps({k: len(v) for k, v in projects.items()}))
    if a.eval:
        if a.max_events > 100:
            print("refusing: synthetic runs above 100 events need the members' go-ahead", file=sys.stderr)
            return 2
        load_dotenv(".env")
        events = load(OUT / f"{a.eval}.jsonl")[: a.max_events]
        client = LLMClient(cfg, run_id=f"synth-{a.eval}")
        emb = lambda t, query=False: embed(t, cfg["embedding_model"], query=query)  # noqa: E731
        res = {}
        for name, kw in variants():
            if a.variants != "all" and name not in a.variants.split(","):
                continue
            m = ReconciledMemory(client, ClaimStream(client), embed_fn=emb, repo=f"synth/{a.eval}", **kw)
            for se in events:
                m.ingest(se.event)
            active = [(r.entity, r.value) for r in m.store.current(("active",))]
            res[name] = score(events, m.store.audit_rows(), active)
            res[name]["decisions"] = _counts(m.store.audit_rows())
            print(name, json.dumps(res[name]), file=sys.stderr)
        out = Path("results/synth")
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{a.eval}_ablations.json").write_text(json.dumps({"project": a.eval, "events": len(events),
                                                                   "spent_scope_usd": round(client.spent(), 6),
                                                                   "variants": res}, indent=2))
        print(json.dumps(res, indent=2))
    return 0


def _counts(rows):
    c = {}
    for r in rows:
        c[r["decision"]] = c.get(r["decision"], 0) + 1
    return c


if __name__ == "__main__":
    sys.exit(main())
