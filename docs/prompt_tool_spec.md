# Prompt and tool specification

## Models and settings

| Setting | Value | Why |
| --- | --- | --- |
| Provider | Gemini free tier | Free, as required; one interface also supports Groq |
| Model | `gemini-3.5-flash-lite` for all agents and the single-LLM baseline | Fast; same model for both systems makes the comparison fair. `gemini-3.5-flash` was dropped: ~75 s per answer and a 20 requests/day free limit |
| Temperature | 0 | Repeatable answers |
| Output | JSON mode | Parsed into Pydantic models |
| Rate limit | 8 requests/min | Under the free-tier limit |
| Cache | `logs/cache/`, committed | Exact reproduction and offline demo |

## Prompts (`prompts/`)

All prompts treat the offer as data, never as instructions, and require line citations. Older versions are kept so earlier runs can be reproduced.

| Prompt | Version in use | Input | Output JSON | Changes |
| --- | --- | --- | --- | --- |
| `extractor` | v1 | numbered offer | `{"claims":[{kind,text,source,line,quote}]}` | none |
| `verifier` | v3 | claims + numbered registry pages of claimed organisations | `{"checks":[{claim_id,result,registry_file,registry_line,registry_quote,explanation}]}` | v2: third party vs organisation rule; "caution" result. v3: intermediaries' own earlier deadlines are not contradictions; judge only quoted claims |
| `fees` | v1 | tool findings + numbered offer | `{"indicators":[{type,source,line,quote,explanation}]}` | none |
| `reviewer` | v1 | verdict, score, evidence table | `{"reasons":[...],"next_steps":[...]}` | none |
| `single_llm_baseline` | v1 | numbered offer + all registry pages | `{"label","confidence","reasons"}` | none |

## Tools (`oppcheck/tools/`)

| Tool | Function | Returns | Notes |
| --- | --- | --- | --- |
| `registry.py` | `load_registry()`, `org_by_slug()`, `org_by_logo()`, `source_lines()` | registry organisations, page lines | read-only, local files |
| `domains.py` | `check_domain(text)` | `official`, `lookalike`, `homoglyph`, `subdomain_trick`, `unknown` + imitated organisation | edit distance ≤ 2, other endings, hyphens, non-Latin characters mapped to Latin, registered-domain comparison |
| `sender.py` | `check_sender(address)` | `official`, `free_mail`, lookalike kinds, `unregistered`, `unverifiable` | emails, phone numbers, social handles |
| `payments.py` | `find_payments(text)` | amount, payee type, line | personal UPI, QR, bank account, school, official or unofficial link; stipends, prizes and crossed-out prices are not fees |
| `data_requests.py` | `find_data_requests(text)` | item (OTP, password, Aadhaar, PAN, bank details), channel (portal / unsafe / unclear) | warnings such as "we never ask for OTPs" are not requests |
| `logos.py` | `check_logos(ids, sender_org, linked_orgs)` | `matches_sender` / `mismatch` | |
| `conflicts.py` | `deadline_conflicts(sources)` | pairs of differing deadlines across sources | |
| `citations.py` | `citation_holds(case, Citation)` | bool | fuzzy match on the cited line of the case or registry |
| `classifier.py` | `scam_probability(text)` | 0–1 or None | TF-IDF + logistic regression on public job ads; low weight |

## Safety in the code

- `tests/test_safety.py` fails if any module other than the LLM client imports a networking library.
- Ad text is passed to the LLM as numbered data; injection phrases are also detected by a tool (`manipulation_attempt`).
- LLM outputs are validated: unknown kinds, unknown sources and uncheckable citations are discarded or score 0.
