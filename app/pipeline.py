"""
Owner: Member 4. Glue code: calls every module in the agreed order.
Each module works with placeholders, so the app runs from day 1.
"""
from shared.contract import ChatResponse, Task
from safety.crisis import check_crisis, crisis_reply
from safety.dialogue import DialogueManager, FOLLOW_UP
from data.src.need_classifier import predict_need
from retrieval.src.retrieve import retrieve

dm = DialogueManager()


def handle_message(session_id: str, text: str) -> ChatResponse:
    # 1. crisis check always first
    if check_crisis(text):
        c = crisis_reply()
        return ChatResponse(reply=c["reply"], risk=True, need="unclear", services=c["services"])

    state = dm.state(session_id)
    state["turns"] += 1

    # 2. is this the answer to our follow-up question?
    need = None
    if state["asked_follow_up"] and state.get("awaiting_answer"):
        need = DialogueManager.resolve_follow_up_answer(text)
        state["awaiting_answer"] = False
    # 3. otherwise classify
    if need is None:
        need, _conf = predict_need(text)

    # 4. still unclear -> ask ONE short question
    if dm.should_ask_follow_up(session_id, need):
        dm.mark_follow_up(session_id)
        state["awaiting_answer"] = True
        return ChatResponse(reply=FOLLOW_UP, need="unclear", follow_up=True)
    if need == "unclear":
        need = "vent"                     # default: listen

    # 5. reply
    if need == "task":
        t = dm.pick_task(text)
        task = Task(id=t["id"], title=t["title"], steps=t["steps"], source=t.get("source", ""))
        reply = f"Let's try one small thing: {t['title'].lower()}. " + " ".join(f"{s}." for s in t["steps"])
        return ChatResponse(reply=reply, need="task", task=task, services=["campus counselor"])
    r = retrieve(text, need)
    return ChatResponse(reply=r["reply"], need=need)
