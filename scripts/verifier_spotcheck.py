#!/usr/bin/env python
"""Compare the two verifier scopes on every claim extracted from a pilot window and write a human spot-check sheet.

    python scripts/verifier_spotcheck.py --repo litestar [--seed 0]

Extraction and both verifier calls come from the LLM disk cache when config (5) has already been run with each
scope (span: the original run; event: the v2 run); anything missing is a new, budgeted call.
Writes data/pilot/<repo>/verifier_spotcheck.csv: every claim that went reject -> accept, plus 10 random claims
still rejected under the event scope. ``human_ok`` is left empty for the members.
Also prints verdict counts per scope as JSON.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

from pmem.events.store import EventStore
from pmem.llm import LLMClient, load_config, load_dotenv
from pmem.memory.stream import ClaimStream
from pmem.memory.verify import verify


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-still-rejected", type=int, default=10)
    a = ap.parse_args()
    load_dotenv(".env")
    cfg = load_config()
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == a.repo)
    w = rc["pilot"]
    events = EventStore(Path("data/events") / f"{a.repo}.sqlite").by_seq_range(rc["name"], w["start_seq"],
                                                                             w["end_seq"] + 1, rc["fetched_at"])
    client = LLMClient(cfg, run_id=f"{a.repo}-verifier-spotcheck")
    stream = ClaimStream(client)
    rows, counts = [], {"span": Counter(), "event": Counter()}
    for e in events:
        for c in stream.claims(e):
            old = verify(c, e, client, scope="span")
            new = verify(c, e, client, scope="event")
            counts["span"][old[1]] += 1
            counts["event"][new[1]] += 1
            rows.append({"claim": f"{c.entity}.{c.attribute} = {c.value}", "span": c.evidence_span,
                         "event_id": e.event_id, "old_verdict": old[1], "new_verdict": new[1], "human_ok": ""})
    flipped = [r for r in rows if r["old_verdict"] == "not_entailed" and r["new_verdict"] == "text_entailed"]
    still = [r for r in rows if r["new_verdict"] not in ("text_entailed", "code_span")]
    other = [r for r in rows if r["old_verdict"] == "text_entailed" and r["new_verdict"] == "not_entailed"]
    rnd = random.Random(a.seed)
    sample = rnd.sample(still, min(a.n_still_rejected, len(still)))
    out = Path("data/pilot") / a.repo / "verifier_spotcheck.csv"
    with out.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["group", "claim", "span", "event_id", "old_verdict", "new_verdict", "human_ok"])
        wr.writeheader()
        for g, rs in (("reject_to_accept", flipped), ("accept_to_reject", other), ("still_rejected_sample", sample)):
            for r in rs:
                wr.writerow({"group": g, **r})
    print(json.dumps({"claims": len(rows), "span": dict(counts["span"]), "event": dict(counts["event"]),
                      "reject_to_accept": len(flipped), "accept_to_reject": len(other),
                      "still_rejected": len(still), "sheet": str(out),
                      "new_billed_usd": round(client.db.execute(
                          "SELECT COALESCE(SUM(cost_usd),0) FROM usage WHERE run_id=? AND cached=0",
                          (client.run_id,)).fetchone()[0], 6)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
