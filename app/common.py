"""Shared set-up for every Veriscope page: paths, page config, global styles, navigation and running a check."""

from __future__ import annotations

import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = APP.parent
for p in (str(ROOT), str(APP)):
    if p not in sys.path:
        sys.path.insert(0, p)

import streamlit as st  # noqa: E402

import style  # noqa: E402

PAGES: dict = {}          # filled by streamlit_app.py: name -> st.Page
ICON = str(APP / "assets" / "icon.svg")
LOGO = str(APP / "assets" / "logo.svg")


def bootstrap(title: str) -> None:
    st.set_page_config(page_title=f"{title} · Veriscope", page_icon=ICON, layout="wide")
    st.markdown(style.CSS, unsafe_allow_html=True)


def go(name: str) -> None:
    """Switch to another page (no-op when a page runs on its own, as in tests)."""
    if name in PAGES:
        st.switch_page(PAGES[name])


def start_check(case) -> None:
    """Hand a case to the checker page and run it there straight away."""
    st.session_state["pending_case"] = case
    st.session_state["autorun"] = True
    st.session_state["select_pending"] = True
    go("check")


def footer() -> None:
    st.markdown(f"""
<div style="margin-top:5rem;padding:2rem 0 1rem;border-top:1px solid var(--vs-border);display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2rem;align-items:end">
  <div><div class="vs-foot-logo" style="height:28px;margin-bottom:.8rem">{open(LOGO, encoding='utf-8').read()}</div>
  <div style="color:var(--vs-muted);font-size:.84rem;max-width:62ch;line-height:1.55">See beyond the promise. Built for the
  National AI Olympiad 2026, Stage 2 (Project 2: fake internship and opportunity detector). Sandbox only: every organisation
  here is fictional, links are never opened, and nothing is sent to anyone. AI assistance was used to build it and is disclosed
  in the repository.</div></div>
  <div style="font-size:.84rem"><a href="https://github.com/Saanvi121/oppcheck" target="_blank" rel="noopener">Source code and evaluation</a></div>
</div>""", unsafe_allow_html=True)
