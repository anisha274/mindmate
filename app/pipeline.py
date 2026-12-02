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
from safety.crisis import check_crisis, crisis_reply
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
    text = (text or "").strip()
    if not text:
        return ChatResponse(reply=EMPTY_REPLY, need="unclear")

    # 1. crisis check always first: if it fires, helplines and nothing else
    if check_crisis(text):
        c = crisis_reply()
        return ChatResponse(reply=c["reply"], risk=True, need="unclear", services=c.get("services", []))

    state = dm.state(session_id)
    state["turns"] += 1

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

    return ChatResponse(reply=_safe_retrieve(DialogueManager.topic_text(query), need), need=need)
