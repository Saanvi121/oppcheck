"""Investigation-file markup for the Veriscope app: the examined message, the assessment, findings by
category, evidence and the printable report. All colours are CSS variables from theme.py, so the same
markup renders dark in the app and light in the printed parent/teacher report.
"""

from __future__ import annotations

import html
import re
from collections import defaultdict

from oppcheck.agents.reviewer import PLAIN

from content import CATEGORIES
from theme import FONTS, GLOBAL_CSS, LOGO_SVG, T

VERDICT_LINE = {
    "Proceed": "No warning signs in what could be checked. Apply only through the official link.",
    "Verify Further": "Not proven safe or unsafe. Check it with a teacher or parent before you act.",
    "Avoid": "Do not pay, reply or share documents.",
}
VERDICT_VAR = {"Proceed": "var(--vs-green)", "Verify Further": "var(--vs-text)", "Avoid": "var(--vs-orange)"}
CATEGORY_OF = {ind: c for c in CATEGORIES for ind in c["indicators"]}

CSS = GLOBAL_CSS + """
<style>
/* ---- investigation file header ---- */
.vs-file { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); border: 1px solid var(--vs-border);
  border-radius: 4px; margin: 0 0 1.6rem; background: var(--vs-graphite); }
.vs-file > div { padding: .8rem 1rem; border-right: 1px solid var(--vs-border); min-width: 0; }
.vs-file > div:last-child { border-right: 0; }
.vs-file .k { font: 500 .72rem/1 var(--vs-display); color: var(--vs-faint); margin-bottom: .45rem; }
.vs-file .v { font-size: .92rem; overflow-wrap: anywhere; }
.vs-file .v code { background: none; padding: 0; color: var(--vs-muted); font-size: .82rem; }
.vs-dot { display:inline-block; width:7px; height:7px; border-radius:50%; margin-right:.45rem; vertical-align: 1px; }

/* ---- the examined message ---- */
.oc-head { font-size: .88rem; color: var(--vs-muted); line-height: 1.55; margin-bottom: .75rem; }
.oc-head b { color: var(--vs-text); font-weight: 600; }
.oc-head code { font-size: .8rem; background: none; color: var(--vs-muted); padding: 0; }
.oc-paper { background: var(--vs-graphite); border: 1px solid var(--vs-border); border-radius: 4px;
  padding: 1.2rem 1.1rem 1.2rem 0; font: 400 .98rem/1.6 var(--vs-body); color: var(--vs-text); }
.oc-subject { font: 600 1.05rem/1.35 var(--vs-display); letter-spacing: -.01em; padding: 0 1rem .8rem 3.4rem; border-bottom: 1px solid var(--vs-border); margin-bottom: .7rem; }
.oc-line { margin-bottom: .22rem; display: grid; grid-template-columns: 2.4rem 1fr; column-gap: 1rem; position: relative; }
.oc-no { text-align: right; font: 500 .7rem/1 var(--vs-display); color: var(--vs-faint); padding-top: .5em; user-select: none; }
.oc-txt { white-space: pre-wrap; overflow-wrap: anywhere; padding-right: .2rem; }
.oc-line.flag::before { content: ""; position: absolute; left: 2.75rem; top: .2em; bottom: .2em; width: 3px; border-radius: 2px; background: currentColor; }
.oc-line.flag .oc-no { color: currentColor; }
.oc-note { grid-column: 2; font: 500 .8rem/1.45 var(--vs-body); color: var(--vs-muted); margin: .2rem 0 .6rem; }
.oc-note div + div { margin-top: .15rem; }
.oc-links { font-size: .8rem; color: var(--vs-muted); margin-top: .6rem; }
.oc-key i { display:inline-block; width:3px; height:.9em; border-radius:2px; margin:0 .35rem -.1rem 0; }

/* ---- overall assessment ---- */
.vs-assess { position: relative; border: 1px solid var(--vs-border); background: var(--vs-graphite); border-radius: 4px; padding: 1.3rem 1.4rem 1.1rem; margin-bottom: 1.4rem; }
.vs-assess::before, .vs-assess::after { content:""; position:absolute; width:14px; height:14px; border:0 solid var(--vs-lime); }
.vs-assess::before { top:-1px; left:-1px; border-top-width:2px; border-left-width:2px; }
.vs-assess::after { bottom:-1px; right:-1px; border-bottom-width:2px; border-right-width:2px; }
.vs-assess .k { font: 500 .75rem/1 var(--vs-display); color: var(--vs-faint); margin-bottom: .6rem; }
.oc-stamp-label { font: 600 clamp(2rem, 4vw, 2.7rem)/1 var(--vs-display); letter-spacing: -.035em; }
.oc-stamp-sub { font-size: .98rem; color: var(--vs-text); margin: .45rem 0 1rem; }
.oc-meter { position: relative; height: 6px; margin: .2rem 0 .4rem; display:grid; grid-template-columns: 30fr 35fr 35fr; gap: 2px; }
.oc-meter span { border-radius: 2px; opacity: .8; }
.oc-meter i { position: absolute; top: -6px; width: 3px; height: 18px; background: var(--vs-lime); border-radius: 2px; box-shadow: 0 0 0 2px var(--vs-graphite); }
.oc-scale { display: grid; grid-template-columns: 30% 35% 35%; font-size: .74rem; color: var(--vs-muted); margin-bottom: .9rem; }
.oc-scale span:nth-child(2) { text-align: center; } .oc-scale span:last-child { text-align: right; }
.oc-facts { font-size: .86rem; color: var(--vs-muted); line-height: 1.55; }
.oc-facts b { color: var(--vs-text); font-weight: 600; }
.vs-review { margin-top: .8rem; font-size: .86rem; border-left: 2px solid var(--vs-orange); padding-left: .7rem; }

/* ---- findings by category ---- */
.vs-cats { display:grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: .6rem; margin: .2rem 0 1.6rem; }
.vs-cat { border: 1px solid var(--vs-border); border-radius: 4px; padding: .75rem .85rem; background: var(--vs-obsidian); }
.vs-cat .t { font: 600 .9rem/1.2 var(--vs-display); margin-bottom: .45rem; display:flex; justify-content:space-between; gap:.5rem; }
.vs-cat .s { font-size: .8rem; color: var(--vs-muted); line-height: 1.4; }
.vs-cat.none { color: var(--vs-muted); border-style: dashed; }
.vs-cat.bad { border-color: var(--vs-orange); }
.vs-cat.good { border-color: var(--vs-green); }

/* ---- findings lists ---- */
.vs-find { margin: 0 0 1.3rem; }
.vs-find h4 { font: 600 .95rem/1 var(--vs-display); margin: 0 0 .6rem; display:flex; align-items:center; gap:.5rem; }
.vs-find h4 .n { color: var(--vs-faint); font-weight: 500; }
.vs-item { display:grid; grid-template-columns: 3.2rem 1fr; gap: .8rem; padding: .6rem 0; border-top: 1px solid var(--vs-border); }
.vs-item .pts { font: 600 .85rem/1.4 var(--vs-display); text-align: right; }
.vs-item .e { font-size: .92rem; line-height: 1.5; }
.vs-item .w { font-size: .76rem; color: var(--vs-faint); margin-top: .25rem; }
.vs-item .w b { color: var(--vs-muted); font-weight: 500; }

/* ---- agent steps ---- */
.vs-steps { list-style: none; margin: 0 0 1rem; padding: 0; counter-reset: s; }
.vs-steps li { counter-increment: s; display:grid; grid-template-columns: 2rem 10rem 1fr; gap:.6rem; padding:.55rem 0; border-top:1px solid var(--vs-border); font-size:.86rem; }
.vs-steps li::before { content: counter(s, decimal-leading-zero); font: 600 .75rem/1.6 var(--vs-display); color: var(--vs-lime); }
.vs-steps .a { font: 600 .82rem/1.6 var(--vs-display); }
.vs-steps .d { color: var(--vs-muted); }
.vs-steps li.sb { border-left: 3px solid var(--vs-orange); padding-left: .5rem; }
.vs-steps li.sb .d { color: var(--vs-text); }
.vs-sentback { font: 600 .7rem/1 var(--vs-display); color: var(--vs-obsidian); background: var(--vs-orange); border-radius: 2px; padding: .15rem .35rem; margin-right: .3rem; }

.oc-empty { border: 1px dashed var(--vs-border); border-radius: 4px; padding: 2rem 1.5rem; color: var(--vs-muted); font-size: .95rem; line-height: 1.6; }
.oc-empty b { color: var(--vs-text); }
.oc-mark { margin: .2rem 0 .4rem; } .oc-mark svg { height: 30px; width: auto; }
.oc-tag { color: var(--vs-muted); font-size: .84rem; line-height: 1.45; margin: .3rem 0 1rem; }
.oc-safety { font-size: .78rem; line-height: 1.5; color: var(--vs-muted); border-top: 1px solid var(--vs-border); padding-top: .9rem; margin-top: .6rem; }
.oc-safety b { color: var(--vs-text); }

@media (min-width: 761px) {
  .st-key-inv-done [data-testid="stHorizontalBlock"] > div:first-child { position: sticky; top: 4.5rem; align-self: flex-start; }
}
@media (max-width: 760px) {
  .vs-file { grid-template-columns: 1fr 1fr; }
  .vs-file > div:nth-child(2) { border-right: 0; }
  .vs-file > div:nth-child(-n+2) { border-bottom: 1px solid var(--vs-border); }
  .oc-paper { font-size: .94rem; padding-right: .8rem; }
  .oc-subject { padding-left: 1.2rem; }
  .oc-line { grid-template-columns: 1.6rem 1fr; column-gap: .75rem; }
  .oc-line.flag::before { left: 1.95rem; }
  .vs-steps li { grid-template-columns: 2rem 1fr; } .vs-steps .d { grid-column: 2; }
  .st-key-inv-done [data-testid="stHorizontalBlock"] > div:nth-child(2) { order: -1; }
}
</style>
"""

