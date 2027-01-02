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

import intake  # noqa: E402
import style  # noqa: E402
from oppcheck import demo  # noqa: E402
from oppcheck.agents.fit import StudentContext, check_fit  # noqa: E402
from oppcheck.agents.graph import evidence_diff, investigate  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from oppcheck.schema import load_case  # noqa: E402
from oppcheck.tools.registry import load_registry  # noqa: E402

common.bootstrap("Check an opportunity")

# ------------------------------------------------------------------ sidebar: what to investigate
OWN = "Your own offer"
SOURCES = [OWN, "Ananya's inbox (brief scenario)", "Poster / screenshot", "Dataset case", "Red-team case",
           "Real fake (PIB-debunked)"]
PENDING = "Sent from the home page"
pending = st.session_state.get("pending_case")
options = ([PENDING] if pending is not None else []) + SOURCES
if pending is not None and st.session_state.pop("select_pending", False):
    st.session_state["offer_source"] = PENDING

# Streamlit forgets a page's widget values when you visit another page. Keep the ones that decide which offer
# and settings are shown, so coming back from Human review shows the same investigation.
KEEP = ["offer_source", "inbox_msg", "dataset_case", "redteam_case", "pib_case", "ai_mode", "strict",
        "today", "can_pay", "max_fee", "can_travel", "student_class"]
for _k in KEEP:
    if _k not in st.session_state and f"kept_{_k}" in st.session_state:
        st.session_state[_k] = st.session_state[f"kept_{_k}"]
if st.session_state.get("offer_source") not in options:
    st.session_state.pop("offer_source", None)

source = st.sidebar.radio("Offer to check", options, key="offer_source")


@st.cache_data(show_spinner="Reading the image…", max_entries=16)
def _poster_case(data: bytes, channel: str, sender: str, logos: tuple, label: str):
    if len(data) > demo.MAX_BYTES:
        raise ValueError("too large")
    return demo.case_from_image(data, channel, sender, sender, list(logos), case_id=label)


def pick_case():
    if source == PENDING:
        st.sidebar.caption("The message you sent from the home page. Choose another source above to switch.")
        return pending
    if source.startswith("Ananya"):
        inbox = demo.brief_inbox()
        labels = [f"{c.channel.title()} · {c.sender.name} · {pattern}" for _, pattern, c in inbox]
        i = st.sidebar.selectbox("Message", range(len(inbox)), format_func=lambda k: labels[k], key="inbox_msg")
        return inbox[i][2]
    if source == "Dataset case":
        return load_case(st.sidebar.selectbox("Case", demo.dataset_ids(), key="dataset_case"))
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
        try:
            case, _ = _poster_case(data, channel, sender, tuple(logos), label)
        except Exception:   # audit Q3: a damaged or oversized image is a message, not a crash
            st.sidebar.warning("This image couldn't be read (damaged, too large or too slow to read). "
                               "Try a PNG or JPG screenshot under 8 MB.")
            return None
        return case
    st.session_state.pop("poster_image", None)
    if source == "Real fake (PIB-debunked)":
        opts = demo.real_world_options()
        cid = st.sidebar.selectbox("Case", list(opts), format_func=opts.get, key="pib_case")
        debunk, src = demo.real_world_source(cid)
        if debunk:
            st.sidebar.caption(f"Rewritten in our own words from the reported facts. {debunk}. [Fact-check coverage]({src})")
        else:
            st.sidebar.caption("Control: written to follow how genuine government schemes communicate.")
        return demo.load_real_world(cid)
    if source == "Red-team case":
        return demo.load_redteam(st.sidebar.selectbox("Case", demo.redteam_ids(), key="redteam_case"))
    st.sidebar.caption("Fill in what you have in the panel on the page: the message, the sender, links, "
                       "screenshots and documents.")
    return None  # built from the intake form on the page


case = pick_case()

st.sidebar.markdown("##### Settings")
ai_mode = st.sidebar.radio("AI agents", ["Automatic", "Saved answers only"], horizontal=True, key="ai_mode",
                           help="Automatic: saved answers for known messages, the live model for new ones when it is "
                                "available. Saved answers only: never calls the model (works offline).")
status = demo.ai_status()
live = ai_mode == "Automatic" and status["live"]
if live and demo.passcode_required():
    live, why = demo.live_allowed(st.sidebar.text_input("Demo passcode", type="password"),
                                  st.session_state.get("live_calls", 0))
    if why:
        st.sidebar.caption(why)
elif live and st.session_state.get("live_calls", 0) >= demo.LIVE_LIMIT_PER_SESSION:
    live = False
    st.sidebar.caption(f"Live limit of {demo.LIVE_LIMIT_PER_SESSION} new investigations reached for this session.")
st.sidebar.caption(status["text"] if ai_mode == "Automatic" else
                   "Saved answers only: the tool checks decide anything the saved answers don't cover.")
strict = st.sidebar.slider("Strictness", -10, 10, 0, step=5, key="strict",
                           help="Shifts both thresholds. Positive = stricter (more offers sent to Verify Further or Avoid).")
