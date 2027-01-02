# Veriscope

**See beyond the promise.**

A multi-agent assistant that investigates suspicious internships, scholarships, competitions and courses for school students, and recommends **Proceed**, **Verify Further** or **Avoid**, with a confidence level and a cited evidence table.

Built for the National AI Olympiad (NAIO) 2026 Stage 2, Project 2: Fake Internship and Opportunity Detector.

> **Sandbox notice.** Every organisation, website, offer and person in this repository is fictional. Links are inactive. The system reads only supplied local files; it never contacts an organisation, moves money or submits documents.

## Status

Complete. **Results:** every Veriscope version beat a keyword baseline and a single-LLM baseline and caught every fake. Official frozen test (v3): macro-F1 0.73 vs 0.66 single LLM and 0.32 keyword. Final v4 on 24 independently written red-team cases: 0.91, with identical verdicts across formal English, informal English and Hinglish. On 24 reconstructions of real fakes debunked by PIB Fact Check (including Hindi in Devanagari script), the agents got 24/24, including 5/5 on a batch held out before any run (`docs/real_world.md`). Details and caveats: `docs/results.md`.

![Results](docs/figures/results_test.png)

**Read next:** `docs/results.md` · `docs/architecture.md` · `docs/risk_rubric.md` · `docs/evidence_report_v3.md` · `docs/demo_script.md` · `logs/experiment_log.md`

## Naming

Veriscope was developed under the working name `oppcheck`. The repository, the Python package (`oppcheck/`), run-folder
names and the frozen, versioned AI prompts keep that name on purpose: the saved AI answers are keyed on the exact prompt text,
and the official v3 results were produced with them. Everything a user sees is Veriscope.

## The website

- **Home**: an interactive investigation of a fictional advert (select each claim, break the advert down, compare the
  before and after), the real checker, how it works, the nine evaluation files and a sample report produced by the system.
- **Check an opportunity**: the investigation file, with the message marked line by line, the overall assessment, findings by
  category, verified information, unverified claims, warning signs with their sources, next steps, the agent steps that ran,
  and a printable report for a parent or teacher.
- **Behind the verdict**: every check the system runs, with its points, and how findings become a verdict.
- **Does it work?**, **Human review** and **About**.

## How it works

Four agents with deterministic tools, coordinated as a state machine:

1. **Claim Extractor**: pulls claims (organisation, fee, payee, deadline, contacts, logos, promises) with their source lines.
2. **Org Verifier**: checks claims against the sandbox registry; detects lookalike domains and logo/sender mismatches.
3. **Fee & Terms Analyst**: judges fees, payees and terms; adds a text classifier's score.
4. **Evidence Reviewer**: rejects uncited claims, finds conflicts, scores risk, and either sends work back (max 2 times), issues a verdict, or escalates to a human.

## Run the demo

**Live demo:** https://oppcheck.streamlit.app (the four agents run live on Gemini; fictional sandbox data only).


```bash
streamlit run app/streamlit_app.py
```

With **AI agents: Automatic** (the default) the app reuses saved Gemini answers from `logs/cache/` and calls the model live for anything new when a key is set (`docs/RUNNING.md`). Without a key, or with **Saved answers only**, it works offline: the deterministic tools give a complete verdict for new messages. The demo script is in `docs/demo_script.md`, and prepared evidence for live re-planning is in `data/demo/`.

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

Veriscope reports **risk indicators**, not accusations. It is a decision aid for students, parents and teachers, not a substitute for checking with a trusted adult before paying or sharing documents. AI assistance was used to build this project and is disclosed throughout.
