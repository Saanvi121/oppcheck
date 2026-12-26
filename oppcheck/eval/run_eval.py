"""Run a system over a data split and record everything needed to reproduce the result.

Each run writes logs/runs/<timestamp>_<system>_<split>/ with:
  predictions.csv  one row per case: id, reference label, predicted label, confidence, reasons
  metrics.json     summary metrics
  config.yaml      the config used
  meta.json        system name, split, git commit, timestamp

Usage:
  python -m oppcheck.eval.run_eval --system baseline --split dev
The test split may be run only with --i-mean-it (Phase 4, once).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Callable

from ..config import ROOT
from ..schema import Case, load_case
from .metrics import summarise

RUNS = ROOT / "logs" / "runs"


def load_split(split: str) -> list[tuple[Case, str]]:
    if split == "posters":  # images read by OCR, then investigated like any other case
        import yaml as _yaml
        from ..demo import case_from_image
        pdir = ROOT / "data" / "posters"
        out = []
        for m in _yaml.safe_load((pdir / "posters.yaml").read_text(encoding="utf-8")):
            case, _ = case_from_image((pdir / f"{m['id']}.png").read_bytes(), m["channel"], m["sender"],
                                      m["sender"], m["logos"], case_id=m["id"])
            out.append((case, m["label"]))
        return out
    if split in ("redteam", "realworld"):  # red team, or reconstructions of real PIB-debunked fakes
        rt = ROOT / "data" / ("redteam" if split == "redteam" else "real_world")
        rows = list(csv.DictReader(open(rt / "labels.csv", encoding="utf-8")))
        return [(load_case(r["case_id"], rt / "cases"), r["label"]) for r in rows]
    rows = list(csv.DictReader(open(ROOT / "data" / "labels.csv", encoding="utf-8")))
    return [(load_case(r["case_id"]), r["label"]) for r in rows if split == "all" or r["split"] == split]


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def run(system_name: str, predict: Callable[[Case], dict], split: str) -> Path:
    data = load_split(split)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = RUNS / f"{stamp}_{system_name}_{split}"
    out.mkdir(parents=True)

    rows, y_true, y_pred = [], [], []
    for case, ref in data:
        p = predict(case)
        y_true.append(ref)
        y_pred.append(p["label"])
        rows.append({"case_id": case.id, "reference": ref, "predicted": p["label"],
                     "confidence": p.get("confidence"), "reasons": " | ".join(p.get("reasons", []))})

    with open(out / "predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    metrics = summarise(y_true, y_pred)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    shutil.copy(ROOT / "config.yaml", out / "config.yaml")
    (out / "meta.json").write_text(json.dumps({
        "system": system_name, "split": split, "commit": git_commit(), "timestamp": stamp,
    }, indent=2), encoding="utf-8")
    return out


def get_system(name: str) -> tuple[str, Callable[[Case], dict]]:
    if name == "baseline":
        from ..baseline import keyword_rule
        return keyword_rule.NAME, keyword_rule.predict
    if name in {"tools", "agents", "agents-noreview", "agents-noclassifier"}:
        # Ablations: "agents-noreview" disables the reviewer's send-back loop;
        # "agents-noclassifier" removes the public-data text classifier signal.
        from ..agents.graph import investigate
        from ..config import load_config
        from ..llm import LLM
        cfg = load_config()
        llm = None
        if name != "tools":
            llm = LLM(cfg, call_log=RUNS / "llm_calls.jsonl")
        if name == "agents-noreview":
            cfg["pipeline"]["max_send_backs"] = 0
        if name == "agents-noclassifier":
            from ..tools import classifier
            classifier.scam_probability = lambda text: None
            from ..agents import fees as _fees
            _fees.scam_probability = lambda text: None
        suffix = {"agents": "", "agents-noreview": "-noreview", "agents-noclassifier": "-noclassifier"}.get(name, "")
        sys_name = "oppcheck-tools-only" if name == "tools" else f"oppcheck-agents-{cfg['llm']['provider']}{suffix}"

        def predict(case):
            r = investigate(case, cfg, llm)
            v = r.verdict
            return {"label": v.label, "confidence": v.confidence,
                    "reasons": [f"risk {v.risk_score}"] + v.hard_rules + [e.indicator for e in r.evidence if e.risk]}
        return sys_name, predict
    if name == "single-llm":
        from .single_llm import make_predict
        return make_predict()
    raise ValueError(f"unknown system {name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="baseline")
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all", "redteam", "posters", "realworld"])
    ap.add_argument("--i-mean-it", action="store_true", help="required to run on the frozen test split")
    args = ap.parse_args()
    if args.split in {"test", "all"} and not args.i_mean_it:
        raise SystemExit("The test split is frozen for the final evaluation. Add --i-mean-it to run it.")
    name, fn = get_system(args.system)
    out = run(name, fn, args.split)
    m = json.loads((out / "metrics.json").read_text())
    print(f"Run saved to {out.relative_to(ROOT)}")
    print(json.dumps({k: v for k, v in m.items() if k != "confusion"}, indent=2))
    print("Confusion (rows = reference):")
    for t, row in m["confusion"].items():
        print(f"  {t:15} {row}")


if __name__ == "__main__":
    main()
