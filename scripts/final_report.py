#!/usr/bin/env python
"""Tables for the final evaluation (PROJECT_GUIDE.md stage 6) from results/final-<repo>-s<seed>/. No LLM calls.

    PYTHONPATH=scripts python scripts/final_report.py                       # -> results/final/
    PYTHONPATH=scripts python scripts/final_report.py --runs python-sdk=results/python-sdk-auto-v4 ...  # any runs

Per repo and question group (all / auto / manual / ai_verified, by the questions' label_source) and configuration:
  main_table.csv     accuracy (mean over seeds; 95% CI by bootstrap over questions of the per-question mean over
                     seeds; seed-to-seed sd), accuracy on answer_changed / unchanged questions, stale-answer rate
                     (stale share on answer_changed questions, with CI), abstain rate
  paired.csv         paired bootstrap over questions: config 5 minus every other configuration (and 5R, 3L pairs)
  by_category.csv    accuracy by category
  cost.csv           tokens per query and memory-upkeep tokens, final and cumulative to each checkpoint (H3)
  ablations.csv      synthetic ablations A/B/C (results/ablations) and real-data H2 counts (results/h2_real)
Pooled rows (repo "both") weight questions equally across repos.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

from pmem.qa.questions import load

OUT = Path("results/final")
GROUP = {"auto_git": "auto", "manual": "manual", "ai_drafted_human_verified": "ai_verified"}
QFILES = {"litestar": ["data/questions/litestar_pilot_auto.jsonl", "data/questions/litestar.jsonl",
                       "data/questions/litestar_ai.jsonl"],
          "python-sdk": ["data/questions/python-sdk_auto.jsonl", "data/questions/python-sdk.jsonl",
                         "data/questions/python-sdk_ai.jsonl"]}
PAIRS = [("5_reconciled", None), ("5R_reconciled_rag", "3L_rag_lookup"), ("5R_reconciled_rag", "5_reconciled")]
B = 5000


def discover(spec: list[str]) -> dict[str, list[Path]]:
    runs = defaultdict(list)
    if spec:
        for s in spec:
            repo, d = s.split("=", 1)
            runs[repo].append(Path(d))
    else:
        for d in sorted(Path("results").glob("final-*-s*")):
            m = re.match(r"final-(.+?)(?:-cfg\w+)?-s(\d+)$", d.name)  # final-<repo>[-cfg1]-s<seed>
            if m and d.is_dir():
                runs[m.group(1)].append(d)
    return runs


def load_rows(dirs: list[Path]) -> dict[str, dict[str, list[dict]]]:
    """config -> qid -> rows (one per seed). Several dirs with different configs for one seed are merged by
    pairing the i-th file of each config; dirs that hold the same config count as separate seeds."""
    out: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for d in dirs:
        for f in d.glob("*.jsonl"):
            if f.stem.endswith(("_audit", "_records")):
                continue
            for r in map(json.loads, f.read_text().splitlines()):
                out[r["config"]][r["qid"]].append(r)
    return out


def qmeta(repo: str) -> dict[str, dict]:
    m = {}
    for f in QFILES.get(repo, []):
        for q in load(f):
            m[q.qid] = {"group": GROUP[q.label_source], "category": q.category, "changed": q.answer_changed}
    return m


def boot_ci(vals: list[float], rnd: random.Random) -> tuple[float, float]:
    if not vals:
        return (float("nan"), float("nan"))
    n = len(vals)
    ms = sorted(sum(vals[rnd.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return ms[int(0.025 * B)], ms[int(0.975 * B) - 1]


def mean(x):
    return sum(x) / len(x) if x else float("nan")


def score(rows: list[dict], label: str = "correct") -> float:
    return mean([r["label"] == label for r in rows])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="*", default=[], help="repo=run_dir (repeatable; default: results/final-*-s*)")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    runs = discover(a.runs)
    if not runs:
        print("no runs found (results/final-<repo>-s<seed>/)", file=sys.stderr)
        return 1
    a.out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(0)
    data = {}  # repo -> config -> qid -> rows
    meta = {}
    for repo, dirs in runs.items():
        data[repo] = load_rows(dirs)
        meta[repo] = qmeta(repo)
    # pooled "both": qids are repo-prefixed already
    data["both"] = defaultdict(dict)
    meta["both"] = {}
    for repo in runs:
        meta["both"].update(meta[repo])
        for c, qs in data[repo].items():
            data["both"][c].update(qs)

    main_rows, cat_rows, pair_rows = [], [], []
    for repo, cfgs in data.items():
        groups = ["all"] + sorted({m["group"] for m in meta[repo].values()})
        for g in groups:
            per_cfg_q = {}
            for c, qs in sorted(cfgs.items()):
                sel = {q: rs for q, rs in qs.items() if q in meta[repo] and (g == "all" or meta[repo][q]["group"] == g)}
                if not sel:
                    continue
                per_cfg_q[c] = {q: score(rs) for q, rs in sel.items()}
                n_seeds = max(len(rs) for rs in sel.values())
                seed_acc = [mean([rs[i]["label"] == "correct" for rs in sel.values() if len(rs) > i])
                            for i in range(n_seeds)]
                vals = list(per_cfg_q[c].values())
                lo, hi = boot_ci(vals, rnd)
                ch = [q for q in sel if meta[repo][q]["changed"]]
                stale = [score(sel[q], "stale") for q in ch]
                slo, shi = boot_ci(stale, rnd)
                main_rows.append({
                    "repo": repo, "group": g, "config": c, "n_questions": len(sel), "seeds": n_seeds,
                    "accuracy": round(mean(vals), 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                    "seed_sd": round((sum((x - mean(seed_acc)) ** 2 for x in seed_acc) / max(len(seed_acc) - 1, 1)) ** .5, 4),
                    "n_changed": len(ch), "accuracy_changed": round(mean([per_cfg_q[c][q] for q in ch]), 4),
                    "accuracy_unchanged": round(mean([per_cfg_q[c][q] for q in sel if q not in ch]), 4),
                    "stale_rate_changed": round(mean(stale), 4), "stale_ci_low": round(slo, 4),
                    "stale_ci_high": round(shi, 4),
                    "abstain_rate": round(mean([score(rs, "abstain") for rs in sel.values()]), 4)})
                for cat in sorted({meta[repo][q]["category"] for q in sel}):
                    qq = [q for q in sel if meta[repo][q]["category"] == cat]
                    cat_rows.append({"repo": repo, "group": g, "config": c, "category": cat, "n": len(qq),
                                     "accuracy": round(mean([per_cfg_q[c][q] for q in qq]), 4)})
            pairs = [(x, y) for x, y in PAIRS for y in ([y] if y else [k for k in per_cfg_q if k != x]) if x in per_cfg_q
                     and y in per_cfg_q]
            for x, y in pairs:
                common = sorted(set(per_cfg_q[x]) & set(per_cfg_q[y]))
                d = [per_cfg_q[x][q] - per_cfg_q[y][q] for q in common]
                n = len(d)
                bs = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) / n for _ in range(B))
                p = 2 * min(sum(b <= 0 for b in bs), sum(b >= 0 for b in bs)) / B
                pair_rows.append({"repo": repo, "group": g, "config_a": x, "config_b": y, "n_questions": n,
                                  "diff": round(mean(d), 4), "ci_low": round(bs[int(0.025 * B)], 4),
                                  "ci_high": round(bs[int(0.975 * B) - 1], 4), "p_two_sided": round(min(p, 1.0), 4)})

    cost_rows = []
    for repo, dirs in runs.items():
        for d in dirs:
            s = json.loads((d / "summary.json").read_text()) if (d / "summary.json").exists() else {}
            for c, v in s.items():
                if not isinstance(v, dict):
                    continue
                usage = v.get("llm_usage_by_tag", {})
                up_in = sum(u["input_tokens"] or 0 for t, u in usage.items() if not t.startswith(("answer:", "judge")))
                up_out = sum(u["output_tokens"] or 0 for t, u in usage.items() if not t.startswith(("answer:", "judge")))
                base = {"repo": repo, "run": d.name, "config": c, "n_questions": v.get("n"),
                        "query_input_tokens_per_q": round(v["answer_input_tokens"] / max(v["n"], 1), 1),
                        "query_output_tokens_per_q": round(v["answer_output_tokens"] / max(v["n"], 1), 1),
                        "mean_context_tokens": v.get("mean_context_tokens_est"),
                        "update_input_tokens_total": up_in, "update_output_tokens_total": up_out,
                        "accuracy": v.get("accuracy")}
                cps = v.get("cumulative_tokens_by_checkpoint") or []
                if not cps:
                    cost_rows.append({**base, "checkpoint_seq": "", "cum_update_tokens": "", "cum_query_tokens": ""})
                for cp in cps:
                    cost_rows.append({**base, "checkpoint_seq": cp["seq"],
                                      "cum_update_tokens": cp["update_input_tokens"] + cp["update_output_tokens"],
                                      "cum_query_tokens": cp["query_input_tokens"] + cp["query_output_tokens"]})

    abl_rows = []
    synth = Path("results/ablations/summary.json")
    if synth.exists():
        for v in json.loads(synth.read_text()):
            abl_rows.append({"data": "synthetic (6 projects)", "variant": v["variant"], "supersedes": v["supersede_decisions"],
                             **{k: v.get(k) for k in ("incorrect_overwrite_rate", "missed_supersede_rate",
                                                      "conflict_precision", "conflict_recall", "final_state_accuracy")}})
    h2 = Path("results/h2_real/summary.json")
    if h2.exists():
        for repo, v in json.loads(h2.read_text()).items():
            for kind in ("rules", "llm_only"):
                if kind in v["replay"]:
                    abl_rows.append({"data": f"{repo} full replay", "variant": kind,
                                     "supersedes": v["replay"][kind]["SUPERSEDE"], "flags": v["replay"][kind]["FLAG"]})
                abl_rows.append({"data": f"{repo} counterfactual", "variant": kind,
                                 "supersedes": v["counterfactual"][kind]["SUPERSEDE"],
                                 "flags": v["counterfactual"][kind]["FLAG"]})
        sc = Path("results/h2_real/overwrite_scores.json")
        if sc.exists():
            s = json.loads(sc.read_text())
            abl_rows.append({"data": "python-sdk human labels", "variant": "rules",
                             "incorrect_overwrite_rate": s.get("incorrect_overwrite_rules")})
            abl_rows.append({"data": "python-sdk human labels", "variant": "llm_only",
                             "incorrect_overwrite_rate": s.get("incorrect_overwrite_llm_only")})

    for name, rows in (("main_table", main_rows), ("paired", pair_rows), ("by_category", cat_rows),
                       ("cost", cost_rows), ("ablations", abl_rows)):
        if not rows:
            continue
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with (a.out / f"{name}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
        print(f"{a.out / name}.csv: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
