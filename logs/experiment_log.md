# Experiment log

Every change that affects results gets an entry: what changed, why, what happened, and what's next. Failures stay in. Run files referenced here live in `logs/runs/`.

Entry format:

```
## YYYY-MM-DD · short title
- Change:
- Why:
- Setup: provider / model / prompt version / config hash / data split
- Result:
- Next:
```

---

## 2026-12-24 · Project setup (Phase 0)
- Change: Repo scaffolded. One LLM interface with mock, Gemini and Groq backends; disk cache; rate limiter (8 requests/min); offline mode for the demo; per-call logging.
- Why: Free tiers allow roughly 5–15 requests a minute, so caching and rate limiting are needed for repeatable evaluation runs. The mock backend lets tests run with no key and no network.
- Setup: Python 3.11+, temperature 0, `config.yaml` v1.
- Result: 6 tests pass, including a safety test that fails if any tool imports a networking library.
- Next: Phase 1, building the fictional registry and the case pack.

## 2026-12-24 · Dataset v1 built (Phase 1)
- Change: Registry of 12 fictional organisations; 60 cases written (20 genuine, 25 fake, 15 ambiguous); labelling guide; build script that shuffles (seed 2027), strips labels, splits 20 dev / 40 test and writes a SHA-256 freeze manifest.
- Why: The brief requires a documented fictional dataset; neutral ids and label-free case files stop labels leaking into the pipeline.
- Setup: `scripts/build_cases.py`; blind sample of 20 (seed 7) given to a separate AI instance with only the guide, registry and cases.
- Result: Blind agreement 19/20 (95%), Cohen's kappa 0.92. One disagreement (C057, consultant reselling Veridian seats): blind label Avoid was better supported by the guide, so the reference label was changed from Verify Further to Avoid before freezing. Final labels: 20 Proceed, 14 Verify Further, 26 Avoid.
- Failure noted: the reference labels were softer than the guide on intermediaries that contradict the registry. Checked C001 for consistency; kept as Verify Further (service, not impersonation or a false guarantee).
- Blocked: Kaggle and Hugging Face are not reachable from the build workspace; the public classifier dataset moves to Phase 2 and is downloaded on Saurabh's machine.
- Next: Gate 1 review of 10 random cases by Saurabh, then Phase 2 (baseline, tools, classifier).

## 2026-12-24 · Dataset aligned with the brief (Gate 1)
- Change: Added registration documents for 4 organisations (forms, applicant guide, programme terms); added the brief's five-advert scenario for one fictional student; tagged hidden-fee cases.
- Why: The brief names "websites, notices and registration documents" as the evidence and describes one student receiving five adverts. Both were implicit; now they are explicit and checkable.
- Result: No case file or test label changed; the freeze test still passes. Saurabh approved the Gate 1 sample on the condition that the cases follow the brief.
- Next: Mentor approval of the dataset (pending); Phase 2.

## 2026-12-24 · Keyword baseline on dev (Phase 2)
- Change: `keyword-baseline-v1`: Avoid if the message mentions money or pressure words, otherwise Proceed. Never says Verify Further and ignores the sender.
- Setup: dev split (20 cases), run `logs/runs/20261224-192121_keyword-baseline-v1_dev`.
- Result: accuracy 0.40, macro-F1 0.25; it labelled 6 of the 7 genuine offers Avoid (false-alarm rate 86%); 87.5% of fakes were not waved through.
- Reading: the baseline fails exactly where the brief says a good system must not: it treats every fee, urgency or "congratulations" as fraud.
- Next: a second, stronger baseline (one LLM prompt with no tools or reviewer) so the comparison also shows what the multi-agent design adds over a single chatbot.

## 2026-12-24 · Deterministic tools (Phase 2)
- Change: tools for registry lookup, domains (official, one-character lookalike, other ending, hyphen, lookalike characters, subdomain trick), sender type, payments and payee type, logo-to-sender match, deadline conflicts, sensitive data requests, citation checking.
- Failures found on the dev sanity check and fixed: (1) stipends and prizes were read as fees ("Stipend Rs 5,000. No fees."); (2) a crossed-out price was taken as the fee; (3) a payee on the line after the fee ("Pay via the QR code") was missed; (4) no detection of Aadhaar, bank-detail or OTP requests.
- Result: 34 tests pass. Tool unit tests use their own made-up inputs, not frozen test cases.
- Blocked: classifier training waits for the public CSV (Kaggle file storage host still blocked).

## 2026-12-24 · Scam-text classifier and domain shift (Phase 2)
- Change: TF-IDF + logistic regression (class-balanced) trained on the public fake job postings dataset (17,880 rows, 4.8% fraudulent; 1,814 duplicate texts dropped). 5-fold CV over C and n-gram range, scored by average precision.
- Result on public held-out data: ROC-AUC 0.967, average precision 0.865, fraud precision 0.84 / recall 0.80.
- Result on OUR dev cases: ROC-AUC 0.50 for Avoid vs Proceed. Mean p(fraud) is about 0.13-0.14 for every label. The signal does not transfer: the model learned the style of long US job adverts, not short Indian student messages.
- Decision: keep it as one documented indicator with a low weight in the risk score; the deterministic tools and agents carry the decision. Phase 4 ablation ("no classifier") will show its real contribution, and the report states this limitation plainly.
- Lesson for the write-up: high accuracy on a public benchmark says little about a different population. This is the domain-shift risk the datasheet flagged.

## 2026-12-24 · Agent pipeline v1, tools-only run on dev (Phase 3)
- Change: four agents with structured hand-offs (Claim, Evidence, SendBack, Verdict) in a LangGraph state machine: extract -> verify -> fees -> review, with the reviewer able to send work back to the verifier or fee analyst (max 2 rounds). Prompts v1 for each agent plus a single-prompt baseline.
- Scoring rule v1: base 25 + evidence points, clamped 0-100; Proceed < 30, Avoid > 65. Hard rules: personal payment from an unofficial sender, imitation domains, and ID/bank details by unsafe channel force Avoid; a verified organisation cannot be rated Avoid on fees or tone alone.
- Design choice: deterministic tools produce a complete verdict even if the LLM fails or is offline; the LLM adds claims, registry comparisons, terms judgements and plain-language reasons. Any LLM finding whose citation does not hold carries no points and triggers a send-back.
- Result (tools only, no LLM, dev 20): accuracy 0.85, macro-F1 0.80, false alarms on genuine offers 0%, fakes not waved through 100%. Versus keyword baseline: macro-F1 0.25 -> 0.80; false alarms 86% -> 0%. Run: `logs/runs/20261224-195320_oppcheck-tools-only_dev`.
- Errors: 3 Verify Further cases predicted Proceed (pay-to-publish journal C004; 48-hour payment demand that contradicts the registry's 7-day window C032; coaching centre charging to fill a free application C001). All need reading judgement; left for the LLM layer rather than adding case-specific rules.
- Tests: 41 pass, including a mock-LLM send-back loop (bad citation -> send back -> corrected -> verdict) and the cap on send-backs.
- Next: live Gemini runs on dev (agents and single-LLM baseline) on Saurabh's machine, see docs/RUNNING.md.
