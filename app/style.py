"""Visual layer for the OppCheck app.

Concept: the examined letter. The offer is shown as a sheet of paper; lines the agents cited are
marked in the margin the way an examiner marks a document, and the verdict is a stamp beside it.
Everything else stays quiet so those two things carry the page.
"""

from __future__ import annotations

import html
import re
from collections import defaultdict

from oppcheck.agents.reviewer import PLAIN

INK = "#1B2236"
MUTED = "#5B6478"
RULE = "#D5DBE3"
VERDICT = {"Proceed": "#1F6F4A", "Verify Further": "#9A5B00", "Avoid": "#B3261E"}
VERDICT_LINE = {
    "Proceed": "Safe to apply through the official channel.",
    "Verify Further": "Not proven safe. Check it with a teacher or parent before you act.",
    "Avoid": "Do not pay, reply or share documents.",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap');

.block-container {{ padding-top: 2.2rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ letter-spacing: -0.01em; color: {INK}; }}

/* Wordmark in the sidebar */
.oc-mark {{ font-weight: 700; font-size: 1.45rem; color: {INK}; letter-spacing: -0.02em; margin: 0; }}
.oc-mark span {{ display: inline-block; width: .62em; height: .62em; border: 2px solid {INK};
  border-radius: 50%; margin-right: .38em; position: relative; top: .02em; }}
.oc-tag {{ color: {MUTED}; font-size: .88rem; line-height: 1.45; margin: .3rem 0 1rem; }}

/* The letter */
.oc-head {{ font-size: .9rem; color: {MUTED}; line-height: 1.55; margin-bottom: .75rem; }}
.oc-head b {{ color: {INK}; font-weight: 600; }}
.oc-head code {{ font-size: .82rem; background: none; color: {INK}; padding: 0; }}
.oc-paper {{ background: #fff; border: 1px solid {RULE}; border-radius: 3px;
  box-shadow: 0 1px 0 {RULE}, 0 12px 28px -18px rgba(27,34,54,.35);
  padding: 1.4rem 1.2rem 1.4rem 0; font-family: 'Source Serif 4', Georgia, serif;
  font-size: 1.02rem; line-height: 1.62; color: {INK}; }}
.oc-subject {{ font-weight: 600; font-size: 1.08rem; line-height: 1.4; padding: 0 1rem .8rem 3.4rem; border-bottom: 1px solid {RULE}; margin-bottom: .7rem; }}
.oc-line {{ margin-bottom: .28rem; display: grid; grid-template-columns: 2.4rem 1fr; column-gap: 1rem; position: relative; }}
.oc-no {{ text-align: right; font: 500 .72rem/1 'Public Sans', sans-serif; padding-top: .55em; color: #A3AABA; user-select: none; }}
.oc-txt {{ white-space: pre-wrap; overflow-wrap: anywhere; padding-right: .2rem; }}
.oc-line.flag::before {{ content: ""; position: absolute; left: 2.75rem; top: .2em; bottom: .2em;
  width: 3px; border-radius: 2px; background: currentColor; }}
.oc-line.flag .oc-txt {{ padding-left: .1rem; }}
.oc-note {{ grid-column: 2; font: 500 .8rem/1.45 'Public Sans', sans-serif; color: {MUTED};
  margin: .2rem 0 .6rem; padding-left: .1rem; }}
.oc-note div + div {{ margin-top: .15rem; }}
.oc-links {{ font-size: .82rem; color: {MUTED}; margin-top: .6rem; }}

/* The stamp */
.oc-stamp {{ display: inline-block; border: 3px double currentColor; border-radius: 6px;
  padding: .55rem 1.1rem .6rem; transform: rotate(-1.6deg); margin: .2rem 0 .9rem; }}
.oc-stamp-label {{ font-size: 2.1rem; font-weight: 700; letter-spacing: -0.02em; line-height: 1.1; }}
.oc-stamp-sub {{ font-size: .9rem; font-weight: 500; color: {INK}; margin-top: .15rem; }}
.oc-meter {{ position: relative; height: 6px; border-radius: 3px; margin: .2rem 0 .35rem;
  background: linear-gradient(90deg, {VERDICT['Proceed']} 0 30%, {VERDICT['Verify Further']} 30% 65%, {VERDICT['Avoid']} 65% 100%);
  opacity: .9; }}
.oc-meter i {{ position: absolute; top: -5px; width: 3px; height: 16px; background: {INK}; border-radius: 2px; }}
.oc-scale {{ display: grid; grid-template-columns: 30% 35% 35%; font-size: .75rem; color: {MUTED}; margin-bottom: 1.1rem; }}
.oc-scale span:nth-child(2) {{ text-align: center; }} .oc-scale span:last-child {{ text-align: right; }}
.oc-facts {{ font-size: .9rem; color: {MUTED}; margin-bottom: 1rem; }}
.oc-facts b {{ color: {INK}; }}
.oc-empty {{ border: 1px dashed {RULE}; border-radius: 4px; padding: 2.2rem 1.6rem; color: {MUTED};
  font-size: .95rem; line-height: 1.6; }}
.oc-empty b {{ color: {INK}; }}

.oc-safety {{ font-size: .8rem; line-height: 1.5; color: {MUTED}; border-top: 1px solid {RULE}; padding-top: .9rem; margin-top: .6rem; }}
.oc-safety b {{ color: {INK}; }}
@media (max-width: 640px) {{
  .oc-stamp-label {{ font-size: 1.6rem; }}
  .oc-paper {{ font-size: .96rem; padding-right: .8rem; }}
  .oc-subject {{ padding-left: 1.2rem; }}
  .oc-line {{ grid-template-columns: 1.6rem 1fr; column-gap: .75rem; }}
  .oc-line.flag::before {{ left: 1.95rem; }}
  .st-key-inv-done [data-testid="stHorizontalBlock"] > div:nth-child(2) {{ order: -1; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; }} }}
</style>
"""


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def wordmark() -> str:
    return ("<div class='oc-mark'><span></span>OppCheck</div>"
            "<div class='oc-tag'>Checks internship, scholarship, competition and course offers "
            "sent to school students, and shows where the warning signs are.</div>")


def safety_note() -> str:
    return ("<div class='oc-safety'><b>Sandbox demo.</b> Every organisation, offer and person here is fictional, "
            "and links are never opened. Don't upload real personal documents. OppCheck reports warning signs, "
            "not accusations: before you pay or share anything, check with a parent or teacher.</div>")


def _line_marks(evidence) -> dict[int, list]:
    marks = defaultdict(list)
    for e in evidence:
        m = re.fullmatch(r"message L(\d+)", e.source or "")
        if m and e.risk != 0:
            marks[int(m.group(1))].append(e)
    return marks


def _note(e) -> str:
    text = PLAIN.get(e.indicator) or e.explanation or e.indicator.replace("_", " ")
    return text[0].upper() + text[1:]


def letter(case, evidence=None) -> str:
    """The offer as a sheet of paper, with cited lines marked in the margin."""
    marks = _line_marks(evidence or [])
    sender = f"<b>{esc(case.sender.name)}</b> <code>{esc(case.sender.address)}</code>"
    head = (f"<div class='oc-head'>{esc(case.channel.title())} from {sender}<br>"
            f"Received {esc(str(case.received))}</div>")
    rows = []
    if case.subject:
        rows.append(f"<div class='oc-subject'>{esc(case.subject)}</div>")
    for i, line in enumerate(case.message.splitlines(), start=1):
        es = marks.get(i, [])
        worst = max(es, key=lambda e: e.risk, default=None)
        if worst is None:
            rows.append(f"<div class='oc-line'><div class='oc-no'>{i}</div><div class='oc-txt'>{esc(line) or '&nbsp;'}</div></div>")
            continue
        colour = VERDICT["Avoid"] if worst.risk >= 30 else VERDICT["Verify Further"] if worst.risk > 0 else VERDICT["Proceed"]
        seen, notes = set(), []
        for e in sorted(es, key=lambda e: -e.risk):
            n = _note(e)
            if n not in seen:
                seen.add(n)
                notes.append(esc(n))
        rows.append(f"<div class='oc-line flag' style='color:{colour}'><div class='oc-no'>{i}</div>"
                    f"<div class='oc-txt' style='color:{INK}'>{esc(line) or '&nbsp;'}</div>"
                    f"<div class='oc-note'>{''.join(f'<div>{n}</div>' for n in notes[:2])}</div></div>")
    links = ""
    if case.links or case.logos:
        bits = []
        if case.links:
            bits.append("Links (not opened): " + esc(", ".join(case.links)))
        if case.logos:
            bits.append("Logos shown: " + esc(", ".join(case.logos)))
        links = f"<div class='oc-links'>{'<br>'.join(bits)}</div>"
    key = ""
    if marks:
        dot = "<i style='display:inline-block;width:3px;height:.9em;border-radius:2px;background:{};margin:0 .35rem -.1rem 0'></i>"
        key = (f"<div class='oc-links'>{dot.format(VERDICT['Avoid'])}serious warning sign "
               f"&nbsp; {dot.format(VERDICT['Verify Further'])}needs checking "
               f"&nbsp; {dot.format(VERDICT['Proceed'])}matches the official record</div>")
    return head + f"<div class='oc-paper'>{''.join(rows)}</div>" + key + links


def stamp(v) -> str:
    col = VERDICT[v.label]
    pos = max(0, min(100, v.risk_score))
    review = " A person should review this one." if v.human_review else ""
    return (f"<div class='oc-stamp' style='color:{col}'><div class='oc-stamp-label'>{esc(v.label)}</div>"
            f"<div class='oc-stamp-sub'>{esc(VERDICT_LINE[v.label])}</div></div>"
            f"<div class='oc-meter' role='img' aria-label='Risk score {pos} out of 100'><i style='left:calc({pos}% - 1px)'></i></div>"
            f"<div class='oc-scale'><span>Proceed</span><span>Verify further</span><span>Avoid</span></div>"
            f"<div class='oc-facts'>Risk score <b>{pos}</b> of 100 · confidence <b>{v.confidence:.0%}</b>{review}</div>")


def empty_state() -> str:
    return ("<div class='oc-empty'>Press <b>Investigate</b> to check this offer. Four agents read it, "
            "compare it with the organisation's official pages, check the fees and terms, and then "
            "a reviewer agent checks their work. Every warning sign is marked on the message itself.</div>")


REPORT_EXTRA = f"""
<style>
body {{ margin: 0; background: #F3F5F8; color: {INK}; font: 15px/1.55 'Public Sans', -apple-system, 'Segoe UI', Arial, sans-serif; }}
main {{ max-width: 760px; margin: 0 auto; padding: 40px 28px 60px; }}
h1 {{ font-size: 1.5rem; margin: 0 0 .2rem; }}
h2 {{ font-size: 1.05rem; margin: 2rem 0 .6rem; }}
.intro {{ color: {MUTED}; margin: 0 0 1.6rem; }}
ul {{ padding-left: 1.2rem; margin: .3rem 0; }} li {{ margin: .25rem 0; }}
table {{ width: 100%; border-collapse: collapse; font-size: .85rem; }}
th, td {{ text-align: left; vertical-align: top; padding: .45rem .5rem; border-bottom: 1px solid {RULE}; }}
th {{ font-weight: 600; color: {MUTED}; }}
td.pts {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
.foot {{ margin-top: 2.4rem; font-size: .8rem; color: {MUTED}; border-top: 1px solid {RULE}; padding-top: .8rem; }}
@media print {{ body {{ background: #fff; }} main {{ padding: 0; }} .oc-paper {{ box-shadow: none; }}
  h2, table, .oc-line {{ break-inside: avoid; }} }}
</style>
"""


def where(source: str) -> str:
    """Plain wording for an evidence source: 'message L4' -> 'line 4'."""
    m = re.fullmatch(r"message L(\d+)", source or "")
    if m:
        return f"line {m.group(1)}"
    return {"meta": "sender, links and logos", "message": "whole message", "registry": "official record"}.get(
        source, re.sub(r"^documents/", "attachment ", source or ""))


def report(case, result, checked_on: str) -> str:
    """A self-contained page to print or forward to a parent or teacher."""
    v = result.verdict
    rows = "".join(
        f"<tr><td class='pts'>{e.risk:+d}</td><td>{esc(e.explanation)}</td><td>{esc(where(e.source))}</td></tr>"
        for e in sorted(result.evidence, key=lambda e: -abs(e.risk)) if e.risk != 0)
    lis = lambda xs: "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in xs) + "</ul>"
    css = CSS.replace(".block-container", ".unused")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>OppCheck report: {esc(case.subject or case.sender.name)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
{css}{REPORT_EXTRA}</head><body><main>
<h1>OppCheck report</h1>
<p class="intro">A student asked OppCheck to check this offer on {esc(checked_on)}. Please look at it together before anyone pays, replies or shares documents.</p>
{stamp(v)}
<h2>Why</h2>{lis(v.reasons)}
<h2>What to do next</h2>{lis(v.next_steps)}
<h2>The message, with the warning signs marked</h2>
{letter(case, result.evidence)}
<h2>Evidence</h2>
<table><thead><tr><th>Points</th><th>Finding</th><th>Where</th></tr></thead><tbody>{rows or "<tr><td colspan=3>No risk indicators found.</td></tr>"}</tbody></table>
<p class="foot">OppCheck reports warning signs, not accusations, and can be wrong. Risk score {v.risk_score} of 100, confidence {v.confidence:.0%}.
Links in the message were not opened. Check the organisation's official website yourself (type the address, don't click it).</p>
</main></body></html>"""
