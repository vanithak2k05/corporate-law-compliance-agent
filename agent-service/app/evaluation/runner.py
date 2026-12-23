"""Benchmark runner.

Executes every case in benchmark.json through the real pipeline - no
mocks, no shortcuts - scores each one, and aggregates. Run it from the
CLI or trigger it from the Evaluation Dashboard.
"""
from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..corpus.loader import load_corpus
from ..pipeline import run_research
from ..schemas import CompanyProfile, ResearchRequest, ResearchResponse
from . import metrics as M

logger = logging.getLogger(__name__)

BENCHMARK_PATH = Path(__file__).resolve().parent / "benchmark.json"


@dataclass
class BenchmarkCase:
    id: str
    scenario: str
    query: str
    company_key: str
    company: CompanyProfile
    expected: dict[str, Any]


@dataclass
class EvaluationReport:
    id: str
    label: str
    dataset_version: str
    started_at: datetime
    finished_at: datetime | None = None
    providers: dict[str, Any] = field(default_factory=dict)
    results: list[dict[str, Any]] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "dataset_version": self.dataset_version,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "providers": self.providers,
            "metrics": self.metrics,
            "results": self.results,
        }


def load_benchmark(path: Path | None = None) -> tuple[str, list[BenchmarkCase]]:
    raw = json.loads((path or BENCHMARK_PATH).read_text(encoding="utf-8"))
    companies = raw.get("companies", {})
    cases: list[BenchmarkCase] = []
    for item in raw["cases"]:
        key = item["company"]
        profile = CompanyProfile(**companies[key])
        cases.append(
            BenchmarkCase(
                id=item["id"],
                scenario=item["scenario"],
                query=item["query"],
                company_key=key,
                company=profile,
                expected=item.get("expected", {}),
            )
        )
    return raw.get("version", "unknown"), cases


def score_case(case: BenchmarkCase, response: ResearchResponse,
               corpus_index: dict[str, Any]) -> dict[str, Any]:
    expected = case.expected
    scored = {
        "retrieval": M.retrieval_metrics(response, expected.get("relevant_doc_ids", [])),
        "reliability": M.reliability_metrics(response),
        "applicability": M.applicability_metrics(response, expected, corpus_index),
        "system": M.system_metrics(response),
    }
    passed = M.case_passed(scored)

    diagnostics = {
        "status": response.status.value,
        "expected_status": expected.get("status"),
        "findings": [
            {
                "act": f.act_name,
                "section": f.section_ref,
                "status": f.status.value,
                "confidence": f.confidence,
                "missing_information": f.missing_information,
            }
            for f in response.findings
        ],
        "unsupported_claims": [
            {"text": c.text, "reason": c.flagged_reason}
            for c in (response.summary.claims if response.summary else [])
            if not c.is_supported
        ],
        "conflicts": [c.description for c in (response.verification.conflicts if response.verification else [])],
        "warnings": response.warnings[:8],
        "classification_detail": scored["applicability"].pop("classification_detail", []),
    }

    return {
        "case_id": case.id,
        "scenario": case.scenario,
        "query": case.query,
        "company": case.company_key,
        "run_id": response.run_id,
        "passed": passed,
        "metrics": scored,
        "diagnostics": diagnostics,
    }


def run_benchmark(
    label: str = "benchmark",
    case_ids: list[str] | None = None,
    path: Path | None = None,
) -> EvaluationReport:
    settings = get_settings()
    version, cases = load_benchmark(path)
    if case_ids:
        wanted = set(case_ids)
        cases = [c for c in cases if c.id in wanted]

    corpus_index = {d.id: d for d in load_corpus().documents}

    report = EvaluationReport(
        id=str(uuid.uuid4()),
        label=label,
        dataset_version=version,
        started_at=datetime.now(timezone.utc),
        providers=settings.as_dict(),
    )

    for case in cases:
        logger.info("Evaluating %s (%s)", case.id, case.scenario)
        response = run_research(
            ResearchRequest(query=case.query, company=case.company)
        )
        report.results.append(score_case(case, response, corpus_index))

    report.metrics = M.aggregate(report.results)
    report.finished_at = datetime.now(timezone.utc)
    return report
