"""Metric definitions (PROJECT_GUIDE.md §5 stage 6 table). Input rows are per-question result dicts."""

from __future__ import annotations

from collections import defaultdict


def _rate(rows, label):
    return round(sum(r["label"] == label for r in rows) / len(rows), 4) if rows else None


def citation_stats(rows: list[dict]) -> dict:
    """Before = raw cited ids that are not exactly an event id of the context bundle; after the post-check every
    kept id is one, so 'after' reports what was removed (dropped) or repaired (header copied -> id)."""
    raw = sum(len(r.get("cited_raw", r["cited"])) for r in rows)
    exact_ok = sum(1 for r in rows for i in r.get("cited_raw", r["cited"]) if i in set(r["context_event_ids"]))
    dropped = sum(len(r.get("cited_dropped", [])) for r in rows)
    return {"citations_raw": raw,
            "invalid_citation_rate_raw": round((raw - exact_ok) / raw, 4) if raw else None,
            "citation_dropped_rate": round(dropped / raw, 4) if raw else None,
            "citations_normalized": sum(r.get("cited_normalized", 0) for r in rows),
            "rows_citations_invalid": sum(bool(r.get("citations_invalid")) for r in rows),
            "invalid_citation_rate_after": 0.0 if raw else None}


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
