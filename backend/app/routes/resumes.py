from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_resume_service
from app.models.user import User
from app.schemas.resume import (
    ResumeComparisonPoint,
    ResumeResponse,
    ResumeSearchResponse,
    ResumeUploadResponse,
    ResumeVersionResponse,
)
from app.services.document_parser import extract_text_from_upload
from app.services.dispatch import dispatch_index_resume_version
from app.services.resume import ResumeService


router = APIRouter(tags=["Resumes"])


@router.post("/upload-resume", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    resume_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> ResumeUploadResponse:
    extracted_text = await extract_text_from_upload(file)
    resume, version = resume_service.upload_resume_version(
        db,
        current_user=current_user,
        filename=file.filename or "resume.txt",
        extracted_text=extracted_text,
        title=title,
        resume_id=resume_id,
    )
    dispatch_index_resume_version(version.id)
    return ResumeUploadResponse(
        resume=ResumeResponse.model_validate(resume),
        version=ResumeVersionResponse.model_validate(version),
        extracted_text=version.raw_text,
    )


@router.get("/resumes/search", response_model=list[ResumeSearchResponse])
def search_resumes(
    skills: str | None = Query(default=None),
    min_score: float | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> list[ResumeSearchResponse]:
    parsed_skills = [skill.strip().lower() for skill in skills.split(",")] if skills else []
    rows = resume_service.search_resumes(
        db,
        organization_id=current_user.organization_id,
        skills=parsed_skills,
        min_score=min_score,
        keyword=keyword,
    )
    return [ResumeSearchResponse.model_validate(row) for row in rows]


@router.get("/resumes/{resume_id}/versions", response_model=list[ResumeVersionResponse])
def list_versions(
    resume_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> list[ResumeVersionResponse]:
    resume = resume_service.get_resume(db, current_user.organization_id, resume_id)
    versions = sorted(resume.versions, key=lambda item: item.version_number)
    return [ResumeVersionResponse.model_validate(version) for version in versions]


@router.get("/resumes/{resume_id}/compare", response_model=list[ResumeComparisonPoint])
def compare_resume_history(
    resume_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeService = Depends(get_resume_service),
) -> list[ResumeComparisonPoint]:
    analyses = resume_service.compare_resume_history(db, current_user.organization_id, resume_id)
    return [
        ResumeComparisonPoint(
            analysis_id=analysis.id,
            version_number=analysis.resume_version.version_number,
            job_title=analysis.job_posting.title,
            match_score=analysis.match_score,
            adjusted_score=analysis.adjusted_score,
            created_at=analysis.created_at,
        )
        for analysis in analyses
    ]
