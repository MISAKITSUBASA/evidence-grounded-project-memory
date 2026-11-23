"""Structured memory records (PROJECT_GUIDE.md §4.2)."""

from __future__ import annotations

from dataclasses import dataclass, field

STATUSES = ("proposed", "active", "superseded", "flagged")

DDL = """
CREATE TABLE IF NOT EXISTS records (
  record_id TEXT PRIMARY KEY, repo TEXT NOT NULL, rtype TEXT NOT NULL, entity TEXT NOT NULL,
  attribute TEXT NOT NULL, value TEXT NOT NULL, status TEXT NOT NULL, confidence REAL NOT NULL,
  authority INTEGER NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT, superseded_by TEXT,
  created_seq INTEGER NOT NULL, created_ts TEXT NOT NULL, source_pr TEXT, status_reason TEXT
);
CREATE TABLE IF NOT EXISTS record_evidence (
  record_id TEXT, event_id TEXT, span TEXT, verified INTEGER, PRIMARY KEY (record_id, event_id)
);
CREATE TABLE IF NOT EXISTS entity_alias (repo TEXT, alias TEXT, entity TEXT, PRIMARY KEY (repo, alias));
CREATE TABLE IF NOT EXISTS audit_log (
  seq INTEGER, event_id TEXT, claim_json TEXT, candidate_id TEXT, relation TEXT, agreement REAL,
  decision TEXT, reason TEXT
);
CREATE TABLE IF NOT EXISTS status_history (
  record_id TEXT, ts TEXT, seq INTEGER, status TEXT
);
"""


@dataclass
class Record:
    record_id: str
    repo: str
    rtype: str
    entity: str
    attribute: str
    value: str
    status: str
    confidence: float
    authority: int
    valid_from: str
    created_seq: int
    created_ts: str
    valid_to: str | None = None
    superseded_by: str | None = None
    source_pr: str | None = None
    status_reason: str | None = None
    evidence: list[str] = field(default_factory=list)
