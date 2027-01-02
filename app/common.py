"""Shared set-up for every Veriscope page: paths, page config, global styles, navigation and running a check."""

from __future__ import annotations

import os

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


KEY_NAMES = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_KEY", "API_KEY", "gemini_api_key", "google_api_key")


def load_secrets() -> None:
    """Copy the Gemini key (and optional settings) from Streamlit secrets into the environment the pipeline reads.
    Accepts the usual names, and a [gemini] section with api_key, so a key pasted under a slightly different name works."""
    import os
    try:
        sec = st.secrets
        flat = {k: sec[k] for k in sec.keys()}
    except Exception:          # no secrets file (local runs use .env)
        return
    for section in ("gemini", "google", "GEMINI"):
        if isinstance(flat.get(section), dict) or hasattr(flat.get(section), "keys"):
            for k in ("api_key", "API_KEY", "key"):
                if k in flat[section]:
                    flat.setdefault("GEMINI_API_KEY", flat[section][k])
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        for name in KEY_NAMES:
            v = flat.get(name)
            if isinstance(v, str) and v.strip().strip('"').strip("'"):
                os.environ["GEMINI_API_KEY"] = v.strip().strip('"').strip("'")
                break
    for name in ("DEMO_PASSCODE", "VERISCOPE_DAILY_AI_CALLS"):
        if name in flat and not os.environ.get(name):
            os.environ[name] = str(flat[name])


def bootstrap(title: str) -> None:
    os.environ.setdefault("OPPCHECK_RUNTIME_CACHE", "logs/runtime_cache")   # audit Q8
    load_secrets()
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
