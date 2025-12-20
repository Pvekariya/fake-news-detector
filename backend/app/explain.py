"""Explainability utilities for generating token-level importance."""
from __future__ import annotations
import re
from typing import Dict, List

def get_top_tokens(title: str, content: str, extra_factors: Dict[str, float] = None) -> List[Dict[str, float]]:
    """
    Return top tokens mixed with external credibility factors.
    """
    full_text = (str(title) + " " + str(content)).lower()
    # Robust cleaning: find words with 3+ letters
    words = re.findall(r'\b[a-z]{3,}\b', full_text)
    
    if not words: return [{"token": "no-text", "weight": 0.0}]

    stopwords = {"the","and","for","that","with","this","from","have","are","was","not","but","what","all","were","when","can","said","there","use","an","each","which","she","do","how","their","if","will","up","other","about","out","many","then","them","these","so","some","her","would","make","like","him","into","time","has","look","two","more","write","go","see","number","no","way","could","people","my","than","first","water","been","call","who","oil","its","now","find","news","report","says"}

    counts = {}
    for w in words:
        if w not in stopwords: counts[w] = counts.get(w, 0) + 1
    
    if not counts: counts = {w: 1 for w in sorted(words, key=len, reverse=True)[:5]}
    total = sum(counts.values())
    
    # Calculate Word Scores
    scored = []
    for tok, cnt in counts.items():
        weight = cnt / total
        if title and tok in title.lower(): weight *= 1.5
        scored.append((tok, weight))
    scored.sort(key=lambda x: x[1], reverse=True)
    
    # Inject External Factors into the explanation
    final_tokens = [{"token": t, "weight": float(w)} for t, w in scored[:5]]
    
    if extra_factors:
        # If we found a match > 70% similarity
        if extra_factors.get("source_match", 0) > 0.7:
            final_tokens.insert(0, {"token": "verified-source", "weight": 1.0})
        
        # If domain is highly trusted
        if extra_factors.get("domain_rep", 0) > 0.8:
            final_tokens.insert(1, {"token": "trusted-domain", "weight": 0.9})
        elif extra_factors.get("domain_rep", 1) < 0.4:
             final_tokens.insert(0, {"token": "suspect-domain", "weight": 0.9})

    return final_tokens[:6]