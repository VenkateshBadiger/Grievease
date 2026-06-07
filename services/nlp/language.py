from langdetect import detect

from services.groq_client import detect_language_with_llm


SUPPORTED_LANGUAGES = {"en", "hi", "kn"}


def detect_input_language(text):
    candidate = "en"
    try:
        candidate = detect_language_with_llm(text)
    except Exception:
        pass

    if candidate not in SUPPORTED_LANGUAGES:
        try:
            fallback = detect(text or "")
            candidate = fallback if fallback in SUPPORTED_LANGUAGES else "en"
        except Exception:
            candidate = "en"

    return candidate

