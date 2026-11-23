#!/usr/bin/env python
"""Stage 4 check sheet: sample N SUPERSEDE and N FLAG decisions from a run's config-(5) audit log for manual review.

    python scripts/export_decisions.py results/<run_id> --repo litestar --n 30
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

import yaml

from pmem.events.store import EventStore


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args()
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == a.repo)
    audit = [json.loads(l) for l in (a.run_dir / "5_reconciled_audit.jsonl").read_text().splitlines()]
    recs = {r["record_id"]: r for r in map(json.loads, (a.run_dir / "5_reconciled_records.jsonl").read_text().splitlines())}
    store = EventStore(Path("data/events") / f"{a.repo}.sqlite")
    out = Path("data/pilot") / a.repo / "decision_check.csv"
    rnd = random.Random(0)
    counts = {}
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["no", "decision", "reason", "relation", "agreement", "event_id", "event_title", "claim_entity",
                    "claim_attribute", "claim_value", "evidence_span", "old_record", "old_value", "old_valid_from",
                    "correct(Y/N)", "checker", "notes"])
        i = 0
        for d in ("SUPERSEDE", "FLAG"):
            rows = [r for r in audit if r["decision"] == d]
            counts[d] = len(rows)
            for r in sorted(rnd.sample(rows, min(a.n, len(rows))), key=lambda r: r["seq"]):
                i += 1
                c = json.loads(r["claim_json"]) if r["claim_json"] else {}
                old = recs.get(r["candidate_id"], {})
                e = store.get(r["event_id"], rc["fetched_at"])
                w.writerow([i, d, r["reason"], r["relation"], r["agreement"], r["event_id"], (e.title if e else "") or "",
                            c.get("entity"), c.get("attribute"), c.get("value"), (c.get("evidence_span") or "")[:300],
                            r["candidate_id"], old.get("value"), old.get("valid_from"), "", "", ""])
    print(json.dumps({"available": counts, "written": i, "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