with st.sidebar.expander("Student's situation"):
    today = st.date_input("Today's date", _dt.date(2027, 1, 15), key="today",
                          help="Sandbox date. Move it forward to test what happens after a deadline.")
    can_pay = st.radio("Fees", ["No limit set", "Can pay up to…", "Cannot pay anything"], index=0, key="can_pay")
    max_fee = None if can_pay == "No limit set" else 0.0 if can_pay == "Cannot pay anything" else \
        float(st.number_input("Maximum fee (Rs)", min_value=0, value=500, step=100, key="max_fee"))
    can_travel = st.checkbox("Can travel to an in-person programme", value=True, key="can_travel")
    cls = st.selectbox("Class", ["Not given", 8, 9, 10, 11, 12], key="student_class",
                       help="Checked against the classes the offer is open to.")
    student_class = None if cls == "Not given" else int(cls)
st.sidebar.markdown(style.safety_note(), unsafe_allow_html=True)

# ------------------------------------------------------------------ intake for the student's own offer
st.markdown("<h1 style='margin:0 0 1rem'>Investigation file</h1>", unsafe_allow_html=True)
notes, intake_error = [], None
if source == OWN:
    with st.container(border=True, key="vs-intake"):
        st.markdown("#### Everything you have about the offer")
        st.caption("The more you add, the more Veriscope can check: the sender is compared with the official record, links "
                   "letter by letter, fees and payees, and every attached document is read and cited.")
        case, notes, intake_error = intake.intake("check")
        for n in notes:
            st.caption(n)

# ------------------------------------------------------------------ state
# The whole case (and the strictness) decides whether a shown result is still current (audit Q2/Q16).
key_now = (case.model_dump_json(exclude={"received"}), strict) if case is not None else None
if "result" not in st.session_state or st.session_state.get("case_key") != key_now:
    st.session_state.update(result=None, before=None, case_key=key_now, active_case=case)


def _cfg_for_run():
    cfg = load_config()
    cfg["scoring"]["proceed_below"] -= strict
    cfg["scoring"]["avoid_above"] -= strict
    return cfg


def run(c, progress=None):
    cfg = _cfg_for_run()
    llm = demo.AutoLLM(cfg, allow_live=live) if ai_mode == "Automatic" else demo.DemoLLM(cfg, live=False)
    r = None
    for node, state in demo.investigate_steps(c, cfg, llm):
        r = state
        if progress is not None and node in demo.STAGE:
            who, what = demo.STAGE[node]
            progress.write(f"**{who}** finished {what}: {style.md(state.trace[-1].split('] ', 1)[-1]) if state.trace else ''}")
    if getattr(llm, "live_calls", 0):
        st.session_state["live_calls"] = st.session_state.get("live_calls", 0) + 1
    hist = st.session_state.setdefault("history", [])
    hist.insert(0, {"Time": _dt.datetime.now().strftime("%H:%M"), "Opportunity": c.subject or c.message.splitlines()[0][:60],
                    "Sender": c.sender.name, "Verdict": r.verdict.label, "Risk": r.verdict.risk_score})
    st.session_state["ai_used"] = {"live": getattr(llm, "live_calls", 0), "misses": llm.misses,
                                   "failed": getattr(llm, "failed", 0), "why": getattr(llm, "error", "")}
    return r, llm.misses


def do_investigate(c):
    label = ("Investigating: the agents are calling the AI model, which can take up to a minute…" if live
             else "Investigating…")
    with st.status(label, expanded=True) as s:
        r, misses = run(c, progress=s)
        s.update(label=f"Investigation complete: {len(r.trace)} agent steps ran", state="complete", expanded=False)
    st.session_state.result, st.session_state.misses, st.session_state.before = r, misses, None


if st.session_state.pop("autorun", False) and st.session_state.active_case is not None:
    do_investigate(st.session_state.active_case)

# ------------------------------------------------------------------ page
c = st.session_state.active_case
r = st.session_state.result
if c is None:
    st.markdown(f"<div class='oc-empty'>{style.esc(intake_error)}</div>", unsafe_allow_html=True)
    common.footer()
    st.stop()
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
        with st.expander(f"Attachment: {style.md(a.name)}"):
            st.code(a.text, language=None, wrap_lines=True)

    st.write("")
    if st.button("Investigate" if r is None else "Run the investigation again",
                 type="primary" if r is None else "secondary", width="stretch"):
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
            r2 = demo.carry_over(before, r2, _cfg_for_run())
            st.session_state.update(active_case=updated, result=r2, misses=misses, before=before)
            st.rerun()

