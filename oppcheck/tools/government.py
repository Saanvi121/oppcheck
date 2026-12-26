"""Government-claim check, derived from real PIB Fact Check debunks (see data/real_world/).

Real Indian government schemes and exams are run from .gov.in or .nic.in addresses (scholarships via
the National Scholarship Portal). Fake schemes almost always claim government backing while collecting
fees or personal data through another domain, a Google Form, a chat number or a personal email.
This rule needs no list of real schemes: the claim plus the unofficial channel is the red flag.
"""

from __future__ import annotations

import re

from .domains import extract_domain

GOV_CLAIM_RE = re.compile(
    r"(government of india|govt\.? of india|central government|centre(?:'s)? scheme|\bministry of\b|"
    r"pradhan mantri|\bpm [a-z]+ yojana|\byojn?a\b|\byojana\b|abhiyaa?n\b|sarkari|national [a-z ]{0,30}(?:scheme|yojana)|"
    r"\b(?:cbse|ncert|nta|ugc|aicte|board exam(?:ination)?s?)\b|"
    r"भारत सरकार|केंद्र सरकार|सरकारी योजना|योजना|मंत्रालय)", re.I)
OFFICIAL_SUFFIXES = (".gov.in", ".nic.in")


def is_official_gov_domain(domain: str) -> bool:
    d = domain.lower().strip(".")
    return d.endswith(OFFICIAL_SUFFIXES) or d in {"gov.in", "nic.in"}


def government_claim(text: str) -> str | None:
    m = GOV_CLAIM_RE.search(text)
    return m.group(0) if m else None


def channels(links: list[str], sender_address: str) -> tuple[list[str], list[str]]:
    """(official gov domains, other domains) among the links and sender."""
    doms = [extract_domain(l) for l in links] + ([extract_domain(sender_address)] if "@" in sender_address
                                                 and not sender_address.startswith("@") else [])
    doms = [d for d in doms if d]
    return [d for d in doms if is_official_gov_domain(d)], [d for d in doms if not is_official_gov_domain(d)]
