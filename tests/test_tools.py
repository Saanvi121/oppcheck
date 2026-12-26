"""Unit tests for the deterministic tools. Inputs are written here, not taken from the case pack,
so the tools are not tuned on the frozen test cases."""

from oppcheck.tools.conflicts import dates_in, deadline_conflicts
from oppcheck.tools.domains import check_domain, extract_domain, registrable
from oppcheck.tools.logos import check_logos
from oppcheck.tools.payments import find_payments, says_no_fee
from oppcheck.tools.registry import org_by_slug, orgs_mentioned
from oppcheck.tools.sender import check_sender


# ---------- domains
def test_extract_and_registrable():
    assert extract_domain("jobs@careers.nexoratech.in") == "careers.nexoratech.in"
    assert extract_domain("https://horizonbank.co.in/moneysmart?x=1") == "horizonbank.co.in"
    assert registrable("pay.meridianolympiad.org") == "meridianolympiad.org"
    assert registrable("www.horizonbank.co.in") == "horizonbank.co.in"


def test_official_and_subdomains():
    assert check_domain("careers.nexoratech.in/young-coders").status == "official"
    assert check_domain("nyis.youthinnovation.gov.in").status == "official"


def test_one_character_lookalike():
    r = check_domain("nexoratach.in")
    assert r.status == "lookalike" and r.org.slug == "nexora"


def test_hyphen_and_other_ending():
    assert check_domain("horizon-bank.co.in").status == "lookalike"
    assert check_domain("meridianolympiad.com").status == "lookalike"


def test_homoglyph():
    r = check_domain("brіghtpathfoundation.org")  # Cyrillic і
    assert r.status == "homoglyph" and r.org.slug == "brightpath"


def test_subdomain_trick():
    r = check_domain("horizonbank.co.in.prize-claims.net/login")
    assert r.status == "subdomain_trick" and r.org.slug == "horizonbank"


def test_unrelated_domain_is_unknown():
    assert check_domain("kitchenbytes.io").status == "unknown"


# ---------- sender
def test_sender_kinds():
    assert check_sender("offers@codespark.in").status == "official"
    assert check_sender("codespark.offers@gmail.com").status == "free_mail"
    assert check_sender("@horizonbank").status == "official"
    assert check_sender("@horizon_bank_rewards").status == "unregistered"
    assert check_sender("+91 90000 1xxxx").kind == "phone"


# ---------- payments
def test_personal_upi_detected():
    p = find_payments("Line one\nPay the Rs 1,000 joining fee to UPI ID someone@okhdfc today")
    assert p and p[0].payee_type == "personal_upi" and p[0].amount == 1000 and p[0].line == 2


def test_official_channel_payment():
    p = find_payments("A processing fee of ₹200 is payable at apply.asterlifesciences.com.")
    assert p[0].payee_type == "official_channel" and p[0].amount == 200


def test_unofficial_link_payment():
    p = find_payments("Pay Rs 500 fee at aster-life.in/pay")
    assert p[0].payee_type == "unofficial_link"


def test_no_fee_statement_is_not_a_payment():
    assert find_payments("There is no fee at any stage.") == []
    assert says_no_fee("Koi application fee nahi hai.")


# ---------- logos
def test_logo_mismatch_and_match():
    nexora = org_by_slug("nexora")
    assert check_logos(["nexora-blue-hexagon"], None, [])[0].status == "mismatch"
    assert check_logos(["nexora-blue-hexagon"], nexora, [])[0].status == "matches_sender"
    assert check_logos(["nexora-blue-hexagon"], None, [nexora])[0].status == "matches_sender"


# ---------- registry mentions
def test_similar_names_are_distinct():
    found = {o.slug for o in orgs_mentioned("Apply to Brightpath Educational Society")}
    assert "brightpath" in found  # alias "Brightpath" matches; the agents must check the domain
    assert {o.slug for o in orgs_mentioned("Horizon Money Smart Challenge")} == {"horizonbank"}


# ---------- conflicts
def test_dates_parsed():
    assert [d.isoformat() for d in dates_in("Registration closes 3 February")] == ["2027-02-03"]
    assert [d.isoformat() for d in dates_in("deadline 2027-02-13")] == ["2027-02-13"]
    assert [d.isoformat() for d in dates_in("by Feb 10, 2027")] == ["2027-02-10"]


def test_deadline_conflict_between_sources():
    srcs = {"message": "Entries close 5 March.", "attachment:flyer": "Last date: 12 March 2027"}
    pairs = deadline_conflicts(srcs)
    assert len(pairs) == 1


def test_same_deadline_no_conflict():
    srcs = {"message": "Deadline 5 March", "attachment:flyer": "Closes 2027-03-05"}
    assert deadline_conflicts(srcs) == []


# ---------- income is not a payment
def test_stipend_is_not_a_fee():
    assert find_payments("Stipend Rs 5,000. No fees.") == []
    assert find_payments("Prizes worth Rs 30,000. Entry free.") == []


def test_crossed_out_price_ignored():
    p = find_payments("Fee Rs 2,999 (was Rs 9,000). Pay at someplace.co/pay")
    assert p[0].amount == 2999


def test_payee_on_next_line():
    p = find_payments("Registration fee: Rs 799 only\nPay via the QR code in our bio.")
    assert p[0].payee_type == "qr_code"


# ---------- sensitive data requests
from oppcheck.tools.data_requests import find_data_requests  # noqa: E402


def test_id_request_by_reply_is_unsafe():
    r = find_data_requests("Please reply with photos of:\n1. Aadhaar card\n2. Bank passbook")
    assert {x.item for x in r} == {"aadhaar", "bank_details"}
    assert all(x.channel == "unsafe" for x in r)


def test_portal_upload_is_safe_channel():
    r = find_data_requests("Log in at example.org/apply and upload your marksheet and bank account details.")
    assert r and r[0].channel == "portal"


def test_warning_is_not_a_request():
    assert find_data_requests("We will never ask for your OTP or password.") == []


def test_school_mention_is_not_school_payment():
    p = find_payments("A fee of Rs 200 is payable on the portal. The fee is waived for government schools.")
    assert p and p[0].payee_type != "school"
    assert find_payments("Pay the Rs 150 fee at the school office.")[0].payee_type == "school"


def test_same_upi_counted_once():
    p = find_payments("Registration fee Rs 999 only\nPay to UPI: someone@ybl")
    assert len(p) == 1 and p[0].amount == 999


def test_apply_by_counts_as_deadline_for_conflicts():
    srcs = {"message": "Apply at example.org by 25 February 2027.", "attachment:group": "Deadline is 10 February 2027."}
    assert len(deadline_conflicts(srcs)) == 1
