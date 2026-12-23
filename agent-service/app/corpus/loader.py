"""Loads the cached statutory corpus.

The corpus serves two distinct purposes and it is important to keep them
apart:

1.  As the OFFLINE web-search provider's document store, so the whole
    pipeline (search -> chunk -> embed -> retrieve -> verify -> cite) runs
    deterministically with no API keys.
2.  As the declarative threshold source for the rules engine. This is used
    in BOTH offline and live mode, because a numeric threshold must never
    depend on an LLM's recollection. In live mode the retrieved page is
    still what gets cited; the rules engine only supplies the arithmetic.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

CORPUS_PATH = Path(__file__).resolve().parent / "statutes.json"


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


@dataclass
class StatuteDocument:
    id: str
    act: str
    title: str
    publisher: str
    domain: str
    url: str
    locator: str
    authority_tier: str
    section: str | None = None
    rule_ref: str | None = None
    search_hint: str = ""
    effective_date: date | None = None
    last_amended: date | None = None
    legal_domains: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    provision_text: str = ""
    threshold_text: str | None = None
    compliance_requirement: str = ""
    obligations: list[str] = field(default_factory=list)
    applicability: dict[str, Any] | None = None
    conflicts_with: list[str] = field(default_factory=list)
    conflict_topic: str | None = None

    @property
    def is_official(self) -> bool:
        return self.authority_tier == "official"

    @property
    def citation_label(self) -> str:
        if self.section:
            return f"{self.act}, {self.section}"
        return self.act

    def searchable_text(self) -> str:
        """Everything a lexical matcher should see."""
        parts = [
            self.act,
            self.section or "",
            self.rule_ref or "",
            self.title,
            self.search_hint,
            " ".join(self.keywords),
            " ".join(self.legal_domains),
            self.provision_text,
            self.threshold_text or "",
            self.compliance_requirement,
            " ".join(self.obligations),
        ]
        return "\n".join(p for p in parts if p)

    def full_text(self) -> str:
        """The 'page content' the offline search provider returns."""
        blocks = [f"{self.act}" + (f" - {self.section}" if self.section else ""), self.title]
        if self.rule_ref:
            blocks.append(f"Read with: {self.rule_ref}")
        blocks.append(self.provision_text)
        if self.threshold_text:
            blocks.append(f"Threshold: {self.threshold_text}")
        if self.compliance_requirement:
            blocks.append(f"Compliance requirement: {self.compliance_requirement}")
        if self.obligations:
            blocks.append("Obligations:\n" + "\n".join(f"- {o}" for o in self.obligations))
        if self.effective_date:
            blocks.append(f"Effective date: {self.effective_date.isoformat()}")
        if self.last_amended:
            blocks.append(f"Last amended: {self.last_amended.isoformat()}")
        return "\n\n".join(blocks)


@dataclass
class Corpus:
    version: str
    jurisdiction: str
    disclaimer: str
    documents: list[StatuteDocument]

    def by_id(self, doc_id: str) -> StatuteDocument | None:
        return next((d for d in self.documents if d.id == doc_id), None)

    @property
    def rule_documents(self) -> list[StatuteDocument]:
        """Documents that carry an evaluable applicability condition."""
        return [
            d for d in self.documents
            if d.applicability and d.applicability.get("conditions")
        ]


@lru_cache(maxsize=1)
def load_corpus() -> Corpus:
    raw = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    docs: list[StatuteDocument] = []
    for item in raw["documents"]:
        docs.append(
            StatuteDocument(
                id=item["id"],
                act=item["act"],
                title=item.get("title", ""),
                publisher=item.get("publisher", ""),
                domain=item.get("domain", ""),
                url=item.get("url", ""),
                locator=item.get("locator", ""),
                authority_tier=item.get("authority_tier", "secondary"),
                section=item.get("section"),
                rule_ref=item.get("rule_ref"),
                search_hint=item.get("search_hint", ""),
                effective_date=_parse_date(item.get("effective_date")),
                last_amended=_parse_date(item.get("last_amended")),
                legal_domains=item.get("legal_domains", []),
                keywords=item.get("keywords", []),
                provision_text=item.get("provision_text", ""),
                threshold_text=item.get("threshold_text"),
                compliance_requirement=item.get("compliance_requirement", ""),
                obligations=item.get("obligations", []),
                applicability=item.get("applicability"),
                conflicts_with=item.get("conflicts_with", []),
                conflict_topic=item.get("conflict_topic"),
            )
        )
    return Corpus(
        version=raw["version"],
        jurisdiction=raw.get("jurisdiction", "India"),
        disclaimer=raw.get("disclaimer", ""),
        documents=docs,
    )
