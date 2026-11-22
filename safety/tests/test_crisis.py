from safety.crisis import check_crisis, crisis_reply


def test_detects_clear_risk():
    assert check_crisis("I want to end my life")


def test_normal_message_not_flagged():
    assert not check_crisis("I can't sleep before my exams")


def test_crisis_reply_has_helpline():
    assert "999" in crisis_reply()["reply"]
