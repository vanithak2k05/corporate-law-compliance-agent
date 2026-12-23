"""Source Verification.

Four checks, each answering a question the brief asks explicitly:

1. **Section verification** - does the text actually retrieved contain the
   section it is being cited for? A citation to "Section 138" that points
   at a page which never mentions Section 138 is rejected outright.
2. **Authority separation** - official vs secondary, counted so the
   downstream layers can refuse to rest a statutory claim on commentary.
3. **Staleness** - a source whose own effective date is old, or which has
   been superseded by a newer source on the same subject, is marked.
4. **Conflict detection** - two sources that discuss the same subject but
   state different figures are surfaced as a conflict rather than being
   silently averaged or arbitrarily picked.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timezone

from ..schemas import ConflictNote, EvidenceChunk, SourceDocument, VerificationReport
from .entailment import lexical_support, tokenize

_SECTION_TOKEN = re.compile(
    r"\b(?:section|sec\.?|s\.|rule|regulation|paragraph|para\.?|clause|article)\s*"
    r"(\d+[A-Za-z]*(?:\(\d+\))?(?:\([a-z]+\))?)",
    re.IGNORECASE,
)
_MONEY = re.compile(
    r"\b(?:rs\.?|rupees|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(crore|lakh|cr\b)",
    re.IGNORECASE,
)
_COUNT = re.compile(
    r"\b(\d[\d,]*)\s*(?:or\s+more\s+)?(?:workers|employees|persons|workmen|directors)",
    re.IGNORECASE,
)

# Two chunks this similar are treated as being about the same subject.
SAME_TOPIC_SIMILARITY = 0.45


def _normalise_section(raw: str) -> str:
    return re.sub(r"[\s\-]", "", raw).lower()


def verify_section(section_ref: str | None, content: str) -> tuple[bool, str]:
    """Does `content` actually contain the cited section reference?"""
    if not section_ref:
        return True, "No specific section cited; nothing to verify."
    if not content:
        return False, "Cited section could not be verified: no source text was retrieved."

    wanted = {_normalise_section(part) for part in re.findall(r"\d+[A-Za-z]*(?:\(\d+\))?", section_ref)}
    if not wanted:
        return True, "No numeric section reference to verify."

    found = {_normalise_section(m.group(1)) for m in _SECTION_TOKEN.finditer(content)}
    # Also allow a bare match, e.g. a heading that reads "135. Corporate Social..."
    found |= {_normalise_section(m) for m in re.findall(r"(?m)^\s*(\d+[A-Za-z]*)\.", content)}

    hit = wanted & found
    if hit:
        return True, f"Section reference confirmed in the retrieved source text ({', '.join(sorted(hit))})."

    # A base-section match is partial confirmation: "138" present, "138(1)" asked.
    bases = {re.match(r"\d+[A-Za-z]*", w).group(0) for w in wanted if re.match(r"\d+[A-Za-z]*", w)}
    found_bases = {re.match(r"\d+[A-Za-z]*", f).group(0) for f in found if re.match(r"\d+[A-Za-z]*", f)}
    if bases & found_bases:
        return True, "Base section confirmed in the retrieved source text; sub-clause not separately located."

    return False, (
        f"Cited section {section_ref} was NOT found in the retrieved text of this source. "
        "The citation has been rejected."
    )


def monetary_figures(text: str) -> set[str]:
    out: set[str] = set()
    for match in _MONEY.finditer(text or ""):
        amount = match.group(1).replace(",", "").rstrip(".")
        unit = match.group(2).lower().rstrip(".")
        unit = "crore" if unit.startswith("cr") else unit
        out.add(f"{amount} {unit}")
    return out


def headcount_figures(text: str) -> set[str]:
    return {m.group(1).replace(",", "") for m in _COUNT.finditer(text or "")}


def _is_stale(source: SourceDocument, stale_after_days: int, today: date) -> bool:
    reference = source.effective_date or source.published_at
    if not reference:
        return False
    return (today - reference).days > stale_after_days


def _normalise_act(name: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (name or "").lower())


def _section_digits(section: str | None) -> set[str]:
    """Base section numbers, ignoring sub-clauses.

    Sub-clause numbers must be dropped before comparing: Section 135(1)
    and Section 149(1) both contain a "1", and treating that as a match
    would make every sub-clause of an act look like the same provision.
    """
    cleaned = re.sub(r"\([^)]*\)", " ", section or "")
    return {m.lower() for m in re.findall(r"\b\d+[A-Za-z]?\b", cleaned)}


def same_provision(left: EvidenceChunk, right: EvidenceChunk) -> bool:
    """Do two chunks address the same act and the same section?

    Without this gate, any two passages of a large statute look similar
    enough to be mistaken for a contradiction: Section 138 and Section 204
    both talk about paid-up capital, turnover and bank borrowings in
    crores, and naive numeric comparison 'discovers' a conflict between
    two provisions that simply have different thresholds.
    """
    if _normalise_act(left.act_name) != _normalise_act(right.act_name):
        return False
    if not left.act_name:
        return False
    left_sections, right_sections = _section_digits(left.section_ref), _section_digits(right.section_ref)
    if not left_sections or not right_sections:
        return False
    return bool(left_sections & right_sections)


def commentary_overlap(official: EvidenceChunk, secondary: EvidenceChunk) -> bool:
    """Is a secondary passage restating the same rule as an official one?

    Commentary rarely carries a section number, so provision identity has
    to be inferred. Containment is asymmetric on purpose: we ask how much
    of the (short) commentary is covered by the (long) statutory text.
    """
    return lexical_support(secondary.text, official.text) >= 0.55


class SourceVerifier:
    def __init__(
        self,
        stale_after_days: int = 1825,
        conflict_links: dict[str, list[str]] | None = None,
    ) -> None:
        self.stale_after_days = stale_after_days
        # corpus_id -> ids it is known to contradict or be superseded by
        self.conflict_links = conflict_links or {}

    # -----------------------------------------------------------------
    def verify(
        self,
        sources: list[SourceDocument],
        chunks: list[EvidenceChunk],
    ) -> tuple[list[EvidenceChunk], list[SourceDocument], VerificationReport]:
        today = datetime.now(timezone.utc).date()
        by_source = {s.id: s for s in sources}
        report = VerificationReport(total_chunks=len(chunks))

        # --- 1. section verification ---------------------------------
        for chunk in chunks:
            source = by_source.get(chunk.source_id)
            content = source.content if source else chunk.text
            ok, note = verify_section(chunk.section_ref, content or chunk.text)
            chunk.section_verified = ok
            chunk.verification_note = note
            if not ok:
                report.rejected_refs.append(chunk.ref)

        # --- 2. authority --------------------------------------------
        report.verified_chunks = sum(1 for c in chunks if c.section_verified)
        report.official_chunks = sum(
            1 for c in chunks if c.authority_tier == "official" and c.section_verified
        )
        if report.official_chunks == 0 and chunks:
            report.notes.append(
                "No verified official source was retrieved. Statutory conclusions cannot "
                "rest on secondary commentary alone."
            )

        # --- 3. staleness --------------------------------------------
        for source in sources:
            if _is_stale(source, self.stale_after_days, today):
                source.is_stale = True
        stale_ids = {s.id for s in sources if s.is_stale}
        for chunk in chunks:
            if chunk.source_id in stale_ids:
                chunk.verification_note = (
                    (chunk.verification_note or "")
                    + " Source predates the staleness window and may have been superseded."
                ).strip()
        report.stale_chunks = sum(1 for c in chunks if c.source_id in stale_ids)

        # --- 4. conflicts --------------------------------------------
        report.conflicts = self._detect_conflicts(sources, chunks, by_source)
        for conflict in report.conflicts:
            report.notes.append(conflict.description)

        return chunks, sources, report

    # -----------------------------------------------------------------
    def _detect_conflicts(
        self,
        sources: list[SourceDocument],
        chunks: list[EvidenceChunk],
        by_source: dict[str, SourceDocument],
    ) -> list[ConflictNote]:
        conflicts: list[ConflictNote] = []
        seen_pairs: set[tuple[str, str]] = set()
        seen_topics: set[str] = set()

        for i, left in enumerate(chunks):
            for right in chunks[i + 1:]:
                if left.source_id == right.source_id:
                    continue
                pair = tuple(sorted((left.ref, right.ref)))
                if pair in seen_pairs:
                    continue

                if not self._addresses_same_rule(left, right):
                    continue

                left_money, right_money = monetary_figures(left.text), monetary_figures(right.text)
                left_heads, right_heads = headcount_figures(left.text), headcount_figures(right.text)

                money_conflict = bool(left_money and right_money and left_money != right_money
                                      and not (left_money & right_money))
                head_conflict = bool(left_heads and right_heads and left_heads != right_heads
                                     and not (left_heads & right_heads))
                if not (money_conflict or head_conflict):
                    continue

                seen_pairs.add(pair)
                note = self._describe_conflict(left, right, by_source, left_money, right_money)
                # One note per subject; repeating the same contradiction
                # for every chunk pair would bury the signal.
                if note.topic in seen_topics:
                    continue
                seen_topics.add(note.topic)
                conflicts.append(note)

        return conflicts

    def _addresses_same_rule(self, left: EvidenceChunk, right: EvidenceChunk) -> bool:
        """Gate before any numeric comparison: are these the same rule?"""
        # 1. Declared supersession / contradiction in the corpus metadata.
        if left.corpus_id and right.corpus_id:
            if right.corpus_id in self.conflict_links.get(left.corpus_id, []):
                return True
            if left.corpus_id in self.conflict_links.get(right.corpus_id, []):
                return True

        # 2. Same act and same section.
        if same_provision(left, right):
            return True

        # 3. Official statute vs unsectioned commentary restating it.
        tiers = {left.authority_tier, right.authority_tier}
        if tiers == {"official", "secondary"}:
            official = left if left.authority_tier == "official" else right
            secondary = right if official is left else left
            if not _section_digits(secondary.section_ref):
                return commentary_overlap(official, secondary)

        return False

    def _describe_conflict(
        self,
        left: EvidenceChunk,
        right: EvidenceChunk,
        by_source: dict[str, SourceDocument],
        left_money: set[str],
        right_money: set[str],
    ) -> ConflictNote:
        left_source = by_source.get(left.source_id)
        right_source = by_source.get(right.source_id)

        def rank(chunk: EvidenceChunk, source: SourceDocument | None) -> tuple[int, date]:
            tier = 1 if chunk.authority_tier == "official" else 0
            when = (source.effective_date or source.published_at or date.min) if source else date.min
            return tier, when

        left_rank, right_rank = rank(left, left_source), rank(right, right_source)
        if left_rank >= right_rank:
            winner, loser = (left, left_source), (right, right_source)
            winner_values, loser_values = left_money, right_money
        else:
            winner, loser = (right, right_source), (left, left_source)
            winner_values, loser_values = right_money, left_money

        if loser[1]:
            loser[1].is_stale = True

        reason_bits = []
        if winner[0].authority_tier == "official" and loser[0].authority_tier != "official":
            reason_bits.append("it is an official source while the other is secondary commentary")
        w_date = (winner[1].effective_date or winner[1].published_at) if winner[1] else None
        l_date = (loser[1].effective_date or loser[1].published_at) if loser[1] else None
        if w_date and l_date and w_date > l_date:
            reason_bits.append(f"it is dated {w_date.isoformat()} against {l_date.isoformat()}")
        reason = " and ".join(reason_bits) or "it ranks higher on authority and recency"

        topic = (
            winner[0].section_ref
            or loser[0].act_name
            or winner[0].act_name
            or "the retrieved provision"
        )
        description = (
            f"Conflicting figures on {topic}: [{winner[0].ref}] states "
            f"{', '.join(sorted(winner_values)) or 'one set of figures'} while "
            f"[{loser[0].ref}] states {', '.join(sorted(loser_values)) or 'another set'}. "
            f"[{winner[0].ref}] is preferred because {reason}. "
            f"[{loser[0].ref}] has been marked superseded and is excluded from the conclusion."
        )
        return ConflictNote(topic=str(topic), description=description,
                            refs=[winner[0].ref, loser[0].ref])
