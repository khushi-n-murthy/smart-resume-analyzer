# test_keyword_extractor.py
from core.nlp.keyword_extractor import extract_skills, find_missing_skills, get_skill_categories

sample = "Experienced in Python, machine learning, TensorFlow, Docker, and AWS."

skills = extract_skills(sample)
print("Extracted skills:", skills)
assert "python" in skills
assert "machine learning" in skills
assert "tensorflow" in skills
assert "docker" in skills
assert "aws" in skills
assert len(skills) == len(set(skills)), "Duplicates found!"
assert all(s == s.lower() for s in skills), "Skills not lowercase!"

# Missing skills
jd_skills = ["python", "kubernetes", "graphql"]
resume_skills = ["python", "docker"]
missing = find_missing_skills(resume_skills, jd_skills)
print("Missing skills:", missing)
assert "kubernetes" in missing
assert "graphql" in missing
assert "python" not in missing

# Categories
cats = get_skill_categories(skills)
print("Categories:", list(cats.keys()))
assert "ml_ai" in cats or "cloud_devops" in cats

# Empty input
assert extract_skills("") == []
assert extract_skills(None) == []

print("\n✅ keyword_extractor.py — ALL CHECKS PASSED")