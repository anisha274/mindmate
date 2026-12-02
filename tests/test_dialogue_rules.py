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
    assert r.reply == pipeline.LISTEN_INVITE      # only asks to be heard: invite, no counselor search
    r = handle_message("bv2", "poramorsho dao")
    assert r.need == "advice" and r.task is None
    assert [n for _, n in seen] == ["advice"]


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


def test_listen_request_only_is_detected():
    from safety.dialogue import DialogueManager as D
    for t in ["I just want someone to listen", "can we talk?", "I need to vent", "shudhu amar kotha shuno",
              "ami kotha bolte chai", "Talk talk about it", "শুধু শোনো"]:
        assert D.is_listen_request(t), t
    for t in ["I want to talk about my exam results", "nobody listens to me at home",
              "my parents never hear me", "I failed my exam"]:
        assert not D.is_listen_request(t), t


def test_listen_request_gets_an_invitation_not_a_random_answer():
    from app import pipeline
    r = pipeline.handle_message("listen-1", "I just want someone to listen")
    assert r.reply == pipeline.LISTEN_INVITE and r.need == "vent" and not r.risk


def test_search_text_drops_the_talk_request_words():
    from safety.dialogue import DialogueManager as D
    assert D.topic_text("I want to talk about my exam results") == "I to about my exam results"
    assert D.topic_text("talk") == "talk"          # nothing left -> unchanged
