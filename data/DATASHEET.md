# Datasheet: Veriscope sandbox dataset v1

_Built 2026-12-24. Frozen for testing at Gate 1._

## What it is

A fully **synthetic** set of 60 offers (internships, scholarships, competitions, courses, events) that a school student might receive, plus a sandbox **registry** of 12 fictional organisations used as the only trusted evidence. Sandbox "today" is 2027-01-15.

Everything is fictional. Any resemblance to a real organisation, domain, phone number or person is unintended. Phone numbers are masked (`xxxx`) and links are inactive text.

## Contents

| Part | Location | Notes |
| --- | --- | --- |
| Registry index | `data/registry/index.yaml` | Machine-readable: names, aliases, official domains, email domains, social handles, logo ids, payment channels |
| Registry pages | `data/registry/<slug>.md` | Human-readable profile ("website"), programmes and notices; agents cite them by line |
| Registration documents | `data/registry/documents/*.md` | Registration forms, applicant guides and programme terms for 4 organisations |
| Brief scenario | `data/scenarios/brief_five.yaml` | One fictional student's inbox of five adverts (email, WhatsApp, Instagram), as described in the brief |
| Cases | `data/cases/C001.yaml` … `C060.yaml` | Label-free, shuffled with a fixed seed; ids reveal nothing |
| Reference labels | `data/labels.csv` | `case_id, label, split, authoring_key, tags, rationale` |
| Test freeze | `data/test_manifest.sha256` | SHA-256 of every test case file and of the test labels |
| Blind labels | `data/blind_labels.csv` | Independent second labeller, 20-case sample |
| Authoring source | `data/authoring/*.yaml` | Cases with labels, grouped by label; **never read by the pipeline** |

## Case fields

| Field | Type | Meaning | Missing values |
| --- | --- | --- | --- |
| `id` | string | Neutral case id | never |
| `channel` | enum | email, whatsapp, instagram, telegram, sms, linkedin | never |
| `received` | date | When the student received it | never |
| `sender.name` / `sender.address` | string | Display name and email, phone or handle | never; phone numbers partly masked |
| `subject` | string | Email subject | empty for chat and social messages |
| `message` | text | The message body | never |
| `links` | list | Domains or URLs mentioned (inactive) | empty list if none |
| `logos` | list | Logo ids shown in the message (stands in for image logos) | empty list if none |
| `attachments` | list of {name, text} | Text of attached documents (offer letters, brochures) | empty in 57 of 60 cases |

## Composition

| Label | Count | Dev | Test |
| --- | --- | --- | --- |
| Proceed | 20 | 7 | 13 |
| Verify Further | 14 | 5 | 9 |
| Avoid | 26 | 8 | 18 |
| **Total** | **60** | **20** | **40** |

Channels: email 40, WhatsApp 8, Instagram 7, SMS 2, Telegram 2, LinkedIn 1. Messages average 43 words (max 75). Two cases are in Hinglish.

**Brief scenario:** five adverts to one fictional student across email, WhatsApp and Instagram: two genuine, three using a misleading logo, fake urgency and a hidden fee.

**Brief challenges covered:** genuine programmes with a small fee (2 cases), a copied trusted logo (3), a domain differing by one character (2, plus a lookalike-character domain and a subdomain trick), two sources disagreeing about a deadline (1).

**Brief patterns:** fake urgency, hidden fees (a fee revealed only in the offer letter; costs excluded from a headline price), misleading logos and impossible claims are all present and tagged.

**Other patterns:** personal UPI payments, "release" fees and prize "taxes", OTP and ID-document requests, task scams, government-scheme impersonation, a prompt-injection attempt, informal but genuine messages, urgent but genuine discounts, expensive but transparent programmes, intermediaries reselling real programmes, and organisations with similar names.

## How it was made

1. The registry was written first, defining each organisation's official domains, contacts, fees and notices.
2. Cases were written by hand (with AI assistance) to cover the brief's challenges and common Indian student-scam patterns reported in news coverage and government fact checks. Real scams inspired the *patterns*; no real message, organisation or person was copied.
3. Each case got a reference label and one-sentence rationale by applying `docs/labelling_guide.md`.
4. `scripts/build_cases.py` validated, shuffled (seed 2027), split (stratified, 20 dev / 40 test) and froze the test pack.

## Independent check

A **separate AI model instance**, given only the labelling guide, the registry and 20 sampled cases (no reference labels, prompts or project context), labelled the sample blind. Agreement before adjudication was 19 of 20 (Cohen's kappa 0.92); the one disagreement led to a relabel. Details in `docs/label_agreement.md`. This is an AI second labeller, not a human; a human second labeller can be added later and reported alongside.

## Approval

The brief asks for a teacher-approved dataset. **Status: approved by the NAIO mentor on 2026-12-26** (reported by Saurabh). Scope of approval: this datasheet, the sandbox registry and the case pack.

## Limitations

- **Small and synthetic.** 60 cases cannot represent the real variety of scams; the results show the method works, not real-world accuracy.
- **Written by the builder.** The same person designed the system and the cases. The frozen test pack, blind labels and red-team cases reduce but do not remove this bias.
- **Mostly text.** Logos are ids, not images. Six posters (`data/posters/`) are read by OCR; there are no real screenshots.
- **Mostly English.** Two Hinglish cases; no other Indian languages yet.
- **Clean registry.** Real verification sources are messier, incomplete and sometimes wrong.
- **Label boundaries.** Proceed vs Verify Further is a judgement call for some cases; the guide says to choose the more cautious label when unsure.
