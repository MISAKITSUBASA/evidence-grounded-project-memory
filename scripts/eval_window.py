#!/usr/bin/env python
"""Choose an evaluation window (N consecutive events) for a repo by reversal signals; write it to repos.yaml
under ``eval`` and a rationale to data/pilot/<id>/window.md.

Score of a window (higher = more decisions that changed over time):
    3 x reversal-title clues (commits / PR / issue titles: revert, switch to, replace, migrate, deprecate, ...)
  + 3 x reopened issues/PRs (closed, then reopened)
  + 1 x PRs closed without merging (abandoned or superseded proposals)
  + 1 x issues/PRs opened AND closed/merged inside the window (state changes the questions can ask about)
Windows are scanned with a stride; ties keep the earliest. Checkpoints split the window evenly by event count.

    python scripts/eval_window.py python-sdk --size 3500 --checkpoints 4
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

from pilot_window import clue
from pmem.baselines.base import CHARS_PER_TOKEN, render_event
from pmem.events.store import EventStore


def score(evs) -> dict:
    opened = {(e.source_id, e.kind.split("_")[0]) for e in evs if e.kind in ("pr_opened", "issue_opened")}
    closed = {(e.source_id, e.kind.split("_")[0]) for e in evs if e.kind in ("pr_merged", "pr_closed", "issue_closed")}
    s = {"reversal_title_clues": sum(clue(e) for e in evs),
         "reopened": sum(e.kind == "issue_reopened" for e in evs),
         "prs_closed_unmerged": sum(e.kind == "pr_closed" for e in evs),
         "in_window_state_changes": len(opened & closed)}
    s["score"] = 3 * s["reversal_title_clues"] + 3 * s["reopened"] + s["prs_closed_unmerged"] + s["in_window_state_changes"]
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--size", type=int, default=3500)
    ap.add_argument("--checkpoints", type=int, default=4)
    ap.add_argument("--stride", type=int, default=25)
    ap.add_argument("--within", nargs=2, metavar=("START_TS", "END_TS"),
                    help="only consider events in this time range (e.g. the range whose timelines/reviews were fetched)")
    ap.add_argument("--config", type=Path, default=Path("configs/repos.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(a.config.read_text())
    rc = next(r for r in cfg["repos"] if r["id"] == a.repo_id)
    all_evs = EventStore(Path("data/events") / f"{a.repo_id}.sqlite").events(rc["name"], rc["fetched_at"])
    evs = [e for e in all_evs if not a.within or a.within[0] <= e.ts <= a.within[1]]
    a.size = min(a.size, len(evs))
    if len(evs) <= a.size:
        starts = [0]
    else:
        starts = list(range(0, len(evs) - a.size + 1, a.stride))
        if starts[-1] != len(evs) - a.size:
            starts.append(len(evs) - a.size)
    scored = [(score(evs[s: s + a.size]), s) for s in starts]
    best, s = max(scored, key=lambda t: (t[0]["score"], -t[1]))
    win = evs[s: s + a.size]
    cps = []
    for k in range(1, a.checkpoints + 1):
        e = win[round(k * len(win) / a.checkpoints) - 1]
        cps.append({"seq": e.seq, "as_of": e.ts, "event_id": e.event_id})
    chars = sum(len(render_event(e)) + 2 for e in win)
    rc["eval"] = {"start_seq": win[0].seq, "end_seq": win[-1].seq, "start_ts": win[0].ts, "end_ts": win[-1].ts,
                  "n_events": len(win), **{k: v for k, v in best.items()}, "checkpoints": cps,
                  "est_tokens": int(chars / CHARS_PER_TOKEN),
                  "selection": f"argmax over {len(starts)} windows of size {a.size} (stride {a.stride}): "
                               "3*reversal_title_clues + 3*reopened + prs_closed_unmerged + in-window state changes"}
    text = a.config.read_text()
    header = "".join(l + "\n" for l in text.splitlines() if l.startswith("#"))
    a.config.write_text(header + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))

    all_scores = sorted(x[0]["score"] for x in scored)
    kinds = Counter(e.kind for e in win)
    out = Path("data/pilot") / a.repo_id
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Evaluation window: {rc['name']}", "",
        f"- fetched range: {rc['fetch_since']} to {rc['fetched_at']} ({len(all_evs)} events after normalization)",
        *([f"- candidate range: {a.within[0]} to {a.within[1]} ({len(evs)} events); per-item details (issue "
           "timelines, PR reviews) were fetched only for items active in this range, chosen beforehand by the same "
           "score on a provisional event store without them"] if a.within else []),
        f"- window: seq {win[0].seq}-{win[-1].seq}, {win[0].ts} to {win[-1].ts}, **{len(win)} events**",
        f"- estimated tokens (all events rendered as in config 1, {CHARS_PER_TOKEN} chars/token): "
        f"{rc['eval']['est_tokens']:,}",
        "", "## Why this window", "",
        f"Every window of {a.size} consecutive events (stride {a.stride}, {len(starts)} windows) was scored by its "
        "reversal signals; this one scored highest.", "",
        "| signal | weight | in window |", "|---|---|---|",
        f"| reversal-title clues (revert, switch to, replace, migrate, deprecate, remove, rename, breaking ...) | 3 | {best['reversal_title_clues']} |",
        f"| reopened issues/PRs | 3 | {best['reopened']} |",
        f"| PRs closed without merging | 1 | {best['prs_closed_unmerged']} |",
        f"| issues/PRs opened and closed inside the window | 1 | {best['in_window_state_changes']} |",
        f"| **score** | | **{best['score']}** (median window {all_scores[len(all_scores) // 2]}, "
        f"min {all_scores[0]}, max {all_scores[-1]}) |",
        "", "## Events by kind", "", "| kind | events |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in sorted(kinds.items(), key=lambda t: -t[1])],
        "", "## Checkpoints (questions are asked right after these events)", "",
        *[f"- seq {c['seq']} at {c['as_of']} (`{c['event_id']}`)" for c in cps], "",
    ]
    (out / "window.md").write_text("\n".join(lines))
    print(json.dumps(rc["eval"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
