from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_job_service, get_resume_service, require_roles
from app.core.exceptions import AppException
from app.models.job_posting import JobPosting
from app.models.user import User
from app.schemas.job import JobPostingCreateRequest, JobPostingResponse, JobRecommendationResponse
from app.services.jobs import JobService
from app.services.resume import ResumeService


router = APIRouter(tags=["Jobs"])


@router.post("/jobs", response_model=JobPostingResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobPostingCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "recruiter")),
    job_service: JobService = Depends(get_job_service),
) -> JobPostingResponse:
    job = job_service.create_job_posting(
        db,
        current_user=current_user,
        title=payload.title,
        location=payload.location,
        raw_text=payload.raw_text,
    )
    return JobPostingResponse.model_validate(job)


@router.get("/jobs", response_model=list[JobPostingResponse])
def list_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[JobPostingResponse]:
    jobs = db.scalars(
        select(JobPosting).where(JobPosting.organization_id == current_user.organization_id)
    ).all()
    return [JobPostingResponse.model_validate(job) for job in jobs]


@router.get("/recommendations/jobs/{resume_id}", response_model=list[JobRecommendationResponse])
def recommend_jobs(
    resume_id: str,
    resume_version_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
    job_service: JobService = Depends(get_job_service),
) -> list[JobRecommendationResponse]:
    if resume_version_id is None:
        resume_version = resume_service.latest_version(db, current_user.organization_id, resume_id)
    else:
        resume = resume_service.get_resume(db, current_user.organization_id, resume_id)
        resume_version = next((version for version in resume.versions if version.id == resume_version_id), None)
        if resume_version is None:
            raise AppException("Resume version not found.", status_code=404, error_code="resume_version_not_found")
    recommendations = job_service.recommend_jobs(
        db,
        organization_id=current_user.organization_id,
        resume_version=resume_version,
        top_k=5,
    )
    return [JobRecommendationResponse.model_validate(item) for item in recommendations]
