# Veriscope (oppcheck): QA and architecture audit

Reviewer role: QA engineer and senior software architect (security, performance, accessibility).
Date: 2027-01-02. Scope: a copy of `/home/claude/oppcheck` at `/tmp/audit_qa/repo`. The original repo was not modified.
App run with `streamlit run app/streamlit_app.py --server.headless true --server.port 8611`. Streamlit 1.69.0, pypdf 6.21.4, Pillow 12.3.0, Tesseract installed.
Browser: Playwright Chromium, viewports 1440x900, 820x1180 and 390x844. A second instance on port 8613 was started with a fake `GEMINI_API_KEY` to exercise live mode. Both servers have been stopped.
**Snapshot note:** every finding and line number below comes from a copy of the codebase taken at the start of this audit (before the v7 audit fixes). The main codebase at `/home/claude/oppcheck` has changed since then, so re-check each finding against the current code before acting on it.
Harness scripts (for reproduction): `/home/claude/audit/qa_harness/`. Screenshots and downloaded reports: `/home/claude/audit/shots/`.

Known harmless noise, not counted as app bugs: on every deep link, `GET /<page>/_stcore/health` and `/<page>/_stcore/host-config` return 404 and log "Failed to load resource" to the console. The results page logs one Vega warning ("Domains that should be unioned has conflicting sort properties"). The sandbox blocks Google Fonts (ERR_BLOCKED_BY_ORB).

## Summary

- Test suite: `python -m pytest -q` gives **109 passed in 11.67s**.
- HTML escaping held everywhere I tested: the file header, the letter, links, the report, filenames and the sender. `<script>`/`onerror` payloads never ran (`window.__xss` stayed 0) and the downloaded report is escaped. The components v2 hero and accordion contain only static, escaped content with no user data. No code path fetches URLs, so there is no SSRF route. Reduced motion is respected. The API key was never shown or logged.
- The most serious problems are these:
  - **Q1:** uploads can exhaust server CPU and memory.
  - **Q2:** edits to sender name, subject or channel are silently ignored, and re-investigating uses the stale case.
  - **Q3:** corrupt files crash the page with full tracebacks.
  - **Q4:** Markdown injection is possible in several `st.markdown` sites. I confirmed that the browser fetches an injected image.
  - **Q5–Q9:** problems with data persistence, secrets hygiene and quota logic.

## Test log