# Light palette for the printed report: same classes, same structure, readable on paper.
PRINT_VARS = """
:root { --vs-obsidian:#FFFFFF; --vs-graphite:#FFFFFF; --vs-raised:#F4F4F2; --vs-lime:#4E6B00; --vs-text:#15171A;
  --vs-muted:#55585C; --vs-faint:#6B6E71; --vs-border:#D6D7D9; --vs-orange:#B04A14; --vs-green:#2E7345;
  --vs-display:'Space Grotesk', 'Inter', sans-serif; --vs-body:'Inter', system-ui, sans-serif; }
"""


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def wordmark() -> str:
    return (f"<div class='oc-mark'>{LOGO_SVG}</div>"
            "<div class='oc-tag'>Investigates internships, scholarships, competitions and courses offered to students, "
            "and shows the evidence behind every verdict.</div>")


def safety_note() -> str:
    return ("<div class='oc-safety'><b>Sandbox.</b> Every organisation, offer and person here is fictional, and links are "
            "never opened. Don't upload real personal documents. Veriscope reports warning signs, not accusations: before "
            "you pay or share anything, check with a parent or teacher.</div>")


# --------------------------------------------------------------------------- evidence helpers
def md(text) -> str:
    """Escape Markdown so text from a message or an AI model can't add links, images or formatting (audit Q4)."""
    return re.sub(r"([\\`*_\[\]()!#<>|~{}+:$-])", r"\\\1", str(text))


