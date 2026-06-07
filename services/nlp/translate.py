from services.groq_client import translate_text


def translate_problem_to_english(problem_text, language):
    if language == "en":
        return problem_text
    try:
        return translate_text(problem_text, source_language=language, target_language="en")
    except Exception:
        return problem_text


def maybe_translate_output(text, output_language):
    if not text or output_language == "en":
        return text
    try:
        return translate_text(text, source_language="en", target_language=output_language)
    except Exception:
        return text

