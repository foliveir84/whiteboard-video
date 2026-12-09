"""Unified cross-platform CLI runner for whiteboard-video tools.

Usage:
  python scripts/run.py <narrate|align|render|qa|capture|media|icons> <args...>

Automatically re-executes inside ~/.cache/whiteboard-video/venv (or fallback
~/.cache/video-explainer/venv) when invoked with system Python lacking numpy.
"""

import os
import runpy
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
COMMANDS = {
    "narrate": "narrate.py",
    "align": "align_captions.py",
    "render": "render.py",
    "qa": "qa.py",
    "capture": "capture.py",
    "media": "media.py",
    "icons": "icons.py",
    "build": "build.py",
}


def find_venv_python() -> str | None:
    rel = Path("Scripts/python.exe") if os.name == "nt" else Path("bin/python")
    for cache_name in ("whiteboard-video", "video-explainer"):
        cand = Path.home() / ".cache" / cache_name / "venv" / rel
        if cand.is_file():
            return str(cand)
    return None


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("Usage: python run.py <narrate|align|render|qa|capture|media|icons> [args...]")
        sys.exit(0)

    cmd = sys.argv[1].lower()
    if cmd not in COMMANDS:
        sys.exit(f"error: unknown command '{cmd}'. Choose from: {', '.join(COMMANDS)}")

    try:
        import numpy  # noqa: F401
    except ImportError:
        venv_py = find_venv_python()
        if venv_py and os.path.abspath(venv_py) != os.path.abspath(sys.executable):
            raise SystemExit(subprocess.call([venv_py, __file__, *sys.argv[1:]]))
        sys.exit(
            "error: numpy not found. Run scripts/setup.ps1 (Windows) or scripts/setup.sh (macOS/Linux) first."
        )

    sys.path.insert(0, str(SCRIPTS_DIR))
    target = str(SCRIPTS_DIR / COMMANDS[cmd])
    sys.argv = [target, *sys.argv[2:]]
    runpy.run_path(target, run_name="__main__")


if __name__ == "__main__":
    main()