def severity(e) -> str:
    """'concern' | 'check' | 'good' | 'none' for one evidence row."""
    if e.indicator == "text_classifier" and e.risk < 15:
        return "none"      # a weak background signal, shown only in the evidence table
    if e.risk == 0 and ("counted once" in e.explanation or "already counted" in e.explanation):
        return "none"      # the same fact is already listed once with its points
    if e.status in ("contradicted", "conflict") or e.risk >= 30:
        return "concern"
    if e.risk > 0 or e.status == "unverified":
        return "check"
    if e.risk < 0 or e.status == "verified":
        return "good"
    return "none"


SEV_VAR = {"concern": "var(--vs-orange)", "check": "var(--vs-text)", "good": "var(--vs-green)", "none": "var(--vs-faint)"}


def where(source: str) -> str:
    """Plain wording for an evidence source: 'message L4' -> 'line 4'."""
    m = re.fullmatch(r"message L(\d+)", source or "")
    if m:
        return f"line {m.group(1)}"
    return {"meta": "sender, links and logos", "message": "whole message", "registry": "official record"}.get(
        source, re.sub(r"^(documents/|attachment:)", "attachment ", source or ""))


def registry_ref(ref: str | None) -> str:
    """'nexora.md:L15' -> 'official record (nexora), line 15'."""
    if not ref:
        return ""
    m = re.fullmatch(r"(documents/)?([\w\-]+)(?:\.md)?(?::L(\d+))?", ref)
    if not m:
        return f"official record ({ref})"
    what = f"official document {m.group(2)}" if m.group(1) else f"official record ({m.group(2)})"
    return what + (f", line {m.group(3)}" if m.group(3) else "")


