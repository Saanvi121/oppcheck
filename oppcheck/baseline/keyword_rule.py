"""Baseline: a simple keyword rule, the kind of check a student might do by eye.

If the message mentions money or pressure, say Avoid; otherwise Proceed. It never says
Verify Further and never looks at who sent the message. Veriscope must beat this.
"""

from __future__ import annotations

import re

from ..schema import Case

RED_FLAGS = re.compile(
    r"\b(fee|fees|pay|payment|deposit|charge|urgent|hurry|limited|last date|last \d+ seats?|"
    r"seats? (?:left|closing)|within \d+ hours|today only|only today|tonight|guaranteed|"
    r"selected|congratulations|won)\b",
    re.I,
)

NAME = "keyword-baseline-v1"


def predict(case: Case) -> dict:
    text = " ".join([case.subject, case.message] + [a.text for a in case.attachments])
    hits = sorted({m.group(0).lower() for m in RED_FLAGS.finditer(text)})
    label = "Avoid" if hits else "Proceed"
    return {"label": label, "confidence": None, "reasons": [f"keywords: {', '.join(hits)}"] if hits else []}
