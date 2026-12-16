#!/usr/bin/env python
"""Figures for the final report (report/figures/). No LLM calls.

    PYTHONPATH=scripts:src .venv/bin/python scripts/report_figures.py

- pipeline.pdf: the update pipeline and the answer path (a drawing, no data).
- answer_types.pdf: share of correct / abstain / incorrect / stale answers per configuration, pooled over both
  repositories and the 3 answer seeds of the final evaluation (results/final-<repo>-s<seed>/<config>.jsonl).
- h3_accuracy_vs_tokens.png: drawn by scripts/h3_figure.py from results/final/ (run with PYTHONPATH=scripts).
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path("report/figures")
CONFIGS = [("3_rag", "3 RAG"), ("3L_rag_lookup", "3L RAG+lookup"), ("4_append_only", "4 append-only"),
           ("5_reconciled", "5 reconciled"), ("5R_reconciled_rag", "5R records+RAG")]
LABELS = [("correct", "correct", "#4C72B0"), ("abstain", "don't know", "#C9CED6"),
          ("incorrect", "incorrect", "#DD8452"), ("stale", "stale", "#C44E52")]


def answer_types() -> dict:
    shares = {}
    for cfg, _ in CONFIGS:
        c = Counter()
        for repo in ("litestar", "python-sdk"):
            for seed in (0, 1, 2):
                for line in open(f"results/final-{repo}-s{seed}/{cfg}.jsonl"):
                    c[json.loads(line)["label"]] += 1
        n = sum(c.values())
        shares[cfg] = {k: c[k] / n for k, _, _ in LABELS} | {"n": n}
    fig, ax = plt.subplots(figsize=(3.4, 1.9))
    for i, (cfg, name) in enumerate(CONFIGS):
        left = 0.0
        for k, _, col in LABELS:
            w = shares[cfg][k]
            ax.barh(i, w, left=left, color=col, height=0.62, edgecolor="white", linewidth=0.5)
            if w >= 0.06:
                ax.text(left + w / 2, i, f"{100 * w:.0f}", ha="center", va="center", fontsize=6.5,
                        color="white" if k == "correct" else "black")
            left += w
    ax.set_yticks(range(len(CONFIGS)), [n for _, n in CONFIGS], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1], ["0", "25", "50", "75", "100%"], fontsize=6.5)
    ax.spines[["top", "right"]].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in LABELS]
    ax.legend(handles, [l for _, l, _ in LABELS], ncol=4, fontsize=6, frameon=False, loc="lower center",
              bbox_to_anchor=(0.42, 1.0), handlelength=1, columnspacing=0.8)
    fig.tight_layout(pad=0.2)
    fig.savefig(OUT / "answer_types.pdf")
    plt.close(fig)
    return shares


def box(ax, x, y, w, h, text, fc="#EEF2F7", ec="#4A5568", fs=6.3, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.02", fc=fc, ec=ec, lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal",
            linespacing=1.15)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=0.7, color="#4A5568",
                                                                  shrinkA=0, shrinkB=0, mutation_scale=7))


def pipeline() -> None:
    fig, ax = plt.subplots(figsize=(7.0, 2.05))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3)
    ax.axis("off")
    # update path
    ax.text(0.05, 2.88, "Update path (per event, in time order)", fontsize=6.8, weight="bold", va="top")
    box(ax, 0.05, 1.7, 1.25, 0.9, "GitHub events\ncommits, PRs,\nissues, reviews,\ncomments", fc="#FFFFFF")
    steps = [("1 Extract", "LLM: claims as JSON\n(entity, attribute,\nvalue, span)"),
             ("2 Verify", "span in event +\nentailment check;\nelse reject"),
             ("3 Candidates", "same entity key,\nthen embedding\nsimilarity (top 5)"),
             ("4 Relate", "LLM, 3 samples:\nsupersedes / contra-\ndicts / consistent"),
             ("5 Rules", "later? authority\n>= 2 and >= old?\nagreement >= tau?\n+ fixes F1-F4")]
    x = 1.55
    for i, (title, body) in enumerate(steps):
        box(ax, x, 1.7, 1.2, 0.9, "", fc="#EEF2F7" if i != 4 else "#FFF4D6")
        ax.text(x + 0.6, 2.47, title, ha="center", va="center", fontsize=6.5, weight="bold")
        ax.text(x + 0.6, 2.02, body, ha="center", va="center", fontsize=5.6, linespacing=1.1)
        arrow(ax, x - 0.25, 2.15, x, 2.15)
        x += 1.45
    box(ax, 8.82, 1.7, 1.13, 0.9, "Records\nproposed / active /\nsuperseded /\nflagged / rejected", fc="#E3F1E6", fs=5.8)
    arrow(ax, 8.57, 2.15, 8.82, 2.15)
    # answer path
    ax.text(0.05, 1.42, "Answer path (question with an as-of time T)", fontsize=6.8, weight="bold", va="top")
    box(ax, 0.05, 0.1, 1.25, 0.95, "Question\n\"As of T, is PR\n#N merged?\"", fc="#FFFFFF")
    box(ax, 1.55, 0.6, 2.85, 0.45, "Records valid at T (status markers, event ids)\n2,000 tokens; 5R: 1k records + 1k RAG chunks", fs=5.4)
    box(ax, 1.55, 0.1, 2.85, 0.45, "Git metadata lookup, no LLM: PR state, author,\nmerger, approvers; issue state; path authors", fc="#FFF4D6", fs=5.4)
    box(ax, 4.7, 0.1, 1.5, 0.95, "Answer LLM\nanswer + cited\nevent ids", fs=6.0)
    box(ax, 6.5, 0.1, 1.7, 0.95, "Citation post-check\nkeep only ids that\nare in the context", fc="#E3F1E6", fs=5.9)
    box(ax, 8.5, 0.1, 1.45, 0.95, "Demo: the same\nrecords + lookup\nas 5 read-only\nMCP tools", fc="#FFFFFF", ec="#A0AEC0", fs=5.6)
    arrow(ax, 1.3, 0.82, 1.55, 0.82)
    arrow(ax, 1.3, 0.32, 1.55, 0.32)
    arrow(ax, 4.4, 0.82, 4.7, 0.7)
    arrow(ax, 4.4, 0.32, 4.7, 0.45)
    arrow(ax, 6.2, 0.57, 6.5, 0.57)
    ax.plot([9.38, 9.38, 3.8], [1.7, 1.56, 1.56], color="#4A5568", lw=0.7)
    arrow(ax, 3.8, 1.56, 3.8, 1.05)
    fig.tight_layout(pad=0.1)
    fig.savefig(OUT / "pipeline.pdf")
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pipeline()
    s = answer_types()
    import h3_figure
    h3_figure.main(["--out", str(OUT / "h3_accuracy_vs_tokens.png")])
    print(json.dumps({k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in s.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
