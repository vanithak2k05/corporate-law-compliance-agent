"""The five agents of the research workflow.

    query_understanding -> legal_research -> source_verification
                        -> applicability_analysis -> summary_generation

Each node is a plain function over `ResearchState`, which keeps them
unit-testable in isolation and makes the LangGraph wiring trivial.
"""
from __future__ import annotations

import logging
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from .. import rules
from ..config import get_settings
from ..corpus.loader import StatuteDocument, load_corpus
from ..llm import get_llm
from ..llm.base import LLMTask, Usage
from ..retrieval.chunking import chunk_text
from ..retrieval.store import StoredChunk, build_store
from ..rules import Tri
from ..schemas import (
    ApplicabilityFinding,
    ApplicabilityStatus,
    EvidenceChunk,
    NodeTrace,
    QueryIntent,
    QueryUnderstanding,
    ResearchSummary,
    RunStatus,
    SourceDocument,
    SummaryClaim,
)
from ..search import get_search
from ..search.authority import classify
from ..verification.claims import ClaimChecker, claims_from_text, extract_citations
from ..verification.entailment import lexical_support
from ..verification.verifier import SourceVerifier
from .state import ResearchState

logger = logging.getLogger(__name__)

# Broad sweeps added when the user asks "which acts apply to us" without
# naming one. Without this, a generic question only retrieves whatever
# happens to lexically match, and the compliance picture comes out thin.
DOMAIN_SWEEPS = [
    "Companies Act 2013 Section 135 CSR Section 138 internal audit Section 139 auditor rotation thresholds",
    "Companies Act 2013 Section 177 audit committee Section 149 independent directors woman director Section 203 key managerial personnel",
    "Companies Act 2013 Section 204 secretarial audit Section 129 consolidated financial statements subsidiary Section 2(85) small company",
    "CARO 2020 Companies Auditor's Report Order applicability Ind AS Indian Accounting Standards net worth",
    "Companies Act 2013 annual return AOC-4 MGT-7 MSME Form 1 micro small enterprise suppliers",
    "labour law compliance India EPF provident fund ESI gratuity bonus applicability employee threshold",
    "Factories Act 1948 registration licence canteen creche shelters welfare officer worker threshold manufacturing",
    "POSH Act internal committee maternity benefit apprentices contract labour principal employer applicability",
    "SEBI LODR listed entity obligations RBI FEMA FDI FC-GPR FLA return foreign investment reporting",
]

