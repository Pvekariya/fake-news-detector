# fake-news-detector

A complete, runnable full-stack demo that performs realtime fake-news detection with:

- **Backend**: FastAPI (Python) + HuggingFace classifier + sentence-transformers + FAISS.
- **Frontend**: React (Vite) + TailwindCSS.
- **Features**: URL fetching, copy-detection, domain reputation, optional live web search (SerpAPI), optional Google Fact Check Tools API, and explanation tokens.

> **Security note**: Never paste real API keys into prompts or commit them to git. Only place them in `backend/.env` on your local machine.

---

## Repository Layout

```text
fake-news-detector/
├─ backend/
│  ├─ app/
│  │  ├─ main.py
│  │  ├─ api_routes.py
│  │  ├─ model.py
│  │  ├─ embeddings.py
│  │  ├─ faiss_search.py
│  │  ├─ extractor.py
│  │  ├─ utils.py
│  │  └─ explain.py
│  ├─ models/               # placeholder for fine-tuned model
│  ├─ data/                 # FAISS index + metadata + domain reputation
│  ├─ requirements.txt
│  ├─ Dockerfile
│  └─ .env.example
├─ indexer/
│  ├─ build_faiss_index.py
│  ├─ build_sentence_index.py
│  ├─ news_corpus.jsonl
│  └─ README.md
├─ frontend/
│  ├─ src/
│  │  ├─ components/
│  │  │  ├─ CredChecker.jsx
│  │  │  ├─ ResultCard.jsx
│  │  │  ├─ HighlightedText.jsx
│  │  │  └─ MatchList.jsx
│  │  ├─ App.jsx
│  │  ├─ main.jsx
│  │  └─ index.css
│  ├─ package.json
│  ├─ tailwind.config.js
│  ├─ postcss.config.cjs
│  ├─ vite.config.js
│  └─ Dockerfile
├─ docker-compose.yml
├─ docs/
│  └─ api_flow.md
├─ tests/
│  ├─ backend_tests.py
│  └─ sample_pages/
│     └─ sample_article.html
└─ README.md (this file)
```

---

## 1. Configure environment

1. Create a virtual environment (recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
   ```

2. Copy the example env file and fill in any keys you have:

   ```bash
   cp backend/.env.example backend/.env
   ```

3. Edit `backend/.env` and (optionally) set:

   - `SERPAPI_KEY=...` (for live search)
   - `FACTCHECK_API_KEY=...` (for fact-check API)
   - `MODEL_PATH=backend/models/fake_model` (after you place a fine-tuned classifier there)

The backend gracefully degrades when keys or models are missing and returns notes in the JSON response.

---

## 2. Install backend dependencies

From the project root:

```bash
pip install --upgrade pip
pip install -r backend/requirements.txt
```

---

## 3. Build the FAISS index locally

The backend expects a FAISS index at `backend/data/news_faiss.idx` and metadata at `backend/data/news_meta.json`.

From the project root:

```bash
python indexer/build_faiss_index.py --input indexer/news_corpus.jsonl --out-dir backend/data
# Optional sentence-level index (can be large on real corpora)
python indexer/build_sentence_index.py --input indexer/news_corpus.jsonl --out-dir backend/data
```

You can replace `indexer/news_corpus.jsonl` with your own corpus, preserving the JSONL schema.

---

## 4. Run the backend locally

From the project root (with virtualenv activated):

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Verify it is up:

```bash
curl http://localhost:8000/health
# -> {"status":"ok"}
```

---

## 5. Run the frontend locally

From the project root:

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

Then open your browser at `http://localhost:5173`.

If your backend is not on the default `http://localhost:8000`, set `VITE_API_BASE`:

```bash
VITE_API_BASE=http://localhost:8000 npm run dev
```

---

## 6. Run everything via Docker Compose

Make sure Docker is running, then from the project root:

```bash
docker compose build
docker compose up
```

- Backend: http://localhost:8000
- Frontend: http://localhost:5173

The `backend/data` directory is mounted into the backend container so your FAISS index files are visible.

---

## 7. Running tests

Backend tests use `pytest` and a saved HTML page for the `/fetch-url` endpoint.

From the project root (with virtualenv activated):

```bash
pytest tests/backend_tests.py
```

The tests mock heavy components (HuggingFace models, FAISS index, and external APIs) to keep the suite fast and self-contained.

---

## 8. CPU vs GPU usage

By default, both the classifier and sentence-transformers run on CPU. To enable GPU acceleration:

1. Install GPU-compatible builds of PyTorch and FAISS (if needed).
2. Set these environment variables before starting the backend:

   ```bash
   export MODEL_DEVICE=cuda
   export EMBED_DEVICE=cuda
   ```

3. The exact places where device selection happens:

   - `backend/app/model.py` – look for the line:

     ```python
     _DEVICE = os.environ.get("MODEL_DEVICE", "cpu")
     ```

   - `backend/app/embeddings.py` – look for the line:

     ```python
     _DEVICE = os.environ.get("EMBED_DEVICE", "cpu")  # Change to "cuda" for GPU (see docs/api_flow.md).
     ```

   You can either set the environment variables or change these defaults explicitly in code.

---

## 9. Notes and limitations

- This is a **demo** and should not be considered a production fact-checking system.
- Classifier outputs are generic unless you plug in a fine-tuned model at `backend/models/fake_model`.
- External APIs (SerpAPI and Google Fact Check Tools) are **optional** and are disabled by default; the backend returns clear JSON messages when they are not configured.
- The provided FAISS index is built from a tiny sample corpus in `indexer/news_corpus.jsonl`. You should swap in your own dataset for serious usage.

---

## 10. Next steps

- Swap in your own news corpus and rebuild the FAISS indices.
- Integrate a fine-tuned fake-news classifier.
- Deploy the stack to your preferred environment with Docker or Kubernetes.
