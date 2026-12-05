#!/usr/bin/env python
"""Final evaluation of the frozen system (tag eval-freeze): every configuration, 3 answer-stage seeds, both repos.

    PYTHONPATH=scripts python scripts/final_eval.py --dry-run              # questions found + cost estimate, no calls
    PYTHONPATH=scripts python scripts/final_eval.py --stop-at 18           # run (seeds in parallel processes)
    PYTHONPATH=scripts python scripts/final_eval.py --scoring-sheet        # blinded human-scoring sheet from seed 0

Run ids: results/final-<repo>-s<seed>/ for every configuration but 1, then results/final-<repo>-cfg1-s<seed>/ for
config 1 (full context, the slowest and most expensive), which runs last so the other tables are ready first. Question files per repo (whichever exist): the auto questions, the
hand-written <repo>.jsonl (label_source manual) and the verified AI-drafted <repo>_ai.jsonl
(ai_drafted_human_verified). Memory building is identical across seeds (cache hits); only answers are new.
Then scripts/final_report.py writes results/final/.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from pmem.llm import LLMClient, load_config
from pmem.qa.questions import load

CONFIGS = ["0", "1", "2", "3", "3L", "4", "5", "5R"]
REPOS = {
    "litestar": {"window": "pilot", "auto": "data/questions/litestar_pilot_auto.jsonl"},
    "python-sdk": {"window": "eval", "auto": "data/questions/python-sdk_auto.jsonl"},
}
# per-question answer cost (USD, uncached) measured on the auto questions of the frozen runs
COST_SOURCES = {
    "litestar": ["results/litestar-pilot-cfg0-4", "results/litestar-pilot-cfg3L", "results/litestar-fixes-F1F2F3F4"],
    "python-sdk": ["results/python-sdk-auto", "results/python-sdk-auto-3L", "results/python-sdk-auto-v4"],
}
NAMES = {"0": "0_no_memory", "1": "1_full_context", "2": "2_rolling_summary", "3": "3_rag", "3L": "3L_rag_lookup",
         "4": "4_append_only", "5": "5_reconciled", "5R": "5R_reconciled_rag"}


def question_files(repo: str) -> list[str]:
    fs = [REPOS[repo]["auto"], f"data/questions/{repo}.jsonl", f"data/questions/{repo}_ai.jsonl"]
    return [f for f in fs if Path(f).exists() and Path(f).read_text().strip()]


def per_question_cost(repo: str) -> dict[str, float]:
    out = {}
    for d in COST_SOURCES[repo]:
        p = Path(d) / "summary.json"
        if not p.exists():
            continue
        for name, s in json.loads(p.read_text()).items():
            if isinstance(s, dict) and s.get("n"):
                out[name] = s["answer_cost_usd"] / s["n"]
    return out


def estimate(seeds: list[int], expect_new: int) -> float:
    total = 0.0
    for repo in REPOS:
        files = question_files(repo)
        n_auto = len(load(REPOS[repo]["auto"]))
        n_new = sum(len(load(f)) for f in files if f != REPOS[repo]["auto"]) or expect_new
        pq = per_question_cost(repo)
        miss = n_new * len(seeds) + n_auto * len([s for s in seeds if s != 0])  # seed 0 auto answers are cached
        sub = {c: pq.get(NAMES[c], max(pq.values())) * miss for c in CONFIGS}
        total += sum(sub.values())
        print(f"{repo}: files {files}; auto {n_auto}, new {n_new}{' (assumed)' if not files[1:] else ''}; "
              f"uncached answers per config {miss}; estimate ${sum(sub.values()):.2f} "
              f"(config 1 ${sub['1']:.2f})")
    return total


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--configs", default=",".join(CONFIGS))
    ap.add_argument("--repos", default="litestar,python-sdk")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--expect-new", type=int, default=60, help="dry run: new questions per repo if none exist yet")
    ap.add_argument("--stop-at", type=float, default=30.0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--scoring-sheet", action="store_true")
    a = ap.parse_args(argv)
    seeds = [int(s) for s in a.seeds.split(",")]
    if a.scoring_sheet:
        for repo in a.repos.split(","):
            qf = [f for f in question_files(repo) if f != REPOS[repo]["auto"]]
            if not qf:
                print(f"{repo}: no manual or verified AI-drafted questions yet")
                continue
            cmd = [sys.executable, "scripts/human_scoring_sheet.py", "--results", f"results/final-{repo}-s0"]
            if Path(f"results/final-{repo}-cfg1-s0").exists():
                cmd += ["--results", f"results/final-{repo}-cfg1-s0"]
            cmd += [
                   "--out", f"data/pilot/{repo}/human_scoring.csv", "--checkers", "QT,MZ", "--all-sources", "--sample", "100"]
            for f in qf:
                cmd += ["--questions", f]
            subprocess.run(cmd, check=True)
        return 0
    spent = LLMClient(load_config()).spent()
    est = estimate(seeds, a.expect_new)
    print(f"estimate ${est:.2f}; running total ${spent:.2f}; after ${spent + est:.2f} (stop line ${a.stop_at:.2f})")
    if a.dry_run:
        return 0
    configs = a.configs.split(",")
    phases = [[c for c in configs if c != "1"], ["1"] if "1" in configs else []]
    bad = []
    for phase in phases:
        if not phase:
            continue
        procs = []
        for repo in a.repos.split(","):
            files = question_files(repo)
            for seed in seeds:
                rid = f"final-{repo}-cfg1-s{seed}" if phase == ["1"] else f"final-{repo}-s{seed}"
                cmd = [sys.executable, "scripts/run_eval.py", "--repo", repo, "--window", REPOS[repo]["window"],
                       "--configs", ",".join(phase), "--run-id", rid, "--seed", str(seed),
                       "--workers", str(a.workers), "--stop-at", str(a.stop_at)]
                if REPOS[repo]["window"] != "pilot":
                    cmd.append("--allow-large")
                for f in files:
                    cmd += ["--questions", f]
                log = Path(f"results/{rid}.log")
                log.parent.mkdir(exist_ok=True)
                procs.append((rid, subprocess.Popen(cmd, stdout=log.open("w"), stderr=subprocess.STDOUT)))
        bad += [rid for rid, p in procs if p.wait() != 0]
        print(f"phase {','.join(phase)} done" + (f"; failed: {', '.join(bad)}" if bad else ""))
    print("failed: " + ", ".join(bad) if bad else "all runs finished")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
