"""Agent 2: Org Verifier.

Deterministic: who does the message claim to be, and do the sender, links and logos really belong
to that organisation? LLM: do the message's claims agree with that organisation's registry pages?
Every LLM finding must cite a registry line that the reviewer can check.
"""

from __future__ import annotations

import re

from ..llm import LLM
from ..tools.citations import Citation, citation_holds
from ..tools.domains import check_domain
from ..tools.government import channels as gov_channels, government_claim
from ..tools.logos import check_logos
from ..tools.registry import Org, load_registry, org_by_slug
from ..tools.sender import check_sender
from .common import llm_json, to_line, numbered_registry, render_prompt
from .state import Evidence, RunState

IMITATION = {"lookalike", "homoglyph", "subdomain_trick"}
LLM_CHECK_KINDS = {"org_identity", "promise", "deadline", "other", "fee", "data_request", "pressure"}
CAP_CONTRADICTED = 60


def mentioned_orgs(text: str) -> list[Org]:
    """Registry organisations named in the text, skipping different organisations with a similar name
    ("Brightpath Educational Society" is not "Brightpath Foundation")."""
    found = []
    for o in load_registry():
        names = sorted(set(o.aliases) | {o.name}, key=len, reverse=True)
        for alias in names:
            for m in re.finditer(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", text, re.I):
                after = text[m.end():m.end() + 30]
                nxt = re.match(r"\s+([A-Z][a-z]+)", after)
                full_names = {n.lower() for n in names}
                if nxt and f"{alias} {nxt.group(1)}".lower() not in full_names and \
                        nxt.group(1).lower() in {"society", "educational", "institute", "trust", "academy", "group", "club"}:
                    continue  # a different organisation that shares the first word
                found.append(o)
                break
            if o in found:
                break
    return found


def run(state: RunState, llm: LLM | None = None, focus: list[str] | None = None) -> RunState:
    case = state.case
    if focus is None:
        ev = _deterministic(state)
        state.evidence += ev
    ev_llm = _llm_checks(state, llm, focus)
    if focus:
        state.evidence = [e for e in state.evidence
                          if not (e.agent == "verifier" and e.claim_id in focus and e.indicator.startswith("registry_"))]
    state.evidence += ev_llm
    state.log("verifier", f"claimed organisations: {', '.join(state.claimed_orgs) or 'none in registry'}; "
              f"{len(ev_llm)} registry comparisons" + (f" (re-check of {', '.join(focus)})" if focus else ""))
    return state


def _deterministic(state: RunState) -> list[Evidence]:
    case = state.case
    ev: list[Evidence] = []
    claim_of = {c.kind: c.id for c in reversed(state.claims)}

    sender = check_sender(case.sender.address)
    links = [(l, check_domain(l)) for l in case.links]
    official_link_orgs = [d.org for _, d in links if d.status == "official" and d.org]
    sender_org = sender.org if sender.status == "official" else None

    # Who does the message claim to be?
    claimed: dict[str, Org] = {}
    for o in [sender.org] + [d.org for _, d in links] + official_link_orgs:
        if o:
            claimed[o.slug] = o
    for lid in case.logos:
        o = next((x for x in load_registry() if x.logo_id == lid), None)
        if o:
            claimed[o.slug] = o
    text = " ".join([case.sender.name, case.subject] + list(case.documents().values()))
    for o in mentioned_orgs(text):
        claimed[o.slug] = o
    for c in state.claims:
        if c.kind == "org_identity":
            for o in mentioned_orgs(c.text + " " + c.quote):
                claimed[o.slug] = o
    state.claimed_orgs = sorted(claimed)

    # Sender
    cid = claim_of.get("sender", "c1")
    s_src = f"sender {case.sender.address}"
    if sender.status == "official":
        ev.append(Evidence(claim_id=cid, claim=s_src, source="meta", status="verified", risk=-20,
                           indicator="official_sender", explanation=sender.detail, agent="verifier",
                           registry_ref=f"{sender.org.page}"))
    elif sender.status in IMITATION:
        ev.append(Evidence(claim_id=cid, claim=s_src, source="meta", status="contradicted", risk=60,
                           indicator=f"sender_{sender.status}", explanation=sender.detail, agent="verifier",
                           registry_ref=sender.org.page if sender.org else ""))
    else:
        has_official_link = bool(official_link_orgs)
        if claimed and not has_official_link:
            risk, ind = (30, "personal_email_claims_org") if sender.status == "free_mail" else (20, "sender_not_official")
            orgs = ", ".join(o.name for o in claimed.values())
            ev.append(Evidence(claim_id=cid, claim=s_src, source="meta", status="contradicted", risk=risk,
                               indicator=ind, agent="verifier",
                               explanation=f"{sender.detail}; the message presents itself as {orgs}, "
                                           f"whose official contacts differ"))
        elif claimed:
            ev.append(Evidence(claim_id=cid, claim=s_src, source="meta", status="info", risk=5,
                               indicator="third_party_sender_official_link", agent="verifier",
                               explanation=f"{sender.detail}; it points to the organisation's official site, "
                                           f"so it may be a forward or a third party"))
        else:
            risk = 15 if sender.status == "free_mail" else 10
            ev.append(Evidence(claim_id=cid, claim=s_src, source="meta", status="unverified", risk=risk,
                               indicator="unverifiable_sender", explanation=sender.detail, agent="verifier"))

    # Links
    seen_official = False
    for link, d in links:
        lcid = next((c.id for c in state.claims if c.kind == "link" and link in c.text), cid)
        if d.status == "official":
            if not seen_official:
                ev.append(Evidence(claim_id=lcid, claim=f"link {link}", source="meta", status="verified", risk=-10,
                                   indicator="official_link", explanation=d.detail, agent="verifier",
                                   registry_ref=d.org.page))
                seen_official = True
        elif d.status in IMITATION:
            ev.append(Evidence(claim_id=lcid, claim=f"link {link}", source="meta", status="contradicted", risk=60,
                               indicator=f"link_{d.status}", explanation=d.detail, agent="verifier",
                               registry_ref=d.org.page if d.org else ""))
        elif "forms.gle" in link or "docs.google.com/forms" in link:
            ev.append(Evidence(claim_id=lcid, claim=f"link {link}", source="meta", status="unverified", risk=15,
                               indicator="third_party_form",
                               explanation="applications through an anonymous online form, not an organisation's site",
                               agent="verifier"))
        else:
            ev.append(Evidence(claim_id=lcid, claim=f"link {link}", source="meta", status="unverified", risk=5,
                               indicator="unregistered_link", explanation=d.detail, agent="verifier"))

    # Logos
    for lc in check_logos(case.logos, sender_org, official_link_orgs):
        lcid = next((c.id for c in state.claims if c.kind == "logo" and lc.logo_id in c.text), cid)
        if lc.status == "mismatch":
            ev.append(Evidence(claim_id=lcid, claim=f"logo {lc.logo_id}", source="meta", status="contradicted",
                               risk=35, indicator="logo_mismatch", explanation=lc.detail, agent="verifier",
                               registry_ref=lc.org.page if lc.org else ""))

    # Government claim collected through a non-government channel (pattern from real PIB debunks)
    text_all = " ".join([case.sender.name, case.subject] + list(case.documents().values()))
    claim = government_claim(text_all)
    if claim:
        gov_doms, other_doms = gov_channels(case.links, case.sender.address)
        asks = any(c.kind in {"fee", "data_request"} for c in state.claims) or \
            any("forms.gle" in l or "docs.google.com/forms" in l for l in case.links)
        if not gov_doms and (other_doms or asks):
            ev.append(Evidence(claim_id=cid, claim=f'claims government backing ("{claim}")', source="meta",
                               status="contradicted", risk=35, indicator="government_claim_unofficial_channel",
                               agent="verifier",
                               explanation="claims to be a government scheme but uses no .gov.in or .nic.in address; "
                                           "real schemes are run from official government websites"))

    # Organisation not in the registry at all
    if not claimed:
        ev.append(Evidence(claim_id=cid, claim="organisation", source="meta", status="unverified", risk=15,
                           indicator="organisation_not_in_registry",
                           explanation="no organisation in the registry matches this offer, so its claims cannot be checked",
                           agent="verifier"))
    return ev


def _llm_checks(state: RunState, llm: LLM | None, focus: list[str] | None) -> list[Evidence]:
    if llm is None or not state.claimed_orgs:
        return []
    claims = [c for c in state.claims if c.kind in LLM_CHECK_KINDS and (focus is None or c.id in focus)]
    if not claims:
        return []
    claim_txt = "\n".join(f'{c.id} ({c.kind}, {c.source} L{c.line}): {c.text} | quote: "{c.quote}"' for c in claims)
    prompt = render_prompt("verifier", claims=claim_txt, registry=numbered_registry(state.claimed_orgs))
    if focus:
        prompt += ("\n\nNOTE: an earlier answer for these claims cited registry lines that did not contain the "
                   "quoted words. Copy registry_quote exactly from the cited line, or answer not_covered.")
    out = llm_json(llm, prompt, tier="fast", tag="verifier" + ("-recheck" if focus else ""))
    ev, pos = [], 0
    by_id = {c.id: c for c in claims}
    for chk in out.get("checks", []) if isinstance(out, dict) else []:
        c = by_id.get(str(chk.get("claim_id")))
        res = chk.get("result")
        if not c or res not in {"supported", "contradicted", "caution"}:
            continue
        rel, line = str(chk.get("registry_file", "")), to_line(chk.get("registry_line"))
        quote = str(chk.get("registry_quote", ""))
        ok = citation_holds(state.case, Citation(rel, line, quote))
        if res == "contradicted":
            risk = min(30, CAP_CONTRADICTED - pos) if ok else 0
            pos += risk
            status = "contradicted"
        elif res == "caution":
            risk = min(15, CAP_CONTRADICTED - pos) if ok else 0
            pos += risk
            status = "unverified"
        else:
            # Shown as verified evidence but worth 0 points: a real organisation's message is expected to
            # match its registry, and the official sender/link already earned the credit (no double counting).
            risk = 0
            status = "verified"
        ev.append(Evidence(claim_id=c.id, claim=c.text, source=f"{c.source} L{c.line}", status=status, risk=risk,
                           indicator=f"registry_{res}", explanation=str(chk.get("explanation", ""))[:300],
                           registry_ref=f"{rel}:L{line}", agent="verifier", citation_ok=ok))
    return ev


def claimed_org_objects(state: RunState) -> list[Org]:
    return [o for o in (org_by_slug(s) for s in state.claimed_orgs) if o]
