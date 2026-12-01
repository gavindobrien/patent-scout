import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from claude_agent_sdk import AssistantMessage, TextBlock, ToolUseBlock

import agent
from agent import DOMAIN_LABELS, INTERVIEW_CHECKLIST, VALID_DOMAINS, build_pipeline_run, stream_pipeline


def test_domain_labels_cover_every_valid_domain():
    assert set(DOMAIN_LABELS.keys()) == set(VALID_DOMAINS)


def test_interview_checklist_is_a_nonempty_list_of_strings():
    assert len(INTERVIEW_CHECKLIST) > 0
    assert all(isinstance(item, str) and item for item in INTERVIEW_CHECKLIST)


def test_build_pipeline_run_returns_prompt_and_options_with_domain_agents():
    prompt, options = build_pipeline_run("A tensioning hinge.", Path("out.md"), "software")
    assert "A tensioning hinge." in prompt
    assert "section-101-screen" in options.agents
    assert "technical-parser" in options.agents


def test_build_pipeline_run_mechanical_has_no_section_101_screen():
    _, options = build_pipeline_run("A tensioning hinge.", Path("out.md"), "mechanical")
    assert "section-101-screen" not in options.agents


class _FakeResultMessage:
    result = "done"


async def _fake_query(prompt, options):
    yield AssistantMessage(
        content=[ToolUseBlock(id="1", name="Agent", input={"subagent_type": "technical-parser"})],
        model="sonnet",
    )
    yield AssistantMessage(
        content=[TextBlock(text="  Looking at the elements now.  ")],
        model="sonnet",
    )
    yield _FakeResultMessage()


def test_stream_pipeline_yields_structured_events(monkeypatch):
    monkeypatch.setattr(agent, "query", _fake_query)

    async def collect():
        return [event async for event in stream_pipeline("prompt", options=None)]

    events = asyncio.run(collect())

    assert events == [
        {"type": "subagent", "name": "technical-parser"},
        {"type": "narration", "text": "Looking at the elements now."},
        {"type": "finishing"},
    ]
