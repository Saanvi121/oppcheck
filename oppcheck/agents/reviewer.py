"""Agent 4: Evidence Reviewer (the critic).

1. Checks every LLM-made evidence row's citation; rows whose citation fails carry no risk, and the
   responsible agent is sent back to re-check them (at most `max_send_backs` rounds).
2. Adds cross-source conflicts (e.g. two deadlines).
3. Scores risk with a transparent rule, applies hard rules, sets confidence and human review.
4. Asks the LLM only to explain the result in plain words, from the evidence table alone.
"""

from __future__ import annotations

import re

from ..llm import LLM
from ..tools.conflicts import deadline_conflicts
from .common import llm_json, render_prompt
from .state import Evidence, RunState, SendBack, Verdict

BASE_RISK = 25
CONCRETE = {"personal_payment", "sensitive_data_unsafe_channel", "org_says_it_never_charges", "logo_mismatch",
            "manipulation_attempt", "personal_email_claims_org", "fee_to_unofficial_site",
            "sender_lookalike", "sender_homoglyph", "sender_subdomain_trick",
            "link_lookalike", "link_homoglyph", "link_subdomain_trick",
            "terms_impossible_promise", "terms_unsolicited_win", "guaranteed_outcome",
            "government_claim_unofficial_channel"}
PERSONAL_PAY = {"personal_payment"}
IMITATION = {"sender_lookalike", "sender_homoglyph", "sender_subdomain_trick",
             "link_lookalike", "link_homoglyph", "link_subdomain_trick"}

# Plain-language wording for the fallback explanation (used when the LLM explanation is unavailable).
PLAIN = {
    "official_sender": "the sender's address belongs to the organisation, as listed in the registry",
    "official_link": "the link goes to the organisation's official website",
    "personal_payment": "you are asked to pay a personal account, not the organisation",
    "org_says_it_never_charges": "the organisation says it never charges applicants, but this message asks for money",
    "logo_mismatch": "it shows an organisation's logo but does not come from that organisation",
    "sensitive_data_unsafe_channel": "it asks for ID or bank details by reply, chat or form",
    "personal_email_claims_org": "it claims to be an organisation but uses a personal email address",
    "organisation_not_in_registry": "the organisation is not in the registry, so its claims cannot be checked",
    "sources_disagree": "the supplied documents give different dates",
    "manipulation_attempt": "it contains text that tries to trick AI checkers",
    "fee_differs_from_registry": "the fee is different from the one the organisation lists",
    "government_claim_unofficial_channel": "it claims to be a government scheme but does not use an official .gov.in or .nic.in website",
    "guaranteed_outcome": "it promises a guaranteed result or selection, which genuine programmes do not",
    "image_text_unclear": "the image was hard to read, so a person should check the details",
}

ALREADY_PAID_RE = __import__("re").compile(r"\b(already paid|i paid|have paid|payment (?:done|made))\b", __import__("re").I)
ALREADY_PAID_STEPS = [
    "Tell a parent or guardian today and stop all contact with the sender.",
    "Ask your parent to contact your bank or UPI app's help section about the payment straight away.",
    "Keep the messages and payment screenshot; an adult can report the fraud through official cybercrime channels.",
]

NEXT_STEPS = {
    "Proceed": ["Apply only through the official link shown in the evidence table.",
                "Keep a copy of the message and any receipt.",
                "Tell a parent or teacher before paying any fee, even a small official one."],
    "Verify Further": ["Do not pay or share documents yet.",
                       "Open the organisation's official website yourself (type the address, don't click) and check the details.",
                       "Ask a teacher, parent or school counsellor to look at the evidence with you."],
    "Avoid": ["Do not pay, reply with personal details, or click the links.",
              "Show the message to a parent or teacher.",
              "If the message uses a real organisation's name, you can tell that organisation through its official website."],
}

STEP_CONFLICT = {
    "Proceed": re.compile(r"\b(do not|don't|never)\b.*\b(pay|apply|share)\b|\bavoid\b|\byet\b", re.I),
    "Verify Further": re.compile(r"^(?!.*\b(do not|don't|never|before|until|only after)\b).*\b(pay|apply now|send)\b", re.I),
    "Avoid": re.compile(r"^(?!.*\b(do not|don't|never|not)\b).*\b(apply|pay|send|reply|click)\b|\byet\b", re.I),
}


