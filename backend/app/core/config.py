from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    app_name: str = Field(default="AI Resume-Job Matching System", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    database_url: str = Field(default="sqlite:///./resume_matcher.db", alias="DATABASE_URL")
    allowed_origins: str = Field(default="*", alias="ALLOWED_ORIGINS")
    max_upload_size_bytes: int = Field(default=2_500_000, alias="MAX_UPLOAD_SIZE_BYTES")
    allowed_resume_extensions: str = Field(default=".pdf,.txt", alias="ALLOWED_RESUME_EXTENSIONS")
    semantic_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="SEMANTIC_MODEL_NAME",
    )
    semantic_batch_size: int = Field(default=16, alias="SEMANTIC_BATCH_SIZE")
    cache_enabled: bool = Field(default=True, alias="CACHE_ENABLED")
    cache_ttl_seconds: int = Field(default=900, alias="CACHE_TTL_SECONDS")
    redis_url: str | None = Field(default=None, alias="REDIS_URL")
    rate_limit_requests: int = Field(default=60, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(default=60, alias="RATE_LIMIT_WINDOW_SECONDS")
    vector_top_k: int = Field(default=4, alias="VECTOR_TOP_K")
    worker_timeout_seconds: int = Field(default=120, alias="WORKER_TIMEOUT_SECONDS")
    jwt_secret_key: str = Field(default="change-me-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    celery_broker_url: str | None = Field(default=None, alias="CELERY_BROKER_URL")
    celery_result_backend: str | None = Field(default=None, alias="CELERY_RESULT_BACKEND")
    celery_task_always_eager: bool = Field(default=False, alias="CELERY_TASK_ALWAYS_EAGER")

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: object) -> bool:
        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on", "debug", "development", "dev"}:
                return True
            if normalized in {"0", "false", "no", "off", "release", "prod", "production"}:
                return False

        return bool(value)

    @property
    def cors_origins(self) -> list[str]:
        if self.allowed_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def resume_extensions(self) -> set[str]:
        return {extension.strip().lower() for extension in self.allowed_resume_extensions.split(",") if extension.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
