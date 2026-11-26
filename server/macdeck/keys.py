"""Keys: what each kind does on the Mac, macros, and which keys have an on/off state to show."""

from __future__ import annotations

import shlex
import subprocess
import time

from .sources import media
from .util import IS_MAC

KINDS = ("app", "url", "keys", "shell", "macro", "builtin")

BUILTINS: dict[str, list[str] | None] = {
    "mute": ["osascript", "-e", "set volume output muted not (output muted of (get volume settings))"],
    "vol_up": ["osascript", "-e", "set volume output volume ((output volume of (get volume settings)) + 8)"],
    "vol_down": ["osascript", "-e", "set volume output volume ((output volume of (get volume settings)) - 8)"],
    "dark_mode": [
        "osascript",
        "-e",
        'tell application "System Events" to tell appearance preferences to set dark mode to not dark mode',
    ],
    "screenshot": ["sh", "-c", 'screencapture -x "$HOME/Desktop/Screenshot $(date +%Y-%m-%d\\ at\\ %H.%M.%S).png"'],
    "mission_control": ["open", "-a", "Mission Control"],
    "launchpad": ["open", "-a", "Launchpad"],
    "sleep_display": ["pmset", "displaysleepnow"],
    "play_pause": None,  # goes through the music sources so it controls whatever is playing
}

DEFAULTS = [
    {"label": "Safari", "type": "app", "value": "Safari", "color": "#0a84ff"},
    {"label": "VS Code", "type": "app", "value": "Visual Studio Code", "color": "#5e5ce6"},
    {"label": "Terminal", "type": "app", "value": "Terminal", "color": "#8e8e93"},
    {"label": "Claude", "type": "url", "value": "https://claude.ai", "color": "#ff9f0a"},
    {"label": "GitHub", "type": "url", "value": "https://github.com", "color": "#bf5af2"},
    {"label": "Mute", "type": "builtin", "value": "mute", "color": "#ff375f"},
    {"label": "Dark mode", "type": "builtin", "value": "dark_mode", "color": "#64d2ff"},
    {"label": "Screenshot", "type": "builtin", "value": "screenshot", "color": "#30d158"},
    {"label": "Mission Control", "type": "builtin", "value": "mission_control", "color": "#ffd60a"},
    {"label": "Sleep display", "type": "builtin", "value": "sleep_display", "color": "#ac8e68"},
]

_MODIFIERS = {
    "cmd": "command down",
    "command": "command down",
    "ctrl": "control down",
    "control": "control down",
    "alt": "option down",
    "opt": "option down",
    "option": "option down",
    "shift": "shift down",
}
_KEY_CODES = {
    "space": 49,
    "return": 36,
    "enter": 36,
    "tab": 48,
    "esc": 53,
    "escape": 53,
    "left": 123,
    "right": 124,
    "down": 125,
    "up": 126,
    "delete": 51,
}


def keystroke_script(combo: str) -> str:
    """'cmd+shift+4' -> AppleScript for System Events. Needs Accessibility permission."""
    parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
    using = [_MODIFIERS[p] for p in parts if p in _MODIFIERS]
    key = next((p for p in parts if p not in _MODIFIERS), "")
    tail = f" using {{{', '.join(using)}}}" if using else ""
    if key in _KEY_CODES:
        action = f"key code {_KEY_CODES[key]}{tail}"
    else:
        action = f'keystroke "{key.replace(chr(34), "")}"{tail}'
    return f'tell application "System Events" to {action}'


def command_for(kind: str, value: str) -> list[str] | None:
    if kind == "builtin":
        return BUILTINS.get(value)
    if kind == "app":
        return ["open", "-a", value]
    if kind == "url":
        return ["open", value]
    if kind == "shell":
        return ["/bin/zsh", "-lc", value]
    if kind == "keys":
        return ["osascript", "-e", keystroke_script(value)]
    return None


def parse_macro(text: str) -> list[tuple[str, str]]:
    """'app:Safari; wait:1; keys:cmd+l' -> [("app", "Safari"), ("wait", "1"), ("keys", "cmd+l")].
    Steps are separated by ';' or new lines; at most 20 steps run."""
    steps = []
    for raw in text.replace("\n", ";").split(";"):
        kind, sep, value = raw.strip().partition(":")
        kind = kind.strip().lower()
        if sep and (kind in KINDS or kind == "wait") and kind != "macro":
            steps.append((kind, value.strip()))
    return steps[:20]


def _run_step(kind: str, value: str, wait: bool = False) -> bool:
    if kind == "builtin" and value == "play_pause":
        return media.control("toggle")
    cmd = command_for(kind, value)
    if not cmd:
        return False
    if not IS_MAC:
        print("  (not on a Mac) would run:", shlex.join(cmd))
        return True
    try:
        if wait:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        else:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def press(key: dict) -> bool:
    kind, value = key.get("type"), (key.get("value") or "").strip()
    if kind != "macro":
        return _run_step(kind, value)
    ok = True
    for step_kind, step_value in parse_macro(value):
        if step_kind == "wait":
            try:
                time.sleep(min(10.0, float(step_value)))
            except ValueError:
                pass
            continue
        ok = _run_step(step_kind, step_value, wait=True) and ok
        time.sleep(0.15)
    return ok


def is_on(key: dict, mac: dict, playing: dict) -> bool | None:
    """True/False for keys with a state to show (mute, dark mode, play/pause, open apps), otherwise None."""
    kind, value = key.get("type"), key.get("value") or ""
    if kind == "builtin":
        return {"mute": mac.get("muted"), "dark_mode": mac.get("dark"), "play_pause": playing.get("playing")}.get(value)
    if kind == "app" and mac.get("running"):
        return value.lower() in mac["running"]
    return None
