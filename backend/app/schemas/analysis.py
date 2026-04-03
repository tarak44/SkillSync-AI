from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeRequest(BaseModel):
    resume_id: str | None = Field(default=None)
    resume_version_id: str | None = Field(default=None)
    job_posting_id: str = Field(...)


class AnalysisTaskCreateResponse(BaseModel):
    task_id: str
    status: str


class ScoreBreakdownResponse(BaseModel):
    semantic_similarity: float
    skill_alignment: float
    keyword_alignment: float
    context_alignment: float


class AnalysisResponse(BaseModel):
    id: str
    organization_id: str
    user_id: str
    resume_id: str
    resume_version_id: str
    job_posting_id: str
    match_score: float
    adjusted_score: float
    missing_skills: list[str]
    matched_keywords: list[str]
    suggestions: list[str]
    score_breakdown: ScoreBreakdownResponse
    retrieved_context: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

