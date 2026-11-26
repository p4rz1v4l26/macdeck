"""Small helpers for running macOS commands."""

from __future__ import annotations

import subprocess
import sys

IS_MAC = sys.platform == "darwin"


def run(cmd: list[str], timeout: float = 6, input_text: str | None = None) -> str | None:
    """Run a command and return its output, or None if it failed or timed out."""
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=input_text)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def osa(script: str, timeout: float = 6) -> str | None:
    """Run AppleScript. None on failure (or when not on a Mac)."""
    return run(["osascript", "-e", script], timeout=timeout) if IS_MAC else None


def osa_full(script: str, timeout: float = 6) -> tuple[str | None, str]:
    """Run AppleScript and also return the error text, so callers can explain what to switch on."""
    if not IS_MAC:
        return None, "not running on macOS"
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "timed out"
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    return (r.stdout.strip() if r.returncode == 0 else None), r.stderr.strip()


def applescript_string(text: str) -> str:
    """Escape text for use inside a double-quoted AppleScript string."""
    return str(text).replace("\\", "\\\\").replace('"', '\\"')


def number(value, default: float = 0.0) -> float:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return default


def launched_from() -> str:
    """The app macOS will ask permissions for: whichever started MacDeck."""
    import os

    prog = os.environ.get("TERM_PROGRAM", "")
    return {"vscode": "Visual Studio Code", "Apple_Terminal": "Terminal", "iTerm.app": "iTerm"}.get(
        prog, "Terminal" if prog else "MacDeck"
    )
