"""Helpers behind the demo app, kept out of the UI file so they can be tested."""

from __future__ import annotations

import csv
import hmac
import json
import os
import time
import threading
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


def carry_over(before, after, config: dict):
    """Re-planning after new evidence: the original message didn't change, so AI findings about it stay valid.
    When the AI steps couldn't run on the updated case (no saved answer, or no model), its findings about the
    message and sender are carried over, marked as such, and the verdict is decided again. Findings about the new
    document come from the tools, and any AI step that did run on the update always wins."""
    if not after.ai_steps_missed:
        return after
    from .agents.reviewer import decide
    have = {(e.indicator, e.claim) for e in after.evidence}
    attached = {a.name for a in after.case.attachments}
    moved = 0
    for e in before.evidence:
        if e.citation_ok is None or e.agent == "reviewer" or (e.indicator, e.claim) in have:
            continue
        if any(e.source.startswith(n) for n in attached):
            continue
        after.evidence.append(e.model_copy(update={"explanation": e.explanation + " (kept from the first check)"}))
        moved += 1
    if moved:
        after.carried_over = moved
        after.verdict = decide(after, config, None)
    return after


def evidence_rows(state) -> list[dict]:
    rows = []
    for e in sorted(state.evidence, key=lambda e: -abs(e.risk)):
        rows.append({
            "Points": e.risk, "Status": e.status, "Risk indicator": e.indicator,
            "Why": e.explanation[:1].upper() + e.explanation[1:],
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
                            "checklist_items_done": checklist_done, "note": scrub(note)[:500]}) + "\n")


def scrub(text: str) -> str:
    """Remove phone numbers and email addresses from a review note before it's stored (audit Q6)."""
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email removed]", text)
    return re.sub(r"(?<!\d)(?:\+?\d[\d\s-]{8,}\d)(?!\d)", "[number removed]", text)


FRIENDLY_SYSTEM = {
    "keyword-baseline-v1": "Keyword filter (baseline)",
    "single-llm-gemini": "Single LLM (baseline)",
    "oppcheck-tools-only": "Veriscope, tools only",
    "oppcheck-agents-gemini": "Veriscope agents",
    "oppcheck-agents-gemini-noreview": "Veriscope agents, no reviewer",
    "oppcheck-agents-gemini-noclassifier": "Veriscope agents, no classifier",
    "v7-posthoc-tools-only": "Veriscope, tools only",
    "v7-posthoc-agents-cached": "Veriscope agents",
}


# The one official run of each system on the frozen test set (v3, before any test-driven fix).
OFFICIAL_TEST_RUNS = {"20261225-075433_keyword-baseline-v1_test", "20261225-075434_oppcheck-tools-only_test",
                      "20261225-080348_oppcheck-agents-gemini_test", "20261225-081359_single-llm-gemini_test",
                      "20261225-081902_oppcheck-agents-gemini-noreview_test",
                      "20261225-081905_oppcheck-agents-gemini-noclassifier_test"}


def headline_runs(split: str) -> list[dict]:
    """One row per system for a split: the official v3 run where it exists (test), and the latest run."""
    rows = [r for r in run_summaries() if r["Split"] == split and not r["Run"].endswith("pre-rule5")]
    best: dict[str, dict] = {}
    for r in rows:  # run folders sort by time, so later rows replace earlier ones
        friendly = FRIENDLY_SYSTEM.get(r["System"], r["System"])
        key = friendly + ("|official" if r["Run"] in OFFICIAL_TEST_RUNS else "|latest")
        best[key] = r
    for key in [k for k in best if k.endswith("|latest")]:  # ablations were only run officially
        if best[key]["Run"] in OFFICIAL_TEST_RUNS:
            del best[key]
    out = []
    for key, r in best.items():
        if key.endswith("|official"):
            kind = "official v3 (run once)"
        elif split == "test":
            kind = f"{r['Version'] or 'later'} (post-hoc, not a fair test)"
        else:
            kind = r["Version"] or "latest"
        out.append({"System": key.split("|")[0], "Run": kind, "Cases": r["Cases"],
                    "Correct": f"{round(r['Accuracy'] * r['Cases'])}/{r['Cases']}", "Accuracy": r["Accuracy"],
                    "Macro-F1": r["Macro-F1"], "False alarms": r["False alarms"],
                    "Fakes caught": r["Fakes not waved through"], "Verify Further found": r["Verify Further correct"],
                    "Folder": r["Run"]})
    order = list(dict.fromkeys(FRIENDLY_SYSTEM.values()))
    return sorted(out, key=lambda x: ("post-hoc" in x["Run"], order.index(x["System"]) if x["System"] in order else 99))


