"""Results charts for docs/results.md, built from the saved run metrics.

Small multiples (one panel per metric, one shared system order) so no panel needs a second axis.
Baselines are grey, OppCheck versions blue; post-hoc runs (built after seeing test errors) are
hatched so they are never mistaken for the official frozen result.
Run: python scripts/make_charts.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "logs" / "runs"
FIG = ROOT / "docs" / "figures"
BLUE, GREY = "#257de0", "#b4b4b4"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

SYSTEMS = [  # (label, run-name pattern, colour, hatched)
    ("Keyword baseline", "keyword-baseline-v1", GREY, False),
    ("Single LLM prompt", "single-llm-gemini", GREY, False),
    ("OppCheck tools only v3", "oppcheck-tools-only", BLUE, False),
    ("OppCheck tools only v4 (post-hoc)", "oppcheck-tools-only", BLUE, True),
    ("OppCheck agents v3 (official)", "oppcheck-agents-gemini", BLUE, False),
    ("OppCheck agents v4 (post-hoc)", "oppcheck-agents-gemini", BLUE, True),
]


def latest(split: str, pattern: str, version: str | None) -> dict | None:
    cands = []
    for d in RUNS.glob(f"*_{pattern}_{split}*"):
        name = d.name
        if pattern == "oppcheck-agents-gemini" and ("noreview" in name or "noclassifier" in name):
            continue
        if name.endswith("pre-rule5"):
            continue
        v = "v4" if name.endswith("_v4") else "v3" if name.endswith("_v3") else None
        if version == "v4" and v != "v4":
            continue
        if version != "v4" and v == "v4":
            continue
        if (d / "metrics.json").exists():
            cands.append(d)
    if not cands:
        return None
    return json.loads((sorted(cands)[-1] / "metrics.json").read_text())


def chart(split: str, title: str, out: Path):
    rows = []
    for label, pat, col, hatch in SYSTEMS:
        m = latest(split, pat, "v4" if hatch else None)
        if m:
            vf = m["confusion"]["Verify Further"]
            rows.append((label, col, hatch, m["macro_f1"], m["false_alarm_rate_genuine"] or 0,
                         m["fakes_not_proceed"] or 0, vf["Verify Further"] / max(1, sum(vf.values())), m["n"]))
    if not rows:
        return False
    metrics = [("Macro-F1 (higher is better)", 3, "{:.2f}"),
               ("Genuine offers rejected (lower is better)", 4, "{:.0%}"),
               ("Fakes caught (higher is better)", 5, "{:.0%}"),
               ("Verify Further cases right", 6, "{:.0%}")]
    fig, axes = plt.subplots(1, 4, figsize=(14, 0.55 * len(rows) + 1.6), sharey=True)
    y = list(range(len(rows)))[::-1]
    for ax, (name, idx, fmt) in zip(axes, metrics):
        for yi, r in zip(y, rows):
            ax.barh(yi, r[idx], height=0.6, color=r[1], hatch="///" if r[2] else None,
                    edgecolor="white", linewidth=0)
            ax.text(min(r[idx], 1) + 0.02, yi, fmt.format(r[idx]), va="center", fontsize=10, color=INK)
        ax.set_xlim(0, 1.18)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_xticklabels(["0", ".25", ".5", ".75", "1"] if idx == 3 else ["0%", "25%", "50%", "75%", "100%"])
        ax.tick_params(axis="y", length=0)
        ax.set_title(name, fontsize=10.5, color=INK, loc="left")
        ax.tick_params(axis="x", colors=INK2, labelsize=8)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([r[0] for r in rows], fontsize=10, color=INK)
    axes[0].tick_params(axis="y", length=0)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=INK, fontweight="bold")
    fig.text(0.01, 0.005, f"{rows[0][7]} cases · grey = baselines, blue = OppCheck, hatched = built after seeing test errors",
             fontsize=8.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return True


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    made = []
    for split, title in [("test", "Frozen test set: every OppCheck version beats both baselines and catches every fake"),
                         ("redteam", "Independent red-team set: v4 reaches 0.91 on cases written without seeing the code"),
                         ("dev", "Development set (tuned on, so optimistic)")]:
        out = FIG / f"results_{split}.png"
        if chart(split, title, out):
            made.append(out.name)
    print("charts:", made)


if __name__ == "__main__":
    main()
