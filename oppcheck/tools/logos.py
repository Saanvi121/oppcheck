"""Logo-to-sender check: a logo shown by someone who is not that organisation is a red flag."""

from __future__ import annotations

from dataclasses import dataclass

from .registry import Org, org_by_logo


@dataclass
class LogoCheck:
    logo_id: str
    org: Org | None
    status: str   # matches_sender | mismatch | unknown_logo
    detail: str


def check_logos(logo_ids: list[str], sender_org: Org | None, linked_orgs: list[Org]) -> list[LogoCheck]:
    """A logo is consistent if the sender, or an official link in the message, belongs to its organisation.

    A forwarded genuine notice (for example a school forwarding an official post) is consistent when the
    message links to the organisation's official domain.
    """
    out = []
    linked = {o.slug for o in linked_orgs}
    for lid in logo_ids:
        org = org_by_logo(lid)
        if org is None:
            out.append(LogoCheck(lid, None, "unknown_logo", "logo not in the registry"))
        elif (sender_org and sender_org.slug == org.slug) or org.slug in linked:
            out.append(LogoCheck(lid, org, "matches_sender", f"{org.name} logo with an official sender or link"))
        else:
            out.append(LogoCheck(lid, org, "mismatch",
                                 f"{org.name} logo used by a sender and links that are not {org.name}'s"))
    return out
