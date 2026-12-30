"""Visit the public demo so Streamlit Community Cloud doesn't put it to sleep; wake it if it already is.
Run by .github/workflows/keep-awake.yml. Only opens the public page; sends no data."""
import sys
from playwright.sync_api import sync_playwright

URL = "https://oppcheck.streamlit.app"

with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    page.goto(URL, timeout=120_000)
    page.wait_for_timeout(8_000)
    wake = page.get_by_role("button", name="Yes, get this app back up!")
    if wake.count():
        print("App was asleep; waking it")
        wake.click()
        page.wait_for_timeout(90_000)
    page.goto(URL, timeout=120_000)
    try:
        page.wait_for_selector("text=OppCheck", timeout=120_000)
        print("App is up")
    except Exception:
        print("App did not finish loading in time", file=sys.stderr)
        sys.exit(1)
