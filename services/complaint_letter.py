from datetime import datetime

LETTER_LABELS = {
    "en": {
        "to": "To",
        "from": "From",
        "date": "Date",
        "subject": "Subject",
        "salutation": "Dear Sir/Madam,",
        "closing": "Yours faithfully,",
        "citizen": "[Citizen / Complainant]",
    },
    "hi": {
        "to": "प्रति",
        "from": "प्रेषक",
        "date": "दिनांक",
        "subject": "विषय",
        "salutation": "महोदय/महोदया,",
        "closing": "भवदीय,",
        "citizen": "[नागरिक / शिकायतकर्ता]",
    },
    "kn": {
        "to": "ಗೆ",
        "from": "ರವರಿಂದ",
        "date": "ದಿನಾಂಕ",
        "subject": "ವಿಷಯ",
        "salutation": "ಆದರಣೀಯ ಸರ್/ಮ್ಯಾಡಂ,",
        "closing": "ನಿಮ್ಮ ವಿಶ್ವಾಸಿ,",
        "citizen": "[ನಾಗರಿಕ / ದೂರುದಾರ]",
    },
}

OUTPUT_LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
}


def _labels(language):
    return LETTER_LABELS.get(language, LETTER_LABELS["en"])


def build_complaint_letter(body, subject, office_name, office_location, location, language="en"):
    """Wrap complaint body in a formal letter / email layout."""
    labels = _labels(language)
    date_str = datetime.now().strftime("%d %B %Y")

    to_lines = [line for line in [office_name, office_location] if line and str(line).strip()]
    to_block = "\n".join(to_lines) if to_lines else office_name or "Concerned Authority"

    location_line = (location or "").strip()
    from_block = labels["citizen"]
    if location_line:
        from_block = f"{labels['citizen']}\n{location_line}"

    body_text = (body or "").strip() or "No complaint body returned."

    structured = {
        "to": to_block,
        "from": from_block,
        "date": date_str,
        "subject": (subject or "").strip() or "Formal grievance",
        "salutation": labels["salutation"],
        "body": body_text,
        "closing": labels["closing"],
        "signature": labels["citizen"],
        "labels": {
            "to": labels["to"],
            "from": labels["from"],
            "date": labels["date"],
            "subject": labels["subject"],
        },
    }

    formatted = "\n".join(
        [
            f"{labels['to']}:",
            to_block,
            "",
            f"{labels['from']}:",
            from_block,
            "",
            f"{labels['date']}: {date_str}",
            "",
            f"{labels['subject']}: {structured['subject']}",
            "",
            labels["salutation"],
            "",
            body_text,
            "",
            labels["closing"],
            labels["citizen"],
        ]
    )

    return {"formatted": formatted, "structured": structured}
