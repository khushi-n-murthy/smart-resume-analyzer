# backend/core/nlp/entity_extractor.py
"""
Structured entity extraction from raw resume text.

Extracts: name, email, phone, skills, education, experience, work history.
Uses spaCy NER for name detection and regex patterns for structured fields.
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ─── Lazy-load spaCy to avoid import-time crash if model missing ──────────────
_nlp = None

def _get_nlp():
    """Load spaCy model once, reuse across calls."""
    global _nlp
    if _nlp is None:
        try:
            # Import via importlib to avoid static analyzers complaining
            import importlib
            spacy = importlib.import_module('spacy')
            _nlp = spacy.load('en_core_web_sm')
            logger.info("spaCy model loaded successfully.")
        except OSError:
            logger.warning(
                "spaCy model 'en_core_web_sm' not found. "
                "Run: python -m spacy download en_core_web_sm\n"
                "Falling back to regex-only name extraction."
            )
            _nlp = None
    return _nlp


# ─── Compiled Regex Patterns ─────────────────────────────────────────────────

EMAIL_RE = re.compile(
    r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}',
    re.IGNORECASE
)

PHONE_RE = re.compile(
    r'(?:\+?\d{1,3}[\s\-.]?)?\(?\d{3}\)?[\s\-.]?\d{3}[\s\-.]?\d{4}',
)

LINKEDIN_RE = re.compile(
    r'linkedin\.com/in/([a-zA-Z0-9\-]+)',
    re.IGNORECASE
)

GITHUB_RE = re.compile(
    r'github\.com/([a-zA-Z0-9\-]+)',
    re.IGNORECASE
)

EDUCATION_RE = re.compile(
    r'(b\.?\s*tech|b\.?\s*e\.?|b\.?\s*sc|b\.?\s*s\.?|m\.?\s*tech|'
    r'm\.?\s*s\.?|mca|bca|bachelor[\'s]*\s+(?:of\s+)?(?:science|arts|engineering|technology)?|'
    r'master[\'s]*\s+(?:of\s+)?(?:science|arts|engineering|technology|business|computer)?|'
    r'phd|ph\.d|doctorate|associate)[^.\n]{0,120}',
    re.IGNORECASE
)

EXPERIENCE_YEARS_RE = re.compile(
    r'(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:of\s+)?'
    r'(?:experience|exp|work|professional)',
    re.IGNORECASE
)

# Fallback: detect date ranges to infer experience
DATE_RANGE_RE = re.compile(
    r'((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*)?\d{4}'
    r'\s*[-–—to]+\s*'
    r'(?:((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*)?\d{4}|present|current|now)',
    re.IGNORECASE
)

SECTION_HEADERS = re.compile(
    r'^(experience|work history|employment|education|skills|projects|'
    r'certifications?|achievements?|summary|objective|profile)',
    re.IGNORECASE | re.MULTILINE
)


# ─── Helper Functions ─────────────────────────────────────────────────────────

def _extract_name_spacy(text: str) -> Optional[str]:
    """Use spaCy NER to find the first PERSON entity in the document."""
    nlp = _get_nlp()
    if nlp is None:
        return None

    # Only process first 2000 chars — name is always near the top
    doc = nlp(text[:2000])
    for ent in doc.ents:
        if ent.label_ == 'PERSON' and len(ent.text.split()) >= 2:
            # Filter out obvious non-names
            name = ent.text.strip()
            if not any(char.isdigit() for char in name) and len(name) < 50:
                return name
    return None


def _extract_name_regex(text: str) -> Optional[str]:
    """
    Fallback name extraction: looks for a Title Case line near the top
    that isn't a section header or contact info.
    """
    lines = text[:500].split('\n')
    for line in lines[:10]:
        line = line.strip()
        # Skip empty, very short, or header-like lines
        if len(line) < 4 or len(line) > 60:
            continue
        if '@' in line or 'http' in line or re.search(r'\d{5,}', line):
            continue
        # Check for Title Case with 2+ words
        words = line.split()
        if (len(words) >= 2 and
                all(w[0].isupper() for w in words if len(w) > 1) and
                not SECTION_HEADERS.match(line)):
            return line
    return None


def _estimate_experience_from_dates(text: str) -> Optional[str]:
    """
    If no explicit "X years of experience" phrase is found,
    estimate from the number of distinct date ranges in the text.
    """
    ranges = DATE_RANGE_RE.findall(text)
    if ranges:
        # Rough heuristic: each job entry ≈ 1.5 years on average
        estimated = max(1, len(ranges) - 1)
        return f"{estimated}+ years (estimated)"
    return None


def _extract_work_history(text: str) -> list:
    """
    Extract a list of job titles / company names by looking for
    patterns like "Software Engineer at Google" or section content.
    """
    job_title_re = re.compile(
        r'((?:senior|junior|lead|principal|staff|associate|chief|head of)?\s*'
        r'(?:software|data|machine learning|ml|ai|backend|frontend|fullstack|full.stack|'
        r'devops|cloud|mobile|ios|android|web|qa|test|product|project|program|'
        r'systems?|platform|site reliability|sre)\s*'
        r'(?:engineer|developer|architect|analyst|scientist|manager|designer|'
        r'lead|consultant|specialist|intern))',
        re.IGNORECASE
    )
    matches = job_title_re.findall(text)
    seen, history = set(), []
    for m in matches:
        clean = ' '.join(m.split()).title()
        if clean not in seen:
            seen.add(clean)
            history.append(clean)
    return history[:10]  # cap at 10


def _extract_certifications(text: str) -> list:
    """Extract certification mentions."""
    cert_re = re.compile(
        r'(aws\s+(?:certified|solutions architect|developer|sysops|devops|cloud practitioner)|'
        r'google\s+(?:cloud|associate|professional)\s+\w+|'
        r'microsoft\s+(?:azure|certified)\s+\w+|'
        r'cka|ckad|pmp|cissp|ceh|comptia\s+\w+|'
        r'oracle\s+certified\s+\w+|'
        r'tensorflow\s+developer\s+certificate)',
        re.IGNORECASE
    )
    matches = cert_re.findall(text)
    return list({m.strip().title() for m in matches})


# ─── Main Entry Point ─────────────────────────────────────────────────────────

def extract_entities(raw_text: str):
    """
    Extract all structured fields from a raw resume text string.

    Returns a ParsedResume dataclass (imported here to avoid circular imports).

    Args:
        raw_text: Full text extracted from a PDF or DOCX resume.

    Returns:
        ParsedResume dataclass instance with all available fields populated.
    """
    # Import here to avoid circular imports
    from models.resume import ParsedResume
    from core.nlp.keyword_extractor import extract_skills

    if not raw_text or not raw_text.strip():
        return ParsedResume(raw_text="")

    # ── Email ──────────────────────────────────────────────────────────────
    email_matches = EMAIL_RE.findall(raw_text)
    email = email_matches[0] if email_matches else None

    # ── Phone ──────────────────────────────────────────────────────────────
    phone_matches = PHONE_RE.findall(raw_text)
    phone = phone_matches[0].strip() if phone_matches else None

    # ── Name ───────────────────────────────────────────────────────────────
    name = _extract_name_spacy(raw_text) or _extract_name_regex(raw_text)

    # ── Skills ─────────────────────────────────────────────────────────────
    skills = extract_skills(raw_text)

    # ── Education ──────────────────────────────────────────────────────────
    edu_matches = EDUCATION_RE.findall(raw_text)
    education = edu_matches[0].strip() if edu_matches else None

    # ── Experience ─────────────────────────────────────────────────────────
    exp_match = EXPERIENCE_YEARS_RE.search(raw_text)
    if exp_match:
        years = exp_match.group(1)
        experience = f"{years} years"
    else:
        experience = _estimate_experience_from_dates(raw_text) or "Not specified"

    # ── Work History ───────────────────────────────────────────────────────
    work_history = _extract_work_history(raw_text)

    # ── Certifications ─────────────────────────────────────────────────────
    certifications = _extract_certifications(raw_text)

    return ParsedResume(
        raw_text=raw_text,
        name=name,
        email=email,
        phone=phone,
        skills=skills,
        education=education,
        experience_years=experience,
        work_history=work_history,
        certifications=certifications,
    )