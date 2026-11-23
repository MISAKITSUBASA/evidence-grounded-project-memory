#!/usr/bin/env python
"""Side-by-side comparison for the config-5 v2 round (verifier scope + deterministic lookup).

    python scripts/compare_cfg5.py   ->  results/litestar-pilot-cfg5-v2/comparison.json

Question types: attribution (category attribution), status (templates pr_status / issue_status),
factual (everything else; on the auto set that is file_exists).
"""
import json
from collections import Counter
from pathlib import Path

OLD = Path("results/litestar-pilot-cfg0-5")
OLD_AUDIT = Path("results/litestar-pilot-cfg5-audit")
NEW = Path("results/litestar-pilot-cfg5-v2")


def qtype(r):
    if r["category"] == "attribution":
        return "attribution"
    if r.get("template") in ("pr_status", "issue_status"):
        return "status"
    return "factual"


def acc(path: Path) -> dict:
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    out = {"n": len(rows), "overall": round(sum(r["label"] == "correct" for r in rows) / len(rows), 4),
           "abstain": round(sum(r["label"] == "abstain" for r in rows) / len(rows), 4)}
    for t in ("attribution", "status", "factual"):
        sub = [r for r in rows if qtype(r) == t]
        out[t] = round(sum(r["label"] == "correct" for r in sub) / len(sub), 4) if sub else None
        out[f"n_{t}"] = len(sub)
    return out


def decisions(audit: Path, records: Path) -> dict:
    rows = [json.loads(l) for l in audit.read_text().splitlines() if l.strip()]
    c = Counter(f"{r['decision']} {r['reason']}" if r["decision"] in ("REJECT", "FLAG", "ADD_PROPOSED")
                else r["decision"] for r in rows)
    recs = [json.loads(l) for l in records.read_text().splitlines() if l.strip()]
    return {"decisions": dict(sorted(c.items())), "final_record_status": dict(Counter(r["status"] for r in recs))}


def main():
    res = {
        "accuracy": {
            "3_rag": acc(OLD / "3_rag.jsonl"),
            "4_append_only": acc(OLD / "4_append_only.jsonl"),
            "5_reconciled_v1 (span verifier, no lookup)": acc(OLD / "5_reconciled.jsonl"),
            "5_reconciled_nolookup (event verifier)": acc(NEW / "5_reconciled_nolookup.jsonl"),
            "5_reconciled (event verifier + lookup)": acc(NEW / "5_reconciled.jsonl"),
        },
        "reconciliation": {
            "v1_span_verifier": decisions(OLD_AUDIT / "5_reconciled_audit.jsonl", OLD_AUDIT / "5_reconciled_records.jsonl"),
            "v2_event_verifier": decisions(NEW / "5_reconciled_audit.jsonl", NEW / "5_reconciled_records.jsonl"),
        },
        "summary_v2": json.loads((NEW / "summary.json").read_text()),
    }
    (NEW / "comparison.json").write_text(json.dumps(res, indent=2))
    print(json.dumps({k: res[k] for k in ("accuracy", "reconciliation")}, indent=2))


if __name__ == "__main__":
    main()
