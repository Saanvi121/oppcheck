"""Citation checking: does the cited line really contain the quoted evidence?

Used by the Evidence Reviewer to reject claims whose citation does not hold up.
"""

from __future__ import annotations

from dataclasses import dataclass

from rapidfuzz import fuzz

from ..schema import Case
from .registry import source_lines


@dataclass
class Citation:
    source: str   # "message", "attachment:<name>", or a registry path like "nexora.md"
    line: int     # 1-based
    quote: str


def get_line(case: Case, source: str, line: int) -> str | None:
    if source in case.documents():
        lines = case.documents()[source].splitlines()
    else:
        try:
            lines = source_lines(source)
        except (FileNotFoundError, OSError):
            return None
    if 1 <= line <= len(lines):
        return lines[line - 1]
    return None


def citation_holds(case: Case, c: Citation, threshold: int = 85) -> bool:
    """True if the quote appears (allowing small wording differences) on the cited line."""
    text = get_line(case, c.source, c.line)
    if text is None or not c.quote.strip():
        return False
    return fuzz.partial_ratio(c.quote.lower(), text.lower()) >= threshold
