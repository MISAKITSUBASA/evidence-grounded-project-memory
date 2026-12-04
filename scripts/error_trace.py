#!/usr/bin/env python
"""Trace every wrong answer of config 5 (and 3L) on the auto questions back through the pipeline (no LLM calls).

For each failure: the gold evidence events; for config 5, the audit rows of claims extracted from those events (decision,
reason, record), the records that cite them (status at the end of the window), whether any gold event reached the
answer context; for 3L, whether a gold event was retrieved. A suggested category is derived from that trace:

  extraction missed the fact        no claim from any gold event (or every such claim rejected by the verifier)
  relation or update rule wrong     claims exist but their record is superseded/flagged/proposed when it should be current
  memory correct but retrieval/answer failed   record ok (or, for 3L, nothing to store) but the gold event was not in
                                    the context (retrieval) or was and the answer is still wrong (answer)
  entity not matched / evidence incomplete or gold ambiguous   only by hand (the 'final_category' column)

    python scripts/error_trace.py  ->  results/error_analysis/trace.csv (final_category filled in by hand afterwards)
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

RUNS = {
    "litestar": {"questions": "data/questions/litestar_pilot_auto.jsonl",
                 "5_reconciled": "results/litestar-pilot-cfg5-v6",
                 "3L_rag_lookup": "results/litestar-pilot-cfg3L"},
    "python-sdk": {"questions": "data/questions/python-sdk_auto.jsonl",
                   "5_reconciled": "results/python-sdk-auto-v3",
                   "3L_rag_lookup": "results/python-sdk-auto-3L"},
}
OUT = Path("results/error_analysis")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for repo, spec in RUNS.items():
        qs = {q["qid"]: q for q in map(json.loads, Path(spec["questions"]).read_text().splitlines())}
        d5 = Path(spec["5_reconciled"])
        audit = [json.loads(l) for l in (d5 / "5_reconciled_audit.jsonl").read_text().splitlines()]
        recs = [json.loads(l) for l in (d5 / "5_reconciled_records.jsonl").read_text().splitlines()]
        by_event = defaultdict(list)
        for a in audit:
            by_event[a["event_id"]].append(a)
        rec_by_ev = defaultdict(list)
        for r in recs:
            for e in r.get("evidence", []):
                rec_by_ev[e].append(r)
        for cfg in ("5_reconciled", "3L_rag_lookup"):
            for r in map(json.loads, (Path(spec[cfg]) / f"{cfg}.jsonl").read_text().splitlines()):
                if r["label"] == "correct":
                    continue
                q = qs[r["qid"]]
                gold = q["evidence_event_ids"]
                in_ctx = [e for e in gold if e in r["context_event_ids"]]
                row = {"repo": repo, "config": cfg, "qid": r["qid"], "template": q.get("template"),
                       "label": r["label"], "question": q["question"], "gold": q["answer"],
                       "pred": (r.get("pred") or "")[:300], "gold_evidence": " ".join(gold),
                       "gold_evidence_in_context": " ".join(in_ctx)}
                if cfg == "5_reconciled":
                    claims = [a for e in gold for a in by_event.get(e, []) if a["claim_json"]]
                    lifecycle = [a for e in gold for a in by_event.get(e, []) if not a["claim_json"]]
                    rs = {x["record_id"]: x for e in gold for x in rec_by_ev.get(e, [])}
                    row["claims_from_gold_events"] = " | ".join(
                        f"{json.loads(a['claim_json'])['entity']}.{json.loads(a['claim_json'])['attribute']}="
                        f"{json.loads(a['claim_json'])['value'][:60]} -> {a['decision']} {a['reason']}" for a in claims)
                    row["lifecycle_decisions"] = " ".join(f"{a['decision']}:{a['candidate_id']}" for a in lifecycle)
                    row["records_citing_gold"] = " | ".join(
                        f"{x['record_id']} {x['status']} {x['entity']}.{x['attribute']}={x['value'][:50]}" for x in rs.values())
                    accepted = [a for a in claims if a["decision"] != "REJECT"]
                    if not accepted:
                        sug = "extraction missed the fact"
                    elif in_ctx:
                        sug = "memory correct but retrieval/answer failed (answer)"
                    elif any(x["status"] in ("superseded", "flagged") or x["status"] == "proposed" for x in rs.values()) \
                            and not any(x["status"] == "active" for x in rs.values()):
                        sug = "relation or update rule wrong"
                    else:
                        sug = "memory correct but retrieval/answer failed (retrieval)"
                else:
                    row["claims_from_gold_events"] = row["lifecycle_decisions"] = row["records_citing_gold"] = ""
                    sug = ("memory correct but retrieval/answer failed (answer)" if in_ctx
                           else "memory correct but retrieval/answer failed (retrieval)")
                row["suggested_category"] = sug
                row["final_category"] = ""
                row["notes"] = ""
                rows.append(row)
    with (OUT / "trace.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} failures -> {OUT / 'trace.csv'}")


if __name__ == "__main__":
    main()
