from pydantic import BaseModel


class MatchTrendPoint(BaseModel):
    label: str
    average_score: float
    analyses: int


class MissingSkillPoint(BaseModel):
    skill: str
    occurrences: int