def review(state: RunState, config: dict, llm: LLM | None = None) -> RunState:
    """Citation check and send-back decision. Returns state; caller routes on state.send_backs[-1]."""
    max_rounds = int(config["pipeline"]["max_send_backs"])
    bad_verifier, bad_fees = [], []
    for e in state.evidence:
        if e.citation_ok is False and e.risk == 0:
            (bad_verifier if e.agent == "verifier" else bad_fees).append(e.claim_id)

    # text read from an image that OCR found hard to read (added once)
    oc = state.case.ocr_confidence
    if oc is not None and oc < 60 and not any(e.indicator == "image_text_unclear" for e in state.evidence):
        state.evidence.append(Evidence(
            claim_id="ocr", claim="text read from an image", source="image", status="unverified", risk=10,
            indicator="image_text_unclear", agent="reviewer",
            explanation=f"the image was hard to read (OCR confidence {oc:.0f}/100), so some details may be wrong"))

    # conflicts between supplied sources (added once)
    if not any(e.indicator == "sources_disagree" for e in state.evidence):
        for a, b in deadline_conflicts(state.case.documents()):
            state.evidence.append(Evidence(
                claim_id=f"{a.source}:L{a.line}", claim=f"deadline {a.when} vs {b.when}",
                source=f"{a.source} L{a.line} / {b.source} L{b.line}", status="conflict", risk=15,
                indicator="sources_disagree", agent="reviewer",
                explanation=f"{a.source} says {a.when:%d %b %Y} but {b.source} says {b.when:%d %b %Y}"))
            break

    if state.rounds < max_rounds and (bad_verifier or bad_fees):
        state.rounds += 1
        sb = (SendBack(to="verifier", reason="registry citations did not match the cited lines", claim_ids=bad_verifier)
              if bad_verifier else
              SendBack(to="fees", reason="quoted words were not on the cited lines", claim_ids=bad_fees))
        state.send_backs.append(sb)
        state.log("reviewer", f"send back #{state.rounds} to {sb.to}: {sb.reason} ({', '.join(sb.claim_ids)})")
        return state

    state.verdict = decide(state, config, llm)
    v = state.verdict
    state.log("reviewer", f"verdict {v.label} (risk {v.risk_score}, confidence {v.confidence:.2f})"
              + (f"; human review: {'; '.join(v.human_review_reasons)}" if v.human_review else ""))
    return state


FEE_TOOL = {"fee_differs_from_registry", "org_says_it_never_charges", "personal_payment",
            "fee_to_unofficial_site", "fee_to_unverifiable_site"}
SENDER_TOOL = {"personal_email_claims_org", "sender_not_official", "sender_lookalike", "sender_homoglyph",
               "sender_subdomain_trick"}
SENDER_WORDS = ("email", "gmail", "domain", "address", "sender", "replies from")


def count_once(state: RunState) -> None:
    """v4: the same fact must not be scored twice. When a deterministic tool already scored a fee or the
    sender, LLM evidence about the same topic stays in the table at 0 points."""
    inds = {e.indicator for e in state.evidence}
    kind_of = {c.id: c.kind for c in state.claims}
    for e in state.evidence:
        if e.risk <= 0 or e.agent == "reviewer" or e.citation_ok is None:
            continue  # only LLM rows (citation_ok set) are candidates
        fee_topic = kind_of.get(e.claim_id) == "fee" or e.indicator in {"terms_disproportionate_fee", "terms_hidden_cost"} \
            or "fee" in e.explanation.lower()
        sender_topic = any(w in e.explanation.lower() for w in SENDER_WORDS)
        if (fee_topic and inds & FEE_TOOL) or (sender_topic and inds & SENDER_TOOL):
            e.explanation += " (already counted by a deterministic check)"
            e.risk = 0


