"""Evaluation metrics, matching the success criteria in docs/problem.md."""

from __future__ import annotations

from ..schema import LABELS


def confusion(y_true: list[str], y_pred: list[str]) -> dict[str, dict[str, int]]:
    m = {t: {p: 0 for p in LABELS} for t in LABELS}
    for t, p in zip(y_true, y_pred):
        m[t][p] += 1
    return m


def f1_per_label(y_true, y_pred) -> dict[str, float]:
    out = {}
    for l in LABELS:
        tp = sum(t == l and p == l for t, p in zip(y_true, y_pred))
        fp = sum(t != l and p == l for t, p in zip(y_true, y_pred))
        fn = sum(t == l and p != l for t, p in zip(y_true, y_pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        out[l] = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return out


def summarise(y_true: list[str], y_pred: list[str]) -> dict:
    f1 = f1_per_label(y_true, y_pred)
    genuine = [p for t, p in zip(y_true, y_pred) if t == "Proceed"]
    fakes = [p for t, p in zip(y_true, y_pred) if t == "Avoid"]
    return {
        "n": len(y_true),
        "accuracy": round(sum(t == p for t, p in zip(y_true, y_pred)) / len(y_true), 3),
        "macro_f1": round(sum(f1.values()) / len(f1), 3),
        "f1": {k: round(v, 3) for k, v in f1.items()},
        # Worst error for students: a genuine opportunity rejected outright.
        "false_alarm_rate_genuine": round(sum(p == "Avoid" for p in genuine) / len(genuine), 3) if genuine else None,
        # Fakes that were NOT waved through as Proceed (target >= 95%).
        "fakes_not_proceed": round(sum(p != "Proceed" for p in fakes) / len(fakes), 3) if fakes else None,
        "confusion": confusion(y_true, y_pred),
    }
