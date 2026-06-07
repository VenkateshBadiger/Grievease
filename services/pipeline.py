from services.classifiers.department import classify_department
from services.classifiers.subcategory import validate_or_fallback_subcategory
from services.dedup.embedding import embed_text
from services.dedup.search import detect_duplicates
from services.groq_client import classify_image_issue, generate_guidance_json
from services.json_utils import extract_string_field, extract_string_list, loads_json_object
from services.mappings import get_department_details
from services.office_contacts import resolve_office_contacts
from services.nlp.language import detect_input_language
from services.nlp.translate import translate_problem_to_english
from services.complaint_letter import build_complaint_letter
from services.prompt_builder import build_prompt
from services.rag.retrieve import retrieve_tutorial_steps
from services.routing.location_router import route_location
from services.scorers.quality import score_complaint_quality
from services.scorers.resolution_predictor import predict_resolution_days
from services.scorers.urgency_rules import score_urgency
from services.taxonomy import SUBCATEGORY_TO_COMPLAINT_TYPE


def run_grievance_pipeline(problem, location, preferred_language="en", image_bytes=None, image_mime_type=None):
    language = detect_input_language(problem)
    problem_en = translate_problem_to_english(problem, language)

    image_labels = classify_image_issue(image_bytes, image_mime_type, problem_en) if image_bytes else []

    classification = classify_department(problem_en, image_labels=image_labels)
    department = classification["department"]
    category = classification["category"]
    sub_category = validate_or_fallback_subcategory(problem_en, department, classification["sub_category"])

    department_info = get_department_details(category)
    routing = route_location(
        location_raw=location,
        department=department,
        fallback_office_name=department_info["office_name"],
        fallback_office_location=department_info["office_location"],
    )
    office_contacts = resolve_office_contacts(
        department=department,
        location_text=location,
        routing=routing,
        department_info=department_info,
    )

    urgency, urgency_factors = score_urgency(problem_en, sub_category, image_labels=image_labels)
    quality_score, quality_feedback = score_complaint_quality(problem_en, location, has_image=bool(image_bytes))
    eta = predict_resolution_days(department, urgency, quality_score, has_image=bool(image_bytes))

    tutorial_steps = retrieve_tutorial_steps(
        department_slug=department.lower(),
        sub_category=sub_category,
        query_text=problem_en,
    )

    prompt = build_prompt(
        problem=problem_en,
        location=location,
        category=category,
        department=department,
        website=department_info["website"],
        office_name=routing["office_name"],
        office_location=routing["office_location"],
        complaint_type=SUBCATEGORY_TO_COMPLAINT_TYPE.get(sub_category, department_info["complaint_type"]),
        tutorial_steps=tutorial_steps,
        output_language=preferred_language or "en",
    )
    llm_response = generate_guidance_json(prompt)
    parsed = parse_llm_response(llm_response, tutorial_steps=tutorial_steps)

    letter = build_complaint_letter(
        body=parsed["complaint"],
        subject=parsed["complaint_subject"],
        office_name=routing["office_name"],
        office_location=routing["office_location"],
        location=location,
        language=preferred_language or "en",
    )

    embedding = embed_text(f"{problem_en} {routing.get('ward') or routing.get('locality') or location}")
    duplicate_info = detect_duplicates(embedding, department=department, ward=routing.get("ward"))

    return {
        "problem_original": problem,
        "problem_en": problem_en,
        "language_detected": language,
        "category": category,
        "sub_category": sub_category,
        "department": department,
        "classification_confidence": classification["confidence"],
        "classification_reasoning": classification["reasoning"],
        "complaint_type": SUBCATEGORY_TO_COMPLAINT_TYPE.get(sub_category, department_info["complaint_type"]),
        "urgency": urgency,
        "urgency_factors": urgency_factors,
        "quality_score": quality_score,
        "quality_feedback": quality_feedback,
        "predicted_resolution_days": eta["predicted_days"],
        "eta_range": {"min_days": eta["min_days"], "max_days": eta["max_days"]},
        "location": location,
        "ward": routing.get("ward"),
        "zone": routing.get("zone"),
        "locality": routing.get("locality"),
        "office_name": routing["office_name"],
        "office_location": routing["office_location"],
        "office_note": department_info["office_note"],
        "office_phone": office_contacts["office_phone"],
        "office_email": office_contacts["office_email"],
        "office_helpline": office_contacts["office_helpline"],
        "office_portal": office_contacts["office_portal"],
        "contact_source": office_contacts["contact_source"],
        "routing_confidence": routing["routing_confidence"],
        "routing_note": routing["routing_note"],
        "subdivision_code": routing["subdivision_code"],
        "website": department_info["website"],
        "tutorial_slug": department_info["tutorial_slug"],
        "tutorial_available": bool(tutorial_steps),
        "tutorial_title": department_info["tutorial_title"],
        "tutorial_steps": tutorial_steps,
        "image_labels": image_labels,
        "documents": department_info["documents"],
        "preferred_language": preferred_language or "en",
        "complaint_subject": parsed["complaint_subject"],
        "summary": parsed["summary"],
        "complaint": letter["formatted"],
        "complaint_letter": letter["structured"],
        "complaint_body": parsed["complaint"],
        "steps": parsed["steps"],
        "tips": parsed["tips"],
        "duplicate_status": duplicate_info["duplicate_status"],
        "duplicate_of_id": duplicate_info["duplicate_of_id"],
        "similarity_score": duplicate_info["similarity_score"],
        "similar_complaints": duplicate_info["similar_complaints"],
        "embedding": embedding,
    }


def parse_llm_response(raw_text, tutorial_steps=None):
    default_subject = "Formal grievance regarding the reported issue"
    tutorial_fallback_steps = steps_from_tutorial(tutorial_steps)

    data = loads_json_object(raw_text)
    if data:
        steps = ensure_list(data.get("steps"))
        tips = ensure_list(data.get("tips"))
        if not steps and tutorial_fallback_steps:
            steps = tutorial_fallback_steps
        return {
            "complaint_subject": str(data.get("complaint_subject") or default_subject).strip(),
            "summary": str(data.get("summary") or "No summary returned.").strip(),
            "complaint": str(data.get("complaint") or "No complaint text returned.").strip(),
            "steps": steps,
            "tips": tips,
        }

    candidate = (raw_text or "").strip()
    steps = extract_string_list(candidate, "steps")
    tips = extract_string_list(candidate, "tips")
    if not steps and tutorial_fallback_steps:
        steps = tutorial_fallback_steps

    return {
        "complaint_subject": extract_string_field(candidate, "complaint_subject") or default_subject,
        "summary": extract_string_field(candidate, "summary") or "No summary returned.",
        "complaint": extract_string_field(candidate, "complaint") or "No complaint text returned.",
        "steps": steps,
        "tips": tips,
    }


def steps_from_tutorial(tutorial_steps):
    if not tutorial_steps:
        return []
    return [
        str(item.get("text", "")).strip()
        for item in tutorial_steps
        if str(item.get("text", "")).strip()
    ]


def ensure_list(value):
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return []