| # | What I did | Expected | Actual | Result | Evidence |
|---|---|---|---|---|---|
| T1 | `python -m pytest -q` | all pass | 109 passed, 11.67s | PASS | console |
| T2 | Loaded all 6 pages (/, /check, /behind-the-verdict, /results, /review, /about) at 3 viewports | render, no exceptions, no horizontal overflow | All rendered, no `stException`, `document.scrollWidth == innerWidth` everywhere. The only overflow candidates were `dvn-stack` inside st.dataframe/Vega, which is internal scrolling and not page overflow | PASS | `shots/visit_{desktop,tablet,mobile}_*.png` |
| T3 | Timing | fast | Cold start: hero visible at 1.5s, full home with the sample report at 2.3s. Warm home 0.6s. Results chart 1.0s. Each page about 1.2s | PASS | qa_harness/visit.py |
| T4 | Hero: each claim, chips, Next/Previous, click a selected claim to deselect, the 3 modes, slider (programmatic input plus a mouse click), Investigate all claims, summary, Start over/Reset, the 2 CTA scroll buttons (desktop + mobile) | all work | All worked. Progress counter went 0→7, summary appeared, reset restored the "As advertised" state, CTAs scrolled `stMain`. The mobile slider mouse click did not move the handle, but the programmatic input did (the slider was probably outside the viewport; inconclusive) | PASS | `shots/hero_desktop_*.png`, `hero_mobile_*.png` |
| T5 | Hero keyboard: Tab order, Enter/Space on a claim, ArrowLeft/Right, Escape, Enter on a chip, Enter on "Next claim", compare slider arrows | operable, visible focus | Tab order is logical with a lime focus ring. Enter, Space, arrows and Escape work. **After Enter on "Next claim" focus falls to `<BODY>`** (Q11). **Focused slider has opacity 0, so there is no focus indicator** (Q13) | PARTIAL | `shots/kb_slider_focus.png`, qa_harness/kb.py |
| T6 | Accordion keyboard: Enter, Space, ArrowUp/Down; aria-expanded and aria-hidden | operable | Works. aria-expanded and aria-hidden toggle correctly. No duplicate ids | PASS | `shots/kb_accordion_focus.png` |
| T7 | ARIA snapshot of home | correct roles | Hero chips are exposed as `listitem`, not `button`, so the pressed state is lost (Q12). Advert claim buttons have an aria-label that differs from the visible text (Q15) | FAIL | qa_harness/a11y.py output |
| T8 | Reduced motion (emulated `reduce` vs `no-preference`) | no animation | With `reduce`: no scan, clip is instant, marker animation `none`, accordion transition 0s, Investigate-all selects immediately | PASS | qa_harness/rm.py |
| T9 | Contrast computation (WCAG formula) and DOM scan for `rgb(111,114,117)` text | ≥4.5:1 for small text | Several fail (Q14) | FAIL | table in Q14 |
| T10 | Home checker: empty submit | error | "Paste the text of the offer…" error | PASS | `shots/homechk_empty.png` |
| T11 | Home checker: text + sender → Investigate | navigates to /check and runs | 1.5s to verdict (Avoid) | PASS | `shots/homechk_text.png` |
| T12 | HTML/script in message, sender, subject, sender name, links | escaped | Escaped in the header, letter and links. No script ran | PASS | `shots/homechk_xss.png`, `check_own_xss.png` |
| T13 | 20k-char and 60k-char message | handled | Both investigated in about 1.6s. The 60k message is silently cut to 20k with no note (Q18) | PASS (note) | homechk long20k/long60k |
| T14 | Upload poster PNG, text PDF, TXT, filename `<img src=x onerror=alert(9)>.txt` | read, escaped | OCR 94/100 used as the message. PDF read (1 page). TXT read. Malicious filename shown escaped in the caption and the "Attachment:" label | PASS | `shots/homechk_img.png`, `homechk_evilname.png` |
| T15 | Upload `.exe` | rejected | Client-side "application/x-msdownload files are not allowed" | PASS | corrupt.py output |
| T16 | Upload corrupt PDF, corrupt PNG | friendly note | **Uncaught `PdfStreamError` / `OSError` with full traceback and server paths. The Investigate button disappears** | FAIL (Q3) | `shots/upload_corrupt_pdf_exception.png`, `upload_corrupt_png_exception.png` |
| T17 | Upload 74-byte 1x300 PNG | quick | Server upscales it to 1000x300000. After 6s, **TesseractError traceback** | FAIL (Q1, Q3) | `shots/upload_thin_png_exception.png` |
| T18 | Offline: `read_upload` on an 82-byte 1x1000 PNG, a 150KB 6000x6000 text PNG, a 433-byte blank 5000pt PDF, an encrypted PDF, a Flate bomb PDF | bounded | 82 B → **2,042 MB peak RSS, 17.2s**, then an exception. 150KB PNG → **176.4s** of OCR. 433 B PDF → **988 MB RSS, 4.0s**. Encrypted → `FileNotDecryptedError` uncaught. Flate bomb → pypdf `LimitReachedError` (pypdf protects itself, but the error is uncaught) | FAIL (Q1, Q3) | qa_harness/edge.py, edge2.py, edge3.py, bomb.py |
| T19 | Upload 10.8MB TXT, 150MB TXT | refused early | 10.8MB: "larger than 8 MB, skipped". 150MB: **fully uploaded and accepted by the server (limit 200MB)**, RSS 316→460MB and not released after the session closed. The UI says "200MB per file" | FAIL (Q5) | `shots/visit_mobile_check.png` |
| T20 | Check page: every source. Ananya's inbox (5 items), Poster (6 examples), Dataset (C001, C002, C011), Red-team (FV1a, FV1b, RT15), Real fake (R01, R02, L04), Your own offer | all investigate | All gave verdicts in 1.45–2.99s with no exceptions. The "Fact-check coverage" link appears for debunked cases and not for the control | PASS | `shots/check_inbox_*.png`, `check_realfake.png` |
| T21 | Own offer: logos multiselect (including "Select all"), all 8 channel options | work | Work | PASS | checkflow.py |
| T22 | Student's situation: date → June 2027, fee limit 1000, "Cannot pay anything", travel off | fit updates live | Deadline "passed", cost Yes, then No with waiver hint, travel "No". Fit is recomputed without re-investigating | PASS | checkflow.py |
| T23 | Strictness −10/0/+5/+10 (keyboard) and re-investigate; FV2a (score 61) at +5 | thresholds move | Confidence changes (57→52%), but the stamp still reads "Proceed under 30 … Avoid over 65", and the result is not marked stale after the slider moves (Q16). FV2a stays Verify Further because of the documented "no concrete red flag" cap, which is correct | PARTIAL | `shots/strict_stale.png`, `strict_plus5_stamp.png` |
| T24 | AI agents toggle: Saved answers only / Automatic | caption and behaviour change | Caption changes. Investigation 1.17s | PASS | checkflow.py |
| T25 | Add new evidence: empty text, then text with a deadline and fee | warning; diff | Warning "Type or paste the new document first." Diff "What changed…" shown, verdict Proceed→Avoid | PASS | `shots/check_after_add_evidence.png` |
| T26 | Document name `![p](http://127.0.0.1:8612/docname.png) [clickme](…)` with a local listener | rendered as text | **The browser fetched `/docname.png` from the listener.** Images render in the "Attachment:" expander label and in the "New (+15): … attachment … says" line, and a live link is created | FAIL (Q4) | `shots/markdown_injection_docname.png` |
| T27 | Download report (XSS case and normal case), open it in a browser | escaped, opens | Opens. Title and body escaped (`&lt;script&gt;`), no raw `<script`/`<img src=x`, no dialogs, no overflow. The report requests Google Fonts | PASS (note Q20) | `shots/report_xss.png`, `report_download.png`, `downloaded_report*.html` |
| T28 | Send to human review → tick 3 checkboxes, "Change to Avoid", note with a name, phone number and HTML → Save review | saved, no PII | Success "3 of 6". **The name, phone number and HTML were written verbatim to `logs/reviews.jsonl` in the app directory** (Q6) | FAIL (Q6) | reviews.jsonl content below |
| T29 | Review page with no result, then its "Check an opportunity" button | empty state, navigate | Works | PASS | misc.py |
| T30 | Results page: every evaluation-set radio (5) at 3 viewports; "Every saved run" expander | chart + table | Chart and 2 dataframes for each, no exceptions | PASS | `shots/results_*_last.png` |
| T31 | Method/about pages; open all 9 accordion files | work | Works (8 toggled open, the first toggled closed) | PASS | `shots/behind-the-verdict_*_expanded.png` |
| T32 | Top nav at desktop, the "1 more" overflow at tablet, sidebar nav at mobile | all pages reachable | Reachable. At 820px the primary CTA "Check an opportunity" is hidden in "1 more". On mobile the sidebar stays open after navigation and stays open across a reload, covering the page (Q17) | PARTIAL | `shots/tablet_nav_more.png`, `visit_tablet_home.png`, `mobile_sample_fail.png` |
| T33 | Home samples ×3 and "Open this case in the checker", "How findings become a verdict", final CTA (3 viewports) | navigate + autorun | All work. 1.5–2.0s to verdict. On mobile the assessment appears above the message | PASS | `shots/sample_*_check.png`, `mobile_check_result_full.png` |
| T34 | Clicked Investigate 6 times in 0.7s | one consistent result | No error. 3 runs were recorded in history and the final state is consistent | PASS | strict.py |
| T35 | Switched source mid-investigation (to Dataset, then to Poster) | no crash | No crash. The old result was dropped and an empty state shown for the new case | PASS | strict.py |
| T36 | Own offer: investigate, then edit Sender's name, Subject and channel, then press Investigate again | new case is investigated | **The header, letter and verdict still show the old case ("Whatsapp from Unknown sender", "None from the registry"). Only changing the sender address refreshed it (then "Email from Nexora Technologies HR", org named Nexora)** | FAIL (Q2) | `shots/stale_case.png`, qa_harness/stale.py |
| T37 | Poster source: upload a 1x300 PNG in the sidebar uploader | note | TesseractError traceback. Everything below `pick_case()` (Settings, Strictness, situation) stops rendering | FAIL (Q1, Q3) | `shots/poster_thin_exception.png` |
| T38 | Live mode with a fake key (port 8613): session A investigates a new message; session B reloads | failure contained | A: warning "the Gemini key was rejected…", verdict from tools in 3.0s, key not in the page. **B (a different session) now shows "AI agents are set up, but the last attempt failed: …"** (Q10) | PARTIAL | live.py output |
| T39 | grep for the key in logs and the page after the live failure | absent | Absent | PASS | live.py |

