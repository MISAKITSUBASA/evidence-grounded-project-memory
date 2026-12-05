"""Turn the hand-written question sheet into the question JSONL, checking it on the way.

    python scripts/questions_from_csv.py litestar      # reads data/questions/litestar_manual.csv
    python scripts/questions_from_csv.py python-sdk --check   # check only, write nothing
    python scripts/questions_from_csv.py python-sdk --candidates             # AI-drafted sheet, keep=Y rows only
    python scripts/questions_from_csv.py python-sdk --candidates --check --all-rows   # check every drafted row

--candidates reads data/questions/<repo>_candidates.csv (drafted by scripts/draft_questions.py, verified by a
member) and writes data/questions/<repo>_ai.jsonl with label_source "ai_drafted_human_verified" and drafted_by.
Only rows with keep=Y enter the test set; keep=N and blank rows are skipped. Verification minutes go to
data/pilot/<repo>/verification_timing.csv. In this mode every cited event must also be inside the evaluated window.

The CSV is the source of truth for manual questions: each run rewrites
data/questions/<repo>.jsonl and data/pilot/<repo>/annotation_timing.csv from it.
Rows with an empty `question` are skipped (unfilled template rows).

Columns (see docs/ANNOTATION_HOWTO.md):
  qid, annotator, checkpoint_no, category, question, answer, acceptable, answer_changed,
  previous_answer, changed_by_event, evidence_event_ids, started_at, finished_at, minutes,
  second_annotator, second_answer, agree, notes
Multiple values in one cell (acceptable, previous_answer, changed_by_event, evidence_event_ids)
are separated by `|`.
"""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import yaml

from pmem.qa.questions import Question, dump

CATEGORIES = {"workflow", "decision", "impl_status", "attribution"}
YES = {"y", "yes", "true", "1", "是"}
NO = {"n", "no", "false", "0", "否", ""}
TIME_FORMATS = ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M")


def split(cell: str) -> list[str]:
    return [p.strip() for p in (cell or "").split("|") if p.strip()]


def repo_window(repo: str, root: Path) -> dict:
    cfg = yaml.safe_load((root / "configs/repos.yaml").read_text())
    for r in cfg["repos"]:
        if r["id"] == repo:
            win = r.get("pilot") or r.get("eval")
            return win
    raise SystemExit(f"unknown repo {repo!r} in configs/repos.yaml")


def thread(event_id: str) -> str:
    m = re.match(r"(pr|issue):(\d+)", event_id)
    return f"{m.group(1)}:{m.group(2)}" if m else event_id


