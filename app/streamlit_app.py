"""Veriscope: investigates opportunities offered to students and shows the evidence behind every verdict.

Run:  streamlit run app/streamlit_app.py
Cached mode (default) replays saved AI answers and needs no internet or API key.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

import common  # noqa: E402

common.bootstrap("Veriscope")
V = "views/"
pages = {
    "home": st.Page(V + "home.py", title="Home", default=True),
    "check": st.Page(V + "check.py", title="Check an opportunity", url_path="check"),
    "method": st.Page(V + "method.py", title="Behind the verdict", url_path="behind-the-verdict"),
    "results": st.Page(V + "results.py", title="Does it work?", url_path="results"),
    "review": st.Page(V + "review.py", title="Human review", url_path="review"),
    "about": st.Page(V + "about.py", title="About", url_path="about"),
}
common.PAGES.update(pages)
st.logo(common.LOGO, icon_image=common.LOGO, size="large")
st.navigation(list(pages.values()), position="top").run()
