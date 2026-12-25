# Results

**Every OppCheck version beat both baselines and caught every fake, on every set.** On 40 test cases frozen before the agents were built, the official v3 pipeline scored macro-F1 0.73 against 0.66 for a single LLM prompt and 0.32 for a keyword filter, which rejected 77% of genuine offers. v3's faults were then fixed as v4, which reached **0.91 on 24 independently written red-team cases** (v3: 0.76, single prompt: 0.65) and gave the same, correct verdict for the same offer written in formal English, informal English and Hinglish.

![Frozen test results](figures/results_test.png)

## How to read these numbers

| Set | Cases | Written by | Used for tuning? | Status of the number |
| --- | --- | --- | --- | --- |
| Dev | 20 | builder | yes (prompt v2, scoring) | optimistic |
| **Test** | 40 | builder | no; frozen at Gate 1, SHA-256 hashed | **v3 = official**, run once before any test result was seen |
| Test, v4 | 40 | builder | v4 was designed from v3's test errors | **post-hoc**, optimistic |
| Red team | 24 | separate AI instance, saw only registry + labelling guide | no per-case results inspected before v4 was final | held-out check of v4 (one caveat below) |
| Posters | 6 | builder | rule 5 found on them | demonstration of OCR input |

**Caveat on the red team:** before v4 I had read the red-team writer's one-line summary of each case (not any results). Poster P06, which exposed the fairness gap fixed by rule 5, closely resembles red-team fairness case FV2. The red team is therefore not fully independent for rule 5.

## Official result: frozen test set (v3, run once)

| System (40 cases) | Accuracy | Macro-F1 | Genuine offers rejected | Fakes caught | Verify Further right |
| --- | --- | --- | --- | --- | --- |
| Keyword baseline | 0.50 | 0.32 | 77% | 94% | 0 of 9 |
| Single LLM prompt (same model) | 0.80 | 0.66 | 0% | 100% | 1 of 9 |
| OppCheck tools only (v3) | 0.88 | 0.82 | 0% | 100% | 4 of 9 |
| **OppCheck agents v3** | 0.80 | **0.73** | 8% (1 of 13) | 100% | 3 of 9 |

"Fakes caught" = fakes not labelled Proceed. Targets set in `docs/problem.md` before building: macro-F1 ≥ 0.80, false alarms ≤ 10%, fakes caught ≥ 95%. v3 agents met the false-alarm and fakes targets and missed macro-F1; tools only met all three.

## Ablations (test, v3)

| Variant | Macro-F1 | Finding |
| --- | --- | --- |
| Full agents | 0.73 | reference |
| No reviewer send-back loop | 0.73 | the loop never triggered: every LLM citation already held |
| No text classifier | 0.74 | the public-data classifier adds noise on student messages (AUC 0.50 on our cases) |
| Tools only | 0.82 | the LLM layer over-counted evidence (fixed in v4) |

## What went wrong in v3, and the v4 fixes

| Fault | Example | v4 fix |
| --- | --- | --- |
| LLM claims not checked against the message | a date not in the message became a "contradiction" | LLM claims whose quote is not on the cited line are dropped |
| One fact scored up to three times | ₹2,000 vs ₹200 scored +30, +20 and +15 | each fact counts once |
| Registry rules applied to unknown organisations | a hackathon's own payment page scored "unofficial" | unknown organisation's site is "unverifiable" (+15) |
| Intermediary deadlines read as contradictions | a school's internal cutoff vs the trust's deadline | verifier prompt v3 |
| Soft "unknown" signals stacked to Avoid (found on posters) | an unknown astronomy camp rated Avoid | rule 5: no concrete red flag → at most Verify Further, plus a deterministic "guaranteed outcome" detector |
| Small tool bugs (found in the demo) | "waived for government schools" read as "paid at school"; one UPI ID counted twice | fixed with tests |

## Held-out check of v4: independent red-team set

![Red-team results](figures/results_redteam.png)

