"""About Veriscope: what it is, how it was built and tested, and how it handles safety and data."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import streamlit as st  # noqa: E402

from theme import kicker  # noqa: E402

common.bootstrap("About")
ROWS = [
    ("What it is", "Veriscope investigates internships, scholarships, competitions, research programmes and courses offered "
     "to school students, and recommends Proceed, Verify Further or Avoid with a confidence level and a cited evidence table. "
     "It was built for the National AI Olympiad 2026, Stage 2, Project 2: Fake Internship and Opportunity Detector."),
    ("How it works", "Four AI agents (Claim Extractor, Organisation Verifier, Fee & Terms Analyst, Evidence Reviewer) run as a "
     "state machine with structured hand-offs. Deterministic tools do the checking; the AI compares claims with the record, "
     "judges terms and explains, and every AI finding has to cite a line that the reviewer checks."),
    ("How it was tested", "40 frozen test cases run once, 24 independent red-team cases written blind, 24 reconstructions of "
     "real fakes debunked by PIB Fact Check (5 held out before any run), 6 posters read by OCR and 15 disruption scenarios. "
     "Results, including where it fell short, are on the Does it work? page and in the repository."),
    ("Sandbox and safety", "Every organisation, offer and person is fictional. Links are read as text and never opened. "
     "Veriscope never contacts organisations, moves money or submits documents. It reports risk indicators, not accusations, "
     "and sends uncertain or high-stakes cases to a person."),
    ("Your data", "By default the demo replays saved AI answers, so what you paste isn't sent to any AI service; the list of "
     "your investigations lasts only for your browser session. Live mode, behind a passcode, sends the message to Gemini and "
     "keeps its answers in a server-side cache to avoid repeat calls. Posters are read by OCR inside the app. Human review "
     "records store a case id, the decision and a note, with no personal details."),
    ("Languages", "English, informal English and Hinglish, and Hindi in Devanagari script for fees, ID requests, urgency and "
     "safety warnings."),
    ("AI assistance", "AI assistance was used to design, build and test Veriscope. It's disclosed throughout the repository, "
     "including which labels and test cases were written by an AI."),
]
st.markdown(kicker("About", "Veriscope") + "<h1 style='font-size:clamp(2.2rem,5vw,3.6rem);line-height:1;letter-spacing:-.045em;"
            "max-width:16ch;margin:0 0 2rem'>Opportunities, investigated.</h1>"
            + "".join(f"<div style='display:grid;grid-template-columns:minmax(0,220px) minmax(0,1fr);gap:2rem;border-top:1px solid "
                      f"var(--vs-border);padding:1.3rem 0'><div style='font:600 1.05rem/1.3 var(--vs-display)'>{t}</div>"
                      f"<div style='color:var(--vs-muted);line-height:1.65;max-width:68ch'>{d}</div></div>" for t, d in ROWS),
            unsafe_allow_html=True)
common.footer()
