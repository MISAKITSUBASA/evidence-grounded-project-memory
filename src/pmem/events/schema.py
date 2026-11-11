"""Event model and DDL (PROJECT_GUIDE.md §4.1)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EventKind = Literal[
    "commit", "pr_opened", "pr_merged", "pr_closed", "pr_review",
    "issue_opened", "issue_closed", "issue_reopened", "comment",
]
ActorRole = Literal["OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "NONE", "BOT"]
MAINTAINER_ROLES = {"OWNER", "MEMBER", "COLLABORATOR"}


class Event(BaseModel):
    event_id: str
    repo: str
    ts: str = Field(description="ISO 8601 UTC, 'YYYY-MM-DDTHH:MM:SSZ'")
    kind: EventKind
    source_id: str
    actor: str
    actor_role: str | None = None
    authority: int = Field(ge=1, le=4)
    title: str | None = None
    body: str | None = None
    diff: str | None = None
    files: list[str] | None = None
    parent_id: str | None = None
    edited: bool = False
    seq: int = -1  # assigned at store time

    def text(self) -> str:
        """All text that a memory system may read for this event."""
        parts = [p for p in (self.title, self.body, self.diff) if p]
        return "\n\n".join(parts)


DDL = """
CREATE TABLE IF NOT EXISTS events (
  event_id   TEXT PRIMARY KEY,
  repo       TEXT NOT NULL,
  ts         TEXT NOT NULL,
  kind       TEXT NOT NULL,
  source_id  TEXT NOT NULL,
  actor      TEXT NOT NULL,
  actor_role TEXT,
  authority  INTEGER NOT NULL,
  title      TEXT,
  body       TEXT,
  diff       TEXT,
  files      TEXT,
  parent_id  TEXT,
  edited     INTEGER NOT NULL DEFAULT 0,
  seq        INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(repo, ts);
CREATE INDEX IF NOT EXISTS idx_events_seq ON events(repo, seq);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""
