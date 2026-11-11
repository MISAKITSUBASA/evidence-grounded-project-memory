"""events.sqlite read/write. Every read takes ``as_of`` (PROJECT_GUIDE.md §0 rule 7).

``as_of`` is an ISO 8601 UTC timestamp; an event is visible iff ``ts <= as_of``.
Optionally ``as_of_seq`` restricts further to ``seq <= as_of_seq`` (used when a checkpoint
falls between two events with the same timestamp).
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable

from .schema import DDL, Event

COLS = [
    "event_id", "repo", "ts", "kind", "source_id", "actor", "actor_role", "authority",
    "title", "body", "diff", "files", "parent_id", "edited", "seq",
]


def sort_key(e: Event) -> tuple[str, str]:
    """Global processing order: (ts, event_id) - deterministic for equal timestamps."""
    return (e.ts, e.event_id)


def assign_seq(events: Iterable[Event]) -> list[Event]:
    out = sorted(events, key=sort_key)
    for i, e in enumerate(out):
        e.seq = i
    return out


class EventStore:
    def __init__(self, path: Path | str):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(DDL)

    def write_all(self, events: Iterable[Event], meta: dict[str, str] | None = None) -> int:
        """Replace the repo's events with ``events`` (seq is (re)assigned here)."""
        evs = assign_seq(events)
        with self.db:
            repos = {e.repo for e in evs}
            for r in repos:
                self.db.execute("DELETE FROM events WHERE repo=?", (r,))
            self.db.executemany(
                f"INSERT INTO events ({','.join(COLS)}) VALUES ({','.join('?' * len(COLS))})",
                [
                    (
                        e.event_id, e.repo, e.ts, e.kind, e.source_id, e.actor, e.actor_role, e.authority,
                        e.title, e.body, e.diff, json.dumps(e.files) if e.files is not None else None,
                        e.parent_id, int(e.edited), e.seq,
                    )
                    for e in evs
                ],
            )
            for k, v in (meta or {}).items():
                self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, v))
        return len(evs)

    @staticmethod
    def _row(r: sqlite3.Row) -> Event:
        d = dict(r)
        d["files"] = json.loads(d["files"]) if d["files"] else None
        d["edited"] = bool(d["edited"])
        return Event(**d)

    def events(
        self,
        repo: str,
        as_of: str,
        *,
        as_of_seq: int | None = None,
        start_seq: int = 0,
        kinds: Iterable[str] | None = None,
    ) -> list[Event]:
        """Events with ``ts <= as_of`` (and ``seq <= as_of_seq`` if given), in seq order."""
        q = "SELECT * FROM events WHERE repo=? AND ts<=? AND seq>=?"
        args: list = [repo, as_of, start_seq]
        if as_of_seq is not None:
            q += " AND seq<=?"
            args.append(as_of_seq)
        if kinds:
            kinds = list(kinds)
            q += f" AND kind IN ({','.join('?' * len(kinds))})"
            args += kinds
        q += " ORDER BY seq"
        return [self._row(r) for r in self.db.execute(q, args)]

    def get(self, event_id: str, as_of: str) -> Event | None:
        r = self.db.execute("SELECT * FROM events WHERE event_id=? AND ts<=?", (event_id, as_of)).fetchone()
        return self._row(r) if r else None

    def by_seq_range(self, repo: str, start: int, end: int, as_of: str) -> list[Event]:
        """Events with start <= seq < end, still filtered by ``as_of``."""
        rows = self.db.execute(
            "SELECT * FROM events WHERE repo=? AND seq>=? AND seq<? AND ts<=? ORDER BY seq", (repo, start, end, as_of)
        )
        return [self._row(r) for r in rows]

    def count(self, repo: str, as_of: str) -> int:
        return self.db.execute("SELECT COUNT(*) FROM events WHERE repo=? AND ts<=?", (repo, as_of)).fetchone()[0]

    def meta(self) -> dict[str, str]:
        return {k: v for k, v in self.db.execute("SELECT key, value FROM meta")}
