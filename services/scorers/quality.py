import re


def score_complaint_quality(problem_text, location_text, has_image=False):
    score = 100
    feedback = []

    if len((problem_text or "").split()) < 10:
        score -= 20
        feedback.append("Add more detail about what is happening.")

    if len((location_text or "").split()) < 3:
        score -= 20
        feedback.append("Include a specific location with landmark or ward.")

    if not re.search(r"\b(day|days|week|weeks|month|since|today|yesterday)\b", (problem_text or "").lower()):
        score -= 15
        feedback.append("Mention when the issue started or how long it has continued.")

    if not has_image:
        score -= 10
        feedback.append("Adding a photo can improve issue verification speed.")

    return max(0, score), feedback

