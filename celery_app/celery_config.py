"""
Celery configuration and initialization
"""
from celery import Celery
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

# Initialize Celery app
celery_app = Celery(
    "brainrot",
    broker=settings.celery_broker_url if settings else "redis://localhost:6379/0",
    backend=settings.celery_result_backend if settings else "redis://localhost:6379/1",
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=1800,  # 30 minutes
    task_soft_time_limit=1500,  # 25 minutes
    worker_prefetch_multiplier=1,  # Process one task at a time
    worker_max_tasks_per_child=50,  # Restart worker after 50 tasks (prevent memory leaks)
    result_expires=3600,  # Results expire after 1 hour
    task_acks_late=True,  # Acknowledge task after completion
    task_reject_on_worker_lost=True,
)

# Auto-discover tasks
celery_app.autodiscover_tasks(['celery_app'])

logger.info("Celery app initialized")

__all__ = ["celery_app"]
