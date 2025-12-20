"""Build a FAISS sentence-level index from the news corpus.

This script is optional but provided for completeness. It splits each
article into sentences, builds embeddings for each sentence, and writes a
FAISS index plus metadata that maps each sentence back to its parent
article and sentence index.

Warning: On large corpora this index can become very large. Use with
care in production settings.
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Dict, List, Tuple

import faiss
import numpy as np
from tqdm import tqdm

from sentence_transformers import SentenceTransformer


DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def load_corpus(path: str) -> List[Dict]:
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


def split_sentences(text: str) -> List[str]:
    parts = [p.strip() for p in text.replace("\n", " ").split(".")]
    return [p + "." for p in parts if p]


def build_sentence_index(input_path: str, out_dir: str, batch_size: int = 256) -> None:
    corpus = load_corpus(input_path)
    if not corpus:
        raise SystemExit("Corpus is empty; nothing to index.")

    os.makedirs(out_dir, exist_ok=True)

    print("Warning: Sentence-level index can grow very large on big corpora.")
    print(f"Loaded {len(corpus)} documents from {input_path}")

    model = SentenceTransformer(DEFAULT_MODEL)

    all_sentences: List[str] = []
    meta: List[Dict] = []

    for doc_idx, item in enumerate(corpus):
        content = item.get("content", "")
        article_sents = split_sentences(content)
        for sent_idx, sent in enumerate(article_sents):
            all_sentences.append(sent)
            meta.append(
                {
                    "url": item.get("url", ""),
                    "domain": item.get("domain", ""),
                    "title": item.get("title", ""),
                    "sentence_index": sent_idx,
                    "sentence": sent,
                }
            )

    print(f"Total sentences to index: {len(all_sentences)}")

    all_embeddings: List[np.ndarray] = []
    for i in tqdm(range(0, len(all_sentences), batch_size), desc="Encoding sentences"):
        batch = all_sentences[i : i + batch_size]
        emb = model.encode(batch, batch_size=batch_size, convert_to_numpy=True, show_progress_bar=False)
        all_embeddings.append(emb)

    embeddings = np.vstack(all_embeddings).astype("float32")
    embeddings = l2_normalise(embeddings)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    index_path = os.path.join(out_dir, "news_sentences_faiss.idx")
    meta_path = os.path.join(out_dir, "news_sentences_meta.json")

    faiss.write_index(index, index_path)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"Saved sentence index to {index_path}")
    print(f"Saved sentence metadata to {meta_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build FAISS sentence-level index")
    parser.add_argument("--input", type=str, default="indexer/news_corpus.jsonl", help="Path to JSONL corpus")
    parser.add_argument("--out-dir", type=str, default="backend/data", help="Output directory for index and meta")
    parser.add_argument("--batch", type=int, default=256, help="Batch size for encoding")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_sentence_index(args.input, args.out_dir, batch_size=args.batch)
