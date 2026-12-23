"""Workflow assembly.

                     +-------------------+
                     | query_understanding|
                     +---------+---------+
                               |
                 out_of_scope  |  in scope
                +--------------+--------------+
                |                             |
     +----------v---------+        +----------v---------+
     |finalize_out_of_scope|       |   legal_research   |
     +----------+---------+        +----------+---------+
                |                             |
                |                  +----------v---------+
                |                  | source_verification|
                |                  +----------+---------+
                |                             |
                |         insufficient        |  sufficient
                |        +--------------------+------------+
                |        |                                 |
                |  +-----v--------------+      +-----------v----------+
                |  |finalize_insufficient|     |applicability_analysis|
                |  +-----+--------------+      +-----------+----------+
                |        |                                 |
                |        |                     +-----------v----------+
                |        |                     |  summary_generation  |
                |        |                     +-----------+----------+
                |        |                                 |
                +--------+------------- END ---------------+

LangGraph is the primary engine. A dependency-free sequential runner
implementing the identical routing is kept as a fallback so the service
still starts if LangGraph is unavailable in the deployment environment -
useful in restricted CI and for anyone evaluating the repo offline.
"""
from __future__ import annotations

import logging

from ..schemas import RunStatus
from . import nodes
from .state import ResearchState

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Routing predicates (shared by both engines)
# ---------------------------------------------------------------------
def route_after_understanding(state: ResearchState) -> str:
    if state.get("status") is RunStatus.out_of_scope:
        return "out_of_scope"
    return "research"


def route_after_verification(state: ResearchState) -> str:
    if state.get("status") is RunStatus.insufficient_evidence:
        return "insufficient"
    return "analyse"


# ---------------------------------------------------------------------
# Fallback engine
# ---------------------------------------------------------------------
class SequentialWorkflow:
    engine = "sequential-fallback"

    def invoke(self, state: ResearchState) -> ResearchState:
        state = nodes.query_understanding(state)
        if route_after_understanding(state) == "out_of_scope":
            return nodes.finalize_out_of_scope(state)

        state = nodes.legal_research(state)
        state = nodes.source_verification(state)
        if route_after_verification(state) == "insufficient":
            return nodes.finalize_insufficient(state)

        state = nodes.applicability_analysis(state)
        return nodes.summary_generation(state)


# ---------------------------------------------------------------------
# LangGraph engine
# ---------------------------------------------------------------------
def _build_langgraph():
    from langgraph.graph import END, StateGraph

    graph = StateGraph(ResearchState)

    graph.add_node("query_understanding", nodes.query_understanding)
    graph.add_node("legal_research", nodes.legal_research)
    graph.add_node("source_verification", nodes.source_verification)
    graph.add_node("applicability_analysis", nodes.applicability_analysis)
    graph.add_node("summary_generation", nodes.summary_generation)
    graph.add_node("finalize_out_of_scope", nodes.finalize_out_of_scope)
    graph.add_node("finalize_insufficient", nodes.finalize_insufficient)

    graph.set_entry_point("query_understanding")

    graph.add_conditional_edges(
        "query_understanding",
        route_after_understanding,
        {"out_of_scope": "finalize_out_of_scope", "research": "legal_research"},
    )
    graph.add_edge("legal_research", "source_verification")
    graph.add_conditional_edges(
        "source_verification",
        route_after_verification,
        {"insufficient": "finalize_insufficient", "analyse": "applicability_analysis"},
    )
    graph.add_edge("applicability_analysis", "summary_generation")
    graph.add_edge("summary_generation", END)
    graph.add_edge("finalize_out_of_scope", END)
    graph.add_edge("finalize_insufficient", END)

    compiled = graph.compile()
    compiled.engine = "langgraph"  # type: ignore[attr-defined]
    return compiled


_WORKFLOW = None


def get_workflow():
    """Compiled once per process."""
    global _WORKFLOW
    if _WORKFLOW is not None:
        return _WORKFLOW
    try:
        _WORKFLOW = _build_langgraph()
        logger.info("Research workflow compiled with LangGraph")
    except Exception as exc:
        logger.warning("LangGraph unavailable (%s); using the sequential fallback engine", exc)
        _WORKFLOW = SequentialWorkflow()
    return _WORKFLOW


def engine_name() -> str:
    return getattr(get_workflow(), "engine", "langgraph")
