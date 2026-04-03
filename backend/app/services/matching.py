from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
from math import sqrt

from app.services.embeddings import EmbeddingProvider
from app.services.vector_store import VectorRecord, VectorStore
from app.utils.text import extract_keywords, extract_skills, normalize_text, split_into_chunks


@dataclass(slots=True)
class ScoreBreakdown:
    semantic_similarity: float
    skill_alignment: float
    keyword_alignment: float
    context_alignment: float


@dataclass(slots=True)
class MatchExplanation:
    match_score: float
    missing_skills: list[str]
    matched_keywords: list[str]
    suggestions: list[str]
    score_breakdown: ScoreBreakdown
    retrieved_context: list[str]


def _cosine_similarity(vector_a: list[float], vector_b: list[float]) -> float:
    numerator = sum(left * right for left, right in zip(vector_a, vector_b, strict=False))
    denominator_left = sqrt(sum(value * value for value in vector_a))
    denominator_right = sqrt(sum(value * value for value in vector_b))
    denominator = denominator_left * denominator_right
    if denominator == 0:
        return 0.0
    return max(0.0, min(1.0, numerator / denominator))


class SemanticMatcher:
    def __init__(self, embedding_provider: EmbeddingProvider, vector_store: VectorStore, top_k: int = 4):
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store
        self.top_k = top_k

    def _namespace(self, prefix: str, source_id: str) -> str:
        return f"{prefix}:{source_id}"

    def index_document(self, source_id: str, text: str, source_type: str) -> None:
        chunks = split_into_chunks(text)
        metadata = [{"source_id": source_id, "source_type": source_type, "chunk_index": str(index)} for index, _ in enumerate(chunks)]
        self.vector_store.index(self._namespace(source_type, source_id), chunks, metadata)

    def _context_alignment(self, resume_chunks: list[str], job_chunks: list[str]) -> float:
        if not resume_chunks or not job_chunks:
            return 0.0

        chunk_vectors = self.embedding_provider.embed_texts(resume_chunks + job_chunks)
        resume_vectors = chunk_vectors[: len(resume_chunks)]
        job_vectors = chunk_vectors[len(resume_chunks) :]

        top_scores: list[float] = []
        for job_vector in job_vectors:
            best = max(_cosine_similarity(job_vector, resume_vector) for resume_vector in resume_vectors)
            top_scores.append(best)

        if not top_scores:
            return 0.0
        return sum(sorted(top_scores, reverse=True)[:3]) / min(len(top_scores), 3)

    def _build_suggestions(
        self,
        breakdown: ScoreBreakdown,
        missing_skills: list[str],
        matched_keywords: list[str],
        retrieved_chunks: list[VectorRecord],
    ) -> list[str]:
        suggestions: list[str] = []

        if missing_skills:
            suggestions.append(
                "Close the skill gap by adding validated experience or projects covering: "
                + ", ".join(missing_skills[:5])
                + "."
            )

        if breakdown.context_alignment < 0.6:
            suggestions.append("Reorder the resume so the most relevant role, project, and impact bullets appear in the top third.")

        if breakdown.semantic_similarity < 0.65:
            suggestions.append("Rewrite the summary using the job's language around outcomes, ownership, and domain context.")

        if matched_keywords:
            suggestions.append(
                "Strengthen matched themes with measurable achievements around "
                + ", ".join(matched_keywords[:5])
                + "."
            )

        if retrieved_chunks:
            best_chunk = retrieved_chunks[0].text[:180].strip()
            suggestions.append(f"Surface stronger evidence like this existing resume content near the top: {best_chunk}")

        return suggestions[:4] or ["The resume is already well aligned; focus on sharper business impact and quantified results."]

    def analyze(
        self,
        resume_id: str,
        resume_text: str,
        job_id: str,
        job_text: str,
    ) -> MatchExplanation:
        normalized_resume = normalize_text(resume_text)
        normalized_job = normalize_text(job_text)
        if not normalized_resume or not normalized_job:
            raise ValueError("Resume and job description text must be non-empty.")

        embeddings = self.embedding_provider.embed_texts([normalized_resume, normalized_job])
        semantic_similarity = _cosine_similarity(embeddings[0], embeddings[1])

        resume_skills = extract_skills(resume_text)
        job_skills = extract_skills(job_text)
        matched_skills = resume_skills & job_skills
        missing_skills = sorted(job_skills - resume_skills)
        skill_alignment = len(matched_skills) / len(job_skills) if job_skills else 1.0

        resume_keywords = set(extract_keywords(resume_text, limit=60))
        job_keywords = set(extract_keywords(job_text, limit=60))
        matched_keywords = sorted((resume_keywords & job_keywords) | matched_skills)
        keyword_alignment = len(set(matched_keywords)) / len(job_keywords) if job_keywords else 1.0

        resume_chunks = split_into_chunks(resume_text)
        job_chunks = split_into_chunks(job_text)
        context_alignment = self._context_alignment(resume_chunks, job_chunks)

        self.index_document(resume_id, resume_text, "resume")
        self.index_document(job_id, job_text, "job")

        retrieved_chunks = self.vector_store.search(self._namespace("resume", resume_id), job_text, self.top_k)
        retrieved_context = [record.text for record in retrieved_chunks]

        breakdown = ScoreBreakdown(
            semantic_similarity=round(semantic_similarity * 100, 2),
            skill_alignment=round(skill_alignment * 100, 2),
            keyword_alignment=round(keyword_alignment * 100, 2),
            context_alignment=round(context_alignment * 100, 2),
        )

        final_score = (
            semantic_similarity * 0.55
            + skill_alignment * 0.25
            + keyword_alignment * 0.10
            + context_alignment * 0.10
        )

        suggestions = self._build_suggestions(
            breakdown=ScoreBreakdown(
                semantic_similarity=semantic_similarity,
                skill_alignment=skill_alignment,
                keyword_alignment=keyword_alignment,
                context_alignment=context_alignment,
            ),
            missing_skills=missing_skills,
            matched_keywords=matched_keywords,
            retrieved_chunks=retrieved_chunks,
        )

        return MatchExplanation(
            match_score=round(final_score * 100, 2),
            missing_skills=missing_skills,
            matched_keywords=matched_keywords[:15],
            suggestions=suggestions,
            score_breakdown=breakdown,
            retrieved_context=retrieved_context[: self.top_k],
        )


def calculate_match(
    resume_text: str,
    job_description_text: str,
    embedding_provider: EmbeddingProvider,
    vector_store: VectorStore,
) -> MatchExplanation:
    matcher = SemanticMatcher(embedding_provider=embedding_provider, vector_store=vector_store)
    return matcher.analyze(
        resume_id=sha256(resume_text.encode("utf-8")).hexdigest()[:12],
        resume_text=resume_text,
        job_id=sha256(job_description_text.encode("utf-8")).hexdigest()[:12],
        job_text=job_description_text,
    )
