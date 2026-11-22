"""
Owner: Member 3. Conversation logic. Used by app/pipeline.py — keep method names.
"""
import json
import random
from pathlib import Path
from typing import Dict, Optional

TASKS = json.loads((Path(__file__).resolve().parent / "tasks.json").read_text())
FOLLOW_UP = "Do you want to talk about it, or would something to try right now help more?"


class DialogueManager:
    def __init__(self):
        self.sessions: Dict[str, Dict] = {}   # session_id -> {"asked_follow_up": bool, "turns": int}

    def state(self, session_id: str) -> Dict:
        return self.sessions.setdefault(session_id, {"asked_follow_up": False, "turns": 0})

    def should_ask_follow_up(self, session_id: str, need: str) -> bool:
        """Ask at most ONE follow-up per conversation, only when the need is unclear."""
        s = self.state(session_id)
        return need == "unclear" and not s["asked_follow_up"]

    def mark_follow_up(self, session_id: str) -> None:
        self.state(session_id)["asked_follow_up"] = True

    def pick_task(self, text: str) -> Optional[Dict]:
        """Pick a task whose tags appear in the message; otherwise a random one."""
        t = text.lower()
        matches = [k for k in TASKS if any(tag in t for tag in k.get("tags", []))]
        return random.choice(matches or TASKS)

    @staticmethod
    def resolve_follow_up_answer(text: str) -> Optional[str]:
        """Map the answer to the follow-up question to a need. TODO: improve."""
        t = text.lower()
        if any(w in t for w in ("do", "try", "task", "something")):
            return "task"
        if any(w in t for w in ("talk", "listen", "vent")):
            return "vent"
        return None