def decide(state: RunState, config: dict, llm: LLM | None = None) -> Verdict:
    count_once(state)
    s = config["scoring"]
    lo, hi = int(s["proceed_below"]), int(s["avoid_above"])
    counted = [e for e in state.evidence if e.citation_ok is not False]
    score = max(0, min(100, BASE_RISK + sum(e.risk for e in counted)))
    inds = {e.indicator for e in counted}

    label = "Proceed" if score < lo else "Avoid" if score > hi else "Verify Further"
    hard: list[str] = []
    sender_official = "official_sender" in inds
    if inds & PERSONAL_PAY:
        # v5: no registry organisation takes payment into a personal UPI ID, QR code or bank account, so this
        # holds even inside a thread that started from an official address (labelling guide, Avoid rule 1).
        hard.append("payment requested to a personal account")
    if inds & IMITATION:
        hard.append("an address imitates a registered organisation")
    if "sensitive_data_unsafe_channel" in inds:
        hard.append("identity or bank details requested through an unsafe channel")
    if hard:
        label = "Avoid"
    elif label == "Avoid" and sender_official and not any(e.status == "contradicted" for e in counted):
        label = "Verify Further"
        hard.append("a verified organisation cannot be rated Avoid on fees or tone alone")
    elif label == "Avoid" and not (inds & CONCRETE) and not any(
            e.indicator == "registry_contradicted" and e.risk > 0 for e in counted):
        # v4: unknown or informal is at most Verify Further unless there is a concrete red flag
        # (labelling guide; fairness to small, genuine organisations).
        label = "Verify Further"
        hard.append("no concrete red flag: an unknown or unverifiable offer is at most Verify Further")

    # confidence: distance from the nearest threshold, raised by hard rules
    d = min(abs(score - lo), abs(score - hi))
    conf = 0.5 + 0.5 * min(d, 30) / 30
    if hard and label == "Avoid":
        conf = max(conf, 0.9)
    conf = round(conf, 2)

    review_reasons = []
    if conf < float(config["pipeline"]["human_review_confidence"]):
        review_reasons.append("low confidence")
    if label == "Avoid" and sender_official:
        review_reasons.append("Avoid on a message from a registered organisation's own address")
    if any(e.indicator == "sources_disagree" for e in counted):
        review_reasons.append("supplied sources disagree")
    if "image_text_unclear" in inds:
        review_reasons.append("text read from an unclear image")
    if "manipulation_attempt" in inds:
        review_reasons.append("the message tries to manipulate AI checkers")

    reasons, steps = _explain(state, label, score, conf, counted, llm)
    if ALREADY_PAID_RE.search(" ".join(state.case.documents().values())) and label != "Proceed":
        # Damage limitation comes first when the student says they have already paid.
        steps = ALREADY_PAID_STEPS + [s for s in steps if s not in ALREADY_PAID_STEPS][:1]
    return Verdict(label=label, risk_score=score, confidence=conf, reasons=reasons, next_steps=steps,
                   human_review=bool(review_reasons), human_review_reasons=review_reasons, hard_rules=hard)


def _explain(state, label, score, conf, counted, llm):
    top = sorted(counted, key=lambda e: -abs(e.risk))
    table = "\n".join(f"- [{e.status}] {e.indicator} ({e.risk:+d}): {e.explanation}"
                      + (f" [registry {e.registry_ref}]" if e.registry_ref else "") for e in top)
    out = llm_json(llm, render_prompt("reviewer", label=label, score=str(score), confidence=f"{conf:.2f}",
                                      evidence=table), tier="fast", tag="reviewer")
    reasons = [str(r) for r in out.get("reasons", [])][:4] if isinstance(out, dict) else []
    steps = [str(r) for r in out.get("next_steps", [])][:3] if isinstance(out, dict) else []
    if not reasons:  # deterministic fallback: the strongest indicators, in plain words, no repeats
        reasons = []
        for e in top:
            if e.risk == 0:
                continue
            text = PLAIN.get(e.indicator, e.explanation)
            text = text[0].upper() + text[1:]
            if text not in reasons:
                reasons.append(text)
            if len(reasons) == 3:
                break
        reasons = reasons or ["No risk indicators were found and the sender matches the registry."]
    # Next steps are safety advice, so they come from the reviewed list for the label. The model's own steps
    # are kept only if none of them contradicts the label (e.g. "do not pay" on a Proceed, "apply" on an Avoid).
    if steps and any(STEP_CONFLICT[label].search(s) for s in steps):
        steps = []
    return reasons, steps or NEXT_STEPS[label]
