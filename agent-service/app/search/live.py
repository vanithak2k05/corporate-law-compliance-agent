"""Live web-search providers: Tavily and SerpAPI.

Both constrain results towards the official Indian legal domains, then
optionally fetch the page so the Source Verification agent has real text
to check a cited section against rather than a search snippet.
"""
from __future__ import annotations

import logging
import re
from datetime import date, datetime

import httpx

from ..config import get_settings
from .authority import SEARCH_ALLOWLIST, is_official
from .base import SearchHit, SearchProvider

logger = logging.getLogger(__name__)

_TAG = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_HTML = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")
_BLANK = re.compile(r"\n{3,}")

_DATE_PATTERNS = (
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
    re.compile(r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b", re.IGNORECASE),
)
_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}


def html_to_text(html: str, limit: int = 20000) -> str:
    text = _TAG.sub(" ", html)
    text = _HTML.sub("\n", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = _WS.sub(" ", text)
    text = _BLANK.sub("\n\n", text)
    return text.strip()[:limit]


def parse_any_date(text: str) -> date | None:
    for pattern in _DATE_PATTERNS:
        match = pattern.search(text or "")
        if not match:
            continue
        try:
            groups = match.groups()
            if len(groups) == 3 and groups[1].isdigit():
                return date(int(groups[0]), int(groups[1]), int(groups[2]))
            return date(int(groups[2]), _MONTHS[groups[1].lower()], int(groups[0]))
        except (ValueError, KeyError):
            continue
    return None


def extract_effective_date(text: str) -> date | None:
    """Look for 'with effect from <date>' / 'w.e.f. <date>' near the top."""
    window = (text or "")[:6000]
    for marker in ("with effect from", "w.e.f.", "shall come into force on", "effective from"):
        index = window.lower().find(marker)
        if index == -1:
            continue
        found = parse_any_date(window[index: index + 120])
        if found:
            return found
    return None


def _fetch_page(url: str, timeout: float) -> str:
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            response = client.get(
                url,
                headers={"User-Agent": "compliance-research-agent/1.0 (+legal research tool)"},
            )
            response.raise_for_status()
            ctype = response.headers.get("content-type", "")
            if "html" in ctype or "text" in ctype:
                return html_to_text(response.text)
            return ""
    except Exception as exc:
        logger.info("Page fetch failed for %s: %s", url, exc)
        return ""


class _LiveSearchBase(SearchProvider):
    def _enrich(self, hits: list[SearchHit]) -> list[SearchHit]:
        settings = get_settings()
        if not settings.fetch_page_content:
            return hits
        # Only spend fetches on official sources; secondary ones cannot
        # carry a statutory claim anyway.
        for hit in hits:
            if not hit.content and is_official(hit.url):
                hit.content = _fetch_page(hit.url, settings.http_timeout_s)
            if hit.content and not hit.effective_date:
                hit.effective_date = extract_effective_date(hit.content)
        return hits


class TavilySearch(_LiveSearchBase):
    name = "tavily"
    endpoint = "https://api.tavily.com/search"

    def __init__(self, api_key: str, timeout: float = 30.0) -> None:
        self.api_key = api_key
        self.timeout = timeout

    def search(self, query: str, max_results: int = 6) -> list[SearchHit]:
        payload = {
            "api_key": self.api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "advanced",
            "include_raw_content": True,
            "include_answer": False,
            # Bias hard towards primary sources; Tavily still returns the
            # best general results if the allowlist is thin for a query.
            "include_domains": SEARCH_ALLOWLIST,
        }
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(self.endpoint, json=payload)
            response.raise_for_status()
            body = response.json()

        hits: list[SearchHit] = []
        for item in body.get("results", []):
            content = item.get("raw_content") or item.get("content") or ""
            if content and "<" in content[:400]:
                content = html_to_text(content)
            hits.append(
                SearchHit(
                    url=item.get("url", ""),
                    title=item.get("title", ""),
                    snippet=(item.get("content") or "")[:320],
                    content=content,
                    published_at=parse_any_date(item.get("published_date", "") or ""),
                    score=float(item.get("score", 0.0) or 0.0),
                )
            )
        return self._enrich(hits)


class SerpAPISearch(_LiveSearchBase):
    name = "serpapi"
    endpoint = "https://serpapi.com/search.json"

    def __init__(self, api_key: str, timeout: float = 30.0) -> None:
        self.api_key = api_key
        self.timeout = timeout

    def search(self, query: str, max_results: int = 6) -> list[SearchHit]:
        site_filter = " OR ".join(f"site:{d}" for d in SEARCH_ALLOWLIST[:8])
        params = {
            "q": f"{query} ({site_filter})",
            "api_key": self.api_key,
            "engine": "google",
            "num": max_results,
            "gl": "in",
            "hl": "en",
        }
        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(self.endpoint, params=params)
            response.raise_for_status()
            body = response.json()

        hits: list[SearchHit] = []
        for rank, item in enumerate(body.get("organic_results", [])[:max_results]):
            hits.append(
                SearchHit(
                    url=item.get("link", ""),
                    title=item.get("title", ""),
                    snippet=item.get("snippet", "") or "",
                    content="",
                    published_at=parse_any_date(item.get("date", "") or ""),
                    score=round(1.0 / (rank + 1), 4),
                )
            )
        # SerpAPI returns no body text, so fetching is required to verify
        # anything. Force it on regardless of the global flag.
        settings = get_settings()
        for hit in hits:
            if is_official(hit.url):
                hit.content = _fetch_page(hit.url, settings.http_timeout_s)
                if hit.content:
                    hit.effective_date = extract_effective_date(hit.content)
        return hits
