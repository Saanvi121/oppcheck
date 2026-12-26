"""OppCheck demo app.

Run:  streamlit run app/streamlit_app.py
Cached mode (default) replays saved AI answers and needs no internet or API key.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oppcheck import demo  # noqa: E402
from oppcheck.agents.graph import evidence_diff, investigate  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from oppcheck.schema import load_case  # noqa: E402
from oppcheck.agents.fit import StudentContext, check_fit  # noqa: E402
from oppcheck.tools.registry import load_registry  # noqa: E402

st.set_page_config(page_title="OppCheck", page_icon="🔎", layout="wide")

COLORS = {"Proceed": "#1a7f37", "Verify Further": "#b58100", "Avoid": "#cf222e"}
ICONS = {"Proceed": "✅", "Verify Further": "🔍", "Avoid": "⛔"}

# ------------------------------------------------------------------ sidebar
st.sidebar.title("🔎 OppCheck")
st.sidebar.caption("Checks internship, scholarship, competition and course offers for school students.")
live = st.sidebar.toggle("Live AI calls", value=False,
                         help="Off: replay saved AI answers (no internet needed). On: call Gemini for new offers.")
if live:
    ok, why = demo.live_allowed(st.sidebar.text_input("Demo passcode", type="password")
                                if demo.passcode_required() else None,
                                st.session_state.get("live_calls", 0))
    if not ok:
        st.sidebar.warning(why)
        live = False
strict = st.sidebar.slider("Strictness", -10, 10, 0, step=5,
                           help="Shifts both thresholds. Positive = stricter (more offers sent to Verify Further or Avoid).")
with st.sidebar.expander("Student's situation (live constraints)"):
    import datetime as _dt
    today = st.date_input("Today's date", _dt.date(2027, 1, 15),
                          help="Sandbox date. Move it forward to test what happens after a deadline.")
    can_pay = st.radio("Fees", ["No limit set", "Can pay up to…", "Cannot pay anything"], index=0)
    max_fee = None if can_pay == "No limit set" else 0.0 if can_pay == "Cannot pay anything" else \
        float(st.number_input("Maximum fee (Rs)", min_value=0, value=500, step=100))
    can_travel = st.checkbox("Can travel to an in-person programme", value=True)
source = st.sidebar.radio("Offer to check", ["Ananya's inbox (brief scenario)", "Poster / screenshot",
                                             "Dataset case", "Red-team case", "Real fake (PIB-debunked)", "Paste your own"])
st.sidebar.divider()
st.sidebar.info("**Sandbox demo.** Don't upload real personal documents. All organisations, offers and people are fictional. Links are inactive. "
                "OppCheck reports risk indicators, not accusations. Never pay or share documents because a tool said so: "
                "check with a parent or teacher.")


def pick_case():
    if source.startswith("Ananya"):
        inbox = demo.brief_inbox()
        labels = [f"{c.channel.title()} · {c.sender.name} · {pattern}" for _, pattern, c in inbox]
        i = st.sidebar.selectbox("Message", range(len(inbox)), format_func=lambda k: labels[k])
        return inbox[i][2]
    if source == "Dataset case":
        return load_case(st.sidebar.selectbox("Case", demo.dataset_ids()))
    if source == "Poster / screenshot":
        import yaml
        pdir = Path(__file__).resolve().parent.parent / "data" / "posters"
        posters = yaml.safe_load((pdir / "posters.yaml").read_text(encoding="utf-8"))
        up = st.sidebar.file_uploader("Upload an image (read by this app only, not saved)", type=["png", "jpg", "jpeg"])
        if up is not None:
            channel = st.sidebar.selectbox("Received via", ["whatsapp", "instagram", "telegram", "email", "sms"])
            sender = st.sidebar.text_input("Sender (number, @handle or email)", "unknown")
            logos = st.sidebar.multiselect("Logos visible in the image", [o.logo_id for o in load_registry()])
            data, label = up.getvalue(), up.name
        else:
            pid = st.sidebar.selectbox("Example poster", [p["id"] for p in posters],
                                       format_func=lambda i: f"{i} · {next(p['difficulty'] for p in posters if p['id'] == i)}")
            meta = next(p for p in posters if p["id"] == pid)
            data, label = (pdir / f"{pid}.png").read_bytes(), pid
            channel, sender, logos = meta["channel"], meta["sender"], meta["logos"]
        st.session_state["poster_image"] = data
        case, ocr = demo.case_from_image(data, channel, sender, sender, logos, case_id=label)
        return case
    st.session_state.pop("poster_image", None)
    if source == "Real fake (PIB-debunked)":
        opts = demo.real_world_options()
        cid = st.sidebar.selectbox("Case", list(opts), format_func=opts.get)
        debunk, src = demo.real_world_source(cid)
        if debunk:
            st.sidebar.caption(f"Rewritten in our own words from the reported facts. {debunk}. [Fact-check coverage]({src})")
        else:
            st.sidebar.caption("Control: written to follow how genuine government schemes communicate.")
        return demo.load_real_world(cid)
    if source == "Red-team case":
        return demo.load_redteam(st.sidebar.selectbox("Case", demo.redteam_ids()))
    # Plain widgets (no form): whatever is typed is what gets investigated, with no extra button to forget.
    channel = st.sidebar.selectbox("Channel", ["email", "whatsapp", "instagram", "telegram", "sms", "linkedin"])
    sname = st.sidebar.text_input("Sender name", "Internship Team")
    saddr = st.sidebar.text_input("Sender email / phone / @handle", "hr@example.org")
    subject = st.sidebar.text_input("Subject", "")
    message = st.sidebar.text_area("Message", "Paste the offer text here.", height=160)
    links = st.sidebar.text_input("Links (comma separated)", "")
    logos = st.sidebar.multiselect("Logos shown", [o.logo_id for o in load_registry()])
    return demo.custom_case(channel, sname, saddr, subject, message, links, logos)


case = pick_case()

# ------------------------------------------------------------------ state
if "result" not in st.session_state or st.session_state.get("case_key") != (case.id, case.message):
    st.session_state.update(result=None, before=None, case_key=(case.id, case.message), active_case=case)


def run(c):
    llm = demo.make_llm(live)
    if live:
        st.session_state["live_calls"] = st.session_state.get("live_calls", 0) + 1
    cfg = load_config()
    cfg["scoring"]["proceed_below"] -= strict
    cfg["scoring"]["avoid_above"] -= strict
    r = investigate(c, cfg, llm)
    return r, (llm.misses if llm else None)


tab_inv, tab_rev, tab_res = st.tabs(["Investigate", "Human review", "Results"])

# ------------------------------------------------------------------ investigate
with tab_inv:
    left, right = st.columns([5, 6], gap="large")
    c = st.session_state.active_case
    with left:
        st.subheader("The offer")
        if st.session_state.get("poster_image") and source == "Poster / screenshot":
            st.image(st.session_state["poster_image"], width=320)
            oc = c.ocr_confidence
            st.caption(f"Text read from the image by the app's own OCR, not sent to any AI service (OCR confidence {oc:.0f}/100)"
                       + (": **unclear, a person should check it**" if oc is not None and oc < 60 else ""))
        st.markdown(f"**{c.channel.title()}** · from **{c.sender.name}** `{c.sender.address}` · received {c.received}")
        if c.subject:
            st.markdown(f"**Subject:** {c.subject}")
        st.code(c.message, language=None, wrap_lines=True)
        if c.links:
            st.caption("Links (inactive): " + ", ".join(c.links))
        if c.logos:
            st.caption("Logos shown: " + ", ".join(c.logos))
        for a in c.attachments:
            with st.expander(f"📎 {a.name}"):
                st.code(a.text, language=None, wrap_lines=True)

        if st.button("Investigate", type="primary", width="stretch"):
            with st.status("Agents at work…", expanded=True) as s:
                r, misses = run(c)
                for line in r.trace:
                    st.write(line)
                s.update(label="Investigation complete", state="complete", expanded=False)
            st.session_state.result, st.session_state.misses, st.session_state.before = r, misses, None

        with st.expander("➕ Add new evidence (live re-planning)"):
            name = st.text_input("Document name", "new_notice.txt")
            text = st.text_area("Document text", placeholder="e.g. a follow-up email that changes the deadline or the fee")
            clicked = st.button("Add and re-plan")
            if clicked and not text.strip():
                st.warning("Type or paste the new document first.")
            elif clicked:
                before = st.session_state.result or run(c)[0]
                updated = demo.with_attachment(c, name, text)
                r, misses = run(updated)
                st.session_state.update(active_case=updated, result=r, misses=misses, before=before)
                st.rerun()

    with right:
        r = st.session_state.result
        if r is None:
            st.info("Pick an offer and press **Investigate**.")
        else:
            v = r.verdict
            col = COLORS[v.label]
            st.markdown(
                f"<div style='border:2px solid {col};border-radius:12px;padding:16px 20px;margin-bottom:8px'>"
                f"<div style='font-size:1.6rem;font-weight:700;color:{col}'>{ICONS[v.label]} {v.label}</div>"
                f"<div>Risk score <b>{v.risk_score}/100</b> · confidence <b>{v.confidence:.0%}</b>"
                + (" · <b>sent to human review</b>" if v.human_review else "") + "</div></div>",
                unsafe_allow_html=True)
            st.progress(v.risk_score / 100)
            if st.session_state.get("misses"):
                st.caption(f"Cached mode: {st.session_state.misses} AI step(s) had no saved answer, so tools decided those parts.")
            st.markdown("**Why**")
            for reason in v.reasons:
                st.markdown(f"- {reason}")
            if v.hard_rules:
                st.markdown("**Safety rules applied:** " + "; ".join(v.hard_rules))
            fit = check_fit(r, StudentContext(today=today, max_fee=max_fee, can_travel=can_travel))
            if v.label != "Avoid" and fit.items:
                icon = {True: "✅", False: "❌", None: "❔"}
                st.markdown("**Fit for this student** · " + fit.summary)
                for it in fit.items:
                    st.markdown(f"- {icon[it.ok]} {it.check.title()}: {it.detail}")
            st.markdown("**What to do next**")
            for step in v.next_steps:
                st.markdown(f"- {step}")

            if st.session_state.before is not None:
                d = evidence_diff(st.session_state.before, r)
                st.markdown("#### What changed after the new evidence")
                st.markdown(f"Verdict **{d['verdict_before']} → {d['verdict_after']}**, "
                            f"risk {d['score_before']} → {d['score_after']}")
                for e in d["added"]:
                    st.markdown(f"- ➕ `{e.indicator}` ({e.risk:+d}): {e.explanation}")
                for e in d["removed"]:
                    st.markdown(f"- ➖ `{e.indicator}` ({e.risk:+d}): {e.explanation}")

            st.markdown("#### Evidence table")
            df = pd.DataFrame(demo.evidence_rows(r))
            st.dataframe(df, width="stretch", hide_index=True,
                         column_config={"Points": st.column_config.NumberColumn(format="%+d"),
                                        "Why": st.column_config.TextColumn(width="large")})
            with st.expander("Agent trace"):
                for line in r.trace:
                    st.text(line)

# ------------------------------------------------------------------ human review
with tab_rev:
    r = st.session_state.result
    if r is None:
        st.info("Run an investigation first.")
    else:
        v = r.verdict
        if v.human_review:
            st.warning("This case needs a human reviewer: " + "; ".join(v.human_review_reasons))
        else:
            st.success("No automatic escalation, but any result can be reviewed.")
        st.markdown(f"System verdict: **{v.label}** (risk {v.risk_score}, confidence {v.confidence:.0%})")
        st.markdown("#### Escalation checklist")
        done = sum(st.checkbox(item, key=f"chk{i}") for i, item in enumerate(demo.ESCALATION_CHECKLIST))
        decision = st.radio("Reviewer decision", ["Agree with OppCheck", "Change to Proceed",
                                                   "Change to Verify Further", "Change to Avoid"], horizontal=True)
        note = st.text_area("Note (no personal details)")
        if st.button("Save review"):
            demo.save_review(st.session_state.active_case.id, v.label, decision, done, note)
            st.success(f"Saved. {done} of {len(demo.ESCALATION_CHECKLIST)} checklist items done.")

# ------------------------------------------------------------------ results
with tab_res:
    st.subheader("Evaluation runs")
    st.caption("Every run is saved in logs/runs with its predictions, settings and code version. "
               "The test split was run once (v3, official). v4 was built from v3's test errors.")
    runs = pd.DataFrame(demo.run_summaries())
    if runs.empty:
        st.info("No runs yet.")
    else:
        split = st.selectbox("Split", sorted(runs["Split"].unique()), index=sorted(runs["Split"].unique()).index("test")
                             if "test" in set(runs["Split"]) else 0)
        view = runs[runs["Split"] == split].drop(columns=["Run"])
        st.dataframe(view, width="stretch", hide_index=True)
        st.bar_chart(view.set_index(view["System"] + view["Version"].map(lambda x: f" {x}" if x else ""))["Macro-F1"],
                     horizontal=True)
