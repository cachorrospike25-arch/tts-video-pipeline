"""Turn Markdown / plain text into clean, speakable text and split long input.

Cleaning rules:

- Drop fenced code blocks.
- Drop `//` comment lines.
- Strip heading marks, bold/italic/inline-code markers.
- Drop a trailing footnote section introduced by a `---` horizontal rule.
"""

from __future__ import annotations

import re

_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_STAR = re.compile(r"\*(.+?)\*")
_ITALIC_UND = re.compile(r"_(.+?)_")
_INLINE_CODE = re.compile(r"`(.+?)`")
_HEADING = re.compile(r"^#{1,6}\s*")
_SEPARATORS = {"⸻", "---", "***", "==="}


def prepare_text(raw: str, drop_footnotes: bool = True) -> str:
    """Clean Markdown/plain text for TTS narration."""
    text = raw

    if drop_footnotes:
        # Remove a trailing footnote block after a horizontal rule.
        text = re.sub(r"\n-{3,}\n.*", "", text, flags=re.DOTALL)

    out: list[str] = []
    in_code = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if stripped.startswith("//"):
            continue
        if stripped in _SEPARATORS:
            continue
        clean = _HEADING.sub("", stripped)
        clean = _BOLD.sub(r"\1", clean)
        clean = _ITALIC_STAR.sub(r"\1", clean)
        clean = _ITALIC_UND.sub(r"\1", clean)
        clean = _INLINE_CODE.sub(r"\1", clean)
        out.append(clean)

    # Collapse 3+ blank lines to a single blank line.
    joined = "\n".join(out)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def split_for_limit(text: str, limit: int) -> list[str]:
    """Split text into chunks no longer than `limit` characters.

    Prefers paragraph boundaries, then sentence boundaries, then a hard cut.
    Returns a single-element list when the text already fits.
    """
    if limit <= 0 or len(text) <= limit:
        return [text]

    chunks: list[str] = []
    buffer = ""

    def flush() -> None:
        nonlocal buffer
        if buffer.strip():
            chunks.append(buffer.strip())
        buffer = ""

    for para in re.split(r"\n\s*\n", text):
        unit = para.strip()
        if not unit:
            continue
        if len(unit) > limit:
            flush()
            chunks.extend(_split_sentences(unit, limit))
            continue
        candidate = f"{buffer}\n\n{unit}" if buffer else unit
        if len(candidate) > limit:
            flush()
            buffer = unit
        else:
            buffer = candidate
    flush()
    return chunks or [text]


def _split_sentences(text: str, limit: int) -> list[str]:
    pieces = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    buffer = ""
    for sent in pieces:
        if len(sent) > limit:
            if buffer:
                chunks.append(buffer.strip())
                buffer = ""
            chunks.extend(sent[i : i + limit] for i in range(0, len(sent), limit))
            continue
        candidate = f"{buffer} {sent}".strip() if buffer else sent
        if len(candidate) > limit:
            chunks.append(buffer.strip())
            buffer = sent
        else:
            buffer = candidate
    if buffer.strip():
        chunks.append(buffer.strip())
    return chunks
