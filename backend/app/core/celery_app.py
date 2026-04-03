from celery import Celery

from app.core.config import get_settings


settings = get_settings()

celery_app = Celery(
    "skillsync_ai",
    broker=settings.celery_broker_url or settings.redis_url or "redis://localhost:6379/0",
    backend=settings.celery_result_backend or settings.redis_url or "redis://localhost:6379/1",
)
celery_app.conf.update(
    task_always_eager=settings.celery_task_always_eager,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
)
