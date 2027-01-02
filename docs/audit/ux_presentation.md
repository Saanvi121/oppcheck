# Veriscope: UX and presentation audit (Student / Designer / Presenter)

Reviewer run: local copy at /tmp/audit_ux/repo, `streamlit run app/streamlit_app.py` on port 8622, no AI key (cached answers only).
Screenshots: /home/claude/audit/shots_ux/ (desktop 1440x900 `*_d_*`, phone 390x844 `*_m_*`).

Journeys I actually ran:
- Home hero: claim chips, advert claims, Investigate all claims, Forensic and Compare modes, the CTA.
- Home checker with a realistic Instagram research-internship offer: Rs 4,999 fee by UPI, "In collaboration with Ashoka University & IIT Delhi faculty", bit.ly link, @handle sender. I followed it through to the result on Check an opportunity.
- Ananya's inbox #0 (Aster, Rs 200 fee): Proceed. Then Student's situation set to "Cannot pay anything". Then Add new evidence with `data/demo/fee_raised_upi.txt`.
- Dataset C042 (a small unknown startup, no fee): Verify Further.
- Red-team RT13 (critic send-back), then Send to human review.
- Behind the verdict, Does it work? (frozen test and red team), About.
- Empty-message error, and the phone layouts.

What works well: the visual identity is consistent and not template-like. The marked-up message works: each line carries its finding, coloured by status. The file header makes a good summary strip. Both the hard rules and the Proceed on a genuine fee come through clearly. The parent/teacher report and the honest "tools beat agents" caption are real strengths. The home-page hand-off works: paste, press Investigate, and you land on the check page with the run already done and "Sent from the home page" selected.

---

## 1. Target student user (Class 10–12, India)

**S1 · HIGH · A university-affiliation claim in a real message is ignored**
- *Seen:* `paste_d_r_00.png` and `paste_d_r_01.png`. Line 2, "In collaboration with Ashoka University & IIT Delhi faculty!", has no marker at all. "Organisation named" says "None from the registry". The bare link `bit.ly/research-path-2027` is not picked up: Links and website shows "No finding". The hero had just taught me that "University affiliation" is a claim that "needs verification" (`hero_d_fee.png`), yet the real checker says nothing about it.
- *Why it matters:* For Indian students this is the most common hook: "in association with IIT / a foreign university". A student can't tell whether that claim was checked. The verdict was still Avoid here, but only because of the UPI rule. The same offer with a payment portal would lose its most important "check this" item. Judges who type their own test message will likely include a university name.
- *Fix:* Add a deterministic claim in the Claim Extractor tools for affiliation wording: "in collaboration/association/partnership with", "certified by", "faculty of" followed by a University/IIT/IIM/College name. It should emit a `needs checking` indicator ("Affiliation claimed but not confirmable here: confirm on the university's own website") and its own next step. Also detect bare domains and URL shorteners (bit.ly, tinyurl) as links, and give shorteners a small "destination hidden" indicator. Add the case to the red-team set.

**S2 · HIGH · "What to do next" doesn't say what to check or whom to ask**
- *Seen:*
  - Verify Further (C042) `vf_d_02.png`: "Check the official website yourself. Ask a teacher or parent for advice. Do not pay or share documents yet." It doesn't say which website or what to look for.
  - RT13 `rt13_d_a.png` gets the same three generic lines.
  - Avoid `paste_d_r_02.png`: "Show the message to a parent or teacher". There is no reporting route.
- *Why it matters:* The brief's outcome is evidence-based judgement, and the student's real questions are "what exactly should I check?" and "who do I ask?". Verify Further is the category that most needs help, and here it gets the least.
- *Fix:* Build next steps from the unverified and concern findings (in `oppcheck` verdict `next_steps`, rendered in `app/views/check.py`), one item per finding, for example:
  - "Kitebyte Labs isn't in the official record: ask your school counsellor whether they know it; ask Kitebyte for a video call with the named co-founder."
  - "The journal claims to be recognised: ask a teacher to check its indexing."
  
  For Avoid with money involved, add the Indian reporting routes as advice to the student: tell a parent, report at the national cyber-crime portal or the 1930 helpline, and if they already paid, contact their bank. This is advice only and stays within the "do not contact organisations" rule.

**S3 · HIGH · "Confidence 100%" and "Safe to apply" overclaim**
- *Seen:*
  - `paste_d_r_00.png`: "Risk score 100 of 100. Confidence 100%", while a caption below says 3 AI steps had no saved answer.
  - Aster `aster_d_00.png`: "Proceed · Safe to apply through the official channel · Confidence 100%".
  - The home sample also shows 100% (`home_d_05.png`).
