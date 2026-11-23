"""Shared interface for every configuration (PROJECT_GUIDE.md §5 stage 3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from pmem.events.schema import Event

# Measured on the litestar pilot window with messages.count_tokens (results/pilot/litestar_token_count.json):
# 325,872 chars / 155,573 tokens = 2.095. Used only to size contexts; billed tokens come from the usage log.
CHARS_PER_TOKEN = 2.1


# Header for record-style contexts (configs 4 and 5): only the ids in [events: ...] are citable.
RECORDS_HEADER = ("Memory records. Each line starts with [events: ...], the event_ids that support it. "
                  "Cite only those event_ids; the record name after them is not an event_id.")


def est_tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def render_event(e: Event, max_chars: int | None = None) -> str:
    text = e.text()
    if max_chars is not None and len(text) > max_chars:
        text = text[:max_chars] + "\n[truncated]"
    return f"[{e.event_id} | {e.ts} | {e.kind} | {e.actor}]\n{text}"


@dataclass
class ContextBundle:
    text: str
    source_event_ids: list[str] = field(default_factory=list)
    tokens: int = 0  # estimated with CHARS_PER_TOKEN
    truncated: bool = False
    llm_cost_usd: float = 0.0  # cost incurred while building this context (e.g. a summary flush)


class MemorySystem(Protocol):
    name: str

    def ingest(self, event: Event) -> None: ...

    def context_for(self, question: str, as_of: str) -> ContextBundle: ...
