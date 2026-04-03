from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)


class ResumeVersionResponse(BaseModel):
    id: str
    version_number: int
    filename: str
    extracted_skills: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeResponse(BaseModel):
    id: str
    organization_id: str
    owner_id: str
    title: str
    latest_version_number: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeUploadResponse(BaseModel):
    resume: ResumeResponse
    version: ResumeVersionResponse
    extracted_text: str


class ResumeSearchResponse(BaseModel):
    resume_id: str
    title: str
    owner_id: str
    latest_version_number: int
    latest_score: float | None
    extracted_skills: list[str]


class ResumeComparisonPoint(BaseModel):
    analysis_id: str
    version_number: int
    job_title: str
    match_score: float
    adjusted_score: float
    created_at: datetime

