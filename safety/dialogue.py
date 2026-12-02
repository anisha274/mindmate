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
                "activity", "right now", "kichu korte chai", "kichu ekta korte", "ki kora jay ekhon",
                "kichu korte dao", "kaj dao", "ekta kaj", "কিছু করতে দাও"]
ADVICE_ANSWERS = ["advice", "advise", "suggest", "suggestion", "tips", "tip", "what should i do", "how do i",
                  "how can i", "help me fix", "solution", "ki korbo", "kivabe",
                  "poramorsho", "poramarsho", "ki kora uchit", "upay", "পরামর্শ", "কি করবো"]
VENT_ANSWERS = ["talk", "listen", "vent", "just want someone", "hear me", "let it out", "share",
                "kotha bolte chai", "kotha bolbo", "shuno", "ami bolte chai", "শুধু শোনো", "কথা বলতে চাই"]

# Clear requests the need classifier may miss (it was trained on English only). Checked BEFORE the
# classifier, as whole words, so plain feelings ("I can't sleep") still go to the model.
RULE_VENT = ["just listen", "listen to me", "just want to talk", "want to talk", "need to talk", "want to vent",
             "need to vent", "shudhu shuno", "amar kotha shuno", "kotha bolte chai", "kotha bolbo",
             "ami bolte chai", "শুধু শোনো", "কথা বলতে চাই"]
RULE_ADVICE = ["poramorsho", "poramarsho", "ki korbo", "ki kora uchit", "kivabe", "upay", "what should i do",
               "any advice", "give me advice", "some tips", "পরামর্শ", "কি করবো"]
RULE_TASK = ["kichu korte dao", "kichu ekta korte", "kaj dao", "ekta kaj", "something to do", "give me a task",
             "something else to do", "something else please", "another one", "another task", "another exercise",
             "onno kichu dao", "arekta dao",
             "give me an exercise", "কিছু করতে দাও"]

# "No / I don't want this" in English, Banglish and Bangla. Bare short words ("no", "na") only count
# when the whole message is short, so "I have no friends" is not a refusal.
REFUSAL_PHRASES = ["dont want", "don't want", "do not want", "dont wanna", "no thanks", "not now", "chai na", "chaina", "korbo na", "korte chai na", "lagbe na",
                   "dorkar nai", "dorkar nei", "na thak", "চাই না", "লাগবে না", "করবো না"]
REFUSAL_SHORT_WORDS = {"no", "nope", "nah", "na", "not", "thak"}

# "I just want someone to listen" / "can we talk?" / "shudhu amar kotha shuno": a request to be heard
# with no topic yet. Searching the counselor answers with these words finds a random answer, so the
# app invites the student to share instead. Any other word (a topic) means it is not "only" a request.
LISTEN_WORDS = {"listen", "talk", "vent", "hear", "heard", "shuno", "shono", "kotha", "শোনো", "শুনো", "কথা"}
LISTEN_FILLER = {"i", "i'm", "im", "just", "want", "wanna", "need", "someone", "somebody", "anyone", "anybody",
                 "to", "me", "can", "could", "would", "will", "you", "please", "pls", "plz", "like", "a", "the",
                 "with", "who", "here", "be", "there", "for", "out", "and", "we", "us", "about", "it", "talking",
                 "listening", "only", "really", "ok", "okay", "hi", "hello", "hey", "do", "is", "are", "of",
                 "ami", "amar", "shudhu", "sudhu", "chai", "keu", "ekjon", "bolte", "bolbo", "boli", "ektu",
                 "একটু", "আমি", "আমার", "শুধু", "চাই", "বলতে", "কেউ"}


def _has(t: str, phrases) -> bool:
    """Whole-word match for Latin script, plain substring for Bangla script."""
    for p in phrases:
        if re.search(r"[\u0980-\u09ff]", p):
            if p in t:
                return True
        elif re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", t):
            return True
    return False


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
    def is_refusal(text: str) -> bool:
        """True for "no / I don't want this / chai na" (used right after a task was offered)."""
        t = _norm(text)
        if _has(t, REFUSAL_PHRASES):
            return True
        words = re.findall(r"\w+", t)
        return 0 < len(words) <= 3 and any(w in REFUSAL_SHORT_WORDS for w in words)

    @staticmethod
    def rule_need(text: str) -> Optional[str]:
        """"vent" | "advice" | "task" for a clear request in English/Banglish/Bangla, else None."""
        t = _norm(text)
        if _has(t, RULE_VENT):
            return "vent"
        if _has(t, RULE_ADVICE):
            return "advice"
        if _has(t, RULE_TASK):
            return "task"
        return None

    @staticmethod
    def topic_text(text: str) -> str:
        """The message without "I want to talk / listen to me" words, for the counselor search.

        "I want to talk about my exam results" -> "about my exam results": the request words matched
        unrelated answers ("my mother is combative when I don't want to talk"). Returns the original
        text if nothing would be left.
        """
        drop = LISTEN_WORDS | {"want", "wanna", "need", "talking", "listening", "chai", "bolte", "bolbo"}
        kept = [w for w in str(text).split() if w.lower().strip(".,!?;:'\"()।") not in drop]
        return " ".join(kept) if kept else str(text)

    @staticmethod
    def is_listen_request(text: str) -> bool:
        """True when the message only asks to be listened to, with no topic yet."""
        words = [w.strip(".,!?;:'\"()।") for w in _norm(text).split()]
        words = [w for w in words if w]
        if not words or not any(w in LISTEN_WORDS for w in words):
            return False
        return all(w in LISTEN_WORDS or w in LISTEN_FILLER for w in words)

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
