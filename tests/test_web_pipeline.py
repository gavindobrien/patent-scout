import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient

import agent
import web.app as web_app
from web.app import app

client = TestClient(app)


def _fake_build_pipeline_run(invention_text, output_path, domain):
    return f"prompt for {invention_text}", {"domain": domain}


async def _fake_stream_pipeline(prompt, options):
    yield {"type": "subagent", "name": "technical-parser"}
    yield {"type": "narration", "text": "Looking at the elements."}
    yield {"type": "finishing"}


def _write_fake_memo(output_path, domain):
    output_path.write_text("# Memo\n\nSome analysis.\n", encoding="utf-8")


def test_pipeline_start_returns_run_id_and_output_path(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "REPORTS_DIR", tmp_path)

    response = client.post(
        "/api/pipeline/start",
        json={"invention_text": "A tensioning hinge that locks at 15 degrees.", "domain": "mechanical"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "run_id" in payload
    assert payload["output_path"].endswith(".md")
    assert str(tmp_path) in payload["output_path"]


def test_pipeline_stream_unknown_run_id_yields_error_event():
    response = client.get("/api/pipeline/stream/does-not-exist")
    assert response.status_code == 200
    assert "event: error" in response.text
    assert "Unknown or already-started run_id" in response.text


def test_pipeline_stream_forwards_events_and_ends_with_memo(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(web_app.agent, "build_pipeline_run", _fake_build_pipeline_run)
    monkeypatch.setattr(web_app.agent, "stream_pipeline", _fake_stream_pipeline)

    def fake_apply_canonical_disclaimer(output_path, domain):
        text = output_path.read_text(encoding="utf-8")
        output_path.write_text(text + "\n## Disclaimer\nTest disclaimer.\n", encoding="utf-8")

    monkeypatch.setattr(web_app.agent, "apply_canonical_disclaimer", fake_apply_canonical_disclaimer)

    start_response = client.post(
        "/api/pipeline/start",
        json={"invention_text": "A tensioning hinge.", "domain": "mechanical"},
    )
    run_id = start_response.json()["run_id"]
    output_path = Path(start_response.json()["output_path"])

    # The real pipeline (stream_pipeline) is mocked out entirely, so nothing
    # actually writes the memo file — simulate the main agent's Write tool
    # call so apply_canonical_disclaimer has something to operate on.
    _write_fake_memo(output_path, "mechanical")

    stream_response = client.get(f"/api/pipeline/stream/{run_id}")
    body = stream_response.text

    assert "event: subagent" in body
    assert "technical-parser" in body
    assert "event: narration" in body
    assert "Looking at the elements." in body
    assert "event: finishing" in body
    assert "event: done" in body
    assert "Test disclaimer." in body


def test_pipeline_stream_missing_output_file_yields_error(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(web_app.agent, "build_pipeline_run", _fake_build_pipeline_run)
    monkeypatch.setattr(web_app.agent, "stream_pipeline", _fake_stream_pipeline)

    start_response = client.post(
        "/api/pipeline/start",
        json={"invention_text": "A tensioning hinge.", "domain": "mechanical"},
    )
    run_id = start_response.json()["run_id"]

    stream_response = client.get(f"/api/pipeline/stream/{run_id}")
    assert "event: error" in stream_response.text
    assert "Expected output file was not found" in stream_response.text


def test_pipeline_stream_consumes_run_id_once(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(web_app.agent, "build_pipeline_run", _fake_build_pipeline_run)
    monkeypatch.setattr(web_app.agent, "stream_pipeline", _fake_stream_pipeline)

    start_response = client.post(
        "/api/pipeline/start",
        json={"invention_text": "A tensioning hinge.", "domain": "mechanical"},
    )
    run_id = start_response.json()["run_id"]

    client.get(f"/api/pipeline/stream/{run_id}")
    second_response = client.get(f"/api/pipeline/stream/{run_id}")
    assert "Unknown or already-started run_id" in second_response.text
