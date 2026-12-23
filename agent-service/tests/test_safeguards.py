"""
Tests for the anti-hallucination machinery.

These cover the decisions that must never be delegated to the language
model: tri-state threshold arithmetic, entity-scope gating, section
verification, provision identity for conflict detection, source authority
classification and the claim-level citation gate.
"""
from __future__ import annotations

import pytest

from app.corpus.loader import load_corpus
from app.rules import Tri, company_factor, evaluate
from app.schemas import CompanyProfile, EvidenceChunk, SummaryClaim
from app.search.authority import classify, is_official
from app.verification.claims import ClaimChecker, claims_from_text, extract_citations
from app.verification.entailment import lexical_support, numeric_agreement
from app.verification.verifier import same_provision, verify_section


# ---------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------
@pytest.fixture(scope="module")
def corpus():
    return load_corpus()


def _rule(corpus, doc_id):
    match = [d for d in corpus.documents if d.id == doc_id]
    assert match, f"corpus is missing {doc_id}"
    return match[0].applicability


ACME = CompanyProfile(
    name="Acme Manufacturing Private Limited",
    company_type="private_limited",
    turnover_inr_cr=25.0,
    paid_up_capital_inr_cr=5.0,
    net_worth_inr_cr=12.0,
    net_profit_inr_cr=1.2,
    borrowings_inr_cr=30.0,
    employee_count=150,
    women_employee_count=42,
    contract_worker_count=25,
    has_subsidiary=True,
    is_subsidiary=True,
    uses_power_in_mfg=True,
    state="Tamil Nadu",
)

CSR_TEXT = (
    "Section 135 of the Companies Act, 2013. Every company having net worth of "
    "rupees five hundred crore or more, or turnover of rupees one thousand crore "
    "or more, or a net profit of rupees five crore or more during the immediately "
    "preceding financial year shall constitute a Corporate Social Responsibility "
    "Committee of the Board."
)


def _chunk(
    ref: str,
    text: str = CSR_TEXT,
    *,
    official: bool = True,
    verified: bool = True,
    section: str | None = "Section 135",
) -> EvidenceChunk:
    return EvidenceChunk(
        ref=ref,
        source_id=f"src-{ref}",
        text=text,
        act_name="Companies Act, 2013",
        section_ref=section,
        section_verified=verified,
        url="https://www.mca.gov.in/x" if official else "https://taxguru.in/x",
        authority_tier="official" if official else "secondary",
    )


def _claim(text: str, kind: str = "statutory") -> SummaryClaim:
    return SummaryClaim(section="executive_summary", text=text, claim_kind=kind)


# ---------------------------------------------------------------------
# 1. Tri-state rule evaluation
# ---------------------------------------------------------------------
def test_tri_refuses_implicit_truthiness():
    """
    Tri.UNKNOWN must never be coerced to a bool. If it could, a missing
    turnover would silently read as "threshold not met".
    """
    with pytest.raises(TypeError):
        bool(Tri.UNKNOWN)


def test_known_figures_decide_applicability(corpus):
    """
    Internal audit binds a private company above a turnover or borrowings
    threshold. Acme's figures are all supplied, so the answer is a
    definite TRUE or FALSE with nothing left unknown.
    """
    result = evaluate(_rule(corpus, "ca2013-s138-internal-audit"), ACME)
    assert result.outcome in (Tri.TRUE, Tri.FALSE)
    assert result.missing_fields == []


def test_missing_figure_yields_unknown_not_false(corpus):
    """
    The same provision against a profile with no figures at all must come
    back UNKNOWN, naming the fields it needs — never a quiet FALSE.
    """
    partial = CompanyProfile(name="Partial Co", company_type="private_limited")
    result = evaluate(_rule(corpus, "ca2013-s138-internal-audit"), partial)
    assert result.outcome is Tri.UNKNOWN
    assert result.missing_fields, "an unknown outcome must name what is missing"


