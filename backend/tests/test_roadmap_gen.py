# test_roadmap_gen.py
from core.ai.roadmap_gen import generate_roadmap_text, generate_roadmap
from models.resume import ParsedResume

resume = ParsedResume(
    raw_text="Sample resume",
    skills=["python", "flask", "sql"],
    experience_years="2 years",
    education="B.Tech Computer Science",
)

jd = "Looking for a Python engineer with Kubernetes, FastAPI, and MLOps experience."
missing = ["kubernetes", "fastapi", "mlops"]

# Empty JD guard
bad = generate_roadmap_text(resume, "")
assert isinstance(bad, list) and len(bad) > 0
assert "required" in bad[0].lower() or "unable" in bad[0].lower()
print("Empty JD guard: OK")

# Text format (main API flow)
print("\nGenerating roadmap (text format)...")
steps = generate_roadmap_text(resume, jd, missing_skills=missing)
print(f"Got {len(steps)} steps:")
for i, s in enumerate(steps, 1):
    print(f"  {i}. {s}")
assert isinstance(steps, list) and len(steps) >= 1

# Structured format
print("\nGenerating roadmap (structured JSON)...")
structured = generate_roadmap(resume, jd, missing_skills=missing)
print("Keys:", list(structured.keys()))
assert "steps" in structured
assert "total_timeline" in structured
assert "priority_skills" in structured

print("\n✅ roadmap_gen.py — ALL CHECKS PASSED")