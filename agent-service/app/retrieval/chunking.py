"""Section-aware chunking.

Legal text is addressed by section, so a chunk that loses its section
heading is almost useless: a verifier cannot confirm that "Section 138"
really says what was claimed if the chunk no longer records which section
it came from. Every chunk therefore carries the act and section it was
cut from, and the heading is repeated into the chunk body so lexical
matching can see it too.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_SECTION_HEADING = re.compile(
    r"(?:^|\n)\s*((?:Section|Sec\.|S\.|Rule|Regulation|Paragraph|Clause|Article)\s+"
    r"\d+[A-Za-z]*(?:\(\d+\))?(?:\([a-z]+\))?)",
    re.IGNORECASE,
)
_SECTION_INLINE = re.compile(
    r"\b(?:Section|Rule|Regulation|Paragraph)\s+(\d+[A-Za-z]*(?:\(\d+\))?(?:\([a-z]+\))?)",
    re.IGNORECASE,
)


@dataclass
class TextChunk:
    text: str
    index: int
    act_name: str | None = None
    section_ref: str | None = None
    metadata: dict = field(default_factory=dict)


def detect_section(text: str, fallback: str | None = None) -> str | None:
    match = _SECTION_INLINE.search(text)
    if match:
        prefix = match.group(0).split()[0].title()
        return f"{prefix} {match.group(1)}"
    return fallback


def split_paragraphs(text: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    if parts:
        return parts
    single = (text or "").strip()
    return [single] if single else []


def chunk_text(
    text: str,
    *,
    act_name: str | None = None,
    section_ref: str | None = None,
    max_chars: int = 1200,
    overlap: int = 150,
) -> list[TextChunk]:
    """Greedy paragraph packing with a character budget and overlap."""
    paragraphs = split_paragraphs(text)
    if not paragraphs:
        return []

    chunks: list[TextChunk] = []
    buffer: list[str] = []
    buffer_len = 0

    def flush() -> None:
        nonlocal buffer, buffer_len
        if not buffer:
            return
        body = "\n\n".join(buffer).strip()
        if not body:
            buffer, buffer_len = [], 0
            return
        # Join only the parts that exist. Interpolating a missing section
        # produced headings such as "Apprentices Act, 1961 - None", which
        # then surfaced verbatim as the statutory text in the UI.
        heading = " - ".join(part for part in (act_name, section_ref) if part)
        text_with_heading = f"{heading}\n{body}" if heading and heading not in body else body
        chunks.append(
            TextChunk(
                text=text_with_heading,
                index=len(chunks),
                act_name=act_name,
                section_ref=detect_section(body, section_ref),
            )
        )
        if overlap > 0 and len(body) > overlap:
            tail = body[-overlap:]
            buffer, buffer_len = [tail], len(tail)
        else:
            buffer, buffer_len = [], 0

    for paragraph in paragraphs:
        # A paragraph longer than the budget is hard-split rather than dropped.
        while len(paragraph) > max_chars:
            head, paragraph = paragraph[:max_chars], paragraph[max_chars - overlap:]
            buffer.append(head)
            buffer_len += len(head)
            flush()

        if buffer_len + len(paragraph) > max_chars and buffer:
            flush()
        buffer.append(paragraph)
        buffer_len += len(paragraph)

    flush()
    return chunks