def run_summaries() -> list[dict]:
    out = []
    for d in sorted((ROOT / "logs" / "runs").glob("*/metrics.json")):
        m = json.loads(d.read_text())
        meta = json.loads((d.parent / "meta.json").read_text()) if (d.parent / "meta.json").exists() else {}
        name = d.parent.name
        version = "v7" if "v7-posthoc" in name else next((v for v in ("v3", "v4", "v5", "v6") if name.endswith("_" + v)), "")
        if not version and name.startswith("20261226"):
            version = "v6"
        out.append({
            "Run": name, "System": meta.get("system", ""), "Split": meta.get("split", ""), "Version": version,
            "Commit": meta.get("commit", ""), "Cases": m["n"], "Accuracy": m["accuracy"], "Macro-F1": m["macro_f1"],
            "False alarms": m["false_alarm_rate_genuine"], "Fakes not waved through": m["fakes_not_proceed"],
            "Verify Further correct": f"{m['confusion']['Verify Further']['Verify Further']}/"
                                      f"{sum(m['confusion']['Verify Further'].values())}",
        })
    return out


# --------------------------------------------------------------------------- everything a student has, as one case
MAX_FILES, MAX_BYTES, MAX_TEXT = 6, 8_000_000, 20_000
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
TEXT_EXT = {".txt", ".md", ".eml", ".csv", ".html", ".htm"}
LINK_RE = re.compile(r"\b(?:https?://)?(?:[\w\-]+\.)+(?:in|com|org|io|co|online|net|edu|gov|info|xyz|site|app|ly|gl|gy|cc|id|at|ee|ac\.in|org\.in|co\.in)\b"
                     r"(?:/[\w\-./?=&%]*)?", re.I)


def read_upload(name: str, data: bytes) -> tuple[str, float | None, str]:
    """Text from one uploaded file: (text, ocr_confidence or None, note for the student)."""
    ext = Path(name).suffix.lower()
    if len(data) > MAX_BYTES:
        return "", None, f"{name}: larger than {MAX_BYTES // 1_000_000} MB, so it was skipped."
    if ext in IMAGE_EXT:
        from .tools.ocr import read_image
        r = read_image(data)
        return r.text, r.confidence, f"{name}: text read from the image by OCR (confidence {r.confidence:.0f}/100)."
    if ext == ".pdf":
        import io
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages[:20]).strip()
        if len(text) >= 20:
            return text, None, f"{name}: text read from {len(reader.pages)} PDF page(s)."
        # a scanned PDF has no text layer: render the pages and read them with OCR
        import pypdfium2 as pdfium
        from .tools.ocr import read_image
        pdf, texts, confs = pdfium.PdfDocument(data), [], []
        for i in range(min(len(pdf), 3)):
            buf = io.BytesIO()
            w, h = pdf[i].get_size()
            scale = min(2.0, 3000 / max(w, h, 1))       # audit Q1: cap the bitmap at 3000 px
            pdf[i].render(scale=scale).to_pil().save(buf, format="PNG")
            r = read_image(buf.getvalue())
            texts.append(r.text)
            confs.append(r.confidence)
        conf = min(confs) if confs else 0.0
        return "\n".join(texts).strip(), conf, f"{name}: scanned PDF, read by OCR (confidence {conf:.0f}/100)."
    if ext in TEXT_EXT or not ext:
        text = data.decode("utf-8", errors="replace")
        if ext in (".html", ".htm"):
            text = re.sub(r"<[^>]+>", " ", text)
        return text, None, f"{name}: read as text."
    return "", None, f"{name}: this file type can't be read, so it was skipped (use an image, PDF or text file)."