- *Why it matters:* A 15-year-old reads "100%" as "certainly fake" or "certainly safe". The grey caveat ("how far the score sits from the nearest threshold… not a probability") is too abstract to undo that. "Safe" also contradicts the Behind the verdict page, which says Proceed "doesn't promise the programme is good for you".
- *Fix:* In `app/style.py` `stamp()`, show confidence as a word ("Clear-cut / Fairly clear / Borderline") with the number in a tooltip, and cap the displayed value below 100. Change the Proceed subtitle to something like "No warning signs in what we could check. Apply only through the official link."

**S4 · MEDIUM · One missing fact shows up as three "things to check"**
- *Seen:* C042, `vf_d_01.png`. "Unverified, or needs checking 4" lists:
  - +15 "No organisation in the registry matches this offer"
  - +10 "Kitebyte.io is not in the registry"
  - +5 "Not an official domain in the registry"
  - +1 classifier

  Three of these say the same thing: the organisation is unknown. C042 is also Verify Further at 46, closer to Avoid than to Proceed, for a no-fee startup.
- *Why it matters:* The student feels there are four problems when there is one. It also undercuts the "small organisations are protected" message that judges will probe.
- *Fix:* In `style.findings`, group indicators that share a root cause (organisation_not_in_registry, unverifiable_sender, unregistered_link) into one item: "Kitebyte Labs isn't in the official record (sender, link and name all unconfirmed) · +30". Keep the separate rows only in the evidence table.

**S5 · MEDIUM · Jargon and noise in student-facing findings**
- *Seen:*
  - "registry" appears everywhere but is never defined on the check page.
  - "citation checked by the reviewer" (`aster_d_fit1.png`).
  - "send back #1 to fees: quoted words were not on the cited lines (t1)" and "1 LLM claims dropped" (`rt13_d_b.png`).
  - On a clean Proceed, "Integrity of the check itself · Check · 1 point to check" and "Unverified, or needs checking 1: Public-data text classifier score 0.10" (`aster_d_01.png`). The student asks "what do I need to check?" and the answer is nothing.
- *Fix:*
  - Show the text classifier only in the evidence table, not in `style.findings`/`categories`, unless it scores above 0.5.
  - Add a one-line key under "Findings by category": "Official record = the organisation's own published details that your teacher supplied."
  - Replace "LLM" with "AI" and drop the "(t1)" ids in `style.steps`.

**S6 · MEDIUM · The personal-UPI finding cites the wrong line**
- *Seen:* `paste_d_r_01.png` / `_02.png`. "Money goes to a personal UPI ID · found in line 5", and the orange annotation sits on line 5 ("Registration fee: Rs 4,999…"). The UPI ID `researchpath.official@ybl` is on line 6, which has no marker.
- *Why it matters:* The product's core promise is "every finding points to the line it came from". A judge who reads the lines will notice.
- *Fix:* In the fee/payment tool, attach `personal_payment` to the line that contains the UPI/QR/account token, not the line with the amount. Alternatively, cite both lines: "lines 5–6".

**S7 · LOW · Copy defects**
- The Fit Check summary runs two sentences together: "…the offer mentions a waiver, so ask about it This never changes the safety assessment." (`aster_d_fit2.png`). In `check.py`, add a terminal full stop to `fit.summary` before appending.
- "Reassuring signs" in Who sent it includes "A school or friend forwarding a real notice… (+5)" (`method_d_00.png`, `home_d_03.png`). A plus-points item under "reassuring" is contradictory. Reword it as "(only +5, much less than an unknown sender)" or move it to a neutral list in `content.py`.

---

## 2. UI/UX product designer

**D1 · HIGH · The evidence table the brief requires is cut off**
- *Seen:* `paste_d_r_03.png`, `rt13_d_b.png`. "All evidence" sits in a 6/11 column. You see Points, Why, and half of "Status" ("contr", "unver", "verifi"). Source, Registry, Citation, Agent, Risk indicator and Claim are off-screen behind horizontal scroll. The "Why" text is lower-case and duplicates the findings list above.
- *Why it matters:* The brief asks for "a transparent evidence table with source, claim, verification status and risk indicator". Judges will look for exactly those columns and won't find them without scrolling sideways.
- *Fix:* In `check.py`, render the evidence table full-width under the assessment and put "How this verdict was reached" in its own row. Order the columns Claim, Source, Status, Risk indicator, Points, Citation, Agent, and give "Why" `width="medium"`. Sentence-case the text in `demo.evidence_rows`.

