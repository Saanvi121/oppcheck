"""One intake form for everything a student has: the message, who sent it, links, logos, screenshots and documents.
Used on the home page and on Check an opportunity, so both build the case the same way (demo.build_case)."""

from __future__ import annotations

import hashlib

import streamlit as st

from oppcheck import demo
from oppcheck.tools.registry import load_registry

CHANNELS = ["whatsapp", "email", "instagram", "telegram", "sms", "linkedin", "website", "other"]
FILE_TYPES = ["png", "jpg", "jpeg", "webp", "pdf", "txt", "md", "eml", "html"]


@st.cache_data(show_spinner=False, max_entries=64)
def _read(name: str, digest: str, data: bytes):
    return demo.read_upload(name, data)


def _logo_label(logo_id: str) -> str:
    org = next((o for o in load_registry() if o.logo_id == logo_id), None)
    return f"{org.name} logo" if org else logo_id


def intake(key: str, expanded_details: bool = False):
    """Render the form. Returns (case or None, notes, error or None)."""
    a, b = st.columns([3, 2], gap="large")
    with a:
        message = st.text_area("The message", height=220, key=f"{key}_msg",
                               placeholder="Paste the offer exactly as you received it: the email, WhatsApp forward, "
                                           "Instagram caption or website text. Or leave this empty and add a screenshot.")
        files = st.file_uploader("Screenshots, posters and documents", type=FILE_TYPES, accept_multiple_files=True,
                                 key=f"{key}_files",
                                 help="Images are read with OCR inside the app. PDFs and text files are read as documents "
                                      "the agents can cite, for example an offer letter, brochure or payment page. "
                                      "Nothing is saved.")
    with b:
        channel = st.selectbox("Where you received it", ["auto"] + CHANNELS, key=f"{key}_ch",
                               format_func=lambda c: "Work it out from the sender" if c == "auto" else c)
        sender_addr = st.text_input("Sender (email, number or @handle)", key=f"{key}_from",
                                    placeholder="e.g. hr@company.in or +91 98…")
        with st.expander("More details", expanded=expanded_details):
            sender_name = st.text_input("Sender's name", key=f"{key}_name", placeholder="as shown to you")
            subject = st.text_input("Subject or title", key=f"{key}_subj")
            links = st.text_input("Links", key=f"{key}_links",
                                  placeholder="comma separated. Links in the text are found automatically. Never opened.")
            logos = st.multiselect("Logos shown", [o.logo_id for o in load_registry()], key=f"{key}_logos",
                                   format_func=_logo_label,
                                   help="Logos of organisations in the sandbox registry that appear in the message or poster.")
    uploads = []
    for f in files or []:
        data = f.getvalue()
        uploads.append((f.name, data))
    # read each file once (cached by content), then build the case from everything supplied
    reader = lambda name, data: _read(name, hashlib.sha256(data).hexdigest(), data)  # noqa: E731
    return demo.build_case(channel, sender_name, sender_addr, subject, message, links, logos, uploads, reader=reader)
