"""Settings (config.json) and notes/to-dos (data.json), and the checks applied to anything the
settings page sends before it is saved."""

from __future__ import annotations

import json
import os
import secrets
import uuid
from pathlib import Path

from . import keys

DEFAULT_ALERTS = {"claude": [75, 90], "meeting_minutes": 5, "battery": 20, "sound": True}


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    os.chmod(tmp, 0o600)  # holds the pairing key
    tmp.replace(path)


def _int(value, low: int, high: int, default: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def clean_keys(items) -> list[dict]:
    out = []
    for k in (items if isinstance(items, list) else [])[:60]:
        if not isinstance(k, dict) or k.get("type") not in keys.KINDS:
            continue
        out.append(
            {
                "id": str(k.get("id") or uuid.uuid4().hex[:8])[:16],
                "icon": str(k.get("icon") or "")[:24],
                "label": str(k.get("label") or "Key")[:24],
                "type": k["type"],
                "value": str(k.get("value") or "")[:2000],
                "color": str(k.get("color") or "#0a84ff")[:9],
                "folder": str(k.get("folder") or "").strip()[:24],
            }
        )
    return out


def clean_calendar(c) -> dict:
    c = c if isinstance(c, dict) else {}
    links = []
    for link in (c.get("ics") if isinstance(c.get("ics"), list) else [])[:10]:
        if isinstance(link, dict) and str(link.get("url") or "").strip():
            links.append(
                {
                    "name": str(link.get("name") or "")[:40],
                    "url": str(link["url"]).strip()[:1000],
                    "color": link.get("color"),
                }
            )
    return {"apple": bool(c.get("apple", True)), "days": _int(c.get("days"), 1, 30, 7), "ics": links}


def clean_alerts(a) -> dict:
    a = a if isinstance(a, dict) else {}
    marks = a.get("claude")
    if isinstance(marks, str):
        marks = marks.split(",")
    numbers = (int(str(m).strip()) for m in (marks or []) if str(m).strip().isdigit())
    thresholds = sorted({n for n in numbers if 1 <= n <= 100})
    return {
        "claude": thresholds,
        "meeting_minutes": _int(a.get("meeting_minutes"), 0, 120, 5),
        "battery": _int(a.get("battery"), 0, 100, 20),
        "sound": bool(a.get("sound", True)),
    }


def clean_todos(t) -> dict:
    t = t if isinstance(t, dict) else {}
    return {
        "source": "reminders" if t.get("source") == "reminders" else "local",
        "list": str(t.get("list") or "").strip()[:60],
    }


class Store:
    def __init__(self, home: Path):
        self.config_path = home / "config.json"
        self.data_path = home / "data.json"
        self.config = self._load_config()
        self.data = _read(self.data_path)
        self.data.setdefault("note", "")
        self.data.setdefault("todos", [])

    def _load_config(self) -> dict:
        cfg = _read(self.config_path)
        cfg["key"] = cfg.get("key") or secrets.token_urlsafe(18)
        cfg["shortcuts"] = clean_keys(cfg["shortcuts"] if "shortcuts" in cfg else keys.DEFAULTS)
        if cfg.get("version", 1) < 2:
            for k in cfg["shortcuts"]:
                k["icon"] = ""  # early versions defaulted to emoji; use real app icons and glyphs instead
        cfg["version"] = 2
        cfg["calendar"] = clean_calendar(cfg.get("calendar"))
        cfg["alerts"] = clean_alerts(cfg.get("alerts", DEFAULT_ALERTS))
        cfg["todos"] = clean_todos(cfg.get("todos"))
        cfg["rest_minutes"] = _int(cfg.get("rest_minutes"), 0, 240, 10)
        _write(self.config_path, cfg)
        return cfg

    def save_config(self) -> None:
        _write(self.config_path, self.config)

    def save_data(self) -> None:
        _write(self.data_path, self.data)

    def update(self, body: dict) -> None:
        """Apply what the settings page sent. Unknown fields are ignored."""
        if "shortcuts" in body:
            self.config["shortcuts"] = clean_keys(body["shortcuts"])
        if "calendar" in body:
            self.config["calendar"] = clean_calendar(body["calendar"])
        if "alerts" in body:
            self.config["alerts"] = clean_alerts(body["alerts"])
        if "todos" in body:
            self.config["todos"] = clean_todos(body["todos"])
        if "rest_minutes" in body:
            self.config["rest_minutes"] = _int(body["rest_minutes"], 0, 240, 10)
        self.save_config()

    def key(self, key_id: str) -> dict | None:
        return next((k for k in self.config["shortcuts"] if k["id"] == key_id), None)
