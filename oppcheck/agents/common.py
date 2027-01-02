"""Helpers shared by agents: prompt loading, numbered text for citation, safe LLM JSON calls."""

from __future__ import annotations

import json
from pathlib import Path

from ..llm import LLM
from ..schema import Case
from ..tools.registry import REGISTRY_DIR, org_by_slug

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
# Prompt versions in use. Older versions stay in prompts/ so earlier runs can be reproduced.
PROMPT_VERSIONS = {"extractor": "v1", "verifier": "v3", "fees": "v1", "reviewer": "v1", "single_llm_baseline": "v1"}


def render_prompt(name: str, **values: str) -> str:
    """Fill {placeholders} by plain replacement (prompts contain JSON braces, so no str.format)."""
    text = (PROMPTS / f"{name}_{PROMPT_VERSIONS[name]}.md").read_text(encoding="utf-8")
    for k, v in values.items():
        text = text.replace("{" + k + "}", v)
    return text


def numbered_offer(case: Case) -> str:
    head = [f"[meta] channel: {case.channel}; received: {case.received}; "
            f"from: {case.sender.name} <{case.sender.address}>"]
    if case.subject:
        head.append(f"[meta] subject: {case.subject}")
    if case.links:
        head.append(f"[meta] links: {', '.join(case.links)}")
    if case.logos:
        head.append(f"[meta] logos shown: {', '.join(case.logos)}")
    body = []
    for src, text in case.documents().items():
        for i, line in enumerate(text.splitlines(), start=1):
            body.append(f"[{src} L{i}] {line}")
    return "\n".join(head + body)


def registry_files(slug: str) -> list[str]:
    org = org_by_slug(slug)
    return [org.page, *org.documents] if org else []


def numbered_registry(slugs: list[str]) -> str:
    out = []
    for slug in slugs:
        for rel in registry_files(slug):
            for i, line in enumerate((REGISTRY_DIR / rel).read_text(encoding="utf-8").splitlines(), start=1):
                out.append(f"[{rel} L{i}] {line}")
    return "\n".join(out)


def to_line(value) -> int:
    """Parse a line number the LLM may write as 3, "3", "L3" or "line 3". Unparseable -> 0 (fails citation check)."""
    import re as _re
    m = _re.search(r"\d+", str(value or ""))
    return int(m.group(0)) if m else 0


def llm_json(llm: LLM | None, prompt: str, *, tier: str = "fast", tag: str = "", state=None) -> dict:
    """Call the LLM for JSON. Any failure returns {} so the deterministic pipeline still produces a verdict.
    When `state` is given, an AI step that produced nothing is counted in state.ai_steps_missed."""
    def missed():
        if state is not None:
            state.ai_steps_missed += 1
        return {}
    if llm is None:
        return missed()
    try:
        resp = llm.complete(prompt, tier=tier, json_mode=True, tag=tag)
        if getattr(resp, "model", "") in ("cache-miss", "unavailable"):
            return missed()
        return resp.json() or {}
    except (json.JSONDecodeError, ValueError, KeyError):
        return missed()
