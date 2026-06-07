from services.complaint_letter import OUTPUT_LANGUAGE_NAMES


def build_prompt(
    problem,
    location,
    category,
    department,
    website,
    office_name,
    office_location,
    complaint_type,
    tutorial_steps=None,
    output_language="en",
):
    tutorial_block = ""
    if tutorial_steps:
        joined_steps = "\n".join([f"- {item.get('text', '')} (source: {item.get('source', 'N/A')})" for item in tutorial_steps])
        tutorial_block = f"\nGrounded tutorial context:\n{joined_steps}\nUse only these references when listing portal steps.\n"

    language_name = OUTPUT_LANGUAGE_NAMES.get(output_language, OUTPUT_LANGUAGE_NAMES["en"])

    return f"""
You are helping an Indian citizen prepare a government grievance.

Use the details below:
- Problem: {problem}
- Location: {location}
- Category: {category}
- Department: {department}
- Official website: {website}
- Relevant office: {office_name}
- Office location: {office_location}
- Complaint type: {complaint_type}
{tutorial_block}

Rules:
1. Write the entire response in {language_name}. Keep official department names, office names, and URLs in their original form.
2. Do not change the department or website.
3. Do not invent any new website.
4. The "complaint" field must contain only the letter body (4–5 formal paragraphs, roughly 180–280 words total). Use respectful government correspondence tone (e.g. "I beg to bring to your kind notice", "I request your good offices to"). Do not include To, From, Date, Subject, salutation, or signature — the app adds those.
5. Give practical filing steps for the named department.
6. Return valid JSON only (no markdown fences). Use \\n for line breaks inside string values.

Return this JSON shape:
{{
  "complaint_subject": "short subject line for the grievance",
  "complaint": "body paragraphs only",
  "summary": "2 to 3 sentence summary",
  "steps": ["step 1", "step 2"],
  "tips": ["tip 1", "tip 2"]
}}
""".strip()
