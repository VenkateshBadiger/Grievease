from datetime import datetime, timedelta

from models.complaint import Complaint
from services.dedup.embedding import cosine_similarity


def detect_duplicates(current_embedding, department, ward=None, threshold=0.85):
    cutoff = datetime.utcnow() - timedelta(days=90)
    query = Complaint.query.filter(Complaint.created_at >= cutoff, Complaint.department == department)
    if ward:
        query = query.filter(Complaint.ward == ward)
    candidates = query.order_by(Complaint.created_at.desc()).limit(25).all()

    likely = None
    similar = []
    for complaint in candidates:
        similarity = cosine_similarity(current_embedding, complaint.embedding or [])
        if similarity >= 0.7:
            similar.append(
                {
                    "id": complaint.id,
                    "summary": complaint.summary,
                    "created_at": complaint.created_at.isoformat(),
                    "similarity": round(similarity, 3),
                    "is_public": complaint.is_public,
                }
            )
        if similarity >= threshold and (likely is None or similarity > likely["similarity"]):
            likely = {"id": complaint.id, "similarity": similarity}

    status = "none"
    if likely:
        status = "likely"
    elif similar:
        status = "possible"

    return {
        "duplicate_status": status,
        "duplicate_of_id": likely["id"] if likely else None,
        "similarity_score": round(likely["similarity"], 3) if likely else None,
        "similar_complaints": sorted(similar, key=lambda item: item["similarity"], reverse=True)[:5],
    }

