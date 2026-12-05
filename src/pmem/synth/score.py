"""Scores for the synthetic histories (PROJECT_GUIDE.md §5 stage 5/6).

Event-level, from the reconciled memory's audit_log:
  conflict P/R            gold: event states a value that contradicts/supersedes the current one;
                          system: some audit row of the event has relation contradicts/supersedes
  incorrect_overwrite     SUPERSEDE decisions (incl. PROMOTED_SUPERSEDE) on events where no supersede is correct,
                          over all SUPERSEDE decisions
  missed_supersede        events where a supersede is correct but none happened, over those events
  final_state_accuracy    per gold entity: an active record states the gold value and no active record states
                          another of that entity's candidate values
"""

from __future__ import annotations

from collections import defaultdict

from .generate import ENTITIES, SynthEvent, gold_final_state

SUP = {"SUPERSEDE", "PROMOTED_SUPERSEDE"}


def score(events: list[SynthEvent], audit_rows: list[dict], active_values: list[tuple[str, str]]) -> dict:
    rows_by_event = defaultdict(list)
    for r in audit_rows:
        rows_by_event[r["event_id"]].append(r)
    tp = fp = fn = 0
    sup_total = sup_wrong = 0
    should = missed = 0
    for se in events:
        eid = se.event.event_id
        gold_conf = any(g.relation in ("contradicts", "supersedes") for g in se.gold)
        sys_conf = any(r["relation"] in ("contradicts", "supersedes") for r in rows_by_event[eid])
        tp += gold_conf and sys_conf
        fp += sys_conf and not gold_conf
        fn += gold_conf and not sys_conf
        n_sup = sum(r["decision"] in SUP for r in rows_by_event[eid])
        correct_sup = any(g.should_supersede for g in se.gold)
        sup_total += n_sup
        if n_sup and not correct_sup:
            sup_wrong += n_sup
        if correct_sup:
            should += 1
            missed += n_sup == 0
    final = gold_final_state(events)
    ok = 0
    for ent, val in final.items():
        values = _values(ent)
        stated = {v for v in values for _, av in active_values if v.lower() in av.lower()}
        ok += stated == {val}
    return {
        "events": len(events),
        "conflict_precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "conflict_recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "supersede_decisions": sup_total,
        "incorrect_overwrite_rate": round(sup_wrong / sup_total, 4) if sup_total else None,
        "missed_supersede_rate": round(missed / should, 4) if should else None,
        "final_state_accuracy": round(ok / len(final), 4) if final else None,
        "final_state_entities": len(final),
        # raw counts, so rates can be pooled over projects
        "counts": {"conf_tp": tp, "conf_fp": fp, "conf_fn": fn, "sup_total": sup_total, "sup_wrong": sup_wrong,
                   "should_supersede": should, "missed_supersede": missed, "final_ok": ok, "final_n": len(final)},
    }


def _values(entity: str) -> list[str]:
    if entity in ENTITIES:
        return ENTITIES[entity][2]
    for _, (_, _, _, (lk, _, lvals)) in ENTITIES.items():
        if lk == entity:
            return lvals
    return []