def _line_marks(evidence) -> dict[int, list]:
    marks = defaultdict(list)
    for e in evidence:
        m = re.fullmatch(r"message L(\d+)", e.source or "")
        if m and (e.risk != 0 or e.status in ("verified", "contradicted", "conflict")):
            marks[int(m.group(1))].append(e)
    return marks


def _note(e) -> str:
    text = PLAIN.get(e.indicator) or e.explanation or e.indicator.replace("_", " ")
    return text[0].upper() + text[1:]


def letter(case, evidence=None) -> str:
    """The offer as an examined document, with every cited line marked in the margin."""
    marks = _line_marks(evidence or [])
    sender = f"<b>{esc(case.sender.name)}</b> <code>{esc(case.sender.address)}</code>"
    head = (f"<div class='oc-head'>{esc(case.channel.title())} from {sender}<br>"
            f"Received {esc(case.received)}</div>")
    rows = []
    if case.subject:
        rows.append(f"<div class='oc-subject'>{esc(case.subject)}</div>")
    rank = {"concern": 3, "check": 2, "good": 1, "none": 0}
    for i, line in enumerate(case.message.splitlines(), start=1):
        es = marks.get(i, [])
        if not es:
            rows.append(f"<div class='oc-line'><div class='oc-no'>{i}</div><div class='oc-txt'>{esc(line) or '&nbsp;'}</div></div>")
            continue
        worst = max((severity(e) for e in es), key=rank.get)
        seen, notes = set(), []
        for e in sorted(es, key=lambda e: -rank[severity(e)]):
            n = _note(e)
            if n not in seen:
                seen.add(n)
                notes.append(esc(n))
        rows.append(f"<div class='oc-line flag' style='color:{SEV_VAR[worst]}'><div class='oc-no'>{i}</div>"
                    f"<div class='oc-txt' style='color:var(--vs-text)'>{esc(line) or '&nbsp;'}</div>"
                    f"<div class='oc-note'>{''.join(f'<div>{n}</div>' for n in notes[:2])}</div></div>")
    extra = []
    if marks:
        extra.append("<div class='oc-links oc-key'>"
                     "<i style='background:var(--vs-orange)'></i>warning sign &nbsp; "
                     "<i style='background:var(--vs-text)'></i>needs checking &nbsp; "
                     "<i style='background:var(--vs-green)'></i>matches the official record</div>")
    if case.links:
        extra.append("<div class='oc-links'>Links, read but never opened: " + esc(", ".join(case.links)) + "</div>")
    if case.logos:
        extra.append("<div class='oc-links'>Logos shown: " + esc(", ".join(case.logos)) + "</div>")
    return head + f"<div class='oc-paper'>{''.join(rows)}</div>" + "".join(extra)


