import json
import re


def extract_json_candidate(raw_text):
    """Pull a JSON object string out of markdown fences or surrounding prose."""
    if not raw_text:
        return ""

    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()

    start = text.find("{")
    if start >= 0:
        return extract_balanced_object(text, start)
    return text


def extract_balanced_object(text, start_index=0):
    depth = 0
    in_string = False
    escape = False

    for index in range(start_index, len(text)):
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start_index : index + 1]

    return text[start_index:].strip()


def escape_newlines_in_json_strings(text):
    """Turn raw line breaks inside JSON string literals into \\n escapes."""
    if not text:
        return text

    result = []
    in_string = False
    escape = False

    for char in text:
        if in_string:
            if escape:
                escape = False
                result.append(char)
            elif char == "\\":
                escape = True
                result.append(char)
            elif char == '"':
                in_string = False
                result.append(char)
            elif char == "\n":
                result.append("\\n")
            elif char == "\r":
                result.append("\\r")
            elif char == "\t":
                result.append("\\t")
            else:
                result.append(char)
            continue

        if char == '"':
            in_string = True
        result.append(char)

    return "".join(result)


def loads_json_object(raw_text):
    """Parse LLM output that may include markdown fences or invalid string newlines."""
    candidate = extract_json_candidate(raw_text)
    if not candidate:
        return None

    attempts = [
        candidate,
        escape_newlines_in_json_strings(candidate),
    ]

    seen = set()
    for attempt in attempts:
        if not attempt or attempt in seen:
            continue
        seen.add(attempt)
        try:
            data = json.loads(attempt)
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            continue

    return None


def extract_string_field(raw_text, field_name):
    pattern = rf'"{re.escape(field_name)}"\s*:\s*"((?:\\.|[^"\\])*)"'
    match = re.search(pattern, raw_text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(f'"{match.group(1)}"')
    except json.JSONDecodeError:
        return match.group(1).replace("\\n", "\n").strip()


def extract_string_list(raw_text, field_name):
    pattern = rf'"{re.escape(field_name)}"\s*:\s*(\[[\s\S]*?\])'
    match = re.search(pattern, raw_text, re.DOTALL)
    if not match:
        return []

    try:
        value = json.loads(match.group(1))
    except json.JSONDecodeError:
        try:
            value = json.loads(escape_newlines_in_json_strings(match.group(1)))
        except json.JSONDecodeError:
            return []

    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]
