"""Deterministic checks of an offer's claims against facts in the registry (audit findings A1/J1).

Before this, only the AI verifier compared claims such as the stipend or selection process with the registry,
so without a working AI step a verified sender could advertise anything. These checks need no AI: each fact has
a machine-readable value in data/registry/index.yaml (`facts:`) and a `line` hint so the evidence can cite the
exact registry line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .payments import AMOUNT_RE, parse_amount
from .registry import REGISTRY_DIR, Org

INCOME_NEAR = re.compile(r"(stipend|salary|pay(?:ment)? of|earn|grant|scholarship|award|prize|amount)", re.I)
NO_SELECTION = re.compile(r"(no (?:test|exam|interview)s?\b|without (?:any )?(?:test|exam|interview|selection)|"
                          r"direct(?:ly)? (?:selected|selection|admission)|no selection process|"
                          r"selected without|skip the (?:test|interview))", re.I)
GUARANTEE_WORDS = (r"(guarantee[ds]?|guarnteed|gaurant\w*|assured|assure[sd]?|sure[- ]shot|100%|confirmed|promised|"
                   r"ensures?|pakk[ae]|definitely|(?:all|every)\s+(?:\w+\s+){0,2}(?:will\s+be|are|get)\s+(?=published|selected|admitted|placed)|"
                   r"(?:all|every)\s+(?:\w+\s+){0,2}(?:gets?|will\s+get|receives?)\s+(?=(?:a\s+|an\s+)?(?:job|placement|admission|publication)))")
BENEFIT_RE = re.compile(r"(strengthen\w*|boost\w*|improve\w*|help\w*|stand out|impress\w*)\W+(?:\w+\W+){0,4}?"
                        r"(college|universit\w*|admission\w*|applications?)", re.I)
PUBLISH_RE = re.compile(r"(publish\w*|publication|paper|journal)", re.I)
GUARANTEE_TOPICS = {
    "publication": r"(publish\w*|publication|paper|journal|co-?author\w*)",
    "admission": r"(admission|admit|universit\w*|college|ivy)",
    "award": r"(award|prize|medal)",
    "job": r"(job|placement|employment|pre-placement|ppo)",
}
INDEXED = re.compile(r"(indexed in|scopus|web of science|\bwos\b|ugc[- ]care|pubmed)", re.I)
NEGATION = re.compile(r"\b(not|no|never|isn't|is not|does not|doesn't|without)\b", re.I)


@dataclass
class FactCheck:
    topic: str          # stipend | selection | guarantee | indexing | caution
    msg_line: int       # 1-based line in the message / document
    source: str         # "message" or attachment name
    reg_line: int       # 1-based line on the organisation's registry page (0 if not found)
    explanation: str


def _reg_line(org: Org, hint: str) -> int:
    try:
        for i, line in enumerate((REGISTRY_DIR / org.page).read_text(encoding="utf-8").splitlines(), 1):
            if hint.lower() in line.lower():
                return i
    except OSError:
        pass
    return 0


def _money_near_income(line: str) -> list[float]:
    out = []
    for m in AMOUNT_RE.finditer(line):
        raw = m.group(1) or m.group(2)
        if raw and raw.strip(",") and INCOME_NEAR.search(line[max(0, m.start() - 40):m.start()]):
            amt = parse_amount(raw)
            if amt > 0 and not re.match(r"\s*(?:application |registration )?fee", line[m.end():m.end() + 20], re.I):
                out.append(amt)
    return out


CHANNEL_NAMES = {"whatsapp": "WhatsApp", "telegram": "Telegram", "gmail": "a personal Gmail account",
                 "google_forms": "Google Forms"}


def channel_used(channel: str, sender_address: str, links: list[str]) -> set[str]:
    """Which 'never' channels this case actually arrived through or points to."""
    used = set()
    if channel in ("whatsapp", "telegram"):
        used.add(channel)
    addr = (sender_address or "").lower()
    if addr.endswith("@gmail.com"):
        used.add("gmail")
    if any("forms.gle" in l or "docs.google.com/forms" in l for l in links):
        used.add("google_forms")
    return used


def check_channel(org: Org, channel: str, sender_address: str, links: list[str]) -> FactCheck | None:
    """v7 (audit A11): the record says the organisation never uses this channel, and the case uses it."""
    nc = (org.facts or {}).get("never_channels")
    if not nc:
        return None
    hit = [c for c in nc["channels"] if c in channel_used(channel, sender_address, links)]
    if not hit:
        return None
    return FactCheck("channel", 0, "meta", _reg_line(org, nc["line"]),
                     f"{org.name}'s official record says it never uses {CHANNEL_NAMES[hit[0]]} for this, "
                     f"but this message came through it")


def _is_deadline(t: str) -> bool:
    t = t.lower()
    return ("deadline" in t or "close" in t or "last date" in t
            or bool(re.search(r"\b(apply|register|submit)\b.*\b(by|before)\b", t)))


def check_deadline(org: Org, documents: dict[str, str]) -> FactCheck | None:
    """v7 (audit E1/J8): a deadline in the message that matches none of the official ones. It may be an
    extension, so it's a caution to check the official page, not a contradiction."""
    from .conflicts import deadline_lines
    try:
        official = {d.when for d in deadline_lines({org.page: (REGISTRY_DIR / org.page).read_text(encoding="utf-8")})
                    if _is_deadline(d.text)}
    except OSError:
        return None
    if not official:
        return None
    from .conflicts import dates_in
    cue = re.compile(r"\b(?:by|before|deadline:?|last date(?: is| to apply)?:?|closes(?: on)?)\s+", re.I)
    for d in deadline_lines(documents):
        if not _is_deadline(d.text):
            continue
        # the date right after the deadline cue, not other dates on the line (exam day, results)
        m = cue.search(d.text)
        first = dates_in(d.text[m.end():m.end() + 30]) if m else []
        if not first or first[0] != d.when:
            continue
        # an earlier internal deadline (a school collecting nominations) is normal; a later one needs checking
        if d.when > max(official):
            when = ", ".join(f"{w:%d %b %Y}" for w in sorted(official))
            return FactCheck("deadline", d.line, d.source, _reg_line(org, f"{min(official):%Y-%m-%d}"),
                             f"the message gives the deadline as {d.when:%d %b %Y}, but {org.name}'s official record "
                             f"says {when}; check the date on the official page")
    return None


