"""Web search provider interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date


@dataclass
class SearchHit:
    url: str
    title: str
    snippet: str = ""
    content: str = ""
    published_at: date | None = None
    effective_date: date | None = None
    last_amended: date | None = None
    # Set only by the offline provider, which knows the corpus document id.
    corpus_id: str | None = None
    act: str | None = None
    section: str | None = None
    locator: str | None = None
    score: float = 0.0
    query: str = ""

    def key(self) -> str:
        return self.corpus_id or self.url


@dataclass
class SearchOutcome:
    hits: list[SearchHit] = field(default_factory=list)
    queries_run: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    provider: str = "offline"


class SearchProvider(ABC):
    name: str = "base"

    @abstractmethod
    def search(self, query: str, max_results: int = 6) -> list[SearchHit]:
        ...

    def search_many(self, queries: list[str], max_results: int = 6) -> SearchOutcome:
        outcome = SearchOutcome(provider=self.name)
        seen: set[str] = set()
        for query in queries:
            outcome.queries_run.append(query)
            try:
                hits = self.search(query, max_results)
            except Exception as exc:
                outcome.errors.append(f"{self.name} search failed for {query!r}: {exc}")
                continue
            for hit in hits:
                hit.query = query
                if hit.key() in seen:
                    continue
                seen.add(hit.key())
                outcome.hits.append(hit)
        return outcome
