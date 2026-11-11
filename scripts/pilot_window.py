#!/usr/bin/env python
"""Stage 1d: choose the pilot window (N consecutive events) and its checkpoints; write them to repos.yaml.

Score of a window = 3 x (#events whose title matches a decision-reversal keyword)
                  + (#state changes fully inside the window: an issue/PR opened AND closed/merged in it).
The window with the highest score wins (earliest on ties). Checkpoints split it evenly by event count.

    python scripts/pilot_window.py litestar --size 100 --checkpoints 2
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

from pmem.events.store import EventStore

REVERSAL_RE = re.compile(
    r"\b(revert|switch(?:ed|ing)? (?:to|from|back)|replac(?:e|es|ed|ing)|migrat(?:e|es|ed|ing|ion)"
    r"|instead of|deprecat(?:e|es|ed|ing|ion)|drop(?:s|ped|ping)? support|remov(?:e|es|ed|ing)"
    r"|roll ?back|undo|rename[sd]?|breaking)\b",
    re.IGNORECASE,
)
TITLED = {"commit", "pr_opened", "pr_merged", "issue_opened"}


def clue(e) -> bool:
    return e.kind in TITLED and bool(REVERSAL_RE.search(e.title or ""))


def window_score(evs) -> tuple[int, int]:
    clues = sum(clue(e) for e in evs)
    opened = {(e.source_id, e.kind.split("_")[0]) for e in evs if e.kind in ("pr_opened", "issue_opened")}
    closed = {(e.source_id, e.kind.split("_")[0]) for e in evs if e.kind in ("pr_merged", "pr_closed", "issue_closed")}
    return clues, len(opened & closed)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--size", type=int, default=100)
    ap.add_argument("--checkpoints", type=int, default=2)
    ap.add_argument("--config", type=Path, default=Path("configs/repos.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(a.config.read_text())
    rc = next(r for r in cfg["repos"] if r["id"] == a.repo_id)
    store = EventStore(Path("data/events") / f"{a.repo_id}.sqlite")
    evs = store.events(rc["name"], rc["fetched_at"])
    best = None
    for s in range(0, len(evs) - a.size + 1):
        c, sc = window_score(evs[s : s + a.size])
        score = 3 * c + sc
        if best is None or score > best[0]:
            best = (score, s, c, sc)
    score, s, c, sc = best
    win = evs[s : s + a.size]
    cps = []
    for k in range(1, a.checkpoints + 1):
        e = win[round(k * a.size / a.checkpoints) - 1]
        cps.append({"seq": e.seq, "as_of": e.ts, "event_id": e.event_id})
    rc["pilot"] = {
        "start_seq": win[0].seq, "end_seq": win[-1].seq, "start_ts": win[0].ts, "end_ts": win[-1].ts,
        "n_events": len(win), "reversal_clues": c, "in_window_state_changes": sc, "checkpoints": cps,
        "selection": "argmax 3*reversal_title_clues + in-window open->close pairs over all windows",
    }
    text = a.config.read_text()
    header = "".join(l + "\n" for l in text.splitlines() if l.startswith("#"))
    a.config.write_text(header + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))
    print(json.dumps(rc["pilot"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
