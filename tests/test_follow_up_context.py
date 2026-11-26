"""The short answer to the follow-up question must not replace what the student first said."""
import app.pipeline as pipeline
from app.pipeline import handle_message
from safety.dialogue import DialogueManager, TASKS


def _unclear(_text):
    return "unclear", 0.0                 # force the follow-up question, whatever the need model says


def test_advice_search_uses_the_first_message(monkeypatch):
    seen = []
    monkeypatch.setattr(pipeline, "predict_need", _unclear)
    monkeypatch.setattr(pipeline, "retrieve",
                        lambda text, need="advice": seen.append((text, need)) or {"reply": "ok", "score": 1.0, "source_id": "x"})
    first = handle_message("ctx1", "I failed my exam and my parents are disappointed")
    assert first.follow_up
    r = handle_message("ctx1", "what should I do")
    assert r.need == "advice"
    query, need = seen[-1]
    assert "failed my exam" in query and "what should I do" in query and need == "advice"


def test_task_pick_uses_the_first_message(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_need", _unclear)
    handle_message("ctx2", "I feel so lonely in my hostel")
    r = handle_message("ctx2", "something to do right now")
    assert r.need == "task" and r.task is not None
    tags = set(DialogueManager.detect_tags("I feel so lonely in my hostel"))      # {"lonely"}
    picked = next(t for t in TASKS if t["id"] == r.task.id)
    assert tags & set(picked.get("tags", [])), (tags, picked["id"])            # a task for loneliness


def test_context_is_used_only_once(monkeypatch):
    seen = []
    monkeypatch.setattr(pipeline, "predict_need", lambda t: ("advice", 0.9) if "tips" in t else ("unclear", 0.0))
    monkeypatch.setattr(pipeline, "retrieve",
                        lambda text, need="advice": seen.append(text) or {"reply": "ok", "score": 1.0, "source_id": "x"})
    handle_message("ctx3", "I miss my family so much")
    handle_message("ctx3", "just listen")
    handle_message("ctx3", "any tips for sleeping better")
    assert "miss my family" in seen[0]
    assert "miss my family" not in seen[1]   # later messages are searched on their own
