# Label agreement report

_2026-12-24 · Phase 1, before the test pack was frozen._

## Method

A separate AI model instance acted as a blind second labeller. It received only `docs/labelling_guide.md`, the sandbox registry and 20 cases sampled across the three labels (7 Proceed, 8 Avoid, 5 Verify Further, seed 7; list in `data/blind_sample.txt`). It did not see the reference labels, the authoring files, the agent prompts or any project discussion, and it was told to read nothing outside its folder. Its output is `data/blind_labels.csv`.

This is an AI second labeller, not a human. Its value is independence from the builder's reference labels, not human judgement.

## Result

**The agreement figure to report is the one before adjudication: 19 of 20 (95%), Cohen's kappa 0.92.**

| Reference ↓ / Blind → | Proceed | Verify Further | Avoid |
| --- | --- | --- | --- |
| Proceed | 7 | 0 | 0 |
| Verify Further | 0 | 4 | 1 |
| Avoid | 0 | 0 | 8 |

## Disagreement and adjudication

**C057** (consultant reselling seats in the Veridian summer programme)
- Reference label: Verify Further. Reason: a real programme sold through an intermediary.
- Blind label: Avoid. Reason: Veridian says it has no agents selling seats and that the programme guarantees no publications, yet the consultant takes a booking payment for exactly that.
- **Decision: relabelled to Avoid.** The blind label follows the guide more closely: the registry directly contradicts two of the agent's claims, and the student is asked to pay the agent. The advice for the student is "don't pay the agent; apply to Veridian directly". The original label understated the risk because the underlying programme is genuine.

The change was made before the test pack was frozen. After adjudication the two label sets agree on all 20 cases, but that figure is not reported as agreement, because it reflects the correction itself.

**Consistency check prompted by this:** C001 (a coaching centre charging ₹1,000 to fill in a free government scheme application) was reviewed against the same reasoning and kept as Verify Further. The centre offers a service but does not impersonate the Department, sell a seat or make a false guarantee, and the scheme itself is safe to apply to directly.

## Label distribution after adjudication

Proceed 20 · Verify Further 14 · Avoid 26 (test: 13 · 9 · 18).
