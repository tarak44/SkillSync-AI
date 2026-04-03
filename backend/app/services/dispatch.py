from app.core.config import get_settings
from app.workers.tasks import index_resume_version, run_analysis_task


settings = get_settings()


def dispatch_index_resume_version(version_id: str) -> None:
    if settings.celery_task_always_eager:
        index_resume_version.delay(version_id)
        return

    try:
        index_resume_version.delay(version_id)
    except Exception:
        index_resume_version(version_id)


def dispatch_analysis_task(task_id: str, user_id: str, payload: dict):
    if settings.celery_task_always_eager:
        return run_analysis_task.delay(task_id, user_id, payload)

    try:
        return run_analysis_task.delay(task_id, user_id, payload)
    except Exception:
        class Result:
            id = f"local-{task_id}"

        run_analysis_task(task_id, user_id, payload)
        return Result()
