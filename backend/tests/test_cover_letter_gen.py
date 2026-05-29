# test_cover_letter_gen.py
from core.ai.cover_letter_gen import generate_cover_letter, generate_cover_letter_brief
from models.resume import ParsedResume

resume = ParsedResume(
    raw_text="Sample resume text",
    name="Alex Kumar",
    skills=["python", "fastapi", "postgresql", "docker"],
    experience_years="3 years",
    education="B.Tech Computer Science",
    certifications=["AWS Certified Developer"],
)

jd = "We need a Python backend engineer with FastAPI and Docker experience."

# Empty JD must return an error string, not crash
bad = generate_cover_letter(resume, "")
assert "required" in bad.lower() or "unable" in bad.lower(), f"Unexpected: {bad}"
print("Empty JD guard: OK")

# Full generation (live API)
print("\nGenerating full cover letter...")
letter = generate_cover_letter(resume, jd)
print("Cover letter preview (first 200 chars):\n", letter[:200])
assert isinstance(letter, str) and len(letter) > 50

# Brief generation
print("\nGenerating brief cover letter...")
brief = generate_cover_letter_brief(resume, jd)
print("Brief letter preview:\n", brief[:200])
assert isinstance(brief, str) and len(brief) > 30

print("\n✅ cover_letter_gen.py — ALL CHECKS PASSED")