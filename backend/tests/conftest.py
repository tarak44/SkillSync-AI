import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


TEST_DB_PATH = Path(__file__).resolve().parent / "test_resume_matcher.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["REDIS_URL"] = ""
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "false"

from app.core.database import get_db  # noqa: E402
from app.core.dependencies import (  # noqa: E402
    get_analysis_service,
    get_job_service,
    get_matcher,
)
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from app.services.analysis import AnalysisService  # noqa: E402
from app.services.cache import InMemoryCacheBackend  # noqa: E402
from app.services.feedback import FeedbackService  # noqa: E402
from app.services.jobs import JobService  # noqa: E402
from app.services.matching import SemanticMatcher  # noqa: E402
from app.services.vector_store import VectorRecord, VectorStore  # noqa: E402


engine = create_engine(
    os.environ["DATABASE_URL"],
    connect_args={"check_same_thread": False},
    future=True,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class FakeEmbeddingProvider:
    def embed_texts(self, texts):
        vocabulary = sorted({token for text in texts for token in text.lower().split()})
        vectors = []
        for text in texts:
            tokens = text.lower().split()
            vectors.append([float(tokens.count(token)) for token in vocabulary])
        return vectors


class FakeVectorStore(VectorStore):
    def __init__(self):
        self._namespaces = {}

    def index(self, namespace: str, texts: list[str], metadata: list[dict[str, str]]) -> None:
        self._namespaces.setdefault(namespace, []).extend(list(zip(texts, metadata, strict=False)))

    def search(self, namespace: str, query_text: str, top_k: int) -> list[VectorRecord]:
        query_tokens = set(query_text.lower().split())
        candidates = []
        for text, metadata in self._namespaces.get(namespace, []):
            score = len(query_tokens & set(text.lower().split()))
            candidates.append(VectorRecord(text=text, metadata=metadata, score=float(score)))
        return sorted(candidates, key=lambda item: item.score, reverse=True)[:top_k]


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def fake_matcher():
    return SemanticMatcher(
        embedding_provider=FakeEmbeddingProvider(),
        vector_store=FakeVectorStore(),
        top_k=3,
    )


@pytest.fixture
def client(monkeypatch, fake_matcher):
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_analysis_service():
        return AnalysisService(
            matcher=fake_matcher,
            cache_backend=InMemoryCacheBackend(),
            feedback_service=FeedbackService(),
        )

    def override_get_job_service():
        return JobService(
            matcher=fake_matcher,
            vector_store=fake_matcher.vector_store,
        )

    def override_get_matcher():
        return fake_matcher

    monkeypatch.setattr("app.routes.resumes.dispatch_index_resume_version", lambda version_id: None)

    class DummyResult:
        id = "dummy-celery-id"

    monkeypatch.setattr("app.routes.analysis.dispatch_analysis_task", lambda task_id, user_id, payload: DummyResult())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_analysis_service] = override_get_analysis_service
    app.dependency_overrides[get_job_service] = override_get_job_service
    app.dependency_overrides[get_matcher] = override_get_matcher
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    response = client.post(
        "/auth/register-admin",
        json={
            "organization_name": "Acme Recruiting",
            "organization_slug": "acme-recruiting",
            "email": "admin@acme.com",
            "full_name": "Admin User",
            "password": "supersecure123",
        },
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
