# test_tfidf_scorer.py
from core.scoring.tfidf_scorer import get_tfidf_vectors, get_top_tfidf_terms
from scipy.sparse import issparse

resume = "Python developer with experience in Flask, PostgreSQL, and REST APIs."
jd     = "Looking for a Python backend engineer with Flask and SQL skills."

vec1, vec2 = get_tfidf_vectors(resume, jd)
print("vec1 shape:", vec1.shape)
print("vec2 shape:", vec2.shape)
assert issparse(vec1) and issparse(vec2), "Vectors should be sparse matrices"
assert vec1.shape[1] == vec2.shape[1],   "Vectors must share vocabulary dimension"
assert vec1.shape[0] == 1,               "Each vector should be a single row"

# Empty input guard
v1, v2 = get_tfidf_vectors("", "")
assert issparse(v1) and issparse(v2)

# Top terms debug helper
terms = get_top_tfidf_terms(resume, jd, top_n=5)
print("Resume top terms:", terms["resume_top_terms"])
print("JD top terms:", terms["jd_top_terms"])
assert "resume_top_terms" in terms and "jd_top_terms" in terms

print("\n✅ tfidf_scorer.py — ALL CHECKS PASSED")