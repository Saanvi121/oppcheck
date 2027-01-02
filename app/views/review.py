"""Human review: escalation checklist and reviewer decision for the current investigation."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import streamlit as st  # noqa: E402

import style  # noqa: E402
from oppcheck import demo  # noqa: E402
from theme import kicker  # noqa: E402

common.bootstrap("Human review")
st.markdown(kicker("Review", "A person checks the machine")
            + "<h1 style='margin:0 0 .6rem'>Human review</h1>"
            "<p class='vs-lede'>Veriscope sends a case to a person when it's unsure, when a verified organisation would be "
            "marked Avoid, when sources disagree, or when text tries to manipulate the checker. Any result can be reviewed.</p>",
            unsafe_allow_html=True)

r = st.session_state.get("result")
if r is None:
    st.markdown("<div class='oc-empty'>There's no investigation to review yet. Open <b>Check an opportunity</b>, "
                "investigate an offer, then come back here.</div>", unsafe_allow_html=True)
    if st.button("Check an opportunity", type="primary"):
        common.go("check")
else:
    v = r.verdict
    c = st.session_state.active_case
    st.markdown(style.file_header(c, r), unsafe_allow_html=True)
    a, b = st.columns([5, 6], gap="large")
    with a:
        st.markdown(style.stamp(v), unsafe_allow_html=True)
        if v.human_review:
            st.markdown("<div class='vs-review' style='margin:0 0 1rem'>Escalated automatically: "
                        + style.esc("; ".join(v.human_review_reasons)) + "</div>", unsafe_allow_html=True)
        else:
            st.caption("Not escalated automatically. Reviewing it anyway is always allowed.")
        st.markdown(style.findings(r, "concern") + style.findings(r, "check"), unsafe_allow_html=True)
    with b:
        st.markdown("#### Escalation checklist")
        done = sum(st.checkbox(item, key=f"chk{i}") for i, item in enumerate(demo.ESCALATION_CHECKLIST))
        decision = st.radio("Reviewer decision", ["Agree with Veriscope", "Change to Proceed",
                                                   "Change to Verify Further", "Change to Avoid"], horizontal=True)
        note = st.text_area("Note (no personal details)")
        saved = st.session_state.get("human_review_for") == st.session_state.get("case_key")
        if st.button("Save review", type="primary", disabled=saved):
            demo.save_review(c.id, v.label, decision, done, note)
            final = v.label if decision == "Agree with Veriscope" else decision.removeprefix("Change to ")
            st.session_state.update(human_review_for=st.session_state.get("case_key"), human_label=final,
                                    human_checklist=done)
            st.rerun()
        if saved:
            st.success(f"Review saved: a person decided **{st.session_state['human_label']}** "
                       f"({st.session_state['human_checklist']} of {len(demo.ESCALATION_CHECKLIST)} checklist items "
                       "done). The check page now shows this decision above Veriscope's.")
common.footer()
