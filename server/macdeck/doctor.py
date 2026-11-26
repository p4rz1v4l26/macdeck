"""`macdeck doctor`: checks each source on this Mac and says what to switch on.
Prints a report and saves it to doctor.txt in MacDeck's settings folder."""

from __future__ import annotations

import asyncio
import platform
import shutil
import threading
import time
from pathlib import Path

from . import __version__, ble
from .sources import batteries, browsers, calendars, claude, media
from .util import IS_MAC, launched_from, osa_full


class Report:
    def __init__(self):
        self.lines: list[str] = []

    def say(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)

    def item(self, ok: bool | None, label: str, detail: str = "") -> None:
        mark = {True: "ok  ", False: "FIX ", None: "--  "}[ok]
        self.say(f"  {mark} {label}" + (f": {detail}" if detail else ""))


def _with_limit(fn, seconds: float):
    box: dict = {}
    thread = threading.Thread(target=lambda: box.update(value=fn()), daemon=True)
    started = time.time()
    thread.start()
    thread.join(seconds)
    return box.get("value"), thread.is_alive(), time.time() - started


def run(home: Path) -> int:
    r = Report()
    r.say(f"MacDeck {__version__} doctor")
    r.say(
        f"  macOS {platform.mac_ver()[0] or 'n/a'}, Python {platform.python_version()}, "
        f"permissions belong to: {launched_from()}"
    )
    if not IS_MAC:
        r.say("  Not running on macOS, so there is nothing to check.")
        return 1

    r.say("\nMusic")
    r.item(
        bool(shutil.which("media-control")) or None,
        "media-control (optional, any app)",
        "installed" if shutil.which("media-control") else "not installed; brew install media-control",
    )
    for app in browsers.BROWSERS:
        if not browsers.is_running(app):
            continue
        tabs, err = osa_full(browsers.LIST_TABS % app, timeout=30)
        if tabs is None:
            r.item(False, app, browsers.explain(app, err) or err[:160])
            continue
        if not tabs:
            r.item(None, app, "open, no YouTube tab")
            continue
        window, tab = (int(x) for x in tabs.splitlines()[0].split(",")[:2])
        out, err = browsers.run_js(app, window, tab, browsers.READ_JS)
        found = browsers.parse(out) if out else None
        r.item(bool(found), app, f'reads "{found["title"]}"' if found else (browsers.explain(app, err) or err[:160]))
    playing = media.now_playing()
    r.item(bool(playing.get("title")) or None, "Now playing", playing.get("title") or playing.get("hint", ""))

    r.say("\nCalendar")
    try:
        from EventKit import EKEventStore

        status = EKEventStore.authorizationStatusForEntityType_(0)
        note = calendars._access_note(status)
        r.item(
            status == 3 or (None if status == 0 else False),
            "Calendar access",
            note or {0: "not asked yet; MacDeck asks on start", 3: "full access"}.get(status, str(status)),
        )
    except ImportError:
        r.item(None, "Calendar access", "EventKit helper not installed; using the slower Calendar app route")
    ask_calendar = 'tell application "Calendar" to get name of every calendar'
    names, stuck, took = _with_limit(lambda: osa_full(ask_calendar, 40), 45)
    if stuck or not names or names[0] is None:
        r.item(False, "Calendar app", "no answer; allow MacDeck to control Calendar when asked")
    else:
        r.item(True, "Calendar app", f"{names[0]} ({took:.1f}s)")

    r.say("\nBatteries")
    r.say("  (reading the Bluetooth battery service; allow MacDeck Bluetooth if macOS asks)")
    ble_result = ble.read(home, max_age=0)
    devices = batteries.levels(home)
    for device in devices:
        r.item(True, device["name"], f"{device['percent']}%")
    reporting = {d["name"] for d in devices}
    for name, kind in batteries.connected_names(batteries.bluetooth_report(max_age=0)):
        if name not in reporting:
            r.item(None, name, f"connected{f' ({kind})' if kind else ''}, but macOS reports no battery level for it")
    if ble.explain(ble_result.get("error")):
        r.item(False, "Bluetooth battery service", ble.explain(ble_result.get("error")))
    if not devices:
        r.item(None, "Devices", "none report a battery")

    r.say("\nClaude")
    usage = asyncio.run(claude.usage())
    if usage.get("available"):
        session = usage.get("session") or {}
        r.item(True, "Usage", f"session {session.get('percent', '?')}% used")
    else:
        r.item(False, "Usage", usage.get("hint", ""))

    path = home / "doctor.txt"
    path.write_text("\n".join(r.lines) + "\n")
    print(f"\nSaved to {path}")
    return 0
