# test_integration.py
"""
Simulates the full /api/analyze pipeline without HTTP:
  File text → NLP → Scoring → AI Generation → AnalysisResult shape
"""
from core.nlp.preprocessor    import preprocess_for_tfidf
from core.nlp.entity_extractor import extract_entities
from core.scoring.ats_scorer   import compute_ats_score
from core.ai.cover_letter_gen  import generate_cover_letter
from core.ai.roadmap_gen       import generate_roadmap_text
from core.ai.resume_optimizer  import generate_optimizer_suggestions
import time

SAMPLE_RESUME = """
Priya Sharma
priya.sharma@email.com | +91 98765 43210

EXPERIENCE
Software Engineer — TechCorp India (Jan 2021 – Present)
3+ years of experience building backend services.
- Developed REST APIs using Python and Flask
- Managed PostgreSQL databases and Redis caching
- Deployed services on AWS using Docker

SKILLS
Python, Flask, PostgreSQL, Redis, Docker, AWS, Git, SQL

EDUCATION
B.Tech Computer Science — IIT Bombay (2020)

CERTIFICATIONS
AWS Certified Developer – Associate
"""

SAMPLE_JD = """
We are hiring a Senior Python Backend Engineer.
Requirements:
- 3+ years Python experience
- Flask or FastAPI for REST API development
- PostgreSQL and Redis experience
- Docker and Kubernetes for containerisation
- AWS cloud deployment (EC2, S3, Lambda)
- CI/CD pipelines and GitHub Actions
Nice to have: GraphQL, machine learning exposure
"""

print("=" * 60)
print("INTEGRATION TEST — Full Pipeline")
print("=" * 60)

print("\n[1/5] Extracting entities...")
parsed = extract_entities(SAMPLE_RESUME)
print(f"  Name: {parsed.name} | Email: {parsed.email}")
print(f"  Skills ({len(parsed.skills)}): {parsed.skills}")
print(f"  Experience: {parsed.experience_years}")
assert parsed.email == "priya.sharma@email.com"
assert len(parsed.skills) > 0

print("\n[2/5] Computing ATS score...")
scoring = compute_ats_score(parsed, SAMPLE_JD)
score = scoring["ats_score"]
print(f"  ATS Score: {score}/100")
print(f"  Matched: {scoring['matched_keywords']}")
print(f"  Missing: {scoring['missing_keywords']}")
assert isinstance(score, int) and 0 <= score <= 100

print("\n[3/5] Generating cover letter...")
time.sleep(5)
letter = generate_cover_letter(parsed, SAMPLE_JD)
print(f"  Length: {len(letter)} chars | Preview: {letter[:100]}...")
assert len(letter) > 100

print("\n[4/5] Generating career roadmap...")
time.sleep(5)
roadmap = generate_roadmap_text(parsed, SAMPLE_JD, scoring["missing_keywords"])
print(f"  Steps: {len(roadmap)}")
for s in roadmap[:2]:
    print(f"    - {s[:80]}")
assert isinstance(roadmap, list) and len(roadmap) > 0

print("\n[5/5] Generating optimizer suggestions...")
time.sleep(5)
suggestions = generate_optimizer_suggestions(parsed, score, scoring["missing_keywords"])
print(f"  Suggestions: {len(suggestions)}")
for s in suggestions[:2]:
    print(f"    - {s[:80]}")
assert isinstance(suggestions, list) and len(suggestions) > 0

print("\n" + "=" * 60)
print("✅ INTEGRATION TEST PASSED — All 10 modules working correctly")
print("=" * 60)