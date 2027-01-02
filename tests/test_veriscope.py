"""Veriscope front end: the methodology page matches the real checks, the hero is wired to its data,
the landing-page checker runs a real investigation, and the old name is gone from user-facing pages."""

import re
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APPDIR = ROOT / "app"
sys.path[:0] = [str(APPDIR), str(ROOT)]

import content  # noqa: E402


def emitted_indicators() -> set[str]:
    """Every indicator name the pipeline can produce: string literals in the code plus the generated families."""
    src = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "oppcheck").rglob("*.py"))
    found = set(re.findall(r'indicator="([a-z_]+)"', src))
    found |= {f"registry_{x}" for x in ("supported", "contradicted", "caution")}
    found |= {f"terms_{x}" for x in ("impossible_promise", "unsolicited_win", "disproportionate_fee", "pressure",
                                     "hidden_cost", "legitimate_terms")}
    found |= {f"{who}_{kind}" for who in ("sender", "link") for kind in ("lookalike", "homoglyph", "subdomain_trick")}
    found |= set(re.findall(r'\(\s*-?\d+\s*,\s*"([a-z_]+)"\)', src))                       # (points, "indicator")
    found |= set(re.findall(r'"(?:contradicted|unverified|verified|info|conflict)",\s*"([a-z_]+)"', src))  # (.., status, indicator)
    from oppcheck.agents.fees import PAYEE_RISK
    found |= {v[2] for v in PAYEE_RISK.values()}
    statuses = {"verified", "contradicted", "unverified", "info", "conflict", "caution", "supported"}
    return {i for i in found if not i.endswith("_") and i not in statuses}


def test_every_real_indicator_is_in_exactly_one_category():
    listed = [i for c in content.CATEGORIES for i in c["indicators"]]
    assert len(listed) == len(set(listed)), "an indicator is listed in two categories"
    missing = emitted_indicators() - set(listed)
    assert not missing, f"indicators the code emits but Behind the verdict doesn't explain: {sorted(missing)}"


def test_categories_only_claim_real_indicators():
    invented = {i for c in content.CATEGORIES for i in c["indicators"]} - emitted_indicators()
    assert not invented, f"Behind the verdict lists checks the code doesn't run: {sorted(invented)}"


def test_every_category_has_an_illustration_and_full_content():
    for c in content.CATEGORIES:
        assert c["id"] in content.ILLUSTRATIONS
        for k in ("title", "summary", "examines", "positive", "warning", "counts"):
            assert c[k], f"{c['id']} is missing {k}"


def test_hero_claims_are_wired_into_the_advert():
    import components
    page = components._hero_html()
    ids = [c["id"] for c in content.HERO_CLAIMS]
    assert len(ids) == len(set(ids))
    for c in content.HERO_CLAIMS:
        assert c["status"] in content.HERO_STATUS
        # once in the interactive advert, once in the forensic copy (not focusable), once as a chip
        assert page.count(f'data-claim="{c["id"]}"') == 3, c["id"]
    assert page.count('tabindex="-1" class="claim') == len(ids)
    assert "Illustrative example" in page and "fictional" in page.lower()


def test_landing_checker_starts_a_real_investigation():
    at = AppTest.from_file(str(APPDIR / "views" / "home.py"), default_timeout=180)
    at.run()
    assert not at.exception
    next(b for b in at.button if b.label == "Investigate").click().run()
    assert any("Paste the text of the offer first" in e.value for e in at.error)  # empty message: an error, not a crash
    next(t for t in at.text_area if t.label == "The message").input(
        "Congratulations! Pay Rs 999 to UPI intern.desk@ybl to confirm your internship seat today.").run()
    next(b for b in at.button if b.label == "Investigate").click().run()
    assert not at.exception
    case = at.session_state["pending_case"]
    assert "intern.desk@ybl" in case.message and at.session_state["autorun"] is True


def test_pending_case_is_investigated_on_the_check_page():
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=180)
    at.run()
    from oppcheck import demo
    at.session_state["pending_case"] = demo.custom_case("whatsapp", "Desk", "+91 98xxx", "Seat",
                                                        "Pay Rs 999 to UPI intern.desk@ybl today.", "", [])
    at.session_state["autorun"] = True
    at.session_state["select_pending"] = True
    at.switch_page("views/check.py").run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Avoid</div>" in text and "Findings by category" in text


@pytest.mark.parametrize("page", ["home", "check", "method", "results", "review", "about"])
def test_every_page_renders(page):
    at = AppTest.from_file(str(APPDIR / "views" / f"{page}.py"), default_timeout=180)
    at.run()
    assert not at.exception


def test_old_name_is_gone_from_user_facing_files():
    files = list((APPDIR).rglob("*.py")) + [ROOT / ".streamlit" / "config.toml", ROOT / "README.md"]
    offenders = [str(f.relative_to(ROOT)) for f in files if "OppCheck" in f.read_text(encoding="utf-8")]
    assert not offenders, offenders


def test_report_uses_light_palette_and_escapes():
    import style
    from oppcheck import demo
    from oppcheck.agents.graph import investigate
    from oppcheck.config import load_config
    c = demo.brief_inbox()[2][2].model_copy(update={"subject": "<img src=x onerror=alert(1)>"})
    page = style.report(c, investigate(c, load_config(), demo.make_llm(False)), "2 January 2027")
    assert "<img src=x" not in page and "--vs-text:#15171A" in page and "Veriscope" in page
