"""Does it work? Evaluation results from the saved run folders."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from oppcheck import demo  # noqa: E402
from theme import T, kicker  # noqa: E402

common.bootstrap("Does it work?")
st.markdown(kicker("Evaluation", "Does it work?")
            + "<h1 style='margin:0 0 .6rem'>How well it works</h1>"
            "<p class='vs-lede'>Every number below comes from a saved run folder with its predictions, settings and code "
            "version. Veriscope is compared with a keyword filter and with a single AI prompt using the same model.</p>",
            unsafe_allow_html=True)

SPLITS = {"test": "Frozen test set (40)", "realworld": "Real fakes, PIB Fact Check (24)",
          "redteam": "Independent red team (24)", "dev": "Development set (20)", "posters": "Posters read by OCR (6)",
          "disruption": "Disruption scenarios (15)"}
runs = pd.DataFrame(demo.run_summaries())
if runs.empty:
    st.markdown("<div class='oc-empty'>No evaluation runs are saved yet. Run <b>python -m oppcheck.eval.run_eval</b> to "
                "create them.</div>", unsafe_allow_html=True)
else:
    have = [k for k in SPLITS if k in set(runs["Split"])]
    split = st.radio("Evaluation set", have, format_func=SPLITS.get, horizontal=True)
    view = pd.DataFrame(demo.headline_runs(split))
    metric = "Accuracy" if split in ("realworld", "disruption", "posters") else "Macro-F1"
    TAKEAWAY = {
        "test": "Run once, frozen, as v3: the plain-code tools beat the agents (0.82 vs 0.73 macro-F1) and the single "
                "prompt found few Verify Further cases. We published that, found three faults, and fixed them; later "
                "versions are checked on the red team and the other sets, not re-scored here as if fair.",
        "redteam": "24 hard cases written by a reviewer who hadn't seen the code, after v3. v4 was checked on them "
                   "cold. Later versions (up to v7) have seen their errors, so read the v7 score as post-hoc.",
        "realworld": "Reconstructions of fakes that India's PIB Fact Check publicly debunked. None is a genuine offer, so only "
                     "accuracy applies.",
        "dev": "The development set the rules were built on: good for spotting regressions, not a test of accuracy.",
        "posters": "Images read by the app's own OCR, then investigated like any message.",
        "disruption": "What happens to each verdict when a new document arrives mid-investigation.",
    }
    st.markdown(f"<p class='vs-lede' style='font-size:1rem'>{TAKEAWAY.get(split, '')}</p>", unsafe_allow_html=True)
    if split == "test":
        st.caption("Later versions were improved using v3's mistakes, so their test scores are post-hoc and not a fair "
                   "test. They're in the expander below, not in the chart.")
    cur = view[~view["Run"].str.contains("post-hoc")] if split == "test" else view
    chart_df = cur.assign(Highlight=cur["System"].str.startswith("Veriscope agents") & ~cur["System"].str.contains(","))
    chart_df = chart_df.assign(System=chart_df["System"] + chart_df["Run"].map(
        lambda k: "" if k.startswith("official") or k in ("latest", "") else f" ({k})"))
    bars = (alt.Chart(chart_df).mark_bar(cornerRadiusEnd=2)
            .encode(x=alt.X(f"{metric}:Q", scale=alt.Scale(domain=[0, 1]), title=metric,
                            axis=alt.Axis(tickCount=5, format=".1f", gridColor=T["border"], domain=False,
                                          labelColor=T["muted"], titleColor=T["muted"])),
                    y=alt.Y("System:N", sort="-x", title=None, scale=alt.Scale(paddingInner=0.35),
                            axis=alt.Axis(labelLimit=320, labelFontSize=13, labelColor=T["text"], ticks=False,
                                          domain=False, labelOverlap=False)),
                    color=alt.condition("datum.Highlight", alt.value(T["lime"]), alt.value(T["faint"])),
                    tooltip=["System", "Run", "Correct", alt.Tooltip(f"{metric}:Q", format=".2f"), "False alarms", "Fakes caught"])
            .properties(height=44 * len(chart_df) + 20))
    labels = bars.mark_text(align="left", dx=6, fontSize=13).encode(text=alt.Text(f"{metric}:Q", format=".2f"),
                                                                   color=alt.value(T["text"]))
    st.altair_chart((bars + labels).configure_view(strokeWidth=0).configure(background="transparent",
                                                                           font="Inter"), width="stretch")
    table = (cur if split == "test" else view).drop(columns=["Folder"])
    if metric == "Accuracy":  # these sets have no genuine Proceed offers, so macro-F1 and false alarms don't apply
        table = table.drop(columns=["Macro-F1", "False alarms"])
    st.dataframe(table, width="stretch", hide_index=True,
                 column_config={"Accuracy": st.column_config.NumberColumn(format="%.2f"),
                                "Macro-F1": st.column_config.NumberColumn(format="%.2f"),
                                "False alarms": st.column_config.NumberColumn(format="percent"),
                                "Fakes caught": st.column_config.NumberColumn(format="percent")})
    if split == "test":
        with st.expander("Later versions on the test set (post-hoc, for comparison only)"):
            st.dataframe(view[view["Run"].str.contains("post-hoc")].drop(columns=["Folder"]), width="stretch",
                         hide_index=True)
    with st.expander("Every saved run"):
        st.caption("Each run folder in logs/runs holds its predictions, settings and code version.")
        st.dataframe(runs[runs["Split"] == split], width="stretch", hide_index=True)
common.footer()
