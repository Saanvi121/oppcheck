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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style  # noqa: E402

st.set_page_config(page_title="OppCheck", page_icon="🔎", layout="wide")

st.markdown(style.CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------ sidebar
st.sidebar.markdown(style.wordmark(), unsafe_allow_html=True)
source = st.sidebar.radio("Offer to check", ["Ananya's inbox (brief scenario)", "Poster / screenshot",
                                             "Dataset case", "Red-team case", "Real fake (PIB-debunked)", "Paste your own"])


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
st.sidebar.write("")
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
st.sidebar.markdown("##### Settings")
with st.sidebar.expander("Student's situation"):
    import datetime as _dt
    today = st.date_input("Today's date", _dt.date(2027, 1, 15),
                          help="Sandbox date. Move it forward to test what happens after a deadline.")
    can_pay = st.radio("Fees", ["No limit set", "Can pay up to…", "Cannot pay anything"], index=0)
    max_fee = None if can_pay == "No limit set" else 0.0 if can_pay == "Cannot pay anything" else \
        float(st.number_input("Maximum fee (Rs)", min_value=0, value=500, step=100))
    can_travel = st.checkbox("Can travel to an in-person programme", value=True)
st.sidebar.markdown(style.safety_note(), unsafe_allow_html=True)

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
    # On a phone the columns stack; once there is a verdict, CSS moves it above the message.
    inv = st.container(key="inv-done" if st.session_state.result is not None else "inv")
    left, right = inv.columns([5, 6], gap="large")
    c = st.session_state.active_case
    with left:
        st.subheader("The offer")
        if st.session_state.get("poster_image") and source == "Poster / screenshot":
            st.image(st.session_state["poster_image"], width=320)
            oc = c.ocr_confidence
            st.caption(f"Text read from the image by the app's own OCR, not sent to any AI service (OCR confidence {oc:.0f}/100)"
                       + (": **unclear, a person should check it**" if oc is not None and oc < 60 else ""))
        res = st.session_state.result
        st.markdown(style.letter(c, res.evidence if res is not None else None), unsafe_allow_html=True)
        for a in c.attachments:
            with st.expander(f"Attachment: {a.name}"):
                st.code(a.text, language=None, wrap_lines=True)

        st.write("")
        if st.button("Investigate", type="primary", width="stretch"):
            with st.status("Reading the offer and checking it against official pages…", expanded=True) as s:
                r, misses = run(c)
                for line in r.trace:
                    st.write(line)
                s.update(label="Investigation complete", state="complete", expanded=False)
            st.session_state.result, st.session_state.misses, st.session_state.before = r, misses, None
            st.rerun()

        with st.expander("Add new evidence and re-check"):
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
            st.subheader("Verdict")
            st.markdown(style.empty_state(), unsafe_allow_html=True)
        else:
            v = r.verdict
            st.subheader("Verdict")
            st.markdown(style.stamp(v), unsafe_allow_html=True)
            if st.session_state.get("misses"):
                st.caption(f"Cached mode: {st.session_state.misses} AI step(s) had no saved answer, so tools decided those parts.")
            st.markdown("##### Why")
            st.markdown("\n".join(f"- {reason}" for reason in v.reasons))
            if v.hard_rules:
                st.markdown("**Safety rules applied:** " + "; ".join(v.hard_rules))
            fit = check_fit(r, StudentContext(today=today, max_fee=max_fee, can_travel=can_travel))
            if v.label != "Avoid" and fit.items:
                icon = {True: ":green[Yes]", False: ":red[No]", None: ":orange[Unclear]"}
                st.markdown("##### Fit for this student")
                st.caption(fit.summary)
                st.markdown("\n".join(f"- {icon[it.ok]} · {it.check.capitalize()}: {it.detail}" for it in fit.items))
            st.markdown("##### What to do next")
            st.markdown("\n".join(f"- {step}" for step in v.next_steps))
            from datetime import date
            st.download_button("Download report for a parent or teacher",
                               style.report(c, r, date.today().strftime("%d %B %Y")).encode("utf-8"),
                               file_name=f"oppcheck-report-{c.id}.html", mime="text/html",
                               help="A single page with the marked-up message, the verdict and the evidence. "
                                    "Open it in any browser to read, print or save as PDF.")

            if st.session_state.before is not None:
                d = evidence_diff(st.session_state.before, r)
                st.markdown("#### What changed after the new evidence")
                st.markdown(f"Verdict **{d['verdict_before']} → {d['verdict_after']}**, "
                            f"risk {d['score_before']} → {d['score_after']}")
                for e in d["added"]:
                    st.markdown(f"- New ({e.risk:+d}): {e.explanation}")
                for e in d["removed"]:
                    st.markdown(f"- No longer applies ({e.risk:+d}): {e.explanation}")

            st.markdown("#### All evidence")
            st.caption("Each row is one check. Points add to the risk score; negative points are reassuring evidence.")
            df = pd.DataFrame(demo.evidence_rows(r))[["Points", "Why", "Risk indicator", "Status", "Source",
                                                      "Agent", "Citation", "Registry", "Claim"]]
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
    st.subheader("How well it works")
    SPLITS = {"test": "Frozen test set (40 cases)", "realworld": "Real fakes debunked by PIB Fact Check (24)",
              "redteam": "Independent red team (24)", "dev": "Development set (20)", "posters": "Posters read by OCR (6)",
              "disruption": "Disruption scenarios (15)"}
    runs = pd.DataFrame(demo.run_summaries())
    if runs.empty:
        st.info("No evaluation runs saved yet.")
    else:
        have = [k for k in SPLITS if k in set(runs["Split"])]
        split = st.radio("Evaluation set", have, format_func=SPLITS.get, horizontal=True)
        view = pd.DataFrame(demo.headline_runs(split))
        metric = "Accuracy" if split in ("realworld", "disruption", "posters") else "Macro-F1"
        if split == "test":
            st.caption("The test set was frozen and run once, as v3. Later versions were improved using v3's mistakes, "
                       "so their test scores (marked current) are not a fair test. They are shown for comparison only.")
        import altair as alt
        cur = view[view["Run"] != "current"] if split == "test" else view
        chart_df = cur.assign(Highlight=cur["System"].str.startswith("OppCheck agents") & ~cur["System"].str.contains(","))
        chart = (alt.Chart(chart_df).mark_bar(cornerRadiusEnd=3, height=18)
                 .encode(x=alt.X(f"{metric}:Q", scale=alt.Scale(domain=[0, 1]), title=metric,
                                 axis=alt.Axis(tickCount=5, format=".1f", gridColor="#E3E7ED", domain=False)),
                         y=alt.Y("System:N", sort="-x", title=None,
                                 axis=alt.Axis(labelLimit=280, labelFontSize=13, labelColor="#1B2236", ticks=False, domain=False)),
                         color=alt.condition("datum.Highlight", alt.value("#24408E"), alt.value("#AEB6C6")),
                         tooltip=["System", "Run", "Correct", alt.Tooltip(f"{metric}:Q", format=".2f"), "False alarms", "Fakes caught"])
                 .properties(height=36 * len(chart_df) + 20))
        text = chart.mark_text(align="left", dx=6, fontSize=13).encode(text=alt.Text(f"{metric}:Q", format=".2f"),
                                                                     color=alt.value("#1B2236"))
        st.altair_chart((chart + text).configure_view(strokeWidth=0), width="stretch")
        table = view.drop(columns=["Folder"])
        if metric == "Accuracy":  # these sets have no genuine Proceed offers, so macro-F1 and false alarms don't apply
            table = table.drop(columns=["Macro-F1", "False alarms"])
        st.dataframe(table, width="stretch", hide_index=True,
                     column_config={"Accuracy": st.column_config.NumberColumn(format="%.2f"),
                                    "Macro-F1": st.column_config.NumberColumn(format="%.2f"),
                                    "False alarms": st.column_config.NumberColumn(format="percent"),
                                    "Fakes caught": st.column_config.NumberColumn(format="percent")})
        with st.expander("Every saved run"):
            st.caption("Each run folder in logs/runs holds its predictions, settings and code version.")
            st.dataframe(runs[runs["Split"] == split], width="stretch", hide_index=True)
