from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException
from app.models.analysis_result import AnalysisResult
from app.models.resume import Resume, ResumeVersion
from app.models.user import User
from app.utils.text import extract_skills


class ResumeService:
    def upload_resume_version(
        self,
        db: Session,
        *,
        current_user: User,
        filename: str,
        extracted_text: str,
        title: str | None = None,
        resume_id: str | None = None,
    ) -> tuple[Resume, ResumeVersion]:
        if resume_id:
            resume = db.scalar(
                select(Resume).where(
                    Resume.id == resume_id,
                    Resume.organization_id == current_user.organization_id,
                )
            )
            if resume is None:
                raise AppException("Resume not found.", status_code=404, error_code="resume_not_found")
            next_version = resume.latest_version_number + 1
            if title:
                resume.title = title
            resume.latest_version_number = next_version
        else:
            resume = Resume(
                organization_id=current_user.organization_id,
                owner_id=current_user.id,
                title=title or filename,
                latest_version_number=1,
            )
            db.add(resume)
            db.flush()
            next_version = 1

        version = ResumeVersion(
            resume_id=resume.id,
            organization_id=current_user.organization_id,
            uploaded_by_id=current_user.id,
            version_number=next_version,
            filename=filename,
            raw_text=extracted_text,
            extracted_skills=sorted(extract_skills(extracted_text)),
        )
        db.add(version)
        db.commit()
        db.refresh(resume)
        db.refresh(version)
        return resume, version

    def get_resume(self, db: Session, organization_id: str, resume_id: str) -> Resume:
        resume = db.scalar(
            select(Resume)
            .options(selectinload(Resume.versions))
            .where(Resume.id == resume_id, Resume.organization_id == organization_id)
        )
        if resume is None:
            raise AppException("Resume not found.", status_code=404, error_code="resume_not_found")
        return resume

    def latest_version(self, db: Session, organization_id: str, resume_id: str) -> ResumeVersion:
        version = db.scalar(
            select(ResumeVersion)
            .join(Resume, Resume.id == ResumeVersion.resume_id)
            .where(Resume.id == resume_id, Resume.organization_id == organization_id)
            .order_by(desc(ResumeVersion.version_number))
        )
        if version is None:
            raise AppException("Resume version not found.", status_code=404, error_code="resume_version_not_found")
        return version

    def search_resumes(
        self,
        db: Session,
        *,
        organization_id: str,
        skills: list[str],
        min_score: float | None,
        keyword: str | None,
    ) -> list[dict]:
        resumes = db.scalars(
            select(Resume)
            .options(selectinload(Resume.versions), selectinload(Resume.analyses))
            .where(Resume.organization_id == organization_id)
        ).all()

        results: list[dict] = []
        keyword_lower = keyword.lower() if keyword else None

        for resume in resumes:
            latest_version = max(resume.versions, key=lambda item: item.version_number, default=None)
            latest_analysis = max(resume.analyses, key=lambda item: item.created_at, default=None)
            if latest_version is None:
                continue

            if skills and not set(skills).issubset(set(latest_version.extracted_skills)):
                continue

            if keyword_lower and keyword_lower not in latest_version.raw_text.lower():
                continue

            latest_score = latest_analysis.adjusted_score if latest_analysis else None
            if min_score is not None and (latest_score is None or latest_score < min_score):
                continue

            results.append(
                {
                    "resume_id": resume.id,
                    "title": resume.title,
                    "owner_id": resume.owner_id,
                    "latest_version_number": resume.latest_version_number,
                    "latest_score": latest_score,
                    "extracted_skills": latest_version.extracted_skills,
                }
            )

        return results

    def compare_resume_history(self, db: Session, organization_id: str, resume_id: str) -> list[AnalysisResult]:
        analyses = db.scalars(
            select(AnalysisResult)
            .where(
                AnalysisResult.organization_id == organization_id,
                AnalysisResult.resume_id == resume_id,
            )
            .order_by(AnalysisResult.created_at.asc())
        ).all()
        return analyses