`logs/reviews.jsonl` written by T28:
```
{"time": "2027-01-02T16:20:55", "case": "C003", "system_verdict": "Avoid", "human_decision": "Change to Avoid", "checklist_items_done": 3, "note": "My name is Test Student, phone 9876543210 <img src=x onerror=\"window.__xss=1\"><script>window.__xss=2</script>"}
```

## Findings

### Q1. HIGH: Image and PDF processing lets a tiny upload use gigabytes of memory and minutes of CPU (DoS)
**Evidence (T17, T18, T37):**
- An 82-byte 1x1000 PNG reached 2,042 MB peak RSS and took 17.2s, then raised `TesseractError: Image too large (1000, 1000000)`.
- A 150KB 6000x6000 PNG blocked for 176s in OCR (eng+hin).
- A 433-byte PDF with a blank 5000x5000pt page took 988 MB RSS and 4s. Up to 5 pages are rendered, and PDF pages can be up to 14400pt, which at scale 2 is about 3.3 GB per page bitmap.
- Each session can upload up to 6 files per rerun. The Poster sidebar uploader re-runs OCR on every rerun because it is uncached.

**Root cause:**
- `oppcheck/tools/ocr.py:27-29`: the image is upscaled so that its *shortest* side reaches 1000px, with no cap on the long side or on total pixels.
- `ocr.py:40-42`: `Image.open` has no pixel limit (PIL only warns below 178 MP), and `pytesseract.image_to_data` has no `timeout`.
- `oppcheck/demo.py:259-262`: `pdf[i].render(scale=2)` runs with no page-size check.
- `app/views/check.py:55-68`: the Poster upload calls `demo.case_from_image` on every script run with no size check and no cache.
- All of this runs on the Streamlit script thread.

