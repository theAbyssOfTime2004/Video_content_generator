"""Celery application and tasks"""

from .celery_config import celery_app
from .tasks import process_video_task

__all__ = ["celery_app", "process_video_task"]
