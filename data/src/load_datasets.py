"""Owner: Member 1. Dataset loaders (run on Kaggle)."""
import pandas as pd


def load_mentalchat16k() -> pd.DataFrame:
    """Return columns: question, answer, source='mentalchat16k'."""
    # TODO: from datasets import load_dataset; load_dataset("ShenLab/MentalChat16K")
    raise NotImplementedError


def load_amod() -> pd.DataFrame:
    """Return columns: question, answer, source='amod'."""
    # TODO: load_dataset("Amod/mental_health_counseling_conversations")
    raise NotImplementedError


def load_esconv() -> pd.DataFrame:
    """Return one row per seeker turn: text, next_strategy, dialog_id."""
    # TODO: download ESConv.json from the GitHub repo and flatten the dialogues
    raise NotImplementedError


def clean_text(text: str) -> str:
    """Lowercase, strip URLs/extra spaces. Keep it simple and shared with the app."""
    import re
    text = re.sub(r"http\S+", " ", str(text).lower())
    return re.sub(r"\s+", " ", text).strip()
