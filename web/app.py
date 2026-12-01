"""
Local web UI for patent-scout — a thin FastAPI wrapper around agent.py.

This module adds no new interview/pipeline logic of its own: every route
below delegates to agent.py's functions (run_interview, build_pipeline_run,
stream_pipeline, apply_canonical_disclaimer, ...) so the browser-driven
flow and the CLI can never silently diverge.
"""

import json
import secrets
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse

import agent

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Patent Scout")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# run_id -> {"invention_text", "domain", "output_path"}. One entry per
# pipeline run started but not yet streamed; consumed (popped) the moment
# its SSE stream opens. In-memory only — matches the CLI's own one-user,
# one-session-at-a-time scope.
_pipeline_runs: dict[str, dict] = {}


def extra_notes_for(domain: str) -> list[str]:
    """Surface the domain-specific interview focus areas that live inline
    in build_interviewer_prompt (extra_software_question/hybrid_note) so
    the web picker's checklist doesn't silently omit them."""
    notes = []
    if domain in ("software", "hybrid"):
        notes.append(
            "Also asked: what specifically makes the software/AI part "
            "technical, not just a generic application of it."
        )
    if domain == "hybrid":
        notes.append(
            "Also asked: which side, mechanical or software, the inventor "
            "believes carries the actual novelty."
        )
    return notes


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/domains")
async def domains() -> list[dict]:
    return [
        {
            "value": domain,
            "label": agent.DOMAIN_LABELS[domain],
            "checklist": agent.INTERVIEW_CHECKLIST,
            "extra_notes": extra_notes_for(domain),
        }
        for domain in agent.VALID_DOMAINS
    ]


@app.websocket("/ws/interview")
async def ws_interview(websocket: WebSocket) -> None:
    """One interview, one WebSocket connection, one ClaudeSDKClient session
    — agent.run_interview's `ask` callback just relays each question/answer
    over the socket, so the SDK session stays alive for the whole
    conversation exactly like the CLI's terminal_ask does."""
    await websocket.accept()
    try:
        start = await websocket.receive_json()
        domain = start["domain"]
        transcript = start.get("transcript") or None

        async def ask(question: str) -> str:
            await websocket.send_json({"type": "question", "text": question})
            answer = await websocket.receive_json()
            return answer["text"]

        summary = await agent.run_interview(domain, ask, transcript=transcript)
        await websocket.send_json({"type": "summary", "text": summary})
    except WebSocketDisconnect:
        pass


@app.post("/api/pipeline/start")
async def start_pipeline(payload: dict) -> dict:
    invention_text = payload["invention_text"]
    domain = payload["domain"]

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    output_path = agent.REPORTS_DIR / f"{timestamp}-{agent.slugify(invention_text[:40])}.md"

    run_id = secrets.token_urlsafe(8)
    _pipeline_runs[run_id] = {
        "invention_text": invention_text,
        "domain": domain,
        "output_path": output_path,
    }
    return {"run_id": run_id, "output_path": str(output_path)}


@app.get("/api/pipeline/stream/{run_id}")
async def stream_pipeline_run(run_id: str) -> EventSourceResponse:
    """Run the same pipeline the CLI's run_pipeline runs — via
    build_pipeline_run + stream_pipeline, finished off with the same
    apply_canonical_disclaimer step — and forward each progress event over
    SSE. No verdict badge: the final `done` event just carries the plain
    memo text and its save path."""
    run = _pipeline_runs.pop(run_id, None)

    async def event_generator():
        if run is None:
            yield {"event": "error", "data": json.dumps({"text": "Unknown or already-started run_id."})}
            return

        prompt, options = agent.build_pipeline_run(run["invention_text"], run["output_path"], run["domain"])
        async for event in agent.stream_pipeline(prompt, options):
            yield {"event": event["type"], "data": json.dumps(event)}

        output_path = run["output_path"]
        if output_path.exists():
            agent.apply_canonical_disclaimer(output_path, run["domain"])
            yield {
                "event": "done",
                "data": json.dumps(
                    {"memo": output_path.read_text(encoding="utf-8"), "path": str(output_path)}
                ),
            }
        else:
            yield {"event": "error", "data": json.dumps({"text": "Expected output file was not found."})}

    return EventSourceResponse(event_generator())
