"""Structured hand-offs between agents. Every agent reads and writes these models only."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from ..schema import Case, Label

Status = Literal["verified", "contradicted", "unverified", "conflict", "info"]
Agent = Literal["extractor", "verifier", "fees", "reviewer"]


class Claim(BaseModel):
    """Something the message asserts or asks for, with where it says so."""
    id: str
    kind: str          # org_identity | sender | link | logo | fee | data_request | deadline | promise | pressure | other
    text: str          # the claim in plain words
    source: str        # "message", "attachment:<name>"
    line: int          # 1-based line in that source; 0 if it comes from metadata (sender, logo)
    quote: str = ""    # exact words from that line
    by: Literal["tool", "llm"] = "tool"


class Evidence(BaseModel):
    """One row of the evidence table the student sees."""
    claim_id: str
    claim: str
    source: str              # where the claim was made
    status: Status
    risk: int                # points added to (or removed from) the risk score
    indicator: str           # short name of the risk indicator, e.g. "personal_upi_payment"
    explanation: str
    registry_ref: str = ""   # e.g. "nexora.md:L24" when the registry supports or contradicts
    agent: Agent
    citation_ok: bool | None = None  # set by the reviewer


class SendBack(BaseModel):
    to: Literal["verifier", "fees"]
    reason: str
    claim_ids: list[str] = Field(default_factory=list)


class Verdict(BaseModel):
    label: Label
    risk_score: int
    confidence: float
    reasons: list[str]
    next_steps: list[str]
    human_review: bool
    human_review_reasons: list[str] = Field(default_factory=list)
    hard_rules: list[str] = Field(default_factory=list)
    confidence_notes: list[str] = Field(default_factory=list)   # why confidence was lowered (v7)


class RunState(BaseModel):
    """The whole investigation, passed through the graph."""
    case: Case
    claims: list[Claim] = Field(default_factory=list)
    claimed_orgs: list[str] = Field(default_factory=list)   # registry slugs the message claims to be
    evidence: list[Evidence] = Field(default_factory=list)
    send_backs: list[SendBack] = Field(default_factory=list)
    rounds: int = 0
    verdict: Verdict | None = None
    trace: list[str] = Field(default_factory=list)          # human-readable log of hand-offs
    scam_probability: float | None = None
    carried_over: int = 0          # AI findings reused when re-planning (the message itself didn't change)
    ai_steps_missed: int = 0       # AI steps that returned nothing (no saved answer, model unavailable or no model)

    def log(self, who: str, msg: str):
        self.trace.append(f"[{who}] {msg}")
