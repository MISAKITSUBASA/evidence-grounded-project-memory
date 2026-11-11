"""Shared interface for every configuration (PROJECT_GUIDE.md §5 stage 3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from pmem.events.schema import Event

CHARS_PER_TOKEN = 4.0  # estimate used for budgeting context; billed tokens come from the API usage log


def est_tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


@dataclass
class ContextBundle:
    text: str
    source_event_ids: list[str] = field(default_factory=list)
    tokens: int = 0  # estimated


class MemorySystem(Protocol):
    def ingest(self, event: Event) -> None: ...

    def context_for(self, question: str, as_of: str) -> ContextBundle: ...
