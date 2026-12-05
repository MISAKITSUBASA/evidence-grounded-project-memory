#!/usr/bin/env python
"""Scenario 2 side by side: the RAG baseline's answer (precomputed, results/python-sdk-cases-dev/3_rag.jsonl) next to
the memory's change record (get_history from the MCP server's backend, in process). No LLM calls.

    HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src python scripts/demo_rag_compare.py            # A2, as of 2026-02-01
    HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src python scripts/demo_rag_compare.py --case b2  # B2, as of 2026-02-11

Both answers are right for A2 and B2. The difference shown is what each gives you besides the answer: RAG returns
retrieved event chunks with no notion of which is current; the memory returns records with a status as of the date,
the record that replaced them, and the evidence for each change. Also written to results/demo/rag_vs_memory_<case>.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from pmem import mcp_server as m

CASES = {"a2": ("python-sdk-case-a2", "fastmcp.mcp_server_attribute"),
         "b2": ("python-sdk-case-b2", "fastmcp.mcp_server_attribute")}
RAG = Path("results/python-sdk-cases-dev/3_rag.jsonl")
QS = Path("data/questions/python-sdk_cases_dev.jsonl")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", choices=sorted(CASES), default="a2")
    a = ap.parse_args(argv)
    qid, entity = CASES[a.case]
    q = next(json.loads(x) for x in QS.read_text().splitlines() if json.loads(x)["qid"] == qid)
    rag = next(json.loads(x) for x in RAG.read_text().splitlines() if json.loads(x)["qid"] == qid)
    as_of = q["checkpoint"]
    h = json.loads(m.get_history(entity, as_of))
    ev = {e: m.backend().ts_of(e) for e in rag["context_event_ids"]}
    out = [f"# Scenario 2 ({a.case.upper()}): RAG baseline vs. project memory", "",
           f"**Question** ({qid}): {q['question']}", "", f"**Gold:** {q['answer']}", "",
           "## RAG baseline (config 3, precomputed)", "", f"**Answer** ({rag['label']}): {rag['pred']}", "",
           f"Cited: {', '.join(rag['cited'])}", "",
           "Retrieved chunks (similarity order, no status, no link between them):", ""]
    out += [f"- `{e}` ({ev[e] or '?'})" for e in rag["context_event_ids"]]
    out += ["", f"## Project memory: get_history(\"{entity}\", as_of=\"{as_of}\")", "",
            "| record | status as of | value | evidence | replaced by / note |", "|---|---|---|---|---|"]
    for r in h["records"]:
        tail = r.get("superseded_by") and f"{r['superseded_by']} at {r['valid_to']}" or r.get("note", "")
        out.append(f"| {r['record_id']} | {r['status_as_of']} | {r['value']} | {', '.join(r['evidence_event_ids'])} | "
                   f"{tail} |")
    out += ["", "Decisions that changed these records:", ""]
    out += [f"- {d['ts']} `{d['event_id']}`: {d['decision']} ({d['reason']}) against {d['against_record']}"
            for d in h["decisions"]][-10:]
    text = "\n".join(out) + "\n"
    Path("results/demo").mkdir(parents=True, exist_ok=True)
    Path(f"results/demo/rag_vs_memory_{a.case}.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
