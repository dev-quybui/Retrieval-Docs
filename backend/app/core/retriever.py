"""Retrieval bằng cosine similarity trên embedding lưu trong DB."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.embedder import Embedder
from app.db.models import Chunk, Document


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    filename: str
    content: str
    page_number: int
    section: str
    chunk_index: int
    score: float


class Retriever:
    def __init__(self, db: Session, embedder: Embedder) -> None:
        self.db = db
        self.embedder = embedder

    def document_chunks(self, document_id: str) -> list[Chunk]:
        """Lấy toàn bộ chunk của một document, sắp xếp theo chunk_index."""
        return list(
            self.db.scalars(
                select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.chunk_index)
            )
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.05,
        document_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        statement = (
            select(Chunk, Document.filename)
            .join(Document, Chunk.document_id == Document.id)
            .where(Document.status == "ready")
        )
        if document_ids:
            statement = statement.where(Chunk.document_id.in_(document_ids))

        rows = self.db.execute(statement).all()
        if not rows:
            return []

        query_vector = np.asarray(self.embedder.embed(query), dtype=np.float32)
        results: list[RetrievedChunk] = []

        for chunk, filename in rows:
            vector = np.asarray(chunk.embedding, dtype=np.float32)
            if vector.shape != query_vector.shape:
                continue
            score = float(np.dot(query_vector, vector))
            if score < threshold:
                continue
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    filename=filename,
                    content=chunk.content,
                    page_number=chunk.page_number,
                    section=chunk.section,
                    chunk_index=chunk.chunk_index,
                    score=score,
                )
            )

        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]
