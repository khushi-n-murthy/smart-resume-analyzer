# Smart Resume Analyzer

A full-stack web application that analyses resumes against job descriptions using NLP, TF-IDF scoring, and the Groq LLM API. It computes an ATS compatibility score, identifies skill gaps, and generates a personalised cover letter, career roadmap, and resume improvement suggestions for each candidate.

---

## Table of Contents

- [Features](#features)
- [Architecture Overview](#architecture-overview)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Login](#login)
- [Running the Application](#running-the-application)
- [API Reference](#api-reference)
- [Scoring Algorithm](#scoring-algorithm)
- [Module Reference](#module-reference)
- [Testing](#testing)
- [Team & Responsibilities](#team--responsibilities)
- [Troubleshooting](#troubleshooting)

---

## Features

**Candidate mode**
- Upload a PDF or DOCX resume and paste a job description
- Receive an ATS compatibility score (0–100) with a full breakdown
- See matched and missing skills visualised in a bar chart
- Get an AI-generated, personalised cover letter
- Receive a 6–8 step career development roadmap tailored to the skill gap
- Get 5 specific, actionable resume improvement suggestions

**Recruiter mode**
- Upload up to 50 resumes at once against a single job description
- Receive a ranked table sorted by ATS score descending
- Each entry shows matched and missing keywords for quick screening

**AI regeneration**
- Regenerate any AI output (cover letter, roadmap, suggestions) independently via dedicated endpoints without re-uploading the resume

---

## Architecture Overview

```
Frontend (Vanilla JS / HTML / CSS)
        |
        | HTTP (JSON + multipart/form-data)
        v
Flask Backend (Python 3.11+)
        |
        |-- Parsing layer    (pdfplumber, PyPDF2, python-docx)
        |-- NLP layer        (spaCy, NLTK, regex)
        |-- Scoring layer    (scikit-learn TF-IDF, cosine similarity)
        |-- AI layer         (Groq REST API via grok_client)
        |-- API layer        (Flask Blueprints, CORS, error handlers)
```

The backend is a stateless Flask server. No database is used — all analysis happens in-memory per request. The Groq API is called three times per full analysis: once each for the cover letter, roadmap, and optimizer suggestions.

---

## Project Structure

```
smart-resume-analyzer/
|
|-- backend/
|   |-- app.py                          # Flask app factory and entry point
|   |-- config.py                       # Environment variable loading (Config class)
|   |-- requirements.txt
|   |
|   |-- api/
|   |   |-- routes/
|   |   |   |-- candidate_routes.py    # POST /api/analyze, GET /api/health
|   |   |   |-- recruiter_routes.py    # POST /api/recruiter/bulk-analyze
|   |   |   |-- ai_routes.py           # POST /api/ai/cover-letter|roadmap|optimizer
|   |   |-- middleware/
|   |       |-- error_handler.py       # Centralised JSON error handlers
|   |
|   |-- core/
|   |   |-- parser/
|   |   |   |-- pdf_parser.py          # PDF text extraction (pdfplumber + PyPDF2)
|   |   |   |-- docx_parser.py         # DOCX text extraction (python-docx)
|   |   |
|   |   |-- nlp/
|   |   |   |-- preprocessor.py        # Cleaning, tokenisation, lemmatisation
|   |   |   |-- keyword_extractor.py   # Skill dictionary matching
|   |   |   |-- entity_extractor.py    # Name, email, phone, education, experience
|   |   |
|   |   |-- scoring/
|   |   |   |-- tfidf_scorer.py        # TF-IDF vectorisation
|   |   |   |-- cosine_similarity.py   # Cosine similarity computation
|   |   |   |-- ats_scorer.py          # Weighted ATS score (0-100)
|   |   |
|   |   |-- ai/
|   |       |-- grok_client.py         # Groq REST API wrapper
|   |       |-- cover_letter_gen.py    # Cover letter prompt + generation
|   |       |-- roadmap_gen.py         # Career roadmap prompt + generation
|   |       |-- resume_optimizer.py    # Improvement suggestions prompt + generation
|   |
|   |-- models/
|   |   |-- resume.py                  # ParsedResume dataclass
|   |   |-- analysis_result.py         # AnalysisResult dataclass
|   |   |-- job_description.py         # JobDescription dataclass
|   |
|   |-- utils/
|   |   |-- file_validator.py          # Extension and size checks
|   |   |-- response_formatter.py      # success_response / error_response helpers
|   |   |-- text_cleaner.py            # Unicode normalisation, artefact removal
|   |
|   |-- tests/
|       |-- test_integration.py        # Full pipeline smoke test (no HTTP)
|       |-- test_parser.py
|       |-- test_scorer.py
|       |-- ... (one file per module)
|
|-- frontend/
|   |-- index.html
|   |-- login.html                     # Landing / mode selection page
|   |-- pages/
|   |   |-- candidate.html
|   |   |-- recruiter.html
|   |-- css/
|   |   |-- main.css
|   |   |-- candidate.css
|   |   |-- recruiter.css
|   |   |-- components.css
|   |   |-- themes/dark.css
|   |   |-- themes/light.css
|   |-- js/
|       |-- main.js
|       |-- api/apiClient.js           # Fetch wrapper for all backend calls
|       |-- candidate/upload.js
|       |-- candidate/resultsRenderer.js
|       |-- candidate/charts.js        # Chart.js skill gap bar chart
|       |-- recruiter/bulkUpload.js
|       |-- recruiter/rankingTable.js
|
|-- .env.example
|-- .gitignore
|-- README.md
|-- requirements.txt
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend framework | Flask 3.0, Flask-CORS |
| PDF parsing | pdfplumber 0.11 (primary), PyPDF2 3.0 (fallback) |
| DOCX parsing | python-docx 1.1 |
| NLP | spaCy 3.7 (en_core_web_sm), NLTK 3.8 |
| Scoring | scikit-learn 1.5 (TF-IDF), scipy (cosine similarity) |
| AI generation | Groq REST API (llama3-8b-8192 default) |
| Frontend | Vanilla HTML / CSS / JavaScript, Chart.js |
| Production server | Gunicorn 22 |
| Testing | pytest 8.2, pytest-cov |

---

## Prerequisites

- Python 3.11 or higher
- pip
- A Groq API key — get one free at [console.groq.com](https://console.groq.com)
- A browser and a way to serve static files (VS Code Live Server, Python http.server, etc.)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/khushi-n-murthy/smart-resume-analyzer.git
cd smart-resume-analyzer
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Download the spaCy language model

```bash
python -m spacy download en_core_web_sm
```

This is required for name extraction from resumes. NLTK data (stopwords, wordnet) is downloaded automatically on first run.

---

## Configuration

### 1. Create your .env file

Copy the example and fill in your values:

```bash
cp .env.example .env
```

### 2. Edit .env

```env
# Required — your Groq API key
GROK_API_KEY=gsk_your_key_here

# Model to use (llama3-8b-8192 is fast and free-tier compatible)
GROK_MODEL=llama3-8b-8192

# Flask secret key — change this in production
SECRET_KEY=change-me-in-production

# Enable debug mode during development (never true in production)
FLASK_DEBUG=false

# Maximum resume file size in megabytes
MAX_FILE_SIZE_MB=10

# The origin where your frontend is served
# For VS Code Live Server the default is http://127.0.0.1:5500
CORS_ORIGIN=http://127.0.0.1:5500
```

The .env file must be placed in the project root (alongside the backend/ folder), or directly inside backend/. The `grok_client.py` searches both locations automatically.

### Available Groq models

| Model | Speed | Context | Notes |
|---|---|---|---|
| llama3-8b-8192 | Fast | 8K | Recommended default |
| llama3-70b-8192 | Slower | 8K | Higher quality output |
| mixtral-8x7b-32768 | Medium | 32K | Good for long resumes |
| gemma-7b-it | Fast | 8K | Lightweight alternative |

---

## Login

The application uses a hardcoded login page to restrict access. Enter these credentials when prompted:

| Field | Value |
|---|---|
| Username | Khushi |
| Password | 12345 |

The login is implemented entirely on the frontend — there is no server-side session or token. It is intended as a basic access gate for the current development and demo phase and should be replaced with proper authentication before any public or production deployment.

---

## Running the Application

### Backend

```bash
cd backend
python app.py
```

The server starts at `http://localhost:5000`. You should see:

```
2024-01-15 10:00:00  INFO  app — Smart Resume Analyzer backend started.
2024-01-15 10:00:00  INFO  app — CORS origin: http://127.0.0.1:5500
2024-01-15 10:00:00  INFO  app — Max upload size: 10 MB
```

### Frontend

Open `frontend/index.html` using a local server. The simplest options:

**VS Code Live Server** — right-click `index.html` and select "Open with Live Server". The default port is 5500, which matches the default `CORS_ORIGIN`.

**Python built-in server:**
```bash
cd frontend
python -m http.server 5500
```

Then open `http://localhost:5500` in your browser.

### Production (Gunicorn)

```bash
cd backend
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## API Reference

All endpoints return JSON with a consistent envelope:

```json
// Success
{ "success": true, "data": { ... } }

// Error
{ "success": false, "error": "Human-readable message", "detail": "..." }
```

---

### POST /api/analyze

Full resume analysis pipeline. Accepts a multipart form upload.

**Request** — `Content-Type: multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| resume | file | Yes | PDF or DOCX, max 10 MB |
| job_description | string | Yes | Raw job description text |

**Response**

```json
{
  "success": true,
  "data": {
    "candidate_name": "Priya Sharma",
    "ats_score": 87,
    "matched_keywords": ["python", "flask", "postgresql", "docker", "aws"],
    "missing_keywords": ["kubernetes", "github actions"],
    "skill_gap_chart_data": {
      "labels": ["python", "flask", "kubernetes", ...],
      "matched": [1, 1, 0, ...],
      "missing": [0, 0, 1, ...]
    },
    "score_breakdown": {
      "cosine_similarity": 0.7823,
      "cosine_contribution": 46.9,
      "keyword_match_rate": 0.8333,
      "keyword_contribution": 20.8,
      "skill_bonus": 1.0,
      "bonus_contribution": 15.0,
      "jd_skills_found": 12,
      "resume_skills_found": 20
    },
    "cover_letter": "Dear Hiring Manager, ...",
    "career_roadmap": [
      "[Week 1-2] Learn Kubernetes basics — ...",
      "[Month 1] Set up GitHub Actions CI/CD pipeline — ..."
    ],
    "optimizer_suggestions": [
      "Add 'Kubernetes' and 'GitHub Actions' to your Skills section to match the JD keywords.",
      "Quantify the REST API bullet: replace 'Developed APIs' with 'Developed 12 REST APIs serving 2M+ requests/day'.",
      ...
    ]
  }
}
```

**Example with curl:**

```bash
curl -X POST http://localhost:5000/api/analyze \
  -F "resume=@/path/to/resume.pdf" \
  -F "job_description=We are hiring a Senior Python Backend Engineer..."
```

---

### POST /api/recruiter/bulk-analyze

Rank multiple resumes against a single job description.

**Request** — `Content-Type: multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| resumes[] | files | Yes | 1–50 PDF or DOCX files |
| job_description | string | Yes | Raw job description text |

**Response**

```json
{
  "success": true,
  "data": {
    "total": 3,
    "ranked": [
      {
        "rank": 1,
        "filename": "priya_sharma.pdf",
        "candidate_name": "Priya Sharma",
        "ats_score": 87,
        "matched_keywords": ["python", "flask", "aws"],
        "missing_keywords": ["kubernetes"]
      },
      ...
    ]
  }
}
```

**Example with curl:**

```bash
curl -X POST http://localhost:5000/api/recruiter/bulk-analyze \
  -F "resumes[]=@resume1.pdf" \
  -F "resumes[]=@resume2.pdf" \
  -F "resumes[]=@resume3.pdf" \
  -F "job_description=Senior Python Backend Engineer..."
```

---

### POST /api/ai/cover-letter

Regenerate a cover letter without re-uploading the resume.

**Request** — `Content-Type: application/json`

```json
{
  "candidate_name": "Priya Sharma",
  "skills": ["python", "flask", "aws"],
  "experience_years": "4 years",
  "education": "B.Tech Computer Science",
  "certifications": ["AWS Certified Developer"],
  "raw_text": "Full resume text...",
  "job_description": "Job description text..."
}
```

**Response**

```json
{ "success": true, "data": { "cover_letter": "Dear Hiring Manager, ..." } }
```

---

### POST /api/ai/roadmap

Regenerate a career roadmap.

**Request** — `Content-Type: application/json`

```json
{
  "skills": ["python", "flask"],
  "experience_years": "3 years",
  "missing_keywords": ["kubernetes", "github actions"],
  "job_description": "Job description text..."
}
```

**Response**

```json
{ "success": true, "data": { "career_roadmap": ["[Week 1-2] ...", ...] } }
```

---

### POST /api/ai/optimizer

Regenerate resume improvement suggestions.

**Request** — `Content-Type: application/json`

```json
{
  "raw_text": "Full resume text...",
  "ats_score": 65,
  "missing_keywords": ["kubernetes", "ci/cd"]
}
```

**Response**

```json
{ "success": true, "data": { "optimizer_suggestions": ["Add Kubernetes to...", ...] } }
```

---

### GET /api/health

Liveness check. Returns 200 if the Flask server is running.

```json
{ "status": "ok", "service": "smart-resume-analyzer" }
```

---

### GET /api/ai/health

Checks whether the Groq API is reachable with the configured key.

```json
{ "ok": true, "model": "llama3-8b-8192", "message": "Grok API is reachable." }
```

Returns HTTP 503 if the API is unreachable.

---

## Scoring Algorithm

The ATS score is an integer from 0 to 100 computed from three weighted signals:

```
ATS Score = (Cosine Similarity x 0.60)
          + (Keyword Match Rate  x 0.25)
          + (Skill Breadth Bonus x 0.15)
```

**Signal 1 — Cosine Similarity (60%)**
Both texts are preprocessed (lowercased, lemmatised, stopwords removed) then vectorised using scikit-learn's TF-IDF with unigrams and bigrams. Cosine similarity is computed between the two resulting sparse vectors. This signal captures overall semantic alignment beyond exact keyword matching.

**Signal 2 — Keyword Match Rate (25%)**
Skills are extracted from the job description using a curated dictionary of 200+ terms across eight categories (programming languages, web frameworks, frontend, databases, cloud/DevOps, ML/AI, tools/practices, soft skills). The rate is `matched_skills / total_jd_skills`. This rewards resumes that directly cover the role's stated requirements.

**Signal 3 — Skill Breadth Bonus (15%)**
The number of skills detected in the resume is divided by a cap of 20, then clamped to 1.0. This rewards well-rounded candidates and prevents penalising resumes that happen to use different terminology from the JD while still having a broad skill set.

The three normalised signals are summed, multiplied by 100, and rounded to the nearest integer.

---

## Module Reference

### core/parser/pdf_parser.py

`extract_text_from_pdf(file_source)` — Accepts a file path, raw bytes, or file-like object. Tries pdfplumber first for better multi-column layout handling, falls back to PyPDF2. Returns a cleaned plain-text string.

### core/parser/docx_parser.py

`extract_text_from_docx(file_source)` — Extracts text from paragraphs and tables using python-docx. Tables are common in resume templates (skills grids, two-column layouts) and are included so the NLP pipeline does not miss them.

### core/nlp/preprocessor.py

`clean_text(text)` — Lowercases and normalises text, preserving tech tokens like `C++`, `.NET`, `ci/cd` before stripping punctuation.

`tokenize_and_lemmatize(text)` — Full pipeline: clean → split → remove stopwords → lemmatise with WordNetLemmatizer.

`preprocess_for_tfidf(text)` — Returns a single space-joined string of lemmatised tokens, ready for TF-IDF vectorisation.

### core/nlp/keyword_extractor.py

`extract_skills(text)` — Matches text against a 200+ term skill dictionary sorted by word count descending (so "machine learning" matches before "learning"). Returns a sorted, deduplicated list.

`find_missing_skills(resume_skills, jd_skills)` — Set difference: JD skills not present in the resume.

`get_skill_categories(skills)` — Groups a flat skill list back into category buckets for UI display.

### core/nlp/entity_extractor.py

`extract_entities(raw_text)` — Top-level function. Returns a `ParsedResume` dataclass with: name (spaCy NER, then regex fallback), email, phone, skills, education, experience years, work history, certifications.

### core/scoring/tfidf_scorer.py

`get_tfidf_vectors(text1, text2)` — Fits a fresh TF-IDF vectorizer on both texts (vocabulary derived from the pair, not a global corpus) and returns two sparse matrices. Configured with unigrams + bigrams, max 5000 features, sublinear TF weighting.

### core/scoring/cosine_similarity.py

`compute_cosine_similarity(vec1, vec2)` — Thin wrapper around sklearn's cosine_similarity. Returns a float in [0.0, 1.0], clamped against floating-point edge cases.

### core/scoring/ats_scorer.py

`compute_ats_score(parsed_resume, job_description)` — Main scoring function. Returns a dict with `ats_score`, `matched_keywords`, `missing_keywords`, `skill_gap_chart_data`, and `score_breakdown`.

`compute_bulk_score(parsed_resume, job_description)` — Lightweight version for recruiter ranking. Omits chart data and score breakdown to reduce per-resume overhead.

### core/ai/grok_client.py

`call_gemini(prompt, max_tokens, temperature, fallback_message)` — Sends a prompt to the Groq REST API (`POST /openai/v1/responses`). The function is named `call_gemini` for backwards compatibility with other modules. Uses `GROK_API_KEY` from the environment. Includes an SSL/SNI fallback for restricted network environments. Never raises — returns `fallback_message` or an error string on failure.

`check_gemini_health()` — Sends a minimal test prompt and returns `{"ok": bool, "model": str, "message": str}`.

### core/ai/cover_letter_gen.py

`generate_cover_letter(parsed_resume, job_description)` — Builds a structured prompt with the candidate's name, skills, experience, education, and certifications then calls `call_gemini()`. Returns a 250–350 word professional letter.

`generate_cover_letter_brief(parsed_resume, job_description)` — Shorter 120–150 word version for bulk operations.

### core/ai/roadmap_gen.py

`generate_roadmap_text(parsed_resume, job_description, missing_skills)` — Returns a list of 6–8 numbered roadmap steps as plain strings. Steps include timeframes, specific actions, and free learning resources.

`generate_roadmap(parsed_resume, job_description, missing_skills)` — Returns a structured dict `{steps, total_timeline, priority_skills}` intended for richer UI rendering in future versions.

### core/ai/resume_optimizer.py

`generate_optimizer_suggestions(parsed_resume, ats_score, missing_keywords)` — Returns a list of 5 specific, actionable resume improvement suggestions. The ATS score is injected into the prompt so the model calibrates severity. Missing keywords are injected so suggestions include exact keyword recommendations.

---

## Testing

### Run all tests

```bash
cd backend
pytest tests/ -v
```

### Run with coverage report

```bash
pytest tests/ --cov=. --cov-report=term-missing
```

### Run the full integration test

The integration test simulates the complete analysis pipeline without making HTTP requests and requires a valid `GROK_API_KEY`:

```bash
cd backend
python tests/test_integration.py
```

Expected output:

```
============================================================
INTEGRATION TEST — Full Pipeline
============================================================

[1/5] Extracting entities...
  Name: Priya Sharma | Email: priya.sharma@email.com
  Skills (8): ['aws', 'docker', 'flask', ...]
  Experience: 3 years

[2/5] Computing ATS score...
  ATS Score: 74/100
  Matched: ['aws', 'docker', 'flask', 'postgresql', 'python', 'redis']
  Missing: ['github actions', 'kubernetes']

[3/5] Generating cover letter...
  Length: 1842 chars | Preview: Dear Hiring Manager...

[4/5] Generating career roadmap...
  Steps: 7
    - [Week 1-2] Learn Kubernetes basics — ...
    - [Month 1] Set up a GitHub Actions CI/CD pipeline — ...

[5/5] Generating optimizer suggestions...
  Suggestions: 5
    - Add 'Kubernetes' to your Skills section ...

============================================================
All 10 modules working correctly
============================================================
```

### Run only unit tests (no API calls)

```bash
pytest tests/ -v -k "not ai and not cover_letter and not roadmap and not optimizer and not grok"
```

### Test individual modules

```bash
pytest tests/test_parser.py -v
pytest tests/test_scorer.py -v
pytest tests/test_keyword_extractor.py -v
```

---

## Team & Responsibilities

| Member | Role | Modules |
|---|---|---|
| Khushi (Team Lead) | NLP, Scoring, AI | `core/nlp/`, `core/scoring/`, `core/ai/` |
| Nabhanya | Frontend | `frontend/` (all HTML, CSS, JS) |
| Nanditha | Parsing, Routes | `core/parser/`, `api/routes/`, `api/middleware/` |
| Namrata | Setup, Config | `app.py`, `config.py`, `models/`, `utils/`, `requirements.txt` |

---

## Troubleshooting

**`GROK_API_KEY not configured` error**
The backend cannot find your API key. Ensure your `.env` file exists at the project root or inside `backend/`, and that the variable is named `GROK_API_KEY` exactly.

**`spaCy model 'en_core_web_sm' not found`**
Run `python -m spacy download en_core_web_sm`. Name extraction will fall back to regex without it, but other features are unaffected.

**CORS errors in the browser**
The `CORS_ORIGIN` value in your `.env` must exactly match the origin shown in your browser's address bar, including the protocol and port. For VS Code Live Server this is typically `http://127.0.0.1:5500`.

**`No text could be extracted from the resume`**
The uploaded PDF is likely scanned (image-only). The parser requires text-based PDFs. For scanned documents, add OCR pre-processing using pytesseract before passing to the parser.

**Empty or malformed AI output**
The Groq API occasionally returns unexpected formatting. Each AI module includes a parser that handles common variations and falls back to returning raw lines if parsing fails. If the output is consistently empty, check the API key with `GET /api/ai/health`.

**`413 Request Entity Too Large`**
The uploaded file exceeds the `MAX_FILE_SIZE_MB` limit (default 10 MB). Increase the value in `.env` or compress the PDF.

**Port 5000 already in use**
On macOS, AirPlay Receiver uses port 5000 by default. Disable it in System Preferences > Sharing, or change the Flask port: `python app.py --port 5001` and update `apiClient.js` accordingly.