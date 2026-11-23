"""Configuration (1): all events with ts <= as_of, oldest first. If over ``max_tokens``, the oldest events are
dropped and ``truncated`` is set (report "fits" checkpoints separately)."""

from __future__ import annotations

from pmem.events.schema import Event

from .base import ContextBundle, est_tokens, render_event


class FullContext:
    name = "1_full_context"

    def __init__(self, max_tokens: int = 100_000):
        self.max_tokens = max_tokens
        self.events: list[Event] = []

    def ingest(self, event: Event) -> None:
        self.events.append(event)

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        visible = [e for e in self.events if e.ts <= as_of]
        parts, ids, used, truncated = [], [], 0, False
        for e in reversed(visible):  # newest first, then restore order
            r = render_event(e)
            t = est_tokens(r)
            if used + t > self.max_tokens:
                truncated = True
                break
            parts.append(r)
            ids.append(e.event_id)
            used += t
        parts.reverse()
        ids.reverse()
        return ContextBundle("\n\n".join(parts), ids, used, truncated)
