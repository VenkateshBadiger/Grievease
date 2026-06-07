"""
Resolve office phone / email from curated DB records (not LLM or scraping).

Contacts are seeded from data/offices/department_contacts.json and location_registry rows.
"""

from models.office_contact import OfficeContact


def resolve_office_contacts(department, location_text, routing, department_info):
    """Pick the best contact record for department + locality."""
    location_text = (location_text or "").strip().lower()
    best = None
    best_score = -1

    rows = OfficeContact.query.filter_by(department=department).order_by(OfficeContact.priority.desc()).all()
    for row in rows:
        score = row.priority
        for keyword in row.locality_keywords or []:
            keyword = str(keyword).strip().lower()
            if keyword and keyword in location_text:
                score += 20 + len(keyword)

        if score > best_score:
            best_score = score
            best = row

    phone = routing.get("office_phone")
    email = routing.get("office_email")
    helpline = routing.get("office_helpline")
    portal = routing.get("office_portal") or department_info.get("website")
    source = routing.get("contact_source") or "location_registry"

    if best:
        phone = best.phone or best.helpline or phone
        email = best.email or email
        helpline = best.helpline or helpline
        portal = best.portal_url or portal
        source = best.source_note or "office_contacts_db"
        if best.office_name and routing.get("routing_confidence", 0) < 0.7:
            routing["office_name"] = best.office_name
        if best.office_address and routing.get("routing_confidence", 0) < 0.7:
            routing["office_location"] = best.office_address

    if not phone:
        phone = department_info.get("office_phone")
    if not email:
        email = department_info.get("office_email")
    if not helpline:
        helpline = department_info.get("office_helpline")
    if not portal:
        portal = department_info.get("website")

    if not phone and not email and not helpline:
        source = "No curated contact found — use official portal"

    return {
        "office_phone": phone or "",
        "office_email": email or "",
        "office_helpline": helpline or phone or "",
        "office_portal": portal or "",
        "contact_source": source,
    }
