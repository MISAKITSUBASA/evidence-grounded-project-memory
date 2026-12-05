"""memory.sqlite read/write (PROJECT_GUIDE.md §4.2). Append-only: records are never deleted.

Status changes are also written to ``status_history`` so that ``as_of`` reads return the status a record had at
that time (e.g. a proposed record promoted to active later is still "proposed" before the merge).
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .schema import DDL, Record

COLS = ["record_id", "repo", "rtype", "entity", "attribute", "value", "status", "confidence", "authority",
        "valid_from", "valid_to", "superseded_by", "created_seq", "created_ts", "source_pr", "status_reason"]


class MemoryStore:
    def __init__(self, path: Path | str = ":memory:"):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(DDL)
        self._n = 0

    # ------------------------------------------------------------------ writes
    def new_id(self) -> str:
        self._n += 1
        return f"r{self._n:06d}"

    def add(self, r: Record, event_id: str, span: str, verified: bool, seq: int) -> Record:
        with self.db:
            self.db.execute(f"INSERT INTO records ({','.join(COLS)}) VALUES ({','.join('?' * len(COLS))})",
                            [getattr(r, c) for c in COLS])
            self.db.execute("INSERT OR IGNORE INTO record_evidence VALUES (?,?,?,?)", (r.record_id, event_id, span, int(verified)))
            self.db.execute("INSERT INTO status_history VALUES (?,?,?,?)", (r.record_id, r.created_ts, seq, r.status))
        r.evidence = [event_id]
        return r

    def add_evidence(self, rid: str, event_id: str, span: str, verified: bool, authority: int) -> None:
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO record_evidence VALUES (?,?,?,?)", (rid, event_id, span, int(verified)))
            self.db.execute("UPDATE records SET authority=MAX(authority, ?) WHERE record_id=?", (authority, rid))

    def set_status(self, rid: str, status: str, ts: str, seq: int, *, reason: str | None = None,
                   valid_to: str | None = None, superseded_by: str | None = None) -> None:
        with self.db:
            self.db.execute(
                "UPDATE records SET status=?, status_reason=COALESCE(?, status_reason), valid_to=COALESCE(?, valid_to), "
                "superseded_by=COALESCE(?, superseded_by) WHERE record_id=?",
                (status, reason, valid_to, superseded_by, rid))
            self.db.execute("INSERT INTO status_history VALUES (?,?,?,?)", (rid, ts, seq, status))

    def set_authority(self, rid: str, authority: int) -> None:
        with self.db:
            self.db.execute("UPDATE records SET authority=? WHERE record_id=?", (authority, rid))

    def audit(self, seq: int, event_id: str, claim: dict | None, candidate_id: str | None, relation: str | None,
              agreement: float | None, decision: str, reason: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO audit_log VALUES (?,?,?,?,?,?,?,?)",
                            (seq, event_id, json.dumps(claim) if claim else None, candidate_id, relation, agreement,
                             decision, reason))

    def add_alias(self, repo: str, alias: str, entity: str) -> None:
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO entity_alias VALUES (?,?,?)", (repo, alias, entity))

    # ------------------------------------------------------------------ reads
    def _rec(self, row: sqlite3.Row) -> Record:
        r = Record(**{c: row[c] for c in COLS})
        r.evidence = [x[0] for x in self.db.execute(
            "SELECT event_id FROM record_evidence WHERE record_id=? ORDER BY rowid", (r.record_id,))]
        return r

    def get(self, rid: str) -> Record:
        return self._rec(self.db.execute("SELECT * FROM records WHERE record_id=?", (rid,)).fetchone())

    def current(self, statuses=("active", "proposed", "flagged")) -> list[Record]:
        q = f"SELECT * FROM records WHERE status IN ({','.join('?' * len(statuses))}) ORDER BY created_seq, record_id"
        return [self._rec(r) for r in self.db.execute(q, statuses)]

    def exact(self, entity: str, attribute: str, statuses=("active", "proposed")) -> list[Record]:
        q = (f"SELECT * FROM records WHERE entity=? AND attribute=? AND status IN ({','.join('?' * len(statuses))}) "
             "ORDER BY created_seq")
        return [self._rec(r) for r in self.db.execute(q, (entity, attribute, *statuses))]

    def proposed_from_pr(self, pr: str) -> list[Record]:
        return [self._rec(r) for r in self.db.execute(
            "SELECT * FROM records WHERE source_pr=? AND status='proposed' ORDER BY created_seq", (pr,))]

    def proposed_with_pr_evidence(self, pr: str) -> list[Record]:
        """Proposed records that cite any event of PR ``pr`` (created by it or with its claims added as evidence)."""
        rows = self.db.execute(
            "SELECT DISTINCT r.* FROM records r JOIN record_evidence e ON e.record_id = r.record_id "
            "WHERE r.status='proposed' AND (r.source_pr=? OR e.event_id LIKE ?) ORDER BY r.created_seq",
            (pr, f"pr:{pr}:%"))
        return [self._rec(r) for r in rows]

    def as_of(self, ts: str, seq: int | None = None) -> list[tuple[Record, str]]:
        """Records visible at time ``ts`` with their status at that time:
        valid_from <= ts AND (valid_to IS NULL OR valid_to > ts) AND created_seq <= seq, status from history.
        Superseded records are returned too (status 'superseded' at ts) so callers can explain changes."""
        seq = 10**12 if seq is None else seq
        rows = self.db.execute(
            "SELECT * FROM records WHERE valid_from <= ? AND created_seq <= ? ORDER BY created_seq, record_id", (ts, seq))
        out = []
        for row in rows:
            r = self._rec(row)
            st = self.db.execute(
                "SELECT status FROM status_history WHERE record_id=? AND ts <= ? AND seq <= ? ORDER BY seq DESC, rowid DESC "
                "LIMIT 1", (r.record_id, ts, seq)).fetchone()
            status = st[0] if st else r.status
            if r.valid_to is not None and r.valid_to <= ts and status != "superseded":
                status = "superseded"
            out.append((r, status))
        return out

    def entity_keys(self) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT DISTINCT entity FROM records ORDER BY entity")]

    def audit_rows(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM audit_log ORDER BY rowid")]
