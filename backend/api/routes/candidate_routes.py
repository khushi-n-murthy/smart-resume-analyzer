import logging
from flask import Blueprint, request, jsonify

from config import Config
from utils.file_validator import validate_uploaded_file
from utils.response_formatter import success_response, error_response
from core.parser.pdf_parser import extract_text_from_pdf
from core.parser.docx_parser import extract_text_from_docx
from core.nlp.entity_extractor import extract_entities
from core.scoring.ats_scorer import compute_ats_score
from core.ai.cover_letter_gen import generate_cover_letter
from core.ai.roadmap_gen import generate_roadmap_text
from core.ai.resume_optimizer import generate_optimizer_suggestions

logger = logging.getLogger(__name__)

candidate_bp = Blueprint("candidate", __name__, url_prefix="/api")


# POST /api/analyze 

@candidate_bp.route("/analyze", methods=["POST"])
def analyze_resume():
    """
    Full resume analysis pipeline.

    Form fields:
        resume       (file)   — PDF or DOCX file
        job_description (str) — Raw JD text (required)

    Returns JSON:
        {
          "success": true,
          "data": {
            "candidate_name":       str,
            "ats_score":            int (0-100),
            "matched_keywords":     list[str],
            "missing_keywords":     list[str],
            "skill_gap_chart_data": { labels, matched, missing },
            "score_breakdown":      dict,
            "cover_letter":         str,
            "career_roadmap":       list[str],
            "optimizer_suggestions": list[str]
          }
        }
    """
    # 1. Validate file upload 
    if "resume" not in request.files:
        return error_response("No resume file uploaded.", status=400)

    file = request.files["resume"]
    job_description = request.form.get("job_description", "").strip()

    if not job_description:
        return error_response("job_description field is required.", status=400)

    validation_error = validate_uploaded_file(file, Config.ALLOWED_EXTENSIONS, Config.MAX_FILE_SIZE_MB)
    if validation_error:
        return error_response(validation_error, status=400)

    # 2. Parse resume text 
    filename = file.filename.lower()
    try:
        if filename.endswith(".pdf"):
            raw_text = extract_text_from_pdf(file)
        else:
            raw_text = extract_text_from_docx(file)
    except Exception as e:
        logger.error(f"File parsing error: {e}")
        return error_response("Failed to parse the uploaded resume file.", status=422)

    if not raw_text or not raw_text.strip():
        return error_response(
            "No text could be extracted from the resume. "
            "Ensure the file is not scanned/image-only.",
            status=422,
        )

    # 3. Entity extraction 
    try:
        parsed_resume = extract_entities(raw_text)
    except Exception as e:
        logger.error(f"Entity extraction error: {e}")
        return error_response("Resume analysis failed during entity extraction.", status=500)

    # 4. ATS scoring 
    try:
        ats_result = compute_ats_score(parsed_resume, job_description)
    except Exception as e:
        logger.error(f"ATS scoring error: {e}")
        return error_response("ATS scoring failed.", status=500)

    missing_keywords = ats_result.get("missing_keywords", [])

    # 5. AI generation (cover letter, roadmap, optimizer) 
    try:
        cover_letter = generate_cover_letter(parsed_resume, job_description)
    except Exception as e:
        logger.warning(f"Cover letter generation failed: {e}")
        cover_letter = "Cover letter generation unavailable."

    try:
        roadmap = generate_roadmap_text(parsed_resume, job_description, missing_keywords)
    except Exception as e:
        logger.warning(f"Roadmap generation failed: {e}")
        roadmap = []

    try:
        suggestions = generate_optimizer_suggestions(
            parsed_resume, ats_result["ats_score"], missing_keywords
        )
    except Exception as e:
        logger.warning(f"Optimizer suggestions failed: {e}")
        suggestions = []

    # 6. Build and return response 
    data = {
        "candidate_name":        parsed_resume.name or "Unknown",
        "ats_score":             ats_result["ats_score"],
        "matched_keywords":      ats_result["matched_keywords"],
        "missing_keywords":      missing_keywords,
        "skill_gap_chart_data":  ats_result["skill_gap_chart_data"],
        "score_breakdown":       ats_result["score_breakdown"],
        "cover_letter":          cover_letter,
        "career_roadmap":        roadmap,
        "optimizer_suggestions": suggestions,
    }

    logger.info(
        f"Analysis complete for '{parsed_resume.name}' — "
        f"ATS: {ats_result['ats_score']}/100"
    )
    return success_response(data)


# GET /api/health 

@candidate_bp.route("/health", methods=["GET"])
def health_check():
    """Liveness probe — returns 200 if the server is up."""
    return jsonify({"status": "ok", "service": "smart-resume-analyzer"}), 200