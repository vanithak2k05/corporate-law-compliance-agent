"""Vector store abstraction: ChromaDB, FAISS, or in-memory.

Each research run gets its own ephemeral collection, because the
retrievable set is *that run's* freshly-retrieved web documents. A
persistent index across runs would quietly reintroduce the thing the
brief rules out - answering from a fixed document set rather than from
live search - and would let a stale page outlive its retrieval date.

Hybrid scoring: dense cosine similarity combined with BM25-style lexical
overlap. Pure dense retrieval is weak on exact section numbers and rupee
figures, which is exactly what has to be right here.
"""
from __future__ import annotations

import logging
import math
import uuid
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from ..config import get_settings
from ..verification.entailment import tokenize
from .embeddings import cosine, get_embedder

logger = logging.getLogger(__name__)

DENSE_WEIGHT = 0.6
LEXICAL_WEIGHT = 0.4


@dataclass
class StoredChunk:
    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    embedding: list[float] = field(default_factory=list)


@dataclass
class RetrievedChunk:
    id: str
    text: str
    metadata: dict[str, Any]
    score: float
    dense_score: float = 0.0
    lexical_score: float = 0.0


class VectorStore:
    backend = "memory"

    def add(self, chunks: list[StoredChunk]) -> None:  # pragma: no cover
        raise NotImplementedError

    def query(self, text: str, top_k: int) -> list[RetrievedChunk]:  # pragma: no cover
        raise NotImplementedError

    def close(self) -> None:
        return None


class _LexicalIndex:
    """Shared BM25 component for the hybrid score."""

    K1 = 1.4
    B = 0.72

    def __init__(self) -> None:
        self.docs: list[tuple[str, list[str]]] = []
        self.freqs: list[Counter[str]] = []
        self.idf: dict[str, float] = {}
        self.avg_len = 1.0

    def build(self, items: list[tuple[str, str]]) -> None:
        self.docs = [(doc_id, tokenize(text)) for doc_id, text in items]
        self.freqs = [Counter(tokens) for _, tokens in self.docs]
        lengths = [len(tokens) or 1 for _, tokens in self.docs]
        self.avg_len = sum(lengths) / len(lengths) if lengths else 1.0
        n = len(self.docs) or 1
        df: Counter[str] = Counter()
        for _, tokens in self.docs:
            for term in set(tokens):
                df[term] += 1
        self.idf = {
            term: math.log(1 + (n - count + 0.5) / (count + 0.5))
            for term, count in df.items()
        }

    def scores(self, query: str) -> dict[str, float]:
        q_tokens = tokenize(query)
        out: dict[str, float] = {}
        for (doc_id, tokens), freqs in zip(self.docs, self.freqs):
            length = len(tokens) or 1
            score = 0.0
            for term in q_tokens:
                tf = freqs.get(term, 0)
                if not tf:
                    continue
                denominator = tf + self.K1 * (1 - self.B + self.B * length / self.avg_len)
                score += self.idf.get(term, 0.0) * (tf * (self.K1 + 1)) / denominator
            out[doc_id] = score
        if out:
            peak = max(out.values()) or 1.0
            out = {k: v / peak for k, v in out.items()}
        return out


class MemoryStore(VectorStore):
    """Always available; used as the fallback for every other backend."""

    backend = "memory"

    def __init__(self) -> None:
        self.embedder = get_embedder()
        self.chunks: list[StoredChunk] = []
        self.lexical = _LexicalIndex()

    def add(self, chunks: list[StoredChunk]) -> None:
        texts = [c.text for c in chunks]
        vectors = self.embedder.embed(texts)
        for chunk, vector in zip(chunks, vectors):
            chunk.embedding = vector
        self.chunks.extend(chunks)
        self.lexical.build([(c.id, c.text) for c in self.chunks])

    def query(self, text: str, top_k: int) -> list[RetrievedChunk]:
        if not self.chunks:
            return []
        query_vector = self.embedder.embed_one(text)
        lexical_scores = self.lexical.scores(text)

        results: list[RetrievedChunk] = []
        for chunk in self.chunks:
            dense = cosine(query_vector, chunk.embedding) if chunk.embedding else 0.0
            dense = max(0.0, dense)
            lexical = lexical_scores.get(chunk.id, 0.0)
            results.append(
                RetrievedChunk(
                    id=chunk.id,
                    text=chunk.text,
                    metadata=chunk.metadata,
                    score=DENSE_WEIGHT * dense + LEXICAL_WEIGHT * lexical,
                    dense_score=round(dense, 4),
                    lexical_score=round(lexical, 4),
                )
            )
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]


