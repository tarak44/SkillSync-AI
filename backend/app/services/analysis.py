import logging
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.analysis_result import AnalysisResult
from app.models.job_posting import JobPosting
from app.models.resume import Resume, ResumeVersion
from app.models.user import User
from app.schemas.analysis import AnalyzeRequest
from app.services.cache import CacheBackend, cache_key_for
from app.services.feedback import FeedbackService
from app.services.matching import SemanticMatcher


logger = logging.getLogger("resume_matcher.analysis")


class AnalysisService:
    def __init__(self, matcher: SemanticMatcher, cache_backend: CacheBackend, feedback_service: FeedbackService):
        self.matcher = matcher
        self.cache_backend = cache_backend
        self.feedback_service = feedback_service
        self.settings = get_settings()

    def _cache_key(self, resume_version_id: str, job_posting_id: str) -> str:
        digest = sha256(f"{resume_version_id}:{job_posting_id}".encode("utf-8")).hexdigest()
        return cache_key_for("analysis", resume_version_id, job_posting_id, digest)

    def _resolve_resume_version(self, db: Session, organization_id: str, payload: AnalyzeRequest) -> tuple[Resume, ResumeVersion]:
        if payload.resume_version_id:
            version = db.scalar(
                select(ResumeVersion)
                .join(Resume, Resume.id == ResumeVersion.resume_id)
                .where(
                    ResumeVersion.id == payload.resume_version_id,
                    Resume.organization_id == organization_id,
                )
            )
            if version is None:
                raise AppException("Resume version not found.", status_code=404, error_code="resume_version_not_found")
            resume = version.resume
            return resume, version

        if not payload.resume_id:
            raise AppException("Either resume_id or resume_version_id must be supplied.", status_code=422, error_code="resume_reference_required")

        resume = db.scalar(
            select(Resume).where(
                Resume.id == payload.resume_id,
                Resume.organization_id == organization_id,
            )
        )
        if resume is None:
            raise AppException("Resume not found.", status_code=404, error_code="resume_not_found")

        version = db.scalar(
            select(ResumeVersion)
            .where(ResumeVersion.resume_id == resume.id)
            .order_by(ResumeVersion.version_number.desc())
        )
        if version is None:
            raise AppException("Resume version not found.", status_code=404, error_code="resume_version_not_found")
        return resume, version

    def create_analysis_result(self, db: Session, current_user: User, payload: AnalyzeRequest) -> AnalysisResult:
        resume, resume_version = self._resolve_resume_version(db, current_user.organization_id, payload)
        job_posting = db.scalar(
            select(JobPosting).where(
                JobPosting.id == payload.job_posting_id,
                JobPosting.organization_id == current_user.organization_id,
            )
        )
        if job_posting is None:
            raise AppException("Job posting not found.", status_code=404, error_code="job_not_found")

        cache_key = self._cache_key(resume_version.id, job_posting.id)
        cached_result = self.cache_backend.get(cache_key)

        if cached_result is None:
            logger.info("Cache miss for resume_version_id=%s job_posting_id=%s", resume_version.id, job_posting.id)
            match = self.matcher.analyze(
                resume_id=resume_version.id,
                resume_text=resume_version.raw_text,
                job_id=job_posting.id,
                job_text=job_posting.raw_text,
            )
            cached_result = {
                "match_score": match.match_score,
                "missing_skills": match.missing_skills,
                "matched_keywords": match.matched_keywords,
                "suggestions": match.suggestions,
                "score_breakdown": {
                    "semantic_similarity": match.score_breakdown.semantic_similarity,
                    "skill_alignment": match.score_breakdown.skill_alignment,
                    "keyword_alignment": match.score_breakdown.keyword_alignment,
                    "context_alignment": match.score_breakdown.context_alignment,
                },
                "retrieved_context": match.retrieved_context,
            }
            self.cache_backend.set(cache_key, cached_result, self.settings.cache_ttl_seconds)
        else:
            logger.info("Cache hit for resume_version_id=%s job_posting_id=%s", resume_version.id, job_posting.id)

        adjustment = self.feedback_service.compute_adjustment(
            db,
            current_user.organization_id,
            cached_result["matched_keywords"],
        )
        adjusted_score = max(0.0, min(100.0, round(cached_result["match_score"] + adjustment, 2)))

        analysis = AnalysisResult(
            organization_id=current_user.organization_id,
            user_id=current_user.id,
            resume_id=resume.id,
            resume_version_id=resume_version.id,
            job_posting_id=job_posting.id,
            match_score=cached_result["match_score"],
            adjusted_score=adjusted_score,
            missing_skills=cached_result["missing_skills"],
            matched_keywords=cached_result["matched_keywords"],
            suggestions=cached_result["suggestions"],
            score_breakdown=cached_result["score_breakdown"],
            retrieved_context=cached_result["retrieved_context"],
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis
