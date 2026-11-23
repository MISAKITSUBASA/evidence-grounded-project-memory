"""Configuration (1): all events with ts <= as_of, oldest first. If over ``max_tokens``, the oldest events are
dropped and ``truncated`` is set (report "fits" checkpoints separately)."""

from __future__ import annotations

from typing import Callable

from pmem.events.schema import Event

from .base import ContextBundle, est_tokens, render_event


class FullContext:
    """``token_counter`` (optional, exact): the chars-per-token estimate is off by up to ~9% on diff-heavy text,
    so when the estimate is within ``exact_margin`` of ``max_tokens`` the context is counted exactly and the
    oldest events are dropped until it fits. Keeps real prompts under the price-tier line."""

    name = "1_full_context"

    def __init__(self, max_tokens: int = 100_000, token_counter: Callable[[str], int] | None = None,
                 exact_margin: float = 0.15, name: str | None = None):
        self.max_tokens = max_tokens
        self.token_counter, self.exact_margin = token_counter, exact_margin
        self.events: list[Event] = []
        if name:
            self.name = name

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
        if self.token_counter and used > self.max_tokens * (1 - self.exact_margin):
            exact = self.token_counter("\n\n".join(parts))
            while exact > self.max_tokens and parts:
                # drop the oldest events in proportion to the overshoot (at least one), then recount
                k = max(1, int(len(parts) * (exact - self.max_tokens) / exact))
                parts, ids, truncated = parts[k:], ids[k:], True
                exact = self.token_counter("\n\n".join(parts))
            used = exact
        return ContextBundle("\n\n".join(parts), ids, used, truncated)
