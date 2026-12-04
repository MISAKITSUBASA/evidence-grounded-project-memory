#!/usr/bin/env python
"""Blinded human-scoring sheet for answers, to check the LLM judge (PROJECT_GUIDE.md: judge validation).

For each question (default: the hand-written ones, label_source=manual) and each configuration, one row with the
question, the reference answer and the configuration's answer. Configuration names are hidden behind a random code
and rows are shuffled, so the scorer cannot tell which system wrote an answer. The key (code -> configuration, plus
the LLM judge's label) goes to a separate file that the scorers should not open until they are done.

    python scripts/human_scoring_sheet.py --results results/<run_id> --questions data/questions/python-sdk.jsonl \
        --out data/pilot/python-sdk/human_scoring.csv --checkers QT,MZ [--configs 3_rag,3L_rag_lookup,5_reconciled]
        [--sample 60] [--all-sources]

Columns to fill: score (correct / partially / incorrect / abstain), checker (pre-assigned), notes.
"""
import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, action="append", required=True, help="run directory (repeatable)")
    ap.add_argument("--questions", type=Path, action="append", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--configs", help="comma-separated configuration names (default: all found)")
    ap.add_argument("--sample", type=int, help="at most this many rows (random, seeded)")
    ap.add_argument("--checkers", default="", help="comma-separated, assigned to rows in turn")
    ap.add_argument("--all-sources", action="store_true", help="include auto-labelled questions too")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    qs = {}
    for f in a.questions:
        for line in f.read_text().splitlines():
            if line.strip():
                q = json.loads(line)
                if a.all_sources or q.get("label_source") == "manual":
                    qs[q["qid"]] = q
    want = set(a.configs.split(",")) if a.configs else None
    rows = []
    for d in a.results:
        for p in sorted(d.glob("*.jsonl")):
            if p.stem.endswith(("_audit", "_records")) or (want and p.stem not in want):
                continue
            for r in map(json.loads, p.read_text().splitlines()):
                if r["qid"] in qs:
                    rows.append((r, p.stem))
    if not rows:
        print("no answers found for the selected questions", file=sys.stderr)
        return 1
    rnd = random.Random(a.seed)
    configs = sorted({c for _, c in rows})
    codes = {c: hashlib.sha256(f"{a.seed}:{c}".encode()).hexdigest()[:6] for c in configs}
    rnd.shuffle(rows)
    if a.sample:
        rows = rows[: a.sample]
    rows.sort(key=lambda t: (t[0]["qid"], codes[t[1]]))  # group by question, systems in code order
    checkers = a.checkers.split(",") if a.checkers else [""]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    key_path = a.out.with_name(a.out.stem + "_KEY.csv")
    with a.out.open("w", newline="") as f, key_path.open("w", newline="") as k:
        w, kw = csv.writer(f), csv.writer(k)
        w.writerow(["row", "qid", "checkpoint", "category", "question", "reference_answer", "acceptable",
                    "system", "answer", "cited_event_ids", "score(correct/partially/incorrect/abstain)", "checker",
                    "notes"])
        kw.writerow(["row", "qid", "system", "configuration", "llm_judge_label", "judge_method"])
        for i, (r, c) in enumerate(rows, 1):
            q = qs[r["qid"]]
            w.writerow([i, r["qid"], q["checkpoint"], q["category"], q["question"], q["answer"],
                        " | ".join(q.get("acceptable") or []), codes[c], r.get("pred") or "",
                        " ".join(r.get("cited") or []), "", checkers[(i - 1) % len(checkers)], ""])
            kw.writerow([i, r["qid"], codes[c], c, r["label"], r.get("judge_method")])
    print(json.dumps({"rows": len(rows), "questions": len({r['qid'] for r, _ in rows}), "configs": configs,
                      "sheet": str(a.out), "key": str(key_path)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
