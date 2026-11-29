"""Need classifier used by the app (Member 1).

    predict_need("something to do right now")  ->  ("task", 0.87)

Returns (need, confidence) where need is "vent" | "advice" | "task" | "unclear".
If the model file is missing or the top probability is below CONFIDENCE_THRESHOLD,
it returns "unclear" so the dialogue manager (Member 3) asks its follow-up question.
"""
from pathlib import Path
from typing import Tuple

import joblib

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "need_model.pkl"

# Tuned in data/notebooks/03_train_need_classifier.ipynb (threshold table). 0.70: explicit requests
# ("give me an exercise", "I just want someone to listen") are decided directly; plain descriptions
# of how the student feels ("I can't sleep and nothing feels good") stay "unclear" -> follow-up question.
CONFIDENCE_THRESHOLD = 0.70

# The model was trained on messages of 3+ words (1-2 word turns like "ok", "hello" carry no
# need signal). Shorter messages are only trusted if they are clearly a task request.
MIN_WORDS = 3

_model = None


def _load():
    global _model
    if _model is None and MODEL_PATH.exists():
        _model = joblib.load(MODEL_PATH)
    return _model


def predict_need(text: str) -> Tuple[str, float]:
    """Return (need, confidence 0..1). Never raises: bad input or no model -> ("unclear", 0.0)."""
    if not isinstance(text, str) or not text.strip():
        return "unclear", 0.0
    model = _load()
    if model is None:
        return "unclear", 0.0
    try:
        proba = model.predict_proba([text.strip()])[0]
    except Exception:
        return "unclear", 0.0
    best = int(proba.argmax())
    confidence = float(proba[best])
    need = str(model.classes_[best])
    if confidence < CONFIDENCE_THRESHOLD:
        return "unclear", round(confidence, 3)
    if len(text.split()) < MIN_WORDS and need != "task":
        return "unclear", round(confidence, 3)
    return need, round(confidence, 3)
