"""Configuration (3L): RAG (config 3) plus the same deterministic metadata lookup config (5) uses (guardrail i).

The fair comparison for config (5): both sides get identical lookup fact lines (PR/issue state, author, merger,
approvers, latest commit author and deleter of a path) from ingested events with ts <= as_of, prepended to the
context exactly as config (5) prepends them. The RAG part (chunks, top-k, 2,000-token budget) is unchanged, the
answer prompt is the shared one, and the citation post-check is the same for every configuration.
"""

from __future__ import annotations

from pmem.events.schema import Event
from pmem.memory.lookup import MetadataLookup

from .base import ContextBundle, est_tokens
from .rag import RAG


class RAGLookup:
    name = "3L_rag_lookup"

    def __init__(self, rag: RAG, lookup: MetadataLookup):
        self.rag, self.lookup = rag, lookup

    def ingest(self, event: Event) -> None:
        self.rag.ingest(event)
        self.lookup.ingest(event)

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        b = self.rag.context_for(question, as_of)
        facts, fact_ids = self.lookup.render(question, as_of)
        if not facts:
            return b
        text = f"{facts}\n\n{b.text}" if b.text else facts
        return ContextBundle(text, list(dict.fromkeys(fact_ids + b.source_event_ids)), est_tokens(text), b.truncated,
                             b.llm_cost_usd)
