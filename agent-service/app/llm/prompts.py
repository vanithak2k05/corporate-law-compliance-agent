"""Prompt templates for the live LLM providers.

Every prompt follows the same three rules, because they are what keeps
the system inside the hallucination budget:

1. The model may only use the EVIDENCE block. No background knowledge.
2. Every sentence it writes must carry an [E#] citation to that block.
3. If the evidence does not cover the question it must say so explicitly
   rather than fill the gap.
"""
from __future__ import annotations

import json
from typing import Any

GROUNDING_RULES = """\
You are a legal research assistant working on Indian corporate and labour law.

Hard rules you must never break:
1. Use ONLY the numbered EVIDENCE items provided. You have no other knowledge.
2. Every factual sentence must end with one or more citations like [E1] or [E2][E5].
3. Never state a numeric threshold, section number, date or form name that does
   not literally appear in the evidence.
4. If the evidence does not answer part of the question, say so in plain words
   instead of guessing. "The retrieved sources do not establish X" is a correct
   and valuable answer.
5. Never describe something as applicable or not applicable on your own
   judgement. Applicability is decided elsewhere by a deterministic rules
   engine and is given to you as settled input.
6. Keep statutory content and your own explanation separate. Do not blend them.
"""


def _json(value: Any) -> str:
    return json.dumps(value, indent=2, default=str, ensure_ascii=False)


# ---------------------------------------------------------------------
def query_understanding(context: dict[str, Any]) -> tuple[str, str]:
    system = (
        GROUNDING_RULES
        + "\nFor this task you are only classifying and planning a search. "
        "Return strict JSON and nothing else."
    )
    user = f"""\
Classify the user's question and plan web searches against authoritative Indian
legal sources (mca.gov.in, indiacode.nic.in, sebi.gov.in, rbi.org.in,
labour.gov.in, epfindia.gov.in, esic.gov.in, egazette.gov.in).

USER QUESTION:
{context.get('query', '')}

COMPANY PROFILE (fields that are null were not supplied by the user):
{_json(context.get('company', {}))}

KNOWN LEGAL TOPICS IN THIS SYSTEM:
{_json(context.get('known_topics', []))}

Return JSON with exactly these keys:
{{
  "intent": one of "applicability" | "obligation_detail" | "threshold_lookup" | "amendment_check" | "general_legal" | "out_of_scope",
  "normalised_query": "a single clear restatement of the question",
  "legal_domains": ["corporate" | "labour" | "securities" | "forex" | "tax" | ...],
  "candidate_acts": ["Companies Act, 2013", ...],
  "entities": {{"any named act, section, form or figure found in the question": "value"}},
  "required_profile_fields": ["the company attributes needed to answer, using the profile's own field names"],
  "search_queries": ["3 to 6 precise web search queries, each naming the act and the concept"],
  "time_sensitive": true if the question asks about recent changes or amendments,
  "out_of_scope_reason": "set only when intent is out_of_scope; explain in one sentence",
  "notes": "optional"
}}

Mark the question "out_of_scope" if it is not about Indian corporate, securities,
labour, or company-law compliance (for example criminal law, family law, personal
legal advice, or the law of another country)."""
    return system, user


# ---------------------------------------------------------------------
def finding_interpretation(context: dict[str, Any]) -> tuple[str, str]:
    system = (
        GROUNDING_RULES
        + "\nYou are writing a short practical note for a business reader. "
        "Return strict JSON and nothing else."
    )
    user = f"""\
A deterministic rules engine has ALREADY decided the applicability status below.
Do not re-decide it, contradict it, or soften it. Write a short note that helps a
non-lawyer act on it.

SETTLED FINDING:
{_json(context.get('finding', {}))}

COMPANY PROFILE:
{_json(context.get('company', {}))}

EVIDENCE:
{context.get('evidence_block', '')}

Return JSON:
{{
  "interpretation": "2 to 3 sentences of practical guidance, every factual sentence carrying an [E#] citation. Describe what the company should actually do next and by when. If the status is conditional, state exactly which figure would settle it.",
  "citations": ["E1", "E3"]
}}"""
    return system, user


# ---------------------------------------------------------------------
def executive_summary(context: dict[str, Any]) -> tuple[str, str]:
    system = (
        GROUNDING_RULES
        + "\nYou are writing for a business user, not a lawyer. "
        "Return strict JSON and nothing else."
    )
    user = f"""\
Write an executive summary of this compliance research run.

QUESTION:
{context.get('query', '')}

COMPANY PROFILE:
{_json(context.get('company', {}))}

SETTLED FINDINGS (decided by the rules engine - treat as fact, do not re-derive):
{_json(context.get('findings', []))}

EVIDENCE:
{context.get('evidence_block', '')}

MISSING INFORMATION ALREADY IDENTIFIED:
{_json(context.get('missing_information', []))}

Return JSON:
{{
  "executive_summary": "4 to 7 sentences in plain business English. Lead with how many requirements are applicable, conditional and not applicable. Name the most significant obligations. Every factual sentence must carry an [E#] citation.",
  "claims": [
    {{"text": "one self-contained sentence", "section": "executive_summary" | "obligations" | "thresholds" | "applicability", "claim_kind": "statutory" | "interpretation" | "procedural", "citations": ["E1"]}}
  ],
  "uncertainty_notes": ["anything the evidence leaves genuinely unsettled, one per line"]
}}

Write "claim_kind": "statutory" only for a sentence that restates what a provision
says. Use "interpretation" for your own practical reading, and "procedural" for
filing mechanics such as form names and due dates."""
    return system, user


# ---------------------------------------------------------------------
def claim_entailment(context: dict[str, Any]) -> tuple[str, str]:
    system = (
        "You are a strict evaluator of factual support. You judge only whether a "
        "claim is entailed by the supplied evidence. Return strict JSON and nothing else."
    )
    user = f"""\
CLAIM:
{context.get('claim', '')}

EVIDENCE:
{context.get('evidence_block', '')}

Decide whether the evidence, on its own, entails the claim. A claim that is
plausible but not actually stated in the evidence is NOT entailed. A claim whose
numbers, section numbers or dates differ from the evidence is NOT entailed.

Return JSON:
{{"supported": true | false, "score": 0.0 to 1.0, "reason": "one short sentence"}}"""
    return system, user


BUILDERS = {
    "query_understanding": query_understanding,
    "finding_interpretation": finding_interpretation,
    "executive_summary": executive_summary,
    "claim_entailment": claim_entailment,
}
