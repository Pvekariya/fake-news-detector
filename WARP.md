# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project overview

This repository is a full-stack demo for realtime fake-news detection:

- **Backend**: FastAPI service (`backend/app`) that exposes `/health`, `/fetch-url`, and `/analyze` endpoints.
- **ML + retrieval**: HuggingFace text classifier, sentence-transformers embeddings, and FAISS indices over a small news corpus (`backend/data`, built from `indexer/`).
- **Frontend**: React + Vite + Tailwind (`frontend/`) that calls the backend and visualizes credibility, copy-detection matches, sentence-level highlights, and explanation tokens.

The backend is designed to **gracefully degrade**: if ML models, FAISS indices, or external API keys are missing, it still returns a well-formed JSON response with warnings embedded in the explanation fields.

## Essential commands

All commands are shown from the **repository root**.

### Python environment and backend dependencies

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install --upgrade pip
pip install -r backend/requirements.txt
```

### Build FAISS indices (required for non-dummy retrieval)

```bash
python indexer/build_faiss_index.py --input indexer/news_corpus.jsonl --out-dir backend/data
# Optional sentence-level index (can be large on real corpora)
python indexer/build_sentence_index.py --input indexer/news_corpus.jsonl --out-dir backend/data
```

These scripts create `backend/data/news_faiss.idx` and `backend/data/news_meta.json` (plus sentence-level artifacts if enabled). They can be rerun any time you change the corpus.

### Run the backend locally (FastAPI)

```bash
# With virtualenv activated
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Health check for debugging/tests:

```bash
curl http://localhost:8000/health
```

The backend reads configuration (API keys, model paths, FAISS paths) from `backend/.env` when present. Copy and edit the example file locally (never commit real keys):

```bash
cp backend/.env.example backend/.env
```

### Run the frontend locally (Vite dev server)

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

By default the frontend talks to `http://localhost:8000`. To point it elsewhere:

```bash
VITE_API_BASE=http://localhost:9000 npm run dev
```

### Run everything via Docker Compose

```bash
docker compose build
docker compose up
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

`backend/data` and `backend/models` are volume-mounted into the backend container so locally built indices and models are visible.

### Run backend tests

Tests use `pytest` and `fastapi.testclient`, with heavy components (models, FAISS, external APIs) mocked out.

```bash
# All backend tests
pytest tests/backend_tests.py

