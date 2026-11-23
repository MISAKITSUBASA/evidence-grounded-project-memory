#!/usr/bin/env python
"""Stage 1e (agent part): measure extraction and RAG-answer cost on the pilot window.

    python scripts/run_pilot.py litestar --trial 8      # extraction on 8 events of different kinds; prints unit cost
    python scripts/run_pilot.py litestar --full         # extraction on every event in the window
    python scripts/run_pilot.py litestar --rag          # RAG (config 3) answers to cost-probe questions

All LLM calls go through pmem.llm.LLMClient (disk cache, usage log, budget cap from configs/default.yaml).
Outputs go to results/pilot/ and data/pilot/<id>/.
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

import yaml

from pmem.baselines.rag import RAG
from pmem.events.store import EventStore
from pmem.llm import LLMClient, load_config, load_dotenv
from pmem.memory.extract import extract, render_event
from pmem.qa.answer import answer

OUT = Path("results/pilot")


def window(rc):
    p = rc["pilot"]
    store = EventStore(Path("data/events") / f"{rc['id']}.sqlite")
    return store.by_seq_range(rc["name"], p["start_seq"], p["end_seq"] + 1, rc["fetched_at"])


def trial_sample(evs, n):
    """First event of each kind, then fill in seq order; returned in seq order."""
    picked, kinds = [], set()
    for e in evs:
        if e.kind not in kinds:
            kinds.add(e.kind)
            picked.append(e)
    for e in evs:
        if len(picked) >= n:
            break
        if e not in picked:
            picked.append(e)
    return sorted(picked[:n], key=lambda e: e.seq)


def run_extraction(client, rc, evs, label):
    keys: list[str] = []
    rows, claims_out = [], []
    for e in evs:
        claims, info = extract(client, e, keys)
        for c in claims:
            if c.entity not in keys:
                keys.append(c.entity)
            claims_out.append({"event_id": e.event_id, "seq": e.seq, "kind": e.kind, **c.model_dump()})
        rows.append({**info, "seq": e.seq, "kind": e.kind, "n_claims": len(claims),
                     "prompt_chars": len(render_event(e))})
        print(f"  seq {e.seq} {e.kind:13s} claims={len(claims)} in={info['input_tokens']} out={info['output_tokens']} "
              f"${info['cost_usd']:.5f}{' (cached)' if info['cached'] else ''}", file=sys.stderr)
    n = len(rows)
    tot_cost = sum(r["cost_usd"] for r in rows)
    summary = {
        "label": label, "events": n, "claims": len(claims_out), "rejected": sum(r["rejected"] for r in rows),
        "input_tokens": sum(r["input_tokens"] for r in rows), "output_tokens": sum(r["output_tokens"] for r in rows),
        "cost_usd_this_run": round(tot_cost, 6),
        "mean_cost_per_event_usd": round(tot_cost / n, 6) if n else 0,
        "mean_input_tokens_per_event": round(sum(r["input_tokens"] for r in rows) / n, 1) if n else 0,
        "mean_output_tokens_per_event": round(sum(r["output_tokens"] for r in rows) / n, 1) if n else 0,
        "tokens_per_char_input": round(sum(r["input_tokens"] for r in rows) / max(sum(r["prompt_chars"] for r in rows), 1), 4),
        "distinct_entity_keys": len(keys),
        "by_kind": {},
    }
    for k in sorted({r["kind"] for r in rows}):
        rs = [r for r in rows if r["kind"] == k]
        summary["by_kind"][k] = {"events": len(rs), "claims": sum(r["n_claims"] for r in rs),
                                 "mean_cost_usd": round(sum(r["cost_usd"] for r in rs) / len(rs), 6),
                                 "mean_input_tokens": round(sum(r["input_tokens"] for r in rs) / len(rs), 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{rc['id']}_extract_{label}_events.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (OUT / f"{rc['id']}_extract_{label}_claims.jsonl").write_text("".join(json.dumps(c) + "\n" for c in claims_out))
    (OUT / f"{rc['id']}_extract_{label}_summary.json").write_text(json.dumps(summary, indent=2))
    return summary, claims_out, keys


def export_claim_check(rc, claims, keys, n=30, seed=0):
    out = Path("data/pilot") / rc["id"]
    out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(seed)
    sample = rnd.sample(claims, min(n, len(claims)))
    sample.sort(key=lambda c: c["seq"])
    with (out / "claims_entity_check.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["no", "seq", "event_id", "rtype", "entity", "attribute", "value", "evidence_span",
                    "entity_key_ok(Y/N)", "same_thing_as_key", "suggested_key", "checker", "notes"])
        for i, c in enumerate(sample, 1):
            w.writerow([i, c["seq"], c["event_id"], c["rtype"], c["entity"], c["attribute"], c["value"],
                        c["evidence_span"].replace("\n", " ")[:300], "", "", "", "", ""])
    counts = {}
    for c in claims:
        counts[c["entity"]] = counts.get(c["entity"], 0) + 1
    with (out / "entity_keys.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["entity", "n_claims", "first_seq", "duplicate_of(fill in)"])
        for k in sorted(counts):
            first = min(c["seq"] for c in claims if c["entity"] == k)
            w.writerow([k, counts[k], first, ""])
    return len(sample)


def probe_questions(rc, evs):
    """Cost probes only: questions written mechanically, no answers, never graded or reused as the question set."""
    prs = [e for e in evs if e.kind in ("pr_opened", "pr_merged", "pr_closed")]
    issues = [e for e in evs if e.kind == "issue_opened"]
    qs = []
    seen = set()
    for e in prs:
        if e.source_id not in seen and len(qs) < 3:
            seen.add(e.source_id)
            qs.append(f"Is PR #{e.source_id} ({e.title}) merged, closed without merging, or still open?")
    for e in issues[:1]:
        qs.append(f"What is the status of issue #{e.source_id} ({e.title}) and how was it resolved?")
    qs.append("Which recent changes in this window replaced or reverted an earlier approach, and what replaced it?")
    return qs


def run_rag(client, rc, evs, cfg):
    """Config (3) answers on the stage-2 auto-labelled factual questions (manual pilot questions are not written yet)."""
    from pmem.qa.questions import load
    qs = load(Path("data/questions") / f"{rc['id']}_pilot_auto.jsonl")
    rag = RAG(top_k=cfg["retrieval_top_k"], budget_tokens=cfg["context_budget_tokens"], chunk_tokens=cfg["chunk_tokens"],
              model=cfg["embedding_model"])
    for e in evs:
        rag.ingest(e)
    rows = []
    for q in qs:
        ctx = rag.context_for(q.question, q.checkpoint)
        r = answer(client, rc["name"], q.question, q.checkpoint, ctx, tag="answer_rag")
        rows.append({"qid": q.qid, "template": q.template, "checkpoint": q.checkpoint, "gold": q.answer,
                     "context_tokens_est": ctx.tokens, "retrieved": ctx.source_event_ids, "answer": r.parsed,
                     "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                     "cost_usd": 0.0 if r.cached else r.cost_usd, "cached": r.cached, "latency_s": round(r.latency_s, 2)})
        print(f"  {q.qid} in={r.input_tokens} out={r.output_tokens} ${r.cost_usd:.5f}", file=sys.stderr)
    n = len(rows)
    summary = {"questions": n, "question_source": f"data/questions/{rc['id']}_pilot_auto.jsonl (auto_git factual)",
               "input_tokens": sum(r["input_tokens"] for r in rows),
               "output_tokens": sum(r["output_tokens"] for r in rows),
               "cost_usd_this_run": round(sum(r["cost_usd"] for r in rows), 6),
               "mean_cost_per_question_usd": round(sum(r["cost_usd"] for r in rows) / n, 6) if n else 0,
               "mean_input_tokens_per_question": round(sum(r["input_tokens"] for r in rows) / n, 1) if n else 0,
               "mean_output_tokens_per_question": round(sum(r["output_tokens"] for r in rows) / n, 1) if n else 0,
               "chunks_indexed": len(rag.chunks),
               "note": "cost measurement only; answers are not graded here (judge is stage 3)"}
    (OUT / f"{rc['id']}_rag_answers.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (OUT / f"{rc['id']}_rag_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def rag_dry(rc, evs, cfg):
    """Local-only: index the window, retrieve contexts for the cost probes, estimate answer-prompt size."""
    from pmem.qa.answer import SYSTEM as ANSWER_SYSTEM
    rag = RAG(top_k=cfg["retrieval_top_k"], budget_tokens=cfg["context_budget_tokens"], chunk_tokens=cfg["chunk_tokens"],
              model=cfg["embedding_model"])
    for e in evs:
        rag.ingest(e)
    rows = []
    for cp in rc["pilot"]["checkpoints"]:
        for q in probe_questions(rc, [e for e in evs if e.seq <= cp["seq"]]):
            ctx = rag.context_for(q, cp["as_of"])
            leak = [i for i in ctx.source_event_ids if next(e for e in evs if e.event_id == i).ts > cp["as_of"]]
            prompt_chars = len(ANSWER_SYSTEM) + len(ctx.text) + len(q) + 200
            rows.append({"checkpoint": cp["as_of"], "question": q, "retrieved": ctx.source_event_ids,
                         "context_tokens_est": ctx.tokens, "answer_prompt_chars": prompt_chars, "future_events": leak})
    p = cfg["pricing"][cfg["llm"]["model"]]
    mean_chars = sum(r["answer_prompt_chars"] for r in rows) / len(rows)
    summary = {"questions": len(rows), "chunks_indexed": len(rag.chunks),
               "mean_context_tokens_est": round(sum(r["context_tokens_est"] for r in rows) / len(rows), 1),
               "mean_answer_prompt_tokens_est_chars_div_4": round(mean_chars / 4, 1),
               "projected_cost_per_question_usd_if_300_output_tokens":
                   round((mean_chars / 4 * p["input"] + 300 * p["output"]) / 1e6, 7),
               "future_event_leaks": sum(len(r["future_events"]) for r in rows),
               "note": "no LLM calls; token counts are chars/4 estimates, not billed tokens"}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{rc['id']}_rag_dry.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (OUT / f"{rc['id']}_rag_dry_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--trial", type=int)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--rag", action="store_true")
    ap.add_argument("--rag-dry", action="store_true", help="build the local index and retrieve contexts; no LLM calls")
    ap.add_argument("--config", type=Path, default=Path("configs/repos.yaml"))
    a = ap.parse_args()
    load_dotenv(".env")
    rcfg = yaml.safe_load(a.config.read_text())
    rc = next(r for r in rcfg["repos"] if r["id"] == a.repo_id)
    cfg = load_config()
    client = LLMClient(cfg, run_id=f"pilot-{a.repo_id}")
    evs = window(rc)
    if a.trial:
        s, _, _ = run_extraction(client, rc, trial_sample(evs, a.trial), "trial")
        print(json.dumps(s, indent=2))
    if a.full:
        s, claims, keys = run_extraction(client, rc, evs, "full")
        n = export_claim_check(rc, claims, keys)
        print(json.dumps(s, indent=2))
        print(f"claim check sheet: {n} claims", file=sys.stderr)
    if a.rag_dry:
        print(json.dumps(rag_dry(rc, evs, cfg), indent=2))
        return 0
    if a.rag:
        print(json.dumps(run_rag(client, rc, evs, cfg), indent=2))
    print(json.dumps({"spent_usd_scope": round(client.spent(), 6), "budget_usd": client.budget,
                      "usage_by_tag": client.usage_summary(f"pilot-{a.repo_id}")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
