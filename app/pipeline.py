"""
Owner: Member 4. Glue code: calls every module in the agreed order.
Order (do not change):
    1. crisis  ->  2. follow-up answer  ->  3. predict_need  ->  4. follow-up question  ->  5. task or retrieve
Each module works with placeholders, so the app runs from day 1.
If a teammate's module throws an error (e.g. a model file is missing), the app falls back
to a listening reply instead of crashing. The crisis check is NEVER skipped.

Follow-up context: when we ask the follow-up question, the student's message is saved in the
session state ("pending_text"). Their short answer ("what should I do", "something to do") only
decides the need; the task pick and the counselor search use the ORIGINAL message + the answer,
so "I failed my exam..." -> "what should I do" still finds an answer about exams.

No repeated task: the session state keeps the last task given ("last_task_id") and every task the
student said no to ("declined_tasks"). If one of those would be given again:
    - the student is saying no ("chai na", "don't want", "no") -> a gentle listening reply, no task,
      and that task is never offered again in this chat
    - otherwise (they want something else to do)                -> a DIFFERENT task from the bank
"""
import logging
import re

from shared.contract import ChatResponse, Task, NEEDS
from safety.crisis import crisis_level, crisis_reply
from safety.dialogue import DialogueManager, FOLLOW_UP, TASKS
from data.src.need_classifier import predict_need
from retrieval.src.retrieve import retrieve

log = logging.getLogger("mindmate.pipeline")
dm = DialogueManager()

EMPTY_REPLY = "I'm here whenever you're ready. How are you feeling today?"
LISTENING_FALLBACK = ("Thank you for telling me. I'm here and I'm listening. "
                      "Would you like to tell me a little more about what has been happening?")
LISTEN_INVITE = ("Of course. I'm here and I'm listening, take your time. "
                 "What's been on your mind?")
SKIP_TASK_REPLY = ("That's okay, we don't have to do that one. I'm here to listen. "
                   "Would you like to tell me what's on your mind?")

CHECK_IN_REPLY = ("That sounds really heavy, and I'm glad you told me. I want to ask you directly, because it "
                  "matters: are you having any thoughts of hurting yourself or ending your life? If you are, "
                  "Kaan Pete Roi (09612-119911) is there to talk right now.")
THANKS_REPLY = ("You're welcome. I'm glad you talked to me. I'm here anytime you want to come back.")
CHECK_IN_NO_REPLY = ("Thank you for telling me, I'm glad. Then let's look at what's making things hard. "
                     "What has been going on?")
SPACE_REPLY = ("That's okay. You don't have to talk right now, and I won't push. "
               "I'll be right here whenever you want to come back. If things ever feel too heavy, "
               "Kaan Pete Roi is there too: 09612-119911.")
HEALTH_REPLY = ("I'm sorry you're not feeling well. If it's your body, please rest, drink some water, and see "
                "a doctor or the ULAB medical centre if it doesn't get better soon. "
                "Is something on your mind too, or is it mostly how your body feels?")
FEELING_REPLIES = {
    "sad": "I'm sorry you're feeling low. That's a heavy feeling to carry. Has something happened recently, "
           "or has it been building up for a while?",
    "lonely": "Feeling lonely is really hard, and many students feel it, even when they don't show it. "
              "Is there anyone, even one person, you've felt a little close to lately?",
    "sleep": "Not sleeping makes everything feel heavier. Is it your mind racing at night, or something else "
             "keeping you awake? I can also give you a short wind-down exercise.",
    "exam": "Exams and results can put so much pressure on you, and one result is not your whole worth. "
            "Do you want to tell me what happened, or try something to calm down first?",
    "worry": "That sounds like a lot of worry to carry. What is the main thing on your mind right now?",
    "scared": "Feeling scared is exhausting. You can say it here, I'm listening. What is making you afraid?",
    "crying": "It's okay to cry. It often means you've been holding a lot inside. I'm here with you. "
              "Do you want to tell me what brought the tears?",
    "angry": "It's okay to feel angry. It usually means something mattered to you. What happened?",
    "tired": "You sound really worn out. Is it your body that's tired, or are you tired of everything going on?",
    "family": "Problems at home can hurt in a special way, because home should feel safe. "
              "What has been happening with your family?",
    "breakup": "I'm sorry, a breakup can really hurt. How are you holding up?",
    "homesick": "Missing home can hurt a lot, especially when everything here still feels new. "
                "What do you miss most? Sometimes a short call home helps more than we expect.",
}
# used instead of saying the exact same thing twice in a row
LISTENING_VARIANTS = [
    "I hear you. Take your time, there's no rush. What feels hardest right now?",
    "Thank you for sharing that with me. How long have you been feeling this way?",
    "That sounds really hard. I'm still here with you. Would talking it through help, or something small to try?",
    "I'm listening. Is there one thing that has been weighing on you most today?",
]

