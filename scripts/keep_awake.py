"""Visit the public demo so Streamlit Community Cloud doesn't put it to sleep; wake it if it already is.
Run by .github/workflows/keep-awake.yml. Only opens the public page; sends no data.
Streamlit Cloud shows the app inside an iframe, so every check looks through all frames."""
import sys
import time
from playwright.sync_api import sync_playwright

import os
URL = os.environ.get("APP_URL", "https://oppcheck.streamlit.app")
WAKE = "Yes, get this app back up!"


def find_in_frames(page, text):
    for frame in page.frames:
        try:
            loc = frame.get_by_text(text, exact=False)
            if loc.count():
                return loc.first
        except Exception:
            pass
    return None


with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    page.goto(URL, timeout=120_000)
    deadline = time.time() + 360
    woke = False
    while time.time() < deadline:
        page.wait_for_timeout(5_000)
        btn = find_in_frames(page, WAKE)
        if btn is not None and not woke:
            print("App was asleep; waking it")
            btn.click()
            woke = True
            continue
        if find_in_frames(page, "Investigate an opportunity") is not None:
            print("App is up" + (" (woken)" if woke else ""))
            sys.exit(0)
    print("App did not finish loading in time", file=sys.stderr)
    page.screenshot(path="keep_awake_failure.png")
    sys.exit(1)
