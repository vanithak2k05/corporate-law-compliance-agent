"""Runtime configuration for the agent service.

Every provider is pluggable and selected by environment variable so the
same image can run fully offline (deterministic, zero API keys) or against
live LLM + web-search providers.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("AGENT_DATA_DIR", APP_DIR.parent / "data"))
CORPUS_DIR = APP_DIR / "corpus"


def _flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _num(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


class Settings:
    """Resolved once per process."""

    def __init__(self) -> None:
        # ---- providers -------------------------------------------------
        # llm_provider:    offline | gemini | openai
        # search_provider: offline | tavily | serpapi
        self.llm_provider: str = os.getenv("LLM_PROVIDER", "offline").strip().lower()
        self.search_provider: str = os.getenv("SEARCH_PROVIDER", "offline").strip().lower()

        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        self.openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

        self.tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
        self.serpapi_api_key: str = os.getenv("SERPAPI_API_KEY", "")

        # If a provider is named but its key is absent, fall back to offline
        # rather than failing at request time.
        if self.llm_provider == "gemini" and not self.gemini_api_key:
            self.llm_provider = "offline"
            self.llm_fallback_reason = "GEMINI_API_KEY not set"
        elif self.llm_provider == "openai" and not self.openai_api_key:
            self.llm_provider = "offline"
            self.llm_fallback_reason = "OPENAI_API_KEY not set"
        else:
            self.llm_fallback_reason = ""

        if self.search_provider == "tavily" and not self.tavily_api_key:
            self.search_provider = "offline"
            self.search_fallback_reason = "TAVILY_API_KEY not set"
        elif self.search_provider == "serpapi" and not self.serpapi_api_key:
            self.search_provider = "offline"
            self.search_fallback_reason = "SERPAPI_API_KEY not set"
        else:
            self.search_fallback_reason = ""

        # ---- retrieval -------------------------------------------------
        # vector_backend: chroma | faiss | memory
        self.vector_backend: str = os.getenv("VECTOR_BACKEND", "chroma").strip().lower()
        # The backend that is actually serving retrieval. It diverges from
        # vector_backend when the configured library is not installed, and
        # /config must report what is running rather than what was asked
        # for - a reviewer reading a citation needs the real answer.
        self.effective_vector_backend: str = self.vector_backend
        self.vector_fallback_reason: str = ""
        self.chroma_path: str = os.getenv("CHROMA_PATH", str(DATA_DIR / "chroma"))
        self.faiss_path: str = os.getenv("FAISS_PATH", str(DATA_DIR / "faiss"))
        self.embedding_model: str = os.getenv("EMBEDDING_MODEL", "hashing")
        self.embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "512"))
        self.retrieval_top_k: int = int(os.getenv("RETRIEVAL_TOP_K", "8"))
        # Upper bound on the pooled evidence set across all sub-queries. A
        # broad "which acts apply to us" question legitimately needs far
        # more than top_k chunks to cover the compliance picture.
        self.max_evidence_chunks: int = int(os.getenv("MAX_EVIDENCE_CHUNKS", "48"))
        # Chunks scoring below this fraction of the best chunk are dropped
        # as noise before verification.
        self.evidence_score_floor: float = _num("EVIDENCE_SCORE_FLOOR", 0.22)
        self.chunk_chars: int = int(os.getenv("CHUNK_CHARS", "1200"))
        self.chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "150"))

        # ---- search ----------------------------------------------------
        self.max_results_per_query: int = int(os.getenv("MAX_RESULTS_PER_QUERY", "6"))
        self.max_search_queries: int = int(os.getenv("MAX_SEARCH_QUERIES", "6"))
        self.fetch_page_content: bool = _flag("FETCH_PAGE_CONTENT", False)
        self.http_timeout_s: float = _num("HTTP_TIMEOUT_S", 20.0)

        # ---- guardrails ------------------------------------------------
        # Minimum lexical/semantic support a claim needs before it is
        # allowed to stand unflagged.
        self.claim_support_threshold: float = _num("CLAIM_SUPPORT_THRESHOLD", 0.42)
        # Below this many verified official chunks we return
        # "insufficient evidence" rather than guessing.
        self.min_official_chunks: int = int(os.getenv("MIN_OFFICIAL_CHUNKS", "1"))
        self.min_total_chunks: int = int(os.getenv("MIN_TOTAL_CHUNKS", "2"))
        # A source older than this (by effective/published date) is marked stale.
        self.stale_after_days: int = int(os.getenv("STALE_AFTER_DAYS", "1825"))
        self.drop_unsupported_claims: bool = _flag("DROP_UNSUPPORTED_CLAIMS", False)

        # ---- costing (USD per 1M tokens) -------------------------------
        self.price_prompt_per_mtok: float = _num("PRICE_PROMPT_PER_MTOK", 0.15)
        self.price_completion_per_mtok: float = _num("PRICE_COMPLETION_PER_MTOK", 0.60)

        # ---- misc ------------------------------------------------------
        self.request_timeout_s: float = _num("AGENT_REQUEST_TIMEOUT_S", 180.0)
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

        DATA_DIR.mkdir(parents=True, exist_ok=True)

    @property
    def offline_mode(self) -> bool:
        return self.llm_provider == "offline" and self.search_provider == "offline"

    def as_dict(self) -> dict:
        return {
            "llm_provider": self.llm_provider,
            "llm_model": self.gemini_model if self.llm_provider == "gemini"
            else (self.openai_model if self.llm_provider == "openai" else "deterministic-offline"),
            "search_provider": self.search_provider,
            "vector_backend": self.effective_vector_backend,
            "vector_backend_configured": self.vector_backend,
            "vector_fallback_reason": self.vector_fallback_reason,
            "embedding_model": self.embedding_model,
            "offline_mode": self.offline_mode,
            "llm_fallback_reason": self.llm_fallback_reason,
            "search_fallback_reason": self.search_fallback_reason,
            "retrieval_top_k": self.retrieval_top_k,
            "claim_support_threshold": self.claim_support_threshold,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
