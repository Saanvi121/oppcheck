"""Sensitive data requests: identity documents, bank details, OTPs and passwords.

A genuine organisation may collect documents later, through its own portal, after selection.
Asking for them by reply, chat or a third-party form, or before any selection, is a red flag.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SENSITIVE = {
    "otp": re.compile(r"\botps?\b|ओटीपी", re.I),
    "password": re.compile(r"\bpasswords?\b|पासवर्ड", re.I),
    "aadhaar": re.compile(r"\baadha+r\b|आधार", re.I),
    "pan": re.compile(r"\bpan card\b|\bpan\b(?=.*\bcard\b)", re.I),
    "bank_details": re.compile(r"\b(bank (?:account|details|passbook)|account number|passbook|card (?:number|details))\b|"
                               r"बैंक खाता|बैंक विवरण|खाता संख्या|पासबुक", re.I),
}
# "via the portal" style requests are the safe pattern.
PORTAL_RE = re.compile(r"\b(log ?in at|portal|upload[^.]*\bon\b[^.]*\.(?:in|org|com))\b", re.I)
UNSAFE_CHANNEL_RE = re.compile(r"\b(reply|send|share|whatsapp|photos?|screenshot|form|forms\.gle|email (?:us|it))\b|"
                               r"भेजें|भेजिए|व्हाट्सएप|फॉर्म|फोटो", re.I)
NEGATION_RE = re.compile(r"(\b(never|do not|don't|not)\b|कभी नहीं|न करें)[^.]{0,60}$", re.I)


@dataclass
class DataRequest:
    item: str
    line: int
    channel: str   # portal | unsafe | unclear
    text: str


def find_data_requests(text: str) -> list[DataRequest]:
    out = []
    lines = text.splitlines()
    for i, line in enumerate(lines, start=1):
        # A numbered list item ("1. Aadhaar card") takes its channel from the lines that introduce it.
        context = " ".join(lines[max(0, i - 4):i])
        for item, rx in SENSITIVE.items():
            m = rx.search(line)
            if not m:
                continue
            # "Horizon Bank will never ask for OTPs" is a warning, not a request.
            if NEGATION_RE.search(line[: m.start()]) or re.search(r"\bnever\b|कभी (?:भी )?(?:नहीं|किसी)|(?:^|\s)न (?:भेजें|दें|करें|बताएं)|साझा न", line, re.I):
                continue
            if PORTAL_RE.search(line):
                channel = "portal"
            elif UNSAFE_CHANNEL_RE.search(context):
                channel = "unsafe"
            else:
                channel = "unclear"
            out.append(DataRequest(item, i, channel, line.strip()))
    return out


# v7 (audit J3): personal details a student might be asked for. Lower stakes than ID or bank details, but a
# stranger collecting them by chat is still a warning sign; an official portal or the school is the safe route.
PERSONAL = {
    "school_id": re.compile(r"\b(school|student) id(?: card)?\b", re.I),
    "marksheet": re.compile(r"\b(mark ?sheets?|report cards?|grade cards?)\b", re.I),
    "photo": re.compile(r"\b(passport[- ]size photo|photographs?|selfie|your photo)\b", re.I),
    "parent_contact": re.compile(r"\b(parents?'?s?|father'?s?|mother'?s?|guardian'?s?) (?:phone|mobile|contact|whatsapp|number)", re.I),
    "home_address": re.compile(r"\b(home|residential) address\b", re.I),
    "date_of_birth": re.compile(r"\b(date of birth|dob)\b", re.I),
}
PERSONAL_UNSAFE_RE = re.compile(r"\b(reply|send|share|whatsapp|dm|message|forms\.gle|docs\.google|email (?:us|it|them|to))\b", re.I)


def find_personal_requests(text: str) -> list[DataRequest]:
    out = []
    for i, line in enumerate(text.splitlines(), start=1):
        if NEGATION_RE.search(line) or re.search(r"\bnever\b", line, re.I) or PORTAL_RE.search(line):
            continue
        items = [k for k, rx in PERSONAL.items() if rx.search(line)]
        if items and PERSONAL_UNSAFE_RE.search(line):
            out.append(DataRequest(", ".join(items), i, "unsafe", line.strip()))
    return out
