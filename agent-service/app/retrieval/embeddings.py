"""Embeddings.

Default is a deterministic hashing vectoriser with sub-word character
n-grams. It needs no model download, no GPU and no network, it is stable
across runs (so the benchmark is reproducible), and on a corpus of
statutory text it performs respectably because legal retrieval is heavily
driven by exact terms - section numbers, act names, rupee figures - which
is precisely what a lexical representation preserves and a small dense
model tends to smear.

Set EMBEDDING_MODEL to a sentence-transformers model name to swap in real
dense embeddings; the rest of the system is unchanged.
"""
from __future__ import annotations

import hashlib
import logging
import math
import re
from functools import lru_cache

from ..config import get_settings
from ..verification.entailment import tokenize

logger = logging.getLogger(__name__)

_NGRAM = re.compile(r"[a-z0-9]+")


class Embedder:
    name = "base"
    dim = 0

    def embed(self, texts: list[str]) -> list[list[float]]:  # pragma: no cover
        raise NotImplementedError

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]


class HashingEmbedder(Embedder):
    """Signed hashing trick over tokens plus character 4-grams."""

    name = "hashing"

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    @staticmethod
    def _bucket(feature: str, dim: int) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        return value % dim, 1.0 if (value >> 63) & 1 else -1.0

    def _features(self, text: str) -> list[str]:
        tokens = tokenize(text)
        features = list(tokens)
        # Bigrams capture "internal audit", "woman director", "net worth".
        features += [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
        # Character 4-grams give robustness to morphology and typos.
        compact = "".join(_NGRAM.findall((text or "").lower()))
        features += [compact[i:i + 4] for i in range(0, max(0, len(compact) - 3), 2)][:600]
        return features

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self.dim
            for feature in self._features(text):
                index, sign = self._bucket(feature, self.dim)
                vector[index] += sign
            norm = math.sqrt(sum(v * v for v in vector)) or 1.0
            vectors.append([v / norm for v in vector])
        return vectors


class SentenceTransformerEmbedder(Embedder):
    """Optional dense embeddings. Only imported when explicitly selected."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # type: ignore

        self.name = model_name
        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return [list(map(float, v)) for v in vectors]


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    settings = get_settings()
    model = settings.embedding_model
    if model and model != "hashing":
        try:
            return SentenceTransformerEmbedder(model)
        except Exception as exc:
            logger.warning(
                "Could not load embedding model %s (%s); using the hashing embedder",
                model, exc,
            )
    return HashingEmbedder(settings.embedding_dim)


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
