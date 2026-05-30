import logging
from flask import Blueprint, request, jsonify

from utils.response_formatter import success_response, error_response
from models.resume import ParsedResume
from core.ai.cover_letter_gen import generate_cover_letter
from core.ai.roadmap_gen import generate_roadmap_text
from core.ai.resume_optimizer import generate_optimizer_suggestions
from core.ai.grok_client import check_gemini_health

logger = logging.getLogger(__name__)

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


def _build_parsed_resume(data: dict) -> ParsedResume:
    
    return ParsedResume(
        raw_text=data.get("raw_text", ""),
        name=data.get("candidate_name") or data.get("name"),
        email=data.get("email"),
        phone=data.get("phone"),
        skills=data.get("skills", []),
        experience_years=data.get("experience_years"),
        education=data.get("education"),
        work_history=data.get("work_history", []),
        certifications=data.get("certifications", []),
    )


# POST /api/ai/cover-letter 

@ai_bp.route("/cover-letter", methods=["POST"])
def regenerate_cover_letter():
    """
    Regenerate a cover letter from resume data + job description.

    JSON body:
        {
          "candidate_name": str,
          "skills": [...],
          "experience_years": str,
          "education": str,
          "certifications": [...],
          "raw_text": str,          # optional but improves quality
          "job_description": str    # required
        }
    """
    body = request.get_json(silent=True) or {}
    job_description = body.get("job_description", "").strip()

    if not job_description:
        return error_response("job_description is required.", status=400)

    parsed = _build_parsed_resume(body)
    letter = generate_cover_letter(parsed, job_description)
    return success_response({"cover_letter": letter})


# POST /api/ai/roadmap

@ai_bp.route("/roadmap", methods=["POST"])
def regenerate_roadmap():
    """
    Regenerate a career roadmap.

    JSON body:
        {
          "skills": [...],
          "experience_years": str,
          "education": str,
          "missing_keywords": [...],  # optional
          "job_description": str      # required
        }
    """
    body = request.get_json(silent=True) or {}
    job_description = body.get("job_description", "").strip()

    if not job_description:
        return error_response("job_description is required.", status=400)

    parsed = _build_parsed_resume(body)
    missing = body.get("missing_keywords", [])
    roadmap = generate_roadmap_text(parsed, job_description, missing)
    return success_response({"career_roadmap": roadmap})


#  POST /api/ai/optimizer 

@ai_bp.route("/optimizer", methods=["POST"])
def regenerate_optimizer():
    """
    Regenerate resume optimizer suggestions.

    JSON body:
        {
          "raw_text": str,             # required 
          "ats_score": int,            # required
          "missing_keywords": [...]    # optional
        }
    """
    body = request.get_json(silent=True) or {}
    raw_text = body.get("raw_text", "").strip()
    ats_score = body.get("ats_score")
    missing = body.get("missing_keywords", [])

    if not raw_text:
        return error_response("raw_text (resume text) is required.", status=400)
    if ats_score is None:
        return error_response("ats_score is required.", status=400)

    parsed = ParsedResume(raw_text=raw_text)
    suggestions = generate_optimizer_suggestions(parsed, int(ats_score), missing)
    return success_response({"optimizer_suggestions": suggestions})


# ─── GET /api/ai/health ───────────────────────────────────────────────────────

@ai_bp.route("/health", methods=["GET"])
def ai_health():
    """Check whether the Groq API is reachable."""
    result = check_gemini_health()
    status_code = 200 if result.get("ok") else 503
    return jsonify(result), status_code