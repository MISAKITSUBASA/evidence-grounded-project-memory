"""The hand-written question sheet converter (scripts/questions_from_csv.py)."""

import csv
import json

import yaml

import questions_from_csv as m

COLS = ["qid", "annotator", "checkpoint_no", "category", "question", "answer", "acceptable", "answer_changed",
        "previous_answer", "changed_by_event", "evidence_event_ids", "started_at", "finished_at", "minutes",
        "second_annotator", "second_answer", "agree", "notes"]


def make_root(tmp_path, rows):
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs/repos.yaml").write_text(yaml.safe_dump({"repos": [{"id": "litestar", "pilot": {
        "start_seq": 10, "end_seq": 30,
        "checkpoints": [{"seq": 20, "as_of": "2026-05-11T00:00:00Z"}, {"seq": 30, "as_of": "2026-05-17T00:00:00Z"}],
    }}]}))
    pilot = tmp_path / "data/pilot/litestar"
    pilot.mkdir(parents=True)
    with open(pilot / "events_index.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seq", "event_id", "ts"])
        w.writerow([12, "pr:1:opened", "2026-05-10T00:00:00Z"])
        w.writerow([25, "pr:1:merged", "2026-05-13T00:00:00Z"])
    q = tmp_path / "data/questions"
    q.mkdir(parents=True)
    with open(q / "litestar_manual.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLS})
    return tmp_path


GOOD = {"qid": "litestar-001", "annotator": "QT", "checkpoint_no": "2", "category": "decision",
        "question": "Which module?", "answer": "plugins", "acceptable": "p | plug", "answer_changed": "Y",
        "previous_answer": "contrib", "changed_by_event": "pr:1:merged",
        "evidence_event_ids": "pr:1:merged|pr:1:opened", "started_at": "2026-12-05 14:00",
        "finished_at": "2026-12-05 14:12", "second_annotator": "MZ", "agree": "Y"}


def test_good_row_converts_and_writes(tmp_path):
    root = make_root(tmp_path, [GOOD, {"qid": "litestar-002", "annotator": "MZ"}])  # 2nd = empty template row
    assert m.main(["litestar", "--root", str(root)]) == 0
    lines = (root / "data/questions/litestar.jsonl").read_text().splitlines()
    assert len(lines) == 1
    q = json.loads(lines[0])
    assert q["checkpoint"] == "2026-05-17T00:00:00Z" and q["checkpoint_seq"] == 30
    assert q["acceptable"] == ["p", "plug"]
    assert q["previous_answers"] == [{"value": "contrib", "valid_until": "2026-05-13T00:00:00Z"}]
    assert q["label_source"] == "manual" and q["second_annotator"] == "MZ"
    timing = list(csv.DictReader(open(root / "data/pilot/litestar/annotation_timing.csv")))
    assert timing[0]["minutes"] == "12"


def test_evidence_after_checkpoint_is_rejected(tmp_path):
    bad = dict(GOOD, checkpoint_no="1")  # pr:1:merged (seq 25) is after checkpoint 1 (seq 20)
    root = make_root(tmp_path, [bad])
    qs, _, errors, _, _ = m.convert("litestar", root)
    assert not qs
    assert any("after checkpoint 1" in e for e in errors)
    assert m.main(["litestar", "--root", str(root)]) == 1
    assert not (root / "data/questions/litestar.jsonl").exists()


def test_unknown_event_and_missing_previous_answer(tmp_path):
    bad = dict(GOOD, evidence_event_ids="pr:999:merged", previous_answer="", changed_by_event="")
    _, _, errors, _, _ = m.convert("litestar", make_root(tmp_path, [bad]))
    assert any("not found" in e for e in errors)
    assert any("needs previous_answer" in e for e in errors)
