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
MIN_MODEL_WORDS = 3          # the model needs context: 1-2 word messages ("Talk", "advice") are judged by the rules only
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


EVERYDAY = {"i dont know", "dont know", "i dont know what to do", "i really dont know", "i dont know anymore what to say"}
SURE_THRESHOLD = 0.85        # model alone at/above this -> full crisis reply; below (>= 0.5) -> ask first


def crisis_level(text: str):
    """"crisis" (phrase/pattern, or model >= 0.85), "check" (model 0.5-0.85 only), or None.

    The model gives ordinary sadness ("I feel so lonely at university" 0.80) and real risk
    ("I feel like a burden to everyone" 0.54) similar scores, so a model-only hit below 0.85 is
    answered by asking the student directly (pipeline: CHECK_IN_REPLY) instead of the help box.
    """
    t = normalise(text)
    for idiom in SAFE_IDIOMS:
        t = t.replace(idiom, " ")
    if any(_phrase_in(p, t) for p in PHRASES):
        return "crisis"
    if any(p.search(t) for p in PATTERNS):
        return "crisis"
    if len(t.split()) < MIN_MODEL_WORDS:      # e.g. "Talk" as the answer to the follow-up question
        return None
    if " ".join(t.split()) in EVERYDAY:       # the whole message is an everyday phrase (model scores "i dont know" 0.58)
        return None
    score = risk_score(t)
    if score >= SURE_THRESHOLD:
        return "crisis"
    return "check" if score >= RISK_THRESHOLD else None


def check_crisis(text: str) -> bool:
    """True if the message shows self-harm or suicide risk (either level). Prefer false alarms over misses."""
    return crisis_level(text) is not None


def crisis_reply() -> Dict:
    """Short, gentle text for the chat bubble; the numbers go in `services`.

    The app shows `services` in the help box, one line each, as tap-to-call buttons,
    in the order of REFERRALS["crisis"] (999 stays last). The bubble has no numbers,
    so the student is not hit with a wall of text, and the chat keeps going after it.
    """
    reply = (
        "I'm really sorry you're feeling this way, and I'm glad you told me. "
        "You don't have to carry this alone. Talking to someone right now can help, "
        "and you can call them from the box above. "
        "I'm still here if you want to keep talking. "
        "আপনি একা নন। আমি এখানে আছি।"
    )
    services = [f"{r['label']}: {r['contact']} ({r['hours'].split(',')[0]})" for r in REFERRALS["crisis"]]
    return {"reply": reply, "services": services}
