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
CONCRETE = {"personal_payment", "fee_to_a_person", "sensitive_data_unsafe_channel", "org_says_it_never_charges", "logo_mismatch",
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
    "fee_to_a_person": "money is to be handed or sent to a person, not paid to the organisation",
    "link_shortener": "the link is shortened, so you can't see where it really goes",
    "unverified_affiliation": "it claims a partner or certifier that can't be confirmed from that organisation's record",
    "personal_details_by_chat": "it asks for personal details such as a school ID, marksheets or parents' numbers by chat",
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


FACT_TOPICS = {"stipend": ("stipend", "salary"), "selection": ("interview", "test", "selection"),
               "guarantee": ("guarantee", "assur", "publication"), "indexing": ("index", "scopus", "web of science")}
UNKNOWN_DUPES = {"unverifiable_sender", "unregistered_link"}


def count_once_v7(state: RunState) -> None:
    """v7 (audit A13/A14/J4/J6): one fact, one score.
    - An AI registry row about a fact a deterministic registry check already scored stays at 0.
    - "We can't identify this organisation" is scored once (organisation_not_in_registry), not three times.
    - Reassuring terms the offer states about itself earn no credit unless the official record confirms them.
    - The same data request on one line is scored once."""
    tool_topics = {t for e in state.evidence if e.indicator == "registry_contradicted" and e.citation_ok is None
                   for t, words in FACT_TOPICS.items() if e.claim.startswith(t)}
    inds = {e.indicator for e in state.evidence}
    seen_data = set()
    for e in state.evidence:
        low = e.explanation.lower()
        if e.indicator == "registry_contradicted" and e.citation_ok is not None and e.risk > 0 and \
                any(w in low for t in tool_topics for w in FACT_TOPICS[t]):
            e.risk, e.explanation = 0, e.explanation + " (already counted by a deterministic registry check)"
        elif e.indicator in UNKNOWN_DUPES and "organisation_not_in_registry" in inds and e.risk > 0:
            e.risk, e.explanation = 0, e.explanation + " (counted once, as 'organisation not in the registry')"
        elif e.indicator == "terms_legitimate_terms" and not e.registry_ref and e.risk < 0:
            e.risk, e.explanation = 0, e.explanation + " (stated by the offer itself, so it earns no credit)"
        elif e.indicator in ("sensitive_data_unsafe_channel", "sensitive_data_requested"):
            k = (e.indicator, e.source)
            if k in seen_data and e.risk > 0:
                e.risk, e.explanation = 0, e.explanation + " (same request, counted once)"
            seen_data.add(k)


THIN_WORDS = 10
OFFER_KINDS = {"fee", "data_request", "deadline", "promise", "pressure"}


V7_ROWS = {"fee_to_a_person", "link_shortener", "unverified_affiliation", "organisation_mentioned", "personal_details_by_chat"}


def _v7_row(e) -> bool:
    return e.indicator in V7_ROWS or e.explanation.endswith("(checked by a deterministic tool)")


def decide(state: RunState, config: dict, llm: LLM | None = None) -> Verdict:
    count_once(state)
    # The explanation prompt is built from the evidence as the v6 rules scored it, so saved AI explanations are
    # reused whenever v7 didn't change the verdict; where it did, the prompt differs and the explanation is redone.
    prompt_view = [e.model_copy() for e in state.evidence if not _v7_row(e)]
    count_once_v7(state)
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
    elif label == "Avoid" and sender_official and not any(e.status == "contradicted" and e.citation_ok is not None
                                                          for e in counted):
        # v7 (audit D1/J6): the real address sent claims its own record contradicts. That needs checking with the
        # organisation (a mistake, or a misused account), not an Avoid from plain-code checks alone.
        label = "Verify Further"
        hard.append("the organisation's own address sent claims its official record contradicts: check with it "
                    "through its official website")
    elif label == "Avoid" and not (inds & CONCRETE) and not any(
            e.indicator == "registry_contradicted" and e.risk > 0 for e in counted):
        # v4: unknown or informal is at most Verify Further unless there is a concrete red flag
        # (labelling guide; fairness to small, genuine organisations).
        label = "Verify Further"
        hard.append("no concrete red flag: an unknown or unverifiable offer is at most Verify Further")

    rule_changed = bool(hard) and not (inds & PERSONAL_PAY or inds & IMITATION or "sensitive_data_unsafe_channel" in inds)
    # Only deterministic findings can block a Proceed: an AI contradiction still adds points, but a rule that
    # overrides the score must rest on something plain code can show (the same standard as the Avoid hard rules).
    concrete = bool(inds & CONCRETE) or any(
        e.risk > 0 and (e.indicator == "fee_differs_from_registry" or
                        (e.indicator in ("registry_contradicted", "registry_caution") and _v7_row(e)))
        for e in counted)
    if label == "Proceed" and concrete:
        # v7 (audit A1/J1): a verified sender doesn't cancel a concrete warning sign about the programme itself.
        label = "Verify Further"
        hard.append("a concrete warning sign was found, so it can't be Proceed, even from a verified address")
        rule_changed = True
    elif label == "Proceed" and "sources_disagree" in inds:
        label = "Verify Further"
        hard.append("the supplied documents disagree, so check the official page before applying")
        rule_changed = True
    words = len(re.findall(r"\w+", state.case.message))
    thin = words < THIN_WORDS and not any(c.kind in OFFER_KINDS for c in state.claims) and not hard
    if thin and label == "Proceed":
        label = "Verify Further"
        hard.append("the message has too little in it to assess")

    # confidence: distance from the nearest threshold, raised by hard rules
    d = min(abs(score - lo), abs(score - hi))
    conf = 0.5 + 0.5 * min(d, 30) / 30
    if hard and label == "Avoid":
        conf = max(conf, 0.9)
    conf = round(conf, 2)

    view = [e for e in prompt_view if e.citation_ok is not False]
    reasons, steps = _explain(state, label, score, conf, counted, llm, view=view)

    # v7 (audit A7/J5): confidence also reflects how much was actually checked. Computed after the explanation
    # prompt, which keeps seeing the threshold margin, so saved AI answers still match.
    notes = []
    if state.ai_steps_missed:
        conf = min(conf, 0.75)
        notes.append(f"{state.ai_steps_missed} AI step(s) didn't run on this version of the case, so the tools "
                     f"checked those parts")
    if rule_changed:
        conf = min(conf, 0.55)
        notes.append("a safety rule overrode the score, so a person should look at it")
    if thin:
        conf = min(conf, 0.5)
        notes.append("the message has too little in it to assess")
    if label == "Avoid" and (inds & PERSONAL_PAY or inds & IMITATION or "sensitive_data_unsafe_channel" in inds):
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

    if thin:
        reasons = ["The message has too little in it to assess: there's no programme, fee, date or request to check."] + \
            [r for r in reasons if not r.startswith("Nothing here is a definite")]
    if ALREADY_PAID_RE.search(" ".join(state.case.documents().values())) and label != "Proceed":
        # Damage limitation comes first when the student says they have already paid.
        steps = ALREADY_PAID_STEPS + [s for s in steps if s not in ALREADY_PAID_STEPS][:1]
    return Verdict(label=label, risk_score=score, confidence=conf, reasons=reasons, next_steps=steps,
                   human_review=bool(review_reasons), human_review_reasons=review_reasons, hard_rules=hard,
                   confidence_notes=notes)


def _explain(state, label, score, conf, counted, llm, view=None):
    top = sorted(counted, key=lambda e: -abs(e.risk))
    table = "\n".join(f"- [{e.status}] {e.indicator} ({e.risk:+d}): {e.explanation}"
                      + (f" [registry {e.registry_ref}]" if e.registry_ref else "")
                      for e in sorted(view if view is not None else counted, key=lambda e: -abs(e.risk)))
    out = llm_json(llm, render_prompt("reviewer", label=label, score=str(score), confidence=f"{conf:.2f}",
                                      evidence=table), tier="fast", tag="reviewer")  # an explanation miss falls back to plain reasons; claims were still checked
    reasons = [str(r) for r in out.get("reasons", [])][:4] if isinstance(out, dict) else []
    steps = [str(r) for r in out.get("next_steps", [])][:3] if isinstance(out, dict) else []
    if not reasons:  # deterministic fallback: the strongest indicators, in plain words, no repeats
        reasons = []
        for e in top:
            if abs(e.risk) < 5 or e.indicator == "text_classifier" or (e.risk < 0 and label != "Proceed"):
                continue
            text = PLAIN.get(e.indicator, e.explanation.replace(" (checked by a deterministic tool)", ""))
            text = text[0].upper() + text[1:]
            if text not in reasons:
                reasons.append(text)
            if len(reasons) == 3:
                break
        inds = {e.indicator for e in counted if e.risk > 0}
        if label == "Verify Further" and not (inds & CONCRETE) and not any(
                e.indicator == "registry_contradicted" and e.risk > 0 for e in counted):
            reasons.append("Nothing here is a definite warning sign (no payment to a person, no ID or bank request, "
                           "no guarantee); it just can't be confirmed against an official record.")
        reasons = reasons or ["No risk indicators were found and the sender matches the registry."]
    # Next steps are safety advice, so they come from the reviewed list for the label. The model's own steps
    # are kept only if none of them contradicts the label (e.g. "do not pay" on a Proceed, "apply" on an Avoid).
    if steps and any(STEP_CONFLICT[label].search(s) for s in steps):
        steps = []
    return reasons, steps or specific_steps(label, counted)


STEP_FOR = {
    "personal_payment": "Don't send money to a personal UPI ID, QR code or account: genuine organisations are paid "
                        "through their own website or your school.",
    "org_says_it_never_charges": "The organisation says it never charges applicants, so don't pay this fee.",
    "fee_differs_from_registry": "Check the fee on the organisation's official website before paying: it differs from "
                                 "the official one.",
    "fee_to_unofficial_site": "Don't pay on that website: it isn't the organisation's own.",
    "fee_channel_unclear": "Ask who receives the fee and how; pay only through an official, receipted channel.",
    "sensitive_data_unsafe_channel": "Don't send ID or bank documents by chat, reply or form.",
    "sensitive_data_requested": "Don't share ID or bank details until you've confirmed the organisation is real.",
    "personal_details_by_chat": "Don't send your school ID, marksheets, photos or parents' numbers to this sender.",
    "personal_email_claims_org": "Only trust messages from the organisation's official address; this one came from a "
                                 "personal account.",
    "sender_not_official": "Check the sender: it isn't one of the organisation's official addresses.",
    "unverified_affiliation": "Look for this programme on the partner organisation's own website before believing "
                              "the partnership.",
    "registry_contradicted": "Compare the offer with the official record: {detail}.",
    "guaranteed_outcome": "Treat any guarantee as a warning sign; ask who confirms it in writing, from their own "
                          "official address.",
    "terms_impossible_promise": "Ask exactly what you'd do to earn what's promised; if it sounds too good, show a teacher.",
    "sources_disagree": "The documents give different dates: check the current date on the official page.",
    "organisation_not_in_registry": "Search for the organisation yourself: an official website, a named team, and past "
                                    "participants a teacher can vouch for.",
    "fee_to_a_person": "Don't hand or send money to a person: pay only through the organisation's own portal or your school office, with a receipt.",
    "link_shortener": "Don't open the shortened link; search for the programme on the organisation's own website.",
    "third_party_form": "Don't fill in the form until you find the same programme on an official website.",
    "logo_mismatch": "The logo belongs to a different organisation from the sender: check with that organisation "
                     "through its own website.",
    "government_claim_unofficial_channel": "Real government schemes are on .gov.in or .nic.in sites: look the scheme up "
                                           "there.",
    "pressure_wording": "Ignore the rush: check the real deadline on the official page.",
    "manipulation_attempt": "The message contains text aimed at checkers like this one: show it to a teacher.",
    "sender_lookalike": "Don't reply or click: the address imitates the real organisation's.",
    "link_lookalike": "Don't open the link: it imitates the official website. Type the official address yourself.",
}
for _k in ("sender_homoglyph", "sender_subdomain_trick"):
    STEP_FOR[_k] = STEP_FOR["sender_lookalike"]
for _k in ("link_homoglyph", "link_subdomain_trick"):
    STEP_FOR[_k] = STEP_FOR["link_lookalike"]


def specific_steps(label: str, counted) -> list[str]:
    """v7 (audit J10/F): up to two steps tied to the strongest findings, then the label's safety steps."""
    out = []
    for e in sorted((e for e in counted if e.risk > 0), key=lambda e: -e.risk):
        tmpl = STEP_FOR.get(e.indicator)
        if not tmpl:
            continue
        detail = e.explanation.replace(" (checked by a deterministic tool)", "")
        step = tmpl.format(detail=detail)
        if step not in out:
            out.append(step)
        if len(out) == 2:
            break
    base = NEXT_STEPS[label]
    if label == "Avoid":
        steps = [base[0]] + out + [base[1]] if out else list(base)
        money = any(e.indicator in ("personal_payment", "fee_to_unofficial_site", "org_says_it_never_charges",
                                    "sensitive_data_unsafe_channel") and e.risk > 0 for e in counted)
        if money:
            steps.append("A parent can report it on the national cybercrime portal (cybercrime.gov.in) or the 1930 "
                         "helpline; if anything was already paid, contact the bank at once.")
        return steps
    return (out + [s for s in base if s not in out])[:3] if out else base
