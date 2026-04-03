from collections import Counter, defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.analysis_result import AnalysisResult


class AnalyticsService:
    def match_score_trends(self, db: Session, organization_id: str) -> list[dict]:
        analyses = db.scalars(
            select(AnalysisResult).where(AnalysisResult.organization_id == organization_id)
        ).all()
        grouped: dict[str, list[float]] = defaultdict(list)
        for analysis in analyses:
            label = analysis.created_at.strftime("%Y-%m")
            grouped[label].append(analysis.adjusted_score)

        return [
            {
                "label": label,
                "average_score": round(sum(scores) / len(scores), 2),
                "analyses": len(scores),
            }
            for label, scores in sorted(grouped.items())
        ]

    def most_missing_skills(self, db: Session, organization_id: str, limit: int = 10) -> list[dict]:
        analyses = db.scalars(
            select(AnalysisResult).where(AnalysisResult.organization_id == organization_id)
        ).all()
        counter = Counter(skill for analysis in analyses for skill in analysis.missing_skills)
        return [{"skill": skill, "occurrences": count} for skill, count in counter.most_common(limit)]
