from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_analysis_service, get_current_user, get_task_service
from app.core.exceptions import AppException
from app.models.analysis_result import AnalysisResult
from app.models.user import User
from app.schemas.analysis import AnalysisResponse, AnalyzeRequest, AnalysisTaskCreateResponse
from app.services.analysis import AnalysisService
from app.services.dispatch import dispatch_analysis_task
from app.services.tasks import TaskService


router = APIRouter(tags=["Analysis"])


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_resume(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    analysis_service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisResult:
    return await run_in_threadpool(analysis_service.create_analysis_result, db, current_user, payload)


@router.post("/analyze/submit", response_model=AnalysisTaskCreateResponse)
async def submit_analysis_task(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
) -> AnalysisTaskCreateResponse:
    task = task_service.create_task(
        db,
        current_user=current_user,
        task_type="analysis",
        message="Queued for analysis",
    )
    celery_result = dispatch_analysis_task(task.id, current_user.id, payload.model_dump())
    task_service.update_task(
        db,
        task_id=task.id,
        status="queued",
        progress=5.0,
        message="Submitted to worker queue",
        celery_task_id=getattr(celery_result, "id", None),
    )
    task = task_service.get_task(db, current_user.organization_id, task.id)
    return AnalysisTaskCreateResponse(task_id=task.id, status=task.status)


@router.get("/results/{result_id}", response_model=AnalysisResponse)
def get_result(
    result_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalysisResult:
    result = db.scalar(
        select(AnalysisResult).where(
            AnalysisResult.id == result_id,
            AnalysisResult.organization_id == current_user.organization_id,
        )
    )
    if result is None:
        raise AppException("Analysis result not found.", status_code=404, error_code="analysis_not_found")
    return result
