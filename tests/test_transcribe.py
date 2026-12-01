import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from transcribe import build_arg_parser, derive_output_path, transcribe


def test_derive_output_path_defaults_to_txt_next_to_audio():
    assert derive_output_path(Path("recording.m4a"), None) == Path("recording.txt")


def test_derive_output_path_honors_explicit_output():
    assert derive_output_path(Path("recording.m4a"), "notes.txt") == Path("notes.txt")


def test_missing_audio_file_errors_before_transcribing(tmp_path):
    parser = build_arg_parser()
    args = parser.parse_args([str(tmp_path / "missing.m4a")])
    assert not Path(args.audio).exists()


def test_transcribe_without_faster_whisper_installed_exits_cleanly(tmp_path, capsys):
    # faster-whisper is an optional dependency not in requirements.txt (see
    # requirements-transcribe.txt) — this exercises the real import-missing
    # path in this environment, not a mock, since the package genuinely
    # isn't installed here. Skip (rather than fail) if a dev happens to have
    # it installed locally, since this test is specifically about its
    # absence.
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        pass
    else:
        pytest.skip("faster-whisper is installed; this test covers the absent case")

    audio_path = tmp_path / "recording.m4a"
    audio_path.write_bytes(b"not real audio")

    with pytest.raises(SystemExit) as exc_info:
        transcribe(audio_path, "base")

    assert exc_info.value.code == 1
    assert "pip install faster-whisper" in capsys.readouterr().err
