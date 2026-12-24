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
