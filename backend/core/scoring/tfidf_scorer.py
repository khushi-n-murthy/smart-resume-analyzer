# backend/core/scoring/tfidf_scorer.py
"""
TF-IDF vectorization for resume vs. job description comparison.

Uses scikit-learn's TfidfVectorizer with bigrams and English stopword removal.
A fresh vectorizer is fitted on each pair to avoid vocabulary leakage across requests.
"""

import logging
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)


def get_tfidf_vectors(text1: str, text2: str):
    """
    Fit a TF-IDF vectorizer on two texts and return their sparse vectors.

    The vectorizer is intentionally re-created per call so that the vocabulary
    is always derived from the specific resume + JD pair being compared.

    Args:
        text1: First document (usually the preprocessed resume text).
        text2: Second document (usually the preprocessed JD text).

    Returns:
        Tuple (vec1, vec2) of sparse scipy matrices (shape 1 × vocab_size).

    Raises:
        ValueError: If both texts are empty after vectorization.
    """
    # Guard: replace empty strings with a single space so sklearn doesn't crash
    safe_text1 = text1.strip() if text1 and text1.strip() else "empty"
    safe_text2 = text2.strip() if text2 and text2.strip() else "empty"

    vectorizer = TfidfVectorizer(
        stop_words='english',
        ngram_range=(1, 2),          # unigrams + bigrams for better context
        min_df=1,                    # include every term (small corpus of 2 docs)
        max_features=5000,           # cap vocabulary to avoid memory issues
        sublinear_tf=True,           # apply log(1 + tf) for better weighting
        strip_accents='unicode',
        analyzer='word',
    )

    try:
        tfidf_matrix = vectorizer.fit_transform([safe_text1, safe_text2])
        vec1 = tfidf_matrix[0]
        vec2 = tfidf_matrix[1]
        logger.debug(f"TF-IDF vocab size: {len(vectorizer.vocabulary_)}")
        return vec1, vec2

    except Exception as e:
        logger.error(f"TF-IDF vectorization failed: {e}")
        # Return zero vectors that will yield cosine similarity of 0
        from scipy.sparse import csr_matrix
        zero = csr_matrix((1, 1))
        return zero, zero


def get_top_tfidf_terms(text1: str, text2: str, top_n: int = 20) -> dict:
    """
    Return the top TF-IDF terms for each document.
    Useful for debugging and understanding what the scorer considers important.

    Args:
        text1: Resume text.
        text2: JD text.
        top_n: Number of top terms to return per document.

    Returns:
        Dict with 'resume_top_terms' and 'jd_top_terms' lists.
    """
    import numpy as np

    safe1 = text1.strip() if text1 and text1.strip() else "empty"
    safe2 = text2.strip() if text2 and text2.strip() else "empty"

    vectorizer = TfidfVectorizer(
        stop_words='english',
        ngram_range=(1, 2),
        min_df=1,
        sublinear_tf=True,
    )

    try:
        matrix = vectorizer.fit_transform([safe1, safe2])
        feature_names = vectorizer.get_feature_names_out()

        def top_terms(row_idx):
            row = matrix[row_idx].toarray().flatten()
            top_indices = np.argsort(row)[::-1][:top_n]
            return [feature_names[i] for i in top_indices if row[i] > 0]

        return {
            "resume_top_terms": top_terms(0),
            "jd_top_terms": top_terms(1),
        }
    except Exception:
        return {"resume_top_terms": [], "jd_top_terms": []}