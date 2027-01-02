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

## 2026-12-25 · First live Gemini runs on dev (Phase 3)
- Setup: Gemini free tier, `gemini-3.5-flash-lite` for all agents, temperature 0, 8 requests/min. Key read from a local file, never printed; `.env` is git-ignored.
- Failure 1: the Reviewer first used `gemini-3.5-flash`, which spent ~75 s per answer thinking; a 20-case run would have taken 50+ minutes. The Reviewer only writes explanations from the evidence table, so it moved to the fast model.
- Run v1 (`20261225-072956`): accuracy 0.85, macro-F1 0.80. Same score as tools only, but different errors: 2 Verify Further cases pushed to Avoid, 1 to Proceed.
- Diagnosis from the full evidence tables:
  1. Bug: LLM-extracted "data_request" claims (e.g. "send a link to your project", C042) were scored as identity/bank-detail requests. Fix: only the deterministic detector can raise the sensitive-data indicator.
  2. Reasoning gap (C001): the verifier applied "the Department never collects fees" to a coaching centre's own service charge. Fix in verifier prompt v2: registry contradictions apply to claims made as the organisation; a third party's own paid service is not contradicted by the organisation's no-fee rule, unless it claims something the registry rules out (selling seats, guarantees, being authorised).
  3. Missing outcome (C004): no way to flag registry lines that undercut the offer's promises. Fix in v2: a "caution" result (+15), e.g. "not indexed", "most applicants accepted", "not affiliated".
- Run v2 (`20261225-074023`): still 0.80; C001 moved to just under the threshold (score 27), C032's 48-hour demand was flagged as caution.
- Failure 2, scoring: every registry-confirmed fact subtracted 5 points on top of the official-sender credit, which double-counts. Fix: confirmations stay in the evidence table at 0 points.
- Run v3 (`20261225-074526`, re-scored from cached answers, no new API calls): **accuracy 0.95, macro-F1 0.94, false alarms 0%, fakes not waved through 100%.** Remaining error: C004 (pay-to-publish journal) predicted Proceed; the verifier did not use "caution". Left as an honest error rather than adding a case-specific rule.
- Caveat: prompt v2 and the scoring change were tuned on the dev split, so dev numbers are optimistic. The frozen test split gives the real estimate in Phase 4.

## 2026-12-25 · Single-LLM baseline on dev (Phase 3)
- First attempt used `gemini-3.5-flash` (resolves to gemini-3.6-flash): the free tier allows only 20 requests a day for it, and the run stopped at 15/20 with a 429 quota error. Incomplete run discarded.
- Decision: run the baseline on the same model as the agents (`gemini-3.5-flash-lite`). This is the fairer design: the only difference between the two systems is the multi-agent architecture.
- Result (`single-llm-gemini_dev`): accuracy 0.75, macro-F1 0.57, false alarms 0%, fakes caught 100%, but **0 of 5 Verify Further cases right** (2 called Proceed, 3 called Avoid). A single prompt collapses the middle category; the agent pipeline gets 4 of 5.

| System (dev, 20 cases) | Macro-F1 | False alarms | Fakes caught | Verify Further correct |
| --- | --- | --- | --- | --- |
| Keyword baseline | 0.25 | 86% | 88% | 0/5 |
| Single LLM (same model) | 0.57 | 0% | 100% | 0/5 |
| OppCheck tools only | 0.80 | 0% | 100% | 2/5 |
| OppCheck agents (v3) | 0.94 | 0% | 100% | 4/5 |

## 2026-12-25 · FROZEN TEST RUN, v3 (Phase 4) — official result
- Code: commit `9aa397b` (v3). Ablation systems were committed before the run (`68fecab`).
- Incident: the first agents run crashed when the LLM wrote a line number as "L2". Fixed with lenient line parsing (`to_line`) in all agents, committed as `9aa397b`, crashed partial run deleted, rerun with cached answers. This changes parsing only, not judgement.
- Results on the 40 frozen test cases:

