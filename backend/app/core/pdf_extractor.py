"""Extract PDF theo format Sales Knowledge Base (13 mục cố định)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

HEADERS: list[str] = [
    "1. Định nghĩa",
    "2. Tên gọi tương đương",
    "3. Công thức",
    "4. Bảng nguồn",
    "5. Trường dữ liệu",
    "6. Quan hệ bảng",
    "7. Điều kiện tính toán",
    "8. Phương pháp tổng hợp",
    "9. Granularity và đơn vị",
    "10. Quy tắc bổ sung",
    "11. Phụ thuộc",
    "12. Câu hỏi kiểm thử",
    "13. Kết quả truy xuất kỳ vọng",
]


class PDFExtractionError(Exception):
    """Không thể đọc hoặc parse PDF."""


class ScannedPDFError(PDFExtractionError):
    """PDF không có text layer (thường là bản scan)."""


@dataclass
class PageContent:
    page_number: int
    title: str
    metadata: dict[str, str]
    sections: dict[str, str]


@dataclass
class ExtractedDocument:
    pages: list[PageContent] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def sections(self) -> dict[str, str]:
        """Gộp nội dung các trang theo từng header."""
        merged: dict[str, list[str]] = {header: [] for header in HEADERS}
        for page in self.pages:
            for header, content in page.sections.items():
                if content:
                    merged.setdefault(header, []).append(content)
        return {header: "\n\n".join(parts) for header, parts in merged.items()}


def _is_page_furniture(line: str) -> bool:
    if not line or line == "•":
        return True
    if line.upper().startswith("SALES KNOWLEDGE BASE"):
        return True
    return line.replace(" ", "").replace("/", "").isdigit()


def parse_page_text(
    page_text: str,
    page_number: int,
    headers: list[str] | None = None,
) -> PageContent:
    """Tách text của một trang thành title, metadata và 13 section."""
    section_headers = headers or HEADERS
    lines = [
        line.strip() for line in page_text.splitlines() if not _is_page_furniture(line.strip())
    ]

    preamble: list[str] = []
    section_lines: dict[str, list[str]] = {header: [] for header in section_headers}
    current_header: str | None = None

    for line in lines:
        if line in section_headers:
            current_header = line
        elif current_header is None:
            preamble.append(line)
        else:
            section_lines[current_header].append(line)

    metadata: dict[str, str] = {}
    for line in preamble[1:]:
        if ": " in line:
            key, value = line.split(": ", 1)
            metadata[key.strip()] = value.strip()

    return PageContent(
        page_number=page_number,
        title=preamble[0] if preamble else "",
        metadata=metadata,
        sections={header: "\n".join(parts).strip() for header, parts in section_lines.items()},
    )


def extract_pdf(path: str | Path, headers: list[str] | None = None) -> ExtractedDocument:
    """Đọc PDF và trả về cấu trúc pages/sections/metadata."""
    pdf_path = Path(path)
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file '{pdf_path}'")

    try:
        reader = PdfReader(str(pdf_path))
    except Exception as exc:  # pypdf ném nhiều loại lỗi khác nhau
        raise PDFExtractionError(f"Không thể mở PDF: {exc}") from exc

    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception as exc:
            raise PDFExtractionError("PDF được bảo vệ bằng mật khẩu") from exc

    if not reader.pages:
        raise PDFExtractionError("PDF không có trang nào")

    pages: list[PageContent] = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as exc:
            raise PDFExtractionError(f"Không thể đọc trang {page_number}: {exc}") from exc
        pages.append(parse_page_text(text, page_number, headers))

    has_text = any(page.title or any(page.sections.values()) for page in pages)
    if not has_text:
        raise ScannedPDFError("PDF không có text layer (có thể là bản scan)")

    metadata = dict(pages[0].metadata)
    metadata["page_count"] = str(len(pages))
    return ExtractedDocument(pages=pages, metadata=metadata)
