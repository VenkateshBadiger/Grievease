from services.taxonomy import SUBCATEGORY_BY_DEPARTMENT, infer_subcategory


def validate_or_fallback_subcategory(problem_text, department, sub_category):
    allowed = SUBCATEGORY_BY_DEPARTMENT.get(department, [])
    cleaned = (sub_category or "").strip().lower()
    if cleaned in allowed:
        return cleaned
    return infer_subcategory(problem_text, department)

