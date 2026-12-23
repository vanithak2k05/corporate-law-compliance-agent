"""Shared state passed between agents in the workflow."""
from __future__ import annotations

from typing import Any, TypedDict

from ..llm.base import Usage
from ..schemas import (
    ApplicabilityFinding,
    CompanyProfile,
    EvidenceChunk,
    NodeTrace,
    QueryUnderstanding,
    ResearchSummary,
    RunStatus,
    SourceDocument,
    VerificationReport,
)


class ResearchState(TypedDict, total=False):
    # inputs
    run_id: str
    query: str
    company: CompanyProfile
    top_k: int

    # produced by each agent in turn
    understanding: QueryUnderstanding
    sources: list[SourceDocument]
    evidence: list[EvidenceChunk]
    verification: VerificationReport
    findings: list[ApplicabilityFinding]
    summary: ResearchSummary

    # control + bookkeeping
    status: RunStatus
    warnings: list[str]
    errors: list[str]
    trace: list[NodeTrace]
    usage: Usage
    search_queries_run: list[str]
    retrieval_debug: dict[str, Any]


def new_state(run_id: str, query: str, company: CompanyProfile | None, top_k: int) -> ResearchState:
    return ResearchState(
        run_id=run_id,
        query=query,
        company=company or CompanyProfile(),
        top_k=top_k,
        warnings=[],
        errors=[],
        trace=[],
        usage=Usage(),
        search_queries_run=[],
        retrieval_debug={},
        sources=[],
        evidence=[],
        findings=[],
    )
