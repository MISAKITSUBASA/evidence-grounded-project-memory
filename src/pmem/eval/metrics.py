"""Metric definitions (PROJECT_GUIDE.md §5 stage 6 table). Input rows are per-question result dicts."""

from __future__ import annotations

from collections import defaultdict


def _rate(rows, label):
    return round(sum(r["label"] == label for r in rows) / len(rows), 4) if rows else None


def summarize(rows: list[dict]) -> dict:
    out: dict = {"n": len(rows), "accuracy": _rate(rows, "correct"), "abstain_rate": _rate(rows, "abstain")}
    changed = [r for r in rows if r["answer_changed"]]
    out["stale_rate_on_changed"] = _rate(changed, "stale")
    out["accuracy_changed"] = _rate(changed, "correct")
    out["accuracy_unchanged"] = _rate([r for r in rows if not r["answer_changed"]], "correct")
    out["n_changed"] = len(changed)
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    out["accuracy_by_category"] = {k: _rate(v, "correct") for k, v in sorted(by_cat.items())}
    att = by_cat.get("attribution", [])
    out["attribution_accuracy"] = _rate(att, "correct")
    out["answer_input_tokens"] = sum(r["answer_input_tokens"] for r in rows)
    out["answer_output_tokens"] = sum(r["answer_output_tokens"] for r in rows)
    out["mean_context_tokens_est"] = round(sum(r["context_tokens"] for r in rows) / len(rows), 1) if rows else None
    out["truncated_contexts"] = sum(r.get("truncated", False) for r in rows)
    return out
