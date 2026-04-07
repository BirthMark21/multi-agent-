"""Celery application for async task processing."""
from celery import Celery
import structlog

from config.settings import settings

logger = structlog.get_logger()

# Create Celery app
celery_app = Celery(
    "research_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    task_soft_time_limit=3300,  # 55 minutes soft limit
    worker_prefetch_multiplier=1,  # One task at a time
    worker_max_tasks_per_child=50,  # Restart worker after 50 tasks
)

logger.info("celery_app_configured", broker=settings.CELERY_BROKER_URL)
