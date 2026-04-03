import logging
from collections import defaultdict
from dataclasses import dataclass
from threading import Lock

import numpy as np

from app.services.embeddings import EmbeddingProvider

logger = logging.getLogger("resume_matcher.vector_store")

try:
    import faiss
except ImportError:  # pragma: no cover - optional native dependency for local test environments
    faiss = None


@dataclass(slots=True)
class VectorRecord:
    text: str
    metadata: dict[str, str]
    score: float


class VectorStore:
    def index(self, namespace: str, texts: list[str], metadata: list[dict[str, str]]) -> None:
        raise NotImplementedError

    def search(self, namespace: str, query_text: str, top_k: int) -> list[VectorRecord]:
        raise NotImplementedError


class FaissVectorStore(VectorStore):
    def __init__(self, embedding_provider: EmbeddingProvider):
        self.embedding_provider = embedding_provider
        self._indices: dict[str, object] = {}
        self._vectors: dict[str, list[np.ndarray]] = defaultdict(list)
        self._documents: dict[str, list[tuple[str, dict[str, str]]]] = defaultdict(list)
        self._lock = Lock()

    def index(self, namespace: str, texts: list[str], metadata: list[dict[str, str]]) -> None:
        if not texts:
            return

        vectors = np.array(self.embedding_provider.embed_texts(texts), dtype="float32")
        if vectors.size == 0:
            return

        with self._lock:
            if faiss is not None and namespace not in self._indices:
                self._indices[namespace] = faiss.IndexFlatIP(vectors.shape[1])
            if faiss is not None:
                self._indices[namespace].add(vectors)
            else:
                self._vectors[namespace].extend(list(vectors))
            self._documents[namespace].extend(list(zip(texts, metadata, strict=False)))
            logger.info("Indexed %s chunks in namespace=%s", len(texts), namespace)

    def search(self, namespace: str, query_text: str, top_k: int) -> list[VectorRecord]:
        if namespace not in self._documents or not query_text.strip():
            return []

        query_vector = np.array(self.embedding_provider.embed_texts([query_text]), dtype="float32")
        if faiss is not None and namespace in self._indices:
            scores, indices = self._indices[namespace].search(query_vector, top_k)
            pairs = zip(scores[0], indices[0], strict=False)
        else:
            scores = [
                float(np.dot(query_vector[0], vector) / (np.linalg.norm(query_vector[0]) * np.linalg.norm(vector) or 1.0))
                for vector in self._vectors[namespace]
            ]
            ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)[:top_k]
            pairs = ((score, idx) for idx, score in ranked)

        results: list[VectorRecord] = []
        for score, idx in pairs:
            if idx < 0:
                continue
            text, metadata = self._documents[namespace][int(idx)]
            results.append(VectorRecord(text=text, metadata=metadata, score=float(score)))
        return results
