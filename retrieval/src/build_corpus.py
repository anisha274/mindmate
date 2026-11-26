"""
Owner: Member 2. Build the counselor Q&A corpus (retrieval/corpus.csv).

Sources (both loaded straight from the Hugging Face Hub, no login needed):
  * MentalChat16K  "ShenLab/MentalChat16K"        question = input,  answer = output
  * CounselChat    "nbertagnolli/counsel-chat"    question = questionTitle + questionText,
                                                  answer = answerText
Team decision: Amod ("Amod/mental_health_counseling_conversations") was replaced by
CounselChat (one of Amod's two original sources) because Amod is gated. Do NOT add
Amod back later: it would duplicate CounselChat rows.

We call datasets.load_dataset directly instead of data.src.load_datasets: Member 1's
loaders are still stubs, and we need the original, case-preserving text.

Run offline once:  python -m retrieval.src.build_corpus
"""
import re
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CORPUS_CSV = ROOT / "retrieval" / "corpus.csv"
COLUMNS = ["id", "question", "answer", "source"]
MIN_ANSWER_WORDS = 20
MAX_ANSWERS_PER_QUESTION = 3          # CounselChat: keep the top-upvoted answers only
# Size rule (corpus.csv + index + pickle must stay < 50 MB): replies use only the first few
# sentences, so each answer is cut to ~150 words at a sentence boundary.
MAX_ANSWER_WORDS = 150

MENTALCHAT_NAME = "ShenLab/MentalChat16K"
COUNSELCHAT_NAME = "nbertagnolli/counsel-chat"
MENTALCHAT_COLS = ("input", "output")
COUNSELCHAT_COLS = ("questionID", "questionTitle", "questionText", "answerText", "upvotes")


def clean(text) -> str:
    """Case-preserving clean: collapse all whitespace (incl. \\xa0) and strip.

    We do NOT use data.src.load_datasets.clean_text because it lower-cases, and the
    answers are shown to students as chat replies, so they must keep their capitals.
    """
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def truncate_answer(answer: str, max_words: int = MAX_ANSWER_WORDS) -> str:
    """Cut a long answer to ~max_words, ending at the last full sentence when possible."""
    words = answer.split()
    if len(words) <= max_words:
        return answer
    cut = " ".join(words[:max_words])
    if cut[-1] in ".!?":
        return cut
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    # back up to the last sentence end, but only if that keeps over half of the text
    return cut[:end + 1] if end > len(cut) // 2 else cut


def _load_hf(name: str, needed) -> pd.DataFrame:
    """Download a Hub dataset (train split) as a DataFrame; fail clearly if columns differ."""
    from datasets import load_dataset
    df = load_dataset(name, split="train").to_pandas()
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise RuntimeError(
            f"Dataset {name!r} has columns {list(df.columns)}; expected {list(needed)} "
            f"(missing: {missing}). The dataset schema changed - update build_corpus.py."
        )
    return df


def _filter(df: pd.DataFrame, stats: Dict[str, int], prefix: str) -> pd.DataFrame:
    """Drop empty rows, exact (question, answer) duplicates and short answers; record counts."""
    stats[f"{prefix}_raw"] = len(df)
    df = df[(df["question"] != "") & (df["answer"] != "")]
    stats[f"{prefix}_after_empty"] = len(df)
    df = df.drop_duplicates(subset=["question", "answer"], keep="first")
    stats[f"{prefix}_after_duplicates"] = len(df)
    df = df[df["answer"].str.split().str.len() >= MIN_ANSWER_WORDS]
    stats[f"{prefix}_after_short"] = len(df)
    return df


def _load_mentalchat() -> pd.DataFrame:
    raw = _load_hf(MENTALCHAT_NAME, MENTALCHAT_COLS)
    df = pd.DataFrame({
        "id": [f"mc_{i:06d}" for i in raw.index],
        "question": raw["input"].map(clean),
        "answer": raw["output"].map(clean),
        "source": "mentalchat16k",
    })
    return df


def _load_counselchat() -> pd.DataFrame:
    raw = _load_hf(COUNSELCHAT_NAME, COUNSELCHAT_COLS)
    question = (raw["questionTitle"].map(clean) + " " + raw["questionText"].map(clean)).str.strip()
    df = pd.DataFrame({
        "id": [f"cc_{i:06d}" for i in raw.index],
        "question": question,
        "answer": raw["answerText"].map(clean),
        "source": "counselchat",
        "_qid": raw["questionID"],
        "_upvotes": pd.to_numeric(raw["upvotes"], errors="coerce").fillna(0),
    })
    return df


def build_corpus_with_stats() -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Build the corpus and also return how many rows each cleaning step dropped."""
    stats: Dict[str, int] = {}

    mc = _filter(_load_mentalchat(), stats, "mentalchat16k")

    cc = _filter(_load_counselchat(), stats, "counselchat")
    # several therapists answer the same question: keep the most upvoted ones
    cc = (cc.sort_values(["_qid", "_upvotes", "id"], ascending=[True, False, True])
            .groupby("_qid", sort=False).head(MAX_ANSWERS_PER_QUESTION))
    stats["counselchat_after_top3"] = len(cc)

    corpus = pd.concat([mc[COLUMNS], cc[COLUMNS]], ignore_index=True)
    corpus = corpus.sort_values("id", kind="stable").reset_index(drop=True)
    long_answers = corpus["answer"].str.split().str.len() > MAX_ANSWER_WORDS
    stats["answers_truncated"] = int(long_answers.sum())
    corpus["answer"] = corpus["answer"].map(truncate_answer)
    return corpus, stats


def build_corpus() -> pd.DataFrame:
    """Return the cleaned corpus with columns exactly: id, question, answer, source."""
    return build_corpus_with_stats()[0]


def save_corpus(df: pd.DataFrame, path: Path = CORPUS_CSV) -> Path:
    """Write the corpus as UTF-8 CSV (no index) and print row counts and file size."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"Saved {len(df)} rows to {path}")
    print(df["source"].value_counts().to_string())
    print(f"File size: {path.stat().st_size / 1e6:.2f} MB")
    return path


if __name__ == "__main__":
    save_corpus(build_corpus())
