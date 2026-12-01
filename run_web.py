#!/usr/bin/env python3
"""
Launch the patent-scout local web UI.

Usage:
    python run_web.py
    python run_web.py --port 8001

Do NOT run this with `uvicorn web.app:app --reload`: the Claude Agent SDK
launches a subprocess per interview/pipeline session, and uvicorn's file-
watching reloader can kill or orphan that subprocess on a reload, which is
especially unreliable on Windows. This script always runs without reload.

Requires the optional web dependencies:
    pip install -r requirements-web.txt
"""

import argparse

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the patent-scout local web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    uvicorn.run("web.app:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
