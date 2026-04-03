from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProcessingTaskResponse(BaseModel):
    id: str
    task_type: str
    status: str
    progress: float
    message: str | None
    resource_type: str | None
    resource_id: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

