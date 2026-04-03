from contextlib import asynccontextmanager
import logging
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.dependencies import get_app_settings
from app.core.config import get_settings
from app.core.database import Base, engine
from app.core.exceptions import add_exception_handlers
from app.core.logging import configure_logging, request_id_context
from app.core.rate_limit import InMemoryRateLimiter
from app import models  # noqa: F401
from app.routes.analytics import router as analytics_router
from app.routes.auth import router as auth_router
from app.routes.analysis import router as analysis_router
from app.routes.feedback import router as feedback_router
from app.routes.jobs import router as jobs_router
from app.routes.resumes import router as resumes_router
from app.routes.tasks import router as tasks_router


configure_logging()
logger = logging.getLogger("resume_matcher.api")
settings = get_settings()
rate_limiter = InMemoryRateLimiter(
    max_requests=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables verified.")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="2.0.0",
        description=(
            "Multi-tenant resume intelligence platform with semantic matching, job recommendations, "
            "feedback-aware scoring, analytics, and async task orchestration."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.middleware("http")(rate_limiter)

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        request.state.request_id = request_id
        token = request_id_context.set(request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
            duration_ms = (time.perf_counter() - started) * 1000
            response.headers["X-Request-ID"] = request_id
            logger.info(
                "%s %s -> %s in %.2fms client=%s",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
                request.client.host if request.client else "unknown",
            )
            return response
        finally:
            request_id_context.reset(token)

    @app.get("/health", tags=["Health"])
    def healthcheck() -> JSONResponse:
        runtime_settings = get_app_settings()
        return JSONResponse(
            content={
                "status": "ok",
                "environment": runtime_settings.app_env,
                "model": runtime_settings.semantic_model_name,
                "cache_enabled": runtime_settings.cache_enabled,
            }
        )

    app.include_router(auth_router)
    app.include_router(resumes_router)
    app.include_router(jobs_router)
    app.include_router(analysis_router)
    app.include_router(feedback_router)
    app.include_router(analytics_router)
    app.include_router(tasks_router)

    frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
    if frontend_dir.exists():
        app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

    add_exception_handlers(app)
    return app


app = create_app()
