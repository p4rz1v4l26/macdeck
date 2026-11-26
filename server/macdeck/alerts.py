"""Alerts the panel shows as a banner: Claude usage, meetings, low battery, and your own scripts."""

from __future__ import annotations

import datetime as dt
import time

SESSION_SECONDS = 5 * 3600
LEVELS = ("info", "warn", "urgent")


def minutes(n: float) -> str:
    n = int(round(n))
    return f"{n} min" if n < 60 else f"{n // 60}h {n % 60:02d}m"


def _seconds_until(iso: str | None, now: float) -> float | None:
    try:
        return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp() - now
    except ValueError:
        return None


class Alerts:
    def __init__(self, keep: int = 20):
        self.items: list[dict] = []  # newest last
        self.keep = keep
        self._shown: set = set()  # each condition is announced once
        self._seq = int(time.time())

    def push(self, kind: str, title: str, body: str = "", level: str = "info", once=None) -> bool:
        if once is not None:
            if once in self._shown:
                return False
            self._shown.add(once)
        self._seq += 1
        self.items.append(
            {
                "id": self._seq,
                "kind": kind,
                "level": level if level in LEVELS else "info",
                "title": title,
                "body": body,
                "at": time.time(),
            }
        )
        del self.items[: -self.keep]
        return True

    def check(self, state: dict, settings: dict, now: float | None = None) -> None:
        now = time.time() if now is None else now
        self._claude(state.get("claude") or {}, settings.get("claude") or [], now)
        events = (state.get("calendar") or {}).get("events", [])
        self._meetings(events, float(settings.get("meeting_minutes") or 0), now)
        self._battery((state.get("system") or {}).get("battery"), int(settings.get("battery") or 0))
        self._devices(state.get("batteries") or [], int(settings.get("battery") or 0))

    def _claude(self, usage: dict, thresholds: list, now: float) -> None:
        if not usage.get("available"):
            return
        for name, label in (("session", "session"), ("week", "weekly")):
            window = usage.get(name)
            if not window:
                continue
            left = _seconds_until(window.get("resets_at"), now)
            resets = f"It resets in {minutes(left / 60)}." if left and left > 0 else ""
            for mark in sorted(thresholds, reverse=True):
                if window["percent"] >= mark:
                    self.push(
                        "claude",
                        f"Claude {label} limit: {window['percent']}% used",
                        resets,
                        "urgent" if mark >= 90 else "warn",
                        once=("claude", name, mark, window.get("resets_at")),
                    )
                    break
            if name == "session":
                self._pace(window, left)

    def _pace(self, window: dict, left: float | None) -> None:
        """Warn when the current rate would use up the session before it resets."""
        percent = window["percent"]
        if not left or not 0 < left < SESSION_SECONDS or not 40 <= percent < 100:
            return
        elapsed = SESSION_SECONDS - left
        if elapsed <= 900:
            return
        runs_out_in = elapsed * (100 - percent) / percent
        if runs_out_in < left - 600:
            self.push(
                "claude",
                "Claude: on pace to run out early",
                f"At this rate the session limit is reached in about {minutes(runs_out_in / 60)}, "
                f"{minutes((left - runs_out_in) / 60)} before it resets.",
                "warn",
                once=("pace", window.get("resets_at")),
            )

    def _meetings(self, events: list, lead_minutes: float, now: float) -> None:
        if not lead_minutes:
            return
        for ev in events:
            if ev.get("all_day"):
                continue
            try:
                start = dt.datetime.fromisoformat(ev["start"]).timestamp()
            except (KeyError, ValueError):
                continue
            if 0 <= start - now <= lead_minutes * 60:
                where = f" at {ev['location']}" if ev.get("location") else ""
                self.push(
                    "meeting",
                    ev["title"],
                    f"Starts in {minutes(max(1, (start - now) / 60))}{where}.",
                    "warn",
                    once=("meeting", ev["title"], ev["start"]),
                )

    def _battery(self, battery: dict | None, threshold: int) -> None:
        if not battery or not threshold:
            return
        if battery["charging"]:
            self._shown.discard(("battery",))  # warn again next time it runs low
        elif battery["percent"] <= threshold:
            self.push("battery", f"Mac battery at {battery['percent']}%", "Plug in soon.", "warn", once=("battery",))

    def _devices(self, devices: list, threshold: int) -> None:
        """Keyboards, mice, headphones: warn once per device each time it runs low."""
        if not threshold:
            return
        for device in devices:
            if device.get("kind") == "laptop" or device.get("percent") is None:
                continue
            key = ("device", device["name"])
            if device["percent"] > threshold:
                self._shown.discard(key)
            else:
                self.push("battery", f"{device['name']} at {device['percent']}%", "Charge it soon.", "warn", once=key)
