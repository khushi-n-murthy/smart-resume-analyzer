# test_entity_extractor.py
from core.nlp.entity_extractor import extract_entities

sample_resume = """
John Smith
john.smith@email.com  |  +1 (555) 123-4567
linkedin.com/in/johnsmith  |  github.com/johnsmith

EXPERIENCE
Senior Software Engineer — Acme Corp  (Jan 2020 – Present)
5+ years of experience in backend development.

SKILLS
Python, FastAPI, PostgreSQL, Docker, AWS, machine learning

EDUCATION
B.Tech Computer Science — State University (2018)

CERTIFICATIONS
AWS Certified Solutions Architect
"""

result = extract_entities(sample_resume)
print("Name:", result.name)
print("Email:", result.email)
print("Phone:", result.phone)
print("Skills:", result.skills)
print("Education:", result.education)
print("Experience:", result.experience_years)
print("Certs:", result.certifications)

assert result.email == "john.smith@email.com", f"Wrong email: {result.email}"
assert result.skills is not None and len(result.skills) > 0, "No skills extracted"
assert "python" in result.skills
assert result.experience_years is not None

# Empty input guard — must not crash
empty_result = extract_entities("")
assert empty_result is not None

print("\n✅ entity_extractor.py — ALL CHECKS PASSED")