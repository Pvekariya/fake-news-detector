"""Sentence-transformer embedding helpers.

This module computes article-level and sentence-level embeddings using a
sentence-transformers model. Embeddings are L2-normalised so they can be
queried with a FAISS IndexFlatIP index where cosine similarity is the
inner product.
"""

from __future__ import annotations

import os
from typing import Iterable, List

import numpy as np
from sentence_transformers import SentenceTransformer


# --- FIX 1 -----------------------------------------
# Freeze to a stable CPU-only embedding model
# that requires NO torchvision / NO CLIP / NO GPU.
# ----------------------------------------------------
_EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Force CPU because MPS causes CLIP import issues
_DEVICE = "cpu"


_model: SentenceTransformer | None = None


def _load_model() -> SentenceTransformer:
    """Lazily load and cache the sentence-transformers model."""
    global _model

    if _model is None:
        _model = SentenceTransformer(_EMBED_MODEL_NAME, device=_DEVICE)

    return _model


def _normalise(vecs: np.ndarray) -> np.ndarray:
    """L2-normalise an array of vectors along axis 1."""
    norms = np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
    return vecs / norms


def embed_texts(texts: Iterable[str]) -> np.ndarray:
    """Embed a list of texts into normalised vectors."""
    model = _load_model()

    embeddings = model.encode(
        list(texts),
        batch_size=16,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    return _normalise(embeddings)


def embed_article(title: str, content: str) -> np.ndarray:
    """Embed an entire article (title + content) into a single vector."""
    text = f"{title}\n\n{content}".strip()
    return embed_texts([text])[0]


def embed_sentences(sentences: List[str]) -> np.ndarray:
    """Embed a list of sentences."""
    return embed_texts(sentences)