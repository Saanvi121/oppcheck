"""Domain checks: official match, lookalikes, lookalike characters and subdomain tricks.

Deterministic on purpose: the LLM never decides whether a domain is genuine.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from rapidfuzz.distance import Levenshtein

from .registry import Org, all_official_domains

# Characters that look like Latin letters (common homoglyphs).
HOMOGLYPHS = {
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j",
    "ӏ": "l", "ԁ": "d", "ɡ": "g", "ո": "n", "ս": "u", "ѕ": "s", "ԛ": "q", "ԝ": "w",
    "０": "0", "１": "1",
}
# Two-letter suffixes that count as part of the registrable domain, e.g. "co.in".
SECOND_LEVEL = {"co.in", "org.in", "gov.in", "ac.in", "net.in", "co.uk", "edu.in"}


def extract_domain(text: str) -> str:
    """Domain from an email address, URL or bare domain. Empty if none."""
    t = text.strip().lower()
    if "@" in t and not t.startswith("@"):
        t = t.rsplit("@", 1)[1]
    t = re.sub(r"^[a-z]+://", "", t)
    t = t.split("/", 1)[0].split("?", 1)[0].strip(".")
    return t if "." in t else ""


def registrable(domain: str) -> str:
    """The part a person actually registers: nexoratech.in, horizonbank.co.in."""
    parts = domain.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def skeleton(domain: str) -> str:
    """Map lookalike characters to Latin, for comparison."""
    norm = unicodedata.normalize("NFKC", domain)
    return "".join(HOMOGLYPHS.get(ch, ch) for ch in norm)


def has_non_ascii(domain: str) -> bool:
    return any(ord(ch) > 127 for ch in domain)


@dataclass
class DomainCheck:
    domain: str
    status: str            # official | lookalike | homoglyph | subdomain_trick | unknown | none
    org: Org | None = None  # the official org matched or imitated
    detail: str = ""


RECRUIT_WORDS = re.compile(r"(?:careers?|jobs?|hr|hiring|intern(?:ship)?s?|offers?|apply|recruit(?:ment)?|verify|"
                           r"verification|pay(?:ment)?s?|portal|official|team|india|global)+")


def check_domain(text: str) -> DomainCheck:
    domain = extract_domain(text)
    if not domain:
        return DomainCheck("", "none")
    official = all_official_domains()

    # 1. exact or legitimate subdomain of an official domain
    for od, org in official.items():
        if domain == od or domain.endswith("." + od):
            return DomainCheck(domain, "official", org, f"matches official domain {od}")

    # 2. lookalike characters (e.g. Cyrillic 'е')
    if has_non_ascii(domain):
        sk = skeleton(domain)
        for od, org in official.items():
            if sk == od or sk.endswith("." + od):
                return DomainCheck(domain, "homoglyph", org,
                                   f"uses non-Latin characters to imitate {od}")
        # v7 (audit A6): an international domain that imitates nothing in the registry is just unknown.
        return DomainCheck(domain, "unknown", None, "uses non-Latin characters and isn't an official domain in the registry")

    # 3. official name used as a subdomain of someone else's domain
    reg = registrable(domain)
    for od, org in official.items():
        if od in domain and registrable(od) != reg:
            return DomainCheck(domain, "subdomain_trick", org,
                               f"contains {od} but is registered as {reg}")

    # 4. near-miss spellings: one or two edits, hyphens, different ending
    for od, org in official.items():
        od_reg = registrable(od)
        a, b = reg.split(".")[0], od_reg.split(".")[0]
        dist = Levenshtein.distance(reg, od_reg)
        same_name_other_ending = a.replace("-", "") == b.replace("-", "") and reg != od_reg
        if (0 < dist <= 2 and len(b) >= 5) or same_name_other_ending:
            return DomainCheck(domain, "lookalike", org,
                               f"{reg} differs from official {od_reg} by {dist} character(s)")
    # 5. v7 (audit A4): the official name plus extra words ("nexoratech-careers.in", "nexoratechjobs.com")
    label = reg.split(".")[0].replace("-", "")
    for od, org in official.items():
        b = registrable(od).split(".")[0].replace("-", "")
        if len(b) >= 6 and b in label and label != b:
            return DomainCheck(domain, "lookalike", org,
                               f"{reg} adds words to the official name {registrable(od)}")
    # 6. an organisation's short name plus recruitment words ("nexora-careers.online")
    for o in {id(v): v for v in official.values()}.values():
        for a in o.aliases:
            tok = re.sub(r"[^a-z]", "", a.lower())
            if " " in a.strip() or len(tok) < 6 or tok not in label:
                continue
            rest = label.replace(tok, "", 1)
            if rest and RECRUIT_WORDS.fullmatch(rest):
                return DomainCheck(domain, "lookalike", o,
                                   f"{reg} combines the name {a} with \u201c{rest}\u201d but isn't its official domain")
    return DomainCheck(domain, "unknown", None, "not an official domain in the registry")
