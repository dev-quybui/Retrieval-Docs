"""Pipeline retrieval: embed query -> retrieve -> trả citations + câu trả lời extractive.

Không dùng AI model (LLM/SLM): câu trả lời được dựng trực tiếp từ chunk retrieve được.
Với câu hỏi về công thức/cách tính, câu trả lời được chuẩn hóa theo 3 nhóm:
bảng & cột, công thức, điều kiện.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from dataclasses import asdict, dataclass

from sqlalchemy.orm import Session

from app.core.embedder import Embedder
from app.core.retriever import RetrievedChunk, Retriever

FORMULA_SECTION = "3. Công thức"
TABLE_SECTION = "4. Bảng nguồn"
COLUMN_SECTION = "5. Trường dữ liệu"
CONDITIONS_SECTION = "7. Điều kiện tính toán"
STRUCTURED_SECTIONS = (FORMULA_SECTION, TABLE_SECTION, COLUMN_SECTION, CONDITIONS_SECTION)
FORMULA_KEYWORDS = (
    "công thức",
    "cách tính",
    "tính toán",
    "tính",
    "formula",
    "calculation",
    "compute",
)


@dataclass
class Citation:
    index: int
    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    section: str
    score: float
    content: str


def _normalize(text: str) -> str:
    return " ".join(text.split())


def _merge_parts(parts: list[str]) -> str:
    """Ghép các chunk cùng section, xử lý phần overlap giữa chunk trước và chunk sau."""
    merged = ""
    for part in parts:
        part = _normalize(part)
        if not part:
            continue
        if not merged:
            merged = part
            continue
        if part in merged:
            continue

        max_overlap = min(len(merged), len(part))
        for size in range(max_overlap, 0, -1):
            if merged[-size:] == part[:size]:
                merged += part[size:]
                break
        else:
            merged += " " + part
    return merged


def _is_formula_question(question: str) -> bool:
    lowered = question.lower()
    return any(keyword in lowered for keyword in FORMULA_KEYWORDS)


def _extractive_answer(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "Tôi không tìm thấy thông tin liên quan trong tài liệu."

    lines = ["Dựa trên tài liệu đã tìm thấy:"]
    for index, chunk in enumerate(chunks[:3], start=1):
        snippet = " ".join(chunk.content.split())[:400]
        lines.append(f"- {snippet} [{index}]")
    return "\n\n".join(lines)


def _format_structured_answer(sections: dict[str, str]) -> str:
    table = sections.get(TABLE_SECTION, "")
    columns = sections.get(COLUMN_SECTION, "")
    formula = sections.get(FORMULA_SECTION, "")
    conditions = sections.get(CONDITIONS_SECTION, "")

    lines = ["Công thức như sau:", ""]

    lines.append("+ **table (bảng) - column (cột)**")
    if table:
        lines.append(f"  - Bảng: {table}")
    if columns:
        lines.append(f"  - Cột: {columns}")
    if not table and not columns:
        lines.append("  - Không tìm thấy thông tin bảng/cột trong tài liệu.")

    lines.append("+ **formula (công thức)**")
    if formula:
        lines.append(f"  - {formula}")
    else:
        lines.append("  - Không tìm thấy công thức trong tài liệu.")

    lines.append("+ **conditions (điều kiện)**")
    if conditions:
        lines.append(f"  - {conditions}")
    else:
        lines.append("  - Không tìm thấy điều kiện trong tài liệu.")

    return "\n".join(lines)


class RetrievalPipeline:
    def __init__(
        self,
        db: Session,
        embedder: Embedder,
        top_k: int = 5,
        threshold: float = 0.05,
    ) -> None:
        self.retriever = Retriever(db, embedder)
        self.top_k = top_k
        self.threshold = threshold

    def retrieve(self, question: str, top_k: int | None = None) -> list[RetrievedChunk]:
        return self.retriever.search(
            question,
            top_k=top_k or self.top_k,
            threshold=self.threshold,
        )

    def _document_sections(self, document_id: str) -> dict[str, str]:
        """Gom toàn bộ chunk của một document thành nội dung theo từng section."""
        grouped: dict[str, list[str]] = {}
        for chunk in self.retriever.document_chunks(document_id):
            grouped.setdefault(chunk.section, []).append(chunk.content)
        return {section: _merge_parts(parts) for section, parts in grouped.items()}

    def _structured_answer(self, question: str, chunks: list[RetrievedChunk]) -> str | None:
        """Trả câu trả lời 3 nhóm nếu câu hỏi về công thức và tài liệu có dữ liệu."""
        if not chunks or not _is_formula_question(question):
            return None

        seen: set[str] = set()
        for candidate in chunks:
            if candidate.document_id in seen:
                continue
            seen.add(candidate.document_id)

            sections = self._document_sections(candidate.document_id)
            if any(sections.get(section) for section in STRUCTURED_SECTIONS):
                return _format_structured_answer(sections)
        return None

    @staticmethod
    def citations(chunks: list[RetrievedChunk]) -> list[Citation]:
        return [
            Citation(
                index=index,
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                filename=chunk.filename,
                page_number=chunk.page_number,
                section=chunk.section,
                score=round(chunk.score, 4),
                content=chunk.content,
            )
            for index, chunk in enumerate(chunks, start=1)
        ]

    async def stream(self, question: str, top_k: int | None = None) -> AsyncIterator[dict]:
        """Yield các event: citations, token (extractive, không gọi AI model)."""
        chunks = self.retrieve(question, top_k)
        citations = self.citations(chunks)
        yield {
            "event": "citations",
            "data": [asdict(citation) for citation in citations],
        }

        answer = self._structured_answer(question, chunks) or _extractive_answer(chunks)
        for token in re.split(r"(\s+)", answer):
            if token:
                yield {"event": "token", "data": {"text": token}}
