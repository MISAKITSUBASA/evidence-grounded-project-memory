#!/usr/bin/env python
"""Replay config (5) over a window and save its memory store to data/memory/<repo>.sqlite (for the MCP server).

Every LLM call (extraction, verification, relate) is replayed from the disk cache when config (5) has already run
on the window, so this costs nothing; any cache miss is a normal budgeted call (``--stop-at`` caps the scope total).

    python scripts/build_memory.py --repo python-sdk --window eval --workers 6
"""
import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

import yaml

from pmem.events.store import EventStore
from pmem.llm import LLMClient, load_config, load_dotenv
from pmem.memory.pipeline import make_full_system
from pmem.qa.autolabel import git_name_status


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--window", default="eval")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--stop-at", type=float, default=12.0)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    load_dotenv(".env")
    cfg = load_config()
    cfg["llm"]["budget_usd"] = min(float(cfg["llm"]["budget_usd"]), a.stop_at)
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == a.repo)
    w = rc[a.window]
    events = EventStore(Path("data/events") / f"{a.repo}.sqlite").by_seq_range(rc["name"], w["start_seq"],
                                                                             w["end_seq"] + 1, rc["fetched_at"])
    client = LLMClient(cfg, run_id=f"{a.repo}-{a.window}-build-memory")
    before = client.spent()
    git_dir = Path("data/raw") / rc["name"].replace("/", "__") / "git"
    # reuse the runner's memoized embedding function
    import run_eval
    systems = run_eval.make_systems(["5"], client, cfg, git_name_status(git_dir) if git_dir.exists() else None,
                                    a.workers)
    system = systems["5_reconciled"]()
    for i, e in enumerate(events, 1):
        system.ingest(e)
        if i % 500 == 0:
            print(f"{i}/{len(events)}", flush=True)
    out = a.out or Path("data/memory") / f"{a.repo}.sqlite"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    dest = sqlite3.connect(out)
    system.store.db.backup(dest)
    meta = {"repo": rc["name"], "repo_id": a.repo, "window": a.window, "start_seq": w["start_seq"],
            "end_seq": w["end_seq"], "start_ts": w["start_ts"], "end_ts": w["end_ts"], "config": system.name,
            "built_at": dt.datetime.now(dt.timezone.utc).isoformat(), "verify_scope": cfg.get("verify_scope"),
            "extract_key_cap": cfg.get("extract_key_cap"), "relate_candidate_cap": cfg.get("relate_candidate_cap")}
    with dest:
        dest.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
        dest.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)", [(k, str(v)) for k, v in meta.items()])
    dest.close()
    print(json.dumps({**meta, "out": str(out), "billed_usd": round(client.spent() - before, 6)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
