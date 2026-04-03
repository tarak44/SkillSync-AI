from uuid import uuid4

from sqlalchemy import Float, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin


class AnalysisResult(Base, TimestampMixin):
    __tablename__ = "analysis_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    resume_id: Mapped[str] = mapped_column(ForeignKey("resumes.id"), nullable=False, index=True)
    resume_version_id: Mapped[str] = mapped_column(ForeignKey("resume_versions.id"), nullable=False, index=True)
    job_posting_id: Mapped[str] = mapped_column(ForeignKey("job_postings.id"), nullable=False, index=True)
    match_score: Mapped[float] = mapped_column(Float, nullable=False)
    adjusted_score: Mapped[float] = mapped_column(Float, nullable=False)
    missing_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    matched_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    suggestions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    score_breakdown: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False, default=dict)
    retrieved_context: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    organization = relationship("Organization", back_populates="analyses")
    requested_by = relationship("User", back_populates="analyses")
    resume = relationship("Resume", back_populates="analyses")
    resume_version = relationship("ResumeVersion", back_populates="analyses")
    job_posting = relationship("JobPosting", back_populates="analyses")
    feedback_items = relationship("Feedback", back_populates="analysis_result", cascade="all, delete-orphan")

