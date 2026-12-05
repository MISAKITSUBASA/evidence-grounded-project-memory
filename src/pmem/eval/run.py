"""Main evaluation loop (PROJECT_GUIDE.md §5 stage 3/6).

For each configuration: feed the event stream in seq order; right after the event at a checkpoint's seq is
ingested, ask every question for that checkpoint. A configuration therefore never holds an event after the
checkpoint, and every configuration also filters by ``as_of`` itself.
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Callable

from pmem.events.schema import Event
from pmem.llm import LLMClient
from pmem.qa.answer import answer
from pmem.qa.citations import check_citations
from pmem.qa.judge import grade
from pmem.qa.questions import Question

from .metrics import citation_stats, summarize


def run_config(system, events: list[Event], questions: list[Question], client: LLMClient, repo: str,
               judge_client: LLMClient | None, log=print, seed: int = 0) -> list[dict]:
    by_seq: dict[int, list[Question]] = defaultdict(list)
    last_seq = events[-1].seq if events else -1
    for q in questions:
        by_seq[q.checkpoint_seq if q.checkpoint_seq is not None else last_seq].append(q)
    ts_of = {e.event_id: e.ts for e in events}
    rows = []
    start_id = client.db.execute("SELECT COALESCE(MAX(id), 0) FROM usage").fetchone()[0]
    system.cumulative_tokens = []  # H3: tokens spent up to each checkpoint (update = memory upkeep, query = answers)
    for e in events:
        system.ingest(e)
        for q in by_seq.get(e.seq, []):
            ctx = system.context_for(q.question, q.checkpoint)
            r = answer(client, repo, q.question, q.checkpoint, ctx, tag=f"answer:{system.name}", seed=seed)
            label, method = grade(judge_client, q, r.parsed)
            raw = list((r.parsed or {}).get("evidence_event_ids", []) or [])
            chk = check_citations(raw, ctx.source_event_ids)  # same deterministic post-check for every config
            cited = chk["cited"]
            rows.append({
                "config": system.name, "qid": q.qid, "checkpoint": q.checkpoint, "category": q.category,
                "template": q.template, "answer_changed": q.answer_changed, "gold": q.answer,
                "pred": (r.parsed or {}).get("answer"), "unknown": (r.parsed or {}).get("unknown"),
                "label": label, "judge_method": method, "cited_raw": raw, "cited": cited,
                "cited_dropped": chk["cited_dropped"], "cited_normalized": chk["cited_normalized"],
                "citations_invalid": chk["citations_invalid"],
                "cited_ok": {i: (i in ts_of and ts_of[i] <= q.checkpoint) for i in cited},
                "context_tokens": ctx.tokens, "truncated": ctx.truncated, "context_event_ids": ctx.source_event_ids,
                "answer_input_tokens": r.input_tokens, "answer_output_tokens": r.output_tokens,
                "answer_cost_usd": r.cost_usd, "context_build_cost_usd": ctx.llm_cost_usd,
            })
            log(f"  {system.name} {q.qid} {label:9s} ({method})")
        if e.seq in by_seq:
            system.cumulative_tokens.append(cumulative_usage(client, start_id, e.seq, e.ts, len(by_seq[e.seq])))
    return rows


def cumulative_usage(client: LLMClient, start_id: int, seq: int, ts: str, n_questions: int) -> dict:
    """Token totals of this process's run since the configuration started (cache hits included: what the configuration
    would cost on its own). ``answer:*`` tags are queries; ``judge`` (grading) is not the system's cost; every other tag is memory upkeep."""
    out = {"seq": seq, "as_of": ts, "questions_at_checkpoint": n_questions}
    for kind, cond in (("update", "tag NOT LIKE 'answer:%' AND tag NOT LIKE 'judge%'"), ("query", "tag LIKE 'answer:%'")):
        it, ot, n = client.db.execute(
            f"SELECT COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0), COUNT(*) FROM usage "
            f"WHERE id > ? AND run_id = ? AND {cond}", (start_id, client.run_id)).fetchone()
        out[f"{kind}_input_tokens"], out[f"{kind}_output_tokens"], out[f"{kind}_calls"] = it, ot, n
    return out


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def run(
    run_id: str, repo: str, events: list[Event], questions: list[Question],
    systems: dict[str, Callable[[], object]], client: LLMClient, judge_client: LLMClient | None,
    out_root: Path = Path("results"), config_snapshot: dict | None = None, log=print, seed: int = 0,
) -> dict:
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=True)
    # several processes may write different configurations into the same run directory: merge, don't clobber
    prev_cfg = json.loads((out / "config.json").read_text()) if (out / "config.json").exists() else {}
    (out / "config.json").write_text(json.dumps({
        "run_id": run_id, "repo": repo, "git_sha": git_sha(), "started": dt.datetime.now(dt.timezone.utc).isoformat(),
        "configs": sorted(set(prev_cfg.get("configs", [])) | set(systems)), "n_events": len(events), "n_questions": len(questions),
        "event_seq_range": [events[0].seq, events[-1].seq] if events else None, "config": config_snapshot or {},
    }, indent=2))
    summary = {}
    for name, make in systems.items():
        first_usage_id = client.db.execute("SELECT COALESCE(MAX(id), 0) FROM usage").fetchone()[0]
        system = make()
        rows = run_config(system, events, questions, client, repo, judge_client, log, seed=seed)
        (out / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        store = getattr(system, "store", None)
        if store is not None:  # config (5): keep the audit log and final records for error analysis
            (out / f"{name}_audit.jsonl").write_text("".join(json.dumps(r) + "\n" for r in store.audit_rows()))
            recs = store.current(("active", "proposed", "flagged", "superseded"))
            (out / f"{name}_records.jsonl").write_text("".join(json.dumps(r.__dict__) + "\n" for r in recs))
        s = summarize(rows)
        s["cited_valid_share"] = (round(sum(v for r in rows for v in r["cited_ok"].values()) /
                                        max(sum(len(r["cited_ok"]) for r in rows), 1), 4))
        s.update(citation_stats(rows))
        s["answer_cost_usd"] = round(sum(r["answer_cost_usd"] for r in rows), 6)
        s["cumulative_tokens_by_checkpoint"] = getattr(system, "cumulative_tokens", [])
        if getattr(system, "cap_stats", None) is not None:
            s["relate_candidate_cap"] = {"cap": system.candidate_cap, **system.cap_stats}
        stream = getattr(system, "stream", None)
        if stream is not None:
            s["extract_tokens_in_out_incl_cache"] = [stream.input_tokens, stream.output_tokens]
            s["extract_key_cap"] = {"cap": stream.key_cap, "events_capped": stream.capped_events,
                                    "final_keys": len(stream.keys)}
        # every LLM call made while running this configuration, by tag; billed = cache misses only,
        # token_cost = tokens x price including cache hits (what the config would cost on its own)
        s["llm_usage_by_tag"] = {
            tag: {"calls": n, "billed_usd": round(b or 0, 6), "token_cost_usd": round(t or 0, 6), "input_tokens": it,
                  "output_tokens": ot}
            for tag, n, b, t, it, ot in client.db.execute(
                "SELECT tag, COUNT(*), SUM(cost_usd*(1-cached)), SUM(cost_usd), SUM(input_tokens), SUM(output_tokens) "
                "FROM usage WHERE id > ? AND run_id = ? GROUP BY tag", (first_usage_id, client.run_id))
        }
        summary[name] = s
        log(f"{name}: accuracy={s['accuracy']} stale={s['stale_rate_on_changed']} n={s['n']}")
        merged = json.loads((out / "summary.json").read_text()) if (out / "summary.json").exists() else {}
        merged[name] = s
        (out / "summary.json").write_text(json.dumps(merged, indent=2))  # written after each configuration
    return summary
