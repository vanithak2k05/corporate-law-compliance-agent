"""Search provider factory."""
from __future__ import annotations

from functools import lru_cache

from ..config import get_settings
from .base import SearchHit, SearchOutcome, SearchProvider
from .offline import OfflineSearch

__all__ = ["SearchHit", "SearchOutcome", "SearchProvider", "get_search"]


@lru_cache(maxsize=1)
def get_search() -> SearchProvider:
    settings = get_settings()
    if settings.search_provider == "tavily":
        from .live import TavilySearch
        return TavilySearch(settings.tavily_api_key, settings.http_timeout_s)
    if settings.search_provider == "serpapi":
        from .live import SerpAPISearch
        return SerpAPISearch(settings.serpapi_api_key, settings.http_timeout_s)
    return OfflineSearch()
