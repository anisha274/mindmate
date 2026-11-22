"""
Owner: Member 3. Runs FIRST on every message. Used by app/pipeline.py.
"""
import json
from pathlib import Path
from typing import Dict, List

_HERE = Path(__file__).resolve().parent
PHRASES: List[str] = json.loads((_HERE / "crisis_phrases.json").read_text())["phrases"]
REFERRALS: Dict = json.loads((_HERE / "referrals.json").read_text())


def check_crisis(text: str) -> bool:
    """True if the message shows self-harm or suicide risk. Prefer false alarms over misses."""
    t = text.lower()
    return any(p in t for p in PHRASES)
    # TODO: add a small classifier for phrasings the list misses


def crisis_reply() -> Dict:
    lines = [f"{r['name']}: {r['contact']}" for r in REFERRALS["crisis"]]
    return {
        "reply": "I'm really glad you told me. You deserve support right now from a person who can help. "
                 "Please reach out now: " + "; ".join(lines) + ". If you are in immediate danger, call 999.",
        "services": [r["name"] for r in REFERRALS["crisis"]],
    }
