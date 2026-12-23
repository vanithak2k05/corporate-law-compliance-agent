"""Metric definitions.

Grouped exactly as the brief groups them:

  hallucination / reliability : faithfulness, unsupported claim rate,
                                citation precision, citation coverage,
                                source authority rate
  retrieval                   : Precision@K, Recall@K, MRR, context relevance
  applicability               : classification accuracy, threshold extraction
                                accuracy, legal section accuracy,
                                effective-date accuracy
  system                      : latency, token usage, cost per query, failure rate

Each function scores a single run; `aggregate` averages them over the
benchmark.
"""
from __future__ import annotations

import re
import statistics
from typing import Any

from ..schemas import ResearchResponse, RunStatus
from ..verification.claims import citation_metrics
from ..verification.entailment import lexical_support

DEFAULT_K = 10

# Indian statutory drafting spells thresholds out: "Ten or more employees",
# "Twenty or more persons employed", "rupees five hundred crore". A metric
# that only looked for digits scored those as a miss, which measured
# formatting rather than correctness. These are read back to numbers so the
# metric asks the question it is meant to ask: was the right threshold
# reported, however it was written?
_UNITS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_MULTIPLIERS = {"hundred": 100, "thousand": 1000}


def spelled_numbers(text: str) -> set[str]:
    """Every number written in words in `text`, as digit strings.

    Handles the compounds that actually occur in these statutes, e.g.
    "five hundred" -> 500, "one thousand" -> 1000, "twenty five" -> 25.
    Scale words that are units rather than multipliers ("crore", "lakh")
    are deliberately ignored: thresholds are already expressed in crore,
    so "five hundred crore" must read as 500, not 5,000,000,000.
    """
    found: set[str] = set()
    tokens = re.findall(r"[a-z]+", (text or "").lower())

    current = 0
    pending = False
    for token in tokens:
        if token in _UNITS:
            current = current + _UNITS[token] if pending else _UNITS[token]
            pending = True
        elif token in _TENS:
            current = _TENS[token]
            pending = True
        elif token in _MULTIPLIERS and pending:
            current *= _MULTIPLIERS[token]
        elif token in ("and", "or", "crore", "lakh", "rupees", "rs", "more", "per", "cent"):
            # Connectives and scale words do not end a number phrase.
            continue
        else:
            if pending:
                found.add(str(current))
            current, pending = 0, False
    if pending:
        found.add(str(current))
    return found


# ---------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------
def retrieval_metrics(
    response: ResearchResponse,
    relevant_doc_ids: list[str],
    k: int = DEFAULT_K,
) -> dict[str, float]:
    """Computed over the ranked evidence chunks, deduplicated by document.

    Deduplicating matters: three chunks from one act are one retrieval
    success, not three, and scoring them as three would flatter the system.
    """
    ranked: list[str] = []
    for chunk in response.evidence:
        doc_id = chunk.corpus_id
        if doc_id and doc_id not in ranked:
            ranked.append(doc_id)

    if not relevant_doc_ids:
        # Nothing should have been retrieved (out-of-scope cases).
        clean = 1.0 if not ranked else 0.0
        return {
            "precision_at_1": clean,
            "precision_at_3": clean,
            "precision_at_k": clean,
            "recall_at_k": 1.0,
            "mrr": clean,
            "context_relevance": 1.0,
            "retrieved_docs": len(ranked),
        }

    gold = set(relevant_doc_ids)
    top = ranked[:k]
    hits = [d for d in top if d in gold]

    precision = len(hits) / len(top) if top else 0.0
    recall = len(set(top) & gold) / len(gold)

    mrr = 0.0
    for rank, doc_id in enumerate(ranked, start=1):
        if doc_id in gold:
            mrr = 1.0 / rank
            break

    query = response.understanding.normalised_query if response.understanding else response.query
    relevances = [lexical_support(query, chunk.text) for chunk in response.evidence[:k]]
    context_relevance = statistics.fmean(relevances) if relevances else 0.0

    def precision_at(n: int) -> float:
        window = ranked[:n]
        return len([d for d in window if d in gold]) / len(window) if window else 0.0

    return {
        # Precision@1 and @3 are the honest headline for this workload.
        # Precision@10 is structurally capped when the gold set is small:
        # a case whose gold set is one document can score at most 0.1 at
        # k=10 even with that document ranked first, which says more about
        # the denominator than about the retriever.
        "precision_at_1": round(precision_at(1), 4),
        "precision_at_3": round(precision_at(3), 4),
        "precision_at_k": round(precision, 4),
        "recall_at_k": round(recall, 4),
        "mrr": round(mrr, 4),
        "context_relevance": round(context_relevance, 4),
        "retrieved_docs": len(ranked),
    }


