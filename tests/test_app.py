"""Smoke tests for the demo app (Streamlit AppTest, cached mode, no network)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


def test_app_loads_and_investigates_brief_inbox():
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    assert not at.exception
    at.button[0].click().run()          # "Investigate"
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert any(lbl in text for lbl in ("Proceed", "Verify Further", "Avoid"))


def test_results_tab_lists_runs():
    from oppcheck.demo import run_summaries
    runs = run_summaries()
    assert any(r["Split"] == "test" for r in runs)


def test_ocr_case_from_poster():
    from oppcheck.demo import case_from_image
    data = (Path(__file__).resolve().parent.parent / "data" / "posters" / "P01.png").read_bytes()
    case, r = case_from_image(data, "whatsapp", "+91 98xxx", "+91 98xxx", ["nexora-blue-hexagon"])
    assert "UPI" in case.message and r.confidence > 80
