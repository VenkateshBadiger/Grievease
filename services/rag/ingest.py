import hashlib
import os
from pathlib import Path

from flask import has_app_context

from services.groq_client import get_text_embedding

try:
    import chromadb
except Exception:  # pragma: no cover
    chromadb = None

try:  # pragma: no cover
    from models import db
    from models.tutorial import TutorialChunk, TutorialDocument
except Exception:  # pragma: no cover
    db = None
    TutorialChunk = None
    TutorialDocument = None


def ingest_tutorial_directory(root_directory="data/tutorials"):
    if chromadb is None:
        return {"ingested": 0, "reason": "chromadb-not-installed"}

    base = Path(root_directory)
    if not base.exists():
        return {"ingested": 0, "reason": "tutorial-data-missing"}

    path = os.getenv("CHROMA_PATH", "./chroma")
    client = chromadb.PersistentClient(path=path)
    collection = client.get_or_create_collection(name="tutorial_chunks")

    ingested = 0
    for markdown_file in base.glob("**/*.md"):
        department_slug = markdown_file.parent.name
        text = markdown_file.read_text(encoding="utf-8")
        chunks = chunk_text(text, chunk_size=400)
        for idx, chunk in enumerate(chunks):
            doc_id = build_chunk_id(markdown_file, idx, chunk)
            embedding = get_text_embedding(chunk)
            source_url = f"https://{department_slug}.karnataka.gov.in/"
            title = markdown_file.stem.replace("_", " ").title()
            collection.upsert(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[chunk],
                metadatas=[
                    {
                        "department_slug": department_slug,
                        "source_url": source_url,
                        "title": title,
                    }
                ],
            )
            persist_tutorial_chunk_if_possible(
                chunk_id=doc_id,
                department_slug=department_slug,
                source_path=str(markdown_file),
                source_url=source_url,
                title=title,
                chunk_text=chunk,
            )
            ingested += 1

    if has_app_context() and db is not None:
        db.session.commit()

    return {"ingested": ingested, "reason": "ok"}


def chunk_text(text, chunk_size=400):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        chunks.append(" ".join(words[start : start + chunk_size]))
        start += max(1, chunk_size - 50)
    return [chunk for chunk in chunks if chunk.strip()]


def build_chunk_id(path, idx, chunk):
    digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:16]
    return f"{path.stem}-{idx}-{digest}"


def persist_tutorial_chunk_if_possible(chunk_id, department_slug, source_path, source_url, title, chunk_text):
    if not has_app_context() or db is None or TutorialDocument is None or TutorialChunk is None:
        return

    document = TutorialDocument.query.filter_by(
        department_slug=department_slug, source_path=source_path
    ).first()
    if not document:
        document = TutorialDocument(
            department_slug=department_slug,
            title=title,
            source_url=source_url,
            source_path=source_path,
        )
        db.session.add(document)
        db.session.flush()

    existing_chunk = TutorialChunk.query.get(chunk_id)
    if existing_chunk:
        existing_chunk.document_id = document.id
        existing_chunk.department_slug = department_slug
        existing_chunk.chunk_text = chunk_text
        existing_chunk.chunk_metadata = {
            "source_url": source_url,
            "title": title,
        }
        return

    db.session.add(
        TutorialChunk(
            id=chunk_id,
            document_id=document.id,
            department_slug=department_slug,
            chunk_text=chunk_text,
            chunk_metadata={
                "source_url": source_url,
                "title": title,
            },
        )
    )

