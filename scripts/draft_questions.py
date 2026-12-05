#!/usr/bin/env python
"""Draft candidate DECISION questions from raw events with a model other than the system's, for human verification.

    PYTHONPATH=scripts python scripts/draft_questions.py python-sdk --dry-run      # sizes and cost estimate, no calls
    PYTHONPATH=scripts python scripts/draft_questions.py python-sdk --topics 40 --stop-at 18

Inputs are only the raw event store (data/events/<repo>.sqlite), restricted to the repo's evaluated window. No memory
store and no system output is read. Threads used by the development case studies (data/questions/*_cases_dev.jsonl)
are excluded so the test set does not overlap the dev set.

Two steps, both with the drafting model (claude-sonnet-5-5; prompts in prompts/draft_questions/):
  1. topics: from an index of the window's threads (title, lifecycle, size, references) pick topic clusters that
     likely contain changed decisions, proposals not adopted, reverts, and a few unchanged controls;
  2. draft: for each cluster, a dossier of its raw events with checkpoint markers -> 0-2 questions with gold answer,
     previous answer, changed_by_event and evidence ids.

Every drafted row is checked with the converter's rules (scripts/questions_from_csv.py: ids exist, evidence at or
before the checkpoint and inside the window, a changed answer has old evidence and its change event). Rows that fail
go to data/questions/drafts/<repo>_rejected.jsonl with the reason; the rest go to data/questions/<repo>_candidates.csv
(odd rows checked by QT, even rows by MZ; `keep` blank for the human). Raw model output: drafts/<repo>_raw.jsonl.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

from pmem.events.store import EventStore
from pmem.llm import BudgetExceeded, LLMClient, load_config, load_dotenv, price

MODEL = "claude-sonnet-5-5"
PROMPTS = Path("prompts/draft_questions")
CHECKERS = ("QT", "MZ")
CLUE = re.compile(r"revert|switch|replace|migrat|instead|deprecat|remov|drop|rollback|rename|breaking|propos|rfc|"
                  r"design|should we|plan|decid|alternative|v2|v1|default", re.I)
REF = re.compile(r"(?<![\w/])#(\d{2,5})\b")
MAX_BODY = 1200
MAX_DOSSIER = 44000  # characters, about 11k tokens
COLUMNS = ["qid", "annotator", "checkpoint_no", "category", "question", "answer", "acceptable", "answer_changed",
           "previous_answer", "changed_by_event", "evidence_event_ids", "started_at", "finished_at", "minutes",
           "second_annotator", "second_answer", "agree", "notes", "drafted_by", "keep", "checker", "fix_notes"]

TOPIC_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["topics"],
    "properties": {"topics": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["threads", "kind", "why"],
        "properties": {"threads": {"type": "array", "items": {"type": "string"}},
                       "kind": {"type": "string", "enum": ["changed", "old_option_dominant", "not_adopted", "revert",
                                                           "unchanged_control"]},
                       "why": {"type": "string"}}}}}}
DRAFT_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["questions"],
    "properties": {"questions": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["checkpoint_no", "kind", "question", "answer", "acceptable", "answer_changed", "previous_answer",
                     "changed_by_event", "evidence_event_ids", "notes"],
        "properties": {"checkpoint_no": {"type": "integer"},
                       "kind": {"type": "string", "enum": ["changed", "old_option_dominant", "not_adopted", "revert",
                                                           "unchanged_control"]},
                       "question": {"type": "string"}, "answer": {"type": "string"},
                       "acceptable": {"type": "array", "items": {"type": "string"}},
                       "answer_changed": {"type": "boolean"}, "previous_answer": {"type": "string"},
                       "changed_by_event": {"type": "string"},
                       "evidence_event_ids": {"type": "array", "items": {"type": "string"}},
                       "notes": {"type": "string"}}}}}}


def thread_of(e) -> str:
    m = re.match(r"(pr|issue):(\d+)", e.event_id) or re.match(r"(pr|issue):(\d+)", e.parent_id or "")
    return f"{m.group(1)}:{m.group(2)}" if m else e.event_id


def load_window(repo: str):
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == repo)
    win = rc.get("eval") or rc["pilot"]
    store = EventStore(Path("data/events") / f"{repo}.sqlite")
    evs = store.by_seq_range(rc["name"], win["start_seq"], win["end_seq"] + 1, rc["fetched_at"])
    return rc, win, evs


def dev_threads(repo: str, evs) -> set[str]:
    p = Path(f"data/questions/{repo}_cases_dev.jsonl")
    if not p.exists():
        return set()
    by_id = {e.event_id: e for e in evs}
    out = set()
    for q in map(json.loads, p.read_text().splitlines()):
        for eid in q["evidence_event_ids"] + [x.get("event") for x in q.get("previous_answers", []) if x.get("event")]:
            out.add(thread_of(by_id[eid]) if eid in by_id else eid)
    return out


def build_index(evs, excluded: set[str]):
    threads = defaultdict(list)
    for e in evs:
        threads[thread_of(e)].append(e)
    lines, meta = [], {}
    for tid, es in threads.items():
        title = next((e.title for e in es if e.title), "") or ""
        life = [f"{e.kind.replace('pr_', '').replace('issue_', '')}@{e.seq}" for e in es
                if e.kind in ("pr_opened", "pr_merged", "pr_closed", "pr_reopened", "issue_opened", "issue_closed",
                              "issue_reopened", "commit")][:6]
        n_maint = sum(e.authority >= 2 for e in es)
        refs = sorted({m for e in es for m in REF.findall(f"{e.title or ''} {e.body or ''}")} -
                      {tid.split(":")[1] if ":" in tid else ""})
        keep = len(es) >= 3 or CLUE.search(title) or any(k.startswith(("closed", "reopened")) for k in life)
        meta[tid] = es
        if not keep or tid in excluded or not title:
            continue
        lines.append(f"{tid} | {title[:110]} | seq {es[0].seq}-{es[-1].seq} | {' '.join(life) or '-'} | "
                     f"{len(es)} ev, {n_maint} maint | refs {' '.join('#' + r for r in refs[:6]) or '-'}")
    return lines, meta


def fmt_event(e, body_cap=MAX_BODY) -> str:
    body = (e.body or "").strip()
    if len(body) > body_cap:
        body = body[:body_cap] + " [...]"
    head = (f"### seq {e.seq} · event `{e.event_id}` · {e.ts} · {e.kind} · {e.actor} ({e.actor_role or '-'}) · "
            f"authority {e.authority}")
    parts = [head]
    if e.title:
        parts.append(f"title: {e.title}")
    if e.files:
        parts.append("files: " + ", ".join((e.files or [])[:8]) + (" ..." if len(e.files) > 8 else ""))
    if body:
        parts.append(body)
    if e.kind == "commit" and e.diff:
        parts.append("diff preview:\n" + e.diff[:500])
    return "\n".join(parts)


def dossier(threads: list[str], meta, win) -> tuple[str, list]:
    es = sorted({e.event_id: e for t in threads for e in meta.get(t, [])}.values(), key=lambda e: e.seq)
    cap = MAX_BODY
    while True:
        text, cps = [], list(enumerate(win["checkpoints"], 1))
        for e in es:
            while cps and e.seq > cps[0][1]["seq"]:
                k, c = cps.pop(0)
                text.append(f"=== CHECKPOINT {k}: as_of {c['as_of']} (events above this line have seq <= {c['seq']}) ===")
            text.append(fmt_event(e, cap))
        for k, c in cps:
            text.append(f"=== CHECKPOINT {k}: as_of {c['as_of']} (events above this line have seq <= {c['seq']}) ===")
        s = "\n\n".join(text)
        if len(s) <= MAX_DOSSIER or cap <= 200:
            return s[:MAX_DOSSIER * 2], es
        cap = int(cap * 0.7)


def checkpoint_list(win) -> str:
    return "\n".join(f"- checkpoint {k}: as_of {c['as_of']} (seq <= {c['seq']})"
                     for k, c in enumerate(win["checkpoints"], 1))


def nopipe(x: str) -> str:
    """`|` separates values in the sheet's multi-value cells; keep it out of single-value text."""
    return x.strip().replace("|", "/")


