"""Guardrail (i): actors come only from the event store, never from LLM output."""

from __future__ import annotations

from pmem.events.store import EventStore

from .store import MemoryStore


def who_changed_path(events: EventStore, repo: str, path: str, as_of: str) -> dict | None:
    """Most recent commit on main touching ``path`` with ts <= as_of: author and commit event."""
    hits = [e for e in events.events(repo, as_of, kinds=["commit"]) if path in (e.files or [])]
    if not hits:
        return None
    e = hits[-1]
    return {"actor": e.actor, "event_id": e.event_id, "ts": e.ts, "pr": e.parent_id}


def who_changed_entity(mem: MemoryStore, events: EventStore, repo: str, entity: str, as_of: str) -> list[dict]:
    """Actors of the evidence events behind each record of ``entity`` visible at ``as_of`` (oldest first)."""
    out = []
    for r, status in mem.as_of(as_of):
        if r.entity != entity:
            continue
        for eid in r.evidence:
            e = events.get(eid, as_of)
            if e:
                out.append({"record_id": r.record_id, "value": r.value, "status": status, "actor": e.actor,
                            "event_id": eid, "ts": e.ts})
    return out
