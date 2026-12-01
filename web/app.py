"""
Local web UI for patent-scout — a thin FastAPI wrapper around agent.py.

This module adds no new interview/pipeline logic of its own: every route
below delegates to agent.py's functions (run_interview, build_pipeline_run,
stream_pipeline, apply_canonical_disclaimer, ...) so the browser-driven
flow and the CLI can never silently diverge.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import agent

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Patent Scout")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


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
