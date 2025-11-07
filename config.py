"""
Configuration management for Brainrot Video Generator
Loads settings from environment variables with sensible defaults
"""
import os
from typing import Optional
from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # ===================================
    # API KEYS
    # ===================================
    groq_api_key: str = Field(..., env="GROQ_API_KEY")

    # ===================================
    # YOUTUBE CONFIGURATION
    # ===================================
    youtube_playlist_url: str = Field(
        ...,
        env="YOUTUBE_PLAYLIST_URL"
    )

    # ===================================
    # APPLICATION SETTINGS
    # ===================================
    max_pdf_pages: int = Field(10, env="MAX_PDF_PAGES", ge=1, le=100)
    default_video_duration: int = Field(50, env="DEFAULT_VIDEO_DURATION", ge=10, le=300)
    default_playback_speed: float = Field(1.5, env="DEFAULT_PLAYBACK_SPEED", ge=0.5, le=2.0)
    whisper_model_size: str = Field("base", env="WHISPER_MODEL_SIZE")
    max_upload_size_mb: int = Field(50, env="MAX_UPLOAD_SIZE_MB", ge=1, le=500)

    # ===================================
    # DATABASE CONFIGURATION
    # ===================================
    database_url: str = Field(
        "sqlite:///./brainrot.db",
        env="DATABASE_URL"
    )

    # ===================================
    # REDIS CONFIGURATION
    # ===================================
    redis_url: str = Field("redis://localhost:6379/0", env="REDIS_URL")

    # ===================================
    # CELERY CONFIGURATION
    # ===================================
    celery_broker_url: str = Field("redis://localhost:6379/0", env="CELERY_BROKER_URL")
    celery_result_backend: str = Field("redis://localhost:6379/1", env="CELERY_RESULT_BACKEND")

    # ===================================
    # STORAGE CONFIGURATION (MinIO)
    # ===================================
    minio_endpoint: str = Field("localhost:9000", env="MINIO_ENDPOINT")
    minio_access_key: str = Field("minioadmin", env="MINIO_ACCESS_KEY")
    minio_secret_key: str = Field("minioadmin123", env="MINIO_SECRET_KEY")
    minio_bucket_name: str = Field("brainrot-videos", env="MINIO_BUCKET_NAME")
    minio_secure: bool = Field(False, env="MINIO_SECURE")

    # ===================================
    # LLM CONFIGURATION
    # ===================================
    llm_temperature: float = Field(0.7, env="LLM_TEMPERATURE", ge=0.0, le=2.0)
    llm_model_name: str = Field("llama3-70b-8192", env="LLM_MODEL_NAME")
    llm_max_tokens: int = Field(2048, env="LLM_MAX_TOKENS", ge=256, le=8192)

    # ===================================
    # LOGGING
    # ===================================
    log_level: str = Field("INFO", env="LOG_LEVEL")
    log_format: str = Field("json", env="LOG_FORMAT")
    log_file_path: str = Field("logs/app.log", env="LOG_FILE_PATH")

    # ===================================
    # MONITORING
    # ===================================
    prometheus_port: int = Field(9090, env="PROMETHEUS_PORT")
    grafana_port: int = Field(3000, env="GRAFANA_PORT")

    # ===================================
    # API SETTINGS
    # ===================================
    api_host: str = Field("0.0.0.0", env="API_HOST")
    api_port: int = Field(8000, env="API_PORT")
    streamlit_port: int = Field(8501, env="STREAMLIT_PORT")

    # ===================================
    # ENVIRONMENT
    # ===================================
    environment: str = Field("development", env="ENVIRONMENT")
    debug: bool = Field(True, env="DEBUG")

    @validator("whisper_model_size")
    def validate_whisper_model(cls, v):
        """Validate Whisper model size"""
        valid_models = ["tiny", "base", "small", "medium", "large"]
        if v not in valid_models:
            raise ValueError(f"Whisper model must be one of {valid_models}")
        return v

    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level"""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v = v.upper()
        if v not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


class Constants:
    """Application constants that don't come from environment"""

    # File paths
    TEMP_DIR = "/tmp/brainrot"
    UPLOAD_DIR = "/app/uploads"
    OUTPUT_DIR = "/app/outputs"
    LOG_DIR = "logs"

    # Video settings
    VIDEO_CODEC = "libx264"
    AUDIO_CODEC = "aac"
    VIDEO_FORMAT = "mp4"
    AUDIO_FORMAT = "mp3"
    SUBTITLE_FORMAT = "srt"

    # Subtitle styling
    SUBTITLE_FONT = "DejaVu-Sans"
    SUBTITLE_FONT_SIZE = 40
    SUBTITLE_COLOR = "white"
    SUBTITLE_STROKE_COLOR = "black"
    SUBTITLE_STROKE_WIDTH = 1
    SUBTITLE_POSITION_Y = 0.85  # 85% down from top

    # File extensions
    ALLOWED_UPLOAD_EXTENSIONS = {".pdf"}
    ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}
    ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a"}

    # Processing limits
    MAX_VIDEO_LENGTH_SECONDS = 300
    MIN_VIDEO_LENGTH_SECONDS = 5
    MAX_RETRIES = 3
    RETRY_DELAY_SECONDS = 2

    # Cache TTL (seconds)
    PLAYLIST_CACHE_TTL = 3600  # 1 hour
    LLM_CACHE_TTL = 86400  # 24 hours
    WHISPER_MODEL_CACHE_TTL = 604800  # 7 days

    # Brainrot prompt template
    BRAINROT_PROMPT_TEMPLATE = (
        "Transform the following text into a meme-filled brainrot version in **English only**. "
        "Strictly avoid Vietnamese words, names, or phrases. If any non-English words appear, replace them with relevant English equivalents. "
        "Keep it short, chaotic, but still understandable. "
        "Make it exaggerated and full of meme energy, using words like 'skibidi', 'mango', 'pizza', 'rizz', 'blox fruit', 'fortnite', 'sheeeesh', "
        "'oi oi oi', 'baka', 'gyat', 'what the hellll', and other fun slang. "
        "It **does not need to include all content**, but it must be **funny, short, and purely in English**. "
        "Do not use punctuation or special symbols. "
        "Do **not** say 'Here is the transformed text' "
        "**Return only the transformed text, nothing else.** "
        "Here is the text to transform: {text}"
    )

    # yt-dlp options
    YTDLP_FORMAT = 'bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]'

    # Processing status
    STATUS_PENDING = "pending"
    STATUS_PROCESSING = "processing"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"


# Create global settings instance
try:
    settings = Settings()
except Exception as e:
    # Fallback for development without .env
    print(f"Warning: Could not load settings from .env: {e}")
    print("Using default settings for development")
    settings = None

# Export both
__all__ = ["settings", "Settings", "Constants"]
