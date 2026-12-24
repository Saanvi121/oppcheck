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