def lower_first(q: str) -> str:
    w = q.split(" ", 1)[0]
    return q[0].lower() + q[1:] if w.isalpha() and w[1:].islower() else q


def check_row(q: dict, win, seq_of: dict) -> list[str]:
    """The converter's rules, plus: every cited event inside the evaluated window (the systems never see others)."""
    errs = []
    cps = {k: c for k, c in enumerate(win["checkpoints"], 1)}
    cp = cps.get(q["checkpoint_no"])
    if cp is None:
        return [f"checkpoint_no {q['checkpoint_no']} not in {sorted(cps)}"]
    if not q["question"].strip() or not q["answer"].strip():
        errs.append("empty question or answer")
    if not q["evidence_event_ids"]:
        errs.append("no evidence")
    for eid in q["evidence_event_ids"] + ([q["changed_by_event"]] if q["answer_changed"] else []):
        s = seq_of.get(eid)
        if s is None:
            errs.append(f"event {eid!r} not in the window")
        elif s > cp["seq"]:
            errs.append(f"event {eid!r} (seq {s}) after checkpoint {q['checkpoint_no']} (seq {cp['seq']})")
    if q["answer_changed"]:
        if not q["previous_answer"].strip() or not q["changed_by_event"].strip():
            errs.append("answer_changed without previous_answer / changed_by_event")
        else:
            older = [e for e in q["evidence_event_ids"] if seq_of.get(e, 10**12) < seq_of.get(q["changed_by_event"], -1)]
            if not older:
                errs.append("changed answer has no evidence older than changed_by_event (old answer not shown)")
            if q["changed_by_event"] not in q["evidence_event_ids"]:
                errs.append("changed_by_event not among evidence_event_ids")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", choices=["litestar", "python-sdk"])
    ap.add_argument("--topics", type=int, default=40, help="topic clusters to draft from")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--stop-at", type=float, help="lower the budget for this process (USD, running total)")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--append", action="store_true",
                    help="another round: skip threads used in drafts/<repo>_raw.jsonl, append to the sheet")
    ap.add_argument("--dev", action="store_true",
                    help="development set for freeze v2: exclude every thread of the test candidates; write "
                         "<repo>_dev_candidates.csv and drafts/<repo>_dev_*.jsonl")
    ap.add_argument("--focus", default="", help="extra instruction for the topic step (recorded in the raw output)")
    a = ap.parse_args(argv)

    rc, win, evs = load_window(a.repo)
    seq_of = {e.event_id: e.seq for e in evs}
    excluded = dev_threads(a.repo, evs)
    out_dir = Path("data/questions/drafts")
    tag = "_dev" if a.dev else ""
    raw_path, rej_path = out_dir / f"{a.repo}{tag}_raw.jsonl", out_dir / f"{a.repo}{tag}_rejected.jsonl"
    csv_path = Path(f"data/questions/{a.repo}{tag}_candidates.csv")
    if a.dev:  # never draft dev questions on a test-set topic
        test_csv = Path(f"data/questions/{a.repo}_candidates.csv")
        for r in csv.DictReader(test_csv.open(encoding="utf-8")):
            excluded |= set(re.findall(r"(?:pr|issue):\d+", r["notes"] + " " + r["evidence_event_ids"]))
        excluded |= {t for x in map(json.loads, (out_dir / f"{a.repo}_raw.jsonl").read_text().splitlines())
                     for t in x["threads"]}
    used, n_rows = set(), 0
    if a.append and raw_path.exists():
        used = {t for x in map(json.loads, raw_path.read_text().splitlines()) for t in x["threads"]}
        n_rows = sum(1 for _ in csv.DictReader(csv_path.open(encoding="utf-8")))
    index, meta = build_index(evs, excluded | used)
    topics_user = (f"Repository: {rc['name']}\nWindow: seq {win['start_seq']}-{win['end_seq']}\nCheckpoints:\n"
                   f"{checkpoint_list(win)}\nExcluded threads (development set): {', '.join(sorted(excluded)) or '-'}\n"
                   f"Already used in an earlier round (do not pick): {', '.join(sorted(used)) or '-'}\n"
                   f"{a.focus + chr(10) if a.focus else ''}Return up to {a.topics} clusters, best first.\n\nThread index "
                   f"(id | title | seq range | lifecycle | size | references):\n" + "\n".join(index))
    topics_sys = (PROMPTS / "topics_system.txt").read_text()
    draft_sys = (PROMPTS / "draft_system.txt").read_text()
    cfg = load_config()
    est_topic_in = (len(topics_user) + len(topics_sys)) // 3.5
    print(f"{a.repo}: {len(evs)} events, {len(meta)} threads, {len(index)} indexed, excluded {sorted(excluded)}")
    if a.dry_run:
        sizes = sorted((len(dossier([t], meta, win)[0]) for t in meta), reverse=True)
        avg = min(MAX_DOSSIER, sum(sizes[:a.topics * 2]) / max(1, min(len(sizes), a.topics * 2))) * 1.6
        est = price(cfg, MODEL, est_topic_in, 4000) + a.topics * price(cfg, MODEL, (avg + len(draft_sys)) / 3.5, 4000)
        print(f"topic call ~{est_topic_in:.0f} input tokens; drafting ~{a.topics} calls of ~{(avg + len(draft_sys)) / 3.5:.0f}"
              f" input tokens; estimate ${est:.2f} (4k output tokens per call incl. thinking)")
        return 0

    load_dotenv(".env")
    if a.stop_at:
        cfg["llm"]["budget_usd"] = a.stop_at
    llm = LLMClient(cfg, run_id=f"draft-questions-{a.repo}")
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"running total before: ${llm.spent():.2f}")
    r = llm.complete([{"role": "user", "content": topics_user}], model=MODEL, system=topics_sys, max_tokens=16000,
                     json_schema=TOPIC_SCHEMA, tag="draft_topics", effort=a.effort)
    topics = (r.parsed or {}).get("topics", [])[:a.topics]
    print(f"topics: {len(topics)} (${r.cost_usd:.3f}{', cached' if r.cached else ''})")

    raw, rows, rejected = [], [], []
    for ti, t in enumerate(topics):
        ths = [x for x in t["threads"] if x in meta and x not in excluded and x not in used]
        if not ths:
            rejected.append({"topic": t, "reason": "no usable thread ids"})
            continue
        text, _ = dossier(ths, meta, win)
        user = (f"Repository: {rc['name']}\nCheckpoints:\n{checkpoint_list(win)}\nTopic hint ({t['kind']}): {t['why']}\n\n"
                f"Dossier (threads {', '.join(ths)}):\n\n{text}")
        try:
            d = llm.complete([{"role": "user", "content": user}], model=MODEL, system=draft_sys, max_tokens=16000,
                             json_schema=DRAFT_SCHEMA, tag="draft_questions", effort=a.effort)
        except BudgetExceeded as ex:
            print(f"stopped at topic {ti}: {ex}")
            break
        qs = (d.parsed or {}).get("questions", [])
        raw.append({"round_focus": a.focus, "topic": t, "threads": ths, "questions": qs, "cost_usd": d.cost_usd, "cached": d.cached})
        for q in qs:
            errs = check_row(q, win, seq_of)
            if errs:
                rejected.append({"threads": ths, "question": q, "reason": "; ".join(errs)})
            else:
                rows.append((ths, q))
        print(f"  [{ti + 1}/{len(topics)}] {','.join(ths)}: {len(qs)} drafted, {d.cost_usd:.3f} USD")

    mode = "a" if a.append else "w"
    with raw_path.open(mode) as f:
        f.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in raw))
    with rej_path.open(mode) as f:
        f.write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rejected))
    with open(csv_path, mode, newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        if not a.append:
            w.writeheader()
        for i, (ths, q) in enumerate(rows, n_rows):
            checker = CHECKERS[i % 2]  # row 1, 3, ... QT; row 2, 4, ... MZ
            as_of = win["checkpoints"][q["checkpoint_no"] - 1]["as_of"]
            question = q["question"].strip()
            w.writerow({"qid": f"{a.repo}-{'dev' if a.dev else 'ai'}-{i + 1:03d}", "annotator": checker,
                        "checkpoint_no": q["checkpoint_no"], "category": "decision",
                        "question": f"As of {as_of}, {lower_first(nopipe(question))}",
                        "answer": nopipe(q["answer"]), "acceptable": " | ".join(nopipe(x) for x in q["acceptable"]),
                        "answer_changed": "Y" if q["answer_changed"] else "N",
                        "previous_answer": nopipe(q["previous_answer"]) if q["answer_changed"] else "",
                        "changed_by_event": q["changed_by_event"].strip() if q["answer_changed"] else "",
                        "evidence_event_ids": " | ".join(q["evidence_event_ids"]),
                        "notes": f"[{q['kind']}; threads {' '.join(ths)}] {q['notes']}", "drafted_by": MODEL,
                        "keep": "", "checker": checker, "fix_notes": ""})
    print(f"{len(rows)} candidates -> {csv_path}; {len(rejected)} rejected; "
          f"running total ${llm.spent():.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
