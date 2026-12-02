"""Banglish requests and "no / chai na" after a task (cases reported from the live site)."""
import app.pipeline as pipeline
from app.pipeline import handle_message
from safety.dialogue import DialogueManager

DM = DialogueManager


def _always(need):
    return lambda _text: (need, 0.99)


def _retrieve_stub(seen):
    return lambda text, need="advice": seen.append((text, need)) or {"reply": "ok", "score": 1.0, "source_id": "x"}


def test_rule_need_banglish_and_english():
    assert DM.rule_need("ami kotha bolte chai") == "vent"
    assert DM.rule_need("shudhu shuno") == "vent"
    assert DM.rule_need("just listen to me") == "vent"
    assert DM.rule_need("poramorsho dao") == "advice"
    assert DM.rule_need("ekhon ki korbo bolo") == "advice"
    assert DM.rule_need("amake kichu korte dao") == "task"
    assert DM.rule_need("give me something to do") == "task"
    assert DM.rule_need("something else to do please") == "task"
    assert DM.rule_need("onno kichu dao") == "task"
    assert DM.rule_need("I can't sleep before exams") is None      # plain feelings still go to the model


def test_refusal_detection():
    for t in ["ami egula korte chai na", "I dont want to do these", "I don't want this", "no", "nah",
              "no thanks", "lagbe na"]:
        assert DM.is_refusal(t), t
    for t in ["I have no friends at university", "I can't sleep", "give me something to do",
              "something else to do please"]:
        assert not DM.is_refusal(t), t


def test_no_after_a_task_switches_to_listening(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_need", _always("task"))     # even a wrong "task" guess
    for i, refusal in enumerate(["ami egula korte chai na", "I dont want to do these", "no"]):
        sid = f"ref{i}"
        assert handle_message(sid, "give me something to do right now").need == "task"
        r = handle_message(sid, refusal)
        assert r.need == "vent" and r.task is None, refusal


def test_banglish_vent_and_advice_beat_a_wrong_classifier(monkeypatch):
    seen = []
    monkeypatch.setattr(pipeline, "predict_need", _always("task"))
    monkeypatch.setattr(pipeline, "retrieve", _retrieve_stub(seen))
    r = handle_message("bv1", "ami kotha bolte chai")
    assert r.need == "vent" and r.task is None
    r = handle_message("bv2", "poramorsho dao")
    assert r.need == "advice" and r.task is None
    assert [n for _, n in seen] == ["vent", "advice"]


def test_task_after_refusal_is_never_the_declined_one(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_need", _always("unclear"))
    first = handle_message("td1", "give me something to do right now")
    handle_message("td1", "chai na")
    again = handle_message("td1", "kichu korte dao")
    assert again.need == "task" and again.task.id != first.task.id


def test_something_else_after_a_task_gives_a_different_task(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_need", _always("unclear"))
    first = handle_message("se1", "give me something to do right now")
    second = handle_message("se1", "something else to do please")
    assert second.need == "task" and second.task.id != first.task.id


def test_crisis_still_first():
    assert handle_message("cr1", "ami ar parchi na, morte ichche kore").risk
    assert handle_message("cr2", "I don't want to live anymore").risk