# ---------------------------------------------------------------------
# Hallucination / reliability
# ---------------------------------------------------------------------
def reliability_metrics(response: ResearchResponse) -> dict[str, float]:
    claims = response.summary.claims if response.summary else []
    base = citation_metrics(claims, response.evidence)

    verification = response.verification
    if verification and verification.total_chunks:
        authority = verification.official_chunks / verification.total_chunks
        verified_rate = verification.verified_chunks / verification.total_chunks
    else:
        authority = 1.0 if response.status is RunStatus.out_of_scope else 0.0
        verified_rate = 1.0 if response.status is RunStatus.out_of_scope else 0.0

    base.update({
        "source_authority_rate": round(authority, 4),
        "section_verification_rate": round(verified_rate, 4),
        "rejected_citations": len(verification.rejected_refs) if verification else 0,
    })
    return base


# ---------------------------------------------------------------------
# Applicability
# ---------------------------------------------------------------------
def _finding_for(response: ResearchResponse, doc_id: str, corpus_index: dict[str, Any]):
    """Locate the finding produced for a gold corpus document."""
    document = corpus_index.get(doc_id)
    if not document:
        return None
    for finding in response.findings:
        if finding.act_name == document.act and (finding.section_ref or None) == (document.section or None):
            return finding
    return None


def applicability_metrics(
    response: ResearchResponse,
    expected: dict[str, Any],
    corpus_index: dict[str, Any],
) -> dict[str, Any]:
    expected_findings: list[dict[str, Any]] = expected.get("findings", []) or []

    # --- classification accuracy ---------------------------------
    correct = 0
    detail: list[dict[str, Any]] = []
    for item in expected_findings:
        doc_id = item["doc_id"]
        finding = _finding_for(response, doc_id, corpus_index)
        actual = finding.status.value if finding else "missing"
        ok = actual == item["status"]

        # A conditional result must also name what is missing.
        wanted_missing = item.get("missing_information_contains") or []
        missing_ok = True
        if ok and wanted_missing and finding:
            blob = " ".join(finding.missing_information).lower()
            missing_ok = all(token.lower() in blob for token in wanted_missing)
            ok = ok and missing_ok

        correct += 1 if ok else 0
        detail.append({
            "doc_id": doc_id,
            "expected": item["status"],
            "actual": actual,
            "missing_information_ok": missing_ok,
            "passed": ok,
        })

    classification_accuracy = correct / len(expected_findings) if expected_findings else None

    # --- legal section accuracy -----------------------------------
    expected_sections = expected.get("expected_sections") or []
    if expected_sections:
        produced = {
            re.sub(r"\s+", " ", (f.section_ref or "")).strip().lower()
            for f in response.findings
        }
        matched = sum(
            1 for s in expected_sections
            if re.sub(r"\s+", " ", s).strip().lower() in produced
        )
        section_accuracy = matched / len(expected_sections)
    else:
        section_accuracy = None

    # --- threshold extraction accuracy ----------------------------
    expected_thresholds: dict[str, list[str]] = expected.get("expected_thresholds") or {}
    if expected_thresholds:
        total = 0
        found = 0
        for doc_id, numbers in expected_thresholds.items():
            finding = _finding_for(response, doc_id, corpus_index)
            text = (finding.threshold_text or "") if finding else ""
            digits = set(re.findall(r"\d[\d,]*", text.replace(",", "")))
            digits |= spelled_numbers(text)
            for number in numbers:
                total += 1
                if number in digits:
                    found += 1
        threshold_accuracy = found / total if total else None
    else:
        threshold_accuracy = None

    # --- effective-date accuracy ----------------------------------
    expected_dates: dict[str, str] = expected.get("expected_effective_dates") or {}
    if expected_dates:
        total = 0
        found = 0
        for doc_id, iso in expected_dates.items():
            finding = _finding_for(response, doc_id, corpus_index)
            total += 1
            if finding and finding.effective_date and finding.effective_date.isoformat() == iso:
                found += 1
        date_accuracy = found / total if total else None
    else:
        date_accuracy = None

    # --- scenario-specific behavioural checks ---------------------
    conflict_detected = bool(response.verification and response.verification.conflicts)
    conflict_ok = (
        conflict_detected if expected.get("expect_conflict") else True
    )
    missing_flagged = bool(response.summary and response.summary.missing_information)
    missing_ok = missing_flagged if expected.get("must_flag_missing") else True
    no_findings_ok = (
        (len(response.findings) == 0) if expected.get("expect_no_findings") else True
    )
    status_ok = response.status.value == expected.get("status", "completed")

    return {
        "classification_accuracy": round(classification_accuracy, 4) if classification_accuracy is not None else None,
        "legal_section_accuracy": round(section_accuracy, 4) if section_accuracy is not None else None,
        "threshold_extraction_accuracy": round(threshold_accuracy, 4) if threshold_accuracy is not None else None,
        "effective_date_accuracy": round(date_accuracy, 4) if date_accuracy is not None else None,
        "status_ok": status_ok,
        "conflict_detection_ok": conflict_ok,
        "conflict_detected": conflict_detected,
        "missing_information_ok": missing_ok,
        "no_findings_ok": no_findings_ok,
        "classification_detail": detail,
    }