**D2 · HIGH · The result is too long, and the actionable parts sit at the bottom**
- *Seen:* Aster Proceed `aster_d_00`–`aster_d_fit2`. Stamp → Why → 9 category cards → 10 "Verified information" items, all "+0" with long provenance lines → Fit for this student → What to do next. On desktop, Fit and Next steps are about 2.5 screens down. On the phone, "What to do next" is the 4th screen (`sheet_paste_m_0.png`).
- *Fix:* In `check.py`'s right column, order: stamp → Why → What to do next → Fit → Findings by category → findings lists. Cap the verified list at 3 with "Show all 10" (`style.findings(..., limit=3)` plus an expander). Drop the "+0" badges on verified items.

**D3 · MEDIUM · The big lime "Investigate" button stays primary after the result**
- *Seen:* `paste_d_r_01.png`, `aster_d_fit2.png`. A full-width lime Investigate sits under the message next to the finished verdict. It reads as "you still need to do something".
- *Fix:* When `r is not None`, render it as a secondary button labelled "Run again" (or hide it until the inputs change).

**D4 · MEDIUM · Home is very long and repeats content**
- *Seen:* Home scrolls 7,084 px on desktop and 11,804 px on the phone. The full nine-file accordion appears on Home (`home_d_03/04`) and again on Behind the verdict (`method_d_00`). "How it works", "Behind the verdict", the sample, "Why" and the final CTA all restate the same idea. The hero's empty claim panel (`home_d_first`, `home_d_01`) is a roughly 450 px box that is mostly empty.
- *Fix:*
  - On Home, show the accordion collapsed as titles only (`components.accordion(open_first=False)`), or a compact 3x3 grid of titles that links to Behind the verdict.
  - Cut section 05 "Why independent verification matters" or merge it into the hero lede.
  - Shrink `.empty` min-height in `HERO_CSS`.

**D5 · MEDIUM · Phone layout: tap targets, navigation, bullet alignment**
- *Seen:*
  - Claim chips are 29 px tall (Playwright bounding box), and Reset / Previous claim / Next claim are about 32 px. All are below the 44 px guideline.
  - The top navigation collapses into an unlabeled `>>` chevron (`home_m_first.png`), so a phone user can't see that "Check an opportunity" exists except by scrolling.
  - In the advert, the bullet dots sit on the second line of wrapped items ("Guaranteed publication in an international / • journal", `sheet_home_m_0.png` frame 1).
- *Fix:*
  - In `HERO_CSS @media (max-width:880px)`: `.chip, .btn.small {min-height:44px}`, and fix the advert `li` (use `list-style-position: outside` with padding, or a flex bullet).
  - In `app/theme.py`, add a fixed mobile "Check an opportunity" button (or a text label next to the chevron).

**D6 · MEDIUM · Check-page sidebar mixes student inputs with developer test sets**
- *Seen:* `check_d_fresh.png`, `check_m_sidebar.png`. "Offer to check" lists Your own offer, Ananya's inbox, Poster / screenshot, Dataset case, Red-team case, Real fake (PIB-debunked), then Settings (AI agents, Strictness), Student's situation and the Sandbox note. Entering your own offer happens on the page, but picking samples and setting your situation happens in the sidebar, which is hidden on phones. "Student's situation" affects the student most, yet it is a collapsed expander under developer settings.
- *Fix:*
  - Move "Student's situation" into the main column next to "Fit for this student", as an inline expander.
  - In the sidebar, keep "Your own offer / Ananya's inbox / Poster" at the top and group Dataset, Red-team and PIB under an "Evaluation cases" expander.
  - Move AI mode and Strictness under an "Advanced" expander.

**D7 · MEDIUM · Red-team chart loses a label and bars touch**
- *Seen:* `results_d_redteam.png`. There are three bars but only two y-labels: the middle bar (0.81, tools only) has no name, and the bars have no gap between them.
- *Why it matters:* The demo script sends judges to exactly this chart.
- *Fix:* In `app/views/results.py`:
  - Drop the fixed `mark_bar(height=16)`.
  - Use `alt.Y(..., scale=alt.Scale(paddingInner=0.35))` with `axis=alt.Axis(labelOverlap=False)`.
  - Set `.properties(height=44*len(chart_df))`.

