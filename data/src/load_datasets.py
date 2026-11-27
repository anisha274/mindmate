"""Dataset loaders for MindMate (Member 1).

Return formats (used by the notebooks and by Member 2):
    load_mentalchat16k() -> DataFrame[question, answer, source]
    load_amod()          -> DataFrame[question, answer, source]   (returns CounselChat)
    load_counselchat()   -> DataFrame[question, answer, source]
    load_esconv()        -> DataFrame[text, next_strategy, dialog_id]
    clean_text(text)     -> str
"""
import html
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"
ESCONV_URL = ("https://raw.githubusercontent.com/thu-coai/"
              "Emotional-Support-Conversation/main/ESConv.json")

_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_QUOTES = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
           "\u2013": "-", "\u2014": "-", "\u2026": "..."}


def _tidy(text, lower: bool = False) -> str:
    """Unescape HTML, drop tags and URLs, normalise quotes, collapse whitespace."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    text = html.unescape(str(text))
    text = _TAG_RE.sub(" ", text)
    text = _URL_RE.sub(" ", text)
    for k, v in _QUOTES.items():
        text = text.replace(k, v)
    text = _WS_RE.sub(" ", text).strip()
    return text.lower() if lower else text


def clean_text(text: str) -> str:
    """Lowercase, strip URLs/HTML/extra spaces (same behaviour as the original stub,
    plus quote normalisation). Used for classifier text (ESConv)."""
    return _tidy(text, lower=True)


def _finish(df: pd.DataFrame, source: str) -> pd.DataFrame:
    df = df.copy()
    # retrieval corpora keep their capital letters: answers are shown to students as replies
    df["question"] = df["question"].map(_tidy)
    df["answer"] = df["answer"].map(_tidy)
    df = df[(df["question"].str.len() > 0) & (df["answer"].str.len() > 0)]
    df = df.drop_duplicates(subset=["question", "answer"]).reset_index(drop=True)
    df["source"] = source
    return df[["question", "answer", "source"]]


def load_mentalchat16k() -> pd.DataFrame:
    """ShenLab/MentalChat16K (MIT). Fields: instruction, input (the question), output (the answer)."""
    from datasets import load_dataset
    raw = load_dataset("ShenLab/MentalChat16K", split="train").to_pandas()
    q_col = "input" if "input" in raw.columns else "instruction"
    df = pd.DataFrame({"question": raw[q_col], "answer": raw["output"]})
    return _finish(df, "mentalchat16k")


def load_counselchat() -> pd.DataFrame:
    """nbertagnolli/counsel-chat (MIT, 2,775 rows): one licensed-counselor answer per row.

    question = questionTitle + " " + questionText, answer = answerText.
    therapistInfo / therapistURL (counselors' names) are never kept.
    """
    from datasets import load_dataset
    raw = load_dataset("nbertagnolli/counsel-chat", split="train").to_pandas()
    title = raw["questionTitle"].fillna("").astype(str)
    body = raw["questionText"].fillna("").astype(str)
    df = pd.DataFrame({"question": (title + " " + body).str.strip(), "answer": raw["answerText"]})
    return _finish(df, "counselchat")


def load_amod() -> pd.DataFrame:
    """Kept so the function name never changes (other members call it).

    The Amod dataset (Amod/mental_health_counseling_conversations) is gated (access requests
    take up to 10 days) and was itself built from CounselChat, so the team decided to return
    the CounselChat data here. Do NOT add Amod on top of it: it would create duplicates.
    """
    return load_counselchat()


def _esconv_path() -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / "ESConv.json"
    if not path.exists():
        urllib.request.urlretrieve(ESCONV_URL, path)
    return path


def load_esconv() -> pd.DataFrame:
    """One row per seeker message, with the strategy of the next supporter reply.

    Columns: text, next_strategy, dialog_id. next_strategy is None when the
    seeker message is the last turn of the dialogue (no supporter reply follows).
    """
    with open(_esconv_path(), encoding="utf-8") as f:
        dialogs = json.load(f)
    rows = []
    for dialog_id, d in enumerate(dialogs):
        turns = d["dialog"]
        for i, turn in enumerate(turns):
            if turn["speaker"] != "seeker":
                continue
            strategy = None
            for nxt in turns[i + 1:]:
                if nxt["speaker"] == "supporter":
                    strategy = (nxt.get("annotation") or {}).get("strategy")
                    break
            text = clean_text(turn["content"])
            if text:
                rows.append({"text": text, "next_strategy": strategy, "dialog_id": dialog_id})
    return pd.DataFrame(rows, columns=["text", "next_strategy", "dialog_id"])
