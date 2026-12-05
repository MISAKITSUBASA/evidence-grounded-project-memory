import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from questions_from_csv import convert  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COLS = ["qid", "annotator", "checkpoint_no", "category", "question", "answer", "acceptable", "answer_changed",
        "previous_answer", "changed_by_event", "evidence_event_ids", "minutes", "drafted_by", "keep", "checker",
        "fix_notes"]


def _sheet(tmp_path, rows):
    p = tmp_path / "c.csv"
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLS})
    return p


BASE = {"annotator": "QT", "checker": "QT", "checkpoint_no": "2", "category": "decision", "question": "q?",
        "answer": "a", "answer_changed": "Y", "previous_answer": "old", "changed_by_event": "pr:4764:merged",
        "evidence_event_ids": "pr:4764:opened | pr:4764:merged", "drafted_by": "claude-sonnet-5-5", "minutes": "5"}


def test_only_kept_rows_enter_with_provenance(tmp_path):
    p = _sheet(tmp_path, [dict(BASE, qid="x-1", keep="Y"), dict(BASE, qid="x-2", keep="N"), dict(BASE, qid="x-3")])
    qs, _, errors, _, _ = convert("litestar", ROOT, csv_path=p, candidates=True)
    assert not errors
    assert [q.qid for q in qs] == ["x-1"]
    assert qs[0].label_source == "ai_drafted_human_verified" and qs[0].drafted_by == "claude-sonnet-5-5"


def test_changed_needs_old_evidence(tmp_path):
    p = _sheet(tmp_path, [dict(BASE, qid="x-1", keep="Y", evidence_event_ids="pr:4764:merged")])
    _, _, errors, _, _ = convert("litestar", ROOT, csv_path=p, candidates=True)
    assert any("old answer" in e for e in errors)
