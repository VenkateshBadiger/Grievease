from services.mappings import get_department_details, match_category
from services.taxonomy import DEPARTMENT_BY_CATEGORY, infer_subcategory
from services.groq_client import classify_issue_structured


def classify_department(problem_text, image_labels=None):
    category = match_category(problem_text)
    department = DEPARTMENT_BY_CATEGORY.get(category, "BBMP")
    sub_category = infer_subcategory(problem_text, department)
    confidence = 0.7
    reasoning = "Keyword routing fallback."

    try:
        llm_result = classify_issue_structured(problem_text, image_labels=image_labels or [])
    except Exception:
        llm_result = None

    if llm_result:
        candidate_category = llm_result.get("category")
        candidate_department = llm_result.get("department")
        candidate_subcategory = llm_result.get("sub_category")

        if candidate_category in DEPARTMENT_BY_CATEGORY:
            category = candidate_category
            department = DEPARTMENT_BY_CATEGORY[category]

        if candidate_department in {"BESCOM", "BWSSB", "BBMP"}:
            department = candidate_department

        if candidate_subcategory:
            sub_category = str(candidate_subcategory).strip().lower()

        confidence = float(llm_result.get("confidence", 0.8) or 0.8)
        reasoning = llm_result.get("reasoning", "LLM routed issue.")

    department_info = get_department_details(category)
    return {
        "department": department,
        "category": category,
        "sub_category": sub_category,
        "confidence": round(confidence, 3),
        "reasoning": reasoning,
        "department_info": department_info,
    }

