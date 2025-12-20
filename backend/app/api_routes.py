from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl
from . import extractor, model, embeddings, faiss_search, explain, utils

router = APIRouter()

# --- Schemas ---
class FetchUrlRequest(BaseModel): url: HttpUrl
class FetchUrlResponse(BaseModel): title: str; content: str; domain: str
class AnalyzeRequest(BaseModel): url: Optional[HttpUrl]=None; title: Optional[str]=None; content: Optional[str]=None
class TokenWeight(BaseModel): token: str; weight: float
class Explanation(BaseModel): top_tokens: List[TokenWeight]
class Match(BaseModel): url: str; sim: float; domain: str; title: Optional[str]=""; source: Optional[str]="database"
class Highlight(BaseModel): sentence: str; sim: float; matched_sentence: str; matched_url: str
class FactCheckMatch(BaseModel): url: str; claim: str; verdict: str
class AnalyzeResponse(BaseModel):
    credibility: float; fake_prob: float; best_match: Match; candidates: List[Match]
    highlights: List[Highlight]; fact_check_matches: List[FactCheckMatch]; explanation: Explanation

# --- Routes ---
@router.post("/fetch-url", response_model=FetchUrlResponse)
async def fetch_url(payload: FetchUrlRequest) -> FetchUrlResponse:
    try: extracted = extractor.extract_article(str(payload.url))
    except Exception as exc: raise HTTPException(status_code=400, detail=str(exc))
    return FetchUrlResponse(**extracted)

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(payload: AnalyzeRequest) -> AnalyzeResponse:
    # 1. Data Prep
    url_str = str(payload.url).strip() if payload.url else ""
    use_url = url_str.startswith(("http://", "https://"))
    if use_url:
        article = extractor.extract_article(url_str)
        title = (article.get("title") or "").strip()
        content = (article.get("content") or "").strip()
        domain = (article.get("domain") or "").strip()
    else:
        title = (payload.title or "").strip()
        content = (payload.content or "").strip()
        domain = utils.domain_from_title_or_default(title)
        if not content: raise HTTPException(status_code=400, detail="Content required.")

    # 2. AI Prediction
    fake_prob, model_warning = model.get_fake_probability(title, content)

    # 3. Similarity Search (Internal DB)
    article_embedding = embeddings.embed_article(title, content)
    best_match_db, candidates_db = faiss_search.search_similar_articles(article_embedding)
    for c in candidates_db: c["source"] = "database"
    if best_match_db: best_match_db["source"] = "database"

    highlights = faiss_search.compute_sentence_highlights(content, best_match_db)

    # 4. External Searches (Google & Twitter)
    external_candidates = []
    # Use title for better search queries, fallback to first 100 chars
    query_text = title if len(title) > 10 else content[:100]
    
    if utils.has_google_keys():
        external_candidates.extend(utils.run_google_search(query_text, article_embedding))
    if utils.has_twitter_keys():
        external_candidates.extend(utils.run_twitter_search(query_text, article_embedding))

    # 5. Combine & Sort Candidates
    all_candidates = candidates_db + external_candidates
    # Sort by similarity descending
    all_candidates.sort(key=lambda x: x.get("sim", 0), reverse=True)
    
    # Best match determines the Source Trust score
    best_match = all_candidates[0] if all_candidates else best_match_db
    max_sim = float(best_match.get("sim", 0.0))

    # 6. Scoring
    domain_rep = utils.domain_reputation(domain)
    credibility = utils.compute_credibility(domain_rep, fake_prob, max_sim)

    # 7. Explainability
    extra_factors = {"source_match": max_sim, "domain_rep": domain_rep}
    top_tokens = explain.get_top_tokens(title, content, extra_factors)
    if model_warning: top_tokens.append({"token": "short-text", "weight": 0.0})

    # 8. Formatting
    if not best_match.get("url"): best_match["url"] = "no-source"
    if "source" not in best_match: best_match["source"] = "database"

    return AnalyzeResponse(
        credibility=float(credibility),
        fake_prob=float(fake_prob),
        best_match=Match(**best_match),
        candidates=[Match(**c) for c in all_candidates[:6]],
        highlights=[Highlight(**h) for h in highlights],
        fact_check_matches=[],
        explanation=Explanation(top_tokens=[TokenWeight(**t) for t in top_tokens])
    )