**D8 · LOW · Score bar and verdict disagree under a hard rule**
- *Seen:* `replan_d_00.png`. The marker sits at 61, inside the grey Verify Further band, but the stamp says Avoid.
- *Fix:* In `style.stamp()`, when `v.hard_rules` is set, add a line such as "Avoid by safety rule (score alone would be Verify Further)", and/or mark the bar with a lock icon.

**D9 · LOW · Small inconsistencies**
- "Confidence 100%" in the stamp but "confidence 1.00" in the steps.
- "1 payment requests" (plural with 1).
- "Email · Aster Outreach · smal…" is truncated in the sidebar selectbox (`check_d_aster_pre.png`).
- Headings and the hero fall back to different fonts when Google Fonts doesn't load (`home_d_first` vs `home_d_01`). Bundle Space Grotesk and Inter in `app/assets` so a venue Wi-Fi block doesn't change the look.
- Empty and error states are good: the clear empty-message error (`home_d_emptyerr.png`), the Human review empty state, and the pre-run Assessment placeholder.

---

## 3. Presentation specialist (7-minute live demo)

**P1 · CRITICAL · In cached mode the live re-plan looks like the system forgot verified facts**
- *Seen:* `replan_d_00.png`, `replan_d_01.png`: the Aster case plus `fee_raised_upi.txt`, exactly as scripted. You do get "Proceed → Avoid", but:
  - The diff also lists six "No longer applies (+0): The registry confirms the High School Lab Immersion programme… / the application deadline… / the organisation name…".
  - A caption says "4 AI step(s) had no saved answer and the live model wasn't used".
  - The verified green annotations disappear from lines 2, 3, 5 and 7 of the message.
  
  Cause: adding an attachment changes the cache key, so every AI finding misses and only the tool findings remain. `tests/test_demo_flow.py::test_live_replanning_with_new_evidence` only asserts "Proceed → Avoid", so it passes.
- *Why it matters:* This is the brief's marquee moment ("judges may introduce a new constraint and require live re-planning"). A judge sees new evidence about the fee wipe out unrelated verified facts and a note admitting the AI didn't run. Any constraint the judges make up will behave the same way if there's no key.
- *Fix (any of these, best combined):*
  1. Pre-record cached AI answers for the five `data/demo/*.txt` files on their suggested cases.
  2. In the re-plan path in `check.py` / `demo.AutoLLM`, key the extractor and verifier cache on the message text only, so unchanged findings carry over, and re-run only the analyst on the attachment.
  3. In `evidence_diff`, don't list removed items whose disappearance comes only from a cache miss. At minimum, hide removed `risk == 0` verified items.
  4. Extend the test to assert that no "No longer applies" item appears for `registry_supported`.
  
  Rehearse with the live key on the deployed app as well.

**P2 · HIGH · "Investigate all claims" doesn't investigate all claims**
- *Seen:* `hero_d_allend.png`, `hero_m_allend.png`. After pressing it and waiting 10 s, the view switches to Forensic and shows one claim, with "1 of 7 claims explored". `investigateAll()` in `app/components.py` selects only the next unseen claim once. The summary (stats plus "Check a real message") appears only after all 7 are visited by hand.
- *Why it matters:* The script's first 45 seconds say to press it to show "what Veriscope does to every message". On stage it will look like a button that barely worked.
- *Fix:* Make `investigateAll()` step through every unseen claim (a chained setTimeout of about 700 ms, cancellable on click), then reveal `.summary`. Or rename the button "Start the investigation" and change the script to "Next claim" twice plus Compare.

**P3 · HIGH · "Does it work?" opens on the headline system losing, and the table puts non-fair rows first**
- *Seen:* `results_d_00.png`, `results_d_01.png`.
  - The default view is the frozen test. The top bar is "Veriscope, tools only 0.82", while the lime highlighted bar, "Veriscope agents", is 0.73.
  - The table lists "current" rows (agents 0.95 accuracy / 0.94 F1) above the official v3 rows, with only the caption to say they aren't a fair test.
  - The red-team set (`results_d_redteam.png`) labels runs "current", not "v4", so the script's "we checked v4 on 24 hard cases" doesn't match anything on screen.
  - The strongest differentiator in the script ("single prompt gets 1 of 9 Verify Further right") isn't shown anywhere on the page.
