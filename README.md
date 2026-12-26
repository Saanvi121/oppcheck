# OppCheck

A multi-agent assistant that investigates suspicious internships, scholarships, competitions and courses for school students, and recommends **Proceed**, **Verify Further** or **Avoid**, with a confidence level and a cited evidence table.

Built for the National AI Olympiad (NAIO) 2026 Stage 2, Project 2: Fake Internship and Opportunity Detector.

> **Sandbox notice.** Every organisation, website, offer and person in this repository is fictional. Links are inactive. The system reads only supplied local files; it never contacts an organisation, moves money or submits documents.

## Status

Complete. **Results:** every OppCheck version beat a keyword baseline and a single-LLM baseline and caught every fake. Official frozen test (v3): macro-F1 0.73 vs 0.66 single LLM and 0.32 keyword. Final v4 on 24 independently written red-team cases: 0.91, with identical verdicts across formal English, informal English and Hinglish. On 24 reconstructions of real fakes debunked by PIB Fact Check (including Hindi in Devanagari script), the agents got 24/24, including 5/5 on a batch held out before any run (`docs/real_world.md`). Details and caveats: `docs/results.md`.

![Results](docs/figures/results_test.png)

**Read next:** `docs/results.md` · `docs/architecture.md` · `docs/risk_rubric.md` · `docs/evidence_report_v3.md` · `docs/demo_script.md` · `logs/experiment_log.md`

## How it works

Four agents with deterministic tools, coordinated as a state machine:

1. **Claim Extractor**: pulls claims (organisation, fee, payee, deadline, contacts, logos, promises) with their source lines.
2. **Org Verifier**: checks claims against the sandbox registry; detects lookalike domains and logo/sender mismatches.
3. **Fee & Terms Analyst**: judges fees, payees and terms; adds a text classifier's score.
4. **Evidence Reviewer**: rejects uncited claims, finds conflicts, scores risk, and either sends work back (max 2 times), issues a verdict, or escalates to a human.

## Run the demo

**Live demo:** https://oppcheck.streamlit.app (cached mode, fictional sandbox data only).


```bash
streamlit run app/streamlit_app.py
```

Live AI calls are off by default: the app replays saved Gemini answers from `logs/cache/`, so it works with no internet or key. The demo script is in `docs/demo_script.md`, and prepared evidence for live re-planning is in `data/demo/`.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,gemini]"
cp .env.example .env   # then add your free Gemini key
pytest -q              # tests use a mock LLM: no key or network needed
```

Set `llm.provider` in `config.yaml` to `gemini` (or `groq`) for live runs.

## Repository layout

```
oppcheck/      Python package: llm client, agents/, tools/, baseline/, eval/
app/           Streamlit demo
prompts/       Versioned agent prompts
data/          cases/ (fictional offers), registry/ (fictional organisations), public/ (classifier data, not committed)
logs/          experiment_log.md and run records
docs/          problem definition, architecture, specs, responsible AI
tests/         unit and safety tests
```

## Responsible use

OppCheck reports **risk indicators**, not accusations. It is a decision aid for students, parents and teachers, not a substitute for checking with a trusted adult before paying or sharing documents. AI assistance was used to build this project and is disclosed throughout.
