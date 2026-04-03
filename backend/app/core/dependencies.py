from functools import lru_cache

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import AppException
from app.core.security import decode_access_token
from app.models.user import User
from app.services.analysis import AnalysisService
from app.services.analytics import AnalyticsService
from app.services.auth import AuthService
from app.services.cache import CacheBackend, build_cache_backend
from app.services.embeddings import EmbeddingProvider, SentenceTransformerEmbeddingProvider
from app.services.feedback import FeedbackService
from app.services.jobs import JobService
from app.services.matching import SemanticMatcher
from app.services.resume import ResumeService
from app.services.tasks import TaskService
from app.services.vector_store import FaissVectorStore, VectorStore


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


@lru_cache
def get_cache_backend() -> CacheBackend:
    return build_cache_backend(get_settings())


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    return SentenceTransformerEmbeddingProvider(
        model_name=settings.semantic_model_name,
        batch_size=settings.semantic_batch_size,
    )


@lru_cache
def get_vector_store() -> VectorStore:
    return FaissVectorStore(get_embedding_provider())


@lru_cache
def get_matcher() -> SemanticMatcher:
    settings = get_settings()
    return SemanticMatcher(
        embedding_provider=get_embedding_provider(),
        vector_store=get_vector_store(),
        top_k=settings.vector_top_k,
    )


@lru_cache
def get_feedback_service() -> FeedbackService:
    return FeedbackService()


@lru_cache
def get_auth_service() -> AuthService:
    return AuthService()


@lru_cache
def get_resume_service() -> ResumeService:
    return ResumeService()


@lru_cache
def get_task_service() -> TaskService:
    return TaskService()


@lru_cache
def get_analytics_service() -> AnalyticsService:
    return AnalyticsService()


def get_analysis_service() -> AnalysisService:
    return AnalysisService(
        matcher=get_matcher(),
        cache_backend=get_cache_backend(),
        feedback_service=get_feedback_service(),
    )


def get_job_service() -> JobService:
    return JobService(
        matcher=get_matcher(),
        vector_store=get_vector_store(),
    )


def get_app_settings() -> Settings:
    return get_settings()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    payload = decode_access_token(token)
    user = db.scalar(
        select(User).where(
            User.id == payload["sub"],
            User.organization_id == payload["org"],
        )
    )
    if user is None:
        raise AppException("Authenticated user not found.", status_code=401, error_code="user_not_found")
    if not user.is_active:
        raise AppException("User account is inactive.", status_code=403, error_code="inactive_user")
    return user


def require_roles(*allowed_roles: str):
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise AppException("Insufficient permissions.", status_code=403, error_code="insufficient_permissions")
        return current_user

    return dependency
