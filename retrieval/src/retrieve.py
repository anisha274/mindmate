"""
Owner: Member 2. Used by app/pipeline.py — keep the function signature.
"""
from typing import Dict


def retrieve(text: str, need: str = "advice") -> Dict:
    """
    Return {"reply": str, "score": float, "source_id": str}.
    Steps: Whoosh search (top 20) -> TF-IDF cosine re-rank -> adapt_reply(best answer).
    """
    # TODO: replace this placeholder with the real search
    return {"reply": "Thank you for sharing that with me. It sounds like a lot to carry.",
            "score": 0.0, "source_id": "placeholder"}
