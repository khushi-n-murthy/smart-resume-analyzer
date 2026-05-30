import os


def validate_uploaded_file(
    file,
    allowed_extensions: set,
    max_size_mb: int,
) -> str | None:
    """
    Validate a Flask FileStorage object.

    Args:
        file:               Flask FileStorage from request.files.
        allowed_extensions: Set of lowercase extensions without dots, e.g. {'pdf', 'docx'}.
        max_size_mb:        Maximum allowed file size in megabytes.

    Returns:
        None if the file is valid.
        An error message string if validation fails.
    """
    if not file or not file.filename:
        return "No file selected."

    filename = file.filename.lower()

    # Extension check 
    ext = _get_extension(filename)
    if ext not in allowed_extensions:
        allowed_str = ", ".join(sorted(allowed_extensions)).upper()
        return f"File type '.{ext}' is not allowed. Accepted types: {allowed_str}."

    # Size check
    size_error = _check_file_size(file, max_size_mb)
    if size_error:
        return size_error

    return None


def _get_extension(filename: str) -> str:
    """Return the lowercase extension of a filename without the leading dot."""
    _, ext = os.path.splitext(filename)
    return ext.lstrip(".").lower()


def _check_file_size(file, max_size_mb: int) -> str | None:
    """
    Check whether the file exceeds max_size_mb.

    Reads the stream length since Flask FileStorage doesn't expose
    a size attribute directly. Seeks back to 0 afterwards.
    """
    max_bytes = max_size_mb * 1024 * 1024

    try:
        file.seek(0, 2)          # seek to end
        size = file.tell()
        file.seek(0)             # reset for downstream reading
    except Exception:
        # If we can't seek, skip size validation rather than blocking the upload
        return None

    if size > max_bytes:
        actual_mb = round(size / (1024 * 1024), 1)
        return (
            f"File size {actual_mb} MB exceeds the {max_size_mb} MB limit. "
            "Please upload a smaller file."
        )

    return None