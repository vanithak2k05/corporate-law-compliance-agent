"""Source authority classification.

The assignment requires official sources to be kept separate from
secondary ones. That separation is enforced structurally here, not left
to the model: a domain is either on the official register or it is not,
and only official sources may carry a statutory claim.
"""
from __future__ import annotations

from urllib.parse import urlparse

# Primary law-makers and regulators. A statement sourced here can support
# a statutory claim on its own.
PRIMARY_DOMAINS: dict[str, tuple[str, float]] = {
    "mca.gov.in": ("Ministry of Corporate Affairs", 1.00),
    "indiacode.nic.in": ("India Code (Legislative Department)", 1.00),
    "egazette.gov.in": ("Gazette of India", 1.00),
    "sebi.gov.in": ("Securities and Exchange Board of India", 1.00),
    "rbi.org.in": ("Reserve Bank of India", 1.00),
    "labour.gov.in": ("Ministry of Labour and Employment", 1.00),
    "epfindia.gov.in": ("Employees' Provident Fund Organisation", 0.98),
    "esic.gov.in": ("Employees' State Insurance Corporation", 0.98),
    "incometaxindia.gov.in": ("Income Tax Department", 0.98),
    "ibbi.gov.in": ("Insolvency and Bankruptcy Board of India", 0.98),
    "nclt.gov.in": ("National Company Law Tribunal", 0.98),
    "msme.gov.in": ("Ministry of MSME", 0.95),
    "dgft.gov.in": ("Directorate General of Foreign Trade", 0.95),
    "legislative.gov.in": ("Legislative Department", 1.00),
    "sci.gov.in": ("Supreme Court of India", 1.00),
}

# Professional bodies: authoritative guidance, but not the statute itself.
INSTITUTIONAL_DOMAINS: dict[str, tuple[str, float]] = {
    "icai.org": ("Institute of Chartered Accountants of India", 0.80),
    "icsi.edu": ("Institute of Company Secretaries of India", 0.80),
    "icmai.in": ("Institute of Cost Accountants of India", 0.78),
    "prsindia.org": ("PRS Legislative Research", 0.70),
}

# Known commentary. Useful for corroboration, never sufficient alone.
SECONDARY_DOMAINS: dict[str, tuple[str, float]] = {
    "taxguru.in": ("TaxGuru (commentary)", 0.40),
    "cleartax.in": ("ClearTax (commentary)", 0.38),
    "indiafilings.com": ("IndiaFilings (commentary)", 0.30),
    "vakilsearch.com": ("Vakilsearch (commentary)", 0.30),
    "lexology.com": ("Lexology (commentary)", 0.45),
    "mondaq.com": ("Mondaq (commentary)", 0.45),
    "livelaw.in": ("LiveLaw (legal news)", 0.50),
    "barandbench.com": ("Bar and Bench (legal news)", 0.48),
}

OFFICIAL_SUFFIXES = (".gov.in", ".nic.in")

# Preferred domains to constrain a live web search to.
SEARCH_ALLOWLIST = list(PRIMARY_DOMAINS.keys())


def domain_of(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def classify(url: str) -> tuple[str, str, float]:
    """Return (authority_tier, publisher, authority_score)."""
    domain = domain_of(url)
    if not domain:
        return "secondary", "Unknown publisher", 0.10

    for table in (PRIMARY_DOMAINS, INSTITUTIONAL_DOMAINS, SECONDARY_DOMAINS):
        for known, (publisher, score) in table.items():
            if domain == known or domain.endswith("." + known):
                tier = "official" if table is PRIMARY_DOMAINS else "secondary"
                return tier, publisher, score

    if domain.endswith(OFFICIAL_SUFFIXES):
        return "official", f"Government of India ({domain})", 0.90

    return "secondary", domain, 0.20


def is_official(url: str) -> bool:
    return classify(url)[0] == "official"
