#!/usr/bin/env python
"""litestar (pilot, 100 events) vs python-sdk (eval window, 3,500 events) on the auto questions.

    python scripts/compare_repos.py  ->  results/python-sdk-auto/comparison.json

Accuracy overall and per type (attribution / status / factual), invalid-citation rate (raw, before the
post-check; old rows are post-checked here), config-5 decision counts and final record statuses, and billed spend
per run id from the usage table (cache misses only).
"""
import json
import sqlite3
from collections import Counter
from pathlib import Path

from compare_citations import acc, load
from pmem.eval.metrics import citation_stats

LITESTAR = {
    "0_no_memory": "results/litestar-pilot-cfg0-5/0_no_memory.jsonl",
    "1_full_context": "results/litestar-pilot-cfg0-5/1_full_context.jsonl",
    "2_rolling_summary": "results/litestar-pilot-cfg0-5/2_rolling_summary.jsonl",
    "3_rag": "results/litestar-pilot-cfg0-5/3_rag.jsonl",
    "3L_rag_lookup": "results/litestar-pilot-cfg3L/3L_rag_lookup.jsonl",
    "4_append_only": "results/litestar-pilot-cfg5-v3/4_append_only.jsonl",
    "5_reconciled": "results/litestar-fixes-F1F2F3F4/5_reconciled.jsonl",  # frozen system (rule fixes F1-F4)
    "5_reconciled_nolookup": "results/litestar-fixes-F1F2F3F4/5_reconciled_nolookup.jsonl",
    "5R_reconciled_rag": "results/litestar-fixes-F1F2F3F4/5R_reconciled_rag.jsonl",
}
SDK = {k: f"results/python-sdk-auto/{k}.jsonl" for k in LITESTAR}
SDK["3L_rag_lookup"] = "results/python-sdk-auto-3L/3L_rag_lookup.jsonl"
for _c in ("5_reconciled", "5_reconciled_nolookup", "5R_reconciled_rag"):  # frozen system (rule fixes F1-F4)
    SDK[_c] = f"results/python-sdk-auto-v4/{_c}.jsonl"
# The comparisons the table is built for (first vs second, same questions):
PAIRS = {"structuring loses information? (RAG vs append-only)": ("3_rag", "4_append_only"),
         "reconciliation helps? (both without lookup)": ("4_append_only", "5_reconciled_nolookup"),
         "advantage with lookup on both sides? (RAG+lookup vs reconciled)": ("3L_rag_lookup", "5_reconciled"),
         "does adding raw events to memory help? (RAG+lookup vs reconciled+RAG)": ("3L_rag_lookup", "5R_reconciled_rag")}
AUDITS = {"litestar": "results/litestar-fixes-F1F2F3F4/5_reconciled", "python-sdk": "results/python-sdk-auto-v4/5_reconciled"}
RUN_IDS = {"python-sdk": ["python-sdk-eval-prefetch", "python-sdk-auto"],
           "litestar cap rerun": ["litestar-pilot-cfg5-v4"],
           "3L": ["litestar-pilot-cfg3L", "python-sdk-auto-3L"],
           "fix reruns (5/5n answers)": ["litestar-pilot-cfg5-v5", "litestar-pilot-cfg5-v6", "python-sdk-auto-v2",
                                         "python-sdk-auto-v3", "python-sdk-cases-dev"],
           "rule fixes + 5R + ablations (this round)": ["litestar-fixes-none", "litestar-fixes-F1", "litestar-fixes-F1F2",
                                                        "litestar-fixes-F1F2F3", "litestar-fixes-F1F2F3F4",
                                                        "python-sdk-auto-v4", "python-sdk-cases-dev-v2", "synth-proj1",
                                                        "synth-proj2", "synth-proj3", "synth-proj4", "synth-proj5",
                                                        "synth-proj6"]}


def decisions(prefix: str) -> dict:
    rows = [json.loads(l) for l in Path(f"{prefix}_audit.jsonl").read_text().splitlines() if l.strip()]
    c = Counter(f"{r['decision']} {r['reason']}" if r["decision"] in ("REJECT", "FLAG", "ADD_PROPOSED")
                else r["decision"] for r in rows)
    recs = [json.loads(l) for l in Path(f"{prefix}_records.jsonl").read_text().splitlines() if l.strip()]
    return {"decisions": dict(sorted(c.items())), "final_record_status": dict(Counter(r["status"] for r in recs))}


def main():
    res = {"accuracy": {}, "citations": {}, "reconciliation": {}, "spend_usd": {}}
    for repo, src in (("litestar", LITESTAR), ("python-sdk", SDK)):
        for cfg, p in src.items():
            if not Path(p).exists():
                continue
            rows = load(Path(p))
            res["accuracy"].setdefault(cfg, {})[repo] = acc(rows)
            c = citation_stats(rows)
            res["citations"].setdefault(cfg, {})[repo] = {k: c[k] for k in (
                "citations_raw", "invalid_citation_rate_raw", "citation_dropped_rate", "rows_citations_invalid")}
        if Path(f"{AUDITS[repo]}_audit.jsonl").exists():
            res["reconciliation"][repo] = decisions(AUDITS[repo])
    res["pairs"] = {}
    for label, (x, y) in PAIRS.items():
        res["pairs"][label] = {}
        for repo, src in (("litestar", LITESTAR), ("python-sdk", SDK)):
            if not (Path(src[x]).exists() and Path(src[y]).exists()):
                continue
            a = {r["qid"]: r["label"] == "correct" for r in load(Path(src[x]))}
            b = {r["qid"]: r["label"] == "correct" for r in load(Path(src[y]))}
            res["pairs"][label][repo] = {
                x: res["accuracy"][x][repo]["overall"], y: res["accuracy"][y][repo]["overall"],
                f"only {x} correct": sum(a[q] and not b[q] for q in a), f"only {y} correct": sum(b[q] and not a[q] for q in a),
                "both correct": sum(a[q] and b[q] for q in a), "neither": sum(not a[q] and not b[q] for q in a)}
    db = sqlite3.connect("data/cache/llm.sqlite")
    for name, ids in RUN_IDS.items():
        q = f"SELECT tag, ROUND(SUM(cost_usd),4) FROM usage WHERE cached=0 AND run_id IN ({','.join('?' * len(ids))}) GROUP BY tag"
        by_tag = dict(db.execute(q, ids).fetchall())
        res["spend_usd"][name] = {"by_tag": by_tag, "total": round(sum(by_tag.values()), 4)}
    res["spend_usd"]["scope_total_pilot"] = round(
        db.execute("SELECT SUM(cost_usd) FROM usage WHERE cached=0 AND scope='pilot'").fetchone()[0], 4)
    for cfg in ("5_reconciled",):
        s = json.loads(Path("results/python-sdk-auto-v4/summary.json").read_text()).get(cfg, {})
        res["python_sdk_caps"] = {"relate_candidate_cap": s.get("relate_candidate_cap"),
                                  "extract_key_cap": s.get("extract_key_cap")}
    Path("results/python-sdk-auto/comparison.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
