from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.processing_task import ProcessingTask
from app.models.user import User


class TaskService:
    def create_task(self, db: Session, current_user: User, *, task_type: str, message: str) -> ProcessingTask:
        task = ProcessingTask(
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            task_type=task_type,
            status="pending",
            progress=0.0,
            message=message,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    def update_task(
        self,
        db: Session,
        *,
        task_id: str,
        status: str,
        progress: float,
        message: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        error_message: str | None = None,
        celery_task_id: str | None = None,
    ) -> ProcessingTask:
        task = db.get(ProcessingTask, task_id)
        if task is None:
            raise AppException("Task not found.", status_code=404, error_code="task_not_found")

        task.status = status
        task.progress = progress
        task.message = message
        task.resource_type = resource_type
        task.resource_id = resource_id
        task.error_message = error_message
        if celery_task_id:
            task.celery_task_id = celery_task_id
        db.commit()
        db.refresh(task)
        return task

    def get_task(self, db: Session, organization_id: str, task_id: str) -> ProcessingTask:
        task = db.scalar(
            select(ProcessingTask).where(
                ProcessingTask.id == task_id,
                ProcessingTask.organization_id == organization_id,
            )
        )
        if task is None:
            raise AppException("Task not found.", status_code=404, error_code="task_not_found")
        return task

