import logging
import io
from typing import Union

logger = logging.getLogger(__name__)


def extract_text_from_docx(file_source: Union[str, bytes, io.IOBase]) -> str:
    """
    Extract plain text from a DOCX file.

    Args:
        file_source: One of —
            - A file path string (e.g. "/tmp/resume.docx")
            - Raw bytes of the DOCX file
            - A file-like object (e.g. Flask's FileStorage / BytesIO)

    Returns:
        Extracted text as a single string.
        Returns empty string on failure (never raises).
    """
    try:
        from docx import Document
    except ImportError:
        logger.error(
            "python-docx is not installed. Run: pip install python-docx"
        )
        return ""

    try:
        buf = _to_bytes_io(file_source)
        doc = Document(buf)
        parts = []

        # Paragraphs 
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)

        # Tables (skills grids, two-column layouts, etc.) 
        for table in doc.tables:
            for row in table.rows:
                row_cells = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_cells.append(cell_text)
                if row_cells:
                    parts.append("  |  ".join(row_cells))

        if not parts:
            logger.warning("python-docx extracted no text from the document.")
            return ""

        return _post_process("\n".join(parts))

    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""


# Helpers 
def _to_bytes_io(source) -> io.BytesIO:
    """Normalise various input types to a seekable BytesIO buffer."""
    if isinstance(source, (bytes, bytearray)):
        return io.BytesIO(source)

    if isinstance(source, str):
        with open(source, "rb") as f:
            return io.BytesIO(f.read())

    if hasattr(source, "read"):
        data = source.read()
        if hasattr(source, "seek"):
            source.seek(0)
        return io.BytesIO(data)

    raise TypeError(f"Unsupported DOCX source type: {type(source)}")


def _post_process(text: str) -> str:
    """Collapse excess blank lines, strip whitespace."""
    import re
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()