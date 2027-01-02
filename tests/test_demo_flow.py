"""End-to-end dry run of docs/demo_script.md against the real app (cached mode, no network).

Run before every rehearsal:  pytest -q tests/test_demo_flow.py
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app" / "streamlit_app.py")


def app(page="views/check.py", source="Ananya's inbox (brief scenario)"):
    """The real multipage app, switched to a page (default: Check an opportunity, on the brief's inbox)."""
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception
    at.switch_page(page).run()
    assert not at.exception
    if page.endswith("check.py") and source:
        by_label(at.sidebar.radio, "Offer to check").set_value(source).run()
    return at


def by_label(widgets, label):
    for w in widgets:
        if getattr(w, "label", None) == label:
            return w
    raise AssertionError(f"no widget labelled {label!r}; have {[getattr(w, 'label', None) for w in widgets]}")


def investigate(at):
    by_label(at.button, "Investigate").click().run()
    assert not at.exception
    return " ".join(m.value for m in at.markdown)


@pytest.mark.parametrize("index,expected", [(0, "Proceed"), (1, "Proceed"), (2, "Avoid"), (3, "Avoid"), (4, "Avoid")])
def test_ananyas_inbox(index, expected):
    at = app()
    by_label(at.sidebar.selectbox, "Message").set_value(index).run()
    text = investigate(at)
    assert f"{expected}</div>" in text, f"message {index}: expected {expected}"


def test_critic_send_back_visible_on_rt13():
    at = app()
    by_label(at.sidebar.radio, "Offer to check").set_value("Red-team case").run()
    by_label(at.sidebar.selectbox, "Case").set_value("RT13").run()
    investigate(at)
    trace = " ".join(m.value for m in at.markdown)  # the agent steps list
    assert "send back #1 to fees" in trace


def test_live_replanning_with_new_evidence():
    at = app()
    investigate(at)  # Aster offer: Proceed
    by_label(at.text_area, "Document text").input(
        (ROOT / "data" / "demo" / "fee_raised_upi.txt").read_text(encoding="utf-8")).run()
    by_label(at.button, "Add and re-plan").click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "What changed after the new evidence" in text
    assert "Proceed → Avoid" in text


def test_student_constraints_fit_check():
    at = app()
    by_label(at.sidebar.radio, "Fees").set_value("Cannot pay anything").run()
    text = investigate(at)
    assert "Proceed</div>" in text            # safety unchanged
    assert "over the student's limit" in text and "waiver" in text


def test_deadline_passed_when_date_moves():
    import datetime as dt
    at = app()
    by_label(at.sidebar.date_input, "Today's date").set_value(dt.date(2027, 3, 5)).run()
    text = investigate(at)
    assert "passed" in text


def test_strictness_slider_runs():
    at = app()
    by_label(at.sidebar.slider, "Strictness").set_value(10).run()
    investigate(at)


def test_paste_your_own_offer():
    at = app(source="Your own offer")
    by_label(at.text_input, "Sender (email, number or @handle)").input("hr.team.jobs@gmail.com").run()
    by_label(at.text_area, "The message").input(
        "Congratulations! You are selected for a paid internship. Pay Rs 799 registration to UPI jobs.hr@ybl today.").run()
    text = investigate(at)
    assert "Avoid</div>" in text


def test_poster_input():
    at = app()
    by_label(at.sidebar.radio, "Offer to check").set_value("Poster / screenshot").run()
    text = investigate(at)
    assert "Avoid</div>" in text  # P01: fake Nexora poster


def test_human_review_saves(tmp_path, monkeypatch):
    from oppcheck import demo
    monkeypatch.setattr(demo, "REVIEWS", tmp_path / "reviews.jsonl")
    at = app()
    investigate(at)
    at.switch_page("views/review.py").run()
    by_label(at.button, "Save review").click().run()
    assert not at.exception
    assert (tmp_path / "reviews.jsonl").exists()


def test_results_tab_has_official_test_runs():
    at = app("views/results.py")
    assert any(getattr(d, "value", None) is not None for d in at.dataframe)


def test_real_pib_debunked_hindi_case():
    at = app()
    by_label(at.sidebar.radio, "Offer to check").set_value("Real fake (PIB-debunked)").run()
    by_label(at.sidebar.selectbox, "Case").set_value("R14").run()
    text = investigate(at)
    assert "Avoid</div>" in text
