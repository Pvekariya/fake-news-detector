# Indexer

This directory contains scripts for building FAISS indices used by the backend.

## Files

- `build_faiss_index.py` – builds an article-level FAISS index from `news_corpus.jsonl`.
- `build_sentence_index.py` – optionally builds a sentence-level FAISS index (can be large).
- `news_corpus.jsonl` – small sample corpus of 5 articles mixing reputable and low-reputation sources.

## Usage

From the project root:

```bash
python indexer/build_faiss_index.py --input indexer/news_corpus.jsonl --out-dir backend/data
# Optional, potentially large
python indexer/build_sentence_index.py --input indexer/news_corpus.jsonl --out-dir backend/data
```

Both scripts will create or overwrite the FAISS index files and associated metadata JSON files under `backend/data/`.
