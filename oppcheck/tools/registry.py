"""Read-only access to the sandbox registry (the only trusted evidence)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

REGISTRY_DIR = Path(__file__).resolve().parents[2] / "data" / "registry"


@dataclass(frozen=True)
class Org:
    slug: str
    name: str
    aliases: tuple[str, ...]
    type: str
    domains: tuple[str, ...]
    email_domains: tuple[str, ...]
    social: dict = field(hash=False, compare=False, default_factory=dict)
    logo_id: str = ""
    payment_channels: tuple[str, ...] = ()
    page: str = ""
    documents: tuple[str, ...] = ()
    facts: dict = field(hash=False, compare=False, default_factory=dict)  # machine-checkable facts (registry_facts.py)


@lru_cache(maxsize=1)
def load_registry(registry_dir: Path = REGISTRY_DIR) -> tuple[Org, ...]:
    raw = yaml.safe_load((registry_dir / "index.yaml").read_text(encoding="utf-8"))
    orgs = []
    for o in raw["organisations"]:
        orgs.append(Org(
            slug=o["slug"], name=o["name"], aliases=tuple(o.get("aliases", [])), type=o["type"],
            domains=tuple(o["domains"]), email_domains=tuple(o["email_domains"]),
            social=o.get("social", {}), logo_id=o.get("logo_id", ""), facts=o.get("facts", {}) or {},
            payment_channels=tuple(o.get("payment_channels", [])), page=o["page"],
            documents=tuple(o.get("documents", [])),
        ))
    return tuple(orgs)


def org_by_slug(slug: str) -> Org | None:
    return next((o for o in load_registry() if o.slug == slug), None)


def org_by_logo(logo_id: str) -> Org | None:
    return next((o for o in load_registry() if o.logo_id == logo_id), None)


def orgs_mentioned(text: str) -> list[Org]:
    """Organisations whose name or alias appears in the text (whole-word, case-insensitive).

    Longer aliases are matched first so "Brightpath Educational Society" is not read as
    "Brightpath Foundation"; callers still decide whether a mention is a claim of identity.
    """
    found = []
    low = text.lower()
    for o in load_registry():
        for alias in sorted(set(o.aliases) | {o.name}, key=len, reverse=True):
            if re.search(rf"(?<![\w-]){re.escape(alias.lower())}(?![\w-])", low):
                found.append(o)
                break
    return found


def all_official_domains() -> dict[str, Org]:
    out = {}
    for o in load_registry():
        for d in o.domains + o.email_domains:
            out[d.lower()] = o
    return out


def source_lines(rel_path: str) -> list[str]:
    """Lines of a registry page or document, for citation (1-based when cited)."""
    return (REGISTRY_DIR / rel_path).read_text(encoding="utf-8").splitlines()
