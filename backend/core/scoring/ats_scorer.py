# backend/core/scoring/ats_scorer.py
"""
ATS (Applicant Tracking System) Score computation engine.

Combines three weighted signals into a single 0–100 integer score:
  Signal 1 — Cosine Similarity    (60%)  : overall semantic text alignment
  Signal 2 — Keyword Match Rate   (25%)  : % of JD skills found in resume
  Signal 3 — Skill Presence Bonus (15%)  : rewards resumes with broad skill sets

Also produces:
  - matched_keywords     : skills in both resume and JD
  - missing_keywords     : skills required by JD but absent from resume
  - skill_gap_chart_data : structured data for Chart.js bar chart in the frontend
  - score_breakdown      : per-signal breakdown for debugging/transparency
"""

import logging
from core.scoring.tfidf_scorer import get_tfidf_vectors
from core.scoring.cosine_similarity import compute_cosine_similarity
from core.nlp.keyword_extractor import extract_skills, find_missing_skills
from core.nlp.preprocessor import preprocess_for_tfidf

logger = logging.getLogger(__name__)

# ─── Scoring Weights ──────────────────────────────────────────────────────────
WEIGHT_COSINE   = 0.60   # text-level semantic similarity
WEIGHT_KEYWORD  = 0.25   # keyword coverage of JD requirements
WEIGHT_BONUS    = 0.15   # skill breadth bonus
SKILL_BONUS_CAP = 20     # number of skills for full bonus score


def compute_ats_score(parsed_resume, job_description: str) -> dict:
    """
    Compute ATS compatibility score for a resume against a job description.

    Args:
        parsed_resume: ParsedResume dataclass instance (from entity_extractor).
        job_description: Raw job description text string.

    Returns:
        Dict with keys:
          ats_score            (int 0-100)
          matched_keywords     (list[str])
          missing_keywords     (list[str])
          skill_gap_chart_data (dict)
          score_breakdown      (dict — for debugging)
    """
    # ── Validate inputs ──────────────────────────────────────────────────────
    resume_text = (parsed_resume.raw_text or "").strip()
    jd_text = (job_description or "").strip()

    if not resume_text or not jd_text:
        logger.warning("Empty resume or JD passed to ATS scorer — returning score 0.")
        return _empty_result()

    # ── Signal 1: Cosine Similarity ──────────────────────────────────────────
    # Preprocess both texts for better TF-IDF quality
    resume_processed = preprocess_for_tfidf(resume_text)
    jd_processed = preprocess_for_tfidf(jd_text)

    vec1, vec2 = get_tfidf_vectors(resume_processed, jd_processed)
    cosine_score = compute_cosine_similarity(vec1, vec2)   # 0.0 – 1.0

    # ── Signal 2: Keyword Match Rate ─────────────────────────────────────────
    jd_skills = extract_skills(jd_text)
    resume_skills = parsed_resume.skills or extract_skills(resume_text)

    if jd_skills:
        matched = sorted([s for s in jd_skills if s in resume_skills])
        missing = find_missing_skills(resume_skills, jd_skills)
        keyword_rate = len(matched) / len(jd_skills)
    else:
        matched = []
        missing = []
        keyword_rate = 0.5  # neutral: no JD skills to compare against

    # ── Signal 3: Skill Presence Bonus ───────────────────────────────────────
    # Rewards candidates with a broader, well-rounded skill set.
    # Bonus reaches 1.0 at SKILL_BONUS_CAP skills, then caps.
    skill_count = len(resume_skills)
    bonus = min(skill_count / SKILL_BONUS_CAP, 1.0)

    # ── Weighted Combination → 0–100 ─────────────────────────────────────────
    raw_score = (
        cosine_score  * WEIGHT_COSINE  +
        keyword_rate  * WEIGHT_KEYWORD +
        bonus         * WEIGHT_BONUS
    )

    # Convert to integer, clamp to [0, 100]
    ats_score = max(0, min(100, int(round(raw_score * 100))))

    # ── Score Breakdown (for debugging / transparency) ────────────────────────
    score_breakdown = {
        "cosine_similarity":    round(cosine_score, 4),
        "cosine_contribution":  round(cosine_score * WEIGHT_COSINE * 100, 1),
        "keyword_match_rate":   round(keyword_rate, 4),
        "keyword_contribution": round(keyword_rate * WEIGHT_KEYWORD * 100, 1),
        "skill_bonus":          round(bonus, 4),
        "bonus_contribution":   round(bonus * WEIGHT_BONUS * 100, 1),
        "jd_skills_found":      len(jd_skills),
        "resume_skills_found":  skill_count,
    }

    logger.info(
        f"ATS Score: {ats_score} | Cosine: {cosine_score:.3f} | "
        f"Keyword rate: {keyword_rate:.3f} | Skill bonus: {bonus:.3f}"
    )

    # ── Chart Data ────────────────────────────────────────────────────────────
    matched_set = set(matched)
    skill_gap_chart_data = {
        "labels":  jd_skills,
        "matched": [1 if s in matched_set else 0 for s in jd_skills],
        "missing": [0 if s in matched_set else 1 for s in jd_skills],
    }

    return {
        "ats_score":            ats_score,
        "matched_keywords":     matched,
        "missing_keywords":     missing,
        "skill_gap_chart_data": skill_gap_chart_data,
        "score_breakdown":      score_breakdown,
    }


def compute_bulk_score(parsed_resume, job_description: str) -> dict:
    """
    Lightweight version for bulk/recruiter ranking — skips score_breakdown
    and chart data to reduce processing time when ranking many resumes.

    Args:
        parsed_resume: ParsedResume dataclass instance.
        job_description: Raw JD text.

    Returns:
        Dict with ats_score, matched_keywords, missing_keywords only.
    """
    result = compute_ats_score(parsed_resume, job_description)
    return {
        "ats_score":        result["ats_score"],
        "matched_keywords": result["matched_keywords"],
        "missing_keywords": result["missing_keywords"],
    }


def _empty_result() -> dict:
    """Return a safe zero-score result when inputs are invalid."""
    return {
        "ats_score":            0,
        "matched_keywords":     [],
        "missing_keywords":     [],
        "skill_gap_chart_data": {"labels": [], "matched": [], "missing": []},
        "score_breakdown": {
            "cosine_similarity": 0, "cosine_contribution": 0,
            "keyword_match_rate": 0, "keyword_contribution": 0,
            "skill_bonus": 0, "bonus_contribution": 0,
            "jd_skills_found": 0, "resume_skills_found": 0,
        },
    }