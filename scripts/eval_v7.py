"""Post-hoc v7 re-run of every split with saved AI answers only (no API calls, no key needed).

A saved answer is found when the prompt is exactly the one the earlier run sent. Where v7 changed a prompt
(a new tool finding in the fee agent's input, or a verdict that changed), that AI step is reported as missed
and the deterministic tools carry the verdict. Misses are counted per split and written next to the metrics.

The frozen test split was scored officially once (v3). Running it here is a post-hoc regression check and is
labelled as such; it is not a new official result.

Usage: python scripts/eval_v7.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from oppcheck import demo  # noqa: E402
from oppcheck.agents.graph import investigate  # noqa: E402
from oppcheck.config import load_config  # noqa: E402
from oppcheck.eval.run_eval import run  # noqa: E402

SPLITS = ["dev", "test", "redteam", "realworld", "posters"]


def main():
    cfg = load_config()
    summary = {}
    for split in SPLITS:
        for system in ("tools", "agents"):
            llm = demo.DemoLLM(cfg, live=False) if system == "agents" else None
            missed_cases = []

            def predict(case):
                r = investigate(case, cfg, llm)
                if r.ai_steps_missed:
                    missed_cases.append(case.id)
                v = r.verdict
                return {"label": v.label, "confidence": v.confidence,
                        "reasons": [f"risk {v.risk_score}"] + v.hard_rules + [e.indicator for e in r.evidence if e.risk]}

            name = f"v7-posthoc-{'agents-cached' if system == 'agents' else 'tools-only'}"
            out = run(name, predict, split)
            m = json.loads((out / "metrics.json").read_text())
            m["ai_missed_cases"] = missed_cases if system == "agents" else None
            (out / "metrics.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
            summary[f"{split}/{system}"] = {"macro_f1": m.get("macro_f1"), "accuracy": m.get("accuracy"),
                                            "n": m.get("n"), "ai_missed": len(missed_cases) if llm else None,
                                            "run": out.name}
            print(split, system, summary[f"{split}/{system}"], flush=True)
    (ROOT / "logs" / "v7_posthoc_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
