"""Configuration (2): rolling summary. Every ``every`` events the LLM rewrites "old summary + new events" into a
new summary of at most ``max_tokens``. Pending events are folded in when a question is asked, so the summary
covers exactly the events with ts <= as_of. Update cost is logged under tag ``summary``."""

from __future__ import annotations

from pmem.events.schema import Event
from pmem.llm import LLMClient

from .base import CHARS_PER_TOKEN, ContextBundle, est_tokens, render_event

SYSTEM = """You maintain a running summary of a software project's state for an engineer who will later answer \
questions about it. Rewrite the summary to incorporate the new events. Keep: decisions and their changes \
(what replaced what, when), requirements, implementation status of features, PR/issue states, who did what. \
When something changes, state the current value and briefly note the previous one. Mention event_ids for key facts. \
Stay under {limit} tokens; drop the least important details first. Output only the summary."""


class RollingSummary:
    name = "2_rolling_summary"

    def __init__(self, client: LLMClient, every: int = 20, max_tokens: int = 1500, event_chars: int = 6000):
        self.client, self.every, self.max_tokens, self.event_chars = client, every, max_tokens, event_chars
        self.summary = ""
        self.summary_ids: list[str] = []
        self.pending: list[Event] = []
        self.cost = 0.0

    def ingest(self, event: Event) -> None:
        self.pending.append(event)
        if len(self.pending) >= self.every:
            self._update(self.pending)
            self.pending = []

    def _update(self, events: list[Event]) -> float:
        new = "\n\n".join(render_event(e, self.event_chars) for e in events)
        user = f"<current_summary>\n{self.summary or '(empty)'}\n</current_summary>\n\n<new_events>\n{new}\n</new_events>"
        r = self.client.complete([{"role": "user", "content": user}], system=SYSTEM.format(limit=self.max_tokens),
                                 max_tokens=self.max_tokens + 2500, tag="summary")
        text = r.text.strip()
        cap = int(self.max_tokens * CHARS_PER_TOKEN)
        self.summary = text[:cap]
        self.summary_ids += [e.event_id for e in events]
        c = 0.0 if r.cached else r.cost_usd
        self.cost += c
        return c

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        due = [e for e in self.pending if e.ts <= as_of]
        cost = 0.0
        if due:
            cost = self._update(due)
            self.pending = [e for e in self.pending if e.ts > as_of]
        return ContextBundle(self.summary, [], est_tokens(self.summary), llm_cost_usd=cost)
