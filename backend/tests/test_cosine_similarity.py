# test_cosine_similarity.py
from core.scoring.cosine_similarity import compute_cosine_similarity, compute_text_similarity
from core.scoring.tfidf_scorer import get_tfidf_vectors

# Identical texts → score near 1.0
text = "Python machine learning engineer with TensorFlow experience"
v1, v2 = get_tfidf_vectors(text, text)
score = compute_cosine_similarity(v1, v2)
print("Identical text similarity:", score)
assert score > 0.99, f"Expected ~1.0, got {score}"

# Very different texts → score near 0
t1 = "Python Flask PostgreSQL REST API Docker"
t2 = "Excel PowerPoint accounting finance budget"
score2 = compute_cosine_similarity(*get_tfidf_vectors(t1, t2))
print("Different text similarity:", score2)
assert score2 < 0.3, f"Expected low score, got {score2}"

# Score is always in [0.0, 1.0]
assert 0.0 <= score  <= 1.0
assert 0.0 <= score2 <= 1.0

# Convenience wrapper
score3 = compute_text_similarity(t1, t1)
assert score3 > 0.99

print("\n✅ cosine_similarity.py — ALL CHECKS PASSED")