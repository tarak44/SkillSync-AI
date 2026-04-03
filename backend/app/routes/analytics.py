from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_analytics_service, get_current_user, require_roles
from app.models.user import User
from app.schemas.analytics import MatchTrendPoint, MissingSkillPoint
from app.services.analytics import AnalyticsService


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/match-trends", response_model=list[MatchTrendPoint])
def match_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "recruiter")),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
) -> list[MatchTrendPoint]:
    rows = analytics_service.match_score_trends(db, current_user.organization_id)
    return [MatchTrendPoint.model_validate(row) for row in rows]


@router.get("/missing-skills", response_model=list[MissingSkillPoint])
def missing_skills(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "recruiter")),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
) -> list[MissingSkillPoint]:
    rows = analytics_service.most_missing_skills(db, current_user.organization_id)
    return [MissingSkillPoint.model_validate(row) for row in rows]

