# Results

**On 40 test cases frozen before the agents were built, OppCheck beat both baselines and caught every fake.** The keyword baseline rejected 77% of genuine offers; a single LLM prompt with the same model and the same registry got 1 of 9 "Verify Further" cases right. The full agent pipeline (v3) scored below tools alone on test; the faults behind that were fixed as v4 and checked on an independently written red-team set.

_Status: v4 runs pending (Gemini free-tier daily limit). Sections marked **pending** are filled in after those runs._

![Frozen test results](figures/results_test.png)

## Official result: frozen test set (v3, run once)

| System (40 cases) | Accuracy | Macro-F1 | Genuine offers rejected | Fakes caught | Verify Further right |
| --- | --- | --- | --- | --- | --- |
| Keyword baseline | 0.50 | 0.32 | 77% | 94% | 0 of 9 |
| Single LLM prompt (same model) | 0.80 | 0.66 | 0% | 100% | 1 of 9 |
| OppCheck tools only | 0.88 | 0.82 | 0% | 100% | 4 of 9 |
| **OppCheck agents v3** | 0.80 | 0.73 | 8% (1 of 13) | 100% | 3 of 9 |

"Fakes caught" counts fakes not labelled Proceed. Targets set in `docs/problem.md` before building: macro-F1 ≥ 0.80, false alarms ≤ 10%, fakes caught ≥ 95%.

- **Met:** fakes caught (100%) and false alarms (8% ≤ 10%) for the agents; all three targets for tools only.
- **Missed:** agents' macro-F1 0.73 < 0.80. The middle category (Verify Further) is the hard part for every system.

## Ablations (test, v3)

| Variant | Macro-F1 | Finding |
| --- | --- | --- |
| Full agents | 0.73 | reference |
| No reviewer send-back loop | 0.73 | the loop never triggered on test: every LLM citation already held |
| No text classifier | 0.74 | the public-data classifier adds noise on student messages (its AUC on our cases is 0.50) |
| Tools only (no LLM) | 0.82 | deterministic checks carried the test set; the LLM layer over-counted evidence (fixed in v4) |

## What went wrong in v3, and the v4 fixes

| Fault found on test | Example | v4 fix |
| --- | --- | --- |
| LLM claims not checked against the message | a date not in the message became a "contradiction" | LLM claims whose quote is not on the cited line are dropped |
| One fact scored up to three times | ₹2,000 vs ₹200: +30, +20, +15 for the same mismatch | each fact counts once: LLM rows on a topic a tool already scored get 0 |
| Rules for registry organisations applied to unknown ones | a college hackathon's own payment page scored as "unofficial" | unknown organisation's site is "unverifiable" (+15), not "unofficial" (+35) |
| Intermediary deadlines read as contradictions | a school's earlier internal cutoff vs the trust's deadline | verifier prompt v3 |
| Soft "unknown" signals stacked to Avoid (found on posters) | an unknown astronomy camp rated Avoid | hard rule 5: no concrete red flag → at most Verify Further |

## Held-out check of v4: independent red-team set — **pending**

24 cases written by a separate AI instance that saw only the registry and the labelling guide, never the code or prompts: 15 adversarial cases and 3 offers × 3 language styles. Per-case results were not inspected before v4 was finished.

| System | Macro-F1 | Genuine offers rejected | Fakes caught |
| --- | --- | --- | --- |
| Tools only (v3 = v4) | 0.53 | 0% | 100% |
| Single LLM prompt | pending | | |
| Agents v3 | pending | | |
| Agents v4 | pending | | |

## Fairness: same offer, three writing styles — **pending**

## Posters and screenshots (OCR)

6 fictional posters, including rotated+noisy, small-text, low-contrast and Hinglish versions. OCR character error rate 0% on five, 18% on the rotated+noisy one, which was correctly flagged as unclear (confidence 58) and sent to human review. Tools only (v4): macro-F1 0.78, no genuine poster rejected, every fake caught. Agents v4: **pending**.

## Sensitivity (test, v3)

±20% on each of the three largest weights changes at most 1 of 40 verdicts; every threshold setting in a 5×5 grid still catches 100% of fakes; macro-F1 ranges 0.68–0.78. Full tables: `docs/sensitivity_v3_test.md`.

## Reproducibility

Every number links to a run folder in `logs/runs/` (predictions, metrics, config, commit). All LLM answers are cached in `logs/cache/`, so `python -m oppcheck.eval.run_eval --system <name> --split <split>` reproduces each result offline. The test pack's integrity is checked by `tests/test_dataset.py` against `data/test_manifest.sha256`.
