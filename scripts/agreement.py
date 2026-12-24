"""Compare blind second-labeller labels with the reference labels.

Reports raw agreement, Cohen's kappa, a confusion table, and every disagreement.
Run: python scripts/agreement.py data/blind_labels.csv
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ("Proceed", "Verify Further", "Avoid")


def cohens_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[l] * cb[l] for l in LABELS) / (n * n)
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def main(blind_path: str):
    ref = {r["case_id"]: r for r in csv.DictReader(open(ROOT / "data" / "labels.csv", encoding="utf-8"))}
    blind = {r["case_id"]: r for r in csv.DictReader(open(blind_path, encoding="utf-8"))}
    ids = sorted(blind)
    a = [ref[i]["label"] for i in ids]
    b = [blind[i]["label"].strip() for i in ids]

    agree = sum(x == y for x, y in zip(a, b))
    print(f"Cases compared: {len(ids)}")
    print(f"Raw agreement: {agree}/{len(ids)} = {agree / len(ids):.0%}")
    print(f"Cohen's kappa: {cohens_kappa(a, b):.2f}")
    print("\nConfusion (rows = reference, columns = blind):")
    print(f"{'':16}" + "".join(f"{l:>16}" for l in LABELS))
    for r in LABELS:
        print(f"{r:16}" + "".join(f"{sum(1 for x, y in zip(a, b) if x == r and y == c):>16}" for c in LABELS))
    print("\nDisagreements:")
    for i, x, y in zip(ids, a, b):
        if x != y:
            print(f"- {i}: reference={x}, blind={y}\n  reference: {ref[i]['rationale']}\n  blind: {blind[i]['reason']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "blind_labels.csv"))
