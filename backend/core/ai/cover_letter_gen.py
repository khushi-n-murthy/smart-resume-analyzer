# backend/core/ai/cover_letter_gen.py
"""
AI-powered cover letter generator.

Builds a structured prompt from parsed resume data + job description,
calls Gemini via gemini_client.call_gemini(), and returns a polished,
ready-to-send cover letter string.

Design decisions:
  - The prompt includes candidate name, skills, experience, and education
    so the letter is personalised — not generic.
  - Missing fields (e.g. no name extracted) are handled gracefully with
    sensible defaults rather than leaving blank placeholders.
  - generate_cover_letter()      → full, detailed letter  (candidate flow)
  - generate_cover_letter_brief() → shorter version        (quick preview / bulk)
"""

import logging
from core.ai.grok_client import call_gemini

logger = logging.getLogger(__name__)

# ─── Prompt Templates ─────────────────────────────────────────────────────────

_COVER_LETTER_PROMPT = """
You are a professional career coach and expert cover letter writer.
Write a compelling, personalised cover letter for the candidate described below.

CANDIDATE PROFILE:
- Name:            {name}
- Skills:          {skills}
- Experience:      {experience}
- Education:       {education}
- Certifications:  {certifications}

JOB DESCRIPTION:
{job_description}

INSTRUCTIONS:
1. Open with a strong, attention-grabbing paragraph that names the role and shows
   genuine enthusiasm — avoid generic openers like "I am writing to apply for...".
2. In the second paragraph, highlight 2–3 of the candidate's most relevant skills
   or achievements that directly match the job description requirements.
3. In the third paragraph, briefly mention their educational background and any
   certifications if relevant.
4. Close with a confident call-to-action inviting the recruiter to schedule an
   interview, and sign off professionally.
5. Keep the total length to 3–4 short paragraphs (≈ 250–350 words).
6. Use professional but warm language. No bullet points — flowing prose only.
7. Do NOT invent facts not present in the candidate profile.
8. Address the letter to "Hiring Manager" if no specific name is available.
9. Output only the letter text — no explanations or metadata.

Write the cover letter now:
""".strip()


_BRIEF_COVER_LETTER_PROMPT = """
You are a professional career coach.
Write a SHORT cover letter (2 paragraphs, ≈ 120–150 words) for this candidate.

CANDIDATE: {name} | Skills: {skills} | Experience: {experience}

JOB DESCRIPTION (summary):
{job_description}

Rules: Professional tone, no bullet points, no invented facts.
Output only the letter text.
""".strip()


# ─── Helper ───────────────────────────────────────────────────────────────────

def _format_list(items: list, limit: int = 10) -> str:
    """Convert a list to a comma-separated string, capped at `limit` items."""
    if not items:
        return "Not specified"
    return ", ".join(items[:limit])


def _safe_field(value, default: str = "Not specified") -> str:
    """Return value if truthy, otherwise the default string."""
    return str(value).strip() if value else default


# ─── Public API ───────────────────────────────────────────────────────────────

def generate_cover_letter(parsed_resume, job_description: str) -> str:
    """
    Generate a full, personalised cover letter.

    Args:
        parsed_resume:   ParsedResume dataclass from entity_extractor.
        job_description: Raw job description text.

    Returns:
        Cover letter as a plain-text string.
        Returns a safe fallback string on API failure.
    """
    if not job_description or not job_description.strip():
        logger.warning("generate_cover_letter() called with empty job description.")
        return "Unable to generate cover letter: job description is required."

    name         = _safe_field(parsed_resume.name, "the candidate")
    skills       = _format_list(getattr(parsed_resume, "skills", []))
    experience   = _safe_field(getattr(parsed_resume, "experience_years", None))
    education    = _safe_field(getattr(parsed_resume, "education", None))
    certs        = _format_list(getattr(parsed_resume, "certifications", []))

    # Truncate JD to 1500 chars to stay within token budget
    jd_excerpt = job_description[:1500].strip()

    prompt = _COVER_LETTER_PROMPT.format(
        name=name,
        skills=skills,
        experience=experience,
        education=education,
        certifications=certs,
        job_description=jd_excerpt,
    )

    logger.info(f"Generating cover letter for: {name}")

    result = call_gemini(
        prompt=prompt,
        max_tokens=600,
        temperature=0.75,
        fallback_message=(
            "Unable to generate cover letter at this time. "
            "Please check your API key configuration and try again."
        ),
    )

    return result


def generate_cover_letter_brief(parsed_resume, job_description: str) -> str:
    """
    Generate a short cover letter — for quick previews or bulk operations.

    Args:
        parsed_resume:   ParsedResume dataclass.
        job_description: Raw JD text (first 800 chars used).

    Returns:
        Short cover letter string (≈ 120–150 words).
    """
    name       = _safe_field(parsed_resume.name, "the candidate")
    skills     = _format_list(getattr(parsed_resume, "skills", []), limit=6)
    experience = _safe_field(getattr(parsed_resume, "experience_years", None))
    jd_excerpt = job_description[:800].strip() if job_description else ""

    prompt = _BRIEF_COVER_LETTER_PROMPT.format(
        name=name,
        skills=skills,
        experience=experience,
        job_description=jd_excerpt or "Not provided",
    )

    logger.info(f"Generating brief cover letter for: {name}")

    return call_gemini(
        prompt=prompt,
        max_tokens=250,
        temperature=0.7,
        fallback_message="Unable to generate brief cover letter at this time.",
    )