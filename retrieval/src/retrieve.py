"""
Owner: Member 2. Used by app/pipeline.py — keep the function signature.

retrieve(text, need) = Whoosh search (top 20) -> TF-IDF re-rank (keep top 3)
-> first candidate whose adapted reply passes the safety filter.

Prebuilt-index rule: the Whoosh index (models/retrieval_index/) and the fitted TF-IDF
(models/tfidf_retrieval.pkl) are built OFFLINE by `python -m retrieval.src.index` and
committed to git. retrieve() only LOADS them. It never builds the index or fits TF-IDF.
"""
import logging
import re
import threading
from pathlib import Path
from typing import Dict, List, Optional

from retrieval.src.adapt_reply import MIN_SAFE_SENTENCES, adapt_reply, safe_sentences
from retrieval.src.index import search

log = logging.getLogger("mindmate.retrieval")

ROOT = Path(__file__).resolve().parents[2]
TFIDF_PATH = ROOT / "models" / "tfidf_retrieval.pkl"

# THRESHOLD is only a "nothing matched" guard, NOT a quality filter: spot checks showed the
# score does not separate good from bad replies (a good match scored 0.10, an off-topic one 0.30).
THRESHOLD = 0.09           # best final_score below this -> generic listening reply
W_QUESTION = 0.7           # final_score = W_QUESTION * cos(user, question) + W_ANSWER * cos(user, answer)
W_ANSWER = 0.3
SEARCH_K = 20              # Whoosh candidates to re-rank
TOP_N = 3                  # candidates tried (in cosine order) for a safe reply
MAX_SENTENCES = 3
VALID_NEEDS = ("vent", "advice", "task", "unclear")

# Same text as LISTENING_FALLBACK in app/pipeline.py (copied, not imported: importing app/
# from here would be a circular import). Keep the two in sync if Member 4 changes it.
FALLBACK_REPLY = ("Thank you for telling me. I'm here and I'm listening. "
                  "Would you like to tell me a little more about what has been happening?")

# "vent" replies prefer sentences that validate the feeling before anything else.
_VALIDATING = re.compile(r"\b(?:it sounds|that sounds|sounds like|understandable|you feel|you(?:'re| are) feeling|"
                         r"makes sense|valid|natural|normal to|common to|not alone|i hear you|i'm sorry)\b", re.I)

_vectorizer = None
_load_failed = False
_load_lock = threading.Lock()


def _fallback() -> Dict:
    return {"reply": FALLBACK_REPLY, "score": 0.0, "source_id": "fallback"}


# ---------------------------------------------------------------------------------------
# offline: fit + save the TF-IDF (called by `python -m retrieval.src.index` / notebook 02)
# ---------------------------------------------------------------------------------------
def build_tfidf(corpus_csv: str, path: Path = TFIDF_PATH):
    """Fit TF-IDF on every corpus question AND answer and save it with joblib. OFFLINE ONLY."""
    import joblib
    import pandas as pd
    from sklearn.feature_extraction.text import TfidfVectorizer

    df = pd.read_csv(corpus_csv, dtype=str, keep_default_na=False)
    # min_df=2 drops one-off bigrams so the pickle stays small (size rule: all files < 50 MB)
    vec = TfidfVectorizer(lowercase=True, stop_words="english", ngram_range=(1, 2),
                          sublinear_tf=True, min_df=2)
    vec.fit(df["question"].tolist() + df["answer"].tolist())
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(vec, path)
    print(f"TF-IDF fitted on {len(df)} questions + answers ({len(vec.vocabulary_)} terms); "
          f"saved {path} ({path.stat().st_size / 1e6:.2f} MB)")
    return vec


# ---------------------------------------------------------------------------------------
# runtime: load only
# ---------------------------------------------------------------------------------------
def _load_vectorizer():
    """Load the fitted TF-IDF once; return None (and warn once) if missing or unreadable."""
    global _vectorizer, _load_failed
    if _vectorizer is not None or _load_failed:
        return _vectorizer
    with _load_lock:
        if _vectorizer is None and not _load_failed:
            try:
                import joblib
                if not TFIDF_PATH.exists():
                    raise FileNotFoundError(TFIDF_PATH)
                _vectorizer = joblib.load(TFIDF_PATH)
            except Exception as exc:
                _load_failed = True
                log.warning("Could not load %s (%s). retrieve() will return the generic listening reply. "
                            "Build it offline with `python -m retrieval.src.index`.", TFIDF_PATH, exc)
    return _vectorizer


def cosine_scores(vec, text: str, questions: List[str]) -> List[float]:
    """Cosine similarity between the user text and each question (TF-IDF rows are L2-normalised)."""
    m = vec.transform([text] + list(questions))
    return (m[1:] @ m[0].T).toarray().ravel().tolist()


def final_scores(vec, text: str, candidates: List[Dict]) -> List[float]:
    """Re-rank score per candidate: W_QUESTION * cos(text, question) + W_ANSWER * cos(text, answer)."""
    q = cosine_scores(vec, text, [c["question"] for c in candidates])
    a = cosine_scores(vec, text, [c["answer"] for c in candidates])
    return [W_QUESTION * qs + W_ANSWER * as_ for qs, as_ in zip(q, a)]


def _reply_for(answer: str, need: str) -> str:
    """Short reply from one counselor answer. Returns "" if it has no safe 2+ sentences.

    need: "vent" -> sentences that validate the feeling come first (max 3).
          "advice" / "task" / "unclear" (and anything else) -> the normal adapt_reply().
    """
    if need != "vent":
        return adapt_reply(answer, MAX_SENTENCES)
    sentences = safe_sentences(answer)
    if len(sentences) < MIN_SAFE_SENTENCES:
        return ""
    validating = [s for s in sentences if _VALIDATING.search(s)]
    rest = [s for s in sentences if s not in validating]
    return " ".join((validating + rest)[:MAX_SENTENCES])


def retrieve(text: str, need: str = "advice") -> Dict:
    """Return {"reply": str, "score": float, "source_id": str}. Never raises.

    Falls back to a gentle listening reply (score 0.0, source_id "fallback") when the text
    is empty, the index/TF-IDF could not be loaded, nothing matches well enough
    (best final_score < THRESHOLD), or none of the top 3 answers has a safe reply.
    """
    try:
        text = (text or "").strip() if isinstance(text, str) else ""
        if not text:
            return _fallback()
        need = need if need in VALID_NEEDS else "advice"

        vec = _load_vectorizer()
        if vec is None:
            return _fallback()
        candidates = search(text, SEARCH_K)
        if not candidates:
            return _fallback()

        scores = final_scores(vec, text, candidates)
        ranked = sorted(zip(scores, range(len(candidates))), key=lambda t: (-t[0], t[1]))[:TOP_N]
        if ranked[0][0] < THRESHOLD:
            return _fallback()

        for score, i in ranked:
            if score < THRESHOLD:
                break                      # remaining candidates are even less similar
            reply = _reply_for(candidates[i]["answer"], need)
            if reply:
                return {"reply": reply, "score": float(score), "source_id": candidates[i]["id"]}
        return _fallback()
    except Exception:
        log.exception("retrieve() failed")
        return _fallback()
