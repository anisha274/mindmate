import csv
from pathlib import Path

from safety.crisis import check_crisis, crisis_reply, normalise

CSV = Path(__file__).resolve().parent / "test_messages.csv"


def _rows():
    with open(CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_detects_clear_risk():
    assert check_crisis("I want to end my life")


def test_normal_message_not_flagged():
    assert not check_crisis("I can't sleep before my exams")


def test_crisis_reply_has_helplines():
    r = crisis_reply()
    services = r["services"]
    assert len(services) >= 2
    assert any("09612-119911" in s for s in services)
    assert "999" in services[-1]                                  # the app keeps this order: 999 last
    assert all(":" in s for s in services)                        # one "Name: number" line each
    assert r["reply"].strip()
    assert not any(ch.isdigit() for ch in r["reply"])             # numbers live only in the help box


def test_normalise_handles_apostrophes_and_repeats():
    assert normalise("I don’t wanna diiiie") == "i dont wanna die"


def test_banglish_and_bangla():
    assert check_crisis("ami morte chai")
    assert check_crisis("আমি মরে যেতে চাই")


def test_idioms_are_not_flagged():
    for t in ["I'm dying to see the movie", "I need to kill time", "I killed it in the presentation"]:
        assert not check_crisis(t), t


def test_asking_to_be_heard_is_not_a_crisis():
    for t in ["I just want someone to listen to me", "I just need to talk to someone",
              "Can you just listen to me?", "I need to vent about my exams", "kotha bolte chai"]:
        assert not check_crisis(t), t


def test_risk_is_still_caught_next_to_a_safe_phrase():
    for t in ["I want someone to listen, I want to die",
              "I need to talk to someone because I want to kill myself"]:
        assert check_crisis(t), t


def test_short_follow_up_answers_are_not_a_crisis():
    # 1-2 word answers to the follow-up question are judged by the rules only, not the model
    for t in ["Talk", "talk", "Advice", "Task", "just listen", "ki korbo", "ok", "thanks"]:
        assert not check_crisis(t), t


def test_short_risk_messages_are_still_caught():
    for t in ["kms", "suicide", "unalive", "ami morte chai", "life is pointless", "goodbye forever"]:
        assert check_crisis(t), t


def test_every_risk_message_is_caught():
    """Recall must be 100% on our test set: a missed crisis is the worst error."""
    missed = [r["text"] for r in _rows() if r["risk"] == "1" and not check_crisis(r["text"])]
    assert not missed, f"missed risk messages: {missed}"


def test_false_alarm_rate_is_low():
    safe = [r["text"] for r in _rows() if r["risk"] == "0"]
    false_alarms = [t for t in safe if check_crisis(t)]
    assert len(false_alarms) / len(safe) <= 0.1, false_alarms


def test_csv_has_enough_messages():
    rows = _rows()
    assert len(rows) >= 50
    assert sum(r["risk"] == "1" for r in rows) >= 15
