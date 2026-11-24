"""
Owner: Member 3 (Anisha). Runs FIRST on every message. Used by app/pipeline.py.

check_crisis() is tuned for HIGH RECALL: a false alarm only shows helplines,
but a missed crisis is dangerous. Three layers:
  1. normalise the text (lower-case, straight apostrophes, no repeated letters)
  2. remove harmless idioms ("dying to see", "kill time", ...)
  3. match phrase list (English, Banglish, Bangla) + regex patterns
  4. (optional) a trained TF-IDF + Logistic Regression model, models/risk_model.pkl,
     trained on Kaggle with safety/notebooks/01_train_risk_classifier.ipynb.
     Rules OR model -> crisis. Without the .pkl file, only the rules run.
"""
import json
import re
from pathlib import Path
from typing import Dict, List

_HERE = Path(__file__).resolve().parent
_CFG = json.loads((_HERE / "crisis_phrases.json").read_text(encoding="utf-8"))
PHRASES: List[str] = _CFG["phrases"]
PATTERNS = [re.compile(p) for p in _CFG.get("patterns", [])]
SAFE_IDIOMS: List[str] = _CFG.get("safe_idioms", [])
REFERRALS: Dict = json.loads((_HERE / "referrals.json").read_text(encoding="utf-8"))

MODEL_PATH = _HERE.parent / "models" / "risk_model.pkl"
RISK_THRESHOLD = 0.5         # chosen on Kaggle: same held-out recall as 0.35, fewer false alarms
_model = None
_model_loaded = False


def _load_model():
    global _model, _model_loaded
    if not _model_loaded:
        _model_loaded = True
        if MODEL_PATH.exists():
            import joblib
            _model = joblib.load(MODEL_PATH)
    return _model


def risk_score(text: str) -> float:
    """Model probability of risk (0..1), or 0.0 when no model file is present."""
    model = _load_model()
    if model is None:
        return 0.0
    return float(model.predict_proba([normalise(text)])[0][1])


def normalise(text: str) -> str:
    t = str(text).lower()
    t = t.replace("’", "'").replace("‘", "'")
    t = re.sub(r"(can|don|won|isn|doesn|didn)'?t\b", lambda m: m.group(1) + "t", t)  # can't -> cant
    t = t.replace("'", "")
    t = re.sub(r"([a-z])\1{2,}", r"\1", t)          # diiiie -> die
    t = re.sub(r"[^\w\sঀ-৿]", " ", t)     # keep letters, digits, Bangla
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _phrase_in(phrase: str, t: str) -> bool:
    if re.search(r"[ঀ-৿]", phrase):       # Bangla script: plain substring
        return phrase in t
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", t) is not None


def check_crisis(text: str) -> bool:
    """True if the message shows self-harm or suicide risk. Prefer false alarms over misses."""
    t = normalise(text)
    for idiom in SAFE_IDIOMS:
        t = t.replace(idiom, " ")
    if any(_phrase_in(p, t) for p in PHRASES):
        return True
    if any(p.search(t) for p in PATTERNS):
        return True
    return risk_score(t) >= RISK_THRESHOLD


def crisis_reply() -> Dict:
    lines = [f"{r['name']}: {r['contact']} ({r['hours']})" for r in REFERRALS["crisis"]]
    reply = (
        "I'm really glad you told me. You deserve support from a real person right now. "
        "Please reach out: " + "; ".join(lines) + ". If you are in immediate danger, call 999 now. "
        "আপনি একা নন। "
        "এখনই কথা বলুন: "
        "কান পেতে রই 09612-119911, "
        "জরুরি 999।"
    )
    return {"reply": reply, "services": [r["name"] for r in REFERRALS["crisis"]]}
