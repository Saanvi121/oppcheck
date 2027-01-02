# Architecture

Veriscope is four agents in a LangGraph state machine. Deterministic tools do the checking; the LLM extracts claims, compares them with the registry, judges terms and explains. Every LLM finding must cite a line that the reviewer can verify.

```mermaid
flowchart TD
    A[Offer bundle<br/>message, attachments, sender, links, logos] --> B
    N[New evidence<br/>added live] -.re-run.-> B
    B[1 Claim Extractor<br/>tools + LLM] --> C[2 Org Verifier<br/>sender, domains, logos, registry comparison]
    C --> D[3 Fee & Terms Analyst<br/>payee, registry fees, data requests, terms]
    D --> E{4 Evidence Reviewer<br/>citation check, conflicts}
    E -- citation failed, max 2 --> C2[Verifier re-check]
    E -- citation failed, max 2 --> D2[Fee analyst re-check]
    C2 --> E
    D2 --> E
    E --> F[Score + hard rules]
    F -- confident --> G[Verdict card<br/>Proceed / Verify Further / Avoid]
    F -- unsure or high stakes --> H[Human review<br/>escalation checklist]
    R[(Sandbox registry<br/>websites, notices,<br/>registration documents)] --- C
    R --- D
```

Verifier and Fee Analyst are independent and could run in parallel; they run in sequence so traces and cached LLM answers are deterministic, which makes every evaluation reproducible.

## Agents and hand-offs

| Agent | Reads | Deterministic tools | LLM role (prompt) | Writes |
| --- | --- | --- | --- | --- |
| 1 Claim Extractor | the case | payments, data requests, deadlines, injection patterns | claims the tools cannot find: identity, promises, pressure, manipulation (`extractor_v1`) | `Claim[]` with source, line, quote; LLM claims whose quote is not on the cited line are dropped |
| 2 Org Verifier | claims, registry | sender check, domain check (lookalike, lookalike characters, subdomain trick), logo check, org matching | compare claims with the claimed organisation's registry pages: supported / contradicted / caution / not covered (`verifier_v3`) | `Evidence[]`, `claimed_orgs` |
| 3 Fee & Terms Analyst | claims, registry, case | payee type, registry fee amounts and channels, sensitive data channel, pressure wording, text classifier | plausibility of terms: impossible promises, unsolicited wins, disproportionate or hidden fees, legitimate terms (`fees_v1`) | `Evidence[]` |
| 4 Evidence Reviewer | all evidence | citation checker, cross-source conflict detector, scoring rule, hard rules | plain-language reasons and next steps from the evidence table only (`reviewer_v1`) | `SendBack` or `Verdict` |

All hand-offs are Pydantic models in `oppcheck/agents/state.py`: `Claim`, `Evidence`, `SendBack`, `Verdict`, `RunState`. The run's `trace` records each hand-off in plain words and is shown in the app.

## Verification loop

1. Every LLM evidence row carries a citation (registry file and line, or message line and quote).
2. The reviewer re-checks it with `tools/citations.py` (fuzzy match ≥ 85 on the cited line).
3. A failed citation scores 0 and the responsible agent is sent back with the claim ids and a stricter note; at most 2 rounds.
4. After the loop, anything still unverified stays visible in the table, marked "failed", with no effect on the score.

## Live re-planning

`add_evidence()` appends a new supplied document and re-runs the graph; `evidence_diff()` lists added and removed evidence and the verdict change. The app's **Add new evidence** panel uses it.

## Resilience

- If the LLM is unavailable, rate-limited or returns invalid JSON, each agent falls back to its tools, and the pipeline still produces a full verdict.
- All LLM calls go through one client (`oppcheck/llm.py`): rate limiter, disk cache, offline mode, per-call log.
- The demo replays cached answers, so it needs no internet.

## Data

- `data/registry/`: 12 fictional organisations (index + citable pages + registration documents), the only trusted evidence.
- `data/cases/`: 60 label-free cases (20 dev / 40 frozen test); `data/redteam/`: 24 independently written adversarial and fairness cases.
- `data/public/`: the public fake job postings dataset, used only to train the classifier.