# Single test example
pytest tests/backend_tests.py::test_analyze_mocked
```

## High-level architecture

### Request flow and core pipeline

The main API contract is documented in `docs/api_flow.md` and implemented under `backend/app/`:

- **`GET /health`** (`backend/app/main.py`): simple liveness probe returning `{ "status": "ok" }`.
- **`POST /fetch-url`** (`backend/app/api_routes.py`):
  - Request: `{ "url": "..." }`.
  - Calls `extractor.extract_article(url)` to fetch HTML and extract `title`, `content`, and `domain`.
  - Response: `{ "title", "content", "domain" }`.
- **`POST /analyze`** (`backend/app/api_routes.py`): orchestrates the full pipeline and always returns the same JSON shape:
  - `credibility` (final score in `[0,1]`).
  - `fake_prob` (classifier-derived probability in `[0,1]`, or neutral default when classifier is missing).
  - `best_match` and `candidates` (retrieval over local FAISS index plus optional live-search results).
  - `highlights` (sentence-level copy-detection vs. the best local match).
  - `fact_check_matches` (optional matches from Google Fact Check Tools, or a synthetic entry explaining why it is disabled).
  - `explanation.top_tokens` (top pseudo-tokens with weights, plus special zero-weight tokens encoding warnings/notes).

The high-level steps in `analyze` are:

1. **Extraction**
   - If a URL is provided, reuses `extractor.extract_article` to populate `title`, `content`, and `domain`.
   - If only `title`/`content` are provided, uses them directly and falls back to `utils.domain_from_title_or_default`.
2. **Fake probability** (`backend/app/model.py`)
   - `get_fake_probability(title, content)` lazily loads a HuggingFace classifier from `MODEL_PATH` (fine-tuned local) or `CLASSIFIER_MODEL` (hub model; default `roberta-base`).
   - Returns `(fake_prob, warning)`; on any load/inference failure, returns `0.5` with a human-readable warning.
3. **Article-level embedding + FAISS search**
   - `embeddings.embed_article(title, content)` produces an L2-normalised vector using a sentence-transformers model.
   - `faiss_search.search_similar_articles(embedding)` runs k-NN over `backend/data/news_faiss.idx` and metadata in `backend/data/news_meta.json`.
   - If the FAISS files are missing, a tiny in-memory index with a single dummy entry is used so the rest of the pipeline still works.
4. **Sentence-level highlights**
   - `faiss_search.compute_sentence_highlights(content, best_match)` finds the reference article for `best_match.url`, splits both articles into sentences, embeds them, and computes cosine similarities.
   - Returns highlight objects for sentences with similarity ≥ 0.6, including the matched sentence and URL.
5. **Live search (SerpAPI) and fact checking (Google Fact Check Tools)**
   - Controlled by environment variables loaded in `backend/app/utils.py`:
     - `SERPAPI_KEY` → `utils.has_serpapi_key()` / `run_serp_search`.
     - `FACTCHECK_API_KEY` → `utils.has_factcheck_key()` / `run_fact_check_search`.
   - When enabled, additional candidates and `fact_check_matches` are appended.
   - When disabled, the code adds explanatory tokens or synthetic fact-check entries instead of failing.
6. **Explainability tokens** (`backend/app/explain.py`)
   - `get_top_tokens(title, content)` currently uses a fast token-frequency heuristic with title-boosted weights (SHAP integration is stubbed behind `_shap_token_explanation`).
   - Warnings from earlier stages are encoded as `MODEL_WARNING:` or similar tokens with zero weight.
7. **Domain reputation and credibility**
   - `utils.domain_reputation(domain)` loads `backend/data/domain_reputation.json` once and returns a reputation score in `[0,1]` (default `0.5` for unknown domains).
   - `utils.compute_credibility(domain_rep, fake_prob, copy_sim)` applies the documented formula:
     - Chooses `copy_boost` from similarity to the best match.
     - Computes `credibility = domain_rep * (1 - fake_prob) * copy_boost + 0.3 * (1 - fake_prob)` and clamps to `[0,1]`.

### Backend modules and responsibilities

Key modules under `backend/app/`:

- **`main.py`**
  - Creates the FastAPI app, adds permissive CORS (for local frontends), mounts the `api_routes` router, and exposes `/health`.
- **`api_routes.py`**
  - Defines Pydantic request/response models for `/fetch-url` and `/analyze`.
  - Orchestrates the full flow described above and normalizes downstream dicts into well-typed response objects.
- **`extractor.py`**
  - Fetches HTML via `requests.get` and parses it using either **newspaper3k** (preferred) or a BeautifulSoup fallback.
  - Returns a simple `{ "title", "content", "domain" }` dict.
- **`embeddings.py`**
  - Wraps a sentence-transformers model (`SENTENCE_EMBED_MODEL`, default `sentence-transformers/all-MiniLM-L6-v2`).
  - Respects `EMBED_DEVICE` (`cpu` by default; set to `cuda` for GPU) and always L2-normalises vectors so that FAISS `IndexFlatIP` works as cosine similarity.
  - Exposes `embed_article` (single article) and `embed_sentences` (batch sentences).
- **`faiss_search.py`**
  - Lazily loads the FAISS index and metadata from `FAISS_INDEX_PATH` / `META_PATH` env vars (defaulting under `backend/data/`).
  - Exposes `search_similar_articles` for article-level retrieval and `compute_sentence_highlights` for fine-grained similarity.
- **`model.py`**
  - Handles classifier loading and inference via HuggingFace `pipeline`.
  - Uses `MODEL_PATH` (local directory) if set; otherwise falls back to `CLASSIFIER_MODEL`.
  - Returns neutral defaults whenever the model is missing or inference fails, to keep the API stable.
- **`utils.py`**
  - Domain reputation loading and caching from `backend/data/domain_reputation.json`.
  - Credibility formula implementation.
  - SerpAPI and Fact Check Tools integrations, including request construction, error handling, and embedding of retrieved snippets via `embeddings`.
- **`explain.py`**
  - Heuristic token importance scoring, currently used for `explanation.top_tokens`.
  - Contains an (inactive) SHAP-based path that could be wired up to a real model in the future.

### Indexer scripts and data

The **indexer** folder (`indexer/`) owns building the retrieval artifacts consumed by the backend:

- `build_faiss_index.py` – converts `indexer/news_corpus.jsonl` (or a compatible JSONL file) into:
  - `backend/data/news_faiss.idx` (FAISS index).
  - `backend/data/news_meta.json` (metadata with URLs, titles, domains, and content snippets).
- `build_sentence_index.py` – optional sentence-level index generation for more fine-grained retrieval.

These scripts can be run against a different corpus as long as you preserve the expected JSONL schema; the backend does not need to change.

### Frontend structure and API usage

The React frontend (`frontend/src/`) is a thin UI layer over the backend API:

- `App.jsx`
  - Holds application state (`inputMode`, `url`, `title`, `content`, `result`, `loading`, `error`).
  - Derives `API_BASE` from `import.meta.env.VITE_API_BASE` with fallback `http://localhost:8000`.
  - Implements the main `handleAnalyze` flow:
    - Optionally calls `POST /fetch-url` to extract article fields from a URL.
    - Calls `POST /analyze` with the resolved `url`, `title`, and `content`.
    - Stores the full JSON response plus the extracted `domain` for display.
- `components/CredChecker.jsx`
  - Renders the input form for URL-based vs. pasted-text analysis.
  - Delegates submission to the `onAnalyze` callback from `App.jsx`.
- `components/ResultCard.jsx`
  - Visualizes the scalar `credibility` and `fake_prob` values and the current `best_match`.
- `components/HighlightedText.jsx`
  - Splits the analyzed content into sentences and overlays per-sentence background intensity based on `highlights`.
- `components/MatchList.jsx`
  - Lists top candidate matches (both local FAISS and any SerpAPI-based ones), showing URL, similarity percentage, and domain.

The frontend assumes the backend response shape documented in `docs/api_flow.md`; when extending the API, keep that contract stable or update the components accordingly.

### Tests

The test suite currently focuses on the backend under `tests/backend_tests.py`:

- Uses `fastapi.testclient.TestClient` to drive requests against the app defined in `backend.app.main`.
- `test_fetch_url_with_sample_html` monkeypatches `requests.get` in `backend.app.extractor` to return a bundled HTML fixture (`tests/sample_pages/sample_article.html`).
- `test_analyze_mocked` monkeypatches the classifier, embeddings, FAISS search, external-API helpers, and explanation module to:
  - Avoid loading large models or FAISS artifacts.
  - Assert the exact JSON shape returned by `/analyze` and basic types of nested fields.

When adding new backend behavior, follow these patterns: monkeypatch external dependencies and assert against the API surface rather than internal implementation details.
