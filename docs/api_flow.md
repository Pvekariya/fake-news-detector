# API Flow and Developer Notes

This document describes the end-to-end request flow for the fake-news-detector backend, where to configure API keys, and how to switch between CPU and GPU execution.

## Request Flow

### 1. `GET /health`

- Simple liveness check.
- Implemented in `backend/app/main.py` as the `health` endpoint.
- Returns:
  - `{ "status": "ok" }` when the service is running.

### 2. `POST /fetch-url`

- Request body: `{ "url": "..." }`.
- Handled in `backend/app/api_routes.py`.
- Calls `extractor.extract_article(url)`:
  - Performs an HTTP GET with `requests`.
  - Tries `newspaper3k` first, then falls back to a BeautifulSoup-based extractor.
  - Extracts `title`, `content`, and `domain`.
- Response JSON:
  - `{ "title": "...", "content": "...", "domain": "example.com" }`.

### 3. `POST /analyze`

- Request body: `{ "url": "...", "title": "...", "content": "..." }` (at least one field required).
- Orchestrated in `backend/app/api_routes.py` in the `analyze` endpoint.

High-level steps:

1. **Extraction**
   - If `url` is provided, calls `extractor.extract_article(url)` to populate `title`, `content`, and `domain`.
   - If only `title` and/or `content` are provided, uses them directly and infers a fallback domain via `utils.domain_from_title_or_default`.

2. **Fake probability**
   - `model.get_fake_probability(title, content)` in `backend/app/model.py`.
   - Loads a HuggingFace classifier from `MODEL_PATH` or `CLASSIFIER_MODEL`.
   - Returns `(fake_prob, warning)` where `fake_prob` is in `[0, 1]`.
   - If the model is missing or fails to load, returns `fake_prob=0.5` and a warning string. The pipeline continues with partial features.

3. **Article embedding and FAISS search**
   - `embeddings.embed_article(title, content)` in `backend/app/embeddings.py` creates a normalised vector.
   - `faiss_search.search_similar_articles(embedding)` in `backend/app/faiss_search.py`:
     - Loads `backend/data/news_faiss.idx` and `backend/data/news_meta.json`.
     - Runs a k-NN search and returns:
       - `best_match` – the top neighbour.
       - `candidates` – the top-`k` neighbours.

4. **Sentence-level highlights**
   - `faiss_search.compute_sentence_highlights(content, best_match)` in `backend/app/faiss_search.py`:
     - Splits the analyzed article and reference article into sentences.
     - Embeds each set of sentences and computes cosine similarities.
     - Returns `highlights` for sentences with `sim >= 0.6`:
       - `{ "sentence", "sim", "matched_sentence", "matched_url" }`.

5. **Live search (SerpAPI)**
   - Controlled by `utils.has_serpapi_key()` in `backend/app/utils.py`.
   - When `SERPAPI_KEY` is set in `.env`, `utils.run_serp_search(title, content)`:
     - Calls SerpAPI with a query built from the title and top sentences.
     - Embeds result snippets and computes similarity to the article.
     - Returns additional candidate matches appended to `candidates`.
   - When `SERPAPI_KEY` is missing, a JSON note is appended to `explanation.top_tokens` to indicate live search is disabled.

6. **Fact checking (Google Fact Check Tools API)**
   - Controlled by `utils.has_factcheck_key()`.
   - When `FACTCHECK_API_KEY` is set in `.env`, `utils.run_fact_check_search(title, content)`:
     - Queries the Fact Check Tools API.
     - Maps responses into `fact_check_matches` with `{ "url", "claim", "verdict" }`.
   - When `FACTCHECK_API_KEY` is missing, a synthetic `fact_check_matches` entry notes that fact checking is disabled.

7. **Explainability**
   - `explain.get_top_tokens(title, content)` in `backend/app/explain.py`:
     - Currently uses a fast token-weight heuristic that boosts tokens appearing in the title and content.
     - Returns `[{ "token": "...", "weight": 0.0-1.0 }, ...]`.
   - If the classifier or external APIs are missing, notes are appended as special tokens with weight `0.0`.

