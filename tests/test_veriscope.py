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
    assert any("Paste the text of the offer" in e.value for e in at.error)  # empty message: an error, not a crash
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


# ---------------------------------------------------------------- intake: everything the student has
def _pdf(text: str) -> bytes:
    """A one-page PDF with a real text layer (no extra dependencies)."""
    body = f"BT /F1 11 Tf 40 760 Td ({text}) Tj ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % x for x in offs)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, xref)


def test_build_case_uses_every_input():
    from oppcheck import demo
    poster = (ROOT / "data" / "posters" / "P01.png").read_bytes()
    pdf = _pdf("Offer letter. Pay the kit fee of Rs 1499 to UPI nexorahr@okaxis before joining.")
    case, notes, err = demo.build_case("whatsapp", "Nexora HR", "+91 98xxx 11111", "", "", "extra-site.in",
                                       ["nexora-blue-hexagon"], [("poster.png", poster), ("offer_letter.pdf", pdf),
                                                                 ("notes.txt", b"Register at apply.nexoratech-careers.in")])
    assert err is None
    assert "UPI" in case.message and case.ocr_confidence and case.ocr_confidence > 60      # screenshot became the message
    names = [a.name for a in case.attachments]
    assert names == ["offer_letter.pdf", "notes.txt"]
    assert "nexorahr@okaxis" in case.attachments[0].text                                    # PDF text layer read
    assert "extra-site.in" in case.links and any("nexoratech-careers.in" in l for l in case.links)  # given + found
    assert case.logos == ["nexora-blue-hexagon"] and case.sender.address.startswith("+91")
    assert any("PDF" in n for n in notes)


def test_build_case_needs_something_to_investigate():
    from oppcheck import demo
    case, notes, err = demo.build_case("email", "", "", "", "   ", "", [], [])
    assert case is None and "Paste the text of the offer" in err
    case, notes, err = demo.build_case("email", "", "", "", "", "", [], [("a.zip", b"PK")])
    assert case is None and any("can't be read" in n for n in notes)


def test_uploaded_documents_are_investigated_and_cited():
    """A clean-looking message, with the payment demand only in the attached offer letter: the agents must use it."""
    from oppcheck import demo
    from oppcheck.config import load_config
    cfg = load_config()
    msg = "Dear student, congratulations on your selection for the Nexora Technologies internship. Details attached."
    clean, _, _ = demo.build_case("email", "Nexora HR", "careers.nexora@gmail.com", "Selected", msg, "", [], [])
    withdoc, _, _ = demo.build_case("email", "Nexora HR", "careers.nexora@gmail.com", "Selected", msg, "", [],
                                    [("offer_letter.pdf", _pdf("To confirm your seat pay Rs 1499 to UPI nexorahr@okaxis today."))])
    r0 = list(demo.investigate_steps(clean, cfg, demo.DemoLLM(cfg, live=False)))[-1][1]
    r1 = list(demo.investigate_steps(withdoc, cfg, demo.DemoLLM(cfg, live=False)))[-1][1]
    assert any(e.indicator == "personal_payment" for e in r1.evidence)
    assert not any(e.indicator == "personal_payment" for e in r0.evidence)
    assert r1.verdict.label == "Avoid"


def test_streamed_steps_match_a_normal_run():
    from oppcheck import demo
    from oppcheck.agents.graph import investigate
    from oppcheck.config import load_config
    cfg = load_config()
    c = demo.load_redteam("RT13")
    steps = list(demo.investigate_steps(c, cfg, demo.DemoLLM(cfg, live=False)))
    ref = investigate(c, cfg, demo.DemoLLM(cfg, live=False))
    assert [n for n, _ in steps][:4] == ["extract", "verify", "fees", "review"]
    assert "fees_again" in [n for n, _ in steps]                                   # the reviewer's send-back is real
    assert steps[-1][1].verdict.model_dump() == ref.verdict.model_dump()


def test_auto_mode_without_a_key_falls_back_honestly(monkeypatch):
    from oppcheck import demo
    from oppcheck.config import load_config
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert demo.ai_status()["live"] is False
    llm = demo.AutoLLM(load_config())
    c, _, _ = demo.build_case("whatsapp", "", "+91 90000 00000", "", "A brand new message nobody has seen before 8472.",
                              "", [], [])
    r = list(demo.investigate_steps(c, load_config(), llm))[-1][1]
    assert r.verdict is not None and llm.live_calls == 0 and llm.misses > 0


@pytest.mark.parametrize("channel", ["whatsapp", "email", "instagram", "telegram", "sms", "linkedin", "website", "other"])
def test_every_intake_channel_is_investigated(channel):
    from oppcheck import demo
    from oppcheck.config import load_config
    import intake
    assert channel in intake.CHANNELS
    cfg = load_config()
    c, _, err = demo.build_case(channel, "X", "someone@example.org", "", "Pay Rs 500 to UPI desk.fee@ybl to confirm.", "", [], [])
    assert err is None
    r = list(demo.investigate_steps(c, cfg, demo.DemoLLM(cfg, live=False)))[-1][1]
    assert r.verdict.label == "Avoid"


