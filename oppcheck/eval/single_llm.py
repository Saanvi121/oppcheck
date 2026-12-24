"""Baseline B: one LLM prompt, no tools, no reviewer, no send-back loop.

It gets the same offer and the same registry pages as OppCheck. Comparing it with the agent
pipeline shows what the multi-agent design adds over a single chatbot.
"""

from __future__ import annotations

from ..agents.common import llm_json, numbered_offer, numbered_registry, render_prompt
from ..config import load_config
from ..llm import LLM
from ..schema import LABELS, Case
from ..tools.registry import load_registry
from .run_eval import RUNS


def make_predict():
    cfg = load_config()
    llm = LLM(cfg, call_log=RUNS / "llm_calls.jsonl")
    registry = numbered_registry([o.slug for o in load_registry()])

    def predict(case: Case) -> dict:
        out = llm_json(llm, render_prompt("single_llm_baseline", offer=numbered_offer(case), registry=registry),
                       tier="strong", tag="single-llm")
        label = out.get("label") if isinstance(out, dict) else None
        if label not in LABELS:
            return {"label": "Verify Further", "confidence": None, "reasons": ["unparseable LLM output"]}
        return {"label": label, "confidence": out.get("confidence"), "reasons": [str(r) for r in out.get("reasons", [])][:3]}

    return f"single-llm-{cfg['llm']['provider']}", predict