class ChromaStore(VectorStore):
    """ChromaDB-backed store, one ephemeral collection per run."""

    backend = "chroma"

    def __init__(self, run_id: str) -> None:
        import chromadb  # imported lazily so the package is optional

        settings = get_settings()
        self.embedder = get_embedder()
        self.collection_name = f"run_{run_id.replace('-', '')[:32]}"
        self._client = chromadb.PersistentClient(path=settings.chroma_path)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self.lexical = _LexicalIndex()
        self._texts: list[tuple[str, str]] = []

    def add(self, chunks: list[StoredChunk]) -> None:
        if not chunks:
            return
        texts = [c.text for c in chunks]
        vectors = self.embedder.embed(texts)
        self._collection.add(
            ids=[c.id for c in chunks],
            documents=texts,
            embeddings=vectors,
            # Chroma metadata values must be scalars.
            metadatas=[
                {k: v for k, v in c.metadata.items() if isinstance(v, (str, int, float, bool))}
                for c in chunks
            ],
        )
        self._texts.extend((c.id, c.text) for c in chunks)
        self.lexical.build(self._texts)

    def query(self, text: str, top_k: int) -> list[RetrievedChunk]:
        if not self._texts:
            return []
        query_vector = self.embedder.embed_one(text)
        raw = self._collection.query(
            query_embeddings=[query_vector],
            n_results=min(top_k * 3, len(self._texts)),
            include=["documents", "metadatas", "distances"],
        )
        lexical_scores = self.lexical.scores(text)

        ids = (raw.get("ids") or [[]])[0]
        documents = (raw.get("documents") or [[]])[0]
        metadatas = (raw.get("metadatas") or [[]])[0]
        distances = (raw.get("distances") or [[]])[0]

        results: list[RetrievedChunk] = []
        for chunk_id, document, metadata, distance in zip(ids, documents, metadatas, distances):
            dense = max(0.0, 1.0 - float(distance))
            lexical = lexical_scores.get(chunk_id, 0.0)
            results.append(
                RetrievedChunk(
                    id=chunk_id,
                    text=document,
                    metadata=dict(metadata or {}),
                    score=DENSE_WEIGHT * dense + LEXICAL_WEIGHT * lexical,
                    dense_score=round(dense, 4),
                    lexical_score=round(lexical, 4),
                )
            )
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]

    def close(self) -> None:
        try:
            self._client.delete_collection(self.collection_name)
        except Exception as exc:
            logger.debug("Could not drop Chroma collection %s: %s", self.collection_name, exc)


class FaissStore(VectorStore):
    """FAISS flat inner-product index."""

    backend = "faiss"

    def __init__(self) -> None:
        import faiss  # type: ignore
        import numpy as np  # type: ignore

        self._faiss = faiss
        self._np = np
        self.embedder = get_embedder()
        self._index = faiss.IndexFlatIP(self.embedder.dim)
        self.chunks: list[StoredChunk] = []
        self.lexical = _LexicalIndex()

    def add(self, chunks: list[StoredChunk]) -> None:
        if not chunks:
            return
        vectors = self.embedder.embed([c.text for c in chunks])
        matrix = self._np.array(vectors, dtype="float32")
        self._index.add(matrix)
        self.chunks.extend(chunks)
        self.lexical.build([(c.id, c.text) for c in self.chunks])

    def query(self, text: str, top_k: int) -> list[RetrievedChunk]:
        if not self.chunks:
            return []
        query_vector = self._np.array([self.embedder.embed_one(text)], dtype="float32")
        k = min(top_k * 3, len(self.chunks))
        scores, indices = self._index.search(query_vector, k)
        lexical_scores = self.lexical.scores(text)

        results: list[RetrievedChunk] = []
        for dense, position in zip(scores[0], indices[0]):
            if position < 0:
                continue
            chunk = self.chunks[int(position)]
            lexical = lexical_scores.get(chunk.id, 0.0)
            dense_score = max(0.0, float(dense))
            results.append(
                RetrievedChunk(
                    id=chunk.id,
                    text=chunk.text,
                    metadata=chunk.metadata,
                    score=DENSE_WEIGHT * dense_score + LEXICAL_WEIGHT * lexical,
                    dense_score=round(dense_score, 4),
                    lexical_score=round(lexical, 4),
                )
            )
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]


def probe_backend() -> str:
    """Resolve which backend would actually serve retrieval, without
    building a store. Called at startup so GET /config is accurate from
    the first request rather than only after the first research run."""
    settings = get_settings()
    wanted = settings.vector_backend
    module = {"chroma": "chromadb", "faiss": "faiss"}.get(wanted)
    if module is None:
        settings.effective_vector_backend = "memory" if wanted != "memory" else wanted
        return settings.effective_vector_backend

    import importlib.util
    if importlib.util.find_spec(module) is None:
        settings.effective_vector_backend = "memory"
        settings.vector_fallback_reason = f"{module} is not installed"
    else:
        settings.effective_vector_backend = wanted
        settings.vector_fallback_reason = ""
    return settings.effective_vector_backend


def build_store(run_id: str | None = None) -> VectorStore:
    """Create the configured store, degrading to memory if unavailable."""
    settings = get_settings()
    run_id = run_id or uuid.uuid4().hex

    if settings.vector_backend == "chroma":
        try:
            store = ChromaStore(run_id)
            settings.effective_vector_backend = "chroma"
            settings.vector_fallback_reason = ""
            return store
        except Exception as exc:
            logger.warning("ChromaDB unavailable (%s); using the in-memory store", exc)
            settings.vector_fallback_reason = f"ChromaDB unavailable: {exc}"
    elif settings.vector_backend == "faiss":
        try:
            store = FaissStore()
            settings.effective_vector_backend = "faiss"
            settings.vector_fallback_reason = ""
            return store
        except Exception as exc:
            logger.warning("FAISS unavailable (%s); using the in-memory store", exc)
            settings.vector_fallback_reason = f"FAISS unavailable: {exc}"

    settings.effective_vector_backend = "memory"
    return MemoryStore()
