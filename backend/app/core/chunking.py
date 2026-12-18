"""Chunking theo section với overlap."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.pdf_extractor import HEADERS, ExtractedDocument


@dataclass
class TextChunk:
    content: str
    page_number: int
    section: str
    chunk_index: int


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    """Cắt text thành các đoạn có overlap, ưu tiên cắt ở khoảng trắng."""
    if chunk_size <= 0:
        raise ValueError("chunk_size phải lớn hơn 0")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap phải >= 0 và nhỏ hơn chunk_size")

    text = " ".join(text.split())
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            cut = text.rfind(" ", start, end)
            if cut > start:
                end = cut
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def chunk_document(
    document: ExtractedDocument,
    chunk_size: int = 800,
    overlap: int = 100,
) -> list[TextChunk]:
    """Chunk từng section của từng trang, giữ metadata trang/section."""
    chunks: list[TextChunk] = []
    index = 0

    for page in document.pages:
        for section in HEADERS:
            content = page.sections.get(section, "")
            for part in chunk_text(content, chunk_size, overlap):
                chunks.append(
                    TextChunk(
                        content=part,
                        page_number=page.page_number,
                        section=section,
                        chunk_index=index,
                    )
                )
                index += 1

    return chunks
