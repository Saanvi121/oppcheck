# Demo script (target 6:30, hard limit 7:00)

Run `streamlit run app/streamlit_app.py`. Keep **Live AI calls OFF** (cached answers, no internet needed). Open `data/demo/` in a side window for the live constraint.

## 0:00–0:45 · The problem (Home page)
- Open on the **Home** page. Click two or three claims in the fictional Halvorsen advert (the personal UPI fee, the guaranteed publication, the dates), then **Investigate all claims** and drag **Compare**. "This is what Veriscope does to every message."
- "Students get internship and scholarship offers on WhatsApp and Instagram every week. Some are real, some are fakes, and fake government schemes keep being flagged by the official fact-check unit."
- "Most scam checkers flag anything with a fee. That rejects real programmes too. We built a system that separates them, and shows its evidence."

## 0:45–2:15 · Ananya's inbox (the brief scenario)
Top navigation: **Check an opportunity**. Sidebar: **Ananya's inbox**.
1. **Email · Aster · small fee** → Investigate → **Proceed**. Point at the marked lines and the findings by category: official sender, official link, ₹200 matches the registry. "A keyword filter rejects this; we don't."
2. **Email · copied logo** → **Avoid**. Point at: Gmail sender, logo mismatch, personal UPI, "Nexora says it never charges". Hard rule applied.
3. (If time) **Lookalike-character domain**: "`nexoratеch.in` looks right; the `е` is Cyrillic."

## 2:15–3:15 · Under the hood
- Scroll to **How this verdict was reached**: extractor → verifier → fee analyst → reviewer.
- "Four agents with structured hand-offs. Tools do the checking; the AI extracts claims, compares them with the registry and explains. Every AI finding must cite a line, and the reviewer rejects ones whose citation doesn't hold, then sends that agent back to re-check."
- **Show the critic working:** sidebar **Red-team case → RT13** → Investigate → **How this verdict was reached**: the Fee Analyst quoted words that were not on its cited line, the Reviewer sent it back, and the corrected answer was accepted.
- **Human review** page (button under the steps): escalation checklist, reviewer decision is saved.

## 3:15–4:30 · Live constraint from the judges
Take their constraint, or use one of the prepared files (`data/demo/README.md` lists expected effects):
- "The fee went up and must be paid to a UPI ID" → paste `fee_raised_upi.txt` → **Proceed → Avoid**, the panel shows exactly which evidence was added.
- "The student already paid" → `already_paid.txt` → next steps switch to damage limitation.
- "Make it stricter" → **Strictness** slider → re-investigate.
- "She can't pay anything" / "her parents won't let her travel" / "say today is 1 March" → **Student's situation** panel: the Fit Check updates instantly (safety verdict unchanged; it says *why* the offer no longer fits, and points out waivers).
- A brand-new offer → **Your own offer** (message, sender, links, screenshots and documents).

## 4:30–5:45 · Evidence it works (**Does it work?** page, set = frozen test)
- "40 test cases frozen before we built the agents, run once."
- Keyword baseline rejects 77% of genuine offers. A single AI prompt almost never says "Verify Further". All Veriscope versions caught every fake.
- **Say the honest part:** "On the frozen test, tools alone scored higher than the full agents. We found three faults, fixed them as v4, and checked v4 on 24 hard cases written by an independent AI that never saw our code." Then show the red-team and PIB Fact Check sets. If asked how the score works, open **Behind the verdict**.

## 5:45–6:30 · Responsible AI and what's next
- Sandbox only; no contacting organisations, no payments, no personal data; "risk indicators", never accusations; human review for high-stakes or unsure cases; prompt-injection detection; fairness check across formal English, informal English and Hinglish.
- Next: screenshot input, a WhatsApp bot, an open dataset of Indian student-opportunity scams, a school pilot.

## Disruption evidence (if asked "does it really re-plan?")
15 scripted disruptions (`data/disruption/scenarios.yaml`): new documents (fee raised to UPI, conflicting deadline, ID request on WhatsApp, the company denying it sent the message, AI-injection in an attachment) and new constraints (budget, date, travel). Results: `docs/results.md`, Disruption section.

## Likely questions
- **Why not just use one big prompt?** Same model, same registry: single prompt 0.66 macro-F1 on test and 1 of 9 Verify Further right; it collapses the middle category.
- **Why did tools beat agents on test?** Prompt changes were tuned on a 20-case dev set; on new cases the AI over-counted evidence. That's why we report the frozen v3 number and validated v4 separately.
- **What if the AI is wrong?** Tools give a full verdict on their own; AI findings need a checkable citation; uncertain or high-stakes cases go to a person.
- **Could it be unfair to small organisations?** Unknown or informal is at most Verify Further unless there is a concrete red flag (personal payment, imitation, ID request). Tested with informal and Hinglish rewrites.

## Before the demo
- Open https://oppcheck.streamlit.app 5 minutes early and check that **Check an opportunity** says "AI agents are live" in the sidebar. If it says the app has gone to sleep, click the wake-up button and wait about a minute. (A GitHub job visits it every 6 hours to prevent this, but check anyway.)
- Run `pytest -q tests/test_demo_flow.py`.
- Optional close: after an Avoid verdict, click **Download report for a parent or teacher** to show what a student would hand to an adult.
