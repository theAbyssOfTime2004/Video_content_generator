"""
Database models using SQLAlchemy ORM
"""
import uuid
import enum
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, Enum, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from .database import Base


class VideoStatus(str, enum.Enum):
    """Video processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Video(Base):
    """Video generation record"""

    __tablename__ = "videos"

    # Primary key
    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True
    )

    # User identification (optional, for future auth)
    user_id = Column(String(100), nullable=True, index=True)

    # Input information
    pdf_name = Column(String(255), nullable=False)
    pdf_size_bytes = Column(Integer, nullable=True)
    pdf_pages = Column(Integer, nullable=True)

    # Processing parameters
    video_duration = Column(Integer, default=50)  # seconds
    playback_speed = Column(Float, default=1.5)
    max_pdf_pages = Column(Integer, default=10)

    # Generated content
    brainrot_text = Column(Text, nullable=True)
    brainrot_text_length = Column(Integer, nullable=True)

    # Status tracking
    status = Column(Enum(VideoStatus), default=VideoStatus.PENDING, index=True)
    error_message = Column(Text, nullable=True)
    error_details = Column(Text, nullable=True)  # JSON string

    # File paths/URLs
    video_url = Column(String(500), nullable=True)
    audio_url = Column(String(500), nullable=True)
    subtitle_url = Column(String(500), nullable=True)
    final_video_url = Column(String(500), nullable=True)

    # Storage paths (MinIO object names)
    video_storage_path = Column(String(500), nullable=True)
    audio_storage_path = Column(String(500), nullable=True)
    subtitle_storage_path = Column(String(500), nullable=True)
    final_video_storage_path = Column(String(500), nullable=True)

    # Processing metrics
    processing_time_seconds = Column(Float, nullable=True)
    pdf_extraction_time = Column(Float, nullable=True)
    llm_generation_time = Column(Float, nullable=True)
    tts_generation_time = Column(Float, nullable=True)
    video_download_time = Column(Float, nullable=True)
    subtitle_generation_time = Column(Float, nullable=True)
    video_composition_time = Column(Float, nullable=True)

    # Celery task tracking
    celery_task_id = Column(String(100), nullable=True, index=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Flags
    is_deleted = Column(Boolean, default=False)
    is_public = Column(Boolean, default=False)

    def __repr__(self):
        return f"<Video(id={self.id}, status={self.status}, pdf={self.pdf_name})>"

    def to_dict(self):
        """Convert model to dictionary"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "pdf_name": self.pdf_name,
            "status": self.status.value if self.status else None,
            "error_message": self.error_message,
            "final_video_url": self.final_video_url,
            "processing_time_seconds": self.processing_time_seconds,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


__all__ = ["Video", "VideoStatus"]