with right:
    if r is None:
        st.markdown("#### Assessment")
        st.markdown(style.empty_state(live), unsafe_allow_html=True)
    else:
        v = r.verdict
        if st.session_state.get("human_review_for") == st.session_state.get("case_key"):
            st.markdown(f"<div class='vs-review'>Reviewed by a person: <b>{style.esc(st.session_state['human_label'])}</b>. "
                        "Their decision takes priority over the automatic assessment below.</div>", unsafe_allow_html=True)
        elif v.human_review:
            st.caption("This result is waiting for a person to review it (Send to human review, below). "
                       "Don't act on it until then.")
        st.markdown(style.stamp(v, 30 - strict, 65 - strict), unsafe_allow_html=True)
        used = st.session_state.get("ai_used") or {}
        if used.get("failed"):
            st.warning(f"The AI model couldn't be used for this message: {used.get('why', '')} "
                       "The tool checks decided those steps, so the verdict is still complete.")
        elif used.get("misses") and getattr(r, "carried_over", 0):
            pass   # explained under "What changed after the new evidence"
        elif used.get("misses"):
            checks = r.ai_steps_missed
            expl = max(0, used["misses"] - checks)
            st.caption((f"{checks} AI checking step(s)" if checks else "No AI checking step")
                       + (f" and the AI explanation" if expl else "") + " had no saved answer and the live model wasn't "
                       "used, so the deterministic tool checks decided those parts. The verdict is still complete.")
        elif used.get("live"):
            st.caption(f"All four agents ran live on this message ({used['live']} AI calls).")
        st.markdown("##### Why")
        st.markdown("\n".join(f"- {style.md(reason)}" for reason in v.reasons))
        if v.hard_rules:
            st.markdown("**Safety rules applied:** " + style.md("; ".join(v.hard_rules)))

        if st.session_state.before is not None:
            d = evidence_diff(st.session_state.before, r)
            st.markdown("##### What changed after the new evidence")
            st.markdown(f"Verdict **{d['verdict_before']} → {d['verdict_after']}**, "
                        f"risk {d['score_before']} → {d['score_after']}")
            for e in d["added"]:
                st.markdown(f"- New ({e.risk:+d}): {style.md(e.explanation)}")
            for e in d["removed"]:
                if e.risk != 0:
                    st.markdown(f"- No longer applies ({e.risk:+d}): {style.md(e.explanation)}")
            if getattr(r, "carried_over", 0):
                st.caption(f"{r.carried_over} AI finding(s) about the original message were carried over: the message "
                           "didn't change, so they still hold. The new document was checked by the tools.")

        if any("send back" in t for t in r.trace):
            st.markdown("<div class='vs-review'>The reviewer agent rejected a finding and sent it back to be redone. "
                        "See <b>How this verdict was reached</b> below.</div>", unsafe_allow_html=True)
        st.markdown("##### What to do next")
        st.markdown("\n".join(f"- {style.md(step)}" for step in v.next_steps))

        fit = check_fit(r, StudentContext(today=today, max_fee=max_fee, can_travel=can_travel,
                                                     student_class=student_class))
        if fit.items:
            icon = {True: ":green[Yes]", False: ":orange[No]", None: "Unclear"}
            st.markdown("##### Fit for this student")
            summary = fit.summary.rstrip(".") + "."
            st.caption(summary + " This never changes the safety assessment."
                       + (" It's shown for completeness: the offer should be avoided either way." if v.label == "Avoid" else ""))
            st.markdown("\n".join(f"- {icon[it.ok]} · {it.check.capitalize()}: {style.md(it.detail)}" for it in fit.items))

        st.markdown("##### Findings by category")
        st.caption("The official record is the organisation's own published details (fees, dates, contacts), "
                   "kept in the registry this check uses.")
        st.markdown(style.categories(r), unsafe_allow_html=True)
        for kind in ("concern", "check"):
            st.markdown(style.findings(r, kind), unsafe_allow_html=True)
        st.markdown(style.findings(r, "good", limit=3), unsafe_allow_html=True)
        st.download_button("Download report for a parent or teacher",
                           style.report(c, r, date.today().strftime("%d %B %Y")).encode("utf-8"),
                           file_name=f"veriscope-report-{c.id}.html", mime="text/html",
                           help="A single light page with the marked-up message, the assessment and the evidence. "
                                "Open it in any browser to read, print or save as PDF.")

if r is not None:
    st.markdown("<div class='vs-section'></div>", unsafe_allow_html=True)
    st.markdown("#### All evidence")
    st.caption("Each row is one check: the claim, where it was found, whether it was verified, and the risk indicator. "
               "Points add to the risk score; negative points are reassuring. Registry references point to the line in "
               "the organisation's official record that was checked.")
    df = pd.DataFrame(demo.evidence_rows(r))[["Claim", "Source", "Status", "Risk indicator", "Points", "Why",
                                              "Registry", "Citation", "Agent"]]
    st.dataframe(df, width="stretch", hide_index=True,
                 column_config={"Points": st.column_config.NumberColumn(format="%+d", width="small"),
                                "Claim": st.column_config.TextColumn(width="medium"),
                                "Why": st.column_config.TextColumn(width="medium")})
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

for _k in KEEP:   # remember for the next visit (see KEEP above)
    if _k in st.session_state:
        st.session_state[f"kept_{_k}"] = st.session_state[_k]
