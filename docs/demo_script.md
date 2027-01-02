# Demo script (target 6:30, hard limit 7:00)

Use the live app at https://oppcheck.streamlit.app with **AI agents: Automatic** (the four agents run live on the
Gemini model). If the venue has no internet, run `streamlit run app/streamlit_app.py` locally and pick
**AI agents: Saved answers only**. Every brief case below has saved AI answers, and the tools still give a complete
verdict for anything new. Keep `data/demo/` open in a side window for the live constraint.

Say this once, early: "The advert on the home page is a hand-annotated illustration. Everything on the
Check an opportunity page is live output."

## 0:00–0:40 · The problem (Home page)
- Click two claims in the fictional Halvorsen advert (the personal UPI fee, the guaranteed publication). Press
  **Investigate all claims**: it walks through all seven claims, then shows the summary. Drag **Compare**.
- "Students get internship and scholarship offers on WhatsApp and Instagram every week. Some are real, some are
  fakes. Most scam checkers flag anything with a fee, which rejects real programmes too. Veriscope separates them,
  and shows its evidence line by line."

## 0:40–2:10 · Ananya's inbox (the brief scenario)
Top navigation: **Check an opportunity**. Sidebar: **Ananya's inbox (brief scenario)**.
1. **Email · Aster Outreach · small fee, genuine** → **Investigate** → **Proceed**. Point at the green lines: the
   sender, the link and the ₹200 fee all match the official record. "A keyword filter rejects this; we don't."
2. Open **Student's situation** in the sidebar → **Cannot pay anything**. *Fit for this student* changes to "No" on
   cost and points to the waiver. The safety verdict doesn't change. (Do this now, before the fee evidence below.)
3. **Email · Nexora HR Team · misleading logo** → **Avoid** by safety rule. Point at: Gmail sender, a logo that
   belongs to someone else, a personal UPI ID, and "Nexora says it never charges". The next steps include the
   1930 helpline and cybercrime.gov.in.
4. (If time) **Email · Nexora Offers · hidden fee**: the domain `nexoratеch.in` looks right, but the `е` is Cyrillic.

## 2:10–3:10 · Under the hood
- Scroll to **All evidence** (claim, source, status, risk indicator, points, citation) and **How this verdict was
  reached**: extractor → verifier → fee analyst → reviewer.
- "The tools do the checking. The AI extracts claims, compares them with the official record and explains. Every AI
  finding has to quote the line it relies on. The reviewer rejects quotes that aren't on that line and sends the
  agent back. Plain-code checks also test stipend, selection, guarantee and indexing claims against the record, so a
  real sender can't launder a false promise."
- **The critic working:** sidebar **Red-team case → RT13** → Investigate. The orange banner under the verdict and the
  orange **Sent back** step show the fee analyst's answer being rejected and redone.
- **Send to human review** (under the steps): the escalation checklist and the saved decision.

## 3:10–4:30 · Live constraint from the judges
Take their constraint, or use a prepared file (`data/demo/README.md` lists the expected effects). Stay on the
Aster case:
- "The fee went up and must be paid to a UPI ID" → **Add new evidence and re-check** → paste `fee_raised_upi.txt`
  → **Proceed → Avoid**. *What changed* lists only the new findings. The verified facts about the unchanged
  message are kept ("kept from the first check").
- "The student already paid" → `already_paid.txt` → the next steps switch to damage limitation.
- "Make it stricter" → **Strictness** slider → **Run the investigation again**.
- "Say today is 1 March" / "her parents won't let her travel" → **Student's situation**.
- A brand-new offer → **Your own offer**: paste the message, add the sender, links, screenshots or PDFs.

## 4:30–5:45 · Evidence it works (Does it work?)
- Default set: **Frozen test set (40)**, run once as v3. "The tools alone beat the agents, 0.82 to 0.73 macro-F1. We
  published that, found three faults and fixed them." Point at *Verify Further found*: keyword 0/9, single prompt
  1/9.
- Switch to **Independent red team (24)**: 24 hard cases written by a reviewer who hadn't seen the code, after v3.
  v4 was checked on them cold (0.91 macro-F1 for the agents). The current v7 agents score 0.95, but that's post-hoc:
  say so. The single prompt scores 0.65 and finds 1 of 7 Verify Further cases.
- **Real fakes, PIB Fact Check (24)**: reconstructions of publicly debunked fakes; none waved through.
- Later test-set runs are in the "post-hoc" expander and are never presented as a fair test.

## 5:45–6:30 · Responsible AI and what's next
- Sandbox only: no contacting organisations, no payments, no real personal data. It reports risk indicators, not
  accusations. Unknown is not fake: an unknown organisation with no concrete red flag is at most Verify Further.
  Unsure or high-stakes cases go to a person. It detects prompt injection, and fairness was checked across formal
  English, informal English and Hinglish.
- Next: a WhatsApp bot, an open dataset of Indian student-opportunity scams, a school pilot.

## Likely questions
- **Why not one big prompt?** Same model, same registry: the single prompt found 1 of 9 Verify Further on the frozen
  test; it collapses the middle category.
- **Why did tools beat agents on test?** The prompts were tuned on a 20-case development set, and on new cases the AI
  over-counted evidence. We report the frozen v3 number and validated later versions separately.
- **What if the AI is wrong?** The tools give a full verdict on their own, AI findings need a checkable quote, only
  plain-code findings can trigger a safety rule, and uncertain cases go to a person.
- **Is the confidence a probability?** No. It says how far the score is from a threshold and how much could be
  checked, and it's shown in words ("Clear-cut", "Fairly clear", "Borderline").
- **Could it be unfair to small organisations?** Unknown or informal is at most Verify Further unless there's a
  concrete red flag (personal payment, imitation, an ID request). Being unknown is counted once, not three times.

## Before the demo
- Open https://oppcheck.streamlit.app 5 minutes early. The sidebar on **Check an opportunity** should say the AI
  agents are live. If the app is asleep, press the wake-up button and wait about a minute. A GitHub job visits it
  every 6 hours, but check anyway.
- Run `pytest -q tests/test_demo_flow.py tests/test_audit_v7.py`.
- Optional close: after an Avoid, press **Download report for a parent or teacher**.
