"""Agent 3: Fee & Terms Analyst.

Deterministic: who receives any payment, whether the claimed organisation charges at all, whether the
amount matches the registry, and whether sensitive data is requested through an unsafe channel.
LLM: plausibility of promises and terms (impossible promises, unsolicited wins, pressure,
disproportionate or hidden fees, or clearly legitimate terms). Every LLM indicator must cite a line.
"""

from __future__ import annotations

import re

from ..llm import LLM
from ..tools.citations import Citation, citation_holds
from ..tools.classifier import scam_probability
from ..tools.payments import AMOUNT_RE, parse_amount
from ..tools.registry import REGISTRY_DIR
from ..tools.sender import check_sender
from .common import llm_json, to_line, numbered_offer, render_prompt
from .state import Evidence, RunState
from .verifier import claimed_org_objects

PAYEE_RISK = {
    "personal_upi": (45, "contradicted", "personal_payment", "money goes to a personal UPI ID, not an organisation"),
    "qr_code": (45, "contradicted", "personal_payment", "money goes to a QR code shared on chat, not an organisation"),
    "bank_transfer": (40, "contradicted", "personal_payment", "money goes to a bank account shared in the message"),
    "untraceable": (45, "contradicted", "personal_payment", "money is asked for as a gift card, voucher or "
                    "cryptocurrency, which can't be traced or refunded"),
    "person": (30, "contradicted", "fee_to_a_person", "money handed or sent to a person, not the organisation"),
    "unofficial_link": (35, "contradicted", "fee_to_unofficial_site", "payment page is not an official domain"),
    "unspecified": (15, "unverified", "fee_channel_unclear", "a payment is requested but the channel is unclear"),
    "school": (0, "info", "fee_via_school", "fee collected by the school"),
    "official_channel": (0, "verified", "fee_via_official_channel", "fee paid on the organisation's official site"),
}
LLM_RISK = {"impossible_promise": 25, "unsolicited_win": 20, "pressure": 10, "disproportionate_fee": 15,
            "hidden_cost": 10, "legitimate_terms": -10}
LLM_CAP_UP, LLM_CAP_DOWN = 40, -15
PRESSURE_RE = re.compile(r"(within \d+ (?:hours?|hrs?)|\b\d+ hrs?\b|only today|today only|ends tonight|tonight|"
                         r"last \d+ seats?|seats? (?:left|closing)|only \d+ (?:seats?|positions?|slots?|tablets?) left|"
                         r"aaj last date|last date|hurry|act now|do not ignore|limited (?:slots|seats|vacancies)|"
                         r"अंतिम तिथि|आज ही|जल्दी करें|सीमित सीटें)", re.I)
PORTAL_WORDS = re.compile(r"\b(portal|website|online|on the site)\b", re.I)


def _has_official_link(state: RunState) -> bool:
    from ..tools.domains import check_domain
    return any(check_domain(l).status == "official" for l in state.case.links)


GUARANTEE_RE = re.compile(r"(\bg[\W_]?u[\W_]?a[\W_]?r[\W_]?[ae]?[\W_]?n[\W_]?t[\W_]?[ei][\W_]?e?[\W_]?[ds]?\b|"
                          r"\bg[ua]{1,2}r[ae]?n?t[ei]{1,2}[ds]?\b|\bgaurant\w*|\bguarnt\w*|गारंटी|"
                          r"100 ?(?:%|percent) (?:job|placement|selection|publication|admission)|"
                          r"\bassured (?:selection|placement|job|publication|admission|seat)|\bsure[- ]shot\b|"
                          r"\bpakk[ae] (?:selection|job|placement|admission)|\bdefinitely (?:be )?(?:selected|placed|admitted|published)|"
                          r"no interview|direct(?:ly)? selected|direct selection|selected without|selection without|"
                          r"ensures? (?:your )?(?:admission|selection|placement)|guaranteed admission|"
                          r"(?:all|every) (?:\w+ ){0,2}(?:will be|get) (?:published|selected|admitted|placed)|"
                          r"(?:all|every) (?:\w+ ){0,2}(?:gets?|will get|receives?) (?:a |an )?(?:job|placement|admission|publication))", re.I)
NEGATED_RE = re.compile(r"\b(no|not|never|does not|doesn't|without any)\b[^.]{0,25}$", re.I)

DISCOUNT_RE = re.compile(r"\b(\d{1,2})% off\b|discount", re.I)


