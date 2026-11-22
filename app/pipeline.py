"""
Owner: Member 4. Glue code: calls every module in the agreed order.
Order (do not change):
    1. crisis  ->  2. follow-up answer  ->  3. predict_need  ->  4. follow-up question  ->  5. task or retrieve
Each module works with placeholders, so the app runs from day 1.
If a teammate's module throws an error (e.g. a model file is missing), the app falls back
to a listening reply instead of crashing. The crisis check is NEVER skipped.
"""
import logging

from shared.contract import ChatResponse, Task, NEEDS
from safety.crisis import check_crisis, crisis_reply
from safety.dialogue import DialogueManager, FOLLOW_UP
from data.src.need_classifier import predict_need
from retrieval.src.retrieve import retrieve

log = logging.getLogger("mindmate.pipeline")
dm = DialogueManager()

EMPTY_REPLY = "I'm here whenever you're ready. How are you feeling today?"
LISTENING_FALLBACK = ("Thank you for telling me. I'm here and I'm listening. "
                      "Would you like to tell me a little more about what has been happening?")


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
    if state["asked_follow_up"] and state.get("awaiting_answer"):
        need = DialogueManager.resolve_follow_up_answer(text)
        state["awaiting_answer"] = False

    # 3. otherwise classify
    if need is None:
        need = _safe_predict(text)

    # 4. still unclear -> ask ONE short question
    if dm.should_ask_follow_up(session_id, need):
        dm.mark_follow_up(session_id)
        state["awaiting_answer"] = True
        return ChatResponse(reply=FOLLOW_UP, need="unclear", follow_up=True)
    if need == "unclear":
        need = "vent"                     # default: listen

    # 5. reply: a task from the vetted bank, or a counselor answer
    if need == "task":
        t = dm.pick_task(text)
        if t:
            task = Task(id=t["id"], title=t["title"], steps=t["steps"], source=t.get("source", ""))
            reply = f"Let's try one small thing: {t['title'].lower()}. " + " ".join(f"{s}." for s in t["steps"])
            return ChatResponse(reply=reply, need="task", task=task, services=["campus counselor"])
        need = "advice"                   # no matching task -> fall back to a counselor answer

    return ChatResponse(reply=_safe_retrieve(text, need), need=need)
