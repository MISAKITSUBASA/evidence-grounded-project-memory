#!/usr/bin/env python
"""Stage 1e: reading materials for the human-written pilot questions.

Writes (for repo id R):
  data/pilot/R/events.md            the pilot window, one section per event, in seq order
  data/pilot/R/events_index.csv     one row per event (seq, event_id, ts, kind, actor, authority, title)
  data/pilot/R/reversal_clues.md    decision-reversal leads inside the window and in the whole fetched range
  data/pilot/R/annotation_timing.csv  empty timing sheet (one row per question)
  data/questions/R.jsonl            empty question file (members fill it; see data/questions/README.md)

    python scripts/export_pilot.py litestar
"""
import argparse
import csv
import sys
from pathlib import Path

import yaml

from pilot_window import REVERSAL_RE, TITLED
from pmem.events.store import EventStore

DIFF_PREVIEW_LINES = 60


def md_event(e) -> str:
    out = [f"### seq {e.seq} · `{e.event_id}`", "",
           f"- time: {e.ts}  ·  kind: **{e.kind}**  ·  actor: {e.actor} ({e.actor_role or '-'})  ·  authority: {e.authority}"]
    if e.parent_id:
        out.append(f"- parent: `{e.parent_id}`")
    if e.edited:
        out.append("- edited: yes (only the final text is available)")
    if e.title:
        out.append(f"- title: {e.title}")
    if e.files:
        shown = ", ".join(f"`{f}`" for f in e.files[:15])
        more = f" … (+{len(e.files) - 15})" if len(e.files) > 15 else ""
        out.append(f"- files: {shown}{more}")
    if e.body:
        out += ["", "<details open><summary>body</summary>", "", "````text", e.body.strip(), "````", "", "</details>"]
    if e.diff:
        lines = e.diff.splitlines()
        prev = "\n".join(lines[:DIFF_PREVIEW_LINES])
        note = f"\n[{len(lines) - DIFF_PREVIEW_LINES} more diff lines in the event store]" if len(lines) > DIFF_PREVIEW_LINES else ""
        out += ["", "<details><summary>diff preview</summary>", "", "````diff", prev + note, "````", "", "</details>"]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--window", default="pilot", help="repos.yaml window key (pilot | eval)")
    ap.add_argument("--config", type=Path, default=Path("configs/repos.yaml"))
    a = ap.parse_args()
    cfg = yaml.safe_load(a.config.read_text())
    rc = next(r for r in cfg["repos"] if r["id"] == a.repo_id)
    p = rc[a.window]
    wname = "pilot window" if a.window == "pilot" else f"{a.window} window"
    store = EventStore(Path("data/events") / f"{a.repo_id}.sqlite")
    win = store.by_seq_range(rc["name"], p["start_seq"], p["end_seq"] + 1, rc["fetched_at"])
    out = Path("data/pilot") / a.repo_id
    out.mkdir(parents=True, exist_ok=True)

    cp_lines = "\n".join(f"- checkpoint {i + 1}: as_of `{c['as_of']}` (after seq {c['seq']}, `{c['event_id']}`)"
                         for i, c in enumerate(p["checkpoints"]))
    head = f"""# {rc['name']} — {wname} ({len(win)} events)

Window: seq {p['start_seq']}–{p['end_seq']}, {p['start_ts']} → {p['end_ts']}.
Checkpoints (a question asked at a checkpoint may only use events up to and including that seq):
{cp_lines}

Authority: 4 commit on main · 3 merged PR · 2 maintainer comment/review · 1 other. Bot comments removed.
Links: PR/issue N is https://github.com/{rc['name']}/issues/N (GitHub redirects PRs).

"""
    sections = []
    cps = {c["seq"]: i + 1 for i, c in enumerate(p["checkpoints"])}
    for e in win:
        sections.append(md_event(e))
        if e.seq in cps:
            sections.append(f"\n---\n\n## ⟶ checkpoint {cps[e.seq]} (as_of {e.ts})\n\n---\n")
    (out / "events.md").write_text(head + "\n".join(sections))

    with (out / "events_index.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seq", "event_id", "ts", "kind", "actor", "actor_role", "authority", "parent_id", "title"])
        for e in win:
            w.writerow([e.seq, e.event_id, e.ts, e.kind, e.actor, e.actor_role or "", e.authority, e.parent_id or "",
                        (e.title or "").replace("\n", " ")])

    # reversal clues
    all_evs = store.events(rc["name"], rc["fetched_at"])
    in_win = [e for e in win if REVERSAL_RE.search(e.title or "") and e.kind in TITLED]
    body_hits = [e for e in win if e.kind not in TITLED and REVERSAL_RE.search(e.body or "")]
    year = [e for e in all_evs if e.kind in ("pr_merged", "commit", "issue_opened") and REVERSAL_RE.search(e.title or "")]
    lines = [f"# Decision-reversal leads — {rc['name']}", "",
             "Keyword leads only (revert / switch to / replace / migrate / instead of / deprecate / remove / drop support /"
             " rollback / rename / breaking). They are reading aids, not answers: read the discussion before writing a question.",
             "", f"## Inside the {wname} ({len(in_win)} titled events)", ""]
    lines += [f"- seq {e.seq} · {e.ts} · `{e.event_id}` · {e.kind} · {e.title}" for e in in_win] or ["- (none)"]
    lines += ["", f"## Comments/reviews in the window whose text mentions a keyword ({len(body_hits)})", ""]
    for e in body_hits:
        m = REVERSAL_RE.search(e.body or "")
        s = max(m.start() - 80, 0)
        snippet = (e.body or "")[s:m.end() + 80].replace("\n", " ")
        lines.append(f"- seq {e.seq} · `{e.event_id}` · {e.actor}: …{snippet}…")
    lines += ["", f"## Whole fetched range ({rc['fetch_since']} → {rc['fetched_at']}): merged PRs, commits, issues "
              f"({len(year)})", ""]
    lines += [f"- seq {e.seq} · {e.ts[:10]} · `{e.event_id}` · {e.title}" for e in year]
    (out / "reversal_clues.md").write_text("\n".join(lines) + "\n")

    timing = out / "annotation_timing.csv"
    if not timing.exists():
        timing.write_text("qid,annotator,category,checkpoint,started_at,finished_at,minutes,notes\n")
    q = Path("data/questions") / f"{a.repo_id}.jsonl"
    if not q.exists():
        q.write_text("")
    print(f"wrote {out}/events.md ({len(win)} events), reversal_clues.md ({len(in_win)} in window, {len(year)} in range)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
