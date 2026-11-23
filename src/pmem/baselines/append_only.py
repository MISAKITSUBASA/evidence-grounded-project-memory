"""Configuration (4): append-only structured memory. Same extraction as (5); every claim is appended as an
active record; no conflict detection, no supersession, no verification."""

from __future__ import annotations

from dataclasses import dataclass

from pmem.events.schema import Event
from pmem.memory.retrieve import rank
from pmem.memory.stream import ClaimStream

from .base import RECORDS_HEADER, ContextBundle, est_tokens


@dataclass
class AORecord:
    rtype: str
    entity: str
    attribute: str
    value: str
    ts: str
    event_id: str


class AppendOnly:
    name = "4_append_only"

    def __init__(self, stream: ClaimStream, budget_tokens: int = 2000, embed_fn=None):
        self.stream, self.budget, self.embed_fn = stream, budget_tokens, embed_fn
        self.records: list[AORecord] = []

    def ingest(self, event: Event) -> None:
        for c in self.stream.claims(event):
            self.records.append(AORecord(c.rtype, c.entity, c.attribute, c.value, event.ts, event.event_id))

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        vis = [r for r in self.records if r.ts <= as_of]
        items = [(f"{r.entity} {r.attribute} {r.value}",
                  f"- [events: {r.event_id}] {r.entity} / {r.attribute}: {r.value} ({r.rtype}; since {r.ts})") for r in vis]
        idx = rank(question, items, self.budget, self.embed_fn)
        text = "\n".join(items[i][1] for i in idx)
        if text:
            text = f"{RECORDS_HEADER}\n{text}"
        return ContextBundle(text, list(dict.fromkeys(vis[i].event_id for i in idx)), est_tokens(text))
