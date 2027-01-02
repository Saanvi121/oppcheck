# Running Veriscope with a live LLM

The build workspace cannot call Gemini, so live runs happen on your machine with your own free key. Every response is cached in `logs/cache/`, so once you push it, anyone can reproduce your exact run offline, and the demo can run without internet.

## One-time setup

```bash
git clone https://github.com/Saanvi121/oppcheck
cd oppcheck
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev,gemini]"
cp .env.example .env               # Windows: copy .env.example .env
```

Open `.env` and paste your key after `GEMINI_API_KEY=` (get one free at aistudio.google.com/apikey). Never commit `.env`; it is git-ignored.

Check the install: `pytest -q` should show all tests passing.

## Switch to Gemini

In `config.yaml`, change `provider: mock` to `provider: gemini`.

Model names change often. In Google AI Studio, check that `gemini-flash-latest` and `gemini-flash-lite-latest` are available to you; if not, replace them in `config.yaml` with the Flash and Flash-Lite model IDs AI Studio shows.

## Runs to do now (Phase 3, dev split only)

```bash
git pull
python -m oppcheck.eval.run_eval --system agents --split dev       # about 10-15 minutes on the free tier
python -m oppcheck.eval.run_eval --system single-llm --split dev   # about 3-5 minutes
```

The rate limiter keeps you under the free-tier limit; just let it run. If it stops with a quota error, wait a few minutes and run the same command again: cached answers are reused, so it continues where it stopped.

## Send me the results

```bash
git checkout -b runs-dev-1
git add logs/runs logs/cache
git commit -m "Live dev runs: agents + single-LLM baseline (Gemini)"
git push -u origin runs-dev-1
```

Then tell me in chat. I will read the predictions and the raw LLM answers, fix the prompts, and log each change.

**Do not run `--split test`.** The test split is frozen for the single final evaluation in Phase 4.

## AI agents on the public site

Without an API key the site still gives a complete verdict for any message: known cases replay saved AI answers, and for
anything new the deterministic tool checks decide the AI steps (the page says so). To have all four agents read new
messages, add the key once:

1. In Streamlit Community Cloud, open the app → **Settings → Secrets** and paste:
   ```toml
   GEMINI_API_KEY = "your key from Google AI Studio"
   ```
   (`GOOGLE_API_KEY` or a `[gemini]` section with `api_key` also work.) If the key is wrong, the first check says
   "the Gemini key was rejected" and the tool checks give the verdict meanwhile; nothing waits or breaks.
2. Save. The app restarts and the **AI agents: Automatic** setting on Check an opportunity now calls the model for new
   messages, showing each agent's step as it finishes (a new message takes up to about a minute on the free tier).

Quota protection is automatic: a daily budget of 350 model calls (Gemini's free tier allows 500 a day; change it with
`VERISCOPE_DAILY_AI_CALLS`) and 15 new investigations per browser session. When either runs out the site falls back to
the tool checks and says so. Optional: also set `DEMO_PASSCODE = "..."` to require a passcode before any live call.

If the site shows an error right after new code was pushed, open share.streamlit.io → the app's ⋮ menu → **Reboot**: a hot redeploy can keep an older copy of the core module in memory.

Never put the key in the repository. Delete the secret (and the key in AI Studio) after the competition.

## Demo dry run

`pytest -q tests/test_demo_flow.py` clicks through the whole demo script against the real app in cached mode (14 checks, about 10 seconds). Run it before every rehearsal.

## Runtime data (v7)
- New AI answers produced while people use the app are written to `logs/runtime_cache/` (git-ignored), not to the
  committed `logs/cache/`, so fragments of students' own messages never end up in the repository. Evaluation runs
  still write to `logs/cache/`.
- `logs/reviews.jsonl` and `.streamlit/secrets.toml` are git-ignored. Review notes are stored with phone numbers and
  email addresses removed.
- `.streamlit/config.toml` caps uploads at 8 MB and hides server tracebacks (`showErrorDetails = "type"`).
- After a failed live AI call, new checks skip the live model for 5 minutes (circuit breaker) instead of retrying.
- The demo passcode (`DEMO_PASSCODE`) is still optional. Setting it on the public deployment stops anyone using up
  the daily AI allowance; that's the owner's choice.