| System (test, 40 cases) | Accuracy | Macro-F1 | False alarms on genuine | Fakes not waved through | Verify Further correct |
| --- | --- | --- | --- | --- | --- |
| Keyword baseline | 0.50 | 0.32 | 77% | 94% | 0/9 |
| Single LLM (same model) | 0.80 | 0.66 | 0% | 100% | 1/9 |
| OppCheck tools only | 0.88 | 0.82 | 0% | 100% | 4/9 |
| **OppCheck agents v3** | 0.80 | **0.73** | 8% (1 of 13) | 100% | 3/9 |
| Agents, no reviewer loop | 0.80 | 0.73 | 8% | 100% | 3/9 |
| Agents, no classifier | 0.80 | 0.74 | 8% | 100% | 3/9 |

- Honest reading: the agents beat both baselines but did WORSE than tools alone on test (0.73 vs 0.82). The dev score of 0.94 was optimistic because prompt v2 and the scoring rule were tuned on dev. The reviewer's send-back loop never triggered on test (identical scores without it), and the classifier slightly hurt (0.74 without it).
- Failure analysis (8 agent errors; 5 Verify Further cases pushed to Avoid, 1 genuine to Avoid, 1 genuine to Verify Further, 1 Verify Further to Proceed):
  1. Unchecked LLM claims: the reviewer verified the registry side of a citation but not the message side; an LLM claim about a date that is not in the message (C054) became a contradiction.
  2. Double counting: one fact scored up to three times (C012: registry contradiction +30, fee mismatch +20, disproportionate fee +15 for the same ₹2,000 vs ₹200; C060: the Gmail sender scored by the tool and again by the LLM).
  3. Unregistered organisations: a hackathon's own payment page scored as an "unofficial site" (+35) (C007); a school's internal earlier deadline read as contradicting the trust's deadline (C019, the false alarm).
- These fixes became v4 (commit `daf06f5`), designed only from test errors. v3's test numbers stay the official result; v4's test numbers will be reported as post-hoc and optimistic.

## 2026-12-25 · Sensitivity analysis, v3 on test
- Re-scored the frozen v3 evidence offline. ±20% on each of the three largest weights changes at most 1 of 40 verdicts; fakes caught stays 100% in every setting; macro-F1 ranges 0.68–0.78 across a 5×5 threshold grid. Full tables: `docs/sensitivity_v3_test.md`.
- Bug found in my own tooling: a symlink created inside the v3 worktree's existing cache folder instead of replacing it, so the first sensitivity attempts hit missing answers. Fixed; no data was lost.

## 2026-12-25 · Independent red-team and fairness set
- 24 cases written blind by a separate AI instance that saw only the registry and labelling guide (no code, prompts or project discussion): 15 adversarial (prefix-domain trick `nexoratech.in.offer-letters.com`, "rn" for "m", UPI ID split across lines in an attachment, Hinglish prompt injection, forged exact sender asking for OTP, genuine offers with typos and urgency) and 3 offers × 3 language styles (formal, informal, Hinglish) for fairness.
- Tools only, red team: macro-F1 0.53, false alarms 0%, fakes not waved through 100% (v3 and v4 identical).
- Blocked: the Gemini free tier allows 500 requests/day for gemini-3.5-flash-lite; today's runs used them all. Agent and single-LLM red-team runs, and v4 runs, resume after the daily reset. To keep the red team a clean held-out set for v4, I have not looked at per-case red-team results.

