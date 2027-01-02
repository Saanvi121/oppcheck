"""Check an opportunity: the investigation file. Pick or paste an offer, investigate, read the evidence."""

from __future__ import annotations

import datetime as _dt
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import style  # noqa: E402
from oppcheck import demo  # noqa: E402
from oppcheck.agents.fit import StudentContext, check_fit  # noqa: E402
from oppcheck.agents.graph import evidence_diff, investigate  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from oppcheck.schema import load_case  # noqa: E402
from oppcheck.tools.registry import load_registry  # noqa: E402

common.bootstrap("Check an opportunity")

# ------------------------------------------------------------------ sidebar: what to investigate
SOURCES = ["Ananya's inbox (brief scenario)", "Poster / screenshot", "Dataset case", "Red-team case",
           "Real fake (PIB-debunked)", "Paste your own"]
PENDING = "Sent from the home page"
pending = st.session_state.get("pending_case")
options = ([PENDING] if pending is not None else []) + SOURCES
if pending is not None and st.session_state.pop("select_pending", False):
    st.session_state["offer_source"] = PENDING

source = st.sidebar.radio("Offer to check", options, key="offer_source")


def pick_case():
    if source == PENDING:
        st.sidebar.caption("The message you sent from the home page. Choose another source above to switch.")
        return pending
    if source.startswith("Ananya"):
        inbox = demo.brief_inbox()
        labels = [f"{c.channel.title()} · {c.sender.name} · {pattern}" for _, pattern, c in inbox]
        i = st.sidebar.selectbox("Message", range(len(inbox)), format_func=lambda k: labels[k])
        return inbox[i][2]
    if source == "Dataset case":
        return load_case(st.sidebar.selectbox("Case", demo.dataset_ids()))
    if source == "Poster / screenshot":
        import yaml
        pdir = common.ROOT / "data" / "posters"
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
        case, _ = demo.case_from_image(data, channel, sender, sender, logos, case_id=label)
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

st.sidebar.markdown("##### Settings")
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
with st.sidebar.expander("Student's situation"):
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
    hist = st.session_state.setdefault("history", [])
    hist.insert(0, {"Time": _dt.datetime.now().strftime("%H:%M"), "Opportunity": c.subject or c.message.splitlines()[0][:60],
                    "Sender": c.sender.name, "Verdict": r.verdict.label, "Risk": r.verdict.risk_score})
    return r, (llm.misses if llm else None)


def do_investigate(c):
    with st.status("Investigating: four agents are reading the offer and checking it against the official record…",
                   expanded=False) as s:
        r, misses = run(c)
        s.update(label=f"Investigation complete: {len(r.trace)} agent steps ran", state="complete")
    st.session_state.result, st.session_state.misses, st.session_state.before = r, misses, None


if st.session_state.pop("autorun", False):
    do_investigate(st.session_state.active_case)

# ------------------------------------------------------------------ page
c = st.session_state.active_case
r = st.session_state.result
st.markdown("<h1 style='margin:0 0 1rem'>Investigation file</h1>", unsafe_allow_html=True)
st.markdown(style.file_header(c, r), unsafe_allow_html=True)

inv = st.container(key="inv-done" if r is not None else "inv")
left, right = inv.columns([5, 6], gap="large")
with left:
    st.markdown("#### The message")
    if st.session_state.get("poster_image") and source == "Poster / screenshot":
        st.image(st.session_state["poster_image"], width=320)
        oc = c.ocr_confidence
        st.caption(f"Text read from the image by the app's own OCR, not sent to any AI service (OCR confidence {oc:.0f}/100)"
                   + (": **unclear, a person should check it**" if oc is not None and oc < 60 else ""))
    st.markdown(style.letter(c, r.evidence if r is not None else None), unsafe_allow_html=True)
    for a in c.attachments:
        with st.expander(f"Attachment: {a.name}"):
            st.code(a.text, language=None, wrap_lines=True)

    st.write("")
    if st.button("Investigate", type="primary", width="stretch"):
        do_investigate(c)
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
            r2, misses = run(updated)
            st.session_state.update(active_case=updated, result=r2, misses=misses, before=before)
            st.rerun()

