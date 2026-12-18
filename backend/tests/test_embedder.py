import numpy as np

from app.core.embedder import HashingEmbedder


def cosine(left: list[float], right: list[float]) -> float:
    return float(np.dot(np.asarray(left), np.asarray(right)))


def test_embedding_is_normalized_and_deterministic() -> None:
    embedder = HashingEmbedder(dim=256)
    first = embedder.embed("doanh số theo cửa hàng")
    second = embedder.embed("doanh số theo cửa hàng")

    assert first == second
    assert abs(float(np.linalg.norm(first)) - 1.0) < 1e-5


def test_similar_text_scores_higher() -> None:
    embedder = HashingEmbedder(dim=512)
    query = embedder.embed("công thức tính gross sales")
    similar = embedder.embed("gross sales được tính bằng công thức")
    unrelated = embedder.embed("thời tiết hôm nay tại hà nội")

    assert cosine(query, similar) > cosine(query, unrelated)


def test_embed_batch() -> None:
    embedder = HashingEmbedder(dim=64)
    vectors = embedder.embed_batch(["một", "hai", "ba"])

    assert len(vectors) == 3
    assert all(len(vector) == 64 for vector in vectors)
