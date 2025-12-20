import os
import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
NEWS_FOLDER = "backend/data/news_corpus"      # create this folder & add text files
INDEX_PATH = "backend/data/news_faiss.idx"
META_PATH = "backend/data/news_meta.json"

def load_articles():
    articles = []
    meta = []

    if not os.path.exists(NEWS_FOLDER):
        print("❌ No news_corpus folder found.")
        return [], []

    for fname in os.listdir(NEWS_FOLDER):
        if not fname.endswith(".txt"):
            continue
        path = os.path.join(NEWS_FOLDER, fname)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().strip()

        articles.append(content)
        meta.append({
            "url": fname.replace(".txt", ""),
            "domain": "news.local",
            "content": content,
            "title": fname.replace(".txt", "")
        })

    return articles, meta


def build():
    print("🔍 Loading model...")
    model = SentenceTransformer(EMBED_MODEL)

    print("📄 Loading articles...")
    articles, meta = load_articles()
    if not articles:
        print("❌ No articles found. Aborting.")
        return

    print(f"Embedding {len(articles)} articles...")
    embeddings = model.encode(articles, convert_to_numpy=True)
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    embeddings = embeddings / norms

    print("🧱 Building FAISS index...")
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    faiss.write_index(index, INDEX_PATH)

    with open(META_PATH, "w") as f:
        json.dump(meta, f, indent=2)

    print("✅ FAISS index created.")
    print("Saved to:")
    print(f" • {INDEX_PATH}")
    print(f" • {META_PATH}")


if __name__ == "__main__":
    build()