import logging
from flask import Blueprint, request

from config import Config
from utils.file_validator import validate_uploaded_file
from utils.response_formatter import success_response, error_response
from core.parser.pdf_parser import extract_text_from_pdf
from core.parser.docx_parser import extract_text_from_docx
from core.nlp.entity_extractor import extract_entities
from core.scoring.ats_scorer import compute_bulk_score

logger = logging.getLogger(__name__)

recruiter_bp = Blueprint("recruiter", __name__, url_prefix="/api/recruiter")

# Maximum number of resumes accepted in a single bulk request
MAX_BULK_FILES = 50


# POST /api/recruiter/bulk-analyze 

@recruiter_bp.route("/bulk-analyze", methods=["POST"])
def bulk_analyze():
    """
    Rank multiple resumes against a single job description.

    Form fields:
        resumes[]        (files)  — 1–20 PDF or DOCX files
        job_description  (str)    — Raw JD text (required)

    Returns JSON:
        {
          "success": true,
          "data": {
            "total":            int,
            "total_processed":  int,
            "ranked":           [
              {
                "rank":             int,
                "filename":         str,
                "candidate_name":   str,
                "ats_score":        int,
                "matched_keywords": list[str],
                "missing_keywords": list[str]
              },
              ...
            ],
            "ranked_candidates": [ ... ],
            "chart_data": {
              "labels": [str],
              "scores": [int]
            }
          }
        }
    """
    files = request.files.getlist("resumes[]")
    job_description = request.form.get("job_description", "").strip()

    if not files:
        return error_response("No resume files uploaded. Use field name 'resumes[]'.", status=400)

    if not job_description:
        return error_response("job_description field is required.", status=400)

    if len(files) > MAX_BULK_FILES:
        return error_response(
            f"Maximum {MAX_BULK_FILES} resumes per request. Received {len(files)}.",
            status=400,
        )

    results = []

    for file in files:
        filename = file.filename or "unknown"

        # Validate each file individually — skip invalid ones with a warning entry
        validation_error = validate_uploaded_file(
            file, Config.ALLOWED_EXTENSIONS, Config.MAX_FILE_SIZE_MB
        )
        if validation_error:
            logger.warning(f"Skipping '{filename}': {validation_error}")
            results.append({
                "filename":         filename,
                "candidate_name":   "Invalid file",
                "ats_score":        0,
                "matched_keywords": [],
                "missing_keywords": [],
                "error":            validation_error,
            })
            continue

        # Parse text
        try:
            if filename.lower().endswith(".pdf"):
                raw_text = extract_text_from_pdf(file)
            else:
                raw_text = extract_text_from_docx(file)
        except Exception as e:
            logger.warning(f"Parse error for '{filename}': {e}")
            results.append({
                "filename":         filename,
                "candidate_name":   "Parse error",
                "ats_score":        0,
                "matched_keywords": [],
                "missing_keywords": [],
                "error":            "Failed to parse file.",
            })
            continue

        if not raw_text or not raw_text.strip():
            results.append({
                "filename":         filename,
                "candidate_name":   "No text extracted",
                "ats_score":        0,
                "matched_keywords": [],
                "missing_keywords": [],
                "error":            "No text could be extracted.",
            })
            continue

        # Score
        try:
            parsed = extract_entities(raw_text)
            score_data = compute_bulk_score(parsed, job_description)
            results.append({
                "filename":         filename,
                "candidate_name":   parsed.name or "Unknown",
                "email":            parsed.email,
                "ats_score":        score_data["ats_score"],
                "matched_keywords": score_data["matched_keywords"],
                "missing_keywords": score_data["missing_keywords"],
            })
        except Exception as e:
            logger.error(f"Scoring error for '{filename}': {e}")
            results.append({
                "filename":         filename,
                "candidate_name":   "Scoring error",
                "email":            None,
                "ats_score":        0,
                "matched_keywords": [],
                "missing_keywords": [],
                "error":            "Scoring pipeline failed.",
            })

    # Sort by ATS score descending, then assign ranks
    results.sort(key=lambda r: r["ats_score"], reverse=True)
    for i, entry in enumerate(results):
        entry["rank"] = i + 1

    def build_chart_data(ranked_results):
        return {
            "labels": [
                item.get("candidate_name") or item.get("name") or item.get("filename") or "Candidate"
                for item in ranked_results
            ],
            "scores": [item.get("ats_score", 0) for item in ranked_results],
        }

    chart_data = build_chart_data(results)
    logger.info(f"Bulk analysis complete: {len(results)} resumes ranked.")
    return success_response({
        "total": len(results),
        "total_processed": len(results),
        "ranked": results,
        "ranked_candidates": results,
        "chart_data": chart_data,
    })