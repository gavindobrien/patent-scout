import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient

import web.app as web_app
from web.app import app

client = TestClient(app)


async def _fake_run_interview(domain, ask, transcript=None):
    answer1 = await ask("What problem does it solve?")
    answer2 = await ask("What's different about it?")
    return f"domain={domain} transcript={transcript!r} answers=({answer1!r}, {answer2!r})"


def test_ws_interview_relays_questions_and_answers(monkeypatch):
    monkeypatch.setattr(web_app.agent, "run_interview", _fake_run_interview)

    with client.websocket_connect("/ws/interview") as websocket:
        websocket.send_json({"domain": "mechanical", "transcript": None})

        message = websocket.receive_json()
        assert message == {"type": "question", "text": "What problem does it solve?"}
        websocket.send_json({"text": "Keeps shoelaces tied."})

        message = websocket.receive_json()
        assert message == {"type": "question", "text": "What's different about it?"}
        websocket.send_json({"text": "Self-tightening ratchet."})

        message = websocket.receive_json()
        assert message["type"] == "summary"
        assert "domain=mechanical" in message["text"]
        assert "transcript=None" in message["text"]
        assert "Keeps shoelaces tied." in message["text"]
        assert "Self-tightening ratchet." in message["text"]


def test_ws_interview_passes_transcript_through(monkeypatch):
    monkeypatch.setattr(web_app.agent, "run_interview", _fake_run_interview)

    with client.websocket_connect("/ws/interview") as websocket:
        websocket.send_json({"domain": "software", "transcript": "We already discussed the basics."})
        websocket.receive_json()
        websocket.send_json({"text": "a"})
        websocket.receive_json()
        websocket.send_json({"text": "b"})
        summary = websocket.receive_json()

    assert "domain=software" in summary["text"]
    assert "We already discussed the basics." in summary["text"]
