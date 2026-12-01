import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from agent import build_interviewer_prompt, extract_summary, SUMMARY_END, SUMMARY_START, VALID_DOMAINS


def test_extract_summary_both_markers_present():
    text = f"some preamble\n{SUMMARY_START}\nA ratcheting hinge that locks at 15 degrees.\n{SUMMARY_END}\ntrailing"
    assert extract_summary(text) == "A ratcheting hinge that locks at 15 degrees."


def test_extract_summary_end_marker_missing():
    text = f"some preamble\n{SUMMARY_START}\nA ratcheting hinge that locks at 15 degrees.\n"
    assert extract_summary(text) == "A ratcheting hinge that locks at 15 degrees."


def test_extract_summary_no_markers():
    text = "What problem does your invention solve?"
    assert extract_summary(text) is None


# SHA-256 of build_interviewer_prompt(domain) (no transcript_mode arg, i.e.
# the default/normal-interview prompt) captured before transcript mode was
# added. Transcript mode must be opt-in via transcript_mode=True — this
# locks the default prompt byte-for-byte so a future edit that accidentally
# changes default-mode wording (not just transcript-mode wording) fails
# loudly here instead of silently changing what every non-transcript
# interview sees.
DEFAULT_PROMPT_SHA256 = {
    "mechanical": "a30f94710ab6bb19e6a94ada490a0887376fb5a38a5157fd0b151894bf778b18",
    "software": "9a5c2450b51036c2877a76349ba0fff6daa721af658b2cda8084a1ffee5c960a",
    "hybrid": "f152823a907a9100c4d3914eae391b08e3ab973b1337a806b83b011d0b675e02",
    "electrical": "61a90aaffc0c5041232dea92b9428b42ac0f4a4b4c603d15f837ccf8dd00c5ba",
    "business-method": "eef92f52cd32a124c0896c1a07a48554cce02cfde51c0c80f8bac3db4c5b569a",
    "chemical-process": "6dc25d3b4a0860f7d7b9b62b59eb85b6353ca4057c118b87274ba7ae1ae1c03a",
    "pharma": "6fd3b268b174f41e9cbc7bc4b8392272ea017a4323eed00c82a00c3b4cf71ef5",
}


@pytest.mark.parametrize("domain", VALID_DOMAINS)
def test_default_interviewer_prompt_is_byte_identical(domain):
    prompt = build_interviewer_prompt(domain)
    digest = hashlib.sha256(prompt.encode()).hexdigest()
    assert digest == DEFAULT_PROMPT_SHA256[domain], (
        "build_interviewer_prompt's default (transcript_mode=False) output "
        f"changed for domain={domain!r}. If this change was intentional, "
        "update DEFAULT_PROMPT_SHA256 above deliberately — don't let it "
        "drift silently."
    )


@pytest.mark.parametrize("domain", VALID_DOMAINS)
def test_transcript_mode_only_adds_instructions_does_not_change_default(domain):
    default_prompt = build_interviewer_prompt(domain)
    transcript_prompt = build_interviewer_prompt(domain, transcript_mode=True)
    assert "TRANSCRIPT MODE" not in default_prompt
    assert "TRANSCRIPT MODE" in transcript_prompt
    assert "suggested by interviewer, adopted by inventor" in transcript_prompt
    # Transcript mode is additive, not a rewrite: content on either side of
    # the inserted block is unchanged.
    assert default_prompt.splitlines()[0] == transcript_prompt.splitlines()[0]
    assert default_prompt.split("The inventor may type", 1)[1] == transcript_prompt.split(
        "The inventor may type", 1
    )[1]
