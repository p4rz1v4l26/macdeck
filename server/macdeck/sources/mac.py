"""Mute, dark mode, idle time and running apps: cheap enough to poll every few seconds.
Used for keys that show their state and for the panel's rest mode."""

from __future__ import annotations

import re

from ..util import IS_MAC, osa, run


def volume() -> tuple[int | None, bool | None]:
    """(output volume 0-100, muted) from one AppleScript call."""
    level = muted = None
    for part in (osa("get volume settings") or "").split(","):
        name, _, value = part.strip().partition(":")
        if name == "output volume" and value.isdigit():
            level = int(value)
        elif name == "output muted":
            muted = value.strip() == "true"
    return level, muted


def set_volume(level: int) -> bool:
    level = max(0, min(100, int(level)))
    return osa(f"set volume output volume {level}") is not None


def state() -> dict:
    if not IS_MAC:
        return {"muted": None, "dark": None, "idle": 0, "front": None, "running": []}
    _, muted = volume()
    dark = (run(["defaults", "read", "-g", "AppleInterfaceStyle"]) or "") == "Dark"

    idle = 0
    match = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', run(["ioreg", "-c", "IOHIDSystem", "-d", "4"]) or "")
    if match:
        idle = int(match.group(1)) // 1_000_000_000

    front = None
    info = run(["lsappinfo", "info", "-only", "name", run(["lsappinfo", "front"]) or ""]) or ""
    match = re.search(r'="(.+?)"', info)
    if match:
        front = match.group(1)

    listing = run(["lsappinfo", "list"]) or ""
    running = [name.lower() for name in re.findall(r'^\s*\d+\)\s+"(.+?)"', listing, re.M)]
    return {"muted": muted, "dark": dark, "idle": idle, "front": front, "running": running}
