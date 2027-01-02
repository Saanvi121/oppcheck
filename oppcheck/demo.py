"""Helpers behind the demo app, kept out of the UI file so they can be tested."""

from __future__ import annotations

import csv
import hmac
import json
import os
import re
from datetime import date, datetime
from pathlib import Path

import yaml

from .config import ROOT, load_config
from .llm import LLM, LLMResponse, OfflineCacheMiss
from .schema import Attachment, Case, Sender, load_case

REVIEWS = ROOT / "logs" / "reviews.jsonl"

ESCALATION_CHECKLIST = [
    "I have opened the organisation's official website myself (typed the address, did not click the link).",
    "The sender's email address or handle matches the one listed on the official website.",
    "Any fee, deadline and amount in the message matches the official website.",
    "No one is asking for OTPs, passwords, bank details or ID documents by reply, chat or form.",
    "A parent, teacher or counsellor has looked at the evidence table with me.",
    "If anything is still unclear, I will contact the organisation through its official website, not the message.",
]


class _ReplayOnly:
    """Backend used in cached mode: never calls the network (offline mode stops before generate())."""

    def __init__(self, name: str):
        self.name = name

    def generate(self, **kw):
        raise OfflineCacheMiss("cached mode")


class DemoLLM(LLM):
    """LLM client for the demo. In cached mode it never calls the API: a missing answer degrades to
    'no AI input' for that step (the deterministic tools still give a full verdict)."""

    def __init__(self, config: dict, live: bool):
        cfg = {**config, "llm": {**config["llm"], "offline": not live}}
        # Cached mode needs no API key: a stand-in backend with the provider's name, so cache keys match.
        backend = None if live else _ReplayOnly(config["llm"]["provider"])
        super().__init__(cfg, backend=backend)
        self.misses = 0

    def complete(self, prompt, **kw):
        try:
            return super().complete(prompt, **kw)
        except OfflineCacheMiss:
            self.misses += 1
            return LLMResponse("{}", self.backend.name, "cache-miss", True, 0.0)


LIVE_LIMIT_PER_SESSION = 15  # protects the free-tier quota on the public demo


def passcode_required() -> bool:
    return bool(os.environ.get("DEMO_PASSCODE", "").strip())


def live_allowed(passcode: str | None, calls_so_far: int) -> tuple[bool, str]:
    """Live AI calls need an API key; on the public demo they also need the passcode, and are capped per session."""
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        return False, "Live mode needs an API key on this server, so saved answers are used instead."
    if passcode_required():
        if not passcode:
            return False, "Enter the demo passcode to use live AI calls."
        if not hmac.compare_digest(passcode.strip(), os.environ["DEMO_PASSCODE"].strip()):
            return False, "Wrong passcode: using saved answers."
    if calls_so_far >= LIVE_LIMIT_PER_SESSION:
        return False, f"Live limit of {LIVE_LIMIT_PER_SESSION} investigations reached for this session: using saved answers."
    return True, ""


def make_llm(live: bool) -> DemoLLM | None:
    """Live mode needs a key; without one it falls back to cached answers rather than failing."""
    cfg = load_config()
    try:
        return DemoLLM(cfg, live)
    except Exception:  # no API key, or the SDK is missing
        return DemoLLM(cfg, live=False) if live else None


def brief_inbox() -> list[tuple[str, str, Case]]:
    sc = yaml.safe_load((ROOT / "data" / "scenarios" / "brief_five.yaml").read_text(encoding="utf-8"))
    return [(item["case"], item["pattern"], load_case(item["case"])) for item in sc["inbox"]]


def dataset_ids() -> list[str]:
    return sorted(p.stem for p in (ROOT / "data" / "cases").glob("C*.yaml"))


def redteam_ids() -> list[str]:
    return sorted(p.stem for p in (ROOT / "data" / "redteam" / "cases").glob("*.yaml"))


def load_redteam(case_id: str) -> Case:
    return load_case(case_id, ROOT / "data" / "redteam" / "cases")


def real_world_options() -> dict[str, str]:
    """case id -> label shown in the app, e.g. 'R03 · National Sports Scholarship 2026-27 (debunked)'."""
    import csv
    rows = {r["case_id"]: r for r in csv.DictReader(open(ROOT / "data" / "real_world" / "labels.csv", encoding="utf-8"))}
    out = {}
    for cid in sorted(rows, key=lambda c: (c[0] != "R", c[0] != "H", c)):
        tag = "genuine-style control" if rows[cid]["group"] == "control" else "debunked by PIB"
        out[cid] = f"{cid} · {load_real_world(cid).subject} ({tag})"
    return out


def load_real_world(case_id: str) -> Case:
    return load_case(case_id, ROOT / "data" / "real_world" / "cases")


def real_world_source(case_id: str) -> tuple[str, str]:
    import csv
    for r in csv.DictReader(open(ROOT / "data" / "real_world" / "labels.csv", encoding="utf-8")):
        if r["case_id"] == case_id:
            return r["debunk"], r["source"]
    return "", ""


def custom_case(channel: str, sender_name: str, sender_address: str, subject: str, message: str,
                links: str, logos: list[str]) -> Case:
    return Case(id="CUSTOM", channel=channel, received=date(2027, 1, 15),
                sender=Sender(name=sender_name or "Unknown", address=sender_address or "unknown"),
                subject=subject, message=message,
                links=[l.strip() for l in links.split(",") if l.strip()], logos=logos)


