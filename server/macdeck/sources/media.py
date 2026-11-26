"""What's playing on the Mac, and play/pause/next/previous.

Sources, in order: the optional `media-control` tool (any app, `brew install media-control`),
Spotify and Music through AppleScript, then YouTube Music / YouTube in a browser.
"""

from __future__ import annotations

import json
import shutil

from ..util import IS_MAC, number, osa, run
from . import browsers
from .mac import volume

_SPOTIFY = """
if application "Spotify" is running then
  tell application "Spotify"
    if player state is stopped then return ""
    set t to current track
    return (name of t) & "\\t" & (artist of t) & "\\t" & (album of t) & "\\t" & ((duration of t) / 1000) & "\\t" & (player position) & "\\t" & (player state as string) & "\\t" & (artwork url of t)
  end tell
end if
return ""
"""

_MUSIC = """
if application "Music" is running then
  tell application "Music"
    if player state is stopped then return ""
    set t to current track
    return (name of t) & "\\t" & (artist of t) & "\\t" & (album of t) & "\\t" & (duration of t) & "\\t" & (player position) & "\\t" & (player state as string) & "\\t"
  end tell
end if
return ""
"""

_ACTIONS = ("toggle", "next", "prev")
_last_player: str | None = None
_last_tab: tuple[str, int, int] | None = None


def _from_media_control(level) -> dict | None:
    if not shutil.which("media-control"):
        return None
    raw = run(["media-control", "get"], timeout=4)
    try:
        d = json.loads(raw) if raw else None
    except ValueError:
        return None
    if not d or not d.get("title"):
        return None
    art = None
    if d.get("artworkData"):
        art = f"data:{d.get('artworkMimeType') or 'image/jpeg'};base64,{d['artworkData']}"
    return {
        "available": True,
        "playing": bool(d.get("playing")),
        "title": d["title"],
        "artist": d.get("artist") or "",
        "album": d.get("album") or "",
        "duration": number(d.get("duration")),
        "position": number(d.get("elapsedTime")),
        "artwork": art,
        "player": "media-control",
        "volume": level,
    }


def _from_apple_script(name: str, script: str, level) -> dict | None:
    parts = (osa(script) or "").split("\t")
    if len(parts) < 6:
        return None
    art = parts[6] if len(parts) > 6 and parts[6].startswith("http") else None
    return {
        "available": True,
        "playing": parts[5] == "playing",
        "title": parts[0],
        "artist": parts[1],
        "album": parts[2],
        "duration": number(parts[3]),
        "position": number(parts[4]),
        "artwork": art,
        "player": name,
        "volume": level,
    }


def pick(items: list[dict], last_player: str | None) -> dict | None:
    """Something actually playing wins; otherwise stay with whatever was last in control."""
    playing = [i for i in items if i["playing"]]
    pool = playing or [i for i in items if i["player"] == last_player] or items
    return pool[0] if pool else None


def now_playing() -> dict:
    global _last_player, _last_tab
    if not IS_MAC:
        return {"available": False, "hint": "Music shows up when MacDeck runs on your Mac."}
    level, _ = volume()

    found = _from_media_control(level)
    if found:
        _last_player = "media-control"
        return found

    items = [
        i for i in (_from_apple_script("Spotify", _SPOTIFY, level), _from_apple_script("Music", _MUSIC, level)) if i
    ]
    for item in browsers.now_playing():
        item["volume"] = level
        items.append(item)

    best = pick(items, _last_player)
    if best:
        best = dict(best)
        tab = best.pop("_tab", None)
        _last_player = best["player"]
        _last_tab = tab or _last_tab
        return best
    return {
        "available": True,
        "playing": False,
        "title": None,
        "volume": level,
        "hint": browsers.hint or "Nothing is playing. Start something in Spotify, Music or YouTube Music.",
    }


def control(action: str) -> bool:
    if action not in _ACTIONS or not IS_MAC:
        return False
    if _last_player == "media-control" and shutil.which("media-control"):
        command = {"toggle": "toggle-play-pause", "next": "next-track", "prev": "previous-track"}[action]
        return run(["media-control", command]) is not None
    if _last_player and " in " in _last_player and _last_tab:
        return browsers.control(_last_tab, action)
    app = _last_player if _last_player in ("Spotify", "Music") else None
    if not app:
        app = next((a for a in ("Spotify", "Music") if osa(f'application "{a}" is running') == "true"), None)
    if not app:
        return False
    verb = {"toggle": "playpause", "next": "next track", "prev": "previous track"}[action]
    return osa(f'tell application "{app}" to {verb}') is not None
