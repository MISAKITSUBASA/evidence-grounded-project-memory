#!/usr/bin/env python
"""Stage 1b: fetch and permanently cache raw GitHub data for one repo.

    GITHUB_TOKEN must be set in the environment.
    python scripts/fetch_repo.py litestar-org/litestar --since 2025-11-11T00:00:00Z
"""
import argparse
import json
import sys
from pathlib import Path

from pmem.events.github_fetch import fetch_repo


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--since", required=True, help="ISO 8601; items updated since this time")
    ap.add_argument("--raw", type=Path, default=Path("data/raw"))
    ap.add_argument("--no-details", action="store_true", help="skip per-item timelines and reviews")
    a = ap.parse_args()
    stats = fetch_repo(a.repo, a.raw, a.since, details=not a.no_details)
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
