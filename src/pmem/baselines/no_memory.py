"""Configuration (0): no memory. Measures what the model already knows about the repo (pretraining leakage)."""

from __future__ import annotations

from pmem.events.schema import Event

from .base import ContextBundle


class NoMemory:
    name = "0_no_memory"

    def ingest(self, event: Event) -> None:
        pass

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        return ContextBundle("", [], 0)
