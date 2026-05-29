# backend/core/nlp/keyword_extractor.py
"""
Skill keyword extraction from resume and job description text.

Uses a curated, multi-category skill dictionary. Multi-word skills
(e.g. "machine learning") are matched before single words to avoid
partial overlaps. All matches are case-insensitive and deduplicated.
"""

# ─── Skill Dictionary ─────────────────────────────────────────────────────────
# Organised by category for easy extension. Add new skills here.
# IMPORTANT: Multi-word skills MUST be listed before their component words
# so they are matched first (e.g., "machine learning" before "learning").

_SKILL_CATEGORIES = {
    "programming_languages": [
        "python", "java", "javascript", "typescript", "cplusplus", "csharp",
        "sql", "r", "go", "rust", "kotlin", "swift", "scala", "perl",
        "ruby", "php", "matlab", "bash", "shell scripting", "powershell",
        "dart", "lua", "groovy", "fortran", "cobol", "assembly",
    ],
    "web_frameworks": [
        "flask", "django", "fastapi", "express", "spring boot", "spring",
        "laravel", "rails", "asp.net", "dotnet", "next.js", "nuxt.js",
        "gatsby", "nestjs", "strapi",
    ],
    "frontend": [
        "react", "angular", "vue", "html", "css", "tailwind", "bootstrap",
        "sass", "webpack", "babel", "redux", "jquery", "svelte", "figma",
        "adobe xd", "responsive design", "web accessibility",
    ],
    "databases": [
        "mongodb", "postgresql", "mysql", "sqlite", "redis", "elasticsearch",
        "cassandra", "dynamodb", "firebase", "oracle", "sql server",
        "neo4j", "influxdb", "mariadb", "supabase",
    ],
    "cloud_devops": [
        "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
        "terraform", "ansible", "jenkins", "github actions", "gitlab ci",
        "cicd", "linux", "nginx", "apache", "helm", "prometheus",
        "grafana", "datadog", "cloudformation", "pulumi", "heroku",
        "vercel", "netlify", "digitalocean",
    ],
    "ml_ai": [
        "machine learning", "deep learning", "nlp", "natural language processing",
        "computer vision", "tensorflow", "pytorch", "scikit-learn", "keras",
        "pandas", "numpy", "matplotlib", "seaborn", "opencv", "hugging face",
        "langchain", "openai", "stable diffusion", "reinforcement learning",
        "data science", "feature engineering", "model deployment",
        "mlops", "mlflow", "kubeflow", "spark", "hadoop", "airflow",
    ],
    "tools_practices": [
        "git", "github", "gitlab", "bitbucket", "jira", "confluence",
        "agile", "scrum", "kanban", "devops", "tdd", "bdd",
        "microservices", "restapi", "graphql", "grpc", "websockets",
        "oauth", "jwt", "ssl", "api design", "system design",
    ],
    "soft_skills": [
        "communication", "teamwork", "leadership", "problem solving",
        "critical thinking", "time management", "adaptability",
    ],
}

# Flatten into a single ordered list — multi-word entries first for correct matching
TECH_SKILLS = []
for category_skills in _SKILL_CATEGORIES.values():
    for skill in category_skills:
        if skill not in TECH_SKILLS:
            TECH_SKILLS.append(skill)

# Sort by word count descending so multi-word skills match before substrings
TECH_SKILLS.sort(key=lambda s: len(s.split()), reverse=True)


# ─── Core Functions ───────────────────────────────────────────────────────────

def extract_skills(text: str) -> list:
    """
    Extract all recognised technical skills from text.

    Strategy:
      - Replaces tech token placeholders back to canonical names before matching
      - Case-insensitive substring matching against TECH_SKILLS
      - Deduplicates results

    Args:
        text: Raw resume or JD text.

    Returns:
        Sorted list of matched skill strings (lowercase, deduplicated).
    """
    if not text:
        return []

    # Normalise — bring token placeholders back to matchable form
    text_lower = text.lower()
    text_lower = text_lower.replace('cplusplus', 'c++')  # restore for display
    text_lower = text_lower.replace('csharp', 'c#')
    text_lower = text_lower.replace('dotnet', '.net')
    text_lower = text_lower.replace('nodejs', 'node.js')
    text_lower = text_lower.replace('cicd', 'ci/cd')
    text_lower = text_lower.replace('restapi', 'rest api')

    matched = set()
    for skill in TECH_SKILLS:
        # Use word-boundary-safe matching: skill must not be a substring of a larger word
        # For single-word skills, check with spaces around or at string boundaries
        # For multi-word skills, simple substring is fine
        if ' ' in skill:
            if skill in text_lower:
                matched.add(skill)
        else:
            import re
            pattern = r'(?<![a-z0-9])' + re.escape(skill) + r'(?![a-z0-9])'
            if re.search(pattern, text_lower):
                matched.add(skill)

    return sorted(matched)


def find_missing_skills(resume_skills: list, jd_skills: list) -> list:
    """
    Return skills required by the JD that are absent from the resume.

    Args:
        resume_skills: Skills extracted from the candidate's resume.
        jd_skills:     Skills extracted from the job description.

    Returns:
        Sorted list of skills in jd_skills but not in resume_skills.
    """
    resume_set = set(resume_skills)
    return sorted([s for s in jd_skills if s not in resume_set])


def get_skill_categories(skills: list) -> dict:
    """
    Group a flat list of skills back into their categories.
    Useful for generating category-level feedback in the UI.

    Args:
        skills: List of skill strings.

    Returns:
        Dict mapping category_name → list of skills in that category.
    """
    result = {}
    skill_set = set(skills)
    for category, category_skills in _SKILL_CATEGORIES.items():
        found = [s for s in category_skills if s in skill_set]
        if found:
            result[category] = found
    return result


def extract_skills_from_jd(jd_text: str) -> dict:
    """
    Enhanced JD skill extraction that also returns category breakdown.

    Args:
        jd_text: Raw job description text.

    Returns:
        Dict with 'skills' (flat list) and 'by_category' (grouped dict).
    """
    skills = extract_skills(jd_text)
    return {
        "skills": skills,
        "by_category": get_skill_categories(skills),
    }