def check(org: Org, documents: dict[str, str]) -> list[FactCheck]:
    facts = org.facts or {}
    out: list[FactCheck] = []
    dl = check_deadline(org, documents)
    if dl:
        out.append(dl)
    for c in facts.get("cautions", []):
        rx = re.compile(c["cues"], re.I)
        for src, text in documents.items():
            hit = next((i for i, l in enumerate(text.splitlines(), 1) if rx.search(l)), None)
            if hit:
                out.append(FactCheck("caution", hit, src, _reg_line(org, c["line"]),
                                     c["note"].format(org=org.name)))
                break
    for src, text in documents.items():
        for i, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            # 1. stipend / award amount far from the official one
            st = facts.get("stipend")
            if st:
                for amt in _money_near_income(line):
                    if amt >= 1.5 * st["amount"] or amt <= 0.5 * st["amount"]:
                        out.append(FactCheck("stipend", i, src, _reg_line(org, st["line"]),
                                             f"the message promises Rs {amt:,.0f}, but {org.name}'s official record "
                                             f"gives Rs {st['amount']:,.0f} ({st.get('per', 'total')})"))
                        break
            # 2. "no test / no interview / direct selection" when the official process has steps
            sel = facts.get("selection")
            if sel and NO_SELECTION.search(line):
                out.append(FactCheck("selection", i, src, _reg_line(org, sel["line"]),
                                     f"the message says selection needs no test or interview, but {org.name}'s "
                                     f"official selection is: {sel['steps']}"))
            # 3. a guarantee the organisation explicitly does not give
            for topic in facts.get("no_guarantee", {}).get("topics", []):
                pat = GUARANTEE_TOPICS.get(topic)
                m = re.search(GUARANTEE_WORDS, line, re.I)
                if pat and m and re.search(pat, line, re.I) and not NEGATION.search(line[max(0, m.start() - 20):m.start()]):
                    out.append(FactCheck("guarantee", i, src, _reg_line(org, facts["no_guarantee"]["line"]),
                                         f"the message promises a guaranteed {topic}, but {org.name}'s official record "
                                         f"says it does not guarantee this"))
                    break
            # 4. claimed indexing when the journal is not indexed
            ix = facts.get("indexed")
            if ix is not None and not ix.get("value", True):
                m = INDEXED.search(line)
                if m and not NEGATION.search(low[max(0, m.start() - 25):m.start()]):
                    out.append(FactCheck("indexing", i, src, _reg_line(org, ix["line"]),
                                         f"the message says the journal is indexed ({m.group(0)}), but "
                                         f"{org.name}'s official record says it is not indexed in major databases"))
        # 5. a pay-to-publish journal sold as an admissions advantage, when the record says it isn't indexed
        ix = facts.get("indexed")
        if ix is not None and not ix.get("value", True):
            whole = " ".join(text.splitlines())
            m = BENEFIT_RE.search(whole)
            if m and PUBLISH_RE.search(whole):
                line_no = next((i for i, l in enumerate(text.splitlines(), 1) if BENEFIT_RE.search(l)), 1)
                out.append(FactCheck("caution", line_no, src, _reg_line(org, ix["line"]),
                                     f"the message sells publication as a help with applications, but {org.name}'s "
                                     f"official record says the journal isn't indexed in major databases, which the "
                                     f"message doesn't mention"))
    # one row per topic and line
    seen, uniq = set(), []
    for f in out:
        k = (f.topic, f.source, f.msg_line)
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq
