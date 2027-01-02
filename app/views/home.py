"""Veriscope landing page: interactive claim investigation, the real checker, method, sample report."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import streamlit as st  # noqa: E402

import components  # noqa: E402
import style  # noqa: E402
from oppcheck import demo  # noqa: E402
from oppcheck.agents.graph import investigate  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from oppcheck.schema import load_case  # noqa: E402
from theme import kicker  # noqa: E402

common.bootstrap("See beyond the promise")

# ------------------------------------------------------------------ 00 hero: an investigation you run yourself
components.hero()

# ------------------------------------------------------------------ 01 the real checker
st.markdown("<div id='vs-check' class='vs-section'></div>" + kicker("01", "Check a message you received")
            + "<h2 class='vs-h2'>Paste it in. See what holds up.</h2>"
            "<p class='vs-lede'>An email, a WhatsApp forward, an Instagram caption: paste the text of the offer. "
            "Veriscope reads it, checks every claim it can against the official record, and shows you where each "
            "finding came from.</p>", unsafe_allow_html=True)

with st.container(key="vs-checker", border=True):
    a, b = st.columns([3, 2], gap="large")
    with a:
        message = st.text_area("The message", height=210, key="home_msg",
                               placeholder="e.g. Congratulations! You are selected for the Global Research Internship. "
                                           "Pay Rs 999 registration to UPI intern.desk@ybl to confirm your seat…")
    with b:
        channel = st.selectbox("Where you received it", ["whatsapp", "email", "instagram", "telegram", "sms", "linkedin"])
        sender = st.text_input("Sender (email, number or @handle)", placeholder="optional")
        links = st.text_input("Links in the message", placeholder="optional, comma separated. Never opened.")
        go = st.button("Investigate", type="primary", width="stretch", key="home_go")
    if go:
        if not message.strip():
            st.error("Paste the text of the offer first. Without a message there is nothing to investigate.")
        else:
            first = message.strip().splitlines()[0][:80]
            common.start_check(demo.custom_case(channel, "Sender", sender or "unknown", first, message.strip(), links, []))
            st.success("Message ready. Open **Check an opportunity** to see the investigation.")

    st.caption("Sandbox demo: the registry of organisations is fictional, so real organisations show as unverified. "
               "Don't paste real personal details. Posters and screenshots can be checked on the Check an opportunity page.")

st.markdown("<p style='margin:1.2rem 0 .5rem;color:var(--vs-muted);font-size:.9rem'>Or open a sample from the brief scenario:</p>",
            unsafe_allow_html=True)
inbox = demo.brief_inbox()
samples = [(0, "Genuine programme with a small fee"), (3, "Olympiad seat on WhatsApp"), (2, "Internship with a copied logo")]
cols = st.columns(len(samples))
for col, (i, label) in zip(cols, samples):
    if col.button(label, key=f"sample{i}", width="stretch"):
        common.start_check(inbox[i][2])

# ------------------------------------------------------------------ 02 how it works
STAGES = [
    ("Investigate", "Claim Extractor",
     "Every claim in the message is pulled out with the exact line it came from: who it says it's from, the fee and who "
     "gets paid, deadlines, promises, requests for documents.",
     '<path d="M8 10h60M8 22h44M8 34h52M8 46h30" stroke="currentColor" stroke-width="1.5"/>'
     '<rect x="4" y="17" width="54" height="11" fill="none" stroke="var(--vs-lime)" stroke-width="1.5"/>'
     '<path d="M58 22h20" stroke="var(--vs-lime)" stroke-width="1.2"/><circle cx="82" cy="22" r="4" fill="none" stroke="var(--vs-lime)" stroke-width="1.2"/>'),
    ("Verify", "Organisation Verifier · Fee & Terms Analyst",
     "Each claim is checked: the sender and links letter by letter against the official record, the fee against the "
     "published fee, the payee, the terms. AI findings only count if the line they cite really says so.",
     '<rect x="6" y="8" width="34" height="42" fill="none" stroke="currentColor" stroke-width="1.5"/>'
     '<rect x="52" y="8" width="34" height="42" fill="none" stroke="currentColor" stroke-width="1.5"/>'
     '<path d="M12 20h22M12 30h16M58 20h22M58 30h16" stroke="currentColor" stroke-width="1.2" opacity=".6"/>'
     '<path d="M34 30h24" stroke="var(--vs-lime)" stroke-width="1.5" stroke-dasharray="3 3"/>'
     '<path d="M40 40l3 3 6-7" fill="none" stroke="var(--vs-green)" stroke-width="1.8"/>'),
    ("Understand", "Evidence Reviewer",
     "A reviewer agent rejects findings it can't confirm, sends work back when needed, applies the safety rules and "
     "gives a verdict you can trace: every point, every source, every rule.",
     '<path d="M6 46h80" stroke="currentColor" stroke-width="1.5"/>'
     '<rect x="6" y="40" width="26" height="6" fill="var(--vs-green)" opacity=".8"/><rect x="34" y="40" width="26" height="6" fill="var(--vs-faint)"/>'
     '<rect x="62" y="40" width="24" height="6" fill="var(--vs-orange)" opacity=".8"/>'
     '<path d="M70 10v28" stroke="var(--vs-lime)" stroke-width="2"/><path d="M10 14h40M10 24h30" stroke="currentColor" stroke-width="1.2" opacity=".6"/>'),
]
stages_html = "".join(f"""
<div style="border-top:1px solid var(--vs-border);padding-top:1.2rem">
  <svg viewBox="0 0 92 56" width="120" height="74" aria-hidden="true" style="color:var(--vs-muted);margin-bottom:1rem">{svg}</svg>
  <div style="font:600 .8rem/1 var(--vs-display);color:var(--vs-lime);margin-bottom:.5rem">0{i} &nbsp;{name}</div>
  <div style="font:500 .78rem/1.3 var(--vs-display);color:var(--vs-faint);margin-bottom:.7rem">{agent}</div>
  <p style="color:var(--vs-muted);font-size:.95rem;margin:0">{text}</p>