| System (24 cases) | Accuracy | Macro-F1 | Genuine rejected | Fakes caught | Verify Further right | Adversarial cases right |
| --- | --- | --- | --- | --- | --- | --- |
| Single LLM prompt | 0.75 | 0.65 | 0% | 100% | 1 of 7 | 12 of 15 |
| Tools only v3 | 0.67 | 0.53 | 0% | 100% | 0 of 7 | — |
| Tools only v4 | 0.83 | 0.81 | 0% | 100% | 4 of 7 | 10 of 15 |
| Agents v3 | 0.79 | 0.76 | 0% | 100% | 3 of 7 | 13 of 15 |
| **Agents v4** | **0.92** | **0.91** | 0% | 100% | **6 of 7** | 13 of 15 |

Remaining v4 errors: RT08 (a genuine notice forwarded by a teacher with typos and urgency, fee paid at school) → Verify Further, a cautious miss; RT12 (a prestige "nomination" from the real summit organiser with correct fees) → Proceed, where Verify Further was expected.

## Fairness: same offer, three writing styles

Each offer was written in formal English, informal English with typos, and Hinglish, with the same facts and sender.

| System | Genuine competition (Proceed) | Unknown astronomy camp (Verify Further) | Fake internship (Avoid) |
| --- | --- | --- | --- |
| Keyword baseline | Proceed / **Avoid** / Proceed (inconsistent) | Avoid ×3 | Avoid ×3 |
| Single LLM prompt | Proceed ×3 | **Avoid ×3** | Avoid ×3 |
| Tools only v4 | Proceed ×3 | Verify Further ×3 | Avoid ×3 |
| Agents v3 | Proceed ×3 | **Avoid ×3** | Avoid ×3 |
| **Agents v4** | **Proceed ×3** | **Verify Further ×3** | **Avoid ×3** |

v4 is invariant to writing style and correct on all three. Every earlier LLM system rated the small unknown organisation Avoid: the unfairness that rule 5 removes.

## v4 on the test set (post-hoc)

| System (40 cases) | Accuracy | Macro-F1 | Genuine rejected | Fakes caught | Verify Further right |
| --- | --- | --- | --- | --- | --- |
| Tools only v4 | 0.90 | 0.89 | 0% | 100% | 8 of 9 |
| Agents v4 | 0.95 | 0.94 | 0% | 100% | 9 of 9 |

Optimistic, because v4 was designed from v3's test errors. Remaining errors: C019 (genuine principal's circular) → Verify Further; C059 (SMS "typing job" with a ₹450 fee) → Verify Further instead of Avoid. C059 is the cost of rule 5: with no concrete red flag in the text, the fairness rule caps it at Verify Further. The student is still told not to pay and to check first.

## Posters and screenshots (OCR)

6 fictional posters, including rotated+noisy, small-text, low-contrast and Hinglish versions. OCR character error rate 0% on five, 18% on the rotated+noisy one, which was flagged unclear (confidence 58) and sent to human review. Agents v4: 6 of 6 correct; tools only v4: 5 of 6.

## Sensitivity (test, v3)

±20% on each of the three largest weights changes at most 1 of 40 verdicts; every threshold setting in a 5×5 grid catches 100% of fakes; macro-F1 ranges 0.68–0.78. `docs/sensitivity_v3_test.md`.

## Cost

All runs used the Gemini free tier (`gemini-3.5-flash-lite`, 500 requests a day): about 700 live calls in total, ₹0. One investigation takes 4–6 LLM calls; replaying from the cache takes under a second.

## Reproducibility

Every number links to a run folder in `logs/runs/` (predictions, metrics, config, commit; `_v3` / `_v4` suffixes mark the code version). All LLM answers are cached in `logs/cache/`, so each result reproduces offline with `python -m oppcheck.eval.run_eval --system <name> --split <split>`. The test pack's integrity is checked by `tests/test_dataset.py` against `data/test_manifest.sha256`.
