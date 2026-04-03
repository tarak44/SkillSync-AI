from uuid import uuid4

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin


class Organization(Base, TimestampMixin):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)

    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="organization", cascade="all, delete-orphan")
    job_postings = relationship("JobPosting", back_populates="organization", cascade="all, delete-orphan")
    analyses = relationship("AnalysisResult", back_populates="organization", cascade="all, delete-orphan")
    feedback_items = relationship("Feedback", back_populates="organization", cascade="all, delete-orphan")
    processing_tasks = relationship("ProcessingTask", back_populates="organization", cascade="all, delete-orphan")