def test_entity_scope_excludes_before_thresholds(corpus):
    """
    The woman-director requirement binds listed and larger public
    companies. For a private company this is scope-excluded: a FALSE that
    does not depend on any financial figure at all.
    """
    result = evaluate(_rule(corpus, "ca2013-s149-woman-director"), ACME)
    assert result.outcome is Tri.FALSE
    assert result.scope_excluded is True
    assert result.scope_reason


def test_company_factor_quotes_the_real_numbers(corpus):
    """The stated factor must contain the company's own figures, so a
    reader can check the arithmetic rather than trust it."""
    result = evaluate(_rule(corpus, "posh-act-2013"), ACME)
    factor = company_factor(result)
    assert factor and "150" in factor


# ---------------------------------------------------------------------
# 2. Section verification
# ---------------------------------------------------------------------
def test_section_verification_requires_the_number_in_the_text():
    body = (
        "Every company having net worth of rupees five hundred crore shall "
        "constitute a CSR Committee."
    )
    ok, _note = verify_section("Section 135", "Section 135 of the Companies Act, 2013. " + body)
    assert ok is True

    missing, note = verify_section("Section 135", body)
    assert missing is False
    assert note


def test_no_section_to_verify_is_not_a_failure():
    """Instruments cited by name rather than section (FEMA master
    directions, for instance) must not be rejected for lacking digits."""
    ok, _note = verify_section(None, "RBI Master Direction on reporting of FDI.")
    assert ok is True


def test_subclauses_do_not_collide():
    """
    Section 135(1) and Section 149(1) share the sub-clause "(1)". Treating
    that digit as part of the identity produced false conflicts, so
    parenthesised groups are stripped before comparison.
    """
    left = _chunk("E1", section="Section 135(1)")
    other_section = _chunk("E2", section="Section 149(1)")
    same_section = _chunk("E3", section="Section 135(5)")

    assert same_provision(left, other_section) is False
    assert same_provision(left, same_section) is True


# ---------------------------------------------------------------------
# 3. Source authority
# ---------------------------------------------------------------------
@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://www.mca.gov.in/content/mca/global/en/acts-rules.html", "official"),
        ("https://www.indiacode.nic.in/handle/123456789/2114", "official"),
        ("https://www.sebi.gov.in/legal/regulations", "official"),
        ("https://labour.gov.in/acts", "official"),
        ("https://taxguru.in/company-law/csr-applicability.html", "secondary"),
        ("https://example.com/legal-blog", "secondary"),
        ("not a url at all", "secondary"),
    ],
)
def test_authority_tier(url, expected):
    tier, publisher, score = classify(url)
    assert tier == expected
    assert publisher
    if expected == "official":
        assert score >= 0.9
        assert is_official(url) is True
    else:
        assert is_official(url) is False


# ---------------------------------------------------------------------
# 4. Claim-level citation gate
# ---------------------------------------------------------------------
def test_uncited_factual_claim_is_flagged():
    checker = ClaimChecker([_chunk("E1")])
    kept, warnings = checker.check(
        [_claim("CSR applies to companies with turnover of rupees one thousand crore.")]
    )
    assert kept[0].is_supported is False
    assert warnings


def test_claim_with_a_figure_absent_from_evidence_is_rejected():
    """
    The hard gate: every number in a statutory claim must occur in the
    cited text. "200 crore" is not in s.135, so the claim fails even
    though the sentence otherwise reads plausibly.
    """
    checker = ClaimChecker([_chunk("E1")])
    kept, _warnings = checker.check(
        [_claim("CSR applies to companies with turnover of rupees 200 crore or more. [E1]")]
    )
    assert kept[0].is_supported is False


def test_supported_statutory_claim_passes():
    checker = ClaimChecker([_chunk("E1")])
    kept, warnings = checker.check([
        _claim(
            "Every company having a net profit of rupees five crore or more during the "
            "immediately preceding financial year shall constitute a Corporate Social "
            "Responsibility Committee of the Board. [E1]"
        )
    ])
    assert kept[0].is_supported is True, kept[0].flagged_reason
    assert kept[0].citations == ["E1"]
    assert warnings == []