def candidate_threads(root: Path, repo: str) -> set[str]:
    """Threads cited by the AI-drafted candidates (evidence ids and the threads listed in notes)."""
    p = root / f"data/questions/{repo}_candidates.csv"
    if not p.exists():
        return set()
    out = set()
    with open(p, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out |= {thread(e) for e in split(r.get("evidence_event_ids", ""))}
            out |= set(re.findall(r"(?:pr|issue):\d+", r.get("notes", "")))
    return out


def parse_time(s: str) -> datetime | None:
    s = (s or "").strip()
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def convert(repo: str, root: Path, csv_path: Path | None = None, db_path: Path | None = None,
            candidates: bool = False, all_rows: bool = False, dev: bool = False):
    """Return (questions, timing_rows, errors, warnings, agreement)."""
    win = repo_window(repo, root)
    cps = {i + 1: cp for i, cp in enumerate(win["checkpoints"])}
    csv_path = csv_path or root / f"data/questions/{repo}_{'dev_candidates' if dev else 'candidates' if candidates else 'manual'}.csv"
    db_path = db_path or root / f"data/events/{repo}.sqlite"
    if db_path.exists():
        db = sqlite3.connect(db_path)

        def event(eid: str):
            return db.execute("select seq, ts from events where event_id=?", (eid,)).fetchone()
    else:
        # No local events database (it is git-ignored): fall back to the committed window index.
        db = None
        with open(root / f"data/pilot/{repo}/events_index.csv", newline="", encoding="utf-8") as f:
            index = {r["event_id"]: (int(r["seq"]), r["ts"]) for r in csv.DictReader(f)}

        def event(eid: str):
            return index.get(eid)

    questions, timing, errors, warnings = [], [], [], []
    agree_n = agree_yes = 0
    seen = set()
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for line, row in enumerate(rows, 2):
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        if not row.get("question"):
            continue
        if candidates and not all_rows and row.get("keep", "").lower() not in YES:
            continue  # only rows a member verified and kept
        qid = row.get("qid") or f"{repo}-{line - 1:03d}"
        where = f"row {line} ({qid})"

        def err(msg):
            errors.append(f"{where}: {msg}")

        if qid in seen:
            err("duplicate qid")
        seen.add(qid)

        try:
            cp_no = int(row.get("checkpoint_no", ""))
            cp = cps[cp_no]
        except (ValueError, KeyError):
            err(f"checkpoint_no must be one of {sorted(cps)}")
            cp_no, cp = None, {"seq": 10**12, "as_of": ""}
        cat = row.get("category", "")
        if cat not in CATEGORIES:
            err(f"category must be one of {sorted(CATEGORIES)}")
        if not row.get("answer"):
            err("answer is empty")
        if not row.get("annotator"):
            err("annotator is empty")

        changed_raw = row.get("answer_changed", "").lower()
        if changed_raw not in YES | NO:
            err("answer_changed must be Y or N")
        changed = changed_raw in YES

        evidence = split(row.get("evidence_event_ids", ""))
        if not evidence:
            err("evidence_event_ids is empty")
        for eid in evidence:
            ev = event(eid)
            if ev is None:
                err(f"evidence event {eid!r} not found (copy the id from events.md)")
            elif ev[0] > cp["seq"]:
                err(f"evidence event {eid!r} (seq {ev[0]}) is after checkpoint {cp_no} (seq {cp['seq']})")
            elif candidates and ev[0] < win["start_seq"]:
                err(f"evidence event {eid!r} (seq {ev[0]}) is before the window (seq {win['start_seq']}); "
                    "the systems never see it")

        prev_vals = split(row.get("previous_answer", ""))
        prev_evs = split(row.get("changed_by_event", ""))
        previous = []
        if changed:
            if not prev_vals or len(prev_vals) != len(prev_evs):
                err("answer_changed=Y needs previous_answer and changed_by_event, one event per old answer")
            if candidates and prev_evs:
                first_change = min((event(e) or (10**12,))[0] for e in prev_evs)
                if not any((event(e) or (10**12,))[0] < first_change for e in evidence):
                    err("answer_changed=Y needs evidence for the old answer (an event before changed_by_event)")
            for val, eid in zip(prev_vals, prev_evs):
                ev = event(eid)
                if ev is None:
                    err(f"changed_by_event {eid!r} not found")
                    continue
                if ev[0] > cp["seq"]:
                    err(f"changed_by_event {eid!r} is after checkpoint {cp_no}: the change must happen before the checkpoint")
                if ev[0] < win["start_seq"]:
                    warnings.append(f"{where}: change {eid!r} happened before the window starts (seq {win['start_seq']}); "
                                    "it will not count as changed inside the window")
                previous.append({"value": val, "valid_until": ev[1]})
        elif prev_vals:
            warnings.append(f"{where}: previous_answer given but answer_changed is N; ignored")

        if not candidates and cat == "decision":
            overlap = sorted({thread(e) for e in evidence} & candidate_threads(root, repo))
            if overlap:
                warnings.append(f"{where}: decision topic already in the candidates sheet ({', '.join(overlap)}); "
                                "pick another topic so the hand-written control group stays separate")
        row_has_errors = any(e.startswith(where + ":") for e in errors)
        try:
            if row_has_errors:
                raise LookupError  # already reported; don't build the question
            q = Question(
                qid=qid, checkpoint=cp["as_of"], checkpoint_seq=cp["seq"], category=cat or "workflow",
                question=row["question"], answer=row.get("answer", ""), acceptable=split(row.get("acceptable", "")),
                previous_answers=previous, answer_changed=changed, evidence_event_ids=evidence,
                label_source=("ai_drafted_dev" if dev else "ai_drafted_human_verified") if candidates else "manual",
                drafted_by=(row.get("drafted_by") or None) if candidates else None,
                annotator=row.get("checker") or row.get("annotator") or None,
                second_annotator=row.get("second_annotator") or None,
            )
            questions.append(q)
        except LookupError:
            pass
        except Exception as e:  # noqa: BLE001
            err(str(e))

        minutes = row.get("minutes", "")
        t0, t1 = parse_time(row.get("started_at", "")), parse_time(row.get("finished_at", ""))
        if not minutes and t0 and t1:
            minutes = f"{(t1 - t0).total_seconds() / 60:.0f}"
        if not minutes and not (candidates and (all_rows or dev)):
            warnings.append(f"{where}: no time recorded (minutes, or started_at + finished_at)")
        timing.append({"qid": qid, "annotator": row.get("annotator", ""), "category": cat,
                       "checkpoint": cp["as_of"], "started_at": row.get("started_at", ""),
                       "finished_at": row.get("finished_at", ""), "minutes": minutes,
                       "notes": row.get("notes", "")})

        if row.get("second_annotator"):
            a = row.get("agree", "").lower()
            if a not in YES | (NO - {""}):
                warnings.append(f"{where}: second_annotator set but agree is not Y/N")
            else:
                agree_n += 1
                agree_yes += a in YES
    if db is not None:
        db.close()
    agreement = (agree_yes, agree_n)
    return questions, timing, errors, warnings, agreement


def report_candidates(repo: str, questions, errors, warnings) -> str:
    changed = sum(q.answer_changed for q in questions)
    lines = [f"== {repo} candidates: {len(questions)} rows checked/kept · answer changed {changed} · "
             f"by checker {dict(Counter(q.annotator for q in questions))} · "
             f"by checkpoint {dict(sorted(Counter(q.checkpoint for q in questions).items()))}"]
    if warnings:
        lines.append(f"-- {len(warnings)} warning(s):")
        lines += [f"   {w}" for w in warnings]
    if errors:
        lines.append(f"!! {len(errors)} error(s), nothing written:")
        lines += [f"   {e}" for e in errors]
    return "\n".join(lines)


def report(repo: str, questions, errors, warnings, agreement) -> str:
    cats = Counter(q.category for q in questions)
    factual = sum(v for k, v in cats.items() if k != "decision")
    changed = sum(q.answer_changed for q in questions)
    by_person = Counter(q.annotator for q in questions)
    lines = [f"== {repo}: {len(questions)} questions (target 10: rows 001-005 QT, 011-015 MZ)",
             f"   decision {cats.get('decision', 0)} (target 2-4, topics not in the candidates sheet) · "
             f"factual {factual} (target 6-8) "
             f"[workflow {cats.get('workflow', 0)}, impl_status {cats.get('impl_status', 0)}, "
             f"attribution {cats.get('attribution', 0)}]",
             f"   answer changed {changed} (target >= 4) · by annotator {dict(by_person)} (target 5 each)"]
    yes, n = agreement
    lines.append(f"   second annotation: {n} done (target 6)" + (f", agree {yes}/{n}" if n else ""))
    if warnings:
        lines.append(f"-- {len(warnings)} warning(s):")
        lines += [f"   {w}" for w in warnings]
    if errors:
        lines.append(f"!! {len(errors)} error(s), nothing written:")
        lines += [f"   {e}" for e in errors]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", choices=["litestar", "python-sdk"])
    ap.add_argument("--check", action="store_true", help="check only, write nothing")
    ap.add_argument("--candidates", action="store_true", help="the AI-drafted sheet <repo>_candidates.csv")
    ap.add_argument("--dev", action="store_true",
                    help="with --candidates: the development sheet <repo>_dev_candidates.csv -> <repo>_dev.jsonl")
    ap.add_argument("--all-rows", action="store_true", help="with --candidates: check every row, not only keep=Y")
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    root = Path(a.root)
    questions, timing, errors, warnings, agreement = convert(a.repo, root, candidates=a.candidates,
                                                             all_rows=a.all_rows, dev=a.dev)
    if a.candidates:
        print(report_candidates(a.repo, questions, errors, warnings))
        if errors:
            return 1
        if not a.check and not a.all_rows:
            dump(questions, root / f"data/questions/{a.repo}_{'dev' if a.dev else 'ai'}.jsonl")
            if a.dev:
                print(f"wrote data/questions/{a.repo}_dev.jsonl ({len(questions)} kept)")
                return 0
            tpath = root / f"data/pilot/{a.repo}/verification_timing.csv"
            with open(tpath, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["qid", "annotator", "category", "checkpoint", "started_at",
                                                  "finished_at", "minutes", "notes"])
                w.writeheader()
                w.writerows(t for t in timing if t["qid"] in {q.qid for q in questions})
            print(f"wrote data/questions/{a.repo}_ai.jsonl ({len(questions)} kept) and {tpath.relative_to(root)}")
        return 0
    print(report(a.repo, questions, errors, warnings, agreement))
    if errors:
        return 1
    if not a.check:
        dump(questions, root / f"data/questions/{a.repo}.jsonl")
        tpath = root / f"data/pilot/{a.repo}/annotation_timing.csv"
        with open(tpath, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["qid", "annotator", "category", "checkpoint", "started_at",
                                              "finished_at", "minutes", "notes"])
            w.writeheader()
            w.writerows(timing)
        print(f"wrote data/questions/{a.repo}.jsonl and {tpath.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
