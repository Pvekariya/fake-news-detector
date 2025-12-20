"""Utility functions for domain reputation, credibility, and external APIs."""
from __future__ import annotations
import json
import logging
import os
from typing import Dict, List
import requests
import numpy as np
from . import embeddings

logger = logging.getLogger(__name__)

# --- CONFIGURATION: PUT YOUR KEYS HERE OR IN .ENV ---
_DOMAIN_REP_PATH = "backend/data/domain_reputation.json"

# Paste your actual keys inside the quotes below
_GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", " AIzaSyBCqnPYea4vX29XVfECNWTftd9fiI2lq0M ") 
_GOOGLE_CX_ID = os.environ.get("GOOGLE_CX_ID", "42f466a61029749ca") 
_TWITTER_BEARER_TOKEN = os.environ.get("TWITTER_BEARER_TOKEN", "AAAAAAAAAAAAAAAAAAAAAGOs4gEAAAAAK5qw%2BKG6Jrzs6BnoVP7zFZ5lFA4%3DIsJzdR9bAzOWrsBp93mBeFDqQbfwK37cBkxTfKcGSt8deU0VGn")

# Cache
_domain_rep_cache: Dict[str, float] | None = None

# ---------------------------------------------------------
# 1. CREDIBILITY SCORING SYSTEM (0-100 Scale Logic)
# ---------------------------------------------------------
def compute_credibility(domain_rep: float, fake_prob: float, max_sim: float) -> float:
    """
    Calculates a holistic Trust Score (0.0 to 1.0).
    """
    # Model Trust: If fake_prob is 0.9 (High Fake), trust is 0.1 (Low)
    model_trust = 1.0 - fake_prob
    
    # Source Trust: How closely does this match a verified source?
    source_trust = max_sim

    # Weighted Calculation
    # 40% AI Model | 40% External Corroboration | 20% Domain Reputation
    score = (model_trust * 0.40) + (source_trust * 0.40) + (domain_rep * 0.20)
    
    # Bonus: If we found a near-exact match on Google (Syndicated news), boost confidence
    if max_sim > 0.90:
        score += 0.1

    return float(max(0.0, min(1.0, score)))

# ---------------------------------------------------------
# 2. EXTERNAL SEARCH APIS
# ---------------------------------------------------------
def has_google_keys() -> bool:
    return bool(_GOOGLE_API_KEY and _GOOGLE_CX_ID)

def has_twitter_keys() -> bool:
    return bool(_TWITTER_BEARER_TOKEN)

def has_factcheck_key() -> bool:
    return bool(_GOOGLE_API_KEY)

def run_google_search(query: str, ref_embedding: np.ndarray = None) -> List[Dict]:
    """Search Google Custom Search API."""
    if not has_google_keys(): return []
    try:
        resp = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params={"key": _GOOGLE_API_KEY, "cx": _GOOGLE_CX_ID, "q": query, "num": 3},
            timeout=5
        )
        if resp.status_code != 200: return []
        items = resp.json().get("items", [])
    except: return []

    results = []
    # Calculate similarity
    sims = [0.0] * len(items)
    if items and ref_embedding is not None:
        snippets = [i.get("snippet", "") for i in items]
        if snippets:
            embs = embeddings.embed_texts(snippets)
            if len(ref_embedding.shape) == 1:
                 sims = embs.dot(ref_embedding)
            else:
                 sims = embs.dot(ref_embedding.T).flatten()

    for i, item in enumerate(items):
        sim_val = float(max(0.0, min(1.0, sims[i])))
        results.append({
            "url": item.get("link"),
            "title": item.get("title"),
            "domain": item.get("displayLink"),
            "sim": sim_val,
            "source": "google"
        })
    return results

def run_twitter_search(query: str, ref_embedding: np.ndarray = None) -> List[Dict]:
    """Search Twitter/X API."""
    if not has_twitter_keys(): return []
    try:
        resp = requests.get(
            "https://api.twitter.com/2/tweets/search/recent",
            headers={"Authorization": f"Bearer {_TWITTER_BEARER_TOKEN}"},
            params={"query": f"{query} -is:retweet lang:en", "max_results": 10, "tweet.fields": "text"},
            timeout=5
        )
        if resp.status_code != 200: return []
        tweets = resp.json().get("data", [])
    except: return []

    results = []
    sims = [0.0] * len(tweets)
    if tweets and ref_embedding is not None:
        texts = [t.get("text", "") for t in tweets]
        embs = embeddings.embed_texts(texts)
        if len(ref_embedding.shape) == 1:
            sims = embs.dot(ref_embedding)
        else:
            sims = embs.dot(ref_embedding.T).flatten()

    for i, t in enumerate(tweets):
        sim_val = float(max(0.0, min(1.0, sims[i])))
        if sim_val < 0.25: continue # Filter noise
        results.append({
            "url": f"https://twitter.com/x/status/{t.get('id')}",
            "title": t.get("text"),
            "domain": "twitter.com",
            "sim": sim_val,
            "source": "twitter"
        })
    
    results.sort(key=lambda x: x['sim'], reverse=True)
    return results[:3]

def run_fact_check_search(title: str, content: str) -> List[Dict[str, str]]:
    """Search Google Fact Check API."""
    if not has_factcheck_key(): return []
    # Placeholder for future implementation
    return []

# ---------------------------------------------------------
# 3. HELPERS
# ---------------------------------------------------------
def domain_reputation(domain: str) -> float:
    if _domain_rep_cache is None: _load_domain_reputation()
    return _domain_rep_cache.get((domain or "").lower().strip(), 0.5)

def _load_domain_reputation():
    global _domain_rep_cache
    if os.path.exists(_DOMAIN_REP_PATH):
        with open(_DOMAIN_REP_PATH, "r") as f: _domain_rep_cache = json.load(f)
    else: _domain_rep_cache = {}

def domain_from_title_or_default(title: str) -> str:
    t = title or "unknown"
    return f"{t.lower().replace(' ', '-')[:20]}.local"