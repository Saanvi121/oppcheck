"""Fit Check: does a (safe) offer fit this student's situation?

Separate from the safety verdict on purpose: "is it real?" and "does it work for me?" are different
questions. An expensive genuine programme is not a scam; a free fake is still a fake. Deterministic,
so judges can change a constraint live and see an instant, explainable re-plan.

Constraints: today's date (deadline passed?), the most the student can pay (0 = cannot pay
anything), and whether they can travel to an in-person programme.
"""

from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, Field

from ..tools.conflicts import deadline_lines
from ..tools.payments import AMOUNT_RE, find_payments, parse_amount
from ..tools.registry import REGISTRY_DIR, org_by_slug
from .state import RunState

IN_PERSON_RE = re.compile(r"\b(on campus|in person|lab in|our .{0,20}lab|at our|hostel|campus|venue|"
                          r"singapore|osaka|mumbai|bengaluru lab|pune|travel support|homestay|finals? .{0,20}in)\b", re.I)
REMOTE_RE = re.compile(r"\b(remote|online|work from home|self-paced|from home)\b", re.I)


class StudentContext(BaseModel):
    today: date = date(2027, 1, 15)
    max_fee: float | None = None      # None = no limit set; 0 = cannot pay anything
    can_travel: bool = True
    student_class: int | None = None  # 6-12; None = not given


CLASS_RANGE_RE = re.compile(r"\bclass(?:es)?\s+(\d{1,2})(?:\s*(?:-|–|to|and|&|or)\s*(\d{1,2}))?\b", re.I)
CLOSED_RE = re.compile(r"\b(?:applications?|registrations?|entries)\b[^.]{0,60}?\b(?:are|is|have been|has been)\s+"
                       r"(?:now\s+)?closed\b|\bno longer accepting\b", re.I)


class FitItem(BaseModel):
    check: str
    ok: bool | None                    # None = could not tell
    detail: str


class Fit(BaseModel):
    items: list[FitItem] = Field(default_factory=list)
    summary: str = ""

    @property
    def fits(self) -> bool:
        return all(i.ok is not False for i in self.items)


def _official_deadlines(state: RunState) -> list[tuple[date, str]]:
    """Deadlines from the registry pages of a VERIFIED organisation (official sender or link)."""
    verified = {e.registry_ref.split(":")[0] for e in state.evidence
                if e.indicator in {"official_sender", "official_link"} and e.registry_ref}
    out = []
    for slug in state.claimed_orgs:
        org = org_by_slug(slug)
        if not org or org.page not in verified:
            continue
        sources = {rel: (REGISTRY_DIR / rel).read_text(encoding="utf-8") for rel in [org.page, *org.documents]}
        for d in deadline_lines(sources):
            low = d.text.lower()
            if "deadline" in low or "closes" in low or "apply" in low:
                out.append((d.when, _where(d.source, d.line)))
    return out


def _where(source: str, line: int) -> str:
    """'documents/terms.md', 9 -> 'attachment terms.md, line 9'; 'message', 3 -> 'message, line 3'."""
    if source.startswith("documents/") or source.endswith(".md"):
        return f"official record {source.split('/')[-1]}, line {line}"   # a registry document (audit J8)
    return f"{source}, line {line}"


def check_fit(state: RunState, ctx: StudentContext) -> Fit:
    case = state.case
    items: list[FitItem] = []

    # 1. Deadline: official deadlines win over the message's; the latest official one is used
    #    (extensions are announced as later dates).
    official = _official_deadlines(state)
    msg = [(d.when, _where(d.source, d.line)) for d in deadline_lines(case.documents())]
    if official:
        when, src = max(official)
        basis = f"official deadline {when:%d %b %Y} ({src})"
    elif msg:
        when, src = max(msg)
        basis = f"deadline in the message {when:%d %b %Y} ({src})"
    else:
        when, basis = None, ""
    if when is None:
        items.append(FitItem(check="deadline", ok=None, detail="no deadline found"))
    elif when < ctx.today:
        items.append(FitItem(check="deadline", ok=False, detail=f"passed: {basis}; today is {ctx.today:%d %b %Y}"))
    else:
        days = (when - ctx.today).days
        items.append(FitItem(check="deadline", ok=True, detail=f"{days} day(s) left: {basis}"))

    # 1b. A notice that applications have closed (audit J8)
    for src, text in case.documents().items():
        for i, line in enumerate(text.splitlines(), 1):
            if CLOSED_RE.search(line):
                items = [it for it in items if it.check != "deadline"]
                items.append(FitItem(check="deadline", ok=False, detail=f"applications are closed ({_where(src, i)})"))
                break

    # 2. Fee vs what the student can pay
    fees = []
    for text in case.documents().values():
        fees += [p.amount for p in find_payments(text) if p.amount]
    if ctx.max_fee is not None:
        if not fees:
            items.append(FitItem(check="cost", ok=True, detail="no fee found in the offer"))
        elif max(fees) > ctx.max_fee:
            limit = "cannot pay any fee" if ctx.max_fee == 0 else f"limit Rs {ctx.max_fee:,.0f}"
            waiver = any(w in " ".join(case.documents().values()).lower() for w in ("waiv", "scholarship", "free for"))
            items.append(FitItem(check="cost", ok=False,
                                 detail=f"fee Rs {max(fees):,.0f} is over the student's limit ({limit})"
                                        + ("; the offer mentions a waiver, so ask about it" if waiver else "")))
        else:
            items.append(FitItem(check="cost", ok=True, detail=f"fee Rs {max(fees):,.0f} is within the limit"))

    # 3. Travel
    text = " ".join([case.subject, *case.documents().values()])
    in_person = bool(IN_PERSON_RE.search(text)) and not REMOTE_RE.search(text)
    if not ctx.can_travel:
        items.append(FitItem(check="travel", ok=not in_person,
                             detail="needs attending in person" if in_person else "can be done remotely or locally"))

    # 4. Eligibility by class (audit J8)
    if ctx.student_class is not None:
        ranges = []
        for m in CLASS_RANGE_RE.finditer(text):
            a, b = int(m.group(1)), int(m.group(2) or m.group(1))
            if 1 <= a <= 12 and 1 <= b <= 12:
                ranges.append((min(a, b), max(a, b)))
        if not ranges:
            items.append(FitItem(check="eligibility", ok=None, detail="the offer doesn't say which classes can apply"))
        else:
            lo, hi = min(r[0] for r in ranges), max(r[1] for r in ranges)
            ok = lo <= ctx.student_class <= hi
            items.append(FitItem(check="eligibility", ok=ok,
                                 detail=f"open to Class {lo}" + (f" to {hi}" if hi != lo else "")
                                        + f"; the student is in Class {ctx.student_class}"))

    bad = [i for i in items if i.ok is False]
    label = state.verdict.label if state.verdict else ""
    if label == "Avoid":
        summary = "Not relevant: the offer failed the safety check."
    elif not bad:
        summary = "Fits the student's situation."
    else:
        summary = "Does not fit right now: " + "; ".join(i.detail for i in bad)
    return Fit(items=items, summary=summary)
