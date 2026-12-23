"""Pydantic contracts shared by the HTTP API and the LangGraph workflow.

These are the single source of truth for the shape of a research result;
the NestJS backend persists exactly these fields and the React frontend
renders them.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------
# Company profile
# ---------------------------------------------------------------------
class CompanyType(str, Enum):
    private_limited = "private_limited"
    public_limited = "public_limited"
    listed_public = "listed_public"
    opc = "opc"
    llp = "llp"
    section_8 = "section_8"
    partnership = "partnership"


class CompanyProfile(BaseModel):
    """All monetary fields are in INR crore. `None` means 'not provided',
    which is materially different from zero and is reported as missing
    information rather than silently assumed."""

    id: str | None = None
    name: str = "Unnamed company"
    cin: str | None = None
    company_type: CompanyType = CompanyType.private_limited
    is_listed: bool = False
    industry: str | None = None

    turnover_inr_cr: float | None = None
    paid_up_capital_inr_cr: float | None = None
    net_worth_inr_cr: float | None = None
    net_profit_inr_cr: float | None = None
    borrowings_inr_cr: float | None = None
    deposits_inr_cr: float | None = None

    employee_count: int | None = None
    women_employee_count: int | None = None
    contract_worker_count: int | None = None

    has_subsidiary: bool | None = None
    is_subsidiary: bool | None = None
    has_foreign_investment: bool | None = None
    uses_power_in_mfg: bool | None = None

    state: str | None = None
    incorporation_date: date | None = None
    financial_year_end: str | None = "31-03"
    notes: str | None = None

    def label(self, field: str) -> str:
        value = getattr(self, field, None)
        if value is None:
            return f"{field} = not provided"
        return f"{field} = {value}"


# ---------------------------------------------------------------------
# Query understanding
# ---------------------------------------------------------------------
class QueryIntent(str, Enum):
    applicability = "applicability"
    obligation_detail = "obligation_detail"
    threshold_lookup = "threshold_lookup"
    amendment_check = "amendment_check"
    general_legal = "general_legal"
    out_of_scope = "out_of_scope"


class QueryUnderstanding(BaseModel):
    intent: QueryIntent = QueryIntent.applicability
    normalised_query: str = ""
    legal_domains: list[str] = Field(default_factory=list)
    candidate_acts: list[str] = Field(default_factory=list)
    entities: dict[str, Any] = Field(default_factory=dict)
    required_profile_fields: list[str] = Field(default_factory=list)
    missing_profile_fields: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(default_factory=list)
    time_sensitive: bool = False
    out_of_scope_reason: str | None = None
    notes: str | None = None


# ---------------------------------------------------------------------
# Sources and evidence
# ---------------------------------------------------------------------
AuthorityTier = Literal["official", "secondary"]


class SourceDocument(BaseModel):
    id: str
    # Stable identifier of the underlying instrument when it is known
    # (always in offline mode, best-effort in live mode). Used by the
    # evaluation module to score retrieval against gold document ids.
    corpus_id: str | None = None
    url: str
    domain: str = ""
    title: str = ""
    publisher: str | None = None
    authority_tier: AuthorityTier = "secondary"
    authority_score: float = 0.0
    retrieved_at: datetime
    published_at: date | None = None
    effective_date: date | None = None
    is_stale: bool = False
    content: str = ""
    raw_excerpt: str = ""


class EvidenceChunk(BaseModel):
    ref: str                       # stable handle used in text, e.g. "E3"
    source_id: str
    corpus_id: str | None = None
    text: str
    act_name: str | None = None
    section_ref: str | None = None
    retrieval_score: float = 0.0
    rerank_score: float = 0.0
    section_verified: bool = False
    verification_note: str | None = None
    # Denormalised for convenience in the UI
    url: str = ""
    authority_tier: AuthorityTier = "secondary"
    retrieved_at: datetime | None = None
    effective_date: date | None = None


# ---------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------
class ConflictNote(BaseModel):
    topic: str
    description: str
    refs: list[str] = Field(default_factory=list)


class VerificationReport(BaseModel):
    total_chunks: int = 0
    verified_chunks: int = 0
    official_chunks: int = 0
    stale_chunks: int = 0
    rejected_refs: list[str] = Field(default_factory=list)
    conflicts: list[ConflictNote] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)

    @property
    def source_authority_rate(self) -> float:
        return self.official_chunks / self.total_chunks if self.total_chunks else 0.0


# ---------------------------------------------------------------------
# Applicability
# ---------------------------------------------------------------------
class ApplicabilityStatus(str, Enum):
    applicable = "applicable"
    conditional = "conditional"
    not_applicable = "not_applicable"
    not_established = "not_established"


class ApplicabilityFinding(BaseModel):
    act_name: str
    section_ref: str | None = None
    rule_ref: str | None = None
    status: ApplicabilityStatus
    company_factor: str | None = None
    reason: str = ""
    threshold_text: str | None = None
    threshold_json: dict[str, Any] | None = None
    compliance_requirement: str = ""
    due_date_text: str | None = None
    effective_date: date | None = None
    statutory_text: str | None = None
    ai_interpretation: str | None = None
    missing_information: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    decided_by: str = "rules_engine"
    conflict_note: str | None = None
    citations: list[str] = Field(default_factory=list)   # evidence refs


# ---------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------
ClaimKind = Literal["statutory", "interpretation", "procedural"]
SummarySection = Literal[
    "executive_summary",
    "acts_and_sections",
    "applicability",
    "obligations",
    "thresholds",
    "missing_information",
    "uncertainty",
]


class SummaryClaim(BaseModel):
    section: SummarySection
    text: str
    claim_kind: ClaimKind = "statutory"
    citations: list[str] = Field(default_factory=list)
    is_supported: bool = False
    support_score: float = 0.0
    flagged_reason: str | None = None


class ResearchSummary(BaseModel):
    executive_summary: str = ""
    claims: list[SummaryClaim] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------
# Run envelope
# ---------------------------------------------------------------------
class RunStatus(str, Enum):
    completed = "completed"
    insufficient_evidence = "insufficient_evidence"
    out_of_scope = "out_of_scope"
    failed = "failed"


class NodeTrace(BaseModel):
    node: str
    started_at: datetime
    duration_ms: int
    prompt_tokens: int = 0
    completion_tokens: int = 0
    detail: dict[str, Any] = Field(default_factory=dict)


class UsageStats(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: int = 0


class ResearchRequest(BaseModel):
    query: str
    company: CompanyProfile | None = None
    run_id: str | None = None
    top_k: int | None = None


class ResearchResponse(BaseModel):
    run_id: str
    status: RunStatus
    query: str
    company: CompanyProfile | None = None
    understanding: QueryUnderstanding | None = None
    sources: list[SourceDocument] = Field(default_factory=list)
    evidence: list[EvidenceChunk] = Field(default_factory=list)
    verification: VerificationReport | None = None
    findings: list[ApplicabilityFinding] = Field(default_factory=list)
    summary: ResearchSummary | None = None
    warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None
    trace: list[NodeTrace] = Field(default_factory=list)
    usage: UsageStats = Field(default_factory=UsageStats)
    providers: dict[str, Any] = Field(default_factory=dict)
    disclaimer: str = (
        "Generated by an automated research system from the cited sources. "
        "This is informational output, not legal advice. Verify every "
        "citation against the linked official source before acting on it."
    )