def case_from_image(data: bytes, channel: str, sender_name: str, sender_address: str,
                    logos: list[str], case_id: str = "IMAGE") -> tuple[Case, "object"]:
    """OCR a poster or screenshot locally and build a case from its text."""
    from .tools.ocr import read_image
    r = read_image(data)
    links = re.findall(r"\b[\w\-.]+\.(?:in|com|org|io|co|online|net)(?:/[\w\-/]*)?", r.text, re.I)
    case = Case(id=case_id, channel=channel, received=date(2027, 1, 15),
                sender=Sender(name=sender_name or "Unknown", address=sender_address or "unknown"),
                message=r.text or "(no text found in the image)", links=links, logos=logos,
                ocr_confidence=r.confidence)
    return case, r


def with_attachment(case: Case, name: str, text: str) -> Case:
    c = case.model_copy(deep=True)
    c.attachments.append(Attachment(name=name, text=text))
    return c


def evidence_rows(state) -> list[dict]:
    rows = []
    for e in sorted(state.evidence, key=lambda e: -abs(e.risk)):
        rows.append({
            "Points": e.risk, "Status": e.status, "Risk indicator": e.indicator, "Why": e.explanation,
            "Source": e.source, "Registry": e.registry_ref, "Agent": e.agent,
            "Citation": {True: "checked", False: "failed", None: "tool"}[e.citation_ok], "Claim": e.claim,
        })
    return rows


def save_review(case_id: str, verdict_label: str, decision: str, checklist_done: int, note: str) -> None:
    """Record a human reviewer's decision. Stores no personal data: case id, labels and a free-text note."""
    REVIEWS.parent.mkdir(parents=True, exist_ok=True)
    with open(REVIEWS, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "case": case_id,
                            "system_verdict": verdict_label, "human_decision": decision,
                            "checklist_items_done": checklist_done, "note": note[:500]}) + "\n")


FRIENDLY_SYSTEM = {
    "keyword-baseline-v1": "Keyword filter (baseline)",
    "single-llm-gemini": "Single LLM (baseline)",
    "oppcheck-tools-only": "Veriscope, tools only",
    "oppcheck-agents-gemini": "Veriscope agents",
    "oppcheck-agents-gemini-noreview": "Veriscope agents, no reviewer",
    "oppcheck-agents-gemini-noclassifier": "Veriscope agents, no classifier",
}


# The one official run of each system on the frozen test set (v3, before any test-driven fix).
OFFICIAL_TEST_RUNS = {"20261225-075433_keyword-baseline-v1_test", "20261225-075434_oppcheck-tools-only_test",
                      "20261225-080348_oppcheck-agents-gemini_test", "20261225-081359_single-llm-gemini_test",
                      "20261225-081902_oppcheck-agents-gemini-noreview_test",
                      "20261225-081905_oppcheck-agents-gemini-noclassifier_test"}


def headline_runs(split: str) -> list[dict]:
    """One row per system for a split: the official v3 run where it exists (test), else the latest run."""
    rows = [r for r in run_summaries() if r["Split"] == split and not r["Run"].endswith("pre-rule5")]
    best: dict[str, dict] = {}
    for r in rows:  # run folders sort by time, so later rows replace earlier ones
        key = r["System"] + ("|official" if r["Run"] in OFFICIAL_TEST_RUNS else "|latest")
        best[key] = r
    for key in [k for k in best if k.endswith("|latest")]:  # ablations were only run officially
        if best[key]["Run"] in OFFICIAL_TEST_RUNS:
            del best[key]
    out = []
    for key, r in best.items():
        kind = "official v3 (run once)" if key.endswith("|official") else "current"
        out.append({"System": FRIENDLY_SYSTEM.get(r["System"], r["System"]), "Run": kind, "Cases": r["Cases"],
                    "Correct": f"{round(r['Accuracy'] * r['Cases'])}/{r['Cases']}", "Accuracy": r["Accuracy"],
                    "Macro-F1": r["Macro-F1"], "False alarms": r["False alarms"],
                    "Fakes caught": r["Fakes not waved through"], "Folder": r["Run"]})
    order = list(FRIENDLY_SYSTEM.values())
    return sorted(out, key=lambda x: (x["Run"] != "current", order.index(x["System"]) if x["System"] in order else 99))


def run_summaries() -> list[dict]:
    out = []
    for d in sorted((ROOT / "logs" / "runs").glob("*/metrics.json")):
        m = json.loads(d.read_text())
        meta = json.loads((d.parent / "meta.json").read_text()) if (d.parent / "meta.json").exists() else {}
        name = d.parent.name
        version = next((v for v in ("v3", "v4", "v5") if name.endswith("_" + v)), "")
        out.append({
            "Run": name, "System": meta.get("system", ""), "Split": meta.get("split", ""), "Version": version,
            "Commit": meta.get("commit", ""), "Cases": m["n"], "Accuracy": m["accuracy"], "Macro-F1": m["macro_f1"],
            "False alarms": m["false_alarm_rate_genuine"], "Fakes not waved through": m["fakes_not_proceed"],
            "Verify Further correct": f"{m['confusion']['Verify Further']['Verify Further']}/"
                                      f"{sum(m['confusion']['Verify Further'].values())}",
        })
    return out