**Fix:**
- Before decoding, check `Image.open(...).size` and reject anything over about 25 MP, and set `Image.MAX_IMAGE_PIXELS = 40_000_000`.
- Upscale with `scale = min(1000 / min(w, h), 4000 / max(w, h), 3)`.
- Pass `timeout=20` to `image_to_data`.
- For PDFs, read `page.get_size()` and cap the render so that `scale * max(w, h) <= 3000px`, and OCR at most 3 pages.
- Route the Poster uploader through the same cached, size-checked `intake._read`.
- Consider running OCR in a `concurrent.futures` process pool with a hard timeout.

### Q2. HIGH: Edits to sender name, subject and channel are silently ignored; "Investigate" re-checks the stale case
**Evidence (T36):** After investigating, I changed the Sender's name to "Nexora Technologies HR", the subject to a Nexora one and the channel to email. The page still showed "Whatsapp from Unknown sender", "Organisation named: None from the registry", and pressing Investigate returned the old result. The edits only took effect after the sender *address* changed. A student can therefore get a verdict that does not reflect what they typed. Organisation detection uses the sender name and subject (`style.claimed_org`, `verifier.mentioned_orgs`).

**Root cause:** `app/views/check.py:129-132`. `key_now` omits `case.channel`, `case.sender.name`, `case.subject` and attachment names, so `active_case` is not replaced. The Investigate button uses `st.session_state.active_case` (line 169, then 192-193).

**Fix:** Key on the whole case, for example `key_now = case.model_dump_json(exclude={"received"}) if case else None`, or a hash of it. Also have the Investigate button always use the freshly built `case` for the OWN source.

### Q3. MEDIUM: Corrupt, encrypted or oversized files crash the page with full tracebacks and server paths
**Evidence (T16, T17, T18, T37):**
- `PdfStreamError`, `OSError: Truncated File Read`, `TesseractError`, `FileNotDecryptedError` and pypdf `LimitReachedError` all surface as red exception boxes that include `File "/tmp/audit_qa/repo/app/views/home.py", line 35…`.
- The rest of the script stops. On home, the Investigate button disappears. On check with the Poster source, the whole Settings sidebar vanishes.

**Root cause:**
- `oppcheck/demo.py:240-273` (`read_upload`) and `demo.case_from_image` have no try/except.
- `.streamlit/config.toml` has no `[client] showErrorDetails`, so the default shows full tracebacks.

**Fix:**
- Wrap each reader branch in `try/except Exception` and return `("", None, f"{name}: this file couldn't be read (damaged, password-protected or too large), so it was skipped.")`. Do the same around `case_from_image` in `check.py:68`.
- Add `[client]\nshowErrorDetails = "none"` (or `"type"`) for the hosted deployment.