def test_auto_mode_goes_live_for_new_messages_within_budget(monkeypatch, tmp_path):
    """With a key, new messages are sent to the model; the daily budget is counted and respected."""
    import oppcheck.llm as llm_mod
    from oppcheck import demo
    from oppcheck.config import load_config

    class FakeGemini:
        name = "gemini"
        calls = 0

        def generate(self, **kw):
            FakeGemini.calls += 1
            return "{}"

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm_mod, "GeminiBackend", FakeGemini)
    monkeypatch.setattr(demo, "_USAGE", tmp_path)
    cfg = load_config()
    cfg["llm"] = {**cfg["llm"], "cache_dir": str(tmp_path / "cache"), "requests_per_minute": 6000}
    c, _, _ = demo.build_case("email", "X", "a@b.org", "", "Completely new offer text 91827 for the live path.", "", [], [])
    llm = demo.AutoLLM(cfg)
    list(demo.investigate_steps(c, cfg, llm))
    assert llm.live_calls > 0 and FakeGemini.calls == llm.live_calls and demo._used_today() == llm.live_calls
    monkeypatch.setattr(demo, "DAILY_LIVE_BUDGET", demo._used_today())          # budget now used up
    c2, _, _ = demo.build_case("email", "X", "a@b.org", "", "Another new offer 55512.", "", [], [])
    llm2 = demo.AutoLLM(cfg)
    list(demo.investigate_steps(c2, cfg, llm2))
    assert llm2.live_calls == 0 and llm2.misses > 0
    assert demo.ai_status()["live"] is False


# ---------------------------------------------------------------- the one manual step: a key in Streamlit secrets
def _own_offer_run(at, text):
    next(r for r in at.sidebar.radio if r.label == "Offer to check").set_value("Your own offer").run()
    next(t for t in at.text_area if t.label == "The message").input(text).run()
    next(b for b in at.button if b.label == "Investigate").click().run()
    assert not at.exception
    return " ".join(m.value for m in at.markdown)


def _fresh_env(monkeypatch, tmp_path):
    import oppcheck.demo as demo
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "DEMO_PASSCODE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(demo, "_USAGE", tmp_path / "usage")
    demo.LAST_AI_ERROR.clear()


@pytest.mark.parametrize("name", ["GEMINI_API_KEY", "GOOGLE_API_KEY", "gemini_api_key"])
def test_key_in_streamlit_secrets_turns_the_agents_live(monkeypatch, tmp_path, name):
    import oppcheck.llm as llm_mod

    class OkGemini:
        name = "gemini"
        calls = 0

        def generate(self, **kw):
            OkGemini.calls += 1
            return "{}"

    _fresh_env(monkeypatch, tmp_path)
    monkeypatch.setattr(llm_mod, "GeminiBackend", OkGemini)
    monkeypatch.setattr(llm_mod.LLM, "_wait_turn", lambda self: None)
    import oppcheck.llm
    orig_init = oppcheck.llm.LLM.__init__

    def init(self, config, **kw):           # keep test answers out of the real cache
        config = {**config, "llm": {**config["llm"], "cache_dir": str(tmp_path / "cache")}}
        orig_init(self, config, **kw)
    monkeypatch.setattr(oppcheck.llm.LLM, "__init__", init)

    at = AppTest.from_file(str(APPDIR / "views" / "check.py"), default_timeout=180)
    at.secrets[name] = "  test-key-123  "
    at.run()
    assert not at.exception
    assert any("AI agents are live" in c.value for c in at.sidebar.caption)
    text = _own_offer_run(at, f"Brand new internship offer {name} 4471. Pay Rs 500 to UPI fresh.desk@ybl today.")
    assert OkGemini.calls > 0 and "Avoid</div>" in text
    assert any("ran live" in c.value for c in at.caption)


def test_wrong_key_fails_fast_and_says_why(monkeypatch, tmp_path):
    import time

    import oppcheck.llm as llm_mod

    class BadKeyGemini:
        name = "gemini"
        calls = 0

        def generate(self, **kw):
            BadKeyGemini.calls += 1
            raise RuntimeError("400 INVALID_ARGUMENT. API key not valid. Please pass a valid API key.")

    _fresh_env(monkeypatch, tmp_path)
    monkeypatch.setattr(llm_mod, "GeminiBackend", BadKeyGemini)
    monkeypatch.setattr(llm_mod.LLM, "_wait_turn", lambda self: None)
    at = AppTest.from_file(str(APPDIR / "views" / "check.py"), default_timeout=180)
    at.secrets["GEMINI_API_KEY"] = "wrong"
    at.run()
    t0 = time.monotonic()
    text = _own_offer_run(at, "Another brand new offer 99120. Pay Rs 700 to UPI wrong.key@ybl now.")
    assert time.monotonic() - t0 < 20                       # no minutes of retries on a bad key
    assert BadKeyGemini.calls == 1                          # one attempt, then the tools take over
    assert "Avoid</div>" in text                            # still a complete verdict
    assert any("key was rejected" in w.value for w in at.warning)
