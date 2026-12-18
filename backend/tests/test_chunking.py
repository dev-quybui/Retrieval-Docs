from app.core.chunking import chunk_document, chunk_text
from app.core.pdf_extractor import HEADERS, ExtractedDocument, PageContent


def test_chunk_text_respects_size() -> None:
    text = " ".join(f"tu{index}" for index in range(500))
    chunks = chunk_text(text, chunk_size=200, overlap=40)

    assert len(chunks) > 1
    assert all(len(chunk) <= 200 for chunk in chunks)
    assert chunks[0].startswith("tu0 ")
    assert chunks[-1].endswith("tu499")
    # Phần cuối chunk trước xuất hiện lại ở đầu chunk sau (overlap).
    assert chunks[0][-20:] in chunks[1]


def test_chunk_text_empty() -> None:
    assert chunk_text("   ") == []


def test_chunk_document_keeps_metadata() -> None:
    page = PageContent(
        page_number=2,
        title="KD999",
        metadata={},
        sections={header: "" for header in HEADERS},
    )
    page.sections["1. Định nghĩa"] = "Nội dung định nghĩa. " * 50
    document = ExtractedDocument(pages=[page], metadata={"title": "KD999"})

    chunks = chunk_document(document, chunk_size=120, overlap=20)

    assert len(chunks) > 1
    assert all(chunk.page_number == 2 for chunk in chunks)
    assert all(chunk.section == "1. Định nghĩa" for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
