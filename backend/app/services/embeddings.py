import uuid

import chromadb
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings


class EmbeddingService:
    """Wraps a local sentence-transformers model for semantic similarity and a
    Chroma collection per job for persisted resume embeddings."""

    def __init__(self) -> None:
        settings = get_settings()
        self._model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self._chroma = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

    def embed(self, text: str) -> list[float]:
        return self._model.encode(text, normalize_embeddings=True).tolist()

    def cosine_similarity(self, text_a: str, text_b: str) -> float:
        if not text_a.strip() or not text_b.strip():
            return 0.0
        vectors = self._model.encode([text_a, text_b], normalize_embeddings=True)
        score = float(vectors[0] @ vectors[1])
        # normalized-vector dot product is in [-1, 1]; clamp to [0, 1] for a match score
        return max(0.0, min(1.0, (score + 1) / 2 if score < 0 else score))

    def collection_for_job(self, job_id: uuid.UUID):
        return self._chroma.get_or_create_collection(name=f"job_{job_id}")

    def upsert_resume_embedding(self, job_id: uuid.UUID, resume_id: uuid.UUID, candidate_id: uuid.UUID, text: str) -> None:
        collection = self.collection_for_job(job_id)
        collection.upsert(
            ids=[str(resume_id)],
            embeddings=[self.embed(text)],
            metadatas=[{"candidate_id": str(candidate_id)}],
        )


_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
