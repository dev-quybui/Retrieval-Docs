"""Embedding thủ công bằng feature hashing (không dùng AI model)."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from typing import Protocol

import numpy as np

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


class Embedder(Protocol):
    """Interface để dễ dàng thay bằng TF-IDF/BM25 implementation khác."""

    dim: int

    def embed(self, text: str) -> list[float]: ...

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]: ...


class HashingEmbedder:
    """Hash token (unigram + bigram) vào vector cố định, chuẩn hóa L2.

    Không cần lưu vocabulary, deterministic và không phụ thuộc model AI.
    """

    def __init__(self, dim: int = 1024) -> None:
        if dim <= 0:
            raise ValueError("dim phải lớn hơn 0")
        self.dim = dim

    def _features(self, text: str) -> list[tuple[str, float]]:
        tokens = _TOKEN_RE.findall(text.lower())
        features: list[tuple[str, float]] = [(token, 1.0) for token in tokens]
        features.extend(
            (f"{left} {right}", 0.5) for left, right in zip(tokens, tokens[1:], strict=False)
        )
        return features

    def embed(self, text: str) -> list[float]:
        vector = np.zeros(self.dim, dtype=np.float32)
        for feature, weight in self._features(text):
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest, "little") % self.dim
            vector[index] += weight

        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector /= norm
        return vector.tolist()

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]
