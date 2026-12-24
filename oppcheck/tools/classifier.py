"""Scam-text classifier signal (trained by scripts/train_classifier.py).

Returns None if the model has not been trained, so the rest of the pipeline still runs.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

MODEL = Path(__file__).resolve().parents[2] / "models" / "scam_text_clf.joblib"


@lru_cache(maxsize=1)
def _model():
    if not MODEL.exists():
        return None
    import joblib
    return joblib.load(MODEL)


def scam_probability(text: str) -> float | None:
    m = _model()
    return None if m is None else float(m.predict_proba([text])[0, 1])
