# Veriscope v7: quality audit and competition-readiness report

2 January 2027. Scope: the NAIO 2026 Stage 2 Project 2 brief ("Fake Internship and Opportunity Detector"), the
Foundation guidelines, the live app at https://oppcheck.streamlit.app, and this repository. All work is on branch
`v7-audit-cycle1`. It hasn't been merged to `main`, so the live app is unchanged.

## 1. Summary

Five independent reviewer agents looked at the project: a judge and methodology reviewer, an adversarial tester, a
QA/security/accessibility engineer, a student/designer/presenter, and a fresh final reviewer who hadn't seen any
of the work. They found one systemic weakness. The identity checks were strong, but the content checks were weak.
A message from an organisation's real address could advertise a stipend ten times the official one, "no interview",
or a guarantee the organisation says it never gives, and still get **Proceed**. Mentioning an organisation
("hosted at the Nexora office") was treated as claiming to be it. The final reviewer also found a parser bug that
dated back to v3: "Scholars 2027" was read as a ₹2,027 fee, which led to false accusations against genuine notices.

Three improvement cycles fixed these (methodology; UX and presentation; QA, security and accessibility). A fourth
round fixed what the final reviewer found. Each cycle followed the same loop: implement, run the tests, re-run
every evaluation set, then re-run the reviewers' own probes.

| Measure | Before the audit (v6) | After (v7) |
| --- | --- | --- |
| Tests | 109 | **156**, all passing |
| Adversarial tester's 52 probes with a clear expected verdict | 36 | **51** (the one left is a deliberate stricter call) |
| Judge's probes where a verified sender's false claim got Proceed | 6 | **0** |
| Final reviewer's 36 fresh probes | 32 | all 5 misses fixed and regression-tested |
| Genuine offers rejected, any evaluation set | 0% | 0% |
| Fakes waved through (Proceed), any evaluation set | 0% | 0% |
| Crashes on damaged or oversized uploads | 4 kinds | 0 |

Every v7 evaluation number is **post-hoc**. The only fair test is still the frozen v3 run (agents 0.73 macro-F1,
tools only 0.82), and the app and docs say so.

## 2. Original product and live app

The live app runs the same code as `main` (`e432295`). Comparing it control by control with the pre-redesign app
(`f49a0a5^`) found no lost functionality. Every old control has an equivalent: the sidebar paste fields are now the
intake form, "Live AI calls" is now the "AI agents" mode, and the agent trace is now "How this verdict was reached".
Preserved, and covered by the tests: the four agents and LangGraph flow, the citation-gated reviewer and send-back,
the Fit Check, the strictness slider, the parent/teacher report, human review, and the offline cached mode. Nothing
was deployed during testing. All app testing ran on local copies.

## 3. Findings, by severity

Full reports: `adversarial.md`, `judge_methodology.md`, `ux_presentation.md`, `qa_architecture.md` and
`final_review.md` in `docs/audit/`. The headline findings and their status:

| Severity | Finding | Status |
| --- | --- | --- |
| Critical | A verified sender launders any programme claim (J1/A1) | Fixed: record facts checked in plain code, rules 6 and 4b, cautions, a fee floor |
| Critical | A mention is treated as claiming identity (J2) | Fixed: identity, affiliation and incidental roles; different institutions with similar names are ignored |
| Critical | Amount parser invents fees ("Scholars 2027" → ₹2,027), from v3 on (final review) | Fixed, with regression tests |
| Critical | A re-plan without a key looks as if it forgot verified facts (P1) | Fixed: AI findings about the unchanged message carry over |
| High | Gmail impersonator with an official link gets Proceed (J3) | Fixed |
| High | Payment obfuscation: "dot/at" UPI, wallet numbers, Q.R., a "coordinator", gift cards, crypto, split, zero-width and full-width IDs (A2) | Fixed |
| High | Fuzzy guarantees: spaced, misspelt, "assured", "pakka", "every learner gets a job" (A3) | Fixed |
| High | Brand-plus-word lookalike domains (A4); non-ASCII domains treated as imitation (A6) | Fixed |
| High | Crashes and memory blow-ups on uploads (A5, Q1, Q3) | Fixed: pixel and page caps, OCR timeout, 8 MB limit, skip with a note |
| High | Confidence shows 100% and "safe" (A7, S3) | Fixed: coverage-aware confidence, shown in words |
| High | Stale verdict after editing the sender, subject or channel (Q2) | Fixed: the whole case is the key |
| High | Generic next steps (S2, J10) | Fixed: steps tied to the findings, plus a reporting route (1930, cybercrime.gov.in) |
| High | University claims and shortened links ignored (S1) | Fixed |
| High | Evidence table cut off; actions buried (D1, D2) | Fixed |
| High | "Investigate all claims" shows one claim (P2); demo script doesn't match the UI (P4); results framing (P3) | Fixed |
| Medium | Markdown injection from model or user text (Q4) | Fixed: escaped |
| Medium | Runtime AI cache in git, non-atomic writes, quota races (Q8, Q9, Q10) | Fixed: separate runtime cache, atomic writes, locked counter, circuit breaker, per-check errors |
| Medium | Review notes with personal data; secrets not ignored (Q6, Q7) | Fixed: both git-ignored, notes scrubbed |
| Medium | Contrast, focus loss, ARIA roles, slider focus (Q11–Q14) | Fixed |
| Medium | Judge constraints that change nothing: class, closed notice (J8) | Fixed in the Fit Check |
| Medium | Registry "never" statements not enforced (A11) | Fixed for channels; notices in prose still rely on the AI |
| Medium | Human review recorded but never shown (R21) | Fixed: the decision is shown above the verdict |
| Medium | Claims on the site go further than the behaviour (J9) | Fixed: About, hero, README, datasheet and results headline reworded |

