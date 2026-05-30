import re
import unicodedata


def clean_extracted_text(text: str) -> str:
    """
    Clean text freshly extracted from a PDF or DOCX file.

    Steps:
        1. Normalise Unicode (NFKC) to handle ligatures and special chars
        2. Replace common encoding artefacts (e.g. â€™ → ')
        3. Remove null bytes and other non-printable characters
        4. Normalise line endings
        5. Collapse runs of blank lines

    Args:
        text: Raw text from a parser.

    Returns:
        Cleaned text string.
    """
    if not text:
        return ""

    # Unicode normalisation — handles ligatures (ﬁ → fi), accented chars, etc.
    text = unicodedata.normalize("NFKC", text)

    # Common PDF encoding artefacts
    artefacts = {
        "\u2019": "'",   # right single quotation mark
        "\u2018": "'",   # left single quotation mark
        "\u201c": '"',   # left double quotation mark
        "\u201d": '"',   # right double quotation mark
        "\u2013": "-",   # en dash
        "\u2014": "-",   # em dash
        "\u00a0": " ",   # non-breaking space
        "\u2022": "-",   # bullet point → hyphen
        "\uf0b7": "-",   # wingdings bullet
        "\x00":   "",    # null byte
    }
    for bad, good in artefacts.items():
        text = text.replace(bad, good)

    # Remove remaining non-printable characters (but keep newlines and tabs)
    text = re.sub(r'[^\x09\x0a\x0d\x20-\x7e\x80-\xff]', '', text)

    # Normalise line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # Collapse 3+ consecutive blank lines → 2
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()


def remove_page_numbers(text: str) -> str:
    """
    Remove standalone page numbers that PDF extractors sometimes include.
    Patterns like "Page 1 of 3", "1", "- 2 -" on their own line.
    """
    text = re.sub(r'(?m)^\s*[Pp]age\s+\d+\s+of\s+\d+\s*$', '', text)
    text = re.sub(r'(?m)^\s*-\s*\d+\s*-\s*$', '', text)
    text = re.sub(r'(?m)^\s*\d+\s*$', '', text)
    return re.sub(r'\n{3,}', '\n\n', text).strip()