8. **Domain reputation and final credibility score**
   - `utils.domain_reputation(domain)` in `backend/app/utils.py`:
     - Loads `backend/data/domain_reputation.json`.
     - Returns a domain score in `[0, 1]`, defaulting to `0.5` when unknown.
   - `utils.compute_credibility(domain_rep, fake_prob, copy_sim)` computes the final score using the exact formula:

     ```text
     copy_boost = 0.95 if sim >= 0.92 else 0.85 if sim >= 0.75 else 0.7
     credibility = clamp(domain_rep * (1 - fake_prob) * copy_boost + 0.3 * (1 - fake_prob), 0, 1)
     ```

9. **Final JSON response**

   The API returns the exact shape:

   ```json
   {
     "credibility": 0.72,
     "fake_prob": 0.28,
     "best_match": {"url":"...","sim":0.94,"domain":"..."},
     "candidates":[{"url":"...","sim":0.82,"domain":"..."}],
     "highlights":[{"sentence":"...","sim":0.95,"matched_sentence":"...","matched_url":"..."}],
     "fact_check_matches":[{"url":"...","claim":"...","verdict":"false"}],
     "explanation":{"top_tokens":[{"token":"x","weight":0.12}]}
   }
   ```

## Environment Variables and API Keys

Copy `backend/.env.example` to `backend/.env` and fill in the values locally (never commit real keys):

- `SERPAPI_KEY` – enables live web search via SerpAPI.
- `NEWSAPI_KEY` – reserved for any future news-API integrations (not required).
- `FACTCHECK_API_KEY` – enables Google Fact Check Tools API.
- `FAISS_INDEX_PATH` – path to the article-level FAISS index (default: `backend/data/news_faiss.idx`).
- `META_PATH` – path to metadata JSON (default: `backend/data/news_meta.json`).
- `MODEL_PATH` – directory containing a fine-tuned classifier model.
- `SENTENCE_EMBED_MODEL` – sentence-transformers model name.
- `CLASSIFIER_MODEL` – classifier model name (fallback when `MODEL_PATH` is missing).

## CPU vs GPU Usage

### CPU mode (default)

- By default, both the classifier and the sentence-transformer run on CPU.
- `backend/app/embeddings.py`:

  ```python
  _DEVICE = os.environ.get("EMBED_DEVICE", "cpu")  # Change to "cuda" for GPU (see docs/api_flow.md).
  ```

  - Set `EMBED_DEVICE=cuda` in your environment to run sentence embeddings on GPU.

- `backend/app/model.py`:

  ```python
  _DEVICE = os.environ.get("MODEL_DEVICE", "cpu")
  _nlp = pipeline("text-classification", model=_model, tokenizer=_tokenizer, device=0 if _DEVICE == "cuda" else -1)
  ```

  - Set `MODEL_DEVICE=cuda` to run the classifier on GPU (device index `0`).

### GPU mode

1. Ensure you have a CUDA-capable environment with PyTorch configured for GPU.
2. Install compatible GPU builds of `torch` and `faiss-gpu` if desired.
3. Set the following in your shell or `.env`:

   ```bash
   export MODEL_DEVICE=cuda
   export EMBED_DEVICE=cuda
   ```

4. Restart the backend so that the environment variables are picked up.

## Replacing Models

- To use a custom or GPU-optimised sentence-transformer:
  - Update `SENTENCE_EMBED_MODEL` in `.env`.
  - Or change the default in `backend/app/embeddings.py`.
- To use a fine-tuned classifier:
  - Place the model under `backend/models/fake_model`.
  - Set `MODEL_PATH=backend/models/fake_model` in `.env`.
  - Optionally adjust `CLASSIFIER_MODEL` to point to a different HuggingFace hub model.

## Where to Paste Keys

- Paste your keys only into `backend/.env` on your local machine.
- Do **not** paste keys into source files or command history.
- The backend loads them at startup and exposes partial functionality when keys are missing, always returning clear JSON notes about which features are disabled.
