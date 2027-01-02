"""Smoke tests for the demo app (Streamlit AppTest, cached mode, no network)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "views" / "check.py")


def test_app_loads_and_investigates_brief_inbox():
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    assert not at.exception
    next(r for r in at.sidebar.radio if r.label == "Offer to check").set_value("Ananya's inbox (brief scenario)").run()
    next(b for b in at.button if b.label == "Investigate").click().run()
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


def test_cached_mode_needs_no_key(monkeypatch):
    from oppcheck import demo
    from oppcheck.schema import load_case
    from oppcheck.agents.graph import investigate
    from oppcheck.config import load_config
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    llm = demo.DemoLLM(load_config(), live=False)
    r = investigate(load_case("C003"), load_config(), llm)
    assert llm.misses == 0 and r.verdict.label == "Proceed"


def test_live_mode_gating(monkeypatch):
    from oppcheck import demo
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("DEMO_PASSCODE", raising=False)
    assert demo.live_allowed(None, 0)[0] is False                      # no key
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert demo.live_allowed(None, 0)[0] is True                       # local run: key, no passcode
    monkeypatch.setenv("DEMO_PASSCODE", "judges2027")
    assert demo.live_allowed(None, 0)[0] is False                      # hosted: passcode required
    assert demo.live_allowed("wrong", 0)[0] is False
    assert demo.live_allowed("judges2027", 0)[0] is True
    assert demo.live_allowed("judges2027", demo.LIVE_LIMIT_PER_SESSION)[0] is False


def test_parent_report_is_self_contained_and_escaped():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
    import style
    from oppcheck import demo
    from oppcheck.agents.graph import investigate
    from oppcheck.config import load_config
    c = demo.brief_inbox()[2][2]
    c = c.model_copy(update={"subject": "<script>alert(1)</script> offer"})
    r = investigate(c, load_config(), demo.make_llm(False))
    page = style.report(c, r, "30 December 2026")
    assert page.startswith("<!DOCTYPE html>") and "Avoid</div>" in page
    assert "<script>" not in page  # message text is escaped
    assert "line 4" in page and "message L4" not in page
    assert style.where("documents/aster_terms.md L9") == "attachment aster_terms.md L9"
