#!/usr/bin/env python
"""Stage 1c: raw cache + local git -> data/events/<id>.sqlite, plus a stats JSON.

    python scripts/normalize_repo.py litestar
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import yaml

from pmem.events.git_fetch import head
from pmem.events.normalize import NormalizeInput, normalize, summarize
from pmem.events.store import EventStore


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--config", type=Path, default=Path("configs/repos.yaml"))
    ap.add_argument("--out", type=Path, default=Path("results/pilot"))
    a = ap.parse_args()
    cfg = yaml.safe_load(a.config.read_text())
    rc = next(r for r in cfg["repos"] if r["id"] == a.repo_id)
    raw_dir = Path("data/raw") / rc["name"].replace("/", "__")
    inp = NormalizeInput(
        repo=rc["name"], raw_dir=raw_dir, branch=rc["default_branch"], since=rc["fetch_since"],
        until=rc["fetched_at"], bot_logins=rc.get("bot_logins", []),
    )
    events, nstats = normalize(inp)
    sha = head(raw_dir / "git", rc["default_branch"])
    if sha != rc["head_sha"]:
        print(f"warning: clone HEAD {sha} != repos.yaml head_sha {rc['head_sha']}", file=sys.stderr)
    store = EventStore(Path("data/events") / f"{a.repo_id}.sqlite")
    n = store.write_all(events, meta={"head_sha": sha, "normalized_at": dt.datetime.now(dt.timezone.utc).isoformat()})
    stats = summarize(events) | nstats | {"repo": rc["name"], "head_sha": sha}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"{a.repo_id}_event_stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))
    print(f"wrote {n} events", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
