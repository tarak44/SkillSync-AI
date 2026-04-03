from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.analysis_result import AnalysisResult
from app.models.feedback import Feedback
from app.models.user import User
from app.schemas.feedback import FeedbackCreateRequest


class FeedbackService:
    def submit_feedback(self, db: Session, current_user: User, payload: FeedbackCreateRequest) -> Feedback:
        analysis = db.scalar(
            select(AnalysisResult).where(
                AnalysisResult.id == payload.analysis_result_id,
                AnalysisResult.organization_id == current_user.organization_id,
            )
        )
        if analysis is None:
            raise AppException("Analysis result not found.", status_code=404, error_code="analysis_not_found")

        feedback = db.scalar(
            select(Feedback).where(
                Feedback.analysis_result_id == analysis.id,
                Feedback.user_id == current_user.id,
            )
        )
        if feedback is None:
            feedback = Feedback(
                organization_id=current_user.organization_id,
                analysis_result_id=analysis.id,
                user_id=current_user.id,
                helpful=payload.helpful,
                comment=payload.comment,
            )
            db.add(feedback)
        else:
            feedback.helpful = payload.helpful
            feedback.comment = payload.comment

        db.commit()
        db.refresh(feedback)
        return feedback

    def compute_adjustment(self, db: Session, organization_id: str, matched_keywords: list[str]) -> float:
        if not matched_keywords:
            return 0.0

        feedback_rows = db.scalars(
            select(Feedback).join(AnalysisResult, AnalysisResult.id == Feedback.analysis_result_id).where(
                Feedback.organization_id == organization_id
            )
        ).all()
        if not feedback_rows:
            return 0.0

        positive = Counter()
        negative = Counter()
        for feedback in feedback_rows:
            keywords = feedback.analysis_result.matched_keywords
            for keyword in keywords:
                if feedback.helpful:
                    positive[keyword] += 1
                else:
                    negative[keyword] += 1

        score = 0.0
        for keyword in matched_keywords:
            score += positive[keyword] * 0.8
            score -= negative[keyword] * 0.8

        return max(-10.0, min(10.0, score))

