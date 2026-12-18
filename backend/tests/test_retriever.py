from sqlalchemy.orm import Session

from app.core.embedder import HashingEmbedder
from app.core.retriever import Retriever
from app.db.models import Chunk, Document


def test_retriever_returns_best_match(db: Session) -> None:
    embedder = HashingEmbedder(dim=256)
    document = Document(
        filename="sample.pdf",
        file_path="/tmp/sample.pdf",
        status="ready",
        chunk_count=2,
    )
    db.add(document)
    db.flush()

    contents = [
        "Gross Sales là tổng doanh số của các đơn hàng hợp lệ.",
        "Thời tiết hôm nay nhiều mây và có mưa.",
    ]
    for index, content in enumerate(contents):
        db.add(
            Chunk(
                document_id=document.id,
                content=content,
                embedding=embedder.embed(content),
                chunk_index=index,
                page_number=1,
                section="1. Định nghĩa",
            )
        )
    db.commit()

    results = Retriever(db, embedder).search("doanh số gross sales", top_k=2, threshold=0.0)

    assert results
    assert "Gross Sales" in results[0].content
    assert results[0].filename == "sample.pdf"


def test_retriever_empty_db(db: Session) -> None:
    results = Retriever(db, HashingEmbedder(dim=64)).search("bất kỳ", top_k=5)
    assert results == []
