"""Build a FAISS article-level index from a JSONL news corpus.

Usage:
    python indexer/build_faiss_index.py --input indexer/news_corpus.jsonl --out-dir backend/data

This script reads a small JSONL corpus where each line is a JSON object
with at least the following keys:

    {"url": str, "domain": str, "title": str, "content": str}

It encodes each article using `sentence-transformers/all-MiniLM-L6-v2`,
L2-normalises the embeddings, and builds a `faiss.IndexFlatIP` index to
approximate cosine similarity using inner products. The index and a
metadata JSON file are written to the given output directory.
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List

import faiss
import numpy as np
from tqdm import tqdm

from sentence_transformers import SentenceTransformer


DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def load_corpus(path: str) -> List[Dict]:
    """Load a JSONL corpus into a list of dictionaries."""

    items: List[Dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            items.append(json.loads(line))
    return items


def l2_normalise(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
    return vecs / norms


def build_index(input_path: str, out_dir: str, batch_size: int = 256) -> None:
    corpus = load_corpus(input_path)
    if not corpus:
        raise SystemExit("Corpus is empty; nothing to index.")

    os.makedirs(out_dir, exist_ok=True)

    print(f"Loaded {len(corpus)} documents from {input_path}")

    model = SentenceTransformer(DEFAULT_MODEL)

    texts = [f"{item.get('title', '')}\n\n{item.get('content', '')}" for item in corpus]

    all_embeddings: List[np.ndarray] = []
    for i in tqdm(range(0, len(texts), batch_size), desc="Encoding articles"):
        batch = texts[i : i + batch_size]
        emb = model.encode(batch, batch_size=batch_size, convert_to_numpy=True, show_progress_bar=False)
        all_embeddings.append(emb)

    embeddings = np.vstack(all_embeddings).astype("float32")
    embeddings = l2_normalise(embeddings)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    index_path = os.path.join(out_dir, "news_faiss.idx")
    meta_path = os.path.join(out_dir, "news_meta.json")

    faiss.write_index(index, index_path)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)

    print(f"Saved index to {index_path}")
    print(f"Saved metadata to {meta_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build FAISS article-level index")
    parser.add_argument("--input", type=str, default="indexer/news_corpus.jsonl", help="Path to JSONL corpus")
    parser.add_argument("--out-dir", type=str, default="backend/data", help="Output directory for index and meta")
    parser.add_argument("--batch", type=int, default=256, help="Batch size for encoding")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_index(args.input, args.out_dir, batch_size=args.batch)