# --------------------------------------------------------------------------- investigation file
def claimed_org(case) -> str:
    """Registry organisations the message names (the same detection the Organisation Verifier uses)."""
    from oppcheck.agents.verifier import mentioned_orgs
    text = " ".join([case.sender.name, case.subject, case.message] + [a.text for a in case.attachments])
    return ", ".join(o.name for o in mentioned_orgs(text))


def file_header(case, result) -> str:
    if result is None:
        status = "<span class='vs-dot' style='background:var(--vs-faint)'></span>Not investigated yet"
    elif result.verdict.human_review:
        status = "<span class='vs-dot' style='background:var(--vs-orange)'></span>Complete, sent to a person for review"
    else:
        status = "<span class='vs-dot' style='background:var(--vs-lime)'></span>Complete"
    org = claimed_org(case)
    subject = case.subject or (case.message.splitlines() or [""])[0][:80]
    cells = [("Opportunity", esc(subject) or "Untitled"),
             ("Organisation named", esc(org) if org else "<span style='color:var(--vs-muted)'>"
              + "None from the registry" + "</span>"),
             ("Sender", f"{esc(case.sender.name)}<br><code>{esc(case.sender.address)}</code>"),
             ("Status", status)]
    return "<div class='vs-file'>" + "".join(f"<div><div class='k'>{k}</div><div class='v'>{v}</div></div>" for k, v in cells) + "</div>"


def stamp(v, lo: int = 30, hi: int = 65) -> str:
    """The verdict panel. lo/hi are the thresholds actually used (Strictness moves them, audit Q16)."""
    col = VERDICT_VAR[v.label]
    pos = max(0, min(100, v.risk_score))
    review = ""
    if v.human_review:
        review = "<div class='vs-review'>A person should review this result: " + esc("; ".join(v.human_review_reasons)) + "</div>"
    return (f"<div class='vs-assess'><div class='k'>Overall assessment</div>"
            f"<div class='oc-stamp-label' style='color:{col}'>{esc(v.label)}</div>"
            f"<div class='oc-stamp-sub'>{esc(VERDICT_LINE[v.label])}</div>"
            f"<div class='oc-meter' role='img' aria-label='Risk score {pos} out of 100' "
            f"style='grid-template-columns:{lo}fr {hi - lo}fr {100 - hi}fr'>"
            f"<span style='background:var(--vs-green)'></span><span style='background:var(--vs-faint)'></span>"
            f"<span style='background:var(--vs-orange)'></span><i style='left:calc({pos}% - 1px)'></i></div>"
            f"<div class='oc-scale'><span>Proceed under {lo}</span><span>Verify further</span><span>Avoid over {hi}</span></div>"
            + (f"<div class='oc-facts'><b>{esc(v.label)} by safety rule.</b> " + esc("; ".join(v.hard_rules)).capitalize()
               + (f" (the score alone would be {esc(score_label(pos, lo, hi))})." if score_label(pos, lo, hi) != v.label else ".")
               + "</div>" if v.hard_rules else "")
            + f"<div class='oc-facts'>Risk score <b>{pos}</b> of 100. How clear-cut: <b title='{v.confidence:.2f}'>"
            f"{esc(clarity(v.confidence))}</b>. This says how far the score sits from a threshold and how much could be "
            f"checked. It is not a probability that the offer is fake."
            + (" " + esc(_cap("; ".join(getattr(v, "confidence_notes", []) or []))) + "." if getattr(v, "confidence_notes", None) else "")
            + f"</div>{review}</div>")


