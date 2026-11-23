#!/usr/bin/env python
"""Citation validity before/after the post-check, and accuracy v2 vs v3 (configs 4 and 5 re-run with the
event-ids-first record format).

    python scripts/compare_citations.py  ->  results/litestar-pilot-cfg5-v3/citations.json

"Before" uses the raw cited ids of the stored runs (configs 1-3 and the uncapped run were not re-run: their
context and prompt did not change, so the post-check is applied to their stored rows deterministically).
"""
import json
from pathlib import Path

from pmem.eval.metrics import citation_stats
from pmem.qa.citations import check_citations

ROOT = Path("results")
V3 = ROOT / "litestar-pilot-cfg5-v3"
SOURCES = {
    "1_full_context": ROOT / "litestar-pilot-cfg0-5/1_full_context.jsonl",
    "1_full_context_uncapped": ROOT / "litestar-pilot-cfg1-uncapped/1_full_context_uncapped.jsonl",
    "2_rolling_summary": ROOT / "litestar-pilot-cfg0-5/2_rolling_summary.jsonl",
    "3_rag": ROOT / "litestar-pilot-cfg0-5/3_rag.jsonl",
    "4_append_only (v1 format)": ROOT / "litestar-pilot-cfg0-5/4_append_only.jsonl",
    "4_append_only (v3 format)": V3 / "4_append_only.jsonl",
    "5_reconciled (v2)": ROOT / "litestar-pilot-cfg5-v2/5_reconciled.jsonl",
    "5_reconciled (v3)": V3 / "5_reconciled.jsonl",
    "5_reconciled_nolookup (v2)": ROOT / "litestar-pilot-cfg5-v2/5_reconciled_nolookup.jsonl",
    "5_reconciled_nolookup (v3)": V3 / "5_reconciled_nolookup.jsonl",
}


def qtype(r):
    if r["category"] == "attribution":
        return "attribution"
    return "status" if r.get("template") in ("pr_status", "issue_status") else "factual"


def load(path):
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    for r in rows:
        if "cited_raw" not in r:  # stored before the post-check existed
            r["cited_raw"] = r["cited"]
            r.update(check_citations(r["cited_raw"], r["context_event_ids"]))
    return rows


def acc(rows):
    out = {"overall": round(sum(r["label"] == "correct" for r in rows) / len(rows), 4),
           "abstain": round(sum(r["label"] == "abstain" for r in rows) / len(rows), 4)}
    for t in ("attribution", "status", "factual"):
        sub = [r for r in rows if qtype(r) == t]
        out[t] = round(sum(r["label"] == "correct" for r in sub) / len(sub), 4)
    return out


def main():
    res = {}
    for name, p in SOURCES.items():
        rows = load(p)
        res[name] = {"accuracy": acc(rows), "citations": citation_stats(rows)}
    (V3 / "citations.json").write_text(json.dumps(res, indent=2))
    for k, v in res.items():
        c, a = v["citations"], v["accuracy"]
        print(f"{k:30s} acc={a['overall']:.3f} att={a['attribution']:.3f} st={a['status']:.3f} fac={a['factual']:.3f} "
              f"| cited={c['citations_raw']:3d} invalid_raw={c['invalid_citation_rate_raw']} "
              f"dropped={c['citation_dropped_rate']} normalized={c['citations_normalized']} "
              f"rows_citations_invalid={c['rows_citations_invalid']}")


if __name__ == "__main__":
    main()
