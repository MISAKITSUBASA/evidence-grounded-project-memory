"""Configuration (5R): reconciled memory plus raw-event retrieval, under the same token budget as 3L.

Context = the deterministic lookup facts (as in 3L and 5, outside the budget) + config (5)'s records with their change
history (superseded / rejected / flagged markers) within ``memory_tokens`` + RAG chunks within ``rag_tokens``.
memory_tokens + rag_tokens = the 2,000-token retrieval budget of configs 3, 3L, 4, 5. Same answer prompt and
citation post-check as every configuration.
"""

from __future__ import annotations

from pmem.baselines.base import ContextBundle, est_tokens
from pmem.baselines.rag import RAG
from pmem.events.schema import Event

from .pipeline import ReconciledMemory


class MemoryRAG:
    name = "5R_reconciled_rag"

    def __init__(self, memory: ReconciledMemory, rag: RAG):
        self.memory, self.rag = memory, rag  # memory.budget and rag.budget set the split
        self.store = memory.store
        self.stream = memory.stream
        self.cap_stats, self.candidate_cap = memory.cap_stats, memory.candidate_cap

    def ingest(self, e: Event) -> None:
        self.memory.ingest(e)
        self.rag.ingest(e)

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        m = self.memory.context_for(question, as_of)  # lookup facts + records
        r = self.rag.context_for(question, as_of)
        parts = [m.text] if m.text else []
        if r.text:
            parts.append("Raw event excerpts (retrieved):\n" + r.text)
        text = "\n\n".join(parts)
        ids = list(dict.fromkeys(m.source_event_ids + r.source_event_ids))
        return ContextBundle(text, ids, est_tokens(text), m.truncated or r.truncated)