# "no / don't want" in English and Banglish, only used when the same task would be repeated
REFUSAL = re.compile(r"\b(no|nope|nah|not|don'?t|do not|won'?t|na|chai na|chaina|korbo na|lagbe na)\b")


def _safe_predict(text: str) -> str:
    """Member 1's classifier; any error or unknown label becomes 'unclear'."""
    try:
        need, _conf = predict_need(text)
    except Exception:
        log.exception("predict_need failed")
        return "unclear"
    return need if need in NEEDS else "unclear"


def _safe_retrieve(text: str, need: str) -> str:
    """Member 2's retrieval; any error or empty reply becomes a listening reply."""
    try:
        r = retrieve(text, need)
        reply = (r or {}).get("reply", "")
    except Exception:
        log.exception("retrieve failed")
        reply = ""
    return reply.strip() or LISTENING_FALLBACK


def _is_refusal(text: str) -> bool:
    return bool(REFUSAL.search(text.lower().replace("’", "'")))


def _other_task(query: str, exclude_ids: set):
    """Best-matching task from the bank that is not in exclude_ids (same tag scoring as pick_task)."""
    others = [k for k in TASKS if k.get("id") not in exclude_ids]
    if not others:
        return None
    tags = set(DialogueManager.detect_tags(query))
    return max(others, key=lambda k: (len(tags & set(k.get("tags", []))), -others.index(k)))


def handle_message(session_id: str, text: str) -> ChatResponse:
    """Reply to one message; never the exact same reply twice in a row (crisis replies are never changed)."""
    r = _handle(session_id, text)
    state = dm.state(session_id)
    if not r.risk and r.task is None and r.reply == state.get("last_reply"):
        i = state.get("variant_i", 0)
        for k in range(len(LISTENING_VARIANTS)):
            alt = LISTENING_VARIANTS[(i + k) % len(LISTENING_VARIANTS)]
            if alt != r.reply:
                state["variant_i"] = (i + k + 1) % len(LISTENING_VARIANTS)
                r.reply = alt
                break
    state["last_reply"] = r.reply
    return r


