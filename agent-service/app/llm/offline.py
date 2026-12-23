"""Deterministic offline 'LLM'.

This is not a language model. It is a rule-based stand-in that satisfies
the same `LLMProvider` interface, so the service runs end to end with no
API keys and produces byte-identical output on every run.

That matters for three reasons:

*   the evaluation benchmark needs a fixed baseline to regress against;
*   a reviewer can clone the repo and see the whole pipeline work without
    obtaining credentials;
*   it proves the guardrails are structural. The citation checks, the
    rules engine and the insufficient-evidence path all behave the same
    whichever provider is plugged in.

Set LLM_PROVIDER=gemini or openai to swap in a real model.
"""
from __future__ import annotations

import re
from typing import Any

from ..verification import entailment
from .base import LLMProvider, LLMResult, LLMTask, Usage, estimate_tokens

# ---------------------------------------------------------------------
# Intent and scope classification
# ---------------------------------------------------------------------
_INTENT_MARKERS: list[tuple[str, tuple[str, ...]]] = [
    ("amendment_check", (
        "amend", "amended", "amendment", "recent", "latest", "changed", "change in",
        "new rule", "updated", "revision", "notification dated", "with effect from",
    )),
    ("threshold_lookup", (
        "threshold", "limit", "what is the limit", "cut-off", "cutoff",
        "how much", "minimum", "criteria for",
    )),
    ("obligation_detail", (
        "due date", "deadline", "what form", "which form", "how do i", "how to",
        "procedure", "filing", "file ", "obligation", "penalty", "what must",
        "what do we need to do", "steps",
    )),
    ("applicability", (
        "applicable", "apply to", "applies to", "which act", "what act",
        "do we need", "are we required", "required to", "do i need", "covered by",
        "exempt",
    )),
]

_IN_SCOPE_MARKERS = (
    "companies act", "company", "director", "auditor", "audit", "csr", "sebi",
    "listing", "lodr", "rbi", "fema", "fdi", "labour", "factory", "factories",
    "epf", "provident", "esi", "gratuity", "bonus", "posh", "harassment",
    "maternity", "apprentice", "contract labour", "msme", "compliance",
    "board", "agm", "annual return", "secretarial", "kmp", "ind as", "caro",
    "subsidiary", "paid-up", "paid up", "turnover", "net worth", "shareholder",
    "incorporation", "registrar", "roc", "statutory", "regulation",
)

# A candidate topic is kept only if it scores at least this fraction of
# the best-matching topic's score.
_TOPIC_SCORE_BAND = 0.55

_OUT_OF_SCOPE_MARKERS = (
    "divorce", "custody", "murder", "bail", "criminal", "ipc ", "crpc",
    "gdpr", "hipaa", "visa", "immigration", "citizenship", "patent", "trademark",
    "copyright infringement", "property dispute", "tenant", "rent agreement",
    "will and testament", "inheritance", "defamation", "traffic challan",
    "delaware", "uk companies act", "singapore", "eu ", "california",
)


