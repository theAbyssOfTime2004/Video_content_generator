"""
Pydantic schemas for API request/response validation
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator
from .models import VideoStatus


class VideoCreate(BaseModel):
    """Schema for creating a new video"""

    pdf_name: str = Field(..., min_length=1, max_length=255)
    user_id: Optional[str] = Field(None, max_length=100)
    video_duration: int = Field(50, ge=10, le=300)
    playback_speed: float = Field(1.5, ge=0.5, le=2.0)
    max_pdf_pages: int = Field(10, ge=1, le=100)

    class Config:
        schema_extra = {
            "example": {
                "pdf_name": "document.pdf",
                "user_id": "user123",
                "video_duration": 50,
                "playback_speed": 1.5,
                "max_pdf_pages": 10
            }
        }


class VideoUpdate(BaseModel):
    """Schema for updating video status"""

    status: Optional[VideoStatus] = None
    error_message: Optional[str] = None
    error_details: Optional[str] = None
    video_url: Optional[str] = None
    final_video_url: Optional[str] = None
    processing_time_seconds: Optional[float] = None
    brainrot_text: Optional[str] = None

    class Config:
        use_enum_values = True


class VideoResponse(BaseModel):
    """Schema for video response"""

    id: str
    user_id: Optional[str]
    pdf_name: str
    status: str
    error_message: Optional[str]
    final_video_url: Optional[str]
    processing_time_seconds: Optional[float]
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        orm_mode = True
        schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "user_id": "user123",
                "pdf_name": "document.pdf",
                "status": "completed",
                "error_message": None,
                "final_video_url": "https://storage.example.com/video.mp4",
                "processing_time_seconds": 45.2,
                "created_at": "2024-01-01T12:00:00",
                "completed_at": "2024-01-01T12:00:45"
            }
        }


class VideoList(BaseModel):
    """Schema for list of videos"""

    total: int
    videos: list[VideoResponse]

    class Config:
        schema_extra = {
            "example": {
                "total": 2,
                "videos": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "pdf_name": "document.pdf",
                        "status": "completed",
                    }
                ]
            }
        }


class TaskStatus(BaseModel):
    """Schema for Celery task status"""

    task_id: str
    status: str
    progress: Optional[int] = Field(None, ge=0, le=100)
    current_step: Optional[str] = None
    result: Optional[dict] = None
    error: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "task_id": "abc123",
                "status": "PROCESSING",
                "progress": 60,
                "current_step": "Generating subtitles",
                "result": None,
                "error": None
            }
        }


__all__ = [
    "VideoCreate",
    "VideoUpdate",
    "VideoResponse",
    "VideoList",
    "TaskStatus",
]
