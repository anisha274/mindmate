import json
from pathlib import Path

from safety.dialogue import FOLLOW_UP, DialogueManager, TASKS


def test_follow_up_only_once():
    dm = DialogueManager()
    assert dm.should_ask_follow_up("s1", "unclear")
    dm.mark_follow_up("s1")
    assert not dm.should_ask_follow_up("s1", "unclear")


def test_no_follow_up_when_need_is_clear():
    assert not DialogueManager().should_ask_follow_up("s2", "task")


def test_follow_up_answers_resolve():
    r = DialogueManager.resolve_follow_up_answer
    assert r("something to do right now") == "task"
    assert r("Give me something to try") == "task"
    assert r("I want some advice") == "advice"
    assert r("what should I do?") == "advice"
    assert r("just listen to me") == "vent"
    assert r("I want to talk about it") == "vent"
    assert r("kotha bolte chai") == "vent"
    assert r("hmm") is None


def test_pick_task_matches_tags():
    dm = DialogueManager()
    assert "sleep" in dm.pick_task("I can't sleep at night")["tags"]
    assert "lonely" in dm.pick_task("I feel so lonely")["tags"]
    assert "angry" in dm.pick_task("I'm so angry at my roommate")["tags"]
    assert dm.pick_task("something to do right now")["id"] == "breathing_box"


def test_pick_task_uses_context():
    t = DialogueManager().pick_task("something to do right now", context="I feel so alone")
    assert "lonely" in t["tags"]


def test_task_bank_is_valid():
    assert len(TASKS) >= 20
    ids = [t["id"] for t in TASKS]
    assert len(ids) == len(set(ids))
    for t in TASKS:
        assert set(t) == {"id", "title", "steps", "tags", "source"}
        assert t["steps"] and t["tags"] and t["source"] and "TODO" not in t["source"]


def test_follow_up_text():
    assert "talk" in FOLLOW_UP and "try" in FOLLOW_UP


def test_referrals_have_no_todo():
    data = json.loads((Path(__file__).resolve().parents[1] / "referrals.json").read_text(encoding="utf-8"))
    assert data["crisis"] and data["non_crisis"]
    for r in data["crisis"] + data["non_crisis"]:
        assert "TODO" not in r["contact"]