### Q4. MEDIUM: Markdown injection in `st.markdown` outputs (remote images and links)
**Evidence (T26):** With a Document name of `![p](http://127.0.0.1:8612/docname.png)`, the browser made a GET to the listener. The image rendered twice: in the "Attachment:" expander label and in "New (+15): … attachment … says 20 Feb 2027". `[clickme](…)` became a live link.

The same sinks render model-generated text in live mode: `v.reasons` and `v.next_steps` (the reviewer LLM), `e.explanation` from LLM indicators (`fees.py:206`, `verifier.py:211`), and trace text with send-back reasons. A message crafted to steer the model could therefore plant a tracking image or a phishing link inside Veriscope's own "Why"/"What to do next", which students are told to trust. I could not exercise this live path because there is no API key. Uploaded filenames cannot contain `/`, so URL injection through a filename is limited, but Markdown formatting still applies.

**Root cause:** `app/views/check.py:188` (`st.expander(f"Attachment: {a.name}")`), `226`, `228`, `236`, `238`, `250`, `252` and `145` (`progress.write`). These are all Markdown contexts.

**Fix:**
- Render these lists through the existing escaped HTML helpers (`style.esc`) with `unsafe_allow_html=True`, or escape Markdown metacharacters before `st.markdown`. A helper that backslash-escapes `\`*_[]()!#<>|~:` is enough.
- Use `st.expander(f"Attachment: {a.name}")` only after escaping, or use `st.text` inside the expander.
- Optionally drop model-authored `reasons`/`next_steps` that contain `http`, `](` or `![`.

### Q5. MEDIUM: The server accepts 200 MB uploads even though the app refuses anything over 8 MB
**Evidence (T19):**
- A 150 MB file was fully received. Server RSS went from 316 to 460 MB and stayed there after the session closed.
- The uploader advertises "200MB per file".
- Up to 6 files per rerun are each `getvalue()`'d and sha256-hashed (`intake.py:51-56`), and hashed again by `st.cache_data` because `data` is a parameter.
- `_read` caches the full, untruncated extracted text (up to 8 MB per entry, `max_entries=64`, shared by the process).

**Root cause:** `.streamlit/config.toml` has no `server.maxUploadSize`. `app/intake.py:18` caches the untruncated text. `demo.MAX_BYTES` is only checked after the upload is complete.

**Fix:**
- Set `[server]\nmaxUploadSize = 8` (MB). It also fixes the "200MB" label.
- Make `_read` take only `(name, digest)` and read the bytes from session state, or use `hash_funcs={bytes: lambda b: hashlib.sha256(b).hexdigest()}` to hash once.
- Truncate the text to `MAX_TEXT` before caching.
- Lower `max_entries` or add `ttl`.

### Q6. MEDIUM: Human-review notes (possible PII) persist in a shared file in the app directory that git does not ignore
**Evidence (T28):** The note "My name is Test Student, phone 9876543210 …" was stored verbatim in `logs/reviews.jsonl`. `git check-ignore logs/reviews.jsonl` returns nothing, so the file would be committed by `git add .`. The file is shared by all visitors and has no access control. "Save review" can be clicked repeatedly, which appends duplicates, and there is no rate limit, so the disk can be filled at 500 chars per click. Every own offer is saved as `case: "CUSTOM"`, so reviews cannot be linked to an investigation.

**Root cause:** `oppcheck/demo.py:19` (`REVIEWS = ROOT/"logs"/"reviews.jsonl"`) and `demo.py:168-174`. `.gitignore` only lists `logs/usage/`.

**Fix:**
- Add `logs/reviews.jsonl` to `.gitignore`.
- Store reviews outside the repo (an env-configurable path), or keep them only in `st.session_state` for the demo.
- Scrub digits and emails from notes, or refuse notes that match phone or email patterns.
- Disable the button after one save per result (for example, a session flag keyed on the result), and record a per-investigation UUID instead of "CUSTOM".

### Q7. MEDIUM: Secrets hygiene
**Evidence:** `git check-ignore .streamlit/secrets.toml` reports the file as not ignored. That is the standard local location for the Gemini key when imitating Streamlit Cloud, so a key added there would be committed by `git add .`.

`load_secrets` also accepts a generic `API_KEY` secret (`app/common.py:23`) and sends it to Google. If a deployment has an `API_KEY` for another service, that secret would be transmitted to a third party.

