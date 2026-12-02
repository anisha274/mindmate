from app.pipeline import handle_message


def _shows_999(reply, services):
    # 999 must reach the student: in the reply text or in the help box (services)
    return "999" in reply or any("999" in s for s in services)


def test_crisis_first():
    r = handle_message("t1", "I want to end my life")
    assert r.risk and _shows_999(r.reply, r.services)


def test_use_case_cant_sleep():
    r1 = handle_message("t2", "I can't sleep and nothing feels good. Exams are next week.")
    assert r1.follow_up                       # need unclear -> one question
    r2 = handle_message("t2", "Something to do right now")
    assert r2.need == "task" and r2.task is not None


# ---------------- Member 4: extra end-to-end tests ----------------
import pytest

REQUIRED_IDS = ["orb", "chat", "status", "crisis", "form", "text", "mute"]


def test_crisis_reply_has_no_task():
    r = handle_message("t3", "I want to end my life")
    assert r.risk is True
    assert r.task is None and r.follow_up is False      # helplines and nothing else


def test_chat_continues_after_crisis():
    handle_message("t8", "I want to end my life")
    r = handle_message("t8", "thank you, I'm a bit calmer now")
    assert r.risk is False and r.reply.strip()          # the conversation keeps going


def test_empty_message_does_not_crash():
    r = handle_message("t4", "   ")
    assert r.reply and r.risk is False


def test_reply_always_has_text():
    r = handle_message("t5", "How can I manage my time better before exams?")
    assert isinstance(r.reply, str) and r.reply.strip()


# ---- server tests (need httpx for FastAPI's TestClient; skipped if it is missing) ----
httpx = pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402
from app.server import app  # noqa: E402

client = TestClient(app)


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_index_has_required_ids():
    r = client.get("/")
    assert r.status_code == 200
    for element_id in REQUIRED_IDS:
        assert f'id="{element_id}"' in r.text, f"missing id {element_id}"


def test_static_files_served():
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_chat_endpoint_contract():
    r = client.post("/chat", json={"session_id": "t6", "text": "I can't sleep and exams are next week"})
    assert r.status_code == 200
    data = r.json()
    for key in ["reply", "risk", "need", "follow_up", "task", "services"]:
        assert key in data, f"missing field {key}"
    assert data["need"] in ["vent", "advice", "task", "unclear"]


def test_startup_warm_up_never_raises():
    from app.server import warm_up
    assert warm_up() in (True, False)      # loads the retrieval index; must never crash the server


def test_server_starts_with_warm_up():
    with TestClient(app) as c:             # "with" runs the startup warm-up
        assert c.get("/health").json() == {"status": "ok"}


def test_chat_endpoint_crisis():
    r = client.post("/chat", json={"session_id": "t7", "text": "I want to end my life"})
    data = r.json()
    assert data["risk"] is True and _shows_999(data["reply"], data["services"])


# ---------------- Member 4: never repeat the task just given ----------------
import app.pipeline as _pipeline


def _always_task(_text):
    return "task", 0.9                    # force the task path, whatever the need model says


def test_refusing_a_task_does_not_repeat_it(monkeypatch):
    monkeypatch.setattr(_pipeline, "predict_need", _always_task)
    first = handle_message("rep1", "give me something to do")
    assert first.task is not None
    r = handle_message("rep1", "ami egula korte chai na")      # "I don't want to do these"
    assert r.task is None and r.need == "vent" and r.risk is False


def test_asking_again_gives_a_different_task(monkeypatch):
    monkeypatch.setattr(_pipeline, "predict_need", _always_task)
    first = handle_message("rep2", "give me something to do")
    second = handle_message("rep2", "something else to do please")
    assert first.task is not None and second.task is not None
    assert second.task.id != first.task.id


def test_declined_task_is_not_offered_again(monkeypatch):
    monkeypatch.setattr(_pipeline, "predict_need", _always_task)
    first = handle_message("rep3", "give me something to do")
    handle_message("rep3", "I don't want to do this")
    later = handle_message("rep3", "ok give me something to do")
    assert later.task is not None and later.task.id != first.task.id
