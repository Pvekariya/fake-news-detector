"""FAISS search helpers with DEMO MODE."""
from __future__ import annotations
import json
import os
from typing import Dict, List, Tuple
import faiss
import numpy as np
from . import embeddings

# Paths
_FAISS_INDEX_PATH = "backend/data/news_faiss.idx"
_META_PATH = "backend/data/news_meta.json"

_index = None
_meta: List[Dict] | None = None

# --- DEMO DATA (Fallback) ---
_DEMO_ARTICLES = [
    {
        "url": "https://example.com/real-news-climate",
        "title": "Scientists Confirm Global Temperatures Rising",
        "content": "New studies published today confirm that global temperatures are rising at an unprecedented rate. Climate scientists warn that immediate action is required to reduce carbon emissions.",
        "domain": "science-daily.com"
    },
    {
        "url": "https://example.com/fake-news-aliens",
        "title": "Aliens Land in Central Park NYC",
        "content": "Shocking reports coming in that a UFO has landed in New York. Eyewitnesses claim green figures were seen walking out. The government is trying to cover this up!",
        "domain": "conspiracy-watch.net"
    },
    {
        "url": "https://example.com/tech-news-ai",
        "title": "AI Models Get Better at Detecting Misinformation",
        "content": "Researchers have developed new transformer models that can detect fake news with 95% accuracy. These tools analyze semantic patterns and source credibility.",
        "domain": "tech-insider.io"
    }
]

def _create_demo_index():
    """Creates an in-memory index from demo articles."""
    print("NOTE: No FAISS index found. Creating DEMO database for testing...")
    texts = [f"{a['title']} {a['content']}" for a in _DEMO_ARTICLES]
    vecs = embeddings.embed_texts(texts)
    
    d = vecs.shape[1]
    index = faiss.IndexFlatIP(d)
    index.add(vecs)
    return index, _DEMO_ARTICLES

def _load_index() -> Tuple[faiss.Index, List[Dict]]:
    """Load FAISS index + metadata or return DEMO index."""
    global _index, _meta
    if _index is not None and _meta is not None:
        return _index, _meta

    if os.path.exists(_FAISS_INDEX_PATH) and os.path.exists(_META_PATH):
        try:
            _index = faiss.read_index(_FAISS_INDEX_PATH)
            with open(_META_PATH, "r", encoding="utf-8") as f:
                _meta = json.load(f)
            return _index, _meta
        except Exception:
            pass # Fallthrough to demo
    
    _index, _meta = _create_demo_index()
    return _index, _meta

def search_similar_articles(article_embedding: np.ndarray, k: int = 3) -> Tuple[Dict, List[Dict]]:
    """Return the best match + top-k candidate matches."""
    index, meta = _load_index()
    
    if len(article_embedding.shape) == 1:
        article_embedding = article_embedding.reshape(1, -1)

    scores, idxs = index.search(article_embedding.astype("float32"), k)
    
    candidates = []
    for score, idx in zip(scores[0], idxs[0]):
        idx = int(idx)
        if idx < 0 or idx >= len(meta):
            continue

        m = meta[idx]
        sim = float(max(0.0, min(1.0, score)))
        
        candidates.append({
            "url": m.get("url", ""),
            "sim": sim,
            "domain": m.get("domain", "unknown"),
            "title": m.get("title", "")
        })

    if not candidates:
        return {"url": "", "sim": 0.0, "domain": "none"}, []

    return candidates[0], candidates

def compute_sentence_highlights(content: str, best_match: Dict) -> List[Dict]:
    """Sentence-level similarity highlights."""
    _, meta = _load_index()
    url = best_match.get("url", "")
    if not url or url == "no-source":
        return []

    ref_article = next((m for m in meta if m.get("url") == url), None)
    if not ref_article:
        return []

    ref_content = ref_article.get("content", "")
    
    def split_sents(t): 
        return [s.strip() + "." for s in t.replace("\n", " ").split(".") if len(s.strip()) > 10]

    q_sents = split_sents(content)
    r_sents = split_sents(ref_content)

    if not q_sents or not r_sents:
        return []

    q_emb = embeddings.embed_sentences(q_sents)
    r_emb = embeddings.embed_sentences(r_sents)

    sim_matrix = np.matmul(q_emb, r_emb.T)

    highlights = []
    for i, sent in enumerate(q_sents):
        sims = sim_matrix[i]
        j = int(np.argmax(sims))
        sim_val = float(sims[j])

        if sim_val >= 0.55: 
            highlights.append({
                "sentence": sent,
                "sim": sim_val,
                "matched_sentence": r_sents[j],
                "matched_url": url,
            })

    return highlights