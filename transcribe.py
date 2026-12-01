#!/usr/bin/env python3
"""
Local audio transcription for patent-scout interview transcripts
==================================================================

Transcribes a recorded invention interview to a plain text file using
faster-whisper, entirely on your own machine — the audio never leaves it.
Separate from agent.py: faster-whisper is NOT in requirements.txt, so
agent.py has no dependency on it and works whether or not this script's
dependency is installed.

Usage:
    python transcribe.py recording.m4a
    python transcribe.py recording.m4a --model medium
    python transcribe.py recording.m4a --output notes.txt

Writes a transcript text file (default: the recording's name with a .txt
extension) suitable as input to:
    python agent.py --interview --transcript notes.txt

Requires faster-whisper, kept optional:
    pip install faster-whisper
"""

import argparse
import sys
from pathlib import Path


def derive_output_path(audio_path: Path, output_arg: str | None) -> Path:
    return Path(output_arg) if output_arg else audio_path.with_suffix(".txt")


def transcribe(audio_path: Path, model_size: str) -> str:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print(
            "faster-whisper isn't installed. Install it with:\n"
            "    pip install faster-whisper\n"
            "(kept optional — most patent-scout usage doesn't need it)",
            file=sys.stderr,
        )
        raise SystemExit(1)

    model = WhisperModel(model_size)
    segments, _info = model.transcribe(str(audio_path))
    return "\n".join(segment.text.strip() for segment in segments)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transcribe a recorded invention interview to a text file using local Whisper."
    )
    parser.add_argument("audio", help="Path to the recording (e.g. recording.m4a)")
    parser.add_argument(
        "--output",
        metavar="PATH",
        help="Where to write the transcript text (default: the recording's name with a .txt extension)",
    )
    parser.add_argument(
        "--model",
        default="base",
        help="faster-whisper model size (tiny, base, small, medium, large-v3). Default: base.",
    )
    return parser


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()

    audio_path = Path(args.audio)
    if not audio_path.exists():
        parser.error(f"audio file not found: {audio_path}")

    output_path = derive_output_path(audio_path, args.output)

    print(f"Transcribing {audio_path} with faster-whisper (model={args.model})...")
    text = transcribe(audio_path, args.model)
    output_path.write_text(text, encoding="utf-8")
    print(f"Wrote transcript to {output_path}")


if __name__ == "__main__":
    main()