## 4. What changed, cycle by cycle

- **Cycle 1, methodology.**
  - `oppcheck/tools/registry_facts.py` checks structured facts in `data/registry/index.yaml` in plain code: stipend,
    selection, guarantees, indexing, never-channels, later-than-official deadlines and prestige cautions.
  - The verifier tells identity from affiliation from a passing mention.
  - Rule 6: a concrete flag found by plain code blocks Proceed. Rule 7: sources that disagree mean at least Verify
    Further. Rule 8: a message too thin to assess goes to a person.
  - An unknown organisation is counted once, and self-stated reassurance earns no credit.
  - Confidence is capped by coverage, computed after the explanation prompt so saved answers still match.
- **Cycle 2, UX and presentation.**
  - Re-plan carry-over; a full claim tour; confidence in words.
  - Results reordered: why, next steps, fit, then findings. Full-width evidence table; send-backs highlighted.
  - Results page framed as v3 (fair) vs post-hoc; demo script rewritten against the real UI.
- **Cycle 3, QA, security and accessibility.**
  - Resource caps; hidden tracebacks; Markdown escaping; runtime cache out of git; a locked counter and a circuit
    breaker.
  - Contrast ≥ 4.5:1, focus and ARIA fixes, thresholds shown as used.
  - The human-review decision is shown; the page remembers the case across pages.
- **Cycle 4, the final reviewer's findings.**
  - Word-bounded amounts; fee context per clause; untraceable payments.
  - Normalised UPI IDs; softer guarantees; institutions with similar names; the channel inferred from the sender.

## 5. Testing and evaluation

- `pytest`: 156 passed. `tests/test_audit_v7.py` (47 tests) pins every fixed finding.
- Post-hoc re-runs, saved answers only (`scripts/eval_v7.py`). Macro-F1 unless marked:

| Set | Tools only v6 → v7 | Agents v6 → v7 |
| --- | --- | --- |
| Test (40), post-hoc | 0.89 → 0.92 | 0.94 → 0.94 |
| Red team (24), post-hoc | 0.81 → 0.91 | 0.91 → 0.95 |
| Development (20) | 0.80 → 0.80 | 0.94 → 1.00 |
| PIB real fakes (24), accuracy | 0.96 → 0.96 | 1.00 → 1.00 |
| Posters (6), accuracy | 0.83 → 1.00 | 1.00 → 1.00 |
| Disruption (15), tools only | 15/15 → 15/15 | |

- **Scenarios A–F, run end to end in the browser** (Playwright on a local copy):
  - Genuine Aster ₹200 fee: Proceed.
  - Changing the student's situation: the Fit Check changes, the safety verdict doesn't.
  - Fee raised to a UPI ID: Avoid, with 6 verified facts kept.
  - Copied logo: Avoid, with the reporting route.
  - RT13: the send-back is shown.
  - Human review: the decision is shown on return.
  - Hero tour: 7 of 7 claims.
  - Results framing.
- **Edge cases.**
  - Empty input and whitespace get a friendly error.
  - A 1×1000 PNG now peaks at about 150 MB of memory in 0.3 s; it used 2 GB before.
  - A 14,000 pt PDF page uses about 200 MB; a 5,000 pt page used 1 GB before.
  - Fake PDFs and decompression bombs are skipped with a note.
  - A Markdown image in a message renders as text and makes no request.
  - A 21k-character message is truncated, with a note.
