"""CLI ingest PDF vào database (không cần chạy API).

Cách dùng:
    cd backend
    python scripts/ingest_pdf.py sample_docs/KD001_Gross_Sales.pdf
    python scripts/ingest_pdf.py sample_docs --recursive
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.db.database import SessionLocal, init_db  # noqa: E402
from app.db.models import Document, new_id  # noqa: E402
from app.services.document_service import process_document  # noqa: E402


def collect_pdfs(targets: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for target in targets:
        path = Path(target)
        if path.is_dir():
            pattern = "**/*.pdf" if recursive else "*.pdf"
            files.extend(sorted(path.glob(pattern)))
        elif path.suffix.lower() == ".pdf":
            files.append(path)
    return files


def ingest(path: Path) -> None:
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    db = SessionLocal()
    try:
        document = Document(
            id=new_id(),
            filename=path.name,
            file_path=str(path.resolve()),
            status="uploaded",
            doc_metadata={"source": "cli"},
        )
        db.add(document)
        db.commit()
        document_id = document.id
    finally:
        db.close()

    process_document(document_id)

    db = SessionLocal()
    try:
        document = db.get(Document, document_id)
        if document is None:
            print(f"[{path.name}] Không tìm thấy document sau khi xử lý")
        elif document.status == "ready":
            print(f"[{path.name}] OK - {document.chunk_count} chunks")
        else:
            print(f"[{path.name}] LỖI - {document.error_message}")
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest PDF vào RAG database")
    parser.add_argument("targets", nargs="+", help="File PDF hoặc thư mục")
    parser.add_argument("-r", "--recursive", action="store_true", help="Quét thư mục con")
    args = parser.parse_args()

    init_db()
    pdfs = collect_pdfs(args.targets, args.recursive)
    if not pdfs:
        print("Không tìm thấy PDF nào.")
        return 1

    for pdf in pdfs:
        ingest(pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