def build_case(channel: str, sender_name: str, sender_address: str, subject: str, message: str, links: str,
               logos: list[str], files: list[tuple[str, bytes]] | None = None,
               received: date | None = None, reader=None) -> tuple[Case | None, list[str], str | None]:
    """Build one case from everything the student supplies. Returns (case, notes, error).

    The message can be typed, or read from the first screenshot if nothing is typed. Every other file becomes a
    supplied document that the agents read and cite. Links written in the message or documents are picked up too."""
    notes, attachments, ocr_conf = [], [], None
    message = (message or "").strip()
    files = list(files or [])
    if len(files) > MAX_FILES:
        notes.append(f"Only the first {MAX_FILES} files were read.")
        files = files[:MAX_FILES]
    reader = reader or read_upload
    for name, data in files:
        try:
            text, conf, note = reader(name, data)
        except Exception as exc:   # v7 (audit A5): a damaged or disguised file is skipped, never a crash
            text, conf, note = "", None, (f"{name}: couldn't be read ({type(exc).__name__}), so it was skipped. "
                                          "If it's a screenshot, try saving it again as PNG or JPG.")
        notes.append(note)
        text = text.strip()[:MAX_TEXT]
        if not text:
            continue
        if not message and conf is not None:       # a screenshot of the offer itself
            message, ocr_conf = text, conf
            notes[-1] += " Used as the message."
            continue
        if conf is not None:
            ocr_conf = conf if ocr_conf is None else min(ocr_conf, conf)
        attachments.append(Attachment(name=Path(name).name, text=text))
    if len(message) > MAX_TEXT:
        notes.append(f"The message is long, so only the first {MAX_TEXT:,} characters were checked.")
    if not message:
        return None, notes, ("Paste the text of the offer, or add a screenshot of it. "
                             "Without a message there is nothing to investigate.")
    def part_of_address(src, m):   # "mso.coord@okicici" or "hr@nexora.in" is an address, not a link (audit A12)
        a, b = m.start(), m.end()
        while a > 0 and not src[a - 1].isspace():
            a -= 1
        while b < len(src) and not src[b].isspace():
            b += 1
        return "@" in src[a:b]
    found = [m.group(0).rstrip("./") for src in [message] + [a.text for a in attachments] for m in LINK_RE.finditer(src)
             if not part_of_address(src, m)]
    given = [l.strip() for l in (links or "").split(",") if l.strip()]
    norm = lambda l: re.sub(r"^(?:https?://)?(?:www\.)?", "", l.strip().lower()).rstrip("/")  # noqa: E731 (audit A13)
    seen, all_links = set(), []
    for l in given + found:
        if norm(l) not in seen:
            seen.add(norm(l))
            all_links.append(l)
    if not channel or channel == "auto":      # infer from the sender (final review: email senders showed as WhatsApp)
        a = (sender_address or "").strip()
        channel = ("email" if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", a) else "instagram" if a.startswith("@")
                   else "whatsapp" if re.fullmatch(r"\+?[\d\s-]{8,}", a) else "other")
    first = message.splitlines()[0].strip()
    case = Case(id="CUSTOM", channel=channel or "other", received=received or date.today(),
                sender=Sender(name=(sender_name or "").strip() or "Unknown sender",
                              address=(sender_address or "").strip() or "unknown"),
                subject=(subject or "").strip() or (first[:90] if channel == "email" else ""),
                message=message[:MAX_TEXT], links=all_links, logos=list(logos or []),
                attachments=attachments, ocr_confidence=ocr_conf)
    return case, notes, None


# --------------------------------------------------------------------------- AI availability and progress
DAILY_LIVE_BUDGET = int(os.environ.get("VERISCOPE_DAILY_AI_CALLS", "350"))  # Gemini free tier: 500 requests/day
_USAGE = ROOT / "logs" / "usage"


def _used_today() -> int:
    f = _USAGE / f"{date.today().isoformat()}.json"
    try:
        return int(json.loads(f.read_text())["calls"])
    except Exception:
        return 0


_USAGE_LOCK = threading.Lock()


def _count_live_call() -> None:
    """Server-wide daily counter; the lock keeps concurrent sessions from losing counts (audit Q9)."""
    with _USAGE_LOCK:
        _USAGE.mkdir(parents=True, exist_ok=True)
        f = _USAGE / f"{date.today().isoformat()}.json"
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({"calls": _used_today() + 1}))
        os.replace(tmp, f)


LAST_AI_ERROR: dict = {}   # most recent live-model failure on this server, for the status line only
CIRCUIT_MINUTES = 5
_CIRCUIT = {"until": 0.0}  # after a failure, new checks skip the live model for a few minutes (audit Q9)


def _circuit_open() -> bool:
    return time.time() < _CIRCUIT["until"]


