"""Step 2: candidate retrieval (PROJECT_GUIDE.md §5 stage 4)."""

from __future__ import annotations

import numpy as np

from .extract import Claim
from .schema import Record
from .store import MemoryStore


def key_text(entity: str, attribute: str, value: str) -> str:
    return f"{entity} {attribute} {value}"


def candidates(store: MemoryStore, claim: Claim, embed_fn=None, k: int = 5, min_sim: float = 0.5,
               cap: int | None = None, stats: dict | None = None) -> list[Record]:
    """Exact (entity, attribute) matches among active/proposed records, then embedding top-k above ``min_sim``
    over all active/proposed records (catches rephrased references). Deduplicated, exact matches first.

    ``cap`` (config ``relate_candidate_cap``): at most this many candidates; exact matches newest first, then
    embedding matches by similarity. Each candidate costs n relate calls, and on a long window the exact list grows
    without bound."""
    exact = store.exact(claim.entity, claim.attribute)
    n_exact = len(exact)
    if cap is not None:
        exact = sorted(exact, key=lambda r: r.created_seq, reverse=True)[:cap]
    out = {r.record_id: r for r in exact}
    if embed_fn is not None:
        pool = [r for r in store.current(("active", "proposed")) if r.record_id not in out]
        if pool:
            vecs = embed_fn([key_text(r.entity, r.attribute, r.value) for r in pool])
            q = embed_fn([key_text(claim.entity, claim.attribute, claim.value)])[0]
            sims = vecs @ q
            for i in np.argsort(-sims)[:k]:
                if sims[i] >= min_sim:
                    out.setdefault(pool[i].record_id, pool[i])
    res = list(out.values())
    if stats is not None:  # would the uncapped list have been longer than the cap?
        stats["capped"] = cap is not None and (n_exact > cap or len(res) > cap)
    return res if cap is None else res[:cap]
