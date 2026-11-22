"""
Owner: Member 1. Used by app/pipeline.py — keep the function signature.
"""
from pathlib import Path
from typing import Tuple

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "need_model.pkl"
CONFIDENCE_THRESHOLD = 0.55   # below this we return "unclear"
_model = None


def _load():
    global _model
    if _model is None and MODEL_PATH.exists():
        import joblib
        _model = joblib.load(MODEL_PATH)   # sklearn Pipeline(TfidfVectorizer, MultinomialNB)
    return _model


def predict_need(text: str) -> Tuple[str, float]:
    """Return (need, confidence). need in {"vent","advice","task","unclear"}."""
    model = _load()
    if model is None:
        return "unclear", 0.0          # placeholder until the model is trained
    probs = model.predict_proba([text])[0]
    best = probs.argmax()
    label, conf = model.classes_[best], float(probs[best])
    return (label if conf >= CONFIDENCE_THRESHOLD else "unclear"), conf