Positive checks:
- The key is never logged. `LLM._log` records only a 16-char hash of the prompt key.
- The key is never shown. `explain_ai_error` maps exceptions to fixed text.
- With a fake key, the key string was absent from the page and from `logs/` (T38, T39).

**Fix:** Add `.streamlit/secrets.toml` to `.gitignore`. Remove `"API_KEY"` from `KEY_NAMES`. Optionally add a pre-commit secret scan (gitleaks) in `.github/workflows/tests.yml`.

### Q8. MEDIUM: In live mode, the LLM cache writes responses that quote user messages into the repo directory, which the project says is committed
**Evidence:**
- The cached extractor and terms answers contain `"quote"` fields copied from the message, for example `logs/cache/…json` with `"quote": "Pay a Rs 50,000 deposit to reserve."`.
- In live mode, `LLM.complete` writes a new cache file for every new student message (`oppcheck/llm.py:173`) under `ROOT/logs/cache` (`llm.py:144`).
- `.gitignore` says "LLM response cache IS committed". A maintainer who runs the app locally on real messages and commits would publish students' message fragments.
- The writes are non-atomic `write_text` calls. Concurrent sessions producing the same key can read a half-written file, which raises `JSONDecodeError`. `AutoLLM` swallows that error as a "service failure" and disables live mode for the run. `DemoLLM` does not catch it and crashes.
- Nothing bounds growth beyond the daily budget.

**Fix:**
- When running the app (as opposed to evaluation), point `cache_dir` at a separate, git-ignored runtime directory (for example `logs/runtime_cache/` via an env var), and keep the committed cache read-only.
- Write atomically: write to `tmp`, then `os.replace`.
- Treat `JSONDecodeError` as a cache miss.

### Q9. MEDIUM: Quota and rate-limit protection is easy to bypass and not concurrency-safe
**Root cause and evidence from code review** (`oppcheck/demo.py`, `oppcheck/llm.py`, `app/views/check.py:93-102,146-147`):
- `LIVE_LIMIT_PER_SESSION` (demo.py:60) counts in `st.session_state`. Reloading the page creates a new session and resets it.
- The passcode is optional. If `DEMO_PASSCODE` is unset, anyone can spend the whole daily budget (350 calls), which starves other users and the judges.
- The daily counter (`_used_today` and `_count_live_call`, demo.py:321-337) is a read-modify-write on a JSON file with no lock, so concurrent sessions lose increments. On Streamlit Cloud the file is also on an ephemeral filesystem, so the counter resets on every container restart.
- The rate limiter (`LLM._wait_turn`, llm.py:153) is per `LLM` instance, and a new instance is created for every investigation. There is no process-wide requests-per-minute control, so concurrent users exceed the free-tier RPM and get 429s.
- Retries `time.sleep(5/10/20)` on the Streamlit script thread (llm.py:180-193). A network failure can keep a student waiting 35s or more on the first call, and every new session retries again because `ai_status()` still reports `live: True`.

**Fix:**
- Use a process-wide token bucket guarded by `threading.Lock` (module-level or `st.cache_resource`).
- Increment the counter under a lock with `fcntl.flock`, or use `st.cache_resource` with a lock. Persist the budget somewhere durable if it matters.
- After a failure, set a module-level "circuit open until T" flag (for example 5 minutes) so that new sessions skip live mode.
- Require `DEMO_PASSCODE` whenever a key is present on a public deployment.
- Limit per IP (`st.context.headers` plus `X-Forwarded-For`) rather than per session.

### Q10. LOW: `LAST_AI_ERROR` is a module-level global shared across sessions
**Evidence (T38):** Session B, which made no call, displayed "AI agents are set up, but the last attempt failed: the Gemini key was rejected…" after session A's failure. Session A's "why" is also read back from the global (`check.py:152`), so another user's concurrent success or failure can overwrite or clear it between A's run and A's render.

**Root cause:** `oppcheck/demo.py:339,380,385,393-394`.

**Fix:** Return the error on the `AutoLLM` instance (it already tracks `failed`) and store it in `st.session_state`. Keep a separate, lock-protected server-wide "circuit breaker" (Q9) for the status line.

### Q11. MEDIUM (accessibility): Keyboard focus is lost after "Next claim" / "Previous claim" in the hero
**Evidence (T5):** After pressing Enter on "Next claim", `document.activeElement` is `BODY`, so a keyboard or screen-reader user is sent back to the top of the page.

