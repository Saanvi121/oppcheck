"""Behind the verdict: the real evaluation categories and how findings become an assessment."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import streamlit as st  # noqa: E402

import components  # noqa: E402
from content import NOT_CHECKED  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from theme import kicker  # noqa: E402

common.bootstrap("Behind the verdict")
cfg = load_config()
P, A = cfg["scoring"]["proceed_below"], cfg["scoring"]["avoid_above"]
HR = cfg["pipeline"]["human_review_confidence"]

st.markdown(kicker("Method", "Behind the verdict")
            + "<h1 style='font-size:clamp(2.2rem,5vw,3.6rem);line-height:1;letter-spacing:-.045em;max-width:18ch;margin:0 0 1rem'>"
            "A verdict you can take apart.</h1>"
            "<p class='vs-lede'>Veriscope doesn't just say Proceed, Verify Further or Avoid. Each finding has a source, a number "
            "of points and a category, and the rules that turn them into a verdict are written down here. These are the checks "
            "the system really runs.</p>", unsafe_allow_html=True)

st.markdown("<div class='vs-section' style='margin-top:2.5rem'></div>" + kicker("01", "The investigative files"),
            unsafe_allow_html=True)
components.accordion(key="vs-acc-method", open_first=True)


def block(title: str, body: str) -> str:
    return (f"<div style='border-top:1px solid var(--vs-border);padding:1.3rem 0'>"
            f"<div style='font:600 1.1rem/1.25 var(--vs-display);margin-bottom:.6rem'>{title}</div>"
            f"<div style='color:var(--vs-muted);line-height:1.65;font-size:.96rem'>{body}</div></div>")


st.markdown("<div class='vs-section'></div>" + kicker("02", "How findings become a verdict")
            + "<h2 class='vs-h2'>Points, thresholds, and rules that override them.</h2>", unsafe_allow_html=True)

st.markdown(f"""
<div class='vs-frame' style='margin:.6rem 0 2rem'>
  <div style='font:500 .78rem/1 var(--vs-display);color:var(--vs-faint);margin-bottom:1rem'>The risk score</div>
  <div style='font:600 clamp(1.1rem,2.4vw,1.6rem)/1.4 var(--vs-display);letter-spacing:-.02em'>
    risk = 25 <span style='color:var(--vs-muted)'>+</span> the points of every finding
    <span style='color:var(--vs-muted)'>, kept between 0 and 100</span></div>
  <div style='display:grid;grid-template-columns:{P}fr {A - P}fr {100 - A}fr;gap:3px;margin:1.4rem 0 .5rem;height:8px'>
    <span style='background:var(--vs-green);border-radius:2px'></span><span style='background:var(--vs-faint);border-radius:2px'></span>
    <span style='background:var(--vs-orange);border-radius:2px'></span></div>
  <div style='display:grid;grid-template-columns:{P}fr {A - P}fr {100 - A}fr;font-size:.82rem;color:var(--vs-muted)'>
    <span>Proceed: under {P}</span><span style='text-align:center'>Verify Further: {P}–{A}</span><span style='text-align:right'>Avoid: over {A}</span></div>
</div>""", unsafe_allow_html=True)

a, b = st.columns(2, gap="large")
with a:
    st.markdown(
        block("Every offer starts at 25",
              "A message from someone you can't yet identify is slightly uncertain. Evidence then moves the score: an official "
              "sender (−20) and official link (−10) bring a genuine offer to 0, and one unverifiable element (+10 to +15) "
              "already reaches Verify Further. Each finding counts once: if a tool already scored a fee or a sender, an AI "
              "finding about the same fact adds nothing.")
        + block("Five hard rules override the score",
                "<b style='color:var(--vs-text)'>Always Avoid</b> when money is asked for a personal account (UPI ID, QR code, "
                "bank account); when a sender or link imitates a real organisation; when ID or bank details are requested "
                "by reply, chat or form.<br><br><b style='color:var(--vs-text)'>Not Avoid</b> for a message from a verified "
                "organisation's own address on fees or tone alone: that needs a direct contradiction of its official record "
                "or one of the rules above. And never Avoid without at least one concrete red flag, however many soft "
                "concerns add up.")
        + block("Small organisations are protected on purpose",
                "Being unknown, informal or new is a reason to check, not proof of fraud. Without a concrete red flag "
                "(a personal payment, an imitation address, a copied logo, a guarantee, a checked contradiction and the "
                "others listed in the files above), the worst an offer can get is Verify Further. We tested this with the "
                "same offers rewritten in formal English, informal English and Hinglish, and the verdicts didn't change."),
        unsafe_allow_html=True)
with b:
    st.markdown(
        block("Missing information",
              "If the organisation isn't in the official record, nothing can be confirmed: that adds +15 and the report says "
              "so, rather than guessing. Links are never opened and the web is never searched, so anything that would need "
              "outside evidence stays unverified.")
        + block("AI findings must cite their source",
                "The AI agents compare claims with the record and judge terms, but a finding only counts if the line it cites "
                "really contains what it quotes. The Evidence Reviewer checks every citation, rejects the ones that don't "
                "hold and sends the agent back to re-check, at most twice. AI findings are capped at +40 and −15 in total.")
        + block("How uncertainty is shown",
                f"Confidence is worked out from how far the score sits from the nearest threshold (0.5 on the line, 1.0 at "
                f"30 points away), and at least 0.9 when a hard rule decides. It is not a probability that the offer is fake "
                f"or genuine. A person is asked to review when confidence is below {HR:.0%}, when a verified organisation's "
                f"message would be Avoid, when supplied sources disagree, or when text tries to manipulate the checker.")
        + block("What to take from a result",
                "Proceed means the claims Veriscope could check matched the official record and nothing concrete was wrong. "
                "It doesn't promise the programme is good for you: the separate Fit Check looks at deadlines, cost and travel. "
                "Avoid means at least one concrete warning sign was found. Verify Further means it couldn't decide, and tells "
                "you what to check."),
        unsafe_allow_html=True)

st.markdown("<div class='vs-section'></div>" + kicker("03", "What Veriscope does not check")
            + "<h2 class='vs-h2'>Its limits, stated plainly.</h2>"
            + "".join(f"<div style='border-top:1px solid var(--vs-border);padding:.8rem 0;color:var(--vs-muted)'>{x}</div>"
                      for x in NOT_CHECKED), unsafe_allow_html=True)
if st.button("See how well it works", key="to_results"):
    common.go("results")
common.footer()
