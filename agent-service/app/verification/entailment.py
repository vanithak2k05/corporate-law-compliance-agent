"""Claim-vs-evidence support scoring.

Two independent signals, deliberately kept separate:

*   **Lexical support** - weighted token overlap between the claim and the
    cited evidence. Cheap, deterministic, and good enough to catch a claim
    that simply is not discussed in what was cited.

*   **Numeric and reference agreement** - a hard gate. Every number,
    section reference, form name and year in the claim must also occur in
    the cited evidence. This is the check that actually catches the
    dangerous failure mode: fluent, well-cited prose that quietly states
    "Rs 100 crore" where the source says "Rs 200 crore".

A claim passes only if it clears the lexical threshold AND the hard gate.
The hard gate alone is worth more than any amount of prompt engineering,
because it cannot be talked out of by a confident model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_WORD = re.compile(r"[a-z0-9]+(?:\([a-z0-9]+\))?")

STOPWORDS = {
    "a", "an", "and", "any", "are", "as", "at", "be", "been", "being", "but", "by",
    "for", "from", "has", "have", "if", "in", "into", "is", "it", "its", "may",
    "more", "must", "no", "not", "of", "on", "or", "other", "shall", "should",
    "such", "than", "that", "the", "their", "them", "there", "these", "they",
    "this", "to", "under", "was", "were", "which", "will", "with", "would",
    "company", "companies",
}

# Tokens that carry disproportionate legal meaning get extra weight.
_SIGNAL_PATTERNS = (
    re.compile(r"^\d+$"),                       # bare numbers
    re.compile(r"^section$|^rule$|^regulation$|^form$|^schedule$"),
    re.compile(r"^(crore|lakh|per|cent|percent)$"),
)

# Things that must match exactly if the claim mentions them.
_NUMBER = re.compile(r"\b\d[\d,]*(?:\.\d+)?\b")
_SECTION_REF = re.compile(
    r"\b(?:section|sec\.?|s\.)\s*(\d+[A-Za-z]*(?:\(\d+\)(?:\([a-z]+\))?)?)",
    re.IGNORECASE,
)
_RULE_REF = re.compile(r"\b(?:rule|regulation)\s*(\d+[A-Za-z]*)", re.IGNORECASE)
_FORM_REF = re.compile(
    r"\b(?:form\s+)?((?:MGT|AOC|ADT|DIR|MR|CSR|DPT|MSME|FC-GPR|INC|PAS|CHG)-?\s?\d+[A-Za-z]*)",
    re.IGNORECASE,
)

# Numbers that are structural rather than substantive; a mismatch here is
# not evidence of a hallucinated threshold.
_IGNORABLE_NUMBERS = {"1", "2", "3", "one", "two", "three"}


@dataclass
class SupportResult:
    score: float = 0.0
    supported: bool = False
    reason: str = ""
    unmatched_numbers: list[str] = field(default_factory=list)
    unmatched_refs: list[str] = field(default_factory=list)
    method: str = "lexical"

    @property
    def has_hard_failure(self) -> bool:
        return bool(self.unmatched_numbers or self.unmatched_refs)


def tokenize(text: str) -> list[str]:
    return [t for t in _WORD.findall((text or "").lower()) if t not in STOPWORDS]


def _weight(token: str) -> float:
    for pattern in _SIGNAL_PATTERNS:
        if pattern.match(token):
            return 2.5
    if len(token) <= 3:
        return 0.5
    return 1.0


def lexical_support(claim: str, evidence: str) -> float:
    """Weighted containment of the claim's tokens within the evidence."""
    claim_tokens = tokenize(claim)
    if not claim_tokens:
        return 0.0
    evidence_tokens = set(tokenize(evidence))
    if not evidence_tokens:
        return 0.0
    matched = sum(_weight(t) for t in claim_tokens if t in evidence_tokens)
    total = sum(_weight(t) for t in claim_tokens)
    return matched / total if total else 0.0


def _normalise_number(raw: str) -> str:
    return raw.replace(",", "").rstrip(".").lstrip("0") or "0"


def _evidence_numbers(evidence: str) -> set[str]:
    return {_normalise_number(m.group(0)) for m in _NUMBER.finditer(evidence)}


def numeric_agreement(claim: str, evidence: str) -> list[str]:
    """Numbers present in the claim but absent from the evidence."""
    ev_numbers = _evidence_numbers(evidence)
    missing: list[str] = []
    for match in _NUMBER.finditer(claim):
        value = _normalise_number(match.group(0))
        if value in _IGNORABLE_NUMBERS:
            continue
        if value not in ev_numbers:
            missing.append(match.group(0))
    return missing


def reference_agreement(claim: str, evidence: str) -> list[str]:
    """Section / rule / form references in the claim but not in the evidence."""
    evidence_l = evidence.lower().replace(" ", "")
    missing: list[str] = []

    for pattern, label in ((_SECTION_REF, "Section"), (_RULE_REF, "Rule"), (_FORM_REF, "Form")):
        for match in pattern.finditer(claim):
            token = match.group(1).lower().replace(" ", "").replace("-", "")
            haystack = evidence_l.replace("-", "")
            if token not in haystack:
                missing.append(f"{label} {match.group(1)}")
    return missing


def assess(claim: str, evidence: str, threshold: float = 0.42) -> SupportResult:
    """Full support assessment of one claim against its cited evidence."""
    score = lexical_support(claim, evidence)
    unmatched_numbers = numeric_agreement(claim, evidence)
    unmatched_refs = reference_agreement(claim, evidence)

    result = SupportResult(
        score=round(score, 4),
        unmatched_numbers=unmatched_numbers,
        unmatched_refs=unmatched_refs,
    )

    if unmatched_numbers or unmatched_refs:
        result.supported = False
        bits = []
        if unmatched_numbers:
            bits.append("figures not found in the cited source: " + ", ".join(unmatched_numbers[:4]))
        if unmatched_refs:
            bits.append("references not found in the cited source: " + ", ".join(unmatched_refs[:4]))
        result.reason = "; ".join(bits)
        return result

    result.supported = score >= threshold
    result.reason = (
        f"lexical support {score:.2f} >= {threshold:.2f}"
        if result.supported
        else f"lexical support {score:.2f} below the {threshold:.2f} threshold"
    )
    return result


def best_support(claim: str, evidence_texts: list[str], threshold: float = 0.42) -> SupportResult:
    """Assess against several cited chunks and keep the strongest result.

    The hard gate is evaluated against the *concatenation*, because a claim
    may legitimately draw its section number from one chunk and its figure
    from another.
    """
    if not evidence_texts:
        return SupportResult(score=0.0, supported=False, reason="no evidence cited")

    combined = "\n".join(evidence_texts)
    combined_result = assess(claim, combined, threshold)

    best = combined_result
    for text in evidence_texts:
        single = assess(claim, text, threshold)
        if single.score > best.score and not single.has_hard_failure:
            best = single

    # The hard gate always comes from the combined view.
    best.unmatched_numbers = combined_result.unmatched_numbers
    best.unmatched_refs = combined_result.unmatched_refs
    if combined_result.has_hard_failure:
        best.supported = False
        best.reason = combined_result.reason
    return best