## 2026-12-25 · Demo app (Phase 5)
- Streamlit app: Ananya's five-advert inbox, dataset and red-team cases, paste-your-own; agent trace; verdict card; evidence table; "Add new evidence" with a before/after diff; strictness slider; human-review tab with escalation checklist (decisions saved to `logs/reviews.jsonl`, no personal data); results tab built from `logs/runs`.
- Cached mode by default (no internet or key needed); any missing cached answer degrades to tools-only for that step and is shown on screen.
- Privacy: Streamlit usage statistics switched off in `.streamlit/config.toml`.
- Bugs found by looking at the app (fixed in v4, logged as post-test since they were seen on test case C003): (1) "the fee is waived for students of government schools" was read as "paid through the school"; school payment now needs a phrase such as "through your school". (2) "payable on the portal" counted as an unclear channel even when the message links to the official portal; now treated as the official channel. (3) The fallback explanation repeated "matches official domain" twice; now plain-language and de-duplicated.
- Added: "I already paid" handling, where next steps switch to damage limitation (tell a parent, contact the bank or UPI app, keep evidence).
- 47 tests pass, including Streamlit AppTest smoke tests.

## 2026-12-25 · Evidence and citation report (v3)
- `docs/evidence_report_v3.md`: the brief's five adverts replayed from the frozen v3 run's cached answers. 5/5 correct (two genuine Proceed, three fakes Avoid), each with its full evidence table and the exact registry or message line behind every citation.

## 2026-12-25 · Poster and screenshot input (beyond the brief)
- Local OCR (Tesseract, English + Hindi; nothing leaves the computer). Images with OCR confidence < 60 add `image_text_unclear` and go to human review.
- Test set: 6 fictional posters (`scripts/make_posters.py`), including rotated+noisy, small-text, low-contrast and Hinglish versions. OCR character error rate 0% on five, 18% on the rotated+noisy one (confidence 58, correctly flagged unclear). First renders cut off long titles at the image edge; fixed in the renderer.
- New `posters` split in the harness. Tools only: macro-F1 0.51 before the v4 rule below, 0.78 after; false alarms 0%, fakes caught 100%.

## 2026-12-25 · v4 additions found while testing posters (before any v4 red-team run)
- Fairness failure: an unknown astronomy camp with a fee on its own site scored Avoid (71) purely from stacked "unknown" signals, contradicting the labelling guide. Added hard rule 5: without a concrete red flag, at most Verify Further.
- Consequence check on dev (tools only): rule 5 alone dropped dev macro-F1 0.80 → 0.75, because a "GUARANTEED scholarship" fake (C020) had no concrete flag without the LLM. Added a deterministic `guaranteed_outcome` detector (with negation handling), which restores 0.80.
- Double counting: a fee line borrowing the UPI ID from the next line, plus that next line, counted the same payment twice (+45 ×2). Each UPI ID is now counted once.
- 51 tests pass.

## 2026-12-25 · Red team, fairness and v4 runs (Phase 4, after the quota reset)
- v3 on the red team (frozen code, worktree): agents macro-F1 0.76, single LLM 0.65, tools only 0.53; all 0% false alarms, 100% fakes caught.
- v4 (final code, commit `f0ce8d3`): red team **0.91** (Verify Further 6/7, adversarial 13/15); dev 0.94; posters 6/6; test (post-hoc) 0.94 with 9/9 Verify Further.
- Fairness (3 offers × formal / informal / Hinglish): v4 gives identical, correct verdicts on all nine. The keyword baseline was inconsistent across styles; the single LLM and agents v3 rated the unknown astronomy camp Avoid in every style.
- Housekeeping: the earlier "tools v4" red-team run predated rule 5; kept as `_v4-pre-rule5` and rerun (0.81).
- Disclosure: before v4, I had read the red-team writer's one-line case summaries (not results). Poster P06, which exposed the rule-5 gap, resembles red-team case FV2, so the red team is not fully independent for rule 5.
- Trade-off seen: rule 5 moved one fake on test (C059, SMS typing job with a ₹450 fee) from Avoid to Verify Further. Still not waved through.
- Total live LLM calls across the project: about 700, all on the free tier.

