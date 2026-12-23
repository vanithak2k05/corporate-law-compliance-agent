"""FastAPI agent service.

Deliberately stateless with respect to business data: the NestJS backend
owns PostgreSQL and persists everything this service returns. Evaluation
reports are held in memory here only so a run can be polled while it is
still in progress; the backend stores the finished report.
"""
from __future__ import annotations

import logging
import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import get_settings
from .corpus.loader import load_corpus
from .evaluation.runner import load_benchmark, run_benchmark
from .graph.build import engine_name
from .retrieval.store import probe_backend
from .pipeline import run_research
from .schemas import ResearchRequest, ResearchResponse

logging.basicConfig(
    level=get_settings().log_level,
    format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
)
logger = logging.getLogger("agent-service")

app = FastAPI(
    title="Corporate Law Research & Compliance Intelligence Agent",
    description=(
        "Multi-agent research service. Decides which Indian corporate, securities "
        "and labour obligations apply to a company, from dynamically retrieved "
        "authoritative sources, with claim-level citations."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# run_id -> report dict
_EVAL_RUNS: dict[str, dict[str, Any]] = {}
_EVAL_LOCK = threading.Lock()


# ---------------------------------------------------------------------
@app.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "agent-service",
        "version": "1.0.0",
        "time": datetime.now(timezone.utc).isoformat(),
        "workflow_engine": engine_name(),
        "llm_provider": settings.llm_provider,
        "search_provider": settings.search_provider,
        "vector_backend": probe_backend(),
        "offline_mode": settings.offline_mode,
    }


@app.get("/config")
def config() -> dict[str, Any]:
    settings = get_settings()
    probe_backend()          # keep the reported backend honest on a cold process
    corpus = load_corpus()
    return {
        **settings.as_dict(),
        "workflow_engine": engine_name(),
        "corpus_version": corpus.version,
        "corpus_documents": len(corpus.documents),
        "corpus_rules": len(corpus.rule_documents),
        "corpus_disclaimer": corpus.disclaimer,
    }


# ---------------------------------------------------------------------
@app.post("/research", response_model=ResearchResponse)
def research(request: ResearchRequest) -> ResearchResponse:
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=422, detail="query must not be empty")
    logger.info("Research request: %s", request.query[:120])
    return run_research(request)


# ---------------------------------------------------------------------
@app.get("/corpus")
def corpus_listing() -> dict[str, Any]:
    """The cached statutory index, for the Source Viewer screen."""
    corpus = load_corpus()
    return {
        "version": corpus.version,
        "jurisdiction": corpus.jurisdiction,
        "disclaimer": corpus.disclaimer,
        "documents": [
            {
                "id": d.id,
                "act": d.act,
                "section": d.section,
                "rule_ref": d.rule_ref,
                "title": d.title,
                "publisher": d.publisher,
                "url": d.url,
                "locator": d.locator,
                "authority_tier": d.authority_tier,
                "effective_date": d.effective_date.isoformat() if d.effective_date else None,
                "last_amended": d.last_amended.isoformat() if d.last_amended else None,
                "legal_domains": d.legal_domains,
                "threshold_text": d.threshold_text,
                "has_rule": bool(d.applicability and d.applicability.get("conditions")),
            }
            for d in corpus.documents
        ],
    }


# ---------------------------------------------------------------------
class EvaluationRequest(BaseModel):
    label: str = Field(default="benchmark")
    case_ids: list[str] | None = None
    run_async: bool = False


@app.get("/evaluation/benchmark")
def benchmark_cases() -> dict[str, Any]:
    version, cases = load_benchmark()
    return {
        "version": version,
        "total": len(cases),
        "scenarios": sorted({c.scenario for c in cases}),
        "cases": [
            {
                "id": c.id,
                "scenario": c.scenario,
                "query": c.query,
                "company": c.company_key,
                "expected_status": c.expected.get("status"),
                "expected_findings": c.expected.get("findings", []),
            }
            for c in cases
        ],
    }


@app.post("/evaluation/run")
def evaluation_run(request: EvaluationRequest, background: BackgroundTasks) -> dict[str, Any]:
    if not request.run_async:
        report = run_benchmark(label=request.label, case_ids=request.case_ids)
        payload = report.to_dict()
        payload["status"] = "completed"
        with _EVAL_LOCK:
            _EVAL_RUNS[report.id] = payload
        return payload

    run_id = str(uuid.uuid4())
    with _EVAL_LOCK:
        _EVAL_RUNS[run_id] = {
            "id": run_id,
            "label": request.label,
            "status": "running",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "results": [],
            "metrics": {},
        }

    def _work() -> None:
        try:
            report = run_benchmark(label=request.label, case_ids=request.case_ids)
            payload = report.to_dict()
            payload["id"] = run_id
            payload["status"] = "completed"
        except Exception as exc:
            logger.exception("Evaluation run failed")
            payload = {
                "id": run_id,
                "label": request.label,
                "status": "failed",
                "error": f"{type(exc).__name__}: {exc}",
            }
        with _EVAL_LOCK:
            _EVAL_RUNS[run_id] = payload

    background.add_task(_work)
    return {"id": run_id, "status": "running"}


@app.get("/evaluation/runs")
def evaluation_runs() -> dict[str, Any]:
    with _EVAL_LOCK:
        return {
            "runs": [
                {
                    "id": r.get("id"),
                    "label": r.get("label"),
                    "status": r.get("status"),
                    "started_at": r.get("started_at"),
                    "finished_at": r.get("finished_at"),
                    "pass_rate": (r.get("metrics") or {}).get("pass_rate"),
                    "total_queries": (r.get("metrics") or {}).get("total_queries"),
                }
                for r in _EVAL_RUNS.values()
            ]
        }


@app.get("/evaluation/runs/{run_id}")
def evaluation_run_detail(run_id: str) -> dict[str, Any]:
    with _EVAL_LOCK:
        report = _EVAL_RUNS.get(run_id)
    if not report:
        raise HTTPException(status_code=404, detail="evaluation run not found")
    return report
