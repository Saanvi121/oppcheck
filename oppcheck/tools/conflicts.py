"""Conflict detection: do the supplied sources disagree about a deadline or an amount?"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
DEADLINE_WORDS = re.compile(r"\b(deadline|closes?|close on|last date|by|before|register(?:ation)?)\b", re.I)
ISO_RE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
DMY_RE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})(?:\s+(20\d\d))?\b")
MDY_RE = re.compile(r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?\b")


@dataclass
class DatedLine:
    source: str
    line: int
    when: date
    text: str


def dates_in(line: str, default_year: int = 2027) -> list[date]:
    found = []
    for y, m, d in ISO_RE.findall(line):
        found.append(date(int(y), int(m), int(d)))
    for d, mon, y in DMY_RE.findall(line):
        m = MONTHS.get(mon[:3].lower())
        if m:
            found.append(date(int(y or default_year), m, int(d)))
    for mon, d, y in MDY_RE.findall(line):
        m = MONTHS.get(mon[:3].lower())
        if m and 1 <= int(d) <= 31:
            found.append(date(int(y or default_year), m, int(d)))
    return sorted(set(found))


def deadline_lines(sources: dict[str, str]) -> list[DatedLine]:
    out = []
    for name, text in sources.items():
        for i, line in enumerate(text.splitlines(), start=1):
            if DEADLINE_WORDS.search(line):
                for d in dates_in(line):
                    out.append(DatedLine(name, i, d, line.strip()))
    return out


def deadline_conflicts(sources: dict[str, str]) -> list[tuple[DatedLine, DatedLine]]:
    """Pairs of deadline statements from DIFFERENT sources that give different dates."""
    def is_deadline(t: str) -> bool:
        t = t.lower()
        return ("deadline" in t or "close" in t or "last date" in t
                or bool(re.search(r"\b(apply|register|submit)\b.*\b(by|before)\b", t)))
    lines = [d for d in deadline_lines(sources) if is_deadline(d.text)]
    pairs = []
    for i, a in enumerate(lines):
        for b in lines[i + 1:]:
            if a.source != b.source and a.when != b.when:
                pairs.append((a, b))
    return pairs
