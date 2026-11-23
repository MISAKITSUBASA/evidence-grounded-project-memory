"""Configuration (3): RAG over event chunks (PROJECT_GUIDE.md §5 stage 3).

Chunks are <= ``chunk_tokens`` (estimated), each tagged with event_id and timestamp. Retrieval only
considers chunks with ts <= as_of, takes top-k by cosine similarity, and fills a fixed token budget.
"""

from __future__ import annotations

import numpy as np

from pmem.embed import DEFAULT_MODEL, embed
from pmem.events.schema import Event

from .base import CHARS_PER_TOKEN, ContextBundle, est_tokens


def chunk_event(e: Event, chunk_tokens: int = 400) -> list[str]:
    header = f"[{e.event_id} | {e.ts} | {e.kind} | {e.actor}]"
    body = e.text()
    room = int(chunk_tokens * CHARS_PER_TOKEN) - len(header) - 1
    if not body:
        return [header]
    return [f"{header}\n{body[i:i + room]}" for i in range(0, len(body), room)]


class RAG:
    name = "3_rag"

    def __init__(self, top_k: int = 8, budget_tokens: int = 2000, chunk_tokens: int = 400, model: str = DEFAULT_MODEL):
        self.top_k, self.budget, self.chunk_tokens, self.model = top_k, budget_tokens, chunk_tokens, model
        self.chunks: list[tuple[str, str, str]] = []  # (event_id, ts, text)
        self._pending: list[tuple[str, str, str]] = []
        self.vecs = np.zeros((0, 384), dtype=np.float32)

    def ingest(self, event: Event) -> None:
        for c in chunk_event(event, self.chunk_tokens):
            self._pending.append((event.event_id, event.ts, c))

    def _flush(self) -> None:
        if self._pending:
            v = embed([c[2] for c in self._pending], self.model)
            self.vecs = np.vstack([self.vecs, v]) if len(self.vecs) else v
            self.chunks.extend(self._pending)
            self._pending = []

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        self._flush()
        mask = np.array([ts <= as_of for _, ts, _ in self.chunks], dtype=bool)
        if not mask.any():
            return ContextBundle("", [], 0)
        q = embed([question], self.model, query=True)[0]
        scores = self.vecs @ q
        scores[~mask] = -np.inf
        order = [i for i in np.argsort(-scores) if mask[i]][: self.top_k]
        parts, ids, used = [], [], 0
        for i in order:
            eid, _, text = self.chunks[i]
            t = est_tokens(text)
            if used + t > self.budget:
                continue
            parts.append(text)
            ids.append(eid)
            used += t
        return ContextBundle("\n\n---\n\n".join(parts), list(dict.fromkeys(ids)), used)
