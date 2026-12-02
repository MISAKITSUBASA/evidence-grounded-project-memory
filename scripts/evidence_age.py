#!/usr/bin/env python
"""Evidence age of each auto question and accuracy by age bucket, per configuration (no LLM calls).

Age = gap from the most recent gold evidence event of the question to its checkpoint:
  * events: checkpoint seq - evidence seq
  * tokens: tokens of the events after the evidence up to and including the checkpoint, rendered as config (1)
    renders them (CHARS_PER_TOKEN estimate). A capped full-context window of C tokens keeps the newest events, so
    it can contain the evidence only if age_tokens < C (minus the evidence event itself).

    python scripts/evidence_age.py  ->  results/evidence_age.json
"""
import json
from collections import defaultdict
from pathlib import Path

import yaml

from pmem.baselines.base import CHARS_PER_TOKEN, render_event
from pmem.events.store import EventStore

BUCKETS = [(0, 80_000, "<80k"), (80_000, 200_000, "80k-200k"), (200_000, 1_000_000, "200k-1M"),
           (1_000_000, 10**12, ">1M")]
RUNS = {
    "litestar": {"questions": "data/questions/litestar_pilot_auto.jsonl", "window": "pilot", "results": {
        "0_no_memory": "results/litestar-pilot-cfg0-5/0_no_memory.jsonl",
        "1_full_context": "results/litestar-pilot-cfg0-5/1_full_context.jsonl",
        "1_full_context_uncapped": "results/litestar-pilot-cfg1-uncapped/1_full_context_uncapped.jsonl",
        "2_rolling_summary": "results/litestar-pilot-cfg0-5/2_rolling_summary.jsonl",
        "3_rag": "results/litestar-pilot-cfg0-5/3_rag.jsonl",
        "4_append_only": "results/litestar-pilot-cfg5-v3/4_append_only.jsonl",
        "5_reconciled": "results/litestar-pilot-cfg5-v3/5_reconciled.jsonl",
        "5_reconciled_nolookup": "results/litestar-pilot-cfg5-v3/5_reconciled_nolookup.jsonl"}},
    "python-sdk": {"questions": "data/questions/python-sdk_auto.jsonl", "window": "eval", "results": {
        n: f"results/python-sdk-auto/{n}.jsonl" for n in
        ["0_no_memory", "1_full_context", "2_rolling_summary", "3_rag", "4_append_only", "5_reconciled",
         "5_reconciled_nolookup"]}},
}


def bucket(t: int) -> str:
    return next(name for lo, hi, name in BUCKETS if lo <= t < hi)


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(int(p * len(xs)), len(xs) - 1)] if xs else None


def main():
    repos = {r["id"]: r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"]}
    out = {}
    for rid, spec in RUNS.items():
        rc = repos[rid]
        w = rc[spec["window"]]
        evs = EventStore(Path("data/events") / f"{rid}.sqlite").by_seq_range(rc["name"], w["start_seq"],
                                                                           w["end_seq"] + 1, rc["fetched_at"])
        seq_of = {e.event_id: e.seq for e in evs}
        cum, tot = {}, 0  # cumulative tokens up to and including seq
        for e in evs:
            tot += int((len(render_event(e)) + 2) / CHARS_PER_TOKEN)
            cum[e.seq] = tot
        ages = {}
        for q in map(json.loads, Path(spec["questions"]).read_text().splitlines()):
            ev_seq = max(seq_of[i] for i in q["evidence_event_ids"] if i in seq_of)
            ages[q["qid"]] = {"events": q["checkpoint_seq"] - ev_seq, "tokens": cum[q["checkpoint_seq"]] - cum[ev_seq],
                              "template": q["template"]}
        ev_ages = [a["events"] for a in ages.values()]
        tok_ages = [a["tokens"] for a in ages.values()]
        dist = {"n": len(ages),
                "events": {"min": min(ev_ages), "p25": pct(ev_ages, .25), "median": pct(ev_ages, .5),
                           "p75": pct(ev_ages, .75), "max": max(ev_ages)},
                "tokens": {"min": min(tok_ages), "p25": pct(tok_ages, .25), "median": pct(tok_ages, .5),
                           "p75": pct(tok_ages, .75), "max": max(tok_ages)},
                "by_bucket": {b: sum(bucket(t) == b for t in tok_ages) for _, _, b in BUCKETS}}
        acc = {}
        for cfg, path in spec["results"].items():
            p = Path(path)
            if not p.exists():
                continue
            by = defaultdict(list)
            for r in map(json.loads, p.read_text().splitlines()):
                by[bucket(ages[r["qid"]]["tokens"])].append(r["label"] == "correct")
            acc[cfg] = {b: (round(sum(v) / len(v), 3), len(v)) for _, _, b in BUCKETS if (v := by.get(b))}
        out[rid] = {"distribution": dist, "accuracy_by_age_bucket [acc, n]": acc,
                    "per_question": ages}
    Path("results/evidence_age.json").write_text(json.dumps(out, indent=2))
    for rid, o in out.items():
        print(rid, json.dumps(o["distribution"]))
        for cfg, a in o["accuracy_by_age_bucket [acc, n]"].items():
            print(f"  {cfg:26s} {a}")


if __name__ == "__main__":
    main()
