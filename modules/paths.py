"""Separate runtime state from read-only packaged resources."""
from pathlib import Path
import os
import sys

ASSETS = Path(__file__).resolve().parents[1]


def state_root():
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).resolve().parent
        # One-file builds extract assets into a transient _MEI directory.
        # Persist user state in a per-user writable directory, never there.
        if ASSETS != exe / "_internal":
            local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
            root = local / "PC Dashboard"
            root.mkdir(parents=True, exist_ok=True)
            return root
        # Keep the source project's state for the existing local onedir build.
        project = exe.parent.parent
        if (project / "main.py").is_file() and (project / "config.json").is_file():
            return project
        return exe
    return ASSETS
