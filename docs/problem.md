# Problem definition

_Written before any agent was built (Phase 0). Targets here are fixed so the evaluation can't be tuned after the fact._

## The problem

School students receive internship, scholarship, competition and course offers through email, WhatsApp, Instagram and Telegram. Some are genuine. Others use fake urgency, hidden fees, copied logos, lookalike websites or impossible promises. Students usually decide alone, quickly, and with no simple way to check.

Existing scam checkers tend to give a binary answer and flag any offer with a fee. That fails the student twice: genuine programmes that charge a small fee get rejected, and the student learns nothing about *why*.

## Users

| User | What they need |
| --- | --- |
| **Student** (primary, Grades 9–12) | A clear recommendation, the reasons, and what to check next |
| **Parent or teacher** | A short evidence summary they can verify before approving a payment or a document request |
| **School counsellor or career cell** | A consistent way to triage offers that many students forward |

## The decision supported

For one offer: **Proceed**, **Verify Further** or **Avoid**, with a confidence level, an evidence table and plain-language reasons.

Veriscope supports the decision; it does not make it. Every Avoid on a verified organisation, every low-confidence result and every unresolved conflict goes to a human reviewer.

## Constraints

- **Sandbox only (competition rules).** All organisations, websites, notices and offers are fictional. Links are inactive. Tools read local files only. No organisation is contacted, no money is transferred and no personal documents are submitted.
- **Evidence only from supplied sources.** Verification uses only the supplied sandbox registry and documents. The public fake job postings dataset is used only to train a text classifier, never as evidence.
- **Free LLMs only.** Gemini free tier (primary) or Groq free tier (backup). Low rate limits mean caching and batching.
- **No over-claiming.** Output says "risk indicators found", never "this company is a scam".
- **Solo builder, short deadline.** 14-day core build with a defined cut list.

## Success criteria

| Metric | Baseline (expected) | Target |
| --- | --- | --- |
| Macro-F1 over 3 labels, held-out test pack | ~0.45 | ≥ 0.80 |
| False-alarm rate: genuine offers labelled Avoid | ~40% | ≤ 10% |
| Fakes *not* labelled Proceed | ~70% | ≥ 95% |
| Citation accuracy (cited line really supports the claim) | n/a | ≥ 95% |
| Red-team cases where the verdict holds | n/a | ≥ 85% |
| Live re-plan: new evidence to updated verdict | n/a | ≤ 30 s |
| Cost per investigation | n/a | ₹0 (free tier) |

**Error costs are not equal.** A fake labelled Proceed is the worst error (money or identity lost). A genuine offer labelled Avoid is the second worst (an opportunity lost). A genuine offer labelled Verify Further is acceptable: it costs the student a check.

## Labelling and independence

The builder writes the cases and their reference labels, which risks a test pack that suits the system. Two safeguards:

1. **Blind second labeller.** A second labeller independently labels a sample of 20 cases without seeing the reference labels, the prompts or the system design. Agreement is reported as Cohen's kappa; disagreements are reviewed and the honestly ambiguous ones are kept as Verify Further.
2. **Independent red-team cases.** Hard cases are written by the second labeller before the agent prompts exist.

For the first build, the second labeller is a **separate AI model instance given only the labelling guide and the case files**. This is disclosed as such in all results. If a human second labeller becomes available, their labels replace or add to these, and both agreement figures are reported.

## Out of scope

Live web lookups, real company registries, real payments, image forensics beyond logo-to-sender matching, and any judgement about a real organisation. These belong to Phase 2, after the competition.
