"""LLM provider factory."""
from __future__ import annotations

from functools import lru_cache

from ..config import get_settings
from .base import LLMProvider, LLMResult, LLMTask, Usage
from .offline import OfflineLLM

__all__ = ["LLMProvider", "LLMResult", "LLMTask", "Usage", "get_llm"]


@lru_cache(maxsize=1)
def get_llm() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "gemini":
        from .live import GeminiLLM
        return GeminiLLM(settings.gemini_api_key, settings.gemini_model, settings.http_timeout_s * 3)
    if settings.llm_provider == "openai":
        from .live import OpenAILLM
        return OpenAILLM(
            settings.openai_api_key,
            settings.openai_model,
            settings.openai_base_url,
            settings.http_timeout_s * 3,
        )
    return OfflineLLM()
