# backend/core/scoring/cosine_similarity.py
"""
Cosine similarity computation between TF-IDF vectors.

Cosine similarity measures the angle between two vectors in TF-IDF space.
A score of 1.0 means identical documents; 0.0 means completely different.
"""

import logging
try:
    import numpy as np
except Exception:
    np = None

# Try to import sklearn's cosine_similarity; fall back to a lightweight numpy implementation
try:
    from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine  # type: ignore
except Exception:
    sklearn_cosine = None

logger = logging.getLogger(__name__)


def compute_cosine_similarity(vec1, vec2) -> float:
    """
    Compute cosine similarity between two sparse TF-IDF vectors.

    Args:
        vec1: Sparse matrix row (shape 1 × N) from TF-IDF vectorizer.
        vec2: Sparse matrix row (shape 1 × N) from TF-IDF vectorizer.

    Returns:
        Float in range [0.0, 1.0].
        Returns 0.0 if either vector is zero (empty document).
    """
    try:
        if sklearn_cosine is not None:
            score = float(sklearn_cosine(vec1, vec2)[0][0])
        else:
            # Prefer numpy if available, otherwise fall back to pure-Python computation
            if np is not None:
                # Accept dense or sparse-like objects supporting toarray()
                try:
                    a = np.asarray(vec1.toarray()).ravel()
                    b = np.asarray(vec2.toarray()).ravel()
                except Exception:
                    a = np.asarray(vec1).ravel()
                    b = np.asarray(vec2).ravel()
                denom = (np.linalg.norm(a) * np.linalg.norm(b))
                if denom == 0.0:
                    return 0.0
                score = float(np.dot(a, b) / denom)
            else:
                # Lightweight fallback: handle iterable vectors
                def to_list(v):
                    try:
                        return list(v.toarray().ravel())
                    except Exception:
                        try:
                            return list(v.ravel())
                        except Exception:
                            return list(v)

                a = to_list(vec1)
                b = to_list(vec2)
                if len(a) != len(b) or len(a) == 0:
                    return 0.0
                import math

                dot = sum(x * y for x, y in zip(a, b))
                norm_a = math.sqrt(sum(x * x for x in a))
                norm_b = math.sqrt(sum(y * y for y in b))
                denom = norm_a * norm_b
                if denom == 0.0:
                    return 0.0
                score = float(dot / denom)
        return max(0.0, min(1.0, score))
    except Exception as e:
        logger.error(f"Cosine similarity computation failed: {e}")
        return 0.0


def compute_text_similarity(text1: str, text2: str) -> float:
    """
    Convenience wrapper: compute cosine similarity directly from two text strings.
    Handles vectorization internally.

    Args:
        text1: First text (e.g., resume).
        text2: Second text (e.g., job description).

    Returns:
        Float similarity score in [0.0, 1.0].
    """
    from core.scoring.tfidf_scorer import get_tfidf_vectors
    vec1, vec2 = get_tfidf_vectors(text1, text2)
    return compute_cosine_similarity(vec1, vec2)