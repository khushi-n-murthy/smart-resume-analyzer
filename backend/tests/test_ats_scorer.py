# test_ats_scorer.py
from core.scoring.ats_scorer import compute_ats_score, compute_bulk_score, _empty_result
from models.resume import ParsedResume

# Build a mock ParsedResume
resume = ParsedResume(
    raw_text="""
    Jane Doe — jane@example.com
    5 years of experience in Python, Flask, PostgreSQL, Docker, AWS, Git.
    B.Tech Computer Science.
    """,
    name="Jane Doe",
    email="jane@example.com",
    skills=["python", "flask", "postgresql", "docker", "aws", "git"],
    experience_years="5 years",
    education="B.Tech Computer Science",
)

jd = """
We are looking for a Python backend engineer with experience in Flask,
REST APIs, Docker, AWS, and PostgreSQL. Knowledge of Kubernetes is a plus.
"""

result = compute_ats_score(resume, jd)
print("ATS Score:", result["ats_score"])
print("Matched:", result["matched_keywords"])
print("Missing:", result["missing_keywords"])
print("Breakdown:", result["score_breakdown"])

# Score must be integer 0–100
assert isinstance(result["ats_score"], int), "Score must be int"
assert 0 <= result["ats_score"] <= 100,      "Score out of range"

# Keyword lists must be lowercase, deduplicated
assert isinstance(result["matched_keywords"], list)
assert isinstance(result["missing_keywords"], list)
assert all(k == k.lower() for k in result["matched_keywords"])
assert len(result["matched_keywords"]) == len(set(result["matched_keywords"]))

# Chart data structure
chart = result["skill_gap_chart_data"]
assert "labels" in chart and "matched" in chart and "missing" in chart

# Empty inputs must return score=0, not crash
empty = compute_ats_score(ParsedResume(raw_text=""), "")
assert empty["ats_score"] == 0

# Bulk scorer
bulk = compute_bulk_score(resume, jd)
assert "ats_score" in bulk
assert "score_breakdown" not in bulk   # stripped in bulk mode

print("\n✅ ats_scorer.py — ALL CHECKS PASSED")