# Real-world check: fakes debunked by PIB Fact Check

The main dataset is synthetic. That was by design, because the brief says to use fictional offers. To see whether Veriscope's rules hold up on what students actually receive, we rebuilt **20 real student-targeted fakes** that India's official fact-check unit (PIB Fact Check) has debunked. We added **4 controls** that follow how genuine government schemes communicate.

Files: `data/real_world/` (cases, `labels.csv` with the debunk and a source link for every fake, `heldout_manifest.sha256`). Build scripts: `scripts/build_real_world.py`, `scripts/build_real_world_heldout.py`.

## How the cases were made

- Each case is **written in our own words** from the facts reported in the fact-check coverage: the scheme's name, the channel, and what it asked for (fee, Aadhaar, bank details, form). No original message text is copied.
- The domains named in the debunks are **defanged** to the reserved `.example` ending, so nothing in the dataset is a live link. Official `.gov.in` and `.nic.in` addresses are kept only in the controls.
- A fake website is represented as an email from the site's contact address carrying the site's pitch.
- Labels: every debunked fake is **Avoid**. The controls are **Verify Further**, because these government bodies are not in our sandbox registry, so the right advice is to confirm on the official portal. Avoid would be a false alarm.
- Coverage:
  - laptop schemes, scholarships and the National Sports Scholarship
  - the fake MSME/MCA internship
  - a fake CBSE board exam fee site
  - government job and recruitment fee sites
  - 4 messages in Hindi (Devanagari script)

## What we changed, and the held-out check

Running the first 15 fakes and 4 controls (R01–R15, L01–L04) showed two gaps. We fixed both:

1. **A government claim made through a non-government channel.** Nearly every debunk follows one pattern: the message claims a ministry, "Yojana", CBSE or "Government of India", but collects money or data through a `.com` or `.org` site, a Google Form, a Gmail address or a chat number. Real schemes run on `.gov.in` or `.nic.in`. This needs no list of real schemes. The claim plus the unofficial channel is the flag (+35, and it counts as a concrete red flag). Code: `oppcheck/tools/government.py`.
2. **Hindi in Devanagari script.** Fees (शुल्क, भुगतान), Aadhaar (आधार), bank details (बैंक खाता), OTP and password, urgency (अंतिम तिथि, जल्दी करें), "guarantee" (गारंटी), unsafe channels (व्हाट्सएप, भेजें) and Hindi safety warnings ("कभी भी किसी को न भेजें" is a warning, not a request).

Those first 19 cases were used to build these rules, so their scores are **development results, not a test**.

To get an honest number, we then wrote **5 more fakes (H01–H05)** from different debunks. We hashed and committed them (commit `900450f`), committed the frozen rules, and ran them **once**, with no changes afterwards.

## Results (24 cases: 20 fakes, 4 controls)

| System | Correct (all 24) | Held-out H01–H05 | Fakes told "Proceed" | Genuine-style controls marked Avoid |
|---|---|---|---|---|
| Keyword baseline | 13 / 24 | — | **7** | 3 of 4 |
| Single LLM (same free model) | 20 / 24 | 5 / 5 | 0 | 0 (but all 4 marked **Proceed**) |
| Veriscope tools only | 23 / 24 | 4 / 5 | 0 | 0 |
| **Veriscope agents** | **24 / 24** | **5 / 5** | **0** | **0** |

Run folders: `logs/runs/*_realworld`.

What this shows:
- **The keyword filter fails on real fakes.** It waves through 7 of the 20 because many real fakes contain no scary words ("check eligibility and apply").
- **The single LLM catches the fakes but over-trusts.** It tells students to Proceed on all 4 government-style messages, even though it cannot check them. Veriscope says to verify on the official portal.
- **Tools-only missed H03 on the held-out set.** That message names the National Scholarship Portal but asks for no fee or data, only a "claim here" link. Tools-only rated it Verify Further, which is safe but not Avoid. The agents caught it as an impossible promise (₹10,000 to every college student). We did not tune the rules on it.

## Limits

- These are reconstructions, not the original messages (we cannot copy them), and the set is small: 24 cases, 5 held out.
- One person (an AI, under the student's supervision) wrote both the cases and the rules. The held-out batch reduces that bias but does not remove it.
- The controls are written to follow official patterns; they are not copies of real notices.
- A fake that uses a real `.gov.in` address, through a hacked page or a spoofed sender, would get past the government-channel rule. The other rules (personal UPI, unsafe data requests) still apply.