def _handle(session_id: str, text: str) -> ChatResponse:
    text = (text or "").strip()
    if not text:
        return ChatResponse(reply=EMPTY_REPLY, need="unclear")

    state = dm.state(session_id)
    state["turns"] += 1

    # 1. crisis check always first: if it fires, helplines and nothing else
    level = crisis_level(text)
    safety_q = state.pop("safety_check", False)          # did we just ask "are you having thoughts...?"
    if safety_q and level is None:
        ans = DialogueManager.safety_answer(text)
        if ans == "yes":
            level = "crisis"
        elif ans == "no":
            return ChatResponse(reply=CHECK_IN_NO_REPLY, need="vent")
    if level == "crisis":
        c = crisis_reply()
        return ChatResponse(reply=c["reply"], risk=True, need="unclear", services=c.get("services", []))
    if level == "check":
        if safety_q:                       # asked already and still worrying: give the help box
            c = crisis_reply()
            return ChatResponse(reply=c["reply"], risk=True, need="unclear", services=c.get("services", []))
        state["safety_check"] = True
        return ChatResponse(reply=CHECK_IN_REPLY, need="unclear")

    # 1a. a short "thanks" / "dhonnobad"
    if DialogueManager.is_thanks(text):
        state["awaiting_answer"] = False
        state.pop("pending_text", None)
        return ChatResponse(reply=THANKS_REPLY, need="vent")

    # 1b. "I don't want to talk" / "kotha bolte chai na" / "leave me alone": respect it, no questions
    if DialogueManager.wants_space(text):
        state["awaiting_answer"] = False
        state.pop("pending_text", None)
        return ChatResponse(reply=SPACE_REPLY, need="vent")

    # 2. is this the answer to our follow-up question?
    need = None
    context = ""                          # the message that made us ask the follow-up question
    if state["asked_follow_up"] and state.get("awaiting_answer"):
        need = DialogueManager.resolve_follow_up_answer(text) or DialogueManager.rule_need(text)
        state["awaiting_answer"] = False
        context = state.pop("pending_text", "")

    # 2b. "no / I don't want this / chai na" right after a task: no more tasks for now, just listen
    # (not when the same message asks for a task, e.g. "something else to do please")
    if (need is None and state.get("last_task_id") and DialogueManager.is_refusal(text)
            and DialogueManager.rule_need(text) != "task"):
        declined = state.setdefault("declined_tasks", [])
        if state["last_task_id"] not in declined:
            declined.append(state["last_task_id"])
        state["last_task_id"] = None
        return ChatResponse(reply=SKIP_TASK_REPLY, need="vent")

    # 3. otherwise: a clear English/Banglish request by rule, else the classifier
    if need is None:
        need = DialogueManager.rule_need(text) or _safe_predict(text)

    # 3b. the body is unwell ("ami oshushtho", "I have a fever"): rest + doctor, never a guess
    if DialogueManager.is_health(text) and need != "task":
        return ChatResponse(reply=HEALTH_REPLY, need="vent")

    # 3c. a clear Banglish feeling ("amar bhalo lage na"): a reply written for that feeling
    feeling = DialogueManager.banglish_feeling(f"{context} {text}")
    if feeling and need in ("unclear", "vent"):
        state["feeling_text"] = text      # remembered for the next message ("something to do" -> a task for it)
        return ChatResponse(reply=FEELING_REPLIES[feeling], need="vent")
    # the message right after a feeling reply keeps that feeling as context
    if not context:
        context = state.pop("feeling_text", "")
    else:
        state.pop("feeling_text", None)

    # 4. still unclear -> ask ONE short question (and remember what the student said)
    if dm.should_ask_follow_up(session_id, need):
        dm.mark_follow_up(session_id)
        state["awaiting_answer"] = True
        state["pending_text"] = text
        return ChatResponse(reply=FOLLOW_UP, need="unclear", follow_up=True)
    if need == "unclear":
        need = "vent"                     # default: listen

    # the short follow-up answer alone ("what should I do") matches nothing useful
    query = f"{context} {text}".strip() if context else text

    # 5. reply: a task from the vetted bank, or a counselor answer
    if need == "task":
        t = dm.pick_task(text, context=context)
        declined = state.setdefault("declined_tasks", [])
        avoid = set(declined) | {state.get("last_task_id")}
        if t and t.get("id") in avoid:
            if _is_refusal(text):         # "ami egula korte chai na" -> no task now, listen instead
                if t["id"] not in declined:
                    declined.append(t["id"])
                state["last_task_id"] = None
                return ChatResponse(reply=SKIP_TASK_REPLY, need="vent")
            t = _other_task(query, avoid)
        if t:
            state["last_task_id"] = t["id"]
            task = Task(id=t["id"], title=t["title"], steps=t["steps"], source=t.get("source", ""))
            reply = f"Let's try one small thing: {t['title'].lower()}. " + " ".join(f"{s}." for s in t["steps"])
            return ChatResponse(reply=reply, need="task", task=task, services=["campus counselor"])
        need = "advice"                   # no matching task -> fall back to a counselor answer

    # "I just want someone to listen" has no topic to search for: invite them to share instead
    if need == "vent" and DialogueManager.is_listen_request(query):
        return ChatResponse(reply=LISTEN_INVITE, need="vent")

    # "hmm", "ok", "yes": nothing to search for -> just listen (searching them found random answers)
    if DialogueManager.content_words(query) == 0:
        return ChatResponse(reply=LISTENING_FALLBACK, need=need)

    return ChatResponse(reply=_safe_retrieve(DialogueManager.topic_text(query), need), need=need)