def score_label(score: int, lo: int = 30, hi: int = 65) -> str:
    return "Proceed" if score < lo else "Avoid" if score > hi else "Verify Further"


def clarity(conf: float) -> str:
    """Confidence in words; never shown as 100%."""
    return "Clear-cut" if conf >= 0.85 else "Fairly clear" if conf >= 0.65 else "Borderline"


def categories(result) -> str:
    """One tile per evaluation category: what was found, in plain counts."""
    by = defaultdict(list)
    for e in result.evidence:
        c = CATEGORY_OF.get(e.indicator)
        by[c["id"] if c else "other"].append(e)
    tiles = []
    for c in CATEGORIES:
        es = by.get(c["id"], [])
        sev = [severity(e) for e in es]
        n_bad, n_chk, n_ok = sev.count("concern"), sev.count("check"), sev.count("good")
        if not es:
            cls, state, s = "none", "No finding", "Nothing in this message for this check."
        elif n_bad:
            cls, state = "bad", "<span style='color:var(--vs-orange)'>Concern</span>"
            s = f"{n_bad} warning sign{'s' if n_bad > 1 else ''}" + (f", {n_ok} verified" if n_ok else "")
        elif n_chk:
            cls, state = "", "Check"
            s = f"{n_chk} point{'s' if n_chk > 1 else ''} to check" + (f", {n_ok} verified" if n_ok else "")
        else:
            cls, state = "good", "<span style='color:var(--vs-green)'>Verified</span>"
            s = f"{n_ok} verified" if n_ok else "Checked, nothing found"
        tiles.append(f"<div class='vs-cat {cls}'><div class='t'><span>{esc(c['title'])}</span>"
                     f"<span style='font-weight:500;font-size:.78rem'>{state}</span></div><div class='s'>{s}</div></div>")
    return "<div class='vs-cats'>" + "".join(tiles) + "</div>"


FIND_TITLE = {"concern": "Warning signs", "check": "Unverified, or needs checking", "good": "Verified information"}


def _cap(t: str) -> str:
    return t[:1].upper() + t[1:] if t else t


def findings(result, kind: str, limit: int | None = None) -> str:
    """kind: concern | check | good. Evidence rows with where each was found and how it was checked."""
    col = SEV_VAR[kind]
    rows = [e for e in sorted(result.evidence, key=lambda e: -abs(e.risk)) if severity(e) == kind]
    if not rows:
        return ""
    total, rows = len(rows), rows[:limit] if limit else rows
    items = []
    for e in rows:
        cat = CATEGORY_OF.get(e.indicator, {}).get("title", "Other")
        bits = [f"<b>{esc(cat)}</b>", f"found in {esc(where(e.source))}"]
        if e.registry_ref:
            bits.append(f"checked against the {esc(registry_ref(e.registry_ref))}")
        if e.citation_ok is True:
            bits.append("quote checked against that line")
        elif e.citation_ok is False:
            bits.append("citation failed, not counted")
        pts = f"{e.risk:+d}" if e.risk else ("✓" if kind == "good" else "")
        items.append(f"<div class='vs-item'><div class='pts' style='color:{col}'>{pts}</div>"
                     f"<div><div class='e'>{esc(_cap(e.explanation))}</div><div class='w'>{' · '.join(bits)}</div></div></div>")
    return (f"<div class='vs-find'><h4><span class='vs-dot' style='background:{col}'></span>{FIND_TITLE[kind]} "
            f"<span class='n'>{total}</span></h4>{''.join(items)}"
            + (f"<div class='vs-item'><div></div><div class='w'>and {total - len(rows)} more in the evidence table below</div></div>"
               if total > len(rows) else "") + "</div>")


AGENT_NAMES = {"extractor": "Claim Extractor", "verifier": "Organisation Verifier", "fees": "Fee & Terms Analyst",
               "reviewer": "Evidence Reviewer"}


