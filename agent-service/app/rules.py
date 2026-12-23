"""Deterministic tri-state threshold engine.

Why this exists
---------------
Numeric applicability ("turnover >= Rs 200 crore") is arithmetic, not
language. Asking an LLM to decide it is the single biggest source of
hallucinated compliance advice: the model will confidently apply a
half-remembered threshold, or silently assume a missing figure is zero.

So the decision is made here, in code, over a declarative condition tree
loaded from the corpus. The evaluator is TRI-STATE:

    TRUE     -> the condition is satisfied            -> applicable
    FALSE    -> the condition is definitively not met -> not_applicable
    UNKNOWN  -> a required company attribute is None  -> conditional
                (and the missing attribute is reported, never guessed)

That third state is what turns "we don't know" into a first-class,
visible outcome instead of a confident wrong answer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .schemas import CompanyProfile

# Human-readable labels for company attributes, used in `company_factor`.
FIELD_LABELS: dict[str, str] = {
    "turnover_inr_cr": "turnover (Rs crore)",
    "paid_up_capital_inr_cr": "paid-up share capital (Rs crore)",
    "net_worth_inr_cr": "net worth (Rs crore)",
    "net_profit_inr_cr": "net profit (Rs crore)",
    "borrowings_inr_cr": "outstanding borrowings (Rs crore)",
    "deposits_inr_cr": "outstanding deposits (Rs crore)",
    "employee_count": "employee / worker headcount",
    "women_employee_count": "number of women workers",
    "contract_worker_count": "number of contract workmen",
    "has_subsidiary": "holds one or more subsidiaries",
    "is_subsidiary": "is a subsidiary of another company",
    "has_foreign_investment": "has received foreign investment",
    "uses_power_in_mfg": "manufacturing carried on with the aid of power",
    "company_type": "company type",
    "is_listed": "listed status",
}


class Tri(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"

    def __bool__(self) -> bool:  # pragma: no cover - guard against misuse
        raise TypeError("Tri is three-valued; compare explicitly against Tri.TRUE")


@dataclass
class LeafResult:
    label: str
    field_name: str
    outcome: Tri
    actual: Any = None
    expected: Any = None
    op: str = ""

    def describe(self) -> str:
        pretty = FIELD_LABELS.get(self.field_name, self.field_name)
        if self.outcome is Tri.UNKNOWN:
            return f"{pretty} was not provided, so '{self.label}' could not be tested"
        actual = _fmt(self.actual)
        verb = "satisfies" if self.outcome is Tri.TRUE else "does not satisfy"
        return f"{pretty} = {actual} {verb} '{self.label}'"


@dataclass
class RuleEvaluation:
    outcome: Tri
    satisfied: list[LeafResult] = field(default_factory=list)
    failed: list[LeafResult] = field(default_factory=list)
    unknown: list[LeafResult] = field(default_factory=list)
    scope_excluded: bool = False
    scope_reason: str | None = None

    @property
    def missing_fields(self) -> list[str]:
        seen: list[str] = []
        for leaf in self.unknown:
            if leaf.field_name not in seen:
                seen.append(leaf.field_name)
        return seen


def _fmt(value: Any) -> str:
    if value is None:
        return "not provided"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


# ---------------------------------------------------------------------
# Leaf comparison
# ---------------------------------------------------------------------
def _compare(op: str, actual: Any, expected: Any) -> Tri:
    try:
        if op == "gte":
            return Tri.TRUE if float(actual) >= float(expected) else Tri.FALSE
        if op == "gt":
            return Tri.TRUE if float(actual) > float(expected) else Tri.FALSE
        if op == "lte":
            return Tri.TRUE if float(actual) <= float(expected) else Tri.FALSE
        if op == "lt":
            return Tri.TRUE if float(actual) < float(expected) else Tri.FALSE
        if op == "eq":
            return Tri.TRUE if actual == expected else Tri.FALSE
        if op == "neq":
            return Tri.TRUE if actual != expected else Tri.FALSE
        if op == "in":
            return Tri.TRUE if actual in expected else Tri.FALSE
        if op == "not_in":
            return Tri.TRUE if actual not in expected else Tri.FALSE
    except (TypeError, ValueError):
        return Tri.UNKNOWN
    raise ValueError(f"Unsupported operator: {op}")


def _leaf_value(profile: CompanyProfile, field_name: str) -> Any:
    value = getattr(profile, field_name, None)
    # Enums compare by their string value in the corpus.
    if hasattr(value, "value"):
        return value.value
    return value


@dataclass
class _Branch:
    """Outcome of one subtree, plus the leaves that explain it."""
    outcome: Tri
    satisfied: list[LeafResult] = field(default_factory=list)
    failed: list[LeafResult] = field(default_factory=list)
    unknown: list[LeafResult] = field(default_factory=list)

    def absorb(self, other: "_Branch") -> None:
        self.satisfied.extend(other.satisfied)
        self.failed.extend(other.failed)
        self.unknown.extend(other.unknown)


def _combine(outcome: Tri, children: list[_Branch], keep: tuple[Tri, ...]) -> _Branch:
    """
    Keep only the branches that actually decided the outcome.

    This matters for honesty, not tidiness. In `any[A, all[B, C]]`, if B is
    false the whole second branch is false whatever C says — so an unknown
    C must NOT be reported as missing information. Reporting it would tell
    the user a figure is needed when supplying it could not change the
    answer.
    """
    merged = _Branch(outcome=outcome)
    for child in children:
        if child.outcome in keep:
            merged.absorb(child)
    return merged


def _eval_node(node: dict[str, Any], profile: CompanyProfile) -> _Branch:
    if "any" in node:
        children = [_eval_node(child, profile) for child in node["any"]]
        outcomes = [c.outcome for c in children]
        if Tri.TRUE in outcomes:
            # One satisfied branch is the whole explanation.
            return _combine(Tri.TRUE, children, (Tri.TRUE,))
        if Tri.UNKNOWN in outcomes:
            # Still open: the unknown branches are what would settle it.
            return _combine(Tri.UNKNOWN, children, (Tri.UNKNOWN,))
        return _combine(Tri.FALSE, children, (Tri.FALSE,))

    if "all" in node:
        children = [_eval_node(child, profile) for child in node["all"]]
        outcomes = [c.outcome for c in children]
        if Tri.FALSE in outcomes:
            # One failed condition defeats the conjunction on its own.
            return _combine(Tri.FALSE, children, (Tri.FALSE,))
        if Tri.UNKNOWN in outcomes:
            return _combine(Tri.UNKNOWN, children, (Tri.UNKNOWN, Tri.TRUE))
        return _combine(Tri.TRUE, children, (Tri.TRUE,))

    if "not" in node:
        inner = _eval_node(node["not"], profile)
        if inner.outcome is Tri.TRUE:
            flipped = Tri.FALSE
        elif inner.outcome is Tri.FALSE:
            flipped = Tri.TRUE
        else:
            flipped = Tri.UNKNOWN
        branch = _Branch(outcome=flipped)
        branch.absorb(inner)
        return branch

    # Leaf
    field_name = node["field"]
    op = node["op"]
    expected = node.get("value")
    label = node.get("label", f"{field_name} {op} {expected}")
    actual = _leaf_value(profile, field_name)

    outcome = Tri.UNKNOWN if actual is None else _compare(op, actual, expected)
    leaf = LeafResult(label=label, field_name=field_name, outcome=outcome,
                      actual=actual, expected=expected, op=op)

    branch = _Branch(outcome=outcome)
    if outcome is Tri.TRUE:
        branch.satisfied.append(leaf)
    elif outcome is Tri.FALSE:
        branch.failed.append(leaf)
    else:
        branch.unknown.append(leaf)
    return branch


def evaluate(applicability: dict[str, Any] | None, profile: CompanyProfile) -> RuleEvaluation:
    """Evaluate a corpus `applicability` block against a company profile."""
    acc = RuleEvaluation(outcome=Tri.UNKNOWN)

    if not applicability or not applicability.get("conditions"):
        acc.outcome = Tri.UNKNOWN
        acc.scope_reason = "No machine-evaluable condition is defined for this source."
        return acc

    # Entity scope is a hard gate: a rule that only binds public companies
    # is NOT merely 'unsatisfied' for a private company, it is out of scope.
    scope = applicability.get("entity_scope") or []
    ctype = _leaf_value(profile, "company_type")
    if scope and ctype and ctype not in scope:
        acc.outcome = Tri.FALSE
        acc.scope_excluded = True
        pretty_scope = ", ".join(s.replace("_", " ") for s in scope)
        acc.scope_reason = (
            f"The provision binds only {pretty_scope}; this entity is a "
            f"{str(ctype).replace('_', ' ')}, so it falls outside the class of "
            f"companies the provision applies to."
        )
        return acc

    branch = _eval_node(applicability["conditions"], profile)
    acc.outcome = branch.outcome
    acc.satisfied = branch.satisfied
    acc.failed = branch.failed
    acc.unknown = branch.unknown
    return acc


# ---------------------------------------------------------------------
# Rendering helpers used by the applicability node
# ---------------------------------------------------------------------
def company_factor(evaluation: RuleEvaluation) -> str | None:
    """The single attribute that most explains the decision."""
    if evaluation.scope_excluded:
        return "company_type"
    pool = evaluation.satisfied or evaluation.unknown or evaluation.failed
    if not pool:
        return None
    leaf = pool[0]
    return f"{leaf.field_name} = {_fmt(leaf.actual)}"


def reason_text(evaluation: RuleEvaluation) -> str:
    if evaluation.scope_excluded and evaluation.scope_reason:
        return evaluation.scope_reason

    if evaluation.outcome is Tri.TRUE:
        hits = "; ".join(leaf.describe() for leaf in evaluation.satisfied[:3])
        return f"Threshold met: {hits}."

    if evaluation.outcome is Tri.FALSE:
        misses = "; ".join(leaf.describe() for leaf in evaluation.failed[:3])
        return f"No applicability trigger is met: {misses}."

    unknowns = "; ".join(leaf.describe() for leaf in evaluation.unknown[:3])
    extra = ""
    if evaluation.failed:
        extra = (
            " Every other trigger that could be tested was not met: "
            + "; ".join(leaf.describe() for leaf in evaluation.failed[:2])
            + "."
        )
    return (
        f"Applicability cannot be established from the profile supplied. {unknowns}.{extra} "
        f"Supply the missing figure(s) to resolve this to a definite answer."
    )