**Root cause:** `app/components.py:322-334`. `renderDetail()` replaces `box.innerHTML`, which destroys the focused button.

**Fix:** After re-rendering, if the trigger was a `[data-step]` button, re-focus the same `[data-step]` button in the new content (or the new `.dtitle` with `tabindex="-1"`).

### Q12. MEDIUM (accessibility): Hero chips lose their button role
**Evidence (T7):** The ARIA snapshot shows `listitem: 01 Guaranteed publication`, not a button. `aria-pressed` is therefore not exposed, and screen readers don't announce chips as actionable.

**Root cause:** `app/components.py:402` puts `role="listitem"` on the `<button>`.

**Fix:** Wrap each chip: `<div role="listitem"><button class="chip" …></button></div>`, or drop the list semantics entirely.

### Q13. LOW (accessibility): The compare slider has no visible focus indicator
**Evidence (T5):** The slider is focusable and arrow keys work (clip 50%→45%), but its computed `opacity` is 0, so the lime outline is invisible (`shots/kb_slider_focus.png`).

**Root cause:** `app/components.py:204`.

**Fix:** Add `.slider:focus-visible ~ .handle span, .layers:has(.slider:focus-visible) .handle span { box-shadow: 0 0 0 3px var(--vs-lime); }`, and set `aria-valuetext` (for example "45% forensic").

### Q14. MEDIUM (accessibility): Colour contrast of secondary text
Computed with the WCAG 2.x formula. Small-text threshold is 4.5:1.

| Text | Colours | Ratio | Where it is used (rendered sizes from DOM scan) |
|---|---|---|---|
| faint on obsidian | #6F7275 / #0C0D0F | **4.02** | hero `.tag`/`.hint` 12px, accordion `.ids` 11.5px and `.num`, agent names 12.5px |
| faint on graphite | #6F7275 / #191B1E | **3.57** | `.vs-file .k` labels 11.5px, `.oc-no` line numbers 11.2px, `.vs-item .w` evidence meta 12.2px, "Overall assessment" 12px |
| faint on raised | #6F7275 / #222427 | **3.22** | |
| muted at 50% opacity (`.vs-cat.none`) | ≈#525456 / #0C0D0F | **2.56** | "Nothing in this message for this check." |
| hero advert eyebrow | #9A7A2C / #FBFAF6 | **3.87** | "APPLICATIONS OPEN · CLASS 10–12" 11.5px |
| report faint | #7A7D80 / #FFF | **4.14** | printed report labels |
| muted on obsidian/graphite/raised | #999B9D | 6.97 / 6.19 / 5.58 | pass |
| lime on dark, dark on lime | #C8F15A / #0C0D0F | 14.99 | pass |
| orange, green on graphite | | 6.67, 8.88 | pass |

**Root cause:** `app/theme.py:18` (`faint`), `app/style.py:76` (`.vs-cat.none { opacity:.5 }`), `components.py:159`, `style.py:124`.

**Fix:**
- Raise `faint` to about `#85888B`, which gives ≈5.0:1 on #191B1E and 5.6:1 on #0C0D0F, or use `muted` for any text under 14px and keep `faint` for non-text decoration.
- Replace the opacity dimming with `color: var(--vs-muted)`.
- Use `#7D6321` for the eyebrow (≈5.3:1) and `#6B6E71` for the report's faint text.

### Q15. LOW (accessibility): Label-in-name mismatch and heading levels
- Advert claim buttons have `aria-label="Claim 02: University affiliation"` while the visible text is "In association with Northbridge University" (WCAG 2.5.3 Label in Name, which affects voice-control users). Root cause: `components.py:24-25`. Fix: put the visible text first, for example `aria-label="In association with Northbridge University (claim 02)"`, or use `aria-describedby` for the claim number.
- Findings headings jump from `h2` to `h5` ("Warning signs") in the home sample and the check page. Root cause: `style.py:327`. Fix: use `h3`/`h4` and style them.

### Q16. LOW: Strictness changes the thresholds but the UI keeps displaying 30/65, and the result is not marked stale
**Evidence (T23):** At strictness +5 and +10, confidence changed (57%→52%), but the stamp still said "Proceed under 30 … Avoid over 65" and the meter segments stayed at 30/35/35. Moving the slider left the previous verdict on screen with no hint that re-investigating is needed.

**Root cause:** `app/style.py:62` and `app/style.py:269` are hard-coded. `check.py:105` and `check.py:138-139` are not part of the result key.

