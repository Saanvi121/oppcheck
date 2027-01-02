"""Sender checks: does the email, phone or handle belong to the organisation it claims?"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .domains import check_domain
from .registry import Org, load_registry

FREE_MAIL = {"gmail.com", "outlook.com", "yahoo.com", "hotmail.com", "rediffmail.com",
             "proton.me", "protonmail.com", "icloud.com"}


@dataclass
class SenderCheck:
    kind: str              # email | phone | handle | unknown
    status: str            # official | free_mail | lookalike | homoglyph | subdomain_trick | unregistered | unverifiable
    org: Org | None = None
    detail: str = ""


def check_sender(address: str) -> SenderCheck:
    a = address.strip()
    if a.startswith("@"):
        for o in load_registry():
            if a.lower() in {str(h).lower() for h in o.social.values()}:
                return SenderCheck("handle", "official", o, f"official social handle of {o.name}")
        return SenderCheck("handle", "unregistered", None, "handle not listed for any registry organisation")
    if re.fullmatch(r"\+?[\d\s\-x]+", a):
        return SenderCheck("phone", "unverifiable", None,
                           "phone number: no registry organisation recruits or collects payments by phone")
    if "@" in a:
        domain = a.rsplit("@", 1)[1].lower()
        if domain in FREE_MAIL:
            return SenderCheck("email", "free_mail", None, f"personal {domain} address, not an organisation domain")
        dc = check_domain(a)
        if dc.status == "official":
            return SenderCheck("email", "official", dc.org, dc.detail)
        if dc.status in {"lookalike", "homoglyph", "subdomain_trick"}:
            return SenderCheck("email", dc.status, dc.org, dc.detail)
        return SenderCheck("email", "unregistered", None, f"{domain} is not in the registry")
    if a.lower() in ("", "unknown", "none", "n/a"):
        return SenderCheck("unknown", "unverifiable", None, "no sender was given, so who sent it can't be checked")
    return SenderCheck("unknown", "unverifiable", None, "unrecognised sender format")
