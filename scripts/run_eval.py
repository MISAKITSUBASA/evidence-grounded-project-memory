#!/usr/bin/env python
"""Run configurations on a repo window and write results/<run_id>/.

    python scripts/run_eval.py --repo litestar --window pilot --configs 0,1,2,3,4 \
        --questions data/questions/litestar_pilot_auto.jsonl [--questions data/questions/litestar.jsonl]

Any window other than ``pilot`` is refused unless --allow-large is given (cost guard).
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

import yaml

from pmem.baselines.append_only import AppendOnly
from pmem.baselines.full_context import FullContext
from pmem.baselines.no_memory import NoMemory
from pmem.baselines.rag import RAG
from pmem.baselines.rag_lookup import RAGLookup
from pmem.memory.lookup import MetadataLookup
from pmem.baselines.rolling_summary import RollingSummary
from pmem.embed import embed
from pmem.eval.run import run
from pmem.events.store import EventStore
from pmem.llm import LLMClient, count_tokens, load_config, load_dotenv
from pmem.memory.stream import ClaimStream
from pmem.qa.autolabel import git_name_status
from pmem.qa.questions import load


NAMES = {"0": "0_no_memory", "1": "1_full_context", "1u": "1_full_context_uncapped", "2": "2_rolling_summary", "3": "3_rag",
         "3L": "3L_rag_lookup", "4": "4_append_only", "5": "5_reconciled", "5n": "5_reconciled_nolookup",
         "5R": "5R_reconciled_rag",
         "5A": "5A_reconciled_llm_only"}


def make_systems(names, client, cfg, name_status=None, workers=1):
    cache: dict[str, object] = {}

    def emb(texts, query=False):
        # memoized: candidate retrieval re-embeds every record for every claim; results are identical
        if query:
            return embed(texts, cfg["embedding_model"], query=True)
        missing = [t for t in dict.fromkeys(texts) if t not in cache]
        if missing:
            for t, v in zip(missing, embed(missing, cfg["embedding_model"])):
                cache[t] = v
        import numpy as np
        return np.stack([cache[t] for t in texts])

    table = {
        "0": lambda: NoMemory(),
        "1": lambda: FullContext(max_tokens=cfg.get("full_context_max_tokens", 80_000),
                                 token_counter=lambda t: count_tokens(t, cfg["llm"]["model"])),
        "1u": lambda: FullContext(max_tokens=10**9, name="1_full_context_uncapped"),  # upper bound, pilot only
        "2": lambda: RollingSummary(client, every=20, max_tokens=1500),
        "3": lambda: RAG(top_k=cfg["retrieval_top_k"], budget_tokens=cfg["context_budget_tokens"],
                         chunk_tokens=cfg["chunk_tokens"], model=cfg["embedding_model"]),
        "3L": lambda: RAGLookup(RAG(top_k=cfg["retrieval_top_k"], budget_tokens=cfg["context_budget_tokens"],
                                    chunk_tokens=cfg["chunk_tokens"], model=cfg["embedding_model"]),
                                MetadataLookup(name_status)),
        "4": lambda: AppendOnly(ClaimStream(client), budget_tokens=cfg["context_budget_tokens"], embed_fn=emb),
    }
    try:
        from pmem.memory.pipeline import make_full_system  # stage 4
        table["5"] = lambda: make_full_system(client, cfg, emb, name_status=name_status, workers=workers)
        from pmem.memory.hybrid import MemoryRAG

        def five_r():
            half = cfg["context_budget_tokens"] // 2
            mem = make_full_system(client, cfg, emb, name_status=name_status, workers=workers)
            mem.budget = half
            return MemoryRAG(mem, RAG(top_k=cfg["retrieval_top_k"], budget_tokens=cfg["context_budget_tokens"] - half,
                                      chunk_tokens=cfg["chunk_tokens"], model=cfg["embedding_model"]))
        table["5R"] = five_r
        table["5n"] = lambda: make_full_system(client, cfg, emb, use_lookup=False, name="5_reconciled_nolookup",
                                               workers=workers)
        # ablation A on real data: same pipeline, the update decision taken from the relation label alone
        table["5A"] = lambda: make_full_system(client, cfg, emb, name_status=name_status, workers=workers,
                                               name="5A_reconciled_llm_only", rule_mode="llm_only")
    except ImportError:
        pass
    return {NAMES[n]: table[n] for n in names}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--window", default="pilot")
    ap.add_argument("--configs", default="0,1,2,3,4")
    ap.add_argument("--questions", action="append", required=True)
    ap.add_argument("--run-id")
    ap.add_argument("--allow-large", action="store_true")
    ap.add_argument("--limit-questions", type=int)
    ap.add_argument("--stop-at", type=float, help="lower the budget cap for this process (USD, scope total)")
    ap.add_argument("--stop-after-last-checkpoint", action="store_true",
                    help="ingest only up to the last question checkpoint (dev runs on a few early questions)")
    ap.add_argument("--rule-fixes", help='config 5 rule fixes, e.g. "F1,F2" or "" for none (default: config)')
    ap.add_argument("--seed", type=int, default=0, help="answer-stage seed (a new seed = new answers, not cache hits)")
    ap.add_argument("--workers", type=int, default=1, help="config 5: concurrent verify/relate calls")
    ap.add_argument("--verify-scope", choices=["event", "span"], help="override verify_scope from the config")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="override a top-level config value for this run (YAML value), e.g. render_mode=timeline")
    a = ap.parse_args()
    if a.window != "pilot" and not a.allow_large:
        print("refusing: non-pilot windows need --allow-large (get the members' go-ahead first)", file=sys.stderr)
        return 2
    load_dotenv(".env")
    cfg = load_config()
    if a.stop_at is not None:
        cfg["llm"]["budget_usd"] = min(float(cfg["llm"]["budget_usd"]), a.stop_at)
    if a.rule_fixes is not None:
        cfg["rule_fixes"] = [f for f in a.rule_fixes.split(",") if f]
    if a.verify_scope:
        cfg["verify_scope"] = a.verify_scope
    for kv in a.set:
        k, v = kv.split("=", 1)
        cfg[k] = yaml.safe_load(v)
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == a.repo)
    w = rc[a.window]
    store = EventStore(Path("data/events") / f"{a.repo}.sqlite")
    events = store.by_seq_range(rc["name"], w["start_seq"], w["end_seq"] + 1, rc["fetched_at"])
    qs = [q for f in a.questions for q in load(f)]
    if a.limit_questions:
        qs = qs[: a.limit_questions]
    if a.stop_after_last_checkpoint and qs:
        last = max(q.checkpoint_seq for q in qs if q.checkpoint_seq is not None)
        events = [e for e in events if e.seq <= last]
    run_id = a.run_id or f"{a.repo}-{a.window}-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    client = LLMClient(cfg, run_id=run_id)
    git_dir = Path("data/raw") / rc["name"].replace("/", "__") / "git"  # read-only: git show --name-status
    name_status = git_name_status(git_dir) if git_dir.exists() else None
    systems = make_systems(a.configs.split(","), client, cfg, name_status, a.workers)
    summary = run(run_id, rc["name"], events, qs, systems, client, client, config_snapshot={**cfg, "answer_seed": a.seed},
                  log=lambda m: print(m, file=sys.stderr), seed=a.seed)
    print(f"results/{run_id}/summary.json; spent in scope {client.spent():.4f} USD")
    for k, v in summary.items():
        print(f"{k:20s} acc={v['accuracy']} stale={v['stale_rate_on_changed']} abstain={v['abstain_rate']} "
              f"ctx_tok={v['mean_context_tokens_est']} trunc={v['truncated_contexts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
