"""Upload, extract, chunk, embed và quản lý tài liệu."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.chunking import chunk_document
from app.core.embedder import HashingEmbedder
from app.core.pdf_extractor import extract_pdf
from app.db.database import SessionLocal
from app.db.models import Chunk, Document, new_id

settings = get_settings()

ALLOWED_EXTENSION = ".pdf"


class DocumentUploadError(ValueError):
    pass


def _safe_filename(filename: str | None) -> str:
    name = Path(filename or "document.pdf").name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._") or "document.pdf"
    if not name.lower().endswith(ALLOWED_EXTENSION):
        name += ALLOWED_EXTENSION
    return name[:120]


async def create_document(db: Session, upload: UploadFile) -> Document:
    filename = _safe_filename(upload.filename)
    content = await upload.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024

    if not content:
        raise DocumentUploadError("File rỗng")
    if len(content) > max_bytes:
        raise DocumentUploadError(f"File vượt quá {settings.max_upload_mb} MB")
    if not content.startswith(b"%PDF"):
        raise DocumentUploadError("File không phải PDF hợp lệ")

    document_id = new_id()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / f"{document_id}_{filename}"
    file_path.write_bytes(content)

    document = Document(
        id=document_id,
        filename=filename,
        file_path=str(file_path),
        status="uploaded",
        doc_metadata={"size_bytes": len(content)},
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def process_document(document_id: str) -> None:
    """Chạy trong background task, dùng session riêng."""
    db = SessionLocal()
    document = db.get(Document, document_id)
    if document is None:
        db.close()
        return

    try:
        document.status = "extracting"
        document.error_message = None
        db.commit()

        extracted = extract_pdf(document.file_path)

        document.status = "embedding"
        db.commit()

        text_chunks = chunk_document(
            extracted,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )
        embedder = HashingEmbedder(settings.embedding_dim)
        vectors = embedder.embed_batch([chunk.content for chunk in text_chunks])

        db.query(Chunk).filter(Chunk.document_id == document.id).delete()
        for text_chunk, vector in zip(text_chunks, vectors, strict=True):
            db.add(
                Chunk(
                    document_id=document.id,
                    content=text_chunk.content,
                    embedding=vector,
                    chunk_index=text_chunk.chunk_index,
                    page_number=text_chunk.page_number,
                    section=text_chunk.section,
                    chunk_metadata={"title": extracted.metadata.get("title", "")},
                )
            )

        document.chunk_count = len(text_chunks)
        document.doc_metadata = extracted.metadata
        document.status = "ready"
        db.commit()
    except Exception as exc:
        db.rollback()
        document = db.get(Document, document_id)
        if document is not None:
            document.status = "error"
            document.error_message = str(exc)[:1000]
            db.commit()
    finally:
        db.close()


def list_documents(db: Session) -> list[Document]:
    return list(db.scalars(select(Document).order_by(Document.uploaded_at.desc())))


def delete_document(db: Session, document_id: str) -> bool:
    document = db.get(Document, document_id)
    if document is None:
        return False

    Path(document.file_path).unlink(missing_ok=True)
    db.delete(document)
    db.commit()
    return True
