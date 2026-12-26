"""Evaluate re-planning under disruption (brief guideline 6: normal, disruption and adversarial tests).

For each scenario in data/disruption/scenarios.yaml: investigate the base case, apply the disruption
(a new supplied document, or a changed student constraint), re-plan, and check the after-verdict and
required flags. Writes logs/runs/<stamp>_disruption_<system>/results.csv and summary.json.

  python scripts/eval_disruption.py --system tools     # no LLM
  python scripts/eval_disruption.py --system agents    # Gemini (cached where possible)
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(os.getcwd())
sys.path.insert(0, str(ROOT))
import yaml  # noqa: E402

from oppcheck.agents.fit import StudentContext, check_fit  # noqa: E402
from oppcheck.agents.graph import evidence_diff, investigate  # noqa: E402
from oppcheck.agents.reviewer import ALREADY_PAID_STEPS  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from oppcheck.llm import LLM  # noqa: E402
from oppcheck.schema import Attachment, load_case  # noqa: E402


def flag_present(flag: str, state) -> bool:
    if flag == "human_review":
        return state.verdict.human_review
    if flag == "damage_limitation_steps":
        return state.verdict.next_steps[:1] == ALREADY_PAID_STEPS[:1]
    return any(e.indicator == flag and (e.risk != 0 or e.status != "info") for e in state.evidence)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", choices=["tools", "agents"], default="tools")
    args = ap.parse_args()
    cfg = load_config()
    llm = LLM(cfg, call_log=ROOT / "logs" / "runs" / "llm_calls.jsonl") if args.system == "agents" else None
    key2id = {r["authoring_key"]: r["case_id"] for r in csv.DictReader(open(ROOT / "data" / "labels.csv", encoding="utf-8"))}
    scenarios = yaml.safe_load((ROOT / "data" / "disruption" / "scenarios.yaml").read_text(encoding="utf-8"))

    rows = []
    for sc in scenarios:
        case = load_case(key2id[sc["base"]])
        before = investigate(case, cfg, llm)
        ctx = StudentContext(**(sc.get("context") or {}))
        if sc.get("evidence"):
            updated = case.model_copy(deep=True)
            updated.attachments.append(Attachment(**sc["evidence"]))
            after = investigate(updated, cfg, llm)
        else:
            after = before
        fit = check_fit(after, ctx)
        exp = sc["expect"]
        problems = []
        if after.verdict.label not in exp["after"]:
            problems.append(f"verdict {after.verdict.label} not in {exp['after']}")
        for f in exp.get("flags", []):
            if not flag_present(f, after):
                problems.append(f"missing {f}")
        failed_checks = {i.check for i in fit.items if i.ok is False}
        for f in exp.get("fit_fails", []):
            if f not in failed_checks:
                problems.append(f"fit check '{f}' did not fail")
        d = evidence_diff(before, after)
        rows.append({
            "id": sc["id"], "case": case.id, "disruption": sc["disruption"],
            "before": f"{before.verdict.label} ({before.verdict.risk_score})",
            "after": f"{after.verdict.label} ({after.verdict.risk_score})",
            "added_evidence": "; ".join(sorted({e.indicator for e in d["added"] if e.risk})),
            "fit": fit.summary, "pass": not problems, "problems": "; ".join(problems),
        })

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = "oppcheck-tools-only" if args.system == "tools" else f"oppcheck-agents-{cfg['llm']['provider']}"
    out = ROOT / "logs" / "runs" / f"{stamp}_{name}_disruption"
    out.mkdir(parents=True)
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    passed = sum(r["pass"] for r in rows)
    (out / "summary.json").write_text(json.dumps({"system": name, "passed": passed, "total": len(rows)}, indent=2))
    for r in rows:
        print(f"{'PASS' if r['pass'] else 'FAIL'} {r['id']} {r['case']}: {r['before']} -> {r['after']}"
              f"{'  | ' + r['problems'] if r['problems'] else ''}")
    print(f"\n{name}: {passed}/{len(rows)} disruption scenarios passed. Saved to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
