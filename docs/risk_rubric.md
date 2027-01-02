# Opportunity-risk rubric (v7)

_v3 (the version run on the frozen test) had rules 1–4 and no `guaranteed_outcome`, `image_text_unclear` or count-once logic. v7 (the 2 Jan 2027 audit, `docs/audit_report.md`) added rules 6–8, record checks without AI, and coverage-aware confidence._

Every verdict comes from this rubric. Each piece of evidence adds or removes points; the total decides the label unless a hard rule applies. The full table is shown to the student, so nothing is hidden.

## How the score works

```
risk = clamp(25 + sum of evidence points, 0, 100)
Proceed if risk < 30 · Verify Further if 30 ≤ risk ≤ 65 · Avoid if risk > 65
```

- **Base 25.** An offer starts slightly suspicious: the student does not yet know who sent it. An official sender (−20) and official link (−10) bring a genuine offer to 0; a single unverifiable element (+10 to +15) already reaches Verify Further.
- **Thresholds 30 and 65.** Chosen so that one moderate concern (an unknown organisation, an unclear payment channel) means Verify Further, while Avoid needs either a hard rule or several independent concerns. Sensitivity analysis: across a 5×5 grid (Proceed 20–40, Avoid 55–75) every setting caught 100% of test fakes; macro-F1 ranged 0.68–0.78 (`docs/sensitivity_v3_test.md`).

## Evidence points

| Indicator | Points | Source | Why this weight |
| --- | --- | --- | --- |
| `official_sender` | −20 | tool | The strongest single sign of legitimacy that the student can check themselves. |
| `official_link` | −10 | tool | Supporting sign; counted once per message. |
| `third_party_sender_official_link` | +5 | tool | A school or friend forwarding a real notice is common and mostly fine. |
| `unverifiable_sender` | +10 / +15 | tool | Phone or unknown address (+10); personal email with no organisation claimed (+15). |
| `unregistered_link` | +5 | tool | Unknown, not necessarily bad. |
| `organisation_not_in_registry` | +15 | tool | Nothing can be verified: enough on its own to reach Verify Further. |
| `third_party_form` | +15 | tool | Anonymous forms are a common route for harvesting data. |
| `sender_not_official` | +20 | tool | Claims to be an organisation but writes from an address it does not use. |
| `personal_email_claims_org` | +30 | tool | Same, from a personal Gmail/Outlook address: real organisations rarely do this. |
| `logo_mismatch` | +35 | tool | Showing an organisation's logo without being that organisation is deliberate imitation. |
| `sender_*` / `link_*` lookalike, homoglyph, subdomain trick | +60 | tool | Building a fake address is never accidental. Also a hard rule. |
| `fee_via_official_channel`, `fee_matches_registry` | 0 | tool | A transparent official fee is not a risk by itself (brief challenge). |
| `fee_channel_unclear` | +15 | tool | Money requested without saying where it goes. |
| `fee_to_unverifiable_site` | +15 | tool | Unknown organisation's own payment page: cannot be checked. |
| `fee_differs_from_registry` | +20 | tool | Possibly a typo, possibly tampering: check before paying. |
| `fee_to_unofficial_site` | +35 | tool | A registry organisation's fee paid on a site it does not own. |
| `org_says_it_never_charges` | +40 | tool | The organisation itself says it never charges applicants. |
| `personal_payment` (UPI ID, QR, bank account) | +40 / +45 | tool | Money to a person, not an organisation. Hard rule when the sender is not official. |
| `sensitive_data_requested` | +20 | tool | ID or bank details requested, channel unclear. |
| `sensitive_data_unsafe_channel` | +50 | tool | ID or bank details by reply, chat or form. Hard rule. |
| `manipulation_attempt` | +30 | tool | Text addressed to AI checkers has no legitimate purpose. Also sent to human review. |
| `guaranteed_outcome` | +15 | tool | "GUARANTEED", "no interview", "100% job guarantee" (negations such as "does not guarantee" are skipped). Counts as a concrete red flag. |
| `image_text_unclear` | +10 | reviewer | Text read from an image with OCR confidence below 60; also sent to human review. |
| `pressure_wording` | +10 | tool | Urgency alone is weak evidence (genuine offers have deadlines too). |
| `sources_disagree` | +15 | reviewer | Two supplied sources give different dates. Also sent to human review. |
| `registry_contradicted` | +30 each, max +60 with cautions | LLM + citation | A claim the registry directly rules out. Counts only if the cited registry line holds. |
| `registry_caution` | +15 | LLM + citation | The registry notes a limitation the offer hides (not indexed, most applicants accepted). |
| `registry_supported` | 0 | LLM + citation | Shown as verified; no points, because the official sender already earned the credit. |
| `terms_impossible_promise` | +25 | LLM + citation | Earnings or guarantees beyond what the task could justify. |
| `terms_unsolicited_win` | +20 | LLM + citation | A prize or selection the student never applied for. |
| `terms_disproportionate_fee` | +15 | LLM + citation | Fee for something normally free (offer letters, ID cards, kits). |
| `terms_pressure`, `terms_hidden_cost` | +10 | LLM + citation | Weak on their own. |
| `terms_legitimate_terms` | −10 | LLM + citation | Waivers, refund policy, explicit "no guarantees". |
| `registry_contradicted` (tool) | +30 | tool (v7) | Stipend, selection, guarantee, indexing or channel claims checked against structured facts in the record, with no AI. Counts as a concrete red flag. |
| `registry_caution` (tool) | +15 | tool (v7) | A non-indexed journal sold as help with applications. Blocks Proceed. |
| `unverified_affiliation` | +15 | tool (v7) | "In collaboration with / certified by / mentors from" an institution whose own record can't confirm it. |
| `organisation_mentioned` | 0 | tool (v7) | An organisation named only as a place or reference ("hosted at the Nexora office"): not treated as the sender. |
| `personal_details_by_chat` | +12 | tool (v7) | School ID, marksheets, photos, parents' numbers or home address asked for by reply or chat. |
| `link_shortener` | +10 | tool (v7) | bit.ly and similar hide the destination. |
| `text_classifier` | 0 to +10 | model | Public-data classifier; low weight because it does not transfer to student messages (AUC 0.50). |