def steps(result) -> str:
    """The agent steps that actually ran, read from the pipeline trace."""
    items = []
    for line in result.trace:
        m = re.match(r"\[(\w+)\]\s*(.*)", line)
        agent, text = (m.group(1), m.group(2)) if m else ("", line)
        text = re.sub(r"\bLLM\b", "AI", text)
        text = re.sub(r"\s*\((?:t\d+(?:,\s*)?)+\)", "", text)
        sent_back = "send back" in text or "sent back" in text
        badge = "<span class='vs-sentback'>Sent back</span> " if sent_back else ""
        items.append(f"<li{' class=sb' if sent_back else ''}><span class='a'>{esc(AGENT_NAMES.get(agent, agent.title()))}</span>"
                     f"<span class='d'>{badge}{esc(text)}</span></li>")
    return "<ol class='vs-steps'>" + "".join(items) + "</ol>"


def empty_state(ai_live: bool = True) -> str:
    tail = ("" if ai_live else " The AI model is offline on this server right now, so for a new message the "
            "deterministic tool checks decide the AI steps, and the result says so.")
    return ("<div class='oc-empty'>Press <b>Investigate</b> to open this file. Four agents read the message, compare it with "
            "the organisation's official record, check the fees and terms, and a reviewer agent checks their work. Every "
            f"finding is marked on the message and cited.{tail}</div>")


# --------------------------------------------------------------------------- printable report
REPORT_EXTRA = """
<style>
body { margin: 0; background: #F4F4F2; color: var(--vs-text); font: 15px/1.55 var(--vs-body); }
main { max-width: 780px; margin: 0 auto; padding: 40px 28px 60px; background: #fff; }
h1 { font: 600 1.6rem/1.1 var(--vs-display); letter-spacing: -.02em; margin: .9rem 0 .3rem; }
h2 { font: 600 1.05rem/1.2 var(--vs-display); margin: 2rem 0 .6rem; }
.intro { color: var(--vs-muted); margin: 0 0 1.6rem; }
.rlogo svg { height: 30px; width: auto; display: block; }
ul { padding-left: 1.2rem; margin: .3rem 0; } li { margin: .25rem 0; }
.foot { margin-top: 2.4rem; font-size: .8rem; color: var(--vs-muted); border-top: 1px solid var(--vs-border); padding-top: .8rem; }
.vs-assess::before, .vs-assess::after { display: none; }
@media print { body { background: #fff; } main { padding: 0; } h2, .vs-item, .oc-line { break-inside: avoid; } }
</style>
"""


def report(case, result, checked_on: str) -> str:
    """A self-contained page to print or forward to a parent or teacher (light palette)."""
    v = result.verdict
    logo = LOGO_SVG.replace(T["text"], "#15171A")
    lis = lambda xs: "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in xs) + "</ul>"  # noqa: E731
    page_css = CSS.replace(GLOBAL_CSS, "").replace("<style>", "<style>" + PRINT_VARS, 1)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Veriscope report: {esc(case.subject or case.sender.name)}</title>
<link href="{FONTS}" rel="stylesheet">
{page_css}{REPORT_EXTRA}</head><body><main>
<div class="rlogo">{logo}</div>
<h1>Investigation report</h1>
<p class="intro">A student asked Veriscope to investigate this offer on {esc(checked_on)}. Please look at it together before anyone pays, replies or shares documents.</p>
{stamp(v)}
<h2>Why</h2>{lis(v.reasons)}
<h2>What to do next</h2>{lis(v.next_steps)}
<h2>Findings by category</h2>{categories(result)}
<h2>The message, with each finding marked</h2>
{letter(case, result.evidence)}
<h2>Evidence</h2>
{findings(result, "concern")}{findings(result, "check")}{findings(result, "good")}
<p class="foot">Veriscope reports warning signs, not accusations, and can be wrong. Links in the message were not opened.
Check the organisation's official website yourself: type the address, don't click it.</p>
</main></body></html>"""
