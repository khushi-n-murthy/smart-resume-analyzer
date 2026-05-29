# test_resume_optimizer.py
from core.ai.resume_optimizer import generate_optimizer_suggestions, generate_optimizer_suggestions_brief
from models.resume import ParsedResume

resume = ParsedResume(
    raw_text="""
    Jane Doe | jane@example.com
    Worked on Python projects. Helped team with various tasks.
    Experience: 3 years
    Skills: Python, SQL, Git
    Education: B.Sc Computer Science
    """,
    name="Jane Doe",
    skills=["python", "sql", "git"],
    experience_years="3 years",
    education="B.Sc Computer Science",
)

missing = ["docker", "kubernetes", "fastapi", "aws"]

# Empty resume guard
empty_resume = ParsedResume(raw_text="")
bad = generate_optimizer_suggestions(empty_resume, ats_score=0)
assert isinstance(bad, list) and len(bad) > 0
print("Empty resume guard:", bad[0])

# Full 5-suggestion generation (live API)
print("\nGenerating 5 optimizer suggestions (ATS score: 42)...")
suggestions = generate_optimizer_suggestions(resume, ats_score=42, missing_keywords=missing)
print(f"Got {len(suggestions)} suggestions:")
for i, s in enumerate(suggestions, 1):
    print(f"  {i}. {s}")
assert isinstance(suggestions, list)
assert len(suggestions) >= 1
assert all(isinstance(s, str) for s in suggestions)

# Brief 3-suggestion generation
print("\nGenerating brief suggestions...")
brief = generate_optimizer_suggestions_brief(resume, ats_score=42, missing_keywords=missing)
print(f"Got {len(brief)} brief suggestions:")
for s in brief:
    print(f"  - {s}")
assert isinstance(brief, list) and len(brief) >= 1

print("\n✅ resume_optimizer.py — ALL CHECKS PASSED")