"""Fee and payee extraction: how much is asked, and who would receive it."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .domains import check_domain

# UPI handles: name@bank-suffix. Excludes ordinary email domains (which contain a dot).
UPI_RE = re.compile(r"\b[\w.\-]{2,}@(?:ok[a-z]+|ybl|ibl|axl|paytm|upi|apl|icici|hdfc|sbi|okhdfc|okicici|okaxis|oksbi)\b", re.I)
# Word boundaries matter: "Scholars 2027" or "toppers 10" must not read as Rs 2,027 or Rs 10 (final review).
AMOUNT_RE = re.compile(r"(?:₹|(?<![a-z])rs\.?|(?<![a-z])inr|रु\.?)\s*(\d[\d,]*(?:\.\d+)?)|"
                       r"(?<![\d,])(\d[\d,]*)\s*(?:rs\b\.?|rupees|/-|रुपये|रुपए)", re.I)
FEE_WORDS = re.compile(
    r"\b(fee|fees|charge|charges|deposit|pay|paid|payment|payable|registration|processing|tax|gst|"
    r"licen[cs]e|kit|apc|booking|purchase|ui?pi)\b|शुल्क|फीस|भुगतान|जमा करें|पेमेंट", re.I)
QR_RE = re.compile(r"\bq\.?\s?r\b\.?", re.I)
WALLET_RE = re.compile(r"\b(paytm|phone ?pe|g ?pay|google ?pay|bhim|upi)\b[^\n]{0,40}?(?:\+?91[\s-]?)?\b[6-9]\d{4}[\s-]?\d{5}\b",
                       re.I)
PERSON_PAYEE_RE = re.compile(r"\b(?:send|sent|pay|paid|transfer|give|given|gave|hand)\w*\b[^\n]{0,60}?\bto (?:our |my |the )?"
                             r"(coordinator|co-ordinator|assistant|agent|representative|volunteer|senior|sir|ma'?am|madam|"
                             r"brother|bhaiya|didi|[A-Z][a-z]+ (?:sir|ma'?am|ji))\b", re.I)
UNTRACEABLE_RE = re.compile(r"\b(gift ?cards?|vouchers?|google play (?:cards?|codes?|recharge)|amazon pay balance|"
                            r"bitcoin|btc|usdt|crypto(?:currency)?|ethereum|wallet address)\b", re.I)
BANK_RE = re.compile(r"\b(a/c|account (?:no|number|name)|ifsc)\b", re.I)
NO_FEE_RE = re.compile(r"\b(no (?:application |registration |processing )?fees?|no fees? (?:at all|of any kind)|"
                       r"free of charge|free to (?:apply|enter|join|register)|free (?:entry|registration)|"
                       r"koi (?:application )?fee nahi|there is no fee|never charges?)\b|(?:(?<![a-z])rs\.?|₹|(?<![a-z])inr)\s*0\b(?![.,]?\d)|"
                       r"कोई शुल्क नहीं|शुल्क नहीं (?:लेता|है)|निःशुल्क", re.I)


@dataclass
class Payment:
    amount: float | None
    payee_type: str     # personal_upi | qr_code | bank_transfer | official_channel | unofficial_link | school | unspecified
    detail: str
    line: int           # 1-based line in the source text


def parse_amount(s: str) -> float:
    return float(s.replace(",", ""))


INCOME_WORDS = re.compile(r"\b(stipend|prize|prizes|grant|scholarship|worth|earn|award|salary|"
                          r"reimburs\w*|support|milega|was)\b|छात्रवृत्ति|मिलेंगे|मिलेगा|इनाम", re.I)


def payable_amounts(line: str) -> list[float]:
    """Amounts the student would PAY. Skips amounts the student would receive (stipends, prizes,
    grants) and crossed-out prices ("was Rs 15,000"), judged from the words just before each amount."""
    out = []
    for m in AMOUNT_RE.finditer(line):
        raw = m.group(1) or m.group(2)
        if not raw or not raw.strip(","):
            continue
        before = line[max(0, m.start() - 30):m.start()]
        if INCOME_WORDS.search(before) and not FEE_WORDS.search(before.split(",")[-1]):
            continue
        amt = parse_amount(raw)
        after = line[m.end():m.end() + 25]
        clause = re.split(r"[.;!?](?:\s|$)", line[:m.start()])[-1][-25:]   # the same clause only
        fee_before = FEE_WORDS.search(clause)
        if not fee_before and re.match(r"\s*(?:/-)?\s*(?:per (?:year|month|annum)|a (?:year|month)|scholarship|stipend|prize|grant|award)", after, re.I):
            continue                     # an amount the student receives, not pays
        if amt > 0:                      # "Rs 0" is not a payment (audit A8)
            out.append(amt)
    return out


def normalise_upi(line: str) -> str:
    """'intern dot desk at ybl' / 'intern.desk (at) ybl' -> 'intern.desk@ybl' (audit A2)."""
    t = re.sub(r"\s*(?:\(|\[)?\s*\b(?:at|@)\b\s*(?:\)|\])?\s*(?=(?:ok[a-z]+|ybl|ibl|axl|paytm|upi|apl|icici|hdfc|sbi)\b)",
               "@", line, flags=re.I)
    return re.sub(r"\s*(?:\(|\[)?\s*\bdot\b\s*(?:\)|\])?\s*", ".", t, flags=re.I) if "@" in t else t


# Paid through the school, not merely a line that mentions schools ("waived for government schools").
SCHOOL_PAY_RE = re.compile(r"(through (?:your |the |our )?school\b(?! gate| fair| event| premises)|school office|"
                           r"school(?:'s)? (?:accounts?|fee) (?:office|counter|department)|"
                           r"collected by (?:the |your )?school\b|pay (?:it )?(?:to|at) (?:the |your )?school"
                           r"(?! gate| fair| event| premises)(?:'s)?(?: office| accounts?)?\b)", re.I)

LINK_RE = re.compile(r"\b[\w\-.]+\.(?:in|com|org|io|co|online|net)(?:/[\w\-/]*)?", re.I)


def find_payments(text: str) -> list[Payment]:
    """Payment requests found line by line. A line counts if it names a fee word and a payable
    amount or a payee. The payee may be on the same line or the next one ("Fee Rs 1,299" /
    "Pay via the QR code in our bio")."""
    out = []
    lines = text.splitlines()
    used_upi: set[str] = set()   # each UPI ID is counted once, even if a fee line borrowed it from the next line
    import unicodedata
    text = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", unicodedata.normalize("NFKC", text))   # full-width ＠, zero-width
    text = re.sub(r"(\S)\s*\n\s*(@[a-z]+\b)", r"\1\2", text, flags=re.I)   # a UPI ID split across two lines
    lines = [normalise_upi(l) for l in text.splitlines()]
    for i, line in enumerate(lines, start=1):
        amounts = payable_amounts(line)
        if NO_FEE_RE.search(line) and not amounts:
            continue
        upi = UPI_RE.search(line)
        wallet = WALLET_RE.search(line)
        has_fee_word = bool(FEE_WORDS.search(line)) or bool(re.search(r"\b(contribution|donation|send|transfer)\b", line, re.I))
        untraceable = bool(UNTRACEABLE_RE.search(line)) and bool(re.search(r"\b(pay|send|buy|purchase|transfer|deposit)\w*", line, re.I))
        if not (has_fee_word and (amounts or upi or wallet)) and not upi and not wallet and not untraceable:
            continue   # a UPI ID or wallet number is examined even without a fee word (audit A2)
        amount = amounts[0] if amounts else None
        nxt = lines[i] if i < len(lines) else ""
        upi_line = i
        if not upi and not LINK_RE.search(line):
            upi = UPI_RE.search(nxt)
            upi_line = i + 1          # cite the line the UPI ID is on (audit S6)
        if wallet and not upi:
            out.append(Payment(amount, "personal_upi", f"pay to a phone number on {wallet.group(1)}", i))
            continue
        if upi:
            handle = upi.group(0).lower()
            if handle in used_upi:
                continue
            used_upi.add(handle)
            out.append(Payment(amount, "personal_upi", f"pay to UPI ID {upi.group(0)}", upi_line))
        elif UNTRACEABLE_RE.search(line) or UNTRACEABLE_RE.search(nxt):
            out.append(Payment(amount, "untraceable", "payment by gift card, voucher or cryptocurrency", i))
        elif QR_RE.search(line) or QR_RE.search(nxt):
            out.append(Payment(amount, "qr_code", "pay by QR code", i))
        elif BANK_RE.search(line) or BANK_RE.search(nxt) or "bank transfer" in line.lower():
            out.append(Payment(amount, "bank_transfer", "pay by bank transfer to an account", i))
        elif PERSON_PAYEE_RE.search(line) or (nxt and PERSON_PAYEE_RE.search(nxt)):
            out.append(Payment(amount, "person", "money handed or sent to a person, not the organisation", i))
        elif SCHOOL_PAY_RE.search(line) or (nxt and not FEE_WORDS.search(nxt) and SCHOOL_PAY_RE.search(nxt)):
            out.append(Payment(amount, "school", "paid through the school", i))
        else:
            link = LINK_RE.search(line) or LINK_RE.search(nxt)
            if link:
                dc = check_domain(link.group(0))
                kind = "official_channel" if dc.status == "official" else "unofficial_link"
                out.append(Payment(amount, kind, f"pay at {link.group(0)} ({dc.status})", i))
            else:
                out.append(Payment(amount, "unspecified", "payment requested, channel not stated", i))
    return out


def says_no_fee(text: str) -> bool:
    return bool(NO_FEE_RE.search(text))
