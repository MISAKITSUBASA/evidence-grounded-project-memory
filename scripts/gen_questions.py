#!/usr/bin/env python
"""Stage 2: auto-label factual questions for a repo's event stream and checkpoints.

    python scripts/gen_questions.py litestar --pilot      # pilot window + pilot checkpoints
                                                          # -> data/questions/litestar_pilot_auto.jsonl
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

from pmem.events.store import EventStore
from pmem.qa.autolabel import Checkpoint, generate, git_name_status
from pmem.qa.questions import dump


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--max-per-checkpoint", type=int, default=40)
    ap.add_argument("--template-caps", help='per-checkpoint caps, e.g. "pr_status=6,issue_status=3"')
    ap.add_argument("--config", type=Path, default=Path("configs/repos.yaml"))
    a = ap.parse_args()
    rc = next(r for r in yaml.safe_load(a.config.read_text())["repos"] if r["id"] == a.repo_id)
    w = rc["pilot"] if a.pilot else rc["eval"]
    store = EventStore(Path("data/events") / f"{a.repo_id}.sqlite")
    evs = store.by_seq_range(rc["name"], w["start_seq"], w["end_seq"] + 1, rc["fetched_at"])
    cps = [Checkpoint(c["as_of"], c["seq"]) for c in w["checkpoints"]]
    git_dir = Path("data/raw") / rc["name"].replace("/", "__") / "git"
    caps = {k: int(v) for k, v in (kv.split("=") for kv in a.template_caps.split(","))} if a.template_caps else None
    qs = generate(a.repo_id, evs, cps, git_name_status(git_dir), a.max_per_checkpoint, caps)
    out = Path("data/questions") / f"{a.repo_id}{'_pilot' if a.pilot else ''}_auto.jsonl"
    dump(qs, out)
    stats = {"questions": len(qs), "answer_changed": sum(q.answer_changed for q in qs),
             "answer_changed_share": round(sum(q.answer_changed for q in qs) / max(len(qs), 1), 3),
             "by_template": dict(Counter(q.template for q in qs)),
             "by_checkpoint": dict(Counter(q.checkpoint for q in qs)), "out": str(out)}
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