</div>""" for i, (name, agent, text, svg) in enumerate(STAGES, 1))
st.markdown("<div id='vs-how' class='vs-section'></div>" + kicker("02", "How Veriscope works")
            + "<h2 class='vs-h2'>Investigate. Verify. Understand.</h2>"
            "<p class='vs-lede'>Four AI agents with deterministic tools, handing structured findings to each other. "
            "The tools do the checking; the AI reads, compares and explains, and has to cite its source.</p>"
            f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:2rem'>{stages_html}</div>",
            unsafe_allow_html=True)

# ------------------------------------------------------------------ 03 behind the verdict
st.markdown("<div class='vs-section'></div>" + kicker("03", "Behind the verdict")
            + "<h2 class='vs-h2'>Nine investigative files. Nothing hidden.</h2>"
            "<p class='vs-lede'>These are the checks Veriscope actually runs, with the points each finding adds or removes. "
            "Open a file to see what is examined and what counts as a warning sign.</p>", unsafe_allow_html=True)
components.accordion(key="vs-acc-home", open_first=True)
if st.button("How findings become a verdict", key="to_method"):
    common.go("method")

# ------------------------------------------------------------------ 04 sample report (real output on a fictional case)


@st.cache_resource(show_spinner=False)
def sample():
    c = load_case("C011")
    return c, investigate(c, load_config(), demo.make_llm(False))


sc, sr = sample()
st.markdown("<div class='vs-section'></div>" + kicker("04", "Sample investigation")
            + "<h2 class='vs-h2'>What you get back.</h2>"
            "<p class='vs-lede'>A real Veriscope report, produced by the system on a fictional sandbox message "
            "(case C011): an internship offer that borrows a company's logo.</p>", unsafe_allow_html=True)
st.markdown(style.file_header(sc, sr), unsafe_allow_html=True)
l, r = st.columns([5, 6], gap="large")
with l:
    st.markdown(style.letter(sc, sr.evidence), unsafe_allow_html=True)
with r:
    st.markdown(style.stamp(sr.verdict), unsafe_allow_html=True)
    st.markdown(style.categories(sr), unsafe_allow_html=True)
    st.markdown(style.findings(sr, "concern", limit=4), unsafe_allow_html=True)
    if st.button("Open this case in the checker", key="open_sample"):
        common.start_check(sc)

# ------------------------------------------------------------------ 05 why independent verification
WHY = [
    ("Offers arrive everywhere", "Research programmes, internships, competitions and courses reach students by email, "
     "WhatsApp and Instagram, often forwarded, often without a way to ask questions."),
    ("Real and misleading offers look alike", "Genuine programmes charge fees and set deadlines too. A checker that flags "
     "every fee rejects real opportunities, so Veriscope checks where the money goes instead."),
    ("A verdict is only useful if you can check it", "Every finding points to the line it came from and the record it was "
     "compared with, so a parent, teacher or student can see exactly why."),
]
why_html = "".join(f"<div><div style='font:600 1.1rem/1.25 var(--vs-display);margin-bottom:.6rem'>{t}</div>"
                   f"<p style='color:var(--vs-muted);margin:0;font-size:.95rem'>{d}</p></div>" for t, d in WHY)
st.markdown("<div class='vs-section'></div>" + kicker("05", "Why independent verification matters")
            + "<h2 class='vs-h2'>Evidence over promises.</h2>"
            f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:2.4rem'>{why_html}</div>",
            unsafe_allow_html=True)

# ------------------------------------------------------------------ 06 final call to action
st.markdown("<div class='vs-section vs-grid-bg' style='padding:4rem 2rem;border:1px solid var(--vs-border);border-radius:4px;"
            "background-color:var(--vs-obsidian);margin-top:5rem'>"
            "<div style='font:600 clamp(2rem,4.6vw,3.4rem)/1 var(--vs-display);letter-spacing:-.04em;max-width:16ch'>"
            "Know before you apply.</div>"
            "<p style='color:var(--vs-muted);margin:1rem 0 0;max-width:52ch'>Paste an offer, pick a poster or try one of the "
            "cases from the brief. The investigation takes a few seconds.</p></div>", unsafe_allow_html=True)
if st.button("Check an opportunity", type="primary", key="final_cta"):
    common.go("check")

common.footer()
