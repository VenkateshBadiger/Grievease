import hashlib
import json
import os

import requests


def generate_guidance(prompt):
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    return request_chat_completion(prompt=prompt, model=model)


def generate_guidance_json(prompt):
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    try:
        return request_chat_completion(prompt=prompt, model=model, json_mode=True)
    except Exception:
        return request_chat_completion(prompt=prompt, model=model)


def request_chat_completion(prompt, model, json_mode=False):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Missing GROQ_API_KEY. Add it to your .env file before running the app.")

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {
                "role": "system",
                "content": "You are a precise civic grievance assistant. Follow output format exactly.",
            },
            {"role": "user", "content": prompt},
        ],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()

    data = response.json()
    choices = data.get("choices", [])
    if not choices:
        raise ValueError("Groq returned no choices.")
    content = choices[0].get("message", {}).get("content", "")
    if not content:
        raise ValueError("Groq returned an empty response.")
    return content


def generate_json(prompt):
    from services.json_utils import loads_json_object

    raw = generate_guidance_json(prompt)
    return loads_json_object(raw)


def classify_issue_structured(problem_text, image_labels=None):
    prompt = f"""
Classify this grievance for Karnataka civic routing.
Text: {problem_text}
Image labels: {", ".join(image_labels or [])}

Return JSON only:
{{
  "department": "BESCOM|BWSSB|BBMP",
  "category": "Electricity|Water|Roads/Garbage",
  "sub_category": "outage|billing|meter|voltage|streetlight|new_connection|no_supply|low_pressure|leak|sewage_overflow|quality|pothole|road_damage|garbage|drain_block|street_vending|tree_fall",
  "confidence": 0.0,
  "reasoning": "short reason"
}}
""".strip()
    return generate_json(prompt)


def detect_language_with_llm(text):
    prompt = f"""
Detect language of this text and return only one code: en, hi, kn, or other.
Text: {text}
""".strip()
    response = generate_guidance(prompt).strip().lower()
    return response.split()[0].strip(".,:;")


def translate_text(text, source_language, target_language):
    prompt = f"""
Translate the following grievance text from {source_language} to {target_language}.
Preserve location names, ward numbers, account IDs, and complaint IDs exactly.
Return only translated text.
Text: {text}
""".strip()
    return generate_guidance(prompt).strip()


def get_text_embedding(text):
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_EMBED_MODEL", "")
    if api_key and model:
        try:
            return request_embedding(text=text, model=model, api_key=api_key)
        except Exception:
            pass
    return fallback_embedding(text)


def request_embedding(text, model, api_key):
    url = "https://api.groq.com/openai/v1/embeddings"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {"model": model, "input": text}
    response = requests.post(url, headers=headers, json=payload, timeout=45)
    response.raise_for_status()
    data = response.json()
    vectors = data.get("data", [])
    if not vectors:
        raise ValueError("Embedding response was empty.")
    embedding = vectors[0].get("embedding")
    if not embedding:
        raise ValueError("Embedding vector missing.")
    return embedding


def classify_image_issue(image_bytes, mime_type, problem_text):
    if not image_bytes:
        return []

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return []

    model = os.getenv("GROQ_VISION_MODEL", os.getenv("GROQ_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct"))
    import base64

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Classify this grievance image into zero or more labels from: "
                            "pothole, garbage_pile, water_leak, road_damage, streetlight, meter, other. "
                            f"Problem text: {problem_text}. Return comma separated labels only."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('utf-8')}"
                        },
                    },
                ],
            }
        ],
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        merged = (content or "").lower()
        labels = [label.strip() for label in merged.replace("\n", ",").split(",")]
    except Exception:
        return []

    allowed = {"pothole", "garbage_pile", "water_leak", "road_damage", "streetlight", "meter", "other"}
    return [label for label in labels if label in allowed]


def fallback_embedding(text):
    # Deterministic local embedding fallback when provider embeddings are unavailable.
    digest = hashlib.sha256((text or "").encode("utf-8")).digest()
    vector = []
    for i in range(0, len(digest), 2):
        value = int.from_bytes(digest[i : i + 2], "big")
        vector.append((value / 65535.0) * 2 - 1)
    return vector

