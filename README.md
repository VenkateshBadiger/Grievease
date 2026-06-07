# GrievEase Demo

Minimal Flask demo for an AI-powered grievance redressal assistant for Indian users.

## Features

- Takes `problem description` and `location`
- Maps the issue to a simple category using keyword rules
- Maps category to department and official website
- Uses Groq API to generate:
  - formal complaint
  - complaint summary
  - filing steps
  - tips for better resolution
- Displays the result in a cleaner assistant-style complaint page
- Includes Home, Departments, Status, Public Board, and Tutorial pages
- Shows fixed official website, office location, and detailed document checklist from backend mappings

## Department Mapping

- Electricity -> BESCOM
- Water -> BWSSB
- Roads/Garbage -> BBMP

## Project Structure

```text
grievease-demo/
  app.py
  requirements.txt
  .env.example
  services/
    groq_client.py
    mappings.py
    prompt_builder.py
  static/
    app.js
    style.css
  templates/
    index.html
    complaint.html
    departments.html
    status.html
    tutorial.html
```

## Setup

1. Open a terminal in the project folder.
2. Create a virtual environment:

```powershell
python -m venv .venv
```

3. Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
pip install -r requirements.txt
```

5. Create a `.env` file by copying `.env.example`.
6. Add your Groq API key inside `.env`.
7. Keep `GROQ_MODEL=llama-3.3-70b-versatile` unless you have a specific reason to change it.

## Run

```powershell
python app.py
```

Then open:

```text
http://127.0.0.1:3000
```

Main pages:

- `/` -> landing page
- `/complaint` -> complaint generation interface
- `/departments` -> department overview
- `/status` -> status demo page
- `/public` -> public grievance board

## Notes

- The category mapping is rule-based for now.
- The official website always comes from hardcoded mappings, not from the model.
- If the model returns invalid JSON, the app still shows the raw complaint text and keeps the other lists empty.
- If Groq embedding model is not configured, the app uses deterministic local fallback embeddings for duplicate and tutorial retrieval.
