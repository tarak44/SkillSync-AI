from app.services.matching import calculate_match
from app.services.vector_store import VectorRecord, VectorStore


class FakeEmbeddingProvider:
    def embed_texts(self, texts):
        vocabulary = sorted({token for text in texts for token in text.lower().split()})
        return [[float(text.lower().split().count(token)) for token in vocabulary] for text in texts]


class FakeVectorStore(VectorStore):
    def __init__(self):
        self._data = {}

    def index(self, namespace: str, texts: list[str], metadata: list[dict[str, str]]) -> None:
        self._data.setdefault(namespace, []).extend(list(zip(texts, metadata, strict=False)))

    def search(self, namespace: str, query_text: str, top_k: int) -> list[VectorRecord]:
        query_tokens = set(query_text.lower().split())
        results = []
        for text, metadata in self._data.get(namespace, []):
            score = len(set(text.lower().split()) & query_tokens)
            results.append(VectorRecord(text=text, metadata=metadata, score=float(score)))
        return sorted(results, key=lambda item: item.score, reverse=True)[:top_k]


def test_calculate_match_returns_semantic_breakdown():
    result = calculate_match(
        "Python FastAPI SQL Docker AWS machine learning REST API",
        "Looking for Python engineer with FastAPI SQL Docker AWS and REST API experience.",
        embedding_provider=FakeEmbeddingProvider(),
        vector_store=FakeVectorStore(),
    )

    assert result.match_score >= 40
    assert result.score_breakdown.semantic_similarity >= 40
    assert "python" in result.matched_keywords


def test_calculate_match_identifies_missing_skills_and_context():
    result = calculate_match(
        "Python FastAPI SQL communication",
        "Need a Python backend engineer with FastAPI PostgreSQL Docker and AWS experience.",
        embedding_provider=FakeEmbeddingProvider(),
        vector_store=FakeVectorStore(),
    )

    assert "postgresql" in result.missing_skills
    assert result.retrieved_context
    assert any("skill gap" in suggestion.lower() or "close the skill gap" in suggestion.lower() for suggestion in result.suggestions)

