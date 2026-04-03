from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreateRequest(BaseModel):
    analysis_result_id: str
    helpful: bool
    comment: str | None = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    id: str
    analysis_result_id: str
    user_id: str
    helpful: bool
    comment: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

