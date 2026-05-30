import logging
import io
from typing import Union

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_source: Union[str, bytes, io.IOBase]) -> str:
    """
    Extract plain text from a PDF file.

    Args:
        file_source: One of —
            - A file path string (e.g. "/tmp/resume.pdf")
            - Raw bytes of the PDF file
            - A file-like object (e.g. Flask's FileStorage / BytesIO)

    Returns:
        Extracted text as a single string, pages joined by newlines.
        Returns empty string on failure (never raises).
    """
    text = _try_pdfplumber(file_source)
    if text and text.strip():
        return _post_process(text)

    logger.warning("pdfplumber extraction returned empty — trying PyPDF2 fallback.")
    text = _try_pypdf2(file_source)
    if text and text.strip():
        return _post_process(text)

    logger.error("Both PDF extractors returned empty text.")
    return ""


# pdfplumber (primary) 

def _try_pdfplumber(file_source) -> str:
    try:
        import pdfplumber
    except ImportError:
        logger.debug("pdfplumber not installed — skipping.")
        return ""

    try:
        buf = _to_bytes_io(file_source)
        pages_text = []
        with pdfplumber.open(buf) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pages_text.append(page_text)
        return "\n".join(pages_text)
    except Exception as e:
        logger.warning(f"pdfplumber failed: {e}")
        return ""


# PyPDF2 (fallback) 

def _try_pypdf2(file_source) -> str:
    try:
        import PyPDF2
    except ImportError:
        logger.debug("PyPDF2 not installed — skipping.")
        return ""

    try:
        buf = _to_bytes_io(file_source)
        reader = PyPDF2.PdfReader(buf)
        pages_text = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                pages_text.append(page_text)
        return "\n".join(pages_text)
    except Exception as e:
        logger.warning(f"PyPDF2 failed: {e}")
        return ""


# Helpers

def _to_bytes_io(source) -> io.BytesIO:
    """
    Normalise various input types to a BytesIO buffer.
    This allows both extractors to seek back to the start without
    the caller needing to reset the stream themselves.
    """
    if isinstance(source, (bytes, bytearray)):
        return io.BytesIO(source)

    if isinstance(source, str):
        with open(source, "rb") as f:
            return io.BytesIO(f.read())

    # File-like object (Flask FileStorage, BytesIO, etc.)
    if hasattr(source, "read"):
        data = source.read()
        if hasattr(source, "seek"):
            source.seek(0)  # reset for any subsequent reads by the caller
        return io.BytesIO(data)

    raise TypeError(f"Unsupported PDF source type: {type(source)}")


def _post_process(text: str) -> str:
    """
    Light cleanup after extraction:
      - Collapse runs of 3+ blank lines into 2
      - Strip leading/trailing whitespace
    Keeps paragraph structure intact for entity_extractor.
    """
    import re
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()