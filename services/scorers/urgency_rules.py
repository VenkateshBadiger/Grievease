CRITICAL_KEYWORDS = {"live wire", "electrocution", "sewage overflow", "water gushing", "major leak", "accident"}
HIGH_KEYWORDS = {"outage", "no water", "pothole", "garbage", "voltage", "overflow"}
LOW_KEYWORDS = {"query", "information", "minor", "clarification"}


def score_urgency(problem_text, sub_category, image_labels=None):
    text = (problem_text or "").lower()
    labels = " ".join(image_labels or []).lower()
    merged = f"{text} {sub_category or ''} {labels}"

    factors = []
    if any(word in merged for word in CRITICAL_KEYWORDS):
        factors.append("Safety or severe health risk terms detected.")
        return "Critical", factors
    if any(word in merged for word in HIGH_KEYWORDS):
        factors.append("Operational disruption terms detected.")
        return "High", factors
    if any(word in merged for word in LOW_KEYWORDS):
        factors.append("Issue appears informational or low-impact.")
        return "Low", factors

    factors.append("Defaulted to medium due to moderate issue evidence.")
    return "Medium", factors

