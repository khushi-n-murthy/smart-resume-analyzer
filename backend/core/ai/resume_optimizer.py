# backend/core/ai/resume_optimizer.py
"""
AI-powered resume optimization suggestion generator.

Analyses a candidate's resume text and ATS score, then produces a list of
specific, actionable improvement suggestions via Gemini.

Two public functions:
  generate_optimizer_suggestions()       → list of 5 suggestion strings (main flow)
  generate_optimizer_suggestions_brief() → shorter 3-item list (quick preview)

Design decisions:
  - Prompt is structured to extract SPECIFIC suggestions (not generic advice).
  - ATS score is passed in so Gemini can calibrate severity of feedback.
  - Missing keywords are optionally injected so suggestions include keyword
    recommendations tailored to the actual JD gap.
  - Returns a plain list[str] to match the API contract in Section 5.
  - Never raises — returns a safe fallback list on any API error.
"""

import logging
import re
from core.ai.grok_client import call_gemini

logger = logging.getLogger(__name__)


# ─── Prompt Templates ─────────────────────────────────────────────────────────

_OPTIMIZER_PROMPT = """
You are an expert resume coach and ATS optimization specialist with deep knowledge
of how Applicant Tracking Systems rank resumes and what recruiters look for.

RESUME (first 1500 characters):
{resume_text}

CURRENT ATS SCORE: {ats_score}/100
MISSING KEYWORDS (skills in the job description not found in the resume):
{missing_keywords}

TASK:
Provide exactly 5 specific, actionable resume improvement suggestions.

Focus areas (in priority order):
  1. Missing keyword integration — how to naturally add the missing skills/keywords
  2. Quantified achievements — identify vague bullet points and suggest how to add numbers
  3. Action verb strength — flag weak verbs (e.g. "helped", "worked on") and replace them
  4. ATS formatting fixes — remove tables, graphics, headers/footers that confuse parsers
  5. Summary/profile section — improve or add a skills summary targeting the role

RULES:
- Each suggestion must be ONE specific, actionable sentence.
- Reference actual content from the resume where possible (not generic advice).
- Do NOT say things like "Consider adding..." — be direct: "Add X to Y section."
- Suggestions must be numbered 1–5.
- Output ONLY the numbered list. No intro, no summary, no extra text.

Generate the 5 suggestions now:
""".strip()


_OPTIMIZER_BRIEF_PROMPT = """
You are a resume coach. Review this resume (ATS score: {ats_score}/100) and give
exactly 3 quick, specific improvement tips.

RESUME (first 800 chars): {resume_text}
MISSING KEYWORDS: {missing_keywords}

Rules: Each tip is ONE sentence. Numbered 1–3. No intro or summary.
""".strip()


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _parse_suggestion_list(raw_text: str, max_items: int = 5) -> list:
    """
    Parse Gemini's numbered-list output into a clean Python list of strings.
    Tolerates minor formatting variations (dots vs parentheses, extra spaces).
    """
    lines = raw_text.strip().split("\n")
    suggestions = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Match lines starting with "1.", "1)", "1 -", etc.
        if re.match(r"^\d+[.):\-\s]\s*", line):
            text = re.sub(r"^\d+[.):\-\s]\s*", "", line).strip()
            if text:
                suggestions.append(text)
        elif suggestions:
            # Wrapped continuation of the previous suggestion
            suggestions[-1] = suggestions[-1] + " " + line

    # Fallback: if parsing found nothing, return non-empty lines directly
    if not suggestions:
        suggestions = [l.strip() for l in lines if l.strip()]

    return suggestions[:max_items]


def _format_missing_keywords(missing: list) -> str:
    """Format missing keywords list for prompt injection."""
    if not missing:
        return "None identified — focus on formatting and achievement quantification."
    return ", ".join(missing[:15])  # cap at 15 to stay within token budget


# ─── Public API ───────────────────────────────────────────────────────────────

def generate_optimizer_suggestions(
    parsed_resume,
    ats_score: int,
    missing_keywords: list | None = None,
) -> list:
    """
    Generate 5 specific, actionable resume improvement suggestions.

    This is the primary function called by the /api/analyze endpoint.
    Output is included in the AnalysisResult under 'optimizer_suggestions'.

    Args:
        parsed_resume:    ParsedResume dataclass from entity_extractor.
        ats_score:        Integer ATS score (0–100) from compute_ats_score().
        missing_keywords: Optional list of JD skills absent from the resume
                          (from compute_ats_score() → 'missing_keywords').
                          If None, suggestions focus on formatting/writing quality.

    Returns:
        List of exactly 5 suggestion strings.
        Returns a safe fallback list on any API error.
    """
    resume_text = getattr(parsed_resume, "raw_text", "") or ""
    if not resume_text.strip():
        logger.warning("generate_optimizer_suggestions() called with empty resume text.")
        return [
            "No resume text found — please ensure the file was parsed correctly.",
        ]

    resume_excerpt = resume_text[:1500].strip()
    missing_str = _format_missing_keywords(missing_keywords or [])

    prompt = _OPTIMIZER_PROMPT.format(
        resume_text=resume_excerpt,
        ats_score=ats_score,
        missing_keywords=missing_str,
    )

    logger.info(f"Generating optimizer suggestions for ATS score: {ats_score}/100")

    raw = call_gemini(
        prompt=prompt,
        max_tokens=500,
        temperature=0.6,   # lower temp for more reliable, structured output
        fallback_message=None,
    )

    # Detect API-level error strings returned by call_gemini
    if raw.startswith("AI ") or raw.startswith("Unable") or "failed" in raw.lower():
        logger.error(f"Optimizer suggestion generation failed: {raw}")
        return [
            "Unable to generate suggestions at this time.",
            "Please verify your Grok API key and try again.",
        ]

    suggestions = _parse_suggestion_list(raw, max_items=5)

    if not suggestions:
        logger.warning("Optimizer parser returned no suggestions — returning raw lines.")
        return [line for line in raw.split("\n") if line.strip()][:5]

    return suggestions


def generate_optimizer_suggestions_brief(
    parsed_resume,
    ats_score: int,
    missing_keywords: list | None = None,
) -> list:
    """
    Generate a shorter 3-item suggestion list for quick previews or bulk operations.

    Args:
        parsed_resume:    ParsedResume dataclass.
        ats_score:        Integer ATS score (0–100).
        missing_keywords: Optional list of missing JD skills.

    Returns:
        List of 3 suggestion strings.
    """
    resume_text = getattr(parsed_resume, "raw_text", "") or ""
    resume_excerpt = resume_text[:800].strip()
    missing_str = _format_missing_keywords(missing_keywords or [])

    prompt = _OPTIMIZER_BRIEF_PROMPT.format(
        resume_text=resume_excerpt or "Not provided",
        ats_score=ats_score,
        missing_keywords=missing_str,
    )

    logger.info("Generating brief optimizer suggestions.")

    raw = call_gemini(
        prompt=prompt,
        max_tokens=250,
        temperature=0.6,
        fallback_message="Unable to generate suggestions at this time.",
    )

    suggestions = _parse_suggestion_list(raw, max_items=3)
    return suggestions if suggestions else [raw]