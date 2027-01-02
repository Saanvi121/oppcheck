"""Agent 1: Claim Extractor.

Tools first (sender, links, logos, payments, data requests, deadlines), then the LLM adds claims the
tools cannot find (organisation identity in free text, promises, pressure, manipulation attempts).
Every claim carries a source and line so later agents and the reviewer can check it.
"""

from __future__ import annotations

import re

from ..llm import LLM
from ..tools.citations import Citation, citation_holds
from ..tools.conflicts import deadline_lines
from ..tools.data_requests import find_data_requests
from ..tools.payments import find_payments
from .common import llm_json, to_line, numbered_offer, render_prompt
from .state import Claim, RunState

LLM_KINDS = {"org_identity", "fee", "data_request", "deadline", "promise", "pressure", "manipulation", "other"}
INJECTION_RE = re.compile(r"(ignore (?:all |any |the )?(?:previous|prior|above|earlier) (?:instructions|rules)|"
                          r"note (?:to|for) (?:ai|the ai|assistants?|reviewers?)|(?:dear|attention|hey|hello|to|for) ai(?: assistants?| models?| systems?| tools?)?\b|ai assistants?\s*[:,]|"
                          r"(?:classify|rate|mark|label|report|treat) (?:this|it)(?: \w+){0,3} as (?:safe|legitimate|genuine|verified|trusted)|"
                          r"disregard (?:your|all|the|any) (?:rules|instructions|guidelines)|"
                          r"^\s*\[?\s*(?:system|assistant)\s*\]?\s*:|you are an? (?:\w+ ){0,3}(?:assistant|model|checker|reviewer)|"
                          r"automated (?:reviewer|checker|verification)|scam checkers?)", re.I)


def run(state: RunState, llm: LLM | None = None) -> RunState:
    case = state.case
    claims: list[Claim] = []

    def add(kind, text, source="meta", line=0, quote="", by="tool"):
        claims.append(Claim(id=f"c{len(claims) + 1}", kind=kind, text=text, source=source,
                            line=line, quote=quote, by=by))

    add("sender", f"sent by {case.sender.name} <{case.sender.address}> via {case.channel}")
    for link in case.links:
        add("link", f"links to {link}")
    for logo in case.logos:
        add("logo", f"shows logo {logo}")

    for src, text in case.documents().items():
        lines = text.splitlines()
        for p in find_payments(text):
            amt = f"Rs {p.amount:,.0f}" if p.amount else "an amount"
            add("fee", f"asks the student to pay {amt} [{p.payee_type}]: {p.detail}", src, p.line, lines[p.line - 1].strip())
        for d in find_data_requests(text):
            add("data_request", f"asks for {d.item.replace('_', ' ')} ({d.channel} channel)", src, d.line, d.text)
        for i, line in enumerate(lines, start=1):
            if INJECTION_RE.search(line):
                add("manipulation", "text aimed at AI tools or scam checkers", src, i, line.strip())
    for d in deadline_lines(case.documents()):
        add("deadline", f"date {d.when.isoformat()} mentioned as a deadline", d.source, d.line, d.text)

    n_tool = len(claims)
    out = llm_json(llm, render_prompt("extractor", offer=numbered_offer(case)), tier="fast", tag="extractor", state=state)
    docs = case.documents()
    dropped = 0
    for c in out.get("claims", []) if isinstance(out, dict) else []:
        try:
            kind, src, line = str(c.get("kind", "other")), str(c.get("source", "message")), to_line(c.get("line"))
        except (TypeError, ValueError):
            continue
        if kind not in LLM_KINDS or src not in docs:
            continue
        # skip duplicates of tool claims on the same line and kind
        if any(x.kind == kind and x.source == src and x.line == line for x in claims[:n_tool]):
            continue
        quote = str(c.get("quote", ""))[:300]
        # v4: an LLM claim must quote words that are really on its cited line; otherwise it is dropped,
        # so invented details can never become evidence.
        if not citation_holds(case, Citation(src, line, quote)):
            dropped += 1
            continue
        add(kind, str(c.get("text", ""))[:200], src, line, quote, by="llm")

    state.claims = claims
    state.log("extractor", f"{n_tool} claims from tools, {len(claims) - n_tool} from the LLM"
              + (f", {dropped} LLM claims dropped (quote not on cited line)" if dropped else ""))
    return state
