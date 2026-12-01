import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agent import build_arg_parser


def test_transcript_parses_alongside_interview():
    args = build_arg_parser().parse_args(["--interview", "--transcript", "notes.txt"])
    assert args.interview is True
    assert args.transcript == "notes.txt"


def test_interview_without_transcript_defaults_to_none():
    args = build_arg_parser().parse_args(["--interview"])
    assert args.transcript is None


def test_transcript_without_interview_is_accepted_by_parser():
    # The mutual requirement (--transcript needs --interview) is enforced in
    # main() via parser.error(), not by argparse's mutually exclusive group,
    # since --transcript is a modifier of --interview rather than its own
    # mode. The parser itself must still accept the combination so main()
    # can produce the clearer error message.
    args = build_arg_parser().parse_args(["--text", "a widget", "--transcript", "notes.txt"])
    assert args.transcript == "notes.txt"
    assert args.interview is False