LLM indicators are capped at +40 and −15 in total per message. Since v4, an LLM row about a fact a tool already scored (a fee or the sender) is kept at 0 points, so each fact counts once.

v7 count-once rules: an unknown organisation is scored once (`organisation_not_in_registry` +15; `unverifiable_sender` and `unregistered_link` go to 0 when it applies); an AI registry row on a fact a tool already checked goes to 0; reassuring terms the offer states about itself (`terms_legitimate_terms`) earn no credit unless the official record confirms them; one data request per line. A sender that claims to be an organisation personally ("I am from Nexora HR", a signature, the sender name) is scored as `sender_not_official` / `personal_email_claims_org` even when the message contains an official link; the link lowers it by 5, because it may be real staff on the wrong channel.

## Hard rules (override the score)

1. Payment to a personal account (UPI ID, QR code, bank account) → **Avoid**. (v5: unconditional. v3–v4 required an unofficial sender, which missed a UPI demand arriving as a follow-up in a thread that began from an official address; found by disruption scenario D01.)
2. Any sender or link imitating a registry organisation (lookalike, lookalike characters, subdomain trick) → **Avoid**.
3. ID or bank details requested by reply, chat or form → **Avoid**.
4. A message from a verified organisation's own address cannot be **Avoid** on fees or tone alone; it needs a direct contradiction → otherwise **Verify Further**.
5. (v4) Without at least one **concrete red flag**, an offer cannot be **Avoid**, however many soft concerns add up → **Verify Further**. Concrete flags: personal payment, any imitation address, ID or bank details by an unsafe channel, "the organisation never charges", a copied logo, a personal email claiming to be an organisation, a fee on a site the organisation does not own, a manipulation attempt, a checked registry contradiction, a guaranteed outcome, an impossible promise or an unsolicited win. This protects small genuine organisations: being unknown, informal or unverifiable is a reason to check, not proof of fraud.

6. (v7) A **concrete red flag found by plain code** (the rule-5 list, a tool registry contradiction or caution, or a fee different from the official one) means the verdict can't be **Proceed**, even from a verified address → **Verify Further**. AI-only contradictions still add points but can't trigger this rule: a rule that overrides the score must rest on something the code can show.
7. (v7) Supplied sources that disagree (`sources_disagree`) → at least **Verify Further**.
8. (v7) A message with almost nothing to assess (under 10 words, no fee, request, date or promise) → **Verify Further**, "too little to assess", confidence at most 0.5 and human review.

## Fit Check (separate from safety)

After the safety verdict, a deterministic Fit Check compares the offer with the student's situation: today's date (has the official deadline passed, or is there a notice that applications have closed?), the most they can pay (0 = nothing; waivers are pointed out), whether they can travel, and (v7) their class against the classes the offer is open to. It never changes the safety label: an expensive genuine programme is not a scam, and a free fake is still a fake.

## Confidence and human review

- Confidence = 0.5 + 0.5 × (distance to the nearest threshold, capped at 30) / 30; at least 0.9 when a hard rule decides Avoid.
- (v7) Then capped by coverage: at most 0.75 when an AI checking step (extractor, verifier or fee analyst) didn't run; at most 0.55 when rule 4–7 changed the label (so a person reviews it); at most 0.5 for a message too thin to assess. The AI explanation step is computed before these caps, so saved AI answers still match. The app shows confidence in words: Clear-cut (≥ 0.85), Fairly clear (≥ 0.65), Borderline.
- Sent to a human reviewer when: confidence < 0.6; Avoid on a message from a verified organisation's address; supplied sources disagree; or a manipulation attempt is found.