with right:
    if r is None:
        st.markdown("#### Assessment")
        st.markdown(style.empty_state(), unsafe_allow_html=True)
    else:
        v = r.verdict
        st.markdown(style.stamp(v), unsafe_allow_html=True)
        if st.session_state.get("misses"):
            st.caption(f"Cached mode: {st.session_state.misses} AI step(s) had no saved answer, so the tools decided those parts.")
        st.markdown("##### Why")
        st.markdown("\n".join(f"- {reason}" for reason in v.reasons))
        if v.hard_rules:
            st.markdown("**Safety rules applied:** " + "; ".join(v.hard_rules))

        if st.session_state.before is not None:
            d = evidence_diff(st.session_state.before, r)
            st.markdown("##### What changed after the new evidence")
            st.markdown(f"Verdict **{d['verdict_before']} → {d['verdict_after']}**, "
                        f"risk {d['score_before']} → {d['score_after']}")
            for e in d["added"]:
                st.markdown(f"- New ({e.risk:+d}): {e.explanation}")
            for e in d["removed"]:
                st.markdown(f"- No longer applies ({e.risk:+d}): {e.explanation}")

        st.markdown("##### Findings by category")
        st.markdown(style.categories(r), unsafe_allow_html=True)
        for kind in ("concern", "check", "good"):
            st.markdown(style.findings(r, kind), unsafe_allow_html=True)

        fit = check_fit(r, StudentContext(today=today, max_fee=max_fee, can_travel=can_travel))
        if v.label != "Avoid" and fit.items:
            icon = {True: ":green[Yes]", False: ":orange[No]", None: "Unclear"}
            st.markdown("##### Fit for this student")
            st.caption(fit.summary + " This never changes the safety assessment.")
            st.markdown("\n".join(f"- {icon[it.ok]} · {it.check.capitalize()}: {it.detail}" for it in fit.items))
        st.markdown("##### What to do next")
        st.markdown("\n".join(f"- {step}" for step in v.next_steps))
        st.download_button("Download report for a parent or teacher",
                           style.report(c, r, date.today().strftime("%d %B %Y")).encode("utf-8"),
                           file_name=f"veriscope-report-{c.id}.html", mime="text/html",
                           help="A single light page with the marked-up message, the assessment and the evidence. "
                                "Open it in any browser to read, print or save as PDF.")

if r is not None:
    st.markdown("<div class='vs-section'></div>", unsafe_allow_html=True)
    a, b = st.columns([6, 5], gap="large")
    with a:
        st.markdown("#### All evidence")
        st.caption("Each row is one check. Points add to the risk score; negative points are reassuring. "
                   "Registry references point to the line in the organisation's official record that was checked.")
        df = pd.DataFrame(demo.evidence_rows(r))[["Points", "Why", "Status", "Source", "Registry", "Citation", "Agent",
                                                  "Risk indicator", "Claim"]]
        st.dataframe(df, width="stretch", hide_index=True,
                     column_config={"Points": st.column_config.NumberColumn(format="%+d"),
                                    "Why": st.column_config.TextColumn(width="large")})
    with b:
        st.markdown("#### How this verdict was reached")
        st.caption("The agent steps that actually ran for this message, in order, including any send-backs by the reviewer.")
        st.markdown(style.steps(r), unsafe_allow_html=True)
        if st.button("Send to human review"):
            common.go("review")

hist = st.session_state.get("history", [])
if hist:
    with st.expander(f"Investigations this session ({len(hist)})"):
        st.caption("Kept only in this browser session. Nothing is saved or sent anywhere.")
        st.dataframe(pd.DataFrame(hist), width="stretch", hide_index=True)