def test_statutory_claim_needs_an_official_source():
    """A statutory assertion resting only on commentary is not enough."""
    checker = ClaimChecker([_chunk("E1", official=False)])
    kept, _warnings = checker.check([
        _claim(
            "Every company having a net profit of rupees five crore or more shall "
            "constitute a Corporate Social Responsibility Committee of the Board. [E1]"
        )
    ])
    assert kept[0].is_supported is False
    assert "secondary commentary" in kept[0].flagged_reason


def test_claim_resting_only_on_unverified_sources_is_rejected():
    checker = ClaimChecker([_chunk("E1", verified=False)])
    kept, _warnings = checker.check([
        _claim("Every company shall constitute a CSR Committee of the Board. [E1]")
    ])
    assert kept[0].is_supported is False
    assert "section verification" in kept[0].flagged_reason


def test_citation_to_a_nonexistent_ref_is_rejected():
    checker = ClaimChecker([_chunk("E1")])
    kept, warnings = checker.check([_claim("Something about CSR committees. [E7]")])
    assert kept[0].is_supported is False
    assert any("non-existent" in w for w in warnings)


def test_procedural_claims_need_no_citation():
    """
    Procedural sentences are generated by code from this run's own state
    ("three figures were not supplied"), so there is nothing to cite.
    """
    checker = ClaimChecker([_chunk("E1")])
    kept, warnings = checker.check([
        _claim("Three requirements could not be decided from the profile supplied.", "procedural")
    ])
    assert kept[0].is_supported is True
    assert warnings == []


def test_drop_unsupported_removes_rather_than_flags():
    checker = ClaimChecker([_chunk("E1")], drop_unsupported=True)
    kept, warnings = checker.check([_claim("An entirely uncited assertion about audits.")])
    assert kept == []
    assert warnings


# ---------------------------------------------------------------------
# 5. Decomposition and entailment helpers
# ---------------------------------------------------------------------
def test_sentences_are_split_and_citations_extracted():
    text = "First sentence about CSR. [E1] Second sentence about audit. [E2][E3]"
    claims = claims_from_text(text, section="executive_summary")
    assert len(claims) == 2
    assert extract_citations(claims[0].text) == ["E1"]
    assert extract_citations(claims[1].text) == ["E2", "E3"]


def test_numeric_agreement_reports_invented_figures():
    """Returns the figures present in the claim but absent from the
    evidence; an empty list means the numbers check out."""
    assert numeric_agreement("threshold of 500 crore", "net worth of rupees 500 crore") == []
    assert numeric_agreement("threshold of 250 crore", "net worth of rupees 500 crore")


def test_lexical_support_is_bounded_and_discriminating():
    high = lexical_support("corporate social responsibility committee of the board", CSR_TEXT)
    low = lexical_support("maternity benefit for women employees", CSR_TEXT)
    assert 0.0 <= low < high <= 1.0


# ---------------------------------------------------------------------
# 6. Evaluation metric helpers
# ---------------------------------------------------------------------
@pytest.mark.parametrize(
    "text,expected",
    [
        ("Ten or more employees at the workplace.", {"10"}),
        ("Twenty or more persons employed.", {"20"}),
        ("Thirty or more workers", {"30"}),
        ("Twenty five contract workmen", {"25"}),
        # Scale words are units, not multipliers: these thresholds are
        # already denominated in crore, so "five hundred crore" is 500.
        ("net worth of rupees five hundred crore or more, or turnover of "
         "rupees one thousand crore", {"500", "1000"}),
        ("no numbers here at all", set()),
    ],
)
def test_spelled_numbers_are_read_back(text, expected):
    """
    Statutes spell thresholds out. A threshold metric that only matched
    digits scored "Ten or more employees" as a miss, measuring formatting
    rather than correctness.
    """
    from app.evaluation.metrics import spelled_numbers
    assert spelled_numbers(text) == expected
