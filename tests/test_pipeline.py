from app.pipeline import handle_message


def test_crisis_first():
    r = handle_message("t1", "I want to end my life")
    assert r.risk and "999" in r.reply


def test_use_case_cant_sleep():
    r1 = handle_message("t2", "I can't sleep and nothing feels good. Exams are next week.")
    assert r1.follow_up                       # need unclear -> one question
    r2 = handle_message("t2", "Something to do right now")
    assert r2.need == "task" and r2.task is not None
