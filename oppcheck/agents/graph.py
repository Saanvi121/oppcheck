"""Orchestration: the four agents as a LangGraph state machine.

extract -> verify -> fees -> review -(send back)-> verify | fees -> review -> end

Verifier and Fee Analyst are independent and could run in parallel; they run in sequence here so
traces and cached LLM calls are deterministic, which matters for repeatable evaluation.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from ..config import load_config
from ..llm import LLM
from ..schema import Case
from . import extractor, fees, reviewer, verifier
from .state import RunState


class G(TypedDict):
    run: RunState


def build(config: dict, llm: LLM | None):
    def n_extract(s: G):
        return {"run": extractor.run(s["run"], llm)}

    def n_verify(s: G):
        return {"run": verifier.run(s["run"], llm)}

    def n_fees(s: G):
        return {"run": fees.run(s["run"], llm)}

    def n_verify_again(s: G):
        r = s["run"]
        return {"run": verifier.run(r, llm, r.send_backs[-1].claim_ids)}

    def n_fees_again(s: G):
        r = s["run"]
        return {"run": fees.run(r, llm, r.send_backs[-1].claim_ids)}

    def n_review(s: G):
        return {"run": reviewer.review(s["run"], config, llm)}

    def route(s: G):
        r = s["run"]
        if r.verdict is not None:
            return END
        return r.send_backs[-1].to

    g = StateGraph(G)
    g.add_node("extract", n_extract)
    g.add_node("verify", n_verify)
    g.add_node("fees", n_fees)
    g.add_node("review", n_review)
    g.add_node("verify_again", n_verify_again)
    g.add_node("fees_again", n_fees_again)
    g.set_entry_point("extract")
    g.add_edge("extract", "verify")
    g.add_edge("verify", "fees")
    g.add_edge("fees", "review")
    g.add_conditional_edges("review", route, {"verifier": "verify_again", "fees": "fees_again", END: END})
    # send-back nodes go straight back to the reviewer
    g.add_edge("verify_again", "review")
    g.add_edge("fees_again", "review")
    return g.compile()


def investigate(case: Case, config: dict | None = None, llm: LLM | None = None) -> RunState:
    config = config or load_config()
    app = build(config, llm)
    out = app.invoke({"run": RunState(case=case)}, {"recursion_limit": 25})
    return out["run"]


def add_evidence(case: Case, name: str, text: str, config: dict | None = None, llm: LLM | None = None) -> tuple[RunState, RunState]:
    """Live re-planning: add a new supplied document and re-run. Returns (before, after) for a diff."""
    before = investigate(case, config, llm)
    updated = case.model_copy(deep=True)
    from ..schema import Attachment
    updated.attachments.append(Attachment(name=name, text=text))
    after = investigate(updated, config, llm)
    after.log("system", f"re-planned after new evidence: {name}")
    return before, after


def evidence_diff(before: RunState, after: RunState) -> dict:
    key = lambda e: (e.indicator, e.claim)  # noqa: E731
    b, a = {key(e): e for e in before.evidence}, {key(e): e for e in after.evidence}
    return {
        "added": [a[k] for k in a.keys() - b.keys()],
        "removed": [b[k] for k in b.keys() - a.keys()],
        "verdict_before": before.verdict.label if before.verdict else None,
        "verdict_after": after.verdict.label if after.verdict else None,
        "score_before": before.verdict.risk_score if before.verdict else None,
        "score_after": after.verdict.risk_score if after.verdict else None,
    }