- **Not tested:** a live run with the real Gemini key (the key exists only in Streamlit secrets), real concurrent
  load, and a screen reader.

## 6. Requirements matrix and scorecard

| Requirement (brief / guideline) | v6 | v7 | Evidence |
| --- | --- | --- | --- |
| Four agents, structured hand-offs, critic loop | F | F | `oppcheck/agents/`, RT13 send-back |
| Evidence table: source, claim, status, indicator | F/P | F | full-width table, columns in brief order |
| Only teacher-provided sources | P | P | local registry; real .gov.in controls in PIB set (documented exception) |
| Proceed / Verify Further / Avoid with confidence and reasons | P | F | coverage-aware confidence in words, specific reasons |
| Genuine small fee | F | F | C003 Proceed; "Scholars 2027" bug fixed |
| Copied logo | F | F | C011 Avoid |
| One-character domain | F | F | plus name-plus-word lookalikes |
| Sources disagree on the deadline | P | F | rule 7; record deadline check |
| Risk rubric | F/IE | F | `docs/risk_rubric.md` v7, Behind the verdict page tested against the code |
| Evidence and citation report | F | F | downloadable report |
| Adversarial set and escalation checklist | P | P | red team, 3 audit probe sets; the checklist is still fixed per case |
| Success criteria defined first; baselines; quantitative measures | F | F | `docs/problem.md`, baselines, metrics |
| ≥12 cases across normal, disruption, adversarial | F | F | 60 + 24 + 24 + 6 + 15 |
| Experiment log | F | F | `logs/experiment_log.md` |
| Human approval control | S | P | decision shown above the verdict; not an approval gate |
| Explainability | P | F | plain reasons, no classifier filler |
| Privacy | P | F | runtime cache and reviews out of git, notes scrubbed, About reworded |
| Fairness to small organisations | P | F | unknown counted once; mentions aren't identity |
| Prompt-injection handling | P | F | wider patterns, tested |
| Live re-planning with a judge's constraint | P | F | carry-over; class and closed notices |
| Safety boundary | F/P | F/P | never contacts anything; real gov domains documented |

Scores are out of 10. The first column is the independent final reviewer's, given before the cycle 4 fixes. The
second is mine after them, with the evidence for each.

| Area | Reviewer | Now | Evidence |
| --- | --- | --- | --- |
| Problem understanding | 8 | 8 | success criteria set first; brief challenges all covered |
| Multi-agent design | 6 | 7 | clear roles and citation loop; the critic still sends back only for citation failures |
| Evidence and verification | 6 | 7 | plain-code record checks with line citations; prose notices still need the AI |
| Verdict calibration | 6 | 7 | 0 false rejections; all reviewer probes pass except one deliberate call; matching still rule-based |
| Evaluation rigour | 6 | 7 | frozen v3 kept as the headline; every later number labelled post-hoc; no new held-out set |
| UX | 7 | 8 | actions first, no 100%, state kept across pages, verified by screenshots |
| Responsible AI and safety | 7 | 8 | privacy fixes, escaping, resource caps, reporting route; passcode still optional |
| Presentation readiness | 7 | 8 | script matches the UI; the strongest moments are reachable in one click |
| Code quality | 7 | 7 | 156 tests; some rules are long regex lists |

## 7. What's left, and what I'd do next

1. **Pattern lists.** Payment and guarantee detection is broader but still pattern-based. The next step is a small
   classifier trained on the audit probes, kept as a second opinion beside the rules.
2. **Registry prose.** Notices like "Aster does not sell lab kits" are checked only by the AI agent unless they are
   turned into structured facts. Adding a `sells: []` fact is quick.
3. **No fresh held-out set.** A new independent set of about 20 cases would give an honest number for v7.
4. **The critic loop.** It still sends work back only for citation failures. A content send-back ("resolve this
   conflict") was designed but not built.
5. **Deployment choices for the owner.** Set `DEMO_PASSCODE` on the public app. Merge `v7-audit-cycle1` to `main`
   and reboot the app in Streamlit Cloud. After the merge, the first live checks will call Gemini for steps whose
   inputs changed, which uses some of the daily allowance.
6. **Known disagreement.** Cash handed to "my assistant" at a school gate is Avoid. The tester expected Verify
   Further; v7 treats money to a person as a concrete warning sign.
