# test_preprocessor.py  (save in backend/, run: python test_preprocessor.py)
from core.nlp.preprocessor import clean_text, tokenize_and_lemmatize, preprocess_for_tfidf

# Basic cleaning
result = clean_text("  Hello World! C++ & C# and .NET  ")
print("clean_text:", result)
assert "cplusplus" in result, "C++ token not preserved"
assert "csharp" in result,    "C# token not preserved"
assert "dotnet" in result,    ".NET token not preserved"

# Lemmatization
tokens = tokenize_and_lemmatize("Developed and designing machine learning models")
print("tokens:", tokens)
assert "develop" in tokens or "design" in tokens, "Lemmatization not working"
assert "and" not in tokens, "Stopwords not removed"

# Empty input guard
assert clean_text("") == ""
assert tokenize_and_lemmatize("") == []

# TF-IDF preprocessing
tfidf_ready = preprocess_for_tfidf("Experienced Python developer with 3 years working on REST APIs")
print("tfidf_ready:", tfidf_ready)
assert isinstance(tfidf_ready, str)

print("\n✅ preprocessor.py — ALL CHECKS PASSED")