"""
Owner: Member 3 (Anisha). Conversation logic. Used by app/pipeline.py — keep method names.
"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

TASKS: List[Dict] = json.loads((Path(__file__).resolve().parent / "tasks.json").read_text(encoding="utf-8"))
FOLLOW_UP = "Do you want to talk about it, or would something to try right now help more?"

# words in the student's message -> task tags
TAG_KEYWORDS = {
    "sleep": ["sleep", "insomnia", "awake", "tired at night", "ghum"],
    "exam": ["exam", "test", "quiz", "midterm", "final", "result", "grade", "porikkha"],
    "study": ["study", "studying", "assignment", "deadline", "homework", "project", "pora"],
    "panic": ["panic", "heart racing", "cant breathe", "can't breathe", "shaking"],
    "anxiety": ["anxious", "anxiety", "worried", "worry", "nervous", "scared", "tension", "overthinking"],
    "overthinking": ["overthinking", "cant stop thinking", "can't stop thinking", "racing thoughts"],
    "overwhelmed": ["overwhelmed", "too much", "cant cope", "can't cope", "pressure", "stressed out"],
    "stress": ["stress", "stressed", "pressure", "tension"],
    "low": ["low", "nothing feels good", "empty", "numb", "hopeless", "unmotivated", "mon kharap"],
    "sad": ["sad", "crying", "cry", "upset", "hurt", "heartbroken", "mon kharap"],
    "lonely": ["lonely", "alone", "no friends", "nobody", "isolated", "eka"],
    "angry": ["angry", "anger", "furious", "mad at", "irritated", "rag"],
    "tired": ["tired", "exhausted", "no energy", "drained"],
    "focus": ["focus", "concentrate", "distracted", "procrastinat"],
    "guilt": ["guilty", "my fault", "ashamed", "failure", "failed"],
}

TASK_ANSWERS = ["something to do", "something to try", "give me something", "a task", "task", "exercise",
                "activity", "right now", "kichu korte chai", "kichu ekta korte", "ki kora jay ekhon"]
ADVICE_ANSWERS = ["advice", "advise", "suggest", "suggestion", "tips", "tip", "what should i do", "how do i",
                  "how can i", "help me fix", "solution", "ki korbo", "kivabe"]
VENT_ANSWERS = ["talk", "listen", "vent", "just want someone", "hear me", "let it out", "share",
                "kotha bolte chai", "kotha bolbo", "shuno"]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).lower().replace("’", "'")).strip()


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

    @staticmethod
    def detect_tags(text: str) -> List[str]:
        t = _norm(text)
        return [tag for tag, words in TAG_KEYWORDS.items() if any(w in t for w in words)]

    def pick_task(self, text: str, context: str = "") -> Optional[Dict]:
        """
        Pick the task whose tags best match the message (plus optional earlier context).
        No match -> slow breathing (first task), which suits most stressful moments.
        """
        tags = set(self.detect_tags(text + " " + context))
        if not tags:
            return TASKS[0]
        best = max(TASKS, key=lambda k: (len(tags & set(k.get("tags", []))), -TASKS.index(k)))
        return best if tags & set(best.get("tags", [])) else TASKS[0]

    @staticmethod
    def resolve_follow_up_answer(text: str) -> Optional[str]:
        """Map the answer to the follow-up question to "task" | "advice" | "vent" | None."""
        t = _norm(text)
        if any(w in t for w in TASK_ANSWERS):
            return "task"
        if any(w in t for w in ADVICE_ANSWERS):
            return "advice"
        if any(w in t for w in VENT_ANSWERS):
            return "vent"
        return None
