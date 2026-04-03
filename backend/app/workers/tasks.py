from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.dependencies import get_analysis_service, get_matcher, get_task_service
from app.core.database import SessionLocal
from app.models.resume import ResumeVersion
from app.models.user import User
from app.schemas.analysis import AnalyzeRequest


@celery_app.task(name="skillsync.index_resume_version")
def index_resume_version(version_id: str) -> None:
    db = SessionLocal()
    try:
        version = db.scalar(select(ResumeVersion).where(ResumeVersion.id == version_id))
        if version is None:
            return
        get_matcher().index_document(version.id, version.raw_text, "resume-version")
    finally:
        db.close()


@celery_app.task(name="skillsync.run_analysis_task")
def run_analysis_task(task_id: str, user_id: str, payload: dict) -> str:
    db = SessionLocal()
    task_service = get_task_service()
    try:
        user = db.scalar(select(User).where(User.id == user_id))
        if user is None:
            raise ValueError("User not found for analysis task")

        task_service.update_task(db, task_id=task_id, status="running", progress=25.0, message="Loading analysis context")
        analysis = get_analysis_service().create_analysis_result(db, user, AnalyzeRequest(**payload))
        task_service.update_task(
            db,
            task_id=task_id,
            status="completed",
            progress=100.0,
            message="Analysis completed",
            resource_type="analysis_result",
            resource_id=analysis.id,
        )
        return analysis.id
    except Exception as exc:
        task_service.update_task(
            db,
            task_id=task_id,
            status="failed",
            progress=100.0,
            message="Analysis failed",
            error_message=str(exc),
        )
        raise
    finally:
        db.close()
