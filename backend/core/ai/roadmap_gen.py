# backend/core/ai/roadmap_gen.py
"""
AI-powered career roadmap generator.

Takes a parsed resume + job description and produces a prioritised,
actionable learning roadmap that bridges the candidate's current skill
set to the role's requirements.

Two public functions:
  generate_roadmap()      → structured dict  { steps, timeline, resources }
  generate_roadmap_text() → plain-text list  (used in the main API response)

The structured version is richer and intended for future UI expansion;
the text version is what the current frontend and API contract expect.
"""

import logging
import json
import re
from core.ai.grok_client import call_gemini

logger = logging.getLogger(__name__)


# ─── Prompt Templates ─────────────────────────────────────────────────────────

_ROADMAP_TEXT_PROMPT = """
You are a senior software engineering career coach with deep knowledge of
tech hiring, skill development, and learning resources.

CANDIDATE PROFILE:
- Current Skills:  {current_skills}
- Experience:      {experience}
- Education:       {education}

MISSING SKILLS (required by the job, absent from resume):
{missing_skills}

JOB DESCRIPTION EXCERPT:
{job_description}

TASK:
Create a practical, prioritised career development roadmap for this candidate
to close their skill gaps and become a strong match for the role above.

OUTPUT FORMAT — return EXACTLY a numbered list, one item per line, like this:
1. [Timeframe] Action — brief explanation and one free resource (URL or name)
2. [Timeframe] Action — ...

Rules:
- Exactly 6–8 numbered steps. No more, no less.
- Each step starts with a timeframe in brackets: [Week 1–2], [Month 1], etc.
- Be specific: name exact technologies, courses, or projects.
- Prioritise missing skills that appear most prominently in the JD.
- Include at least one project-building step and one portfolio/visibility step.
- Keep each line under 120 characters.
- Output ONLY the numbered list. No intro, no summary, no extra text.

Generate the roadmap now:
""".strip()


_ROADMAP_STRUCTURED_PROMPT = """
You are a senior software engineering career coach.

CANDIDATE:
- Current Skills: {current_skills}
- Experience:     {experience}
- Missing Skills: {missing_skills}

TARGET ROLE JD (excerpt):
{job_description}

Return a JSON object with this exact structure (no markdown, no code fences):
{{
  "steps": [
    {{
      "order": 1,
      "timeframe": "Week 1–2",
      "action": "Short action title",
      "detail": "One sentence explanation",
      "resource": "Free course or tool name and URL"
    }}
  ],
  "total_timeline": "X months",
  "priority_skills": ["skill1", "skill2", "skill3"]
}}

Include exactly 6 steps. Output only valid JSON.
""".strip()


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _format_skills(skills: list, limit: int = 15) -> str:
    if not skills:
        return "Not specified"
    return ", ".join(skills[:limit])


def _parse_roadmap_list(raw_text: str) -> list:
    """
    Parse Gemini's numbered-list output into a clean Python list of strings.
    Handles minor formatting variations (extra blank lines, leading spaces).
    """
    lines = raw_text.strip().split("\n")
    steps = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Accept lines starting with "1.", "1)", or just a number
        if re.match(r"^\d+[.)]\s+", line):
            # Remove the number prefix and keep the rest
            step = re.sub(r"^\d+[.)]\s+", "", line).strip()
            if step:
                steps.append(step)
        elif steps:
            # Continuation of previous step (wrapped line) — append to last
            steps[-1] = steps[-1] + " " + line

    # Fallback: if parsing failed, return non-empty lines as-is
    if not steps:
        steps = [l.strip() for l in lines if l.strip()]

    return steps[:8]  # cap at 8


def _parse_roadmap_json(raw_text: str) -> dict:
    """
    Parse Gemini's JSON output. Strips markdown fences if present.
    Returns empty structure on failure.
    """
    # Strip ```json ... ``` fences
    clean = re.sub(r"```(?:json)?", "", raw_text).strip().rstrip("`").strip()
    try:
        return json.loads(clean)
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse roadmap JSON: {e}. Raw: {clean[:200]}")
        return {"steps": [], "total_timeline": "Unknown", "priority_skills": []}


# ─── Public API ───────────────────────────────────────────────────────────────

def generate_roadmap_text(
    parsed_resume,
    job_description: str,
    missing_skills: list | None = None,
) -> list:
    """
    Generate a career roadmap as a plain list of strings.
    This is what the /api/analyze endpoint returns under 'career_roadmap'.

    Args:
        parsed_resume:   ParsedResume dataclass from entity_extractor.
        job_description: Raw JD text.
        missing_skills:  Optional pre-computed missing skills list (from ATS scorer).
                         If None, falls back to an empty list.

    Returns:
        List of 6–8 roadmap step strings.
        Returns a safe fallback list on API failure.
    """
    current_skills = _format_skills(getattr(parsed_resume, "skills", []))
    experience     = getattr(parsed_resume, "experience_years", None) or "Not specified"
    education      = getattr(parsed_resume, "education", None) or "Not specified"
    missing        = missing_skills or []
    missing_str    = _format_skills(missing) if missing else "No specific gaps identified"
    jd_excerpt     = (job_description or "")[:1200].strip()

    if not jd_excerpt:
        logger.warning("generate_roadmap_text() called with empty job description.")
        return ["Unable to generate roadmap: job description is required."]

    prompt = _ROADMAP_TEXT_PROMPT.format(
        current_skills=current_skills,
        experience=experience,
        education=education,
        missing_skills=missing_str,
        job_description=jd_excerpt,
    )

    logger.info("Generating career roadmap (text format).")

    raw = call_gemini(
        prompt=prompt,
        max_tokens=700,
        temperature=0.65,
        fallback_message=None,
    )

    # Detect API-level errors (call_gemini returns error strings, not raises)
    if raw.startswith("AI ") or raw.startswith("Unable"):
        logger.error(f"Roadmap generation failed: {raw}")
        return [
            "Unable to generate roadmap at this time.",
            "Please verify your Grok API key and try again.",
        ]

    steps = _parse_roadmap_list(raw)
    if not steps:
        logger.warning("Roadmap parser returned no steps. Returning raw lines.")
        return [line for line in raw.split("\n") if line.strip()][:8]

    return steps


def generate_roadmap(
    parsed_resume,
    job_description: str,
    missing_skills: list | None = None,
) -> dict:
    """
    Generate a structured roadmap as a dict — richer format for future UI use.

    Args:
        parsed_resume:   ParsedResume dataclass.
        job_description: Raw JD text.
        missing_skills:  Optional pre-computed missing skills list.

    Returns:
        Dict with keys: steps (list of dicts), total_timeline (str),
        priority_skills (list[str]).
        Returns empty structure on failure.
    """
    current_skills = _format_skills(getattr(parsed_resume, "skills", []))
    experience     = getattr(parsed_resume, "experience_years", None) or "Not specified"
    missing        = missing_skills or []
    missing_str    = _format_skills(missing) if missing else "No specific gaps identified"
    jd_excerpt     = (job_description or "")[:1000].strip()

    prompt = _ROADMAP_STRUCTURED_PROMPT.format(
        current_skills=current_skills,
        experience=experience,
        missing_skills=missing_str,
        job_description=jd_excerpt or "Not provided",
    )

    logger.info("Generating career roadmap (structured JSON format).")

    raw = call_gemini(
        prompt=prompt,
        max_tokens=800,
        temperature=0.5,   # lower temp for more reliable JSON output
        fallback_message='{"steps": [], "total_timeline": "Unknown", "priority_skills": []}',
    )

    return _parse_roadmap_json(raw)