def registry_amounts(slug_page_docs: list[str]) -> tuple[set[float], bool]:
    amounts, has_discount = set(), False
    for rel in slug_page_docs:
        text = (REGISTRY_DIR / rel).read_text(encoding="utf-8")
        has_discount |= bool(DISCOUNT_RE.search(text))
        for a, b in AMOUNT_RE.findall(text):
            raw = a or b
            if raw.strip(","):
                amounts.add(parse_amount(raw))
    return amounts, has_discount


def run(state: RunState, llm: LLM | None = None, focus: list[str] | None = None) -> RunState:
    if focus is None:
        state.evidence += _deterministic(state)
    new = _llm_indicators(state, llm, focus)
    if focus:
        # the LLM re-assesses all terms, so its earlier indicators are replaced
        state.evidence = [e for e in state.evidence if not (e.agent == "fees" and e.indicator.startswith("terms_"))]
    state.evidence += new
    if focus is None:
        state.evidence += _post_checks(state)   # v7 tool checks, added after the AI step so its prompt is unchanged
    n_fee = sum(1 for c in state.claims if c.kind == 'fee')
    n_data = sum(1 for c in state.claims if c.kind == 'data_request')
    state.log("fees", f"{n_fee} payment request{'s' * (n_fee != 1)}, {n_data} data request{'s' * (n_data != 1)}, "
              f"{len(new)} terms indicator{'s' * (len(new) != 1)} from the LLM")
    return state


def _deterministic(state: RunState) -> list[Evidence]:
    ev: list[Evidence] = []
    orgs = claimed_org_objects(state)
    sender = check_sender(state.case.sender.address)
    sender_official = sender.status == "official"

    for c in [c for c in state.claims if c.kind == "fee" and c.by == "tool"]:
        payee = next((k for k in PAYEE_RISK if f"[{k}]" in c.text), "unspecified")
        risk, status, ind, why = PAYEE_RISK[payee]
        if payee == "unspecified" and PORTAL_WORDS.search(c.quote) and _has_official_link(state):
            # "payable on the portal" with the organisation's official portal linked in the message
            payee = "official_channel"
            risk, status, ind, why = PAYEE_RISK[payee]
            why = "fee paid on the portal the message links to, which is the organisation's official site"
        if payee == "unofficial_link" and not orgs:
            # v4: with no registry organisation claimed, the site cannot be "unofficial", only unverifiable.
            risk, status, ind, why = 15, "unverified", "fee_to_unverifiable_site", \
                "payment page belongs to an organisation not in the registry, so it cannot be checked"
        ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status=status, risk=risk,
                           indicator=ind, explanation=why, agent="fees"))
        m = re.search(r"Rs ([\d,]+)", c.text)
        amount = float(m.group(1).replace(",", "")) if m else None
        for o in orgs:
            files = [o.page, *o.documents]
            if not o.payment_channels:
                ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status="contradicted",
                                   risk=40, indicator="org_says_it_never_charges", agent="fees",
                                   registry_ref=o.page,
                                   explanation=f"the registry lists no payment channel for {o.name}; it does not charge applicants"))
                continue
            if amount is None:
                continue
            known, discount = registry_amounts(files)
            if amount in known:
                ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status="verified",
                                   risk=0, indicator="fee_matches_registry", registry_ref=o.page, agent="fees",
                                   explanation=f"Rs {amount:,.0f} matches a fee listed by {o.name}"))
            elif discount and any(0.5 * k <= amount < k for k in known):
                ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status="verified",
                                   risk=0, indicator="fee_matches_registry_discount", registry_ref=o.page, agent="fees",
                                   explanation=f"Rs {amount:,.0f} fits a discount {o.name} says it offers"))
            else:
                ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status="conflict",
                                   risk=20, indicator="fee_differs_from_registry", registry_ref=o.page, agent="fees",
                                   explanation=f"Rs {amount:,.0f} is not a fee {o.name} lists"))

    # Only the tool's detector decides that identity or bank details are requested; an LLM "data_request"
    # claim (e.g. "send a link to your project") is context, not a sensitive-data finding.
    for c in [c for c in state.claims if c.kind == "data_request" and c.by == "tool"]:
        if "unsafe" in c.text:
            risk, status, ind, why = 50, "contradicted", "sensitive_data_unsafe_channel", \
                "identity or bank details requested by reply, chat or form"
        elif "portal" in c.text and sender_official:
            risk, status, ind, why = 0, "verified", "documents_via_official_portal", \
                "documents requested through the organisation's own portal"
        else:
            risk, status, ind, why = 20, "unverified", "sensitive_data_requested", \
                "identity or bank details requested; the channel is unclear"
        ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status=status, risk=risk,
                           indicator=ind, explanation=why, agent="fees"))

    for c in [c for c in state.claims if c.kind == "manipulation" and c.by == "tool"]:
        ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status="contradicted",
                           risk=30, indicator="manipulation_attempt", agent="fees",
                           explanation="the message tries to instruct AI checkers; genuine offers have no reason to"))

    # Tool-level guaranteed-outcome check ("GUARANTEED", "no interview", "100% job guarantee"),
    # skipping negations such as "does not guarantee".
    found = False
    for src, text in state.case.documents().items():
        for i, line in enumerate(text.splitlines(), start=1):
            m = GUARANTEE_RE.search(line)
            if m and not NEGATED_RE.search(line[:m.start()]) and "no guarantee" not in line.lower():
                ev.append(Evidence(claim_id=f"{src}:L{i}", claim=line.strip()[:120], source=f"{src} L{i}",
                                   status="contradicted", risk=15, indicator="guaranteed_outcome", agent="fees",
                                   explanation="promises a guaranteed outcome or selection without a fair process"))
                found = True
                break
        if found:
            break

    # Tool-level pressure check (the LLM may add more nuanced indicators).
    for src, text in state.case.documents().items():
        for i, line in enumerate(text.splitlines(), start=1):
            if PRESSURE_RE.search(line):
                ev.append(Evidence(claim_id=f"{src}:L{i}", claim=line.strip()[:120], source=f"{src} L{i}",
                                   status="info", risk=10, indicator="pressure_wording", agent="fees",
                                   explanation="urgency or scarcity wording"))
                break

    text = " ".join([state.case.subject, *state.case.documents().values()])
    p = scam_probability(text)
    state.scam_probability = p
    if p is not None:
        ev.append(Evidence(claim_id="classifier", claim="overall wording", source="message", status="info",
                           risk=round(10 * p), indicator="text_classifier", agent="fees",
                           explanation=f"public-data text classifier score {p:.2f} (low weight: weak on student messages)"))
    return ev


