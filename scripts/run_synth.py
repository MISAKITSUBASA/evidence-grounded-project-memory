#!/usr/bin/env python
"""Stage 5: generate synthetic histories (no cost) and, optionally, run config (5) and its ablations on them.

    python scripts/run_synth.py --generate                      # data/synth/*.jsonl, seed from configs/default.yaml
    python scripts/run_synth.py --eval proj1 --max-events 100   # real LLM run, pilot scale
    python scripts/run_synth.py --eval proj1,proj2,proj3 --out results/ablations   # several projects + pooled table

Variants: full (rules, tau=2/3, 3 samples), A_llm_only, B_no_verify, C_tau{0.4,0.6,0.8,1.0} with 5 samples.
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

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
    ap.add_argument("--out", type=Path, default=Path("results/synth"))
    ap.add_argument("--stop-at", type=float, help="lower the budget cap for this run (USD, scope total)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="config override, e.g. relate_model=claude-sonnet-5-5 relate_samples=1 relate_effort=high")
    a = ap.parse_args()
    cfg = load_config()
    for kv in a.set:
        k, v = kv.split("=", 1)
        cfg[k] = yaml.safe_load(v)
    if a.generate:
        projects = generate(a.projects, seed=cfg.get("seed", 0))
        write(projects, OUT)
        print(json.dumps({k: len(v) for k, v in projects.items()}))
    if a.eval:
        if a.max_events > 100:
            print("refusing: synthetic runs above 100 events need the members' go-ahead", file=sys.stderr)
            return 2
        load_dotenv(".env")
        if a.stop_at is not None:
            cfg["llm"]["budget_usd"] = min(float(cfg["llm"]["budget_usd"]), a.stop_at)
        allres = {}
        for proj in a.eval.split(","):
            allres[proj] = run_project(proj, cfg, a)
        if len(allres) > 1 or a.out != Path("results/synth"):
            write_summary(allres, a.out)
    return 0


def run_project(proj, cfg, a):
    if True:
        events = load(OUT / f"{proj}.jsonl")[: a.max_events]
        client = LLMClient(cfg, run_id=f"synth-{proj}")
        emb = lambda t, query=False: embed(t, cfg["embedding_model"], query=query)  # noqa: E731
        res = {}
        for name, kw in variants():
            if a.variants != "all" and name not in a.variants.split(","):
                continue
            kw = dict(kw)
            if "relate_samples" in cfg:
                kw["n_samples"] = cfg["relate_samples"]
            m = ReconciledMemory(client, ClaimStream(client), embed_fn=emb, repo=f"synth/{proj}",
                                 candidate_cap=cfg.get("relate_candidate_cap"), rule_fixes=cfg.get("rule_fixes"),
                                 relate_model=cfg.get("relate_model"), relate_effort=cfg.get("relate_effort"), **kw)
            for se in events:
                m.ingest(se.event)
            active = [(r.entity, r.value) for r in m.store.current(("active",))]
            res[name] = score(events, m.store.audit_rows(), active)
            res[name]["decisions"] = _counts(m.store.audit_rows())
            print(name, json.dumps(res[name]), file=sys.stderr)
        out = a.out
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{proj}_ablations.json").write_text(json.dumps({"project": proj, "events": len(events),
                                                                "spent_scope_usd": round(client.spent(), 6),
                                                                "variants": res}, indent=2))
        return res


def write_summary(allres: dict, out: Path) -> None:
    """Pooled rates over projects (sums of counts) plus the per-project min-max of each rate."""
    names = list(next(iter(allres.values())).keys())
    rows = []
    for name in names:
        c = {}
        for res in allres.values():
            for k, v in res[name]["counts"].items():
                c[k] = c.get(k, 0) + v
        def rate(n, d):
            return round(n / d, 4) if d else None
        per = lambda key: [r[name][key] for r in allres.values() if r[name][key] is not None]  # noqa: E731
        rng = lambda key: f"{min(per(key)):.2f}-{max(per(key)):.2f}" if per(key) else ""  # noqa: E731
        rows.append({
            "variant": name, "projects": len(allres),
            "incorrect_overwrite_rate": rate(c["sup_wrong"], c["sup_total"]),
            "incorrect_overwrite_range": rng("incorrect_overwrite_rate"),
            "supersede_decisions": c["sup_total"],
            "missed_supersede_rate": rate(c["missed_supersede"], c["should_supersede"]),
            "conflict_precision": rate(c["conf_tp"], c["conf_tp"] + c["conf_fp"]),
            "conflict_recall": rate(c["conf_tp"], c["conf_tp"] + c["conf_fn"]),
            "final_state_accuracy": rate(c["final_ok"], c["final_n"]),
            "final_state_range": rng("final_state_accuracy"),
            "counts": c,
        })
    (out / "summary.json").write_text(json.dumps(rows, indent=2))
    cols = ["variant", "incorrect_overwrite_rate", "incorrect_overwrite_range", "supersede_decisions",
            "missed_supersede_rate", "conflict_precision", "conflict_recall", "final_state_accuracy", "final_state_range"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r[k]) for k in cols) + " |" for r in rows]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def _counts(rows):
    c = {}
    for r in rows:
        c[r["decision"]] = c.get(r["decision"], 0) + 1
    return c


if __name__ == "__main__":
    sys.exit(main())
