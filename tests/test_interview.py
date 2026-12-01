import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agent import extract_summary, SUMMARY_END, SUMMARY_START


def test_extract_summary_both_markers_present():
    text = f"some preamble\n{SUMMARY_START}\nA ratcheting hinge that locks at 15 degrees.\n{SUMMARY_END}\ntrailing"
    assert extract_summary(text) == "A ratcheting hinge that locks at 15 degrees."


def test_extract_summary_end_marker_missing():
    text = f"some preamble\n{SUMMARY_START}\nA ratcheting hinge that locks at 15 degrees.\n"
    assert extract_summary(text) == "A ratcheting hinge that locks at 15 degrees."


def test_extract_summary_no_markers():
    text = "What problem does your invention solve?"
    assert extract_summary(text) is None
