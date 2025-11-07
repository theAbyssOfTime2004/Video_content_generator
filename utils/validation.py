"""
File validation and sanitization utilities
Ensures uploaded files are safe and meet requirements
"""
import os
import re
from pathlib import Path
from typing import Optional, Tuple
import filetype
from config import Constants, settings
from .exceptions import ValidationError
from .logger import get_logger

logger = get_logger(__name__)


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal and injection attacks

    Args:
        filename: Original filename

    Returns:
        Sanitized filename safe for filesystem operations
    """
    # Remove directory components
    filename = os.path.basename(filename)

    # Remove or replace dangerous characters
    filename = re.sub(r'[^\w\s\-\.]', '', filename)

    # Remove leading dots (hidden files)
    filename = filename.lstrip('.')

    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255 - len(ext)] + ext

    # Ensure filename is not empty
    if not filename:
        filename = "unnamed_file"

    logger.debug(f"Sanitized filename: {filename}")
    return filename


def validate_file_size(file_path: str, max_size_mb: Optional[int] = None) -> bool:
    """
    Validate file size

    Args:
        file_path: Path to file
        max_size_mb: Maximum allowed size in MB (default from config)

    Returns:
        True if valid

    Raises:
        ValidationError: If file is too large
    """
    max_size = max_size_mb or (settings.max_upload_size_mb if settings else 50)
    max_bytes = max_size * 1024 * 1024

    file_size = os.path.getsize(file_path)

    if file_size > max_bytes:
        raise ValidationError(
            f"File too large: {file_size / 1024 / 1024:.2f}MB (max: {max_size}MB)",
            {"file_size": file_size, "max_size": max_bytes}
        )

    if file_size == 0:
        raise ValidationError("File is empty", {"file_path": file_path})

    logger.debug(f"File size OK: {file_size / 1024 / 1024:.2f}MB")
    return True


def validate_file_type(file_path: str, allowed_types: set) -> Tuple[bool, str]:
    """
    Validate file type using magic bytes (not just extension)

    Args:
        file_path: Path to file
        allowed_types: Set of allowed extensions (e.g., {'.pdf', '.mp4'})

    Returns:
        Tuple of (is_valid, detected_mime_type)

    Raises:
        ValidationError: If file type is not allowed
    """
    # Check extension first
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()

    if ext not in allowed_types:
        raise ValidationError(
            f"File extension not allowed: {ext}",
            {"allowed": list(allowed_types), "received": ext}
        )

    # Verify actual file type using magic bytes
    kind = filetype.guess(file_path)

    if kind is None:
        logger.warning(f"Could not determine file type for {file_path}")
        # Allow it but log warning
        return True, "unknown"

    detected_mime = kind.mime
    logger.debug(f"Detected MIME type: {detected_mime}")

    # Validate MIME type matches extension
    expected_mimes = {
        '.pdf': ['application/pdf'],
        '.mp4': ['video/mp4'],
        '.mp3': ['audio/mpeg'],
        '.wav': ['audio/wav', 'audio/x-wav'],
        '.avi': ['video/x-msvideo'],
        '.mov': ['video/quicktime'],
    }

    if ext in expected_mimes:
        if detected_mime not in expected_mimes[ext]:
            raise ValidationError(
                f"File type mismatch: extension {ext} but detected {detected_mime}",
                {"extension": ext, "detected": detected_mime}
            )

    return True, detected_mime


def validate_pdf(file_path: str) -> bool:
    """
    Validate PDF file specifically

    Args:
        file_path: Path to PDF file

    Returns:
        True if valid

    Raises:
        ValidationError: If validation fails
    """
    # Validate size
    validate_file_size(file_path)

    # Validate type
    validate_file_type(file_path, Constants.ALLOWED_UPLOAD_EXTENSIONS)

    # Additional PDF-specific checks
    try:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        num_pages = len(reader.pages)

        if num_pages == 0:
            raise ValidationError("PDF has no pages", {"file_path": file_path})

        logger.info(f"PDF validation passed: {num_pages} pages")
        return True

    except Exception as e:
        raise ValidationError(
            f"Invalid PDF file: {str(e)}",
            {"file_path": file_path, "error": str(e)}
        )


def validate_file(
    file_path: str,
    allowed_extensions: Optional[set] = None,
    max_size_mb: Optional[int] = None
) -> bool:
    """
    General file validation

    Args:
        file_path: Path to file
        allowed_extensions: Set of allowed extensions
        max_size_mb: Maximum file size in MB

    Returns:
        True if valid

    Raises:
        ValidationError: If validation fails
    """
    if not os.path.exists(file_path):
        raise ValidationError(f"File not found: {file_path}")

    if not os.path.isfile(file_path):
        raise ValidationError(f"Not a file: {file_path}")

    validate_file_size(file_path, max_size_mb)

    if allowed_extensions:
        validate_file_type(file_path, allowed_extensions)

    logger.info(f"File validation passed: {file_path}")
    return True


def validate_video_duration(duration: int) -> bool:
    """
    Validate video duration is within acceptable range

    Args:
        duration: Duration in seconds

    Returns:
        True if valid

    Raises:
        ValidationError: If duration is invalid
    """
    if duration < Constants.MIN_VIDEO_LENGTH_SECONDS:
        raise ValidationError(
            f"Video too short: {duration}s (min: {Constants.MIN_VIDEO_LENGTH_SECONDS}s)"
        )

    if duration > Constants.MAX_VIDEO_LENGTH_SECONDS:
        raise ValidationError(
            f"Video too long: {duration}s (max: {Constants.MAX_VIDEO_LENGTH_SECONDS}s)"
        )

    return True


__all__ = [
    "sanitize_filename",
    "validate_file_size",
    "validate_file_type",
    "validate_pdf",
    "validate_file",
    "validate_video_duration",
]
