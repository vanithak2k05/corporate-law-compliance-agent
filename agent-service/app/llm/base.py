"""LLM provider interface.

Nodes never talk to a vendor SDK directly. They name a *task* and pass a
context dictionary; the provider decides how to satisfy it. That keeps the
offline (deterministic, zero-key) path and the live path behind one
interface, and means a node's guardrails apply identically to both.
"""
from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class LLMTask(str, Enum):
    QUERY_UNDERSTANDING = "query_understanding"
    FINDING_INTERPRETATION = "finding_interpretation"
    EXECUTIVE_SUMMARY = "executive_summary"
    CLAIM_ENTAILMENT = "claim_entailment"


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            self.prompt_tokens + other.prompt_tokens,
            self.completion_tokens + other.completion_tokens,
        )


@dataclass
class LLMResult:
    data: dict[str, Any] = field(default_factory=dict)
    text: str = ""
    usage: Usage = field(default_factory=Usage)
    provider: str = "offline"
    model: str = "deterministic-offline"
    degraded: bool = False
    degraded_reason: str | None = None


class LLMProvider(ABC):
    name: str = "base"
    model: str = ""

    @abstractmethod
    def run(self, task: LLMTask, context: dict[str, Any]) -> LLMResult:
        ...


# ---------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------
_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


def parse_json_loose(raw: str) -> dict[str, Any]:
    """Models wrap JSON in prose or fences more often than they should."""
    if not raw:
        return {}
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned).strip()
    try:
        value = json.loads(cleaned)
        return value if isinstance(value, dict) else {"value": value}
    except json.JSONDecodeError:
        pass
    match = _JSON_BLOCK.search(cleaned)
    if match:
        try:
            value = json.loads(match.group(0))
            return value if isinstance(value, dict) else {"value": value}
        except json.JSONDecodeError:
            return {}
    return {}


def estimate_tokens(text: str) -> int:
    """Cheap, provider-agnostic token estimate (~4 chars/token).

    Used only when a provider does not return usage, and for the offline
    provider so the cost/latency dashboard still has a series to plot.
    """
    return max(1, len(text) // 4)
