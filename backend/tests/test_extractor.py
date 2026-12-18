from pathlib import Path

import pytest

from app.core.pdf_extractor import HEADERS, PDFExtractionError, extract_pdf

FIXTURE = Path(__file__).parent / "fixtures" / "sample.pdf"


def test_extract_sample_pdf() -> None:
    document = extract_pdf(FIXTURE)

    assert len(document.pages) == 1
    page = document.pages[0]
    assert "KD001" in page.title
    assert page.sections["1. Định nghĩa"]
    assert "SUM(sale_order_line.price_subtotal)" in page.sections["3. Công thức"]
    assert set(page.sections) == set(HEADERS)


def test_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        extract_pdf("khong-ton-tai.pdf")


def test_invalid_pdf_raises(tmp_path: Path) -> None:
    bad_file = tmp_path / "bad.pdf"
    bad_file.write_text("not a pdf")
    with pytest.raises(PDFExtractionError):
        extract_pdf(bad_file)
