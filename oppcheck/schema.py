"""Data models shared by the dataset, agents and evaluation."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

Label = Literal["Proceed", "Verify Further", "Avoid"]
LABELS: tuple[Label, ...] = ("Proceed", "Verify Further", "Avoid")
Channel = Literal["email", "whatsapp", "instagram", "telegram", "sms", "linkedin", "website", "other"]


class Sender(BaseModel):
    name: str
    address: str  # email address, phone number or social handle


class Attachment(BaseModel):
    name: str
    text: str


class Case(BaseModel):
    """One offer as the student received it. Contains no label."""

    id: str = ""
    channel: Channel
    received: date
    sender: Sender
    subject: str = ""
    message: str
    links: list[str] = Field(default_factory=list)
    logos: list[str] = Field(default_factory=list)  # logo ids shown in the message
    attachments: list[Attachment] = Field(default_factory=list)
    # Set when the message text was read from an image (poster or screenshot) by OCR, 0-100.
    ocr_confidence: float | None = None

    def documents(self) -> dict[str, str]:
        """All text sources in the case, keyed by a citable source name."""
        docs = {"message": self.message}
        for a in self.attachments:
            docs[f"attachment:{a.name}"] = a.text
        return docs


CASES_DIR = Path(__file__).resolve().parent.parent / "data" / "cases"


def load_case(case_id: str, cases_dir: Path = CASES_DIR) -> Case:
    with open(cases_dir / f"{case_id}.yaml", encoding="utf-8") as f:
        return Case.model_validate(yaml.safe_load(f))


def load_all_cases(cases_dir: Path = CASES_DIR) -> list[Case]:
    return [load_case(p.stem, cases_dir) for p in sorted(cases_dir.glob("C*.yaml"))]