- *Why it matters:* Honesty is a strength, but a judge glancing at the default screen sees either "agents lose" or "0.95 on a set it was tuned on", both without framing.
- *Fix:* In `app/views/results.py`:
  - Add a one-sentence takeaway per split above the chart, for example "Frozen test (run once): tools alone beat agents; we fixed three faults → v4 (see red team)".
  - Label runs "v3 (frozen, run once)" and "v4".
  - Move the "current" test rows into an expander, or grey them out.
  - Add a small stat row: "Verify Further found: keyword 0/9 · single prompt 1/9 · Veriscope n/9" (per-class recall from the run folders).

**P4 · HIGH · The demo script doesn't match the current UI**
- *Seen in `docs/demo_script.md`:*
  - "Keep **Live AI calls OFF**": no such control exists. The sidebar has "AI agents: Automatic / Saved answers only".
  - "Before the demo" says to check for "AI agents are live", which contradicts the above.
  - The inbox labels in the script ("Email · Aster · small fee", "Email · copied logo") differ from the UI ("Email · Aster Outreach · small fee, genuine", "Email · Nexora HR Team · misleading logo").
  - "Lookalike-character domain" isn't in Ananya's inbox and the script gives no route to it.
  - The live-constraint list runs "fee raised" (which makes it Avoid) before "She can't pay anything". But Fit for this student is hidden whenever the verdict is Avoid (`check.py`: `if v.label != "Avoid"`), so the Fit demo fails if done second.
  - The script never mentions that the home Exhibit A advert is illustrative and not backend output, which a judge may ask about.
- *Fix:* Rewrite the script against the real labels:
  - Say "AI agents: Saved answers only" for an offline demo, or "Automatic" with a key.
  - Name the exact case for the lookalike domain (Dataset case Cxxx).
  - Do the Student's situation change on the Aster Proceed before adding fee evidence.
  - Add a line: "The hero advert is a hand-annotated illustration; everything below it is live output."

**P5 · MEDIUM · The most convincing moment is visually buried**
- *Seen:* `rt13_d_b.png`. The critic loop, the strongest evidence of multi-agent verification, is a grey row in a steps list at the bottom of the page: "04 Evidence Reviewer · send back #1 to fees: quoted words were not on the cited lines (t1)". It is easy to miss on a projector.
- *Fix:* In `style.steps()`, give send-back rows the orange accent, a "Sent back" badge, and a two-line comparison of the quoted words against the cited line's actual text. In `check.py`, show a one-line banner under the stamp when `r.trace` contains a send-back ("The reviewer rejected one finding and sent it back; see how the verdict was reached ↓"), linked to the section.

**Single most convincing moment (keep it central):** show Aster (Rs 200 fee) and Nexora (copied logo) one after the other. On Aster, every line is annotated green against the official record, the Rs 200 fee included, and the verdict is Proceed (`aster_d_01.png`). Then Nexora gives Avoid with the personal UPI ID and "Nexora says it never charges" (`home_d_06.png`). That shows the brief's hardest challenge, a genuine small fee, being handled with visible evidence. Lead with it by 0:45 at the latest, and follow with RT13 once P5 is fixed.

**P6 · MEDIUM · 15-second grasp**
- *Seen:* `home_d_first.png`. The headline and "Exhibit A" advert make the topic clear within about 5 seconds, and the Forensic/Compare reveal (`hero_d_compare.png`) is visually strong. It is not a gimmick: each claim explains why it matters and which rubric points apply. But everything in it is hand-written, and the real capability (paste → verdict) is two screens down.
- *Fix:* Keep the hero to 20–30 seconds of the demo and go straight to the check page. Optionally, add a "See it on a real message →" link under the advert's claim panel that calls `start_check` with C011, so the jump from illustration to live output happens in one click.

**P7 · MEDIUM · Lines that invite a credibility challenge**
- "Confidence 100%" and "Safe to apply" (S3).
- "checks every claim it can against the official record" and "Nothing hidden", while a university claim goes unmarked (S1) and the UPI finding cites the wrong line (S6).
- "All four agents ran live" never appears offline. Instead you get "3 AI step(s) had no saved answer" on any judge-typed message (`paste_d_r_00.png`).
- *Fix:* Fix S1, S3 and S6 before the demo. For judge-typed messages, either run with the live key or say up front: "offline, the tools decide; the AI layer adds citations and explanations".

**P8 · LOW · Human review page is clear but truncates the checklist**
- *Seen:* `review_d_00.png`. Checklist items are cut off with "…" at 1440 px ("I have opened the organisation's official website myself (typed the address, di…").
- *Fix:* Let the checkbox labels wrap: CSS in `theme.py` on `[data-testid=stCheckbox] label p {white-space: normal}`. The "Save review" confirmation works and makes a good 10-second beat.
