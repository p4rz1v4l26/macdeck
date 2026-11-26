"""Made-up data for `macdeck demo`, screenshots and tests. Nothing here touches the Mac."""

from __future__ import annotations

import datetime as dt
import time


def media() -> dict:
    return {
        "available": True,
        "playing": True,
        "title": "Night Drive",
        "artist": "The Midnight Hours",
        "album": "Coastline",
        "duration": 214,
        "position": time.time() % 214,
        "artwork": None,
        "player": "Spotify",
        "volume": 55,
    }


async def claude() -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    return {
        "available": True,
        "session": {"percent": 62, "resets_at": (now + dt.timedelta(hours=2, minutes=14)).isoformat()},
        "week": {"percent": 31, "resets_at": (now + dt.timedelta(days=4, hours=6)).isoformat()},
    }


async def calendar(_cfg: dict) -> dict:
    now = dt.datetime.now().astimezone().replace(minute=0, second=0, microsecond=0)

    def at(title, hours, length, calendar, color, location=""):
        return {
            "title": title,
            "start": (now + dt.timedelta(hours=hours)).isoformat(),
            "end": (now + dt.timedelta(hours=hours + length)).isoformat(),
            "all_day": False,
            "calendar": calendar,
            "color": color,
            "location": location,
        }

    birthday = now.date() + dt.timedelta(days=2)
    return {
        "available": True,
        "notes": [],
        "events": [
            at("Design review", 1, 1, "Work", "#0a84ff", "Google Meet"),
            at("Lunch with Priya", 3, 1, "Home", "#30d158", "Cafe Zoe"),
            at("Sprint planning", 20, 1.5, "Work", "#0a84ff"),
            at("Gym", 26, 1, "Home", "#ff9f0a"),
            {
                "title": "Mum's birthday",
                "start": birthday.isoformat(),
                "end": (birthday + dt.timedelta(days=1)).isoformat(),
                "all_day": True,
                "calendar": "Home",
                "color": "#ff375f",
                "location": "",
            },
            at("Flight to Goa", 74, 2.5, "Trips", "#bf5af2", "BOM T2"),
        ],
    }


def mac() -> dict:
    return {"muted": False, "dark": True, "idle": 0, "front": "Safari", "running": ["safari", "terminal"]}


def batteries() -> list[dict]:
    return [
        {"name": "Mac", "kind": "laptop", "percent": 90, "charging": False},
        {"name": "Magic Keyboard", "kind": "keyboard", "percent": 74, "charging": None},
        {"name": "Magic Mouse", "kind": "mouse", "percent": 25, "charging": None},
        {"name": "AirPods Pro", "kind": "headphones", "percent": 62, "charging": None, "detail": "buds 62%, case 40%"},
    ]