# A question is "broad" only when it asks to ENUMERATE obligations. Note
# what is deliberately absent: "applicable to", "apply to our", "do we
# need". Those appear in the narrowest questions too ("Is Section 138
# applicable to us?"), and treating them as broad fires nine extra
# sweeps, burying the one provision actually asked about in distractors.
BROAD_PATTERN = re.compile(
    r"\b(which|what|all|every|list|full|complete)\b[^.?]{0,45}?"
    r"\b(acts?|laws?|statutes?|regulations?|compliances?|obligations?|requirements?)\b",
    re.IGNORECASE,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _trace(state: ResearchState, node: str, started: float, start_dt: datetime,
           usage: Usage | None = None, **detail: Any) -> None:
    state.setdefault("trace", []).append(
        NodeTrace(
            node=node,
            started_at=start_dt,
            duration_ms=int((time.perf_counter() - started) * 1000),
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            detail=detail,
        )
    )


def _add_usage(state: ResearchState, usage: Usage) -> None:
    state["usage"] = state.get("usage", Usage()) + usage


def _warn(state: ResearchState, message: str) -> None:
    warnings = state.setdefault("warnings", [])
    if message not in warnings:
        warnings.append(message)


# =====================================================================
# 1. Query Understanding
# =====================================================================
def query_understanding(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    corpus = load_corpus()
    llm = get_llm()

    known_topics = [
        {
            "id": d.id,
            "act": d.act,
            "section": d.section,
            "title": d.title,
            "keywords": d.keywords,
            "legal_domains": d.legal_domains,
            "search_hint": d.search_hint,
            "fields": _fields_used(d),
        }
        for d in corpus.documents
        if d.authority_tier == "official"
    ]

    company = state["company"]
    result = llm.run(
        LLMTask.QUERY_UNDERSTANDING,
        {
            "query": state["query"],
            "company": company.model_dump(mode="json", exclude_none=False),
            "known_topics": known_topics,
        },
    )
    _add_usage(state, result.usage)
    if result.degraded:
        _warn(state, f"Query understanding degraded to the offline planner: {result.degraded_reason}")

    data = result.data or {}
    try:
        intent = QueryIntent(data.get("intent", "applicability"))
    except ValueError:
        intent = QueryIntent.applicability

    required = list(data.get("required_profile_fields") or [])
    missing = [
        f for f in required
        if getattr(company, f, None) in (None, "")
    ]

    understanding = QueryUnderstanding(
        intent=intent,
        normalised_query=data.get("normalised_query") or state["query"],
        legal_domains=list(data.get("legal_domains") or []),
        candidate_acts=list(data.get("candidate_acts") or []),
        entities=dict(data.get("entities") or {}),
        required_profile_fields=required,
        missing_profile_fields=missing,
        search_queries=list(data.get("search_queries") or [])[:get_settings().max_search_queries],
        time_sensitive=bool(data.get("time_sensitive")),
        out_of_scope_reason=data.get("out_of_scope_reason"),
        notes=data.get("notes"),
    )

    if not understanding.search_queries and intent is not QueryIntent.out_of_scope:
        understanding.search_queries = [state["query"][:200]]

    state["understanding"] = understanding
    if intent is QueryIntent.out_of_scope:
        state["status"] = RunStatus.out_of_scope

    _trace(state, "query_understanding", started, start_dt, result.usage,
           intent=intent.value, planned_queries=len(understanding.search_queries),
           provider=result.provider)
    return state


def _fields_used(document: StatuteDocument) -> list[str]:
    """Which company attributes a rule's condition tree reads."""
    found: list[str] = []

    def walk(node: Any) -> None:
        if not isinstance(node, dict):
            return
        for key in ("any", "all"):
            if key in node:
                for child in node[key]:
                    walk(child)
                return
        if "not" in node:
            walk(node["not"])
            return
        name = node.get("field")
        if name and name not in found:
            found.append(name)

    if document.applicability:
        walk(document.applicability.get("conditions"))
    return found


# =====================================================================
# 2. Legal Research (dynamic web search + retrieval)
# =====================================================================
def legal_research(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    settings = get_settings()
    understanding: QueryUnderstanding = state["understanding"]
    search = get_search()

    queries = list(understanding.search_queries)
    if _is_broad(state["query"], understanding) and understanding.intent in (
        QueryIntent.applicability, QueryIntent.general_legal
    ):
        for sweep in DOMAIN_SWEEPS:
            if sweep not in queries:
                queries.append(sweep)

    outcome = search.search_many(queries, settings.max_results_per_query)
    state["search_queries_run"] = outcome.queries_run
    for error in outcome.errors:
        _warn(state, error)

    retrieved_at = _now()
    sources: list[SourceDocument] = []
    store = build_store(state["run_id"])
    stored: list[StoredChunk] = []
    chunk_meta: dict[str, dict[str, Any]] = {}

    for hit in outcome.hits:
        tier, publisher, score = classify(hit.url)
        # The offline corpus knows its own tier; trust it over URL heuristics
        # since the example commentary domains are deliberately fictitious.
        if hit.corpus_id:
            document = load_corpus().by_id(hit.corpus_id)
            if document:
                tier = document.authority_tier
                publisher = document.publisher
                score = 1.0 if tier == "official" else 0.35

        source = SourceDocument(
            id=str(uuid.uuid4()),
            corpus_id=hit.corpus_id,
            url=hit.url,
            domain=hit.url.split("/")[2] if "//" in hit.url else "",
            title=hit.title or hit.url,
            publisher=publisher,
            authority_tier=tier,                     # type: ignore[arg-type]
            authority_score=score,
            retrieved_at=retrieved_at,
            published_at=hit.published_at,
            effective_date=hit.effective_date,
            content=hit.content or hit.snippet,
            raw_excerpt=(hit.content or hit.snippet or "")[:800],
        )
        sources.append(source)

        for piece in chunk_text(
            source.content,
            act_name=hit.act,
            section_ref=hit.section,
            max_chars=settings.chunk_chars,
            overlap=settings.chunk_overlap,
        ):
            chunk_id = str(uuid.uuid4())
            meta = {
                "source_id": source.id,
                "url": source.url,
                "authority_tier": tier,
                "act_name": piece.act_name or (hit.act or ""),
                "section_ref": piece.section_ref or (hit.section or ""),
                "corpus_id": hit.corpus_id or "",
                "locator": hit.locator or "",
            }
            chunk_meta[chunk_id] = meta
            stored.append(StoredChunk(id=chunk_id, text=piece.text, metadata=meta))

    if stored:
        store.add(stored)

    # Retrieve against each planned query and pool the results, so a
    # multi-part question is covered rather than collapsing to one topic.
    top_k = state.get("top_k") or settings.retrieval_top_k
    pooled: dict[str, tuple[float, Any]] = {}
    for query in [understanding.normalised_query or state["query"], *queries]:
        for hit in store.query(query, top_k):
            existing = pooled.get(hit.id)
            if not existing or hit.score > existing[0]:
                pooled[hit.id] = (hit.score, hit)

    ranked = sorted(pooled.values(), key=lambda pair: pair[0], reverse=True)

    # Keep every chunk that made some sub-query's top-K, so a broad question
    # gets a broad compliance picture, but prune the long tail: anything
    # well below the best match is noise and would dilute the citation and
    # source-authority metrics.
    if ranked:
        floor = ranked[0][0] * settings.evidence_score_floor
        ranked = [pair for pair in ranked if pair[0] >= floor]
    kept = ranked[: max(top_k, min(len(ranked), settings.max_evidence_chunks))]

    by_source = {s.id: s for s in sources}
    evidence: list[EvidenceChunk] = []
    for index, (score, hit) in enumerate(kept, start=1):
        meta = chunk_meta.get(hit.id, hit.metadata)
        source = by_source.get(meta.get("source_id", ""))
        evidence.append(
            EvidenceChunk(
                ref=f"E{index}",
                source_id=meta.get("source_id", ""),
                corpus_id=meta.get("corpus_id") or None,
                text=hit.text,
                act_name=meta.get("act_name") or None,
                section_ref=meta.get("section_ref") or None,
                retrieval_score=round(score, 4),
                rerank_score=round(hit.dense_score, 4),
                url=meta.get("url", ""),
                authority_tier=meta.get("authority_tier", "secondary"),
                retrieved_at=source.retrieved_at if source else retrieved_at,
                effective_date=source.effective_date if source else None,
            )
        )

    # Drop sources that contributed no retained chunk; they are noise in
    # the Source Viewer and distort the source-authority metric.
    used_source_ids = {c.source_id for c in evidence}
    state["sources"] = [s for s in sources if s.id in used_source_ids]
    state["evidence"] = evidence
    state["retrieval_debug"] = {
        "hits": len(outcome.hits),
        "chunks_indexed": len(stored),
        "chunks_retained": len(evidence),
        "vector_backend": store.backend,
    }
    store.close()

    if not evidence:
        _warn(state, "Dynamic search returned no usable source text for this question.")

    _trace(state, "legal_research", started, start_dt, None,
           queries=len(queries), sources=len(state["sources"]),
           chunks=len(evidence), backend=store.backend, provider=search.name)
    return state


def _is_broad(query: str, understanding: QueryUnderstanding) -> bool:
    """Should the domain sweeps be added to the search plan?"""
    # Naming a specific section is conclusive evidence of a narrow question.
    if understanding.entities.get("section"):
        return False
    return bool(BROAD_PATTERN.search(query or ""))


# =====================================================================
# 3. Source Verification
# =====================================================================
def source_verification(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    settings = get_settings()

    # Declared contradictions / supersessions from the corpus metadata.
    conflict_links = {
        d.id: d.conflicts_with
        for d in load_corpus().documents
        if d.conflicts_with
    }
    verifier = SourceVerifier(
        stale_after_days=settings.stale_after_days,
        conflict_links=conflict_links,
    )
    evidence, sources, report = verifier.verify(state.get("sources", []), state.get("evidence", []))
    state["evidence"] = evidence
    state["sources"] = sources
    state["verification"] = report

    for note in report.notes:
        _warn(state, note)

    verified_official = report.official_chunks
    verified_total = report.verified_chunks
    if verified_total < settings.min_total_chunks or verified_official < settings.min_official_chunks:
        state["status"] = RunStatus.insufficient_evidence

    _trace(state, "source_verification", started, start_dt, None,
           total=report.total_chunks, verified=report.verified_chunks,
           official=report.official_chunks, rejected=len(report.rejected_refs),
           conflicts=len(report.conflicts))
    return state


# =====================================================================
# 4. Applicability Analysis
# =====================================================================
def applicability_analysis(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    settings = get_settings()
    corpus = load_corpus()
    company = state["company"]
    evidence = [c for c in state.get("evidence", []) if c.section_verified]
    verification = state.get("verification")

    candidates = _candidate_documents(corpus.rule_documents, evidence)
    findings: list[ApplicabilityFinding] = []
    llm = get_llm()
    total_usage = Usage()

    for document, refs in candidates:
        evaluation = rules.evaluate(document.applicability, company)
        cited = [c for c in evidence if c.ref in refs]
        official_cited = [c for c in cited if c.authority_tier == "official"]

        if not official_cited:
            status = ApplicabilityStatus.not_established
            reason = (
                "No verified official source for this provision was retrieved in this run, "
                "so its applicability has not been established. This is not a finding that "
                "the provision does not apply."
            )
            confidence = 0.2
        else:
            status = {
                Tri.TRUE: ApplicabilityStatus.applicable,
                Tri.FALSE: ApplicabilityStatus.not_applicable,
                Tri.UNKNOWN: ApplicabilityStatus.conditional,
            }[evaluation.outcome]
            reason = rules.reason_text(evaluation)
            confidence = _confidence(evaluation, official_cited, document)

        missing = [
            rules.FIELD_LABELS.get(f, f) for f in evaluation.missing_fields
        ] if status is ApplicabilityStatus.conditional else []

        conflict_note = None
        if verification:
            for conflict in verification.conflicts:
                if set(conflict.refs) & set(refs):
                    conflict_note = conflict.description
                    break

        statutory_text = None
        if official_cited:
            statutory_text = max(official_cited, key=lambda c: c.retrieval_score).text

        effective = document.effective_date
        for chunk in official_cited:
            if chunk.effective_date and (not effective or chunk.effective_date > effective):
                effective = chunk.effective_date

        finding = ApplicabilityFinding(
            act_name=document.act,
            section_ref=document.section,
            rule_ref=document.rule_ref,
            status=status,
            company_factor=rules.company_factor(evaluation),
            reason=reason,
            threshold_text=document.threshold_text,
            threshold_json=document.applicability,
            compliance_requirement=document.compliance_requirement,
            due_date_text="; ".join(document.obligations[:2]) or None,
            effective_date=effective,
            statutory_text=statutory_text,
            missing_information=missing,
            confidence=round(confidence, 3),
            decided_by="rules_engine",
            conflict_note=conflict_note,
            citations=refs,
        )

        # The model contributes a practical note only, clearly separated
        # from the statutory layer and never allowed to alter the status.
        if official_cited:
            result = llm.run(
                LLMTask.FINDING_INTERPRETATION,
                {
                    "finding": finding.model_dump(mode="json"),
                    "company": company.model_dump(mode="json"),
                    "citation_refs": refs,
                    "evidence_block": _evidence_block(cited),
                },
            )
            total_usage = total_usage + result.usage
            interpretation = (result.data or {}).get("interpretation")
            if interpretation:
                finding.ai_interpretation = interpretation
                finding.decided_by = "rules_engine+llm"
            if result.degraded:
                _warn(state, f"Interpretation degraded to offline text: {result.degraded_reason}")

        findings.append(finding)

    order = {
        ApplicabilityStatus.applicable: 0,
        ApplicabilityStatus.conditional: 1,
        ApplicabilityStatus.not_applicable: 2,
        ApplicabilityStatus.not_established: 3,
    }
    findings.sort(key=lambda f: (order[f.status], -f.confidence, f.act_name))

    state["findings"] = findings
    _add_usage(state, total_usage)

    if not findings:
        _warn(state, "No provision in the retrieved evidence could be matched to a testable rule.")

    _trace(state, "applicability_analysis", started, start_dt, total_usage,
           findings=len(findings),
           applicable=sum(1 for f in findings if f.status is ApplicabilityStatus.applicable),
           conditional=sum(1 for f in findings if f.status is ApplicabilityStatus.conditional))
    return state


def _candidate_documents(
    rule_documents: list[StatuteDocument],
    evidence: list[EvidenceChunk],
) -> list[tuple[StatuteDocument, list[str]]]:
    """Match verified evidence to the rules it can support.

    Offline retrieval carries the corpus id, so the mapping is exact.
    Live retrieval has to be matched on act name and section reference,
    with a lexical floor so an unrelated page cannot pull in a rule.
    """
    out: list[tuple[StatuteDocument, list[str]]] = []
    for document in rule_documents:
        refs: list[str] = []
        for chunk in evidence:
            if _chunk_supports_document(chunk, document):
                refs.append(chunk.ref)
        if refs:
            out.append((document, refs))
    return out


# Words that appear in almost every Indian statute title and therefore
# carry no discriminating power when matching a chunk to a provision.
_GENERIC_ACT_WORDS = {
    "act", "acts", "rules", "rule", "order", "regulations", "regulation",
    "companies", "company", "india", "indian", "central", "amendment",
    "miscellaneous", "provisions", "section", "the", "and", "of", "for",
}


def _chunk_supports_document(chunk: EvidenceChunk, document: StatuteDocument) -> bool:
    """Decide whether a retrieved chunk is evidence FOR this provision.

    Precision matters far more than recall here. A chunk wrongly attached
    to a provision becomes that finding's citation, which is exactly the
    failure the citation checks exist to prevent - so the bar is high.
    """
    # Exact path: the provider told us which instrument the text came
    # from. Always true offline, and true for any live hit we could map.
    if chunk.corpus_id:
        return chunk.corpus_id == document.id

    # Live path: match on the act's distinctive words plus a section or
    # keyword hit. Both halves are required.
    text = chunk.text.lower()
    tokens = set(re.findall(r"[a-z0-9()]+", text))

    act_tokens = {
        t for t in re.findall(r"[a-z0-9]+", document.act.lower())
        if len(t) > 3 and t not in _GENERIC_ACT_WORDS
    }
    if act_tokens:
        hits = len(act_tokens & tokens)
        act_hit = hits >= max(1, round(len(act_tokens) * 0.6))
    else:
        # Title was entirely generic (e.g. "Companies Act, 2013"); fall
        # back to the year, which does discriminate.
        year = re.search(r"\b(19|20)\d{2}\b", document.act)
        act_hit = bool(year) and year.group(0) in text

    if not act_hit:
        return False

    section_hit = False
    if document.section:
        for number in re.findall(r"\d+[A-Za-z]*(?:\(\d+\))?", document.section):
            pattern = (
                r"\b(?:section|sec\.?|s\.|rule|regulation|paragraph|para\.?|clause)\s*"
                + re.escape(number.lower())
                + r"\b"
            )
            if re.search(pattern, text):
                section_hit = True
                break

    keyword_hits = sum(1 for kw in document.keywords if len(kw) > 4 and kw.lower() in text)

    if section_hit or keyword_hits >= 2:
        return True

    # Last resort: the chunk is close to a verbatim restatement.
    return lexical_support(document.provision_text[:600], chunk.text) >= 0.70


def _confidence(evaluation: rules.RuleEvaluation, cited: list[EvidenceChunk],
                document: StatuteDocument) -> float:
    base = {
        Tri.TRUE: 0.90,
        Tri.FALSE: 0.85,
        Tri.UNKNOWN: 0.45,
    }[evaluation.outcome]
    authority_bonus = 0.05 if any(c.authority_tier == "official" for c in cited) else -0.25
    breadth_bonus = min(0.05, 0.015 * len(cited))
    threshold_bonus = 0.03 if document.threshold_text else 0.0
    return max(0.05, min(0.99, base + authority_bonus + breadth_bonus + threshold_bonus))


def _evidence_block(chunks: list[EvidenceChunk], limit: int = 8) -> str:
    lines = []
    for chunk in chunks[:limit]:
        header = f"[{chunk.ref}] {chunk.act_name or ''} {chunk.section_ref or ''}".strip()
        lines.append(f"{header}\nSource: {chunk.url} (tier: {chunk.authority_tier})\n{chunk.text}")
    return "\n\n---\n\n".join(lines)


# =====================================================================
# 5. Summary Generation
# =====================================================================
def summary_generation(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    settings = get_settings()
    llm = get_llm()

    evidence = state.get("evidence", [])
    findings = state.get("findings", [])
    understanding = state.get("understanding")
    company = state["company"]

    missing_information = _collect_missing(state)

    result = llm.run(
        LLMTask.EXECUTIVE_SUMMARY,
        {
            "query": state["query"],
            "company": company.model_dump(mode="json"),
            "findings": [f.model_dump(mode="json") for f in findings],
            "evidence_block": _evidence_block([c for c in evidence if c.section_verified], limit=10),
            "missing_information": missing_information,
        },
    )
    _add_usage(state, result.usage)
    if result.degraded:
        _warn(state, f"Summary generation degraded to offline text: {result.degraded_reason}")

    data = result.data or {}
    raw_summary = data.get("executive_summary", "") or ""

    claims: list[SummaryClaim] = []
    for item in data.get("claims") or []:
        if not isinstance(item, dict) or not item.get("text"):
            continue
        section = item.get("section", "executive_summary")
        if section not in {
            "executive_summary", "acts_and_sections", "applicability",
            "obligations", "thresholds", "missing_information", "uncertainty",
        }:
            section = "executive_summary"
        kind = item.get("claim_kind", "statutory")
        if kind not in {"statutory", "interpretation", "procedural"}:
            kind = "statutory"
        claims.append(
            SummaryClaim(
                section=section,                                   # type: ignore[arg-type]
                text=item["text"],
                claim_kind=kind,                                   # type: ignore[arg-type]
                citations=list(item.get("citations") or []) or extract_citations(item["text"]),
            )
        )

    # A live model may return prose without a claim list; decompose it.
    if not claims and raw_summary:
        claims = claims_from_text(raw_summary, "executive_summary")

    # Each finding's interpretation is itself a claim and gets checked.
    for finding in findings:
        if finding.ai_interpretation:
            for claim in claims_from_text(
                finding.ai_interpretation, "applicability", claim_kind="interpretation"
            ):
                if not claim.citations:
                    claim.citations = finding.citations[:2]
                claims.append(claim)

    checker = ClaimChecker(
        [c for c in evidence if c.section_verified],
        threshold=settings.claim_support_threshold,
        drop_unsupported=settings.drop_unsupported_claims,
    )
    checked, claim_warnings = checker.check(claims)
    for warning in claim_warnings:
        _warn(state, warning)

    uncertainty = list(data.get("uncertainty_notes") or [])
    verification = state.get("verification")
    if verification:
        for conflict in verification.conflicts:
            if conflict.description not in uncertainty:
                uncertainty.append(conflict.description)
        if verification.rejected_refs:
            uncertainty.append(
                "The following retrieved passages failed section verification and were "
                f"excluded: {', '.join(verification.rejected_refs)}."
            )
    unsupported = [c for c in checked if not c.is_supported]
    if unsupported:
        uncertainty.append(
            f"{len(unsupported)} generated statement(s) could not be fully matched to the "
            "cited sources and are marked unsupported in the results."
        )
    if understanding and understanding.missing_profile_fields:
        uncertainty.append(
            "Company attributes required by at least one threshold were not supplied: "
            + ", ".join(understanding.missing_profile_fields) + "."
        )

    state["summary"] = ResearchSummary(
        executive_summary=raw_summary,
        claims=checked,
        uncertainty_notes=uncertainty,
        missing_information=missing_information,
    )
    if state.get("status") is None:
        state["status"] = RunStatus.completed

    _trace(state, "summary_generation", started, start_dt, result.usage,
           claims=len(checked), unsupported=len(unsupported), provider=result.provider)
    return state


def _collect_missing(state: ResearchState) -> list[str]:
    missing: list[str] = []
    understanding = state.get("understanding")
    if understanding:
        for field_name in understanding.missing_profile_fields:
            label = rules.FIELD_LABELS.get(field_name, field_name)
            if label not in missing:
                missing.append(label)
    for finding in state.get("findings", []):
        for item in finding.missing_information:
            if item not in missing:
                missing.append(item)
    return missing


# =====================================================================
# Terminal nodes
# =====================================================================
def finalize_out_of_scope(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    understanding = state.get("understanding")
    reason = (
        (understanding.out_of_scope_reason if understanding else None)
        or "This question falls outside Indian corporate, securities and labour compliance."
    )
    text = (
        f"{reason} No research was performed and no sources were retrieved, so no "
        "compliance conclusion is offered. Rephrase the question around an Indian "
        "company-law, securities or labour obligation and it will be researched."
    )
    state["status"] = RunStatus.out_of_scope
    state["summary"] = ResearchSummary(
        executive_summary=text,
        claims=[SummaryClaim(section="executive_summary", text=text, claim_kind="procedural",
                             is_supported=True, support_score=1.0)],
        uncertainty_notes=[],
        missing_information=[],
    )
    _trace(state, "finalize_out_of_scope", started, start_dt)
    return state


def finalize_insufficient(state: ResearchState) -> ResearchState:
    started, start_dt = time.perf_counter(), _now()
    verification = state.get("verification")
    settings = get_settings()

    detail = []
    if verification:
        detail.append(
            f"{verification.total_chunks} passage(s) were retrieved, "
            f"{verification.verified_chunks} passed section verification and "
            f"{verification.official_chunks} came from an official source."
        )
        if verification.rejected_refs:
            detail.append(
                f"Rejected for failing section verification: {', '.join(verification.rejected_refs)}."
            )
    detail.append(
        f"The configured minimum is {settings.min_total_chunks} verified passage(s) including "
        f"{settings.min_official_chunks} from an official source."
    )

    text = (
        "Insufficient evidence. The dynamic search did not return enough verified material "
        "from an authoritative source to answer this question safely, so no compliance "
        "conclusion is offered. " + " ".join(detail)
    )
    state["status"] = RunStatus.insufficient_evidence
    state["summary"] = ResearchSummary(
        executive_summary=text,
        claims=[SummaryClaim(section="executive_summary", text=text, claim_kind="procedural",
                             is_supported=True, support_score=1.0)],
        uncertainty_notes=[
            "No conclusion should be drawn from this run. Narrow the question, name the "
            "specific act or section, or retry with a live web-search provider configured."
        ],
        missing_information=_collect_missing(state),
    )
    _trace(state, "finalize_insufficient", started, start_dt)
    return state