**Fix:** Pass `lo`/`hi` to `stamp()` (and to the report) and build the meter `grid-template-columns` from them. Include `strict` in the displayed result's key, or show "Settings changed: press Investigate to apply".

### Q17. LOW (UX/responsive): Primary CTA hidden at tablet width; mobile sidebar behaviour
- At 820px, the lime "Check an opportunity" nav item is pushed into "1 more" (`shots/visit_tablet_home.png`, `tablet_nav_more.png`). Root cause: it is last in `app/streamlit_app.py:20-27`. Fix: put it first or second, or shorten the labels.
- On mobile, all offer sources, Strictness, AI mode and the student's situation live in the collapsed sidebar with no hint on the page. After choosing a page in the sidebar nav, the sidebar stays open and stays open after a reload, covering the content (`shots/mobile_sample_fail.png`). This is Streamlit's behaviour, but the check page relies on the sidebar. Fix: on narrow screens, add an on-page "Choose an example offer" expander, or a caption pointing to the » menu.

### Q18. LOW: Data consistency
- User-built cases use the real `date.today()` as "Received" (the page showed 2027-01-02). The sandbox "Today's date" default is 2027-01-15 and all sample cases use 2027-01-15, so deadline and fit reasoning mixes two clocks. Root cause: `oppcheck/demo.py:311`. Fix: use the sandbox date from the sidebar, or a shared constant.
- Messages over 20,000 characters are silently truncated (`demo.py:315`) and no note is shown (T13). Fix: append "Only the first 20,000 characters were checked." to `notes`, and set `max_chars` on the text area.

### Q19. LOW: Dependency metadata
- `requirements.txt` pins exact versions, which is good, but it omits `altair`, which `app/views/results.py` imports directly. It only works because Streamlit depends on it.
- `pyproject.toml` declares `streamlit>=1.38` although the app needs APIs from much later releases (`st.components.v2`, `width="stretch"`, `st.navigation(position="top")`). It also lists `matplotlib` but not `joblib`, `google-genai` (optional) or `altair`.
- There are no hashes or a lock file.

**Fix:** Add `altair==<installed>` to requirements. Align the pyproject lower bounds (`streamlit>=1.69`). Optionally use `pip-compile --generate-hashes`.

### Q20. INFO: Third-party requests and SSRF
- No code path opens user links. A grep for `requests|urllib|httpx|urlopen|socket|aiohttp` across `app/`, `oppcheck/` and `scripts/` found nothing, and the only network client is google-genai. Links are regex-extracted and displayed escaped. I confirm there is no SSRF route.
- Privacy note: the app theme, `GLOBAL_CSS @import` and the downloaded report (`style.py:381`) load Google Fonts. A parent opening the report therefore contacts Google, and offline the report falls back to system fonts. Fix: embed the fonts, or drop the `<link>` in the report.

## Things checked and found sound

- **Escaping in every `unsafe_allow_html` site in `app/*.py`.** All interpolated case data goes through `style.esc` (`html.escape(quote=True)`), including the letter, header, stamp reasons, findings, steps, categories and report. The remaining interpolations in home, method, about and results are static constants.
- **Components v2 HTML.** It is built only from `content.py` constants, escaped in Python, and the JS `esc()` is used for `innerHTML`. No user data is injected.
- **Passcode comparison** uses `hmac.compare_digest`.
- **Stability.** No console errors beyond the known 404s and the Vega warning. No page errors, no request failures other than fonts, and no horizontal page overflow at any viewport. Reruns after rapid clicking and after switching sources left a consistent state.

## Not tested

- Live-model behaviour with a valid API key. The Q4 LLM-output Markdown path and Q9 429/backoff timing were found by code review only; I tested live mode only with a fake key (T38).
- Real concurrent load (many simultaneous sessions). Q9 and Q10 races, and the non-atomic cache writes in Q8, were found by code review. The only cross-session check was the LAST_AI_ERROR leak with two sessions (T38).
- PDFs at the maximum 14400pt page size through the UI. The memory figure is extrapolated from a measured 5000pt page (988 MB).
- The mobile slider drag was inconclusive (T4). I did not use a screen reader; the accessibility findings come from the Playwright ARIA snapshot and computed styles.
- Streamlit Cloud deployment behaviour (ephemeral filesystem, secrets UI). Statements about it are inferred from the code.
- None of the findings have been re-checked against the changed v7 codebase.
