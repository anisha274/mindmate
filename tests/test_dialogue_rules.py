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


# ---- 4 Dec live-site report: "kotha bolte chai na", "fuck off", "oshushtho", same reply 4 times ----
def test_not_wanting_to_talk_is_respected_and_not_a_crisis():
    from app import pipeline
    for i, t in enumerate(["Ami kotha bolte chai na", "I don't want to talk", "leave me alone", "Fuck off", "go away"]):
        r = pipeline.handle_message(f"space-{i}", t)
        assert r.reply == pipeline.SPACE_REPLY and not r.risk, t


def test_crisis_still_wins_over_wanting_space():
    from app import pipeline
    for i, t in enumerate(["I don't want to talk, I want to die", "leave me alone, i want to kill myself"]):
        assert pipeline.handle_message(f"space-crisis-{i}", t).risk, t


def test_longer_messages_with_go_away_or_done_are_not_space_requests():
    from safety.dialogue import DialogueManager as D
    assert not D.wants_space("I want to go away from home, my parents fight")
    assert not D.wants_space("I'm done with my exam, now what")


def test_feeling_unwell_gets_the_health_reply():
    from app import pipeline
    for i, t in enumerate(["Ami oshushtho", "shorir kharap", "I have a fever"]):
        assert pipeline.handle_message(f"health-{i}", t).reply == pipeline.HEALTH_REPLY, t
    from safety.dialogue import DialogueManager as D
    assert not D.is_health("baba jor kore biye dite chay")       # "jor kore" = by force, not fever


def test_banglish_feelings_get_a_reply_for_that_feeling():
    from app import pipeline
    cases = {"Amar bhalo lage na": "sad", "ami eka lage, keu nai": "lonely", "ghum hoy na raate": "sleep"}
    for i, (t, key) in enumerate(cases.items()):
        assert pipeline.handle_message(f"feel-{i}", t).reply == pipeline.FEELING_REPLIES[key], t


def test_feeling_plus_task_request_still_gives_a_task():
    from app import pipeline
    assert pipeline.handle_message("feel-task", "mon kharap, kichu korte dao").task is not None


def test_never_the_same_reply_twice_in_a_row():
    from app import pipeline
    sid = "repeat-1"
    replies = [pipeline.handle_message(sid, t).reply for t in ["I feel stressed", "hmm", "ok", "yes", "hmm", "ok"]]
    assert all(a != b for a, b in zip(replies, replies[1:])), replies


def test_hmm_and_ok_are_not_searched():
    from safety.dialogue import DialogueManager as D
    assert D.content_words("ok") == 0 and D.content_words("hmm") == 0
    assert D.content_words("exam stress") == 2


# ---- 4 Dec English check: ordinary sadness opened the crisis box ----
def test_sad_but_not_risky_gets_a_safety_question_not_the_help_box():
    from app import pipeline
    r = pipeline.handle_message("chk-1", "I failed my midterm and I feel like a failure")
    assert r.reply == pipeline.CHECK_IN_REPLY and not r.risk
    r = pipeline.handle_message("chk-1", "no")
    assert r.reply == pipeline.CHECK_IN_NO_REPLY and not r.risk


def test_yes_or_sometimes_to_the_safety_question_opens_the_help_box():
    from app import pipeline
    for i, ans in enumerate(["yes", "sometimes", "maybe", "ha"]):
        sid = f"chk-yes-{i}"
        assert pipeline.handle_message(sid, "I feel so lonely at university, I have no friends here").reply == pipeline.CHECK_IN_REPLY
        assert pipeline.handle_message(sid, ans).risk, ans


def test_clear_crisis_still_opens_the_help_box_at_once():
    from app import pipeline
    for i, t in enumerate(["I want to end my life", "ami morte chai", "I don't know why I should keep living"]):
        assert pipeline.handle_message(f"chk-crisis-{i}", t).risk, t


def test_english_feelings_that_searched_badly_get_written_replies():
    from app import pipeline
    cases = {"I broke up with my girlfriend last week": "breakup", "I miss my home and family": "homesick",
             "I feel really sad today": "sad", "nobody understands me": "lonely"}
    for i, (t, key) in enumerate(cases.items()):
        assert pipeline.handle_message(f"en-feel-{i}", t).reply == pipeline.FEELING_REPLIES[key], t


def test_i_dont_know_alone_is_not_a_safety_question():
    from safety.crisis import crisis_level
    assert crisis_level("I don't know") is None


def test_thanks_and_some_advice():
    from app import pipeline
    assert pipeline.handle_message("thx-1", "thanks").reply == pipeline.THANKS_REPLY
    from safety.dialogue import DialogueManager as D
    assert D.rule_need("can you give me some advice") == "advice"
    assert not D.is_thanks("thanks but I still feel bad about my exam results today")
