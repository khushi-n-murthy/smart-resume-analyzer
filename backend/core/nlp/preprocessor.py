# backend/core/nlp/preprocessor.py
"""
Text preprocessing pipeline for resume and job description text.
Handles cleaning, tokenization, stopword removal, and lemmatization.
"""

import re
import token

# Import NLTK if available; otherwise provide light-weight fallbacks so
# the module can be imported in environments where NLTK isn't installed
# (useful for static analysis, lightweight testing, or CI).
try:
    import nltk  # type: ignore
    from nltk.corpus import stopwords  # type: ignore
    from nltk.stem import WordNetLemmatizer  # type: ignore

    # Download required NLTK data (silent if already present)
    try:
        nltk.download('stopwords', quiet=True)
        nltk.download('wordnet', quiet=True)
        nltk.download('omw-1.4', quiet=True)
    except Exception:
        # Ignore download failures at import time
        pass

    # Module-level singletons — created once, reused on every call (fast)
    _stop = set(stopwords.words('english'))
    _lemma = WordNetLemmatizer()
except Exception:
    # Minimal fallback implementations when NLTK is not present.
    # These are intentionally small and conservative; they allow the
    # rest of the preprocessing code to run without hard NLTK deps.
    _stop = {
        'a', 'an', 'the', 'and', 'or', 'in', 'on', 'of', 'for', 'to', 'with',
        'is', 'are', 'be', 'as', 'at', 'by', 'from'
    }

    class WordNetLemmatizer:
        def lemmatize(self, token: str) -> str:  # no-op lemmatizer
            return token

    _lemma = WordNetLemmatizer()


def clean_text(text: str) -> str:
    """
    Normalise raw resume/JD text for downstream NLP processing.

    Steps:
      1. Lowercase everything
      2. Preserve special tech tokens: C++, C#, .NET, node.js, ci/cd
      3. Strip remaining special characters
      4. Collapse multiple whitespace into single spaces

    Args:
        text: Raw string (could be messy PDF/DOCX extraction)

    Returns:
        Cleaned, lowercased string ready for tokenization.
    """
    if not text or not isinstance(text, str):
        return ""

    text = text.lower()

    # Preserve important tech tokens before stripping punctuation
    # e.g., "c++" → "cpp_token", "c#" → "csharp_token", ".net" → "dotnet_token"
    tech_replacements = [
        (r'\bc\+\+',    'cplusplus'),
        (r'\bc#',       'csharp'),
        (r'\.net\b',    'dotnet'),
        (r'node\.js',   'nodejs'),
        (r'ci/cd',      'cicd'),
        (r'rest\s+api', 'restapi'),
    ]
    for pattern, replacement in tech_replacements:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # Keep alphanumeric, spaces, and a minimal set of meaningful chars
    text = re.sub(r'[^a-z0-9\s]', ' ', text)

    # Collapse whitespace
    text = re.sub(r'\s+', ' ', text).strip()

    return text


def tokenize_and_lemmatize(text: str) -> list:
    """
    Full preprocessing pipeline: clean → tokenize → filter → lemmatize.

    Args:
        text: Raw or pre-cleaned text string.

    Returns:
        List of lemmatized, meaningful tokens (no stopwords, min length 2).
    """
    if not text:
        return []

    cleaned = clean_text(text)
    tokens = cleaned.split()

    processed = []
    for token in tokens:
        # Skip stopwords and very short tokens
        if token in _stop or len(token) < 2:
            continue
        lemmatized = _lemma.lemmatize(token, pos='v')
# If the verb form equals the original (no change), also try noun form
        if lemmatized == token:
            lemmatized = _lemma.lemmatize(token, pos='n')
        processed.append(lemmatized)

    return processed


def preprocess_for_tfidf(text: str) -> str:
    """
    Return a single cleaned string suitable for TF-IDF vectorization.
    Joins lemmatized tokens back into a space-separated string.

    Args:
        text: Raw resume or JD text.

    Returns:
        Space-joined string of lemmatized tokens.
    """
    tokens = tokenize_and_lemmatize(text)
    return ' '.join(tokens) if tokens else clean_text(text)


def get_word_frequency(text: str) -> dict:
    """
    Return a frequency map of meaningful tokens in the text.
    Useful for quick keyword density checks.

    Args:
        text: Any text string.

    Returns:
        Dict mapping token → count, sorted by frequency descending.
    """
    tokens = tokenize_and_lemmatize(text)
    freq = {}
    for token in tokens:
        freq[token] = freq.get(token, 0) + 1
    return dict(sorted(freq.items(), key=lambda x: x[1], reverse=True))