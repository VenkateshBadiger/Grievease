import math

from services.groq_client import get_text_embedding


def embed_text(text):
    try:
        return get_text_embedding(text)
    except Exception:
        # Fallback: a tiny deterministic pseudo-embedding to keep duplicate checks functional offline.
        vec = [0.0] * 8
        for idx, ch in enumerate((text or "")[:128]):
            vec[idx % 8] += ord(ch) / 255.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def cosine_similarity(vec1, vec2):
    if not vec1 or not vec2:
        return 0.0
    size = min(len(vec1), len(vec2))
    dot = sum(vec1[i] * vec2[i] for i in range(size))
    mag1 = math.sqrt(sum(v * v for v in vec1[:size])) or 1.0
    mag2 = math.sqrt(sum(v * v for v in vec2[:size])) or 1.0
    return dot / (mag1 * mag2)

