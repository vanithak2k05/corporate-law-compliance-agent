"""Offline search provider: BM25 over the cached statutory corpus.

Stands in for Tavily/SerpAPI so the pipeline is runnable and the
evaluation benchmark is reproducible without network access or keys. The
retrieval contract it returns is identical to the live providers', so
nothing downstream knows the difference.
"""
from __future__ import annotations

import math
from collections import Counter

from ..corpus.loader import StatuteDocument, load_corpus
from ..verification.entailment import tokenize
from .base import SearchHit, SearchProvider

# BM25 parameters
_K1 = 1.4
_B = 0.72


class OfflineSearch(SearchProvider):
    name = "offline"

    def __init__(self) -> None:
        corpus = load_corpus()
        self.documents: list[StatuteDocument] = corpus.documents
        self._tokens: list[list[str]] = [tokenize(d.searchable_text()) for d in self.documents]
        self._freqs: list[Counter[str]] = [Counter(t) for t in self._tokens]
        self._lengths = [len(t) or 1 for t in self._tokens]
        self._avg_len = sum(self._lengths) / len(self._lengths) if self._lengths else 1.0

        n_docs = len(self.documents)
        df: Counter[str] = Counter()
        for tokens in self._tokens:
            for term in set(tokens):
                df[term] += 1
        self._idf = {
            term: math.log(1 + (n_docs - count + 0.5) / (count + 0.5))
            for term, count in df.items()
        }

    def _score(self, query_tokens: list[str], index: int) -> float:
        freqs = self._freqs[index]
        length = self._lengths[index]
        score = 0.0
        for term in query_tokens:
            tf = freqs.get(term, 0)
            if not tf:
                continue
            idf = self._idf.get(term, 0.0)
            denominator = tf + _K1 * (1 - _B + _B * length / self._avg_len)
            score += idf * (tf * (_K1 + 1)) / denominator
        return score

    def search(self, query: str, max_results: int = 6) -> list[SearchHit]:
        query_tokens = tokenize(query)
        if not query_tokens:
            return []

        scored: list[tuple[float, StatuteDocument]] = []
        for index, document in enumerate(self.documents):
            score = self._score(query_tokens, index)
            # Phrase bonus: an exact keyword phrase is far more telling than
            # the sum of its tokens.
            lowered = query.lower()
            for keyword in document.keywords:
                if len(keyword) > 4 and keyword.lower() in lowered:
                    score += 3.0
            if score > 0:
                scored.append((score, document))

        scored.sort(key=lambda pair: pair[0], reverse=True)

        hits: list[SearchHit] = []
        for score, document in scored[:max_results]:
            content = document.full_text()
            hits.append(
                SearchHit(
                    url=document.url,
                    title=f"{document.citation_label} - {document.title}",
                    snippet=document.provision_text[:320],
                    content=content,
                    published_at=document.last_amended,
                    effective_date=document.effective_date,
                    last_amended=document.last_amended,
                    corpus_id=document.id,
                    act=document.act,
                    section=document.section,
                    locator=document.locator,
                    score=round(score, 4),
                )
            )
        return hits