class OfflineLLM(LLMProvider):
    name = "offline"
    model = "deterministic-offline"

    def run(self, task: LLMTask, context: dict[str, Any]) -> LLMResult:
        handler = {
            LLMTask.QUERY_UNDERSTANDING: self._query_understanding,
            LLMTask.FINDING_INTERPRETATION: self._finding_interpretation,
            LLMTask.EXECUTIVE_SUMMARY: self._executive_summary,
            LLMTask.CLAIM_ENTAILMENT: self._claim_entailment,
        }[task]
        result = handler(context)
        result.provider = self.name
        result.model = self.model
        return result

    # -----------------------------------------------------------------
    def _query_understanding(self, context: dict[str, Any]) -> LLMResult:
        query: str = context.get("query", "") or ""
        q = query.lower()
        topics: list[dict[str, Any]] = context.get("known_topics", [])

        # --- scope ---------------------------------------------------
        in_scope_hits = [m for m in _IN_SCOPE_MARKERS if m in q]
        out_hits = [m for m in _OUT_OF_SCOPE_MARKERS if m in q]
        if out_hits and not in_scope_hits:
            return LLMResult(
                data={
                    "intent": "out_of_scope",
                    "normalised_query": query.strip(),
                    "legal_domains": [],
                    "candidate_acts": [],
                    "entities": {},
                    "required_profile_fields": [],
                    "search_queries": [],
                    "time_sensitive": False,
                    "out_of_scope_reason": (
                        "This system covers Indian corporate, securities and labour "
                        f"compliance. The question appears to concern {out_hits[0].strip()}, "
                        "which is outside that scope."
                    ),
                },
                usage=Usage(estimate_tokens(query), 60),
            )

        # --- topic matching against the corpus index ------------------
        scored: list[tuple[float, dict[str, Any]]] = []
        q_tokens = set(entailment.tokenize(query))
        for topic in topics:
            haystack = " ".join([
                topic.get("act", ""),
                topic.get("section", "") or "",
                topic.get("title", ""),
                " ".join(topic.get("keywords", [])),
            ]).lower()
            t_tokens = set(entailment.tokenize(haystack))
            if not t_tokens:
                continue
            overlap = q_tokens & t_tokens
            if not overlap:
                continue
            # Favour multi-word keyword hits, they are far more specific.
            keyword_bonus = sum(
                2.0 for kw in topic.get("keywords", [])
                if len(kw) > 4 and kw.lower() in q
            )
            score = len(overlap) / (len(t_tokens) ** 0.5) + keyword_bonus
            scored.append((score, topic))

        scored.sort(key=lambda pair: pair[0], reverse=True)

        # Adaptive breadth. A question that names one provision has a
        # single dominant topic; probing five more only adds distractor
        # chunks to the evidence the summary is grounded against. Keep
        # topics close to the leader, and fewer of them when the leader
        # is far ahead.
        if scored:
            leader = scored[0][0]
            top = [t for score, t in scored[:6] if score >= leader * _TOPIC_SCORE_BAND]
        else:
            top = []

        # --- intent --------------------------------------------------
        intent = "applicability"
        for candidate, markers in _INTENT_MARKERS:
            if any(m in q for m in markers):
                intent = candidate
                break
        if not in_scope_hits and not top:
            intent = "general_legal"

        # --- entities ------------------------------------------------
        entities: dict[str, Any] = {}
        section_match = re.search(r"section\s+(\d+[A-Za-z]*(?:\(\d+\))?)", q)
        if section_match:
            entities["section"] = section_match.group(1)
        year_match = re.search(r"\b(19|20)\d{2}\b", q)
        if year_match:
            entities["year"] = year_match.group(0)
        amount_match = re.search(r"(\d[\d,.]*)\s*(crore|cr|lakh)", q)
        if amount_match:
            entities["amount"] = amount_match.group(0)

        # --- which profile fields matter ------------------------------
        required: list[str] = []
        for topic in top:
            for fname in topic.get("fields", []):
                if fname not in required:
                    required.append(fname)

        company = context.get("company") or {}
        missing = [f for f in required if company.get(f) in (None, "")]

        # --- search plan ---------------------------------------------
        search_queries: list[str] = []
        for topic in top[:4]:
            hint = topic.get("search_hint") or f"{topic.get('act','')} {topic.get('title','')}"
            if hint and hint not in search_queries:
                search_queries.append(hint)
        if not search_queries:
            search_queries = [query.strip()[:200] or "Indian corporate law compliance requirements"]
        # Always keep the user's own words as one of the probes.
        verbatim = query.strip()[:200]
        if verbatim and verbatim not in search_queries:
            search_queries.insert(0, verbatim)

        domains: list[str] = []
        for topic in top:
            for d in topic.get("legal_domains", []):
                if d not in domains:
                    domains.append(d)

        acts: list[str] = []
        for topic in top:
            act = topic.get("act", "")
            if act and act not in acts:
                acts.append(act)

        data = {
            "intent": intent,
            "normalised_query": query.strip(),
            "legal_domains": domains,
            "candidate_acts": acts,
            "entities": entities,
            "required_profile_fields": required,
            "missing_profile_fields": missing,
            "search_queries": search_queries[:6],
            "time_sensitive": intent == "amendment_check",
            "out_of_scope_reason": None,
            "notes": "Classified deterministically by the offline provider.",
        }
        return LLMResult(data=data, usage=Usage(estimate_tokens(query), 120))

    # -----------------------------------------------------------------
    def _finding_interpretation(self, context: dict[str, Any]) -> LLMResult:
        finding: dict[str, Any] = context.get("finding", {})
        refs: list[str] = context.get("citation_refs", [])
        cite = "".join(f"[{r}]" for r in refs[:2]) or ""

        status = finding.get("status", "not_established")
        act = finding.get("act_name", "the provision")
        section = finding.get("section_ref") or ""
        requirement = (finding.get("compliance_requirement") or "").rstrip(".")
        missing = finding.get("missing_information") or []

        threshold = (finding.get("threshold_text") or "").rstrip(".")

        # Every sentence below is built from fields that came out of the
        # cited source, so the claim checker can match it back. Generic
        # advice that the source does not support is deliberately omitted
        # rather than written and then flagged.
        if status == "applicable":
            text = (
                f"{act} {section} applies to this company on the profile supplied{cite}. "
                f"The requirement is: {requirement}{cite}."
            )
        elif status == "conditional":
            fields = ", ".join(missing) or "an unreported figure"
            text = (
                f"{act} {section} cannot be settled because {fields} was not supplied{cite}. "
                f"The applicable threshold is: {threshold}{cite}."
            )
        elif status == "not_applicable":
            text = (
                f"{act} {section} does not bind this company on the figures supplied{cite}. "
                f"The threshold that was tested is: {threshold}{cite}."
            )
        else:
            text = (
                f"The retrieved sources do not establish whether {act} {section} applies to "
                f"this company."
            )

        return LLMResult(
            data={"interpretation": text, "citations": refs[:2]},
            usage=Usage(estimate_tokens(str(finding)), estimate_tokens(text)),
        )

    # -----------------------------------------------------------------
    def _executive_summary(self, context: dict[str, Any]) -> LLMResult:
        findings: list[dict[str, Any]] = context.get("findings", [])
        company: dict[str, Any] = context.get("company", {}) or {}
        missing: list[str] = context.get("missing_information", [])

        applicable = [f for f in findings if f.get("status") == "applicable"]
        conditional = [f for f in findings if f.get("status") == "conditional"]
        not_applicable = [f for f in findings if f.get("status") == "not_applicable"]

        name = company.get("name") or "The company"
        claims: list[dict[str, Any]] = []

        def _cite(f: dict[str, Any]) -> str:
            refs = f.get("citations") or []
            return "".join(f"[{r}]" for r in refs[:2])

        sentences: list[str] = [
            f"{name} was assessed against {len(findings)} corporate and labour law "
            f"requirements: {len(applicable)} applicable, {len(conditional)} conditional "
            f"on information not yet supplied, and {len(not_applicable)} not applicable."
        ]
        claims.append({
            "text": sentences[0],
            "section": "executive_summary",
            "claim_kind": "procedural",
            "citations": [],
        })

        for f in applicable[:4]:
            label = f"{f.get('act_name')} {f.get('section_ref') or ''}".strip()
            requirement = (f.get("compliance_requirement") or "").rstrip(".")
            text = f"{label} applies: {requirement}.{_cite(f)}"
            sentences.append(text)
            claims.append({
                "text": text,
                "section": "obligations",
                "claim_kind": "statutory",
                "citations": f.get("citations") or [],
            })

        for f in conditional[:3]:
            label = f"{f.get('act_name')} {f.get('section_ref') or ''}".strip()
            gaps = ", ".join(f.get("missing_information") or []) or "an unreported figure"
            text = (
                f"{label} cannot be settled because {gaps} was not provided; "
                f"the threshold is {f.get('threshold_text') or 'stated in the cited source'}.{_cite(f)}"
            )
            sentences.append(text)
            claims.append({
                "text": text,
                "section": "thresholds",
                "claim_kind": "statutory",
                "citations": f.get("citations") or [],
            })

        # One claim per provision. A single sentence listing several acts
        # could only cite a subset of the evidence it draws on, which the
        # citation checker would (correctly) reject as unsupported.
        for f in not_applicable[:5]:
            label = f"{f.get('act_name')} {f.get('section_ref') or ''}".strip()
            text = f"{label} does not apply on the figures supplied.{_cite(f)}"
            sentences.append(text)
            claims.append({
                "text": text,
                "section": "applicability",
                "claim_kind": "statutory",
                "citations": f.get("citations") or [],
            })

        if missing:
            text = (
                "The following company attributes were not supplied and currently limit the "
                f"assessment: {', '.join(missing[:6])}."
            )
            sentences.append(text)
            claims.append({
                "text": text,
                "section": "missing_information",
                "claim_kind": "procedural",
                "citations": [],
            })

        uncertainty: list[str] = []
        if conditional:
            uncertainty.append(
                f"{len(conditional)} requirement(s) remain conditional until the missing "
                "company figures are supplied."
            )
        for f in findings:
            if f.get("conflict_note"):
                uncertainty.append(f["conflict_note"])

        return LLMResult(
            data={
                "executive_summary": " ".join(sentences),
                "claims": claims,
                "uncertainty_notes": uncertainty,
            },
            usage=Usage(estimate_tokens(str(findings)), estimate_tokens(" ".join(sentences))),
        )

    # -----------------------------------------------------------------
    def _claim_entailment(self, context: dict[str, Any]) -> LLMResult:
        claim = context.get("claim", "")
        evidence = context.get("evidence_block", "")
        threshold = float(context.get("threshold", 0.42))
        result = entailment.assess(claim, evidence, threshold)
        return LLMResult(
            data={
                "supported": result.supported,
                "score": result.score,
                "reason": result.reason,
            },
            usage=Usage(estimate_tokens(claim + evidence), 20),
        )
