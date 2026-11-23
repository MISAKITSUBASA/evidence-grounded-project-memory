"""Record retrieval shared by configurations (4) and (5): entity-key match + embedding similarity, fixed budget."""

from __future__ import annotations

import re

import numpy as np

from pmem.baselines.base import est_tokens

WORD = re.compile(r"[a-z0-9]+")


def _words(s: str) -> set[str]:
    return set(WORD.findall(s.lower()))


def rank(question: str, items: list[tuple[str, str]], budget_tokens: int, embed_fn=None) -> list[int]:
    """items: [(key_text, rendered_text)]. Returns indices to include, best first, within the budget.

    score = 1.0 * (share of key words that occur in the question) + cosine(question, key_text).
    """
    if not items:
        return []
    qw = _words(question)
    lex = np.array([len(_words(k) & qw) / max(len(_words(k)), 1) for k, _ in items])
    if embed_fn is not None:
        vecs = embed_fn([k for k, _ in items])
        q = embed_fn([question], query=True)[0]
        sim = vecs @ q
    else:
        sim = np.zeros(len(items))
    order = np.argsort(-(lex + sim), kind="stable")
    chosen, used = [], 0
    for i in order:
        t = est_tokens(items[i][1])
        if used + t > budget_tokens:
            continue
        chosen.append(int(i))
        used += t
    return chosen