## 2026-12-26 · Hosting preparation
- Added `requirements.txt` (scikit-learn and numpy pinned to the classifier's training versions) and `packages.txt` (Tesseract with English and Hindi) for Streamlit Community Cloud; verified with a clean virtual environment.
- Bug found while preparing to host: with no API key present (as on a public host), creating the Gemini client failed and the app silently dropped to tools-only, ignoring the cached AI answers. Cached mode now uses a replay-only backend that needs no key; live mode without a key falls back to cached answers. Test added (52 pass).
- Replaced the deprecated `use_container_width` option.

## 2026-12-26 · Public demo
- Deployed to https://oppcheck.streamlit.app (Streamlit Community Cloud, Python 3.13, no secrets: cached mode only). Checked in the browser: Aster offer → Proceed (risk 0) with cached AI reasons; poster P01 → OCR confidence 94 on the cloud, verdict Avoid (risk 100).
- Privacy wording fixed: the app said uploaded images are read "on this computer", which is untrue on the hosted version. It now says the image is read by the app's own OCR, never sent to an AI service, and not stored, and warns against uploading real personal documents.

## 2026-12-26 · Audit against the brief; disruption suite; Fit Check (v5)
- Audit: every brief challenge passes on v4 (small genuine fee ×2 Proceed; copied logo ×2, one-character domains ×7 Avoid; deadline conflict Verify Further). Gaps found: no evaluated "disruption" category (guideline 6); judges' constraints that are not new evidence (budget, date, travel) had no re-planning path and there was no deadline-passed check; the critic loop fires rarely (3 of 84 cases: FV1b, FV2a, RT13, all fee-analyst citation failures, each corrected on re-check).
- Fit Check: deterministic stage after the safety verdict (official deadline vs today, fee vs the student's limit with waiver hint, travel). Never changes the safety label. App panel "Student's situation" re-plans instantly.
- Disruption suite: 15 scenarios. Tools only first run 13/15. Failures: D01 (UPI demand as a follow-up inside a thread from an official sender → only Verify Further, because hard rule 1 required an unofficial sender) and D02 (deadline conflict missed: "Apply … by 25 February" not recognised as a deadline). v5 fixes: personal-payment rule unconditional (matches the labelling guide); conflict detector reads "apply/register/submit … by/before <date>".
- Regression check, tools only v5: dev 0.80, posters 0.78, red team 0.81, test 0.89 (unchanged). Agents v5: disruption 15/15; dev 0.94, red team 0.91, posters 6/6, test 0.94 (unchanged from v4).

## 2026-12-26 · Demo hardening
- Mentor approved the dataset (recorded in the datasheet).
- `tests/test_demo_flow.py`: 14 end-to-end checks that follow the demo script in the real app (Ananya's five adverts, critic send-back on RT13, new-evidence re-plan Proceed → Avoid, budget and date constraints, strictness, paste-your-own, poster, human review, results tab).
- Bug found by the dry run: "Paste your own" used a form, so typed text only applied after clicking "Use this offer"; pressing Investigate directly checked the placeholder. Form removed; typed text now applies immediately.
- Live mode on the public demo: requires the API key and a passcode set as Streamlit secrets, compared in constant time; capped at 15 live investigations per session. 69 tests pass.

## 2026-12-26 · v6: real-world check (PIB Fact Check) and Devanagari Hindi
- Researched student-targeted fakes debunked by PIB Fact Check (laptop schemes, scholarships, the MSME/MCA internship, a CBSE fee site, recruitment-fee sites). Wrote 15 fakes and 4 controls in our own words; domains defanged to .example (`data/real_world/`, sources in labels.csv).
- First run (tools): 2 fakes rated only Verify Further (CBSE, GKRA) and one Hindi control falsely flagged Avoid (the Hindi warning "न भेजें" was read as a request).
- Fixes: government claim through a non-.gov.in/.nic.in channel (+35, counted as concrete); Devanagari fee, data, urgency, guarantee, channel and negation words. Dev set: 19/19 after the fixes; this is development, not a test.
- Held-out: wrote H01–H05 from other debunks, hashed and committed them (900450f), committed the frozen rules, then ran once. Tools 4/5 (H03 → Verify Further; not tuned). Agents 5/5.
- Full split: agents 24/24, tools 23/24, single LLM 20/24 (all 4 controls Proceed), keyword 13/24 (7 fakes Proceed). About 100 live calls.
- Regression: dev, test (post-hoc), red-team, posters and disruption are unchanged for both tools and agents. App: new "Real fake (PIB-debunked)" source with a link to each debunk. 75 tests pass.

## 2026-12-26 · Design pass: "the examined letter"
- The offer is now shown as a sheet of paper with line numbers. Every line an agent cited is marked in the margin (red = serious warning sign, amber = needs checking, green = matches the official record), with the reason in plain words under it. The verdict is a stamp with a plain instruction, plus a risk meter showing the Proceed / Verify further / Avoid bands.
- Theme: ink navy on cool grey paper, Public Sans for the interface, Source Serif for the letter. Sidebar reordered (offer first, settings after); quieter safety note; emoji removed.
- Results tab rebuilt: one row per system per evaluation set (official v3 runs marked as such), a single bar chart with the agents highlighted, and plain system names. The old chart added duplicate runs together.
- Bug found while redesigning: the reviewer model could write next steps that contradict the verdict (a Proceed showing "Do not pay or share documents yet"). Model-written steps that conflict with the label are now replaced by the reviewed steps for that label. Labels and scores are unchanged. 76 tests pass.

## 2026-12-30 · Parent/teacher report, keep-awake job
- New "Download report for a parent or teacher" button: one self-contained HTML page with the verdict stamp, reasons, next steps, the marked-up message and the evidence in plain wording ("line 4", not "message L4"). Prints cleanly to A4 or PDF. Message text is HTML-escaped (tested).
- Found on the live app: Streamlit Community Cloud had put the demo to sleep after inactivity, so a judge opening the link cold would see a "wake up" page and wait about a minute. Added `.github/workflows/keep-awake.yml`, which opens the app every 6 hours and clicks the wake button if needed.
- Avoid verdicts no longer accept model-written steps containing "yet" ("do not pay yet" implies paying later is fine). 77 tests pass.

- Phone layout: once there is a verdict, it is shown above the message on narrow screens (columns stack on phones, so the answer was below the whole letter). Tighter gutters on phones. Fit Check sources now read "attachment terms.md, line 9" instead of a file path.

## 2027-01-02 · Rebrand to Veriscope and full redesign
- New identity: Veriscope ("See beyond the promise"). Dark investigative theme: obsidian surfaces, fine grid, monochrome line work, lime (#C8F15A) only for actions, selection and scanning; orange for concerns, green for verified facts, neutral light for "needs checking". Space Grotesk headings, Inter body. Tokens in `app/theme.py` and `.streamlit/config.toml`.
- Multipage app with top navigation: Home, Behind the verdict, Does it work?, Human review, About, Check an opportunity. Each page is its own file in `app/views/`; all existing controls and flows preserved.
- Home: an interactive investigation of a fictional advert (7 data-driven claims; hover and select either the claim or its note; connecting line; forensic line-art breakdown with a scan; aligned compare slider; explored tracking; summary once all are explored, labelled illustrative). Built with Streamlit components v2 (in-page, no iframe). Keyboard and reduced-motion support; tap-based on phones. Then the real checker (sends pasted text to the real pipeline), how it works, the nine evaluation files, a sample report that is real output on fictional case C011, why it matters, final call to action, footer.
- Behind the verdict: nine categories built from the real indicators, with points from the risk rubric; a test fails if the code emits an indicator the page doesn't explain or the page lists one the code doesn't run. This found one the page was missing (`documents_via_official_portal`). Scoring, hard rules, rule 5, missing information, citation checks, confidence (explicitly not a probability), human review triggers and what Veriscope does not check.
- Check an opportunity: investigation-file header, message with line-by-line margin marks (sticky on desktop), overall assessment, findings by category, warning signs / unverified / verified with where each was found and which registry line was checked, the agent steps that actually ran, session history. Printable report now uses a light palette of the same design system.
- Kept the working name `oppcheck` for the repository, package, run folders and frozen prompts (the saved AI answers are keyed on prompt text). 91 tests pass, including 14 new Veriscope tests.

## 2027-01-02 · Intake takes everything; AI agents run for real on new messages
- One intake (`app/intake.py`, `demo.build_case`) on the home page and Check an opportunity: the message, where it arrived, sender, sender's name, subject, links (plus any found in the text), logos, and any number of screenshots, posters, PDFs and text files. Images are read with OCR; a screenshot becomes the message if nothing is typed; PDFs are read from their text layer, or rendered and read with OCR when scanned. Every file becomes a document the agents read and cite. New channels: website, other.
- Test: a clean-looking message whose payment demand is only in an attached PDF offer letter is now Avoid (personal payment found in the attachment).
- AI agents: new "Automatic" mode (saved answers first, then the live model for anything new, within a daily budget of 350 calls and 15 new investigations per session) replaces the passcode toggle. Without a key the site says the agents are offline and the tool checks decide the AI steps. Progress is now real: the pipeline is streamed and each agent's step is shown as it finishes. 106 tests pass.

- Key pickup: the app now reads the Gemini key straight from Streamlit secrets (several common names accepted), fails fast on a rejected key or missing model instead of retrying for minutes, stops calling the model for the rest of a check after a failure, and tells the student why in plain words. Tested with a working and a wrong key through AppTest secrets.

- 2 Jan: Gemini key added to Streamlit secrets. Verified on the public site: a brand-new message ran all four agents live (4 AI calls), verdict Avoid. A hot redeploy had left an old core module loaded (AttributeError); fixed by a reboot and made the page tolerant of it.

## 2027-01-02 · v7 audit: four reviewers, three improvement cycles
- Reviewers (independent agents): judge/methodology, adversarial tester (57 probes), QA/security/accessibility, student/designer/presenter, and a fresh final reviewer. Reports in `docs/audit/`; summary and scorecard in `docs/audit_report.md`.
- Cycle 1, methodology: structured facts in the registry (stipend, selection, guarantees, indexing, never-channels, cautions) checked by `oppcheck/tools/registry_facts.py`; identity vs affiliation vs incidental mention; impersonation with an official link; rules 6–8; unknown organisation counted once; self-stated terms earn no credit; coverage-aware confidence (computed after the explanation prompt so saved answers still match); specific next steps with a reporting route; payment, guarantee, domain and injection detectors widened; unreadable uploads skipped instead of crashing.
- Cycle 2, UX/presentation: re-planning keeps AI findings about the unchanged message; Investigate all claims tours all seven; confidence in words, no "100%", Proceed no longer says "safe"; result reordered (why → next steps → fit → findings), full-width evidence table; send-back emphasised; university-affiliation and link-shortener checks; results page frames v3 vs post-hoc; demo script rewritten against the real UI; About and hero wording aligned with behaviour.
- Cycle 3, QA/security/accessibility: OCR and PDF resource caps and timeout, 8 MB upload limit, error details hidden, whole-case result key, Markdown escaping of model and user text, runtime AI cache out of git with atomic writes, locked daily counter and a 5-minute circuit breaker, per-check error messages, review notes scrubbed of numbers and emails, contrast raised to ≥4.5:1, focus kept after Next claim, chip ARIA fixed, thresholds shown as actually used.
- Evaluation: all splits re-run post-hoc (see `docs/results.md`, v7). 147 tests pass.
- Not done (deliberately): the passcode stays optional (a deployment choice for the owner); `API_KEY` is still accepted as a secret name because the live deployment may use it; the critic loop still sends back only for citation failures.
