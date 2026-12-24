# Running OppCheck with a live LLM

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
