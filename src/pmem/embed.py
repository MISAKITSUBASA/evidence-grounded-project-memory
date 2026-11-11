"""Local embedding wrapper (no API cost). Vectors are L2-normalized, so dot product = cosine."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # bge retrieval instruction


@lru_cache(maxsize=2)
def _model(name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name, device="cpu")


def embed(texts: list[str], model: str = DEFAULT_MODEL, query: bool = False) -> np.ndarray:
    if query and model.startswith("BAAI/bge"):
        texts = [QUERY_PREFIX + t for t in texts]
    return np.asarray(_model(model).encode(texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False))