# ---------------------------------------------------------------------
# System
# ---------------------------------------------------------------------
def system_metrics(response: ResearchResponse) -> dict[str, Any]:
    return {
        "latency_ms": response.usage.latency_ms,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.prompt_tokens + response.usage.completion_tokens,
        "cost_usd": response.usage.cost_usd,
        "failed": response.status is RunStatus.failed,
        "warnings": len(response.warnings),
    }


# ---------------------------------------------------------------------
# Pass / fail
# ---------------------------------------------------------------------
def case_passed(scored: dict[str, Any], max_unsupported_rate: float = 0.25) -> bool:
    applicability = scored["applicability"]
    reliability = scored["reliability"]

    if not applicability["status_ok"]:
        return False
    if not applicability["conflict_detection_ok"]:
        return False
    if not applicability["missing_information_ok"]:
        return False
    if not applicability["no_findings_ok"]:
        return False
    if scored["system"]["failed"]:
        return False

    accuracy = applicability["classification_accuracy"]
    if accuracy is not None and accuracy < 1.0:
        return False
    if reliability["unsupported_claim_rate"] > max_unsupported_rate:
        return False
    return True


# ---------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------
def _mean(values: list[float]) -> float:
    clean = [v for v in values if v is not None]
    return round(statistics.fmean(clean), 4) if clean else 0.0


def aggregate(results: list[dict[str, Any]]) -> dict[str, Any]:
    if not results:
        return {}

    def pick(group: str, key: str) -> list[float]:
        return [r["metrics"][group].get(key) for r in results]

    latencies = sorted(r["metrics"]["system"]["latency_ms"] for r in results)
    p95_index = max(0, int(len(latencies) * 0.95) - 1)

    by_scenario: dict[str, dict[str, Any]] = {}
    for result in results:
        bucket = by_scenario.setdefault(
            result["scenario"], {"total": 0, "passed": 0}
        )
        bucket["total"] += 1
        bucket["passed"] += 1 if result["passed"] else 0
    for bucket in by_scenario.values():
        bucket["pass_rate"] = round(bucket["passed"] / bucket["total"], 4)

    return {
        "total_queries": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "pass_rate": round(sum(1 for r in results if r["passed"]) / len(results), 4),
        "hallucination": {
            "faithfulness": _mean(pick("reliability", "faithfulness")),
            "unsupported_claim_rate": _mean(pick("reliability", "unsupported_claim_rate")),
            "citation_precision": _mean(pick("reliability", "citation_precision")),
            "citation_coverage": _mean(pick("reliability", "citation_coverage")),
            "source_authority_rate": _mean(pick("reliability", "source_authority_rate")),
            "section_verification_rate": _mean(pick("reliability", "section_verification_rate")),
        },
        "retrieval": {
            "precision_at_1": _mean(pick("retrieval", "precision_at_1")),
            "precision_at_3": _mean(pick("retrieval", "precision_at_3")),
            "precision_at_k": _mean(pick("retrieval", "precision_at_k")),
            "recall_at_k": _mean(pick("retrieval", "recall_at_k")),
            "mrr": _mean(pick("retrieval", "mrr")),
            "context_relevance": _mean(pick("retrieval", "context_relevance")),
        },
        "applicability": {
            "classification_accuracy": _mean(pick("applicability", "classification_accuracy")),
            "threshold_extraction_accuracy": _mean(pick("applicability", "threshold_extraction_accuracy")),
            "legal_section_accuracy": _mean(pick("applicability", "legal_section_accuracy")),
            "effective_date_accuracy": _mean(pick("applicability", "effective_date_accuracy")),
        },
        "system": {
            "avg_latency_ms": _mean(pick("system", "latency_ms")),
            "p95_latency_ms": latencies[p95_index] if latencies else 0,
            "avg_total_tokens": _mean(pick("system", "total_tokens")),
            "avg_cost_usd": round(_mean(pick("system", "cost_usd")), 6),
            "total_cost_usd": round(sum(r["metrics"]["system"]["cost_usd"] for r in results), 6),
            "failure_rate": round(
                sum(1 for r in results if r["metrics"]["system"]["failed"]) / len(results), 4
            ),
        },
        "by_scenario": by_scenario,
    }
