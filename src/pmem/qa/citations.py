"""Deterministic citation post-check, applied to every configuration's answer.

A cited id is kept only if it is an event id present in the context bundle (``ContextBundle.source_event_ids``).
One normalization is allowed: models sometimes copy a whole event header such as
``[pr:4760:merged | 2026-05-11T15:29:47Z | pr_merged | cofin]``; the leading token before `` | `` is used when it
is exactly a context event id. Nothing else is repaired and no id is ever added. If the answer cited something
but nothing survives, the row is flagged ``citations_invalid``; the answer itself is kept.
"""

from __future__ import annotations


def _normalize(raw: str) -> str:
    return raw.strip().strip("[]").split(" | ", 1)[0].strip()


def check_citations(cited: list[str], context_ids: list[str]) -> dict:
    allowed = set(context_ids)
    valid, dropped, normalized = [], [], 0
    for raw in cited or []:
        if not isinstance(raw, str):
            dropped.append(str(raw))
            continue
        if raw in allowed:
            cand = raw
        else:
            cand = _normalize(raw)
            if cand not in allowed:
                dropped.append(raw)
                continue
            normalized += 1
        if cand not in valid:
            valid.append(cand)
    return {"cited": valid, "cited_dropped": dropped, "cited_normalized": normalized,
            "citations_invalid": bool(cited) and not valid}
