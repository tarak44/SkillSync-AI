from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JobPostingCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    raw_text: str = Field(..., min_length=80, max_length=12000)

    @field_validator("raw_text")
    @classmethod
    def validate_description(cls, value: str) -> str:
        if len(value.split()) < 15:
            raise ValueError("Job posting must contain enough detail for meaningful ranking.")
        return value


class JobPostingResponse(BaseModel):
    id: str
    organization_id: str
    created_by_id: str
    title: str
    location: str | None
    raw_text: str
    extracted_skills: list[str]
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobRecommendationResponse(BaseModel):
    job_id: str
    title: str
    location: str | None
    recommendation_score: float
    matched_skills: list[str]
    rationale: str

