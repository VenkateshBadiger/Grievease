from difflib import SequenceMatcher

from models.location import LocationRegistry


def route_location(location_raw, department, fallback_office_name, fallback_office_location):
    text = (location_raw or "").strip().lower()
    best_match = None
    best_score = 0.0

    rows = LocationRegistry.query.filter_by(department_scope=department).all()
    if not rows:
        rows = LocationRegistry.query.all()

    for row in rows:
        candidates = [row.name_en, row.name_hi or "", row.name_kn or ""]
        candidates.extend(row.aliases or [])
        for candidate in candidates:
            if not candidate:
                continue
            score = SequenceMatcher(None, text, str(candidate).lower()).ratio()
            if str(candidate).lower() in text:
                score = max(score, 0.92)
            if score > best_score:
                best_score = score
                best_match = row

    if best_match and best_score >= 0.62:
        return _build_routing_result(
            best_match,
            round(best_score, 3),
            "Routed using location registry match.",
        )

    return {
        "ward": None,
        "zone": None,
        "locality": None,
        "office_name": fallback_office_name,
        "office_location": fallback_office_location,
        "office_phone": None,
        "office_email": None,
        "office_helpline": None,
        "office_portal": None,
        "contact_source": None,
        "routing_confidence": 0.4,
        "routing_note": "Fallback routing used. Add ward/locality for better accuracy.",
        "subdivision_code": None,
    }


def _build_routing_result(row, confidence, note):
    phone = getattr(row, "phone", None) or row.helpline
    return {
        "ward": row.name_en if row.type == "ward" else None,
        "zone": row.name_en if row.type == "zone" else None,
        "locality": row.name_en if row.type == "locality" else None,
        "office_name": row.office_name,
        "office_location": row.office_address,
        "office_phone": phone,
        "office_email": getattr(row, "email", None),
        "office_helpline": row.helpline,
        "office_portal": row.portal_url,
        "contact_source": "location_registry",
        "routing_confidence": confidence,
        "routing_note": note,
        "subdivision_code": (row.aliases or [None])[0],
    }


def search_locations(query, limit=10):
    if not query:
        return []
    q = f"%{query.strip()}%"
    rows = LocationRegistry.query.filter(LocationRegistry.name_en.ilike(q)).limit(limit).all()
    results = []
    for row in rows:
        results.append(
            {
                "name_en": row.name_en,
                "name_hi": row.name_hi,
                "name_kn": row.name_kn,
                "type": row.type,
                "department_scope": row.department_scope,
                "office_name": row.office_name,
            }
        )
    return results