def explain_ai_error(exc: Exception) -> str:
    t = f"{type(exc).__name__} {exc}".lower()
    if any(k in t for k in ("api key", "api_key", "unauthenticated", "401", "permission_denied", "403")):
        return "the Gemini key was rejected. Check that the key in the app's secrets is complete and still active."
    if any(k in t for k in ("429", "quota", "resource_exhausted", "rate")):
        return "Gemini's free quota or rate limit was reached. It resets daily; meanwhile the tool checks decide."
    if any(k in t for k in ("not found", "404")):
        return "the AI model named in config.yaml isn't available to this key."
    return "the AI service couldn't be reached just now."


class AutoLLM(DemoLLM):
    """Saved answers first; new messages go to the live model when it's available, within a daily budget.
    If the model can't be reached, that step gets no AI input and the deterministic tools decide it."""

    def __init__(self, config: dict, allow_live: bool = True):
        self.can_go_live = allow_live and bool(os.environ.get("GEMINI_API_KEY", "").strip())
        try:
            super().__init__(config, live=self.can_go_live)
        except Exception:               # key present but SDK missing, etc.
            self.can_go_live = False
            super().__init__(config, live=False)
        self.live_calls = 0
        self.failed = 0
        self.error = ""                 # this check's own failure, if any (audit Q10)
        if _circuit_open():
            self.can_go_live = False

    def complete(self, prompt, **kw):
        model = self.models[kw.get("tier", "fast")]
        key = self._key(model, kw.get("system", ""), prompt, kw.get("json_mode", True))
        cached = (self.cache_dir / f"{key}.json").exists() or (self.write_dir / f"{key}.json").exists()
        if not cached and (not self.can_go_live or _used_today() >= DAILY_LIVE_BUDGET):
            self.misses += 1
            return LLMResponse("{}", self.backend.name, "cache-miss", True, 0.0)
        try:
            resp = super().complete(prompt, **kw)
        except Exception as exc:
            self.failed += 1
            self.misses += 1
            self.can_go_live = False            # don't keep a student waiting on a service that just failed
            self.error = explain_ai_error(exc)
            LAST_AI_ERROR.update(time=datetime.now().isoformat(timespec="seconds"), why=self.error)
            _CIRCUIT["until"] = time.time() + CIRCUIT_MINUTES * 60
            return LLMResponse("{}", self.backend.name, "unavailable", True, 0.0)
        if not resp.cached:
            self.live_calls += 1
            _count_live_call()
            LAST_AI_ERROR.clear()
        return resp


def ai_status() -> dict:
    """What the AI agents can do right now on this server, in plain words."""
    key = bool(os.environ.get("GEMINI_API_KEY", "").strip())
    left = max(0, DAILY_LIVE_BUDGET - _used_today())
    if key and left and LAST_AI_ERROR:
        return {"live": True, "text": f"AI agents are set up, but the last attempt failed: {LAST_AI_ERROR['why']}"}
    if key and left:
        return {"live": True, "text": "AI agents are live: new messages are read by all four agents."}
    if key:
        return {"live": False, "text": "Today's AI budget is used up: saved answers are reused, and the tool checks "
                                       "decide anything new."}
    return {"live": False, "text": "AI agents are offline on this server: saved answers are reused for known cases, "
                                   "and the deterministic tool checks decide anything new."}


STAGE = {"extract": ("Claim Extractor", "pulling out every claim and where it is"),
         "verify": ("Organisation Verifier", "checking the sender, links, logos and claims against the official record"),
         "fees": ("Fee & Terms Analyst", "checking fees, payees, data requests and terms"),
         "review": ("Evidence Reviewer", "checking citations, applying the safety rules and scoring"),
         "verify_again": ("Organisation Verifier", "re-checking after the reviewer sent work back"),
         "fees_again": ("Fee & Terms Analyst", "re-checking after the reviewer sent work back")}


def investigate_steps(case: Case, config: dict, llm):
    """Run the real pipeline, yielding (node, state) after each agent finishes; the last state is the result."""
    from .agents.graph import build
    from .agents.state import RunState
    app = build(config, llm)
    state = None
    for update in app.stream({"run": RunState(case=case)}, {"recursion_limit": 25}, stream_mode="updates"):
        for node, val in update.items():
            state = val["run"] if isinstance(val, dict) and "run" in val else state
            yield node, state
