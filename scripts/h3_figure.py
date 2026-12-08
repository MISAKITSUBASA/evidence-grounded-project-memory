#!/usr/bin/env python
"""H3 figure: accuracy vs LLM tokens, every configuration, from results/final/{main_table,cost}.csv. No LLM calls.

    PYTHONPATH=scripts python scripts/h3_figure.py                      # -> results/final/h3_accuracy_vs_tokens.png
    PYTHONPATH=scripts python scripts/h3_figure.py --tables DIR --out FILE --title-note "provisional"

Tokens = memory upkeep (every non-answer LLM call: extraction, verification, relation labels, summaries) plus queries
(answer calls), input + output, cache hits included, i.e. what a configuration costs on its own. Totals are cumulative
to the last checkpoint and averaged over seeds. Local embedding compute (configs 3, 3L, 4, 5, 5R) is not counted.
Left: one point per configuration (95% CI on accuracy), log x. Right, when the runs logged per-checkpoint totals:
cumulative tokens at each checkpoint.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# fixed categorical order (one slot per configuration, never cycled) + a marker as secondary encoding
STYLE = {
    "0_no_memory": ("0 no memory", "#257de0", "o"),
    "1_full_context": ("1 full context", "#f47230", "s"),
    "2_rolling_summary": ("2 rolling summary", "#00b894", "^"),
    "3_rag": ("3 RAG", "#f2a600", "v"),
    "3L_rag_lookup": ("3L RAG + lookup", "#ee7fac", "D"),
    "4_append_only": ("4 append-only", "#008a17", "P"),
    "5_reconciled": ("5 reconciled", "#6a4ce2", "*"),
    "5R_reconciled_rag": ("5R reconciled + RAG", "#ec4647", "X"),
}
TEXT, GRID = "#333333", "#e6e6e6"


def read(p: Path) -> list[dict]:
    return list(csv.DictReader(p.open())) if p.exists() else []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tables", type=Path, default=Path("results/final"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--group", default="all")
    ap.add_argument("--title-note", default="")
    a = ap.parse_args(argv)
    out = a.out or a.tables / "h3_accuracy_vs_tokens.png"
    main_rows = [r for r in read(a.tables / "main_table.csv") if r["group"] == a.group and r["config"] in STYLE]
    cost = [r for r in read(a.tables / "cost.csv") if r["config"] in STYLE]
    totals = defaultdict(list)  # (repo, config) -> total tokens per run at the last checkpoint
    curves = defaultdict(lambda: defaultdict(list))  # (repo, config) -> checkpoint_seq -> totals over runs
    by_run = defaultdict(list)
    for r in cost:
        by_run[(r["repo"], r["config"], r["run"])].append(r)
    for (repo, cfg, _), rs in by_run.items():
        cps = [r for r in rs if r["checkpoint_seq"]]
        if cps:
            for r in cps:
                curves[(repo, cfg)][int(r["checkpoint_seq"])].append(int(r["cum_update_tokens"]) + int(r["cum_query_tokens"]))
            last = max(cps, key=lambda r: int(r["checkpoint_seq"]))
            totals[(repo, cfg)].append(int(last["cum_update_tokens"]) + int(last["cum_query_tokens"]))
        else:
            r = rs[0]
            q = (float(r["query_input_tokens_per_q"]) + float(r["query_output_tokens_per_q"])) * int(r["n_questions"])
            totals[(repo, cfg)].append(int(r["update_input_tokens_total"]) + int(r["update_output_tokens_total"]) + q)
    repos = sorted({r["repo"] for r in main_rows if r["repo"] != "both" and (r["repo"], r["config"]) in totals})
    if not repos:
        print("nothing to plot: need main_table.csv and cost.csv with matching repos/configs")
        return 1
    has_curves = any(curves)
    fig, axes = plt.subplots(len(repos), 2 if has_curves else 1, figsize=(11 if has_curves else 6.2, 4.2 * len(repos)),
                             squeeze=False)
    for i, repo in enumerate(repos):
        ax = axes[i][0]
        for r in sorted(main_rows, key=lambda r: list(STYLE).index(r["config"])):
            if r["repo"] != repo or (repo, r["config"]) not in totals:
                continue
            name, color, mk = STYLE[r["config"]]
            x = sum(totals[(repo, r["config"])]) / len(totals[(repo, r["config"])])
            y, lo, hi = float(r["accuracy"]), float(r["ci_low"]), float(r["ci_high"])
            ax.errorbar([x], [y], yerr=[[y - lo], [hi - y]], fmt=mk, color=color, ms=12 if mk == "*" else 9, mec="white", mew=1.2,
                        elinewidth=1.5, capsize=0, label=name, zorder=3)
            off = (7, -13) if r["config"] == "5_reconciled" else (7, 3) if r["config"] == "5R_reconciled_rag" else (7, -3)
            ax.annotate(name.split(" ")[0], (x, y), xytext=off, textcoords="offset points", fontsize=8, color=TEXT)
        ax.set_xscale("log")
        ax.set_ylim(-0.03, 1.03)
        ax.set_xlabel("LLM tokens to the last checkpoint (memory upkeep + queries, log scale)", color=TEXT)
        ax.set_ylabel(f"accuracy ({a.group} questions)", color=TEXT)
        ax.set_title(f"{repo}{' - ' + a.title_note if a.title_note else ''}", color=TEXT, fontsize=11, loc="left")
        if has_curves:
            ax2 = axes[i][1]
            for cfg in STYLE:
                pts = curves.get((repo, cfg))
                if not pts:
                    continue
                name, color, mk = STYLE[cfg]
                xs = sorted(pts)
                ax2.plot(range(1, len(xs) + 1), [sum(pts[s]) / len(pts[s]) for s in xs], color=color, lw=2, marker=mk,
                         ms=11 if mk == "*" else 8, mec="white", mew=1.2, label=name)
            ax2.set_yscale("log")
            ax2.set_xlabel("checkpoint", color=TEXT)
            ax2.set_ylabel("cumulative LLM tokens (log scale)", color=TEXT)
            ax2.set_title(f"{repo}: cost growth over the window (5 and 5R share memory upkeep)", color=TEXT,
                          fontsize=10, loc="left")
            ax2.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        for x in axes[i]:
            x.grid(True, color=GRID, lw=0.8)
            x.set_axisbelow(True)
            for s in ("top", "right"):
                x.spines[s].set_visible(False)
            x.tick_params(colors=TEXT, labelsize=8)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4 if has_curves else 2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, (0.1 if has_curves else 0.16) / len(repos), 1, 1))
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
