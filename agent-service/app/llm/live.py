"""Live LLM providers (Gemini and OpenAI-compatible endpoints).

Both are thin HTTP clients rather than vendor SDKs: one dependency
(`httpx`), one code path to reason about, and an OpenAI-compatible base
URL covers Azure OpenAI, Groq, Together, vLLM and similar without new code.

Every call degrades to the deterministic offline handler on failure. A
compliance tool that returns a confident answer from a half-failed model
is worse than one that visibly falls back and says so, so the degradation
is recorded on the result and surfaced in the run's warnings.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

from .base import LLMProvider, LLMResult, LLMTask, Usage, parse_json_loose, estimate_tokens
from .offline import OfflineLLM
from .prompts import BUILDERS

logger = logging.getLogger(__name__)


class _LiveBase(LLMProvider):
    def __init__(self, timeout: float = 60.0) -> None:
        self.timeout = timeout
        self._fallback = OfflineLLM()

    def _call(self, system: str, user: str) -> tuple[str, Usage]:  # pragma: no cover
        raise NotImplementedError

    def run(self, task: LLMTask, context: dict[str, Any]) -> LLMResult:
        builder = BUILDERS[task.value]
        system, user = builder(context)
        try:
            raw, usage = self._call(system, user)
        except Exception as exc:  # network, auth, rate limit, bad gateway...
            logger.warning("LLM call failed for task %s (%s); falling back offline", task.value, exc)
            result = self._fallback.run(task, context)
            result.degraded = True
            result.degraded_reason = f"{self.name} call failed: {type(exc).__name__}: {exc}"
            result.provider = f"{self.name}->offline"
            return result

        data = parse_json_loose(raw)
        if not data:
            logger.warning("LLM returned unparseable JSON for task %s; falling back offline", task.value)
            result = self._fallback.run(task, context)
            result.degraded = True
            result.degraded_reason = f"{self.name} returned a response that was not valid JSON"
            result.provider = f"{self.name}->offline"
            result.usage = usage
            return result

        return LLMResult(
            data=data,
            text=raw,
            usage=usage,
            provider=self.name,
            model=self.model,
        )


class GeminiLLM(_LiveBase):
    name = "gemini"
    endpoint = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: str, model: str, timeout: float = 60.0) -> None:
        super().__init__(timeout)
        self.api_key = api_key
        self.model = model

    def _call(self, system: str, user: str) -> tuple[str, Usage]:
        url = f"{self.endpoint}/{self.model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
                "maxOutputTokens": 2048,
            },
        }
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, params={"key": self.api_key}, json=payload)
            response.raise_for_status()
            body = response.json()

        candidates = body.get("candidates") or []
        if not candidates:
            raise RuntimeError(f"Gemini returned no candidates: {body.get('promptFeedback')}")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)

        meta = body.get("usageMetadata", {})
        usage = Usage(
            prompt_tokens=int(meta.get("promptTokenCount", estimate_tokens(system + user))),
            completion_tokens=int(meta.get("candidatesTokenCount", estimate_tokens(text))),
        )
        return text, usage


class OpenAILLM(_LiveBase):
    name = "openai"

    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 60.0) -> None:
        super().__init__(timeout)
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def _call(self, system: str, user: str) -> tuple[str, Usage]:
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            response.raise_for_status()
            body = response.json()

        text = body["choices"][0]["message"]["content"] or ""
        meta = body.get("usage", {})
        usage = Usage(
            prompt_tokens=int(meta.get("prompt_tokens", estimate_tokens(system + user))),
            completion_tokens=int(meta.get("completion_tokens", estimate_tokens(text))),
        )
        return text, usage
