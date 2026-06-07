import os
from pathlib import Path

from services.groq_client import get_text_embedding

try:
    import chromadb
except Exception:  # pragma: no cover
    chromadb = None


def _collection():
    if chromadb is None:
        return None
    path = os.getenv("CHROMA_PATH", "./chroma")
    client = chromadb.PersistentClient(path=path)
    return client.get_or_create_collection(name="tutorial_chunks")


def retrieve_tutorial_steps(department_slug, sub_category, query_text, top_k=5):
    collection = _collection()
    if collection is None:
        return load_fallback_tutorial_steps(department_slug)

    try:
        query_embedding = get_text_embedding(f"{department_slug} {sub_category} {query_text}")
        result = collection.query(query_embeddings=[query_embedding], n_results=top_k)
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        steps = []
        for idx, doc in enumerate(docs):
            metadata = metas[idx] if idx < len(metas) else {}
            steps.append(
                {
                    "text": doc,
                    "source": metadata.get("source_url", "Official portal help section"),
                    "title": metadata.get("title", "Department tutorial"),
                }
            )
        return steps or load_fallback_tutorial_steps(department_slug)
    except Exception:
        return load_fallback_tutorial_steps(department_slug)


def load_fallback_tutorial_steps(department_slug):
    tutorial_path = Path(f"data/tutorials/{department_slug}/guide.md")
    if not tutorial_path.exists():
        return []

    lines = tutorial_path.read_text(encoding="utf-8").splitlines()
    bullets = [line[2:].strip() for line in lines if line.startswith("- ")]
    return [
        {
            "text": bullet,
            "source": "Local curated tutorial data",
            "title": f"{department_slug.upper()} filing guide",
        }
        for bullet in bullets[:5]
    ]

