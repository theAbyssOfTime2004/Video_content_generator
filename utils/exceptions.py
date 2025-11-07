"""
Custom exceptions for Brainrot Video Generator
Provides specific error types for different failure scenarios
"""


class BrainrotException(Exception):
    """Base exception for all Brainrot errors"""

    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def __str__(self):
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class PDFProcessingError(BrainrotException):
    """Raised when PDF processing fails"""

    pass


class VideoProcessingError(BrainrotException):
    """Raised when video processing fails"""

    pass


class AudioProcessingError(BrainrotException):
    """Raised when audio processing fails"""

    pass


class SubtitleGenerationError(BrainrotException):
    """Raised when subtitle generation fails"""

    pass


class LLMError(BrainrotException):
    """Raised when LLM API calls fail"""

    pass


class StorageError(BrainrotException):
    """Raised when storage operations fail"""

    pass


class ValidationError(BrainrotException):
    """Raised when input validation fails"""

    pass


class YouTubeDownloadError(BrainrotException):
    """Raised when YouTube download fails"""

    pass


class ConfigurationError(BrainrotException):
    """Raised when configuration is invalid"""

    pass


class DatabaseError(BrainrotException):
    """Raised when database operations fail"""

    pass


__all__ = [
    "BrainrotException",
    "PDFProcessingError",
    "VideoProcessingError",
    "AudioProcessingError",
    "SubtitleGenerationError",
    "LLMError",
    "StorageError",
    "ValidationError",
    "YouTubeDownloadError",
    "ConfigurationError",
    "DatabaseError",
]
