#!/usr/bin/env python
"""Fill the LLM cache with the shared claim stream (extraction) and evidence verification for a window, so the
config (4)/(5) runs that follow mostly read from the cache. The calls are byte-identical to the ones those runs
make (same ClaimStream order and key lists, same verify scope), so nothing here changes any result.

    python scripts/prefetch_claims.py --repo python-sdk --window eval --workers 6
"""
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from pmem.events.store import EventStore
from pmem.llm import LLMClient, load_config, load_dotenv
from pmem.memory.stream import ClaimStream
from pmem.memory.verify import verify


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--window", default="eval")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--run-id")
    a = ap.parse_args()
    load_dotenv(".env")
    cfg = load_config()
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == a.repo)
    w = rc[a.window]
    events = EventStore(Path("data/events") / f"{a.repo}.sqlite").by_seq_range(rc["name"], w["start_seq"],
                                                                             w["end_seq"] + 1, rc["fetched_at"])
    client = LLMClient(cfg, run_id=a.run_id or f"{a.repo}-{a.window}-prefetch")
    stream, pool = ClaimStream(client), ThreadPoolExecutor(a.workers)
    scope = cfg.get("verify_scope", "event")
    t0, n_claims, pending = time.time(), 0, []
    start_spent = client.spent()
    for i, e in enumerate(events, 1):
        cs = stream.claims(e)
        n_claims += len(cs)
        pending += [pool.submit(verify, c, e, client, scope=scope) for c in cs]
        if i % 100 == 0 or i == len(events):
            el = time.time() - t0
            print(f"{i}/{len(events)} events, {n_claims} claims, {len(stream.keys)} keys ({stream.capped_events} capped), {el:.0f}s, "
                  f"eta {el / i * (len(events) - i):.0f}s, spent this run {client.spent() - start_spent:.4f} USD, "
                  f"scope total {client.spent():.4f}", flush=True)
    for f in pending:
        f.result()
    print(f"done: {n_claims} claims, rejected extractions {stream.rejected}, scope total {client.spent():.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
