"""Government-claim rule (from real PIB debunks) and Devanagari Hindi detection."""
import csv
from oppcheck.config import ROOT
from oppcheck.tools.government import government_claim, is_official_gov_domain
from oppcheck.tools.payments import find_payments
from oppcheck.tools.data_requests import find_data_requests


def test_official_gov_domains():
    assert is_official_gov_domain("scholarships.gov.in")
    assert is_official_gov_domain("gkra.nic.in")
    assert not is_official_gov_domain("cbsegovt.com")
    assert not is_official_gov_domain("gov.in.example")


def test_government_claim_words():
    assert government_claim("National Student Laptop Scheme by the Government of India")
    assert government_claim("Pradhan Mantri Rojgaar Yojna")
    assert government_claim("भारत सरकार की योजना")
    assert government_claim("Horizon Bank quiz") is None


def test_hindi_fee_and_data():
    text = "पंजीकरण शुल्क ₹299 जमा करें और अपना आधार कार्ड व्हाट्सएप पर भेजें।"
    assert find_payments(text), "Hindi fee not found"
    reqs = find_data_requests(text)
    assert any(r.item == "aadhaar" and r.channel == "unsafe" for r in reqs)


def test_hindi_warning_is_not_a_request():
    reqs = find_data_requests("अपना ओटीपी या पासवर्ड कभी भी किसी को न भेजें।")
    assert not any(r.channel == "unsafe" for r in reqs)


def test_real_world_labels_have_sources():
    rows = list(csv.DictReader(open(ROOT / "data" / "real_world" / "labels.csv", encoding="utf-8")))
    assert len(rows) == 24
    for r in rows:
        if r["group"] != "control":
            assert r["source"].startswith("https://") and r["debunk"]
