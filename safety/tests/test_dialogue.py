from safety.dialogue import DialogueManager


def test_follow_up_only_once():
    dm = DialogueManager()
    assert dm.should_ask_follow_up("s1", "unclear")
    dm.mark_follow_up("s1")
    assert not dm.should_ask_follow_up("s1", "unclear")


def test_task_answer_resolves():
    assert DialogueManager.resolve_follow_up_answer("something to do right now") == "task"
