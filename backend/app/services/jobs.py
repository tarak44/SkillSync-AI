from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.job_posting import JobPosting
from app.models.resume import ResumeVersion
from app.models.user import User
from app.services.matching import SemanticMatcher
from app.services.vector_store import VectorStore
from app.utils.text import extract_skills


class JobService:
    def __init__(self, matcher: SemanticMatcher, vector_store: VectorStore):
        self.matcher = matcher
        self.vector_store = vector_store

    def create_job_posting(self, db: Session, current_user: User, *, title: str, location: str | None, raw_text: str) -> JobPosting:
        job = JobPosting(
            organization_id=current_user.organization_id,
            created_by_id=current_user.id,
            title=title,
            location=location,
            raw_text=raw_text,
            extracted_skills=sorted(extract_skills(raw_text)),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        self.vector_store.index(
            namespace=f"job-catalog:{current_user.organization_id}",
            texts=[job.raw_text],
            metadata=[{"job_id": job.id, "title": job.title, "location": job.location or ""}],
        )
        return job

    def get_job_posting(self, db: Session, organization_id: str, job_posting_id: str) -> JobPosting:
        job = db.scalar(
            select(JobPosting).where(
                JobPosting.id == job_posting_id,
                JobPosting.organization_id == organization_id,
            )
        )
        if job is None:
            raise AppException("Job posting not found.", status_code=404, error_code="job_not_found")
        return job

    def recommend_jobs(self, db: Session, *, organization_id: str, resume_version: ResumeVersion, top_k: int = 5) -> list[dict]:
        jobs = db.scalars(
            select(JobPosting).where(
                JobPosting.organization_id == organization_id,
                JobPosting.status == "active",
            )
        ).all()
        recommendations: list[dict] = []

        for job in jobs:
            analysis = self.matcher.analyze(
                resume_id=resume_version.id,
                resume_text=resume_version.raw_text,
                job_id=job.id,
                job_text=job.raw_text,
            )
            matched_skills = sorted(set(resume_version.extracted_skills) & set(job.extracted_skills))
            recommendations.append(
                {
                    "job_id": job.id,
                    "title": job.title,
                    "location": job.location,
                    "recommendation_score": analysis.match_score,
                    "matched_skills": matched_skills[:8],
                    "rationale": (
                        f"Ranked highly because semantic fit is {analysis.score_breakdown.semantic_similarity}% "
                        f"with strong overlap in {', '.join(matched_skills[:3]) or 'core capabilities'}."
                    ),
                }
            )

        recommendations.sort(key=lambda item: item["recommendation_score"], reverse=True)
        return recommendations[:top_k]

