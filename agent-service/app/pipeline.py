"""Runs the workflow and shapes the result into the API contract."""
from __future__ import annotations

import logging
import time
import uuid

from .config import get_settings
from .graph.build import engine_name, get_workflow
from .graph.state import new_state
from .llm.base import Usage
from .schemas import (
    CompanyProfile,
    ResearchRequest,
    ResearchResponse,
    RunStatus,
    UsageStats,
)

logger = logging.getLogger(__name__)


def _cost(usage: Usage) -> float:
    settings = get_settings()
    return round(
        usage.prompt_tokens / 1_000_000 * settings.price_prompt_per_mtok
        + usage.completion_tokens / 1_000_000 * settings.price_completion_per_mtok,
        6,
    )


def run_research(request: ResearchRequest) -> ResearchResponse:
    settings = get_settings()
    run_id = request.run_id or str(uuid.uuid4())
    company = request.company or CompanyProfile()
    started = time.perf_counter()

    state = new_state(run_id, request.query, company, request.top_k or settings.retrieval_top_k)

    try:
        result = get_workflow().invoke(state)
    except Exception as exc:
        logger.exception("Research run %s failed", run_id)
        latency = int((time.perf_counter() - started) * 1000)
        return ResearchResponse(
            run_id=run_id,
            status=RunStatus.failed,
            query=request.query,
            company=company,
            error_message=f"{type(exc).__name__}: {exc}",
            warnings=state.get("warnings", []),
            trace=state.get("trace", []),
            usage=UsageStats(latency_ms=latency),
            providers=_providers(),
        )

    latency = int((time.perf_counter() - started) * 1000)
    usage: Usage = result.get("usage") or Usage()

    return ResearchResponse(
        run_id=run_id,
        status=result.get("status") or RunStatus.completed,
        query=request.query,
        company=company,
        understanding=result.get("understanding"),
        sources=result.get("sources", []),
        evidence=result.get("evidence", []),
        verification=result.get("verification"),
        findings=result.get("findings", []),
        summary=result.get("summary"),
        warnings=result.get("warnings", []),
        trace=result.get("trace", []),
        usage=UsageStats(
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            cost_usd=_cost(usage),
            latency_ms=latency,
        ),
        providers={
            **_providers(),
            "retrieval": result.get("retrieval_debug", {}),
            "search_queries_run": result.get("search_queries_run", []),
        },
    )


def _providers() -> dict:
    settings = get_settings()
    return {**settings.as_dict(), "workflow_engine": engine_name()}
