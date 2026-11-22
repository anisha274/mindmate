"""Owner: Member 2. Whoosh index helpers."""
from pathlib import Path

INDEX_DIR = Path(__file__).resolve().parents[1] / "index"


def build_index(corpus_csv: str) -> None:
    """Create a Whoosh index (fields: id, question, answer) in INDEX_DIR."""
    # TODO
    raise NotImplementedError


def search(query: str, k: int = 20):
    """Return up to k candidate rows (dicts) from Whoosh for re-ranking."""
    # TODO
    raise NotImplementedError
