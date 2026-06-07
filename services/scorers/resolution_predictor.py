BASELINE_DAYS = {
    "BESCOM": 3,
    "BWSSB": 4,
    "BBMP": 5,
}

URGENCY_BONUS = {
    "Critical": -2,
    "High": -1,
    "Medium": 0,
    "Low": 1,
}


def predict_resolution_days(department, urgency, quality_score, has_image):
    baseline = BASELINE_DAYS.get(department, 5)
    urgency_delta = URGENCY_BONUS.get(urgency, 0)
    quality_delta = -1 if quality_score >= 80 else 1 if quality_score < 50 else 0
    image_delta = -1 if has_image else 0

    estimate = max(1, baseline + urgency_delta + quality_delta + image_delta)
    return {
        "predicted_days": estimate,
        "min_days": max(1, estimate - 1),
        "max_days": estimate + 2,
    }