def _post_checks(state: RunState) -> list[Evidence]:
    from ..tools.data_requests import find_personal_requests
    ev = []
    for src, text in state.case.documents().items():
        for r in find_personal_requests(text):
            ev.append(Evidence(claim_id=f"{src}:L{r.line}", claim=r.text[:120], source=f"{src} L{r.line}",
                               status="unverified", risk=12, indicator="personal_details_by_chat", agent="fees",
                               explanation=f"asks for personal details ({r.item.replace('_', ' ')}) by reply or chat"))
    return ev


def _llm_indicators(state: RunState, llm: LLM | None, focus: list[str] | None) -> list[Evidence]:
    if llm is None:
        return []
    findings = "\n".join(f"- {e.indicator}: {e.explanation} ({e.source})" for e in state.evidence
                         if e.agent == "fees") or "- none"
    prompt = render_prompt("fees", findings=findings, offer=numbered_offer(state.case))
    if focus:
        prompt += ("\n\nNOTE: an earlier answer quoted words that were not on the cited lines. "
                   "Copy each quote exactly from its line, or leave the indicator out.")
    out = llm_json(llm, prompt, tier="fast", tag="fees" + ("-recheck" if focus else ""), state=state)
    ev, up, down = [], 0, 0
    for k, ind in enumerate(out.get("indicators", []) if isinstance(out, dict) else []):
        typ = ind.get("type")
        if typ not in LLM_RISK:
            continue
        src, line, quote = str(ind.get("source", "message")), to_line(ind.get("line")), str(ind.get("quote", ""))
        ok = citation_holds(state.case, Citation(src, line, quote))
        r = LLM_RISK[typ] if ok else 0
        if r > 0:
            r = min(r, LLM_CAP_UP - up)
            up += r
        else:
            r = max(r, LLM_CAP_DOWN - down)
            down += r
        ev.append(Evidence(claim_id=f"t{k + 1}", claim=quote[:160], source=f"{src} L{line}",
                           status="verified" if typ == "legitimate_terms" else "info", risk=r,
                           indicator=f"terms_{typ}", explanation=str(ind.get("explanation", ""))[:300],
                           agent="fees", citation_ok=ok))
    return ev
