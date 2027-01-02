# Escalation checklist

Used when Veriscope sends a case to human review, and recommended before acting on any Verify Further result. The same list appears in the app's **Human review** tab; the reviewer's decision and the number of items completed are saved to `logs/reviews.jsonl` (no personal data).

## For the student, with a parent, teacher or counsellor

- [ ] I opened the organisation's official website myself (typed the address, did not click the link in the message).
- [ ] The sender's email address or handle matches the one listed on the official website.
- [ ] Any fee, deadline and amount in the message matches the official website.
- [ ] No one is asking for OTPs, passwords, bank details or ID documents by reply, chat or form.
- [ ] A parent, teacher or counsellor has looked at the evidence table with me.
- [ ] If anything is still unclear, I will contact the organisation through its official website, not through the message.

## When Veriscope escalates automatically

| Trigger | Why a person should look |
| --- | --- |
| Confidence below 0.6 | The score is close to a threshold; a small change in evidence would change the label. |
| Avoid on a message from a verified organisation's own address | Either the account is compromised or Veriscope is wrong about a real organisation; both need a person. |
| Supplied sources disagree | Only a person can find out which source is current. |
| Manipulation attempt detected | Someone is targeting checkers; the case is worth a closer look and possibly reporting. |

## If money or documents were already sent

1. Tell a parent or guardian the same day and stop all contact with the sender.
2. An adult contacts the bank or the UPI app's help section about the payment straight away.
3. Keep the messages and payment screenshots; an adult can report through official cybercrime channels.

## What a reviewer records

Decision (agree, or change to Proceed / Verify Further / Avoid), how many checklist items were completed, and a short note without personal details. Reviewer overrides are evidence for improving the rubric; they are reviewed alongside the experiment log.
