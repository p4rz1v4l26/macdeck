"""Battery levels of the Mac and its Bluetooth devices: keyboard, mouse, trackpad, headphones.

Keyboards, mice and trackpads report through the IORegistry (`ioreg`), which is fast.
AirPods and other headphones only show up in `system_profiler`, which takes a second or two,
so that part is read at most once a minute.
"""

from __future__ import annotations

import json
import re
import time

import psutil

from ..util import IS_MAC, run

_profiler_cache: tuple[float, str] = (0.0, "")


def kind_of(name: str, minor_type: str = "") -> str:
    text = f"{name} {minor_type}".lower()
    for kind, words in (
        ("keyboard", ("keyboard",)),
        ("trackpad", ("trackpad",)),
        ("mouse", ("mouse",)),
        ("headphones", ("airpods", "beats", "headphone", "headset", "buds", "earphone")),
        ("gamepad", ("controller", "gamepad")),
    ):
        if any(w in text for w in words):
            return kind
    return "device"


def _percent(value) -> int | None:
    match = re.search(r"\d+", str(value or ""))
    return max(0, min(100, int(match.group()))) if match else None


def parse_ioreg(text: str) -> list[dict]:
    """`ioreg -r -k BatteryPercent -l` output -> devices with a name and a percent."""
    devices = []
    for block in text.split("+-o ")[1:]:
        percent = re.search(r'"(?:BatteryPercent|BatteryLevel)"\s*=\s*(\d+)', block)
        name = re.search(r'"(?:Product|DeviceName)"\s*=\s*"([^"]+)"', block)
        if not percent or not name:
            continue
        devices.append(
            {
                "name": name.group(1).strip(),
                "kind": kind_of(name.group(1)),
                "percent": min(100, int(percent.group(1))),
                "charging": None,
            }
        )
    return devices


def _connected(text: str) -> list[tuple[str, dict]]:
    """(name, properties) for every connected Bluetooth device in `system_profiler -json` output."""
    try:
        sections = json.loads(text).get("SPBluetoothDataType", [])
    except (ValueError, AttributeError):
        return []
    found = []
    for section in sections if isinstance(sections, list) else []:
        for entry in section.get("device_connected", []) or []:
            if isinstance(entry, dict):
                found += [(name.strip(), info) for name, info in entry.items() if isinstance(info, dict)]
    return found


def _level(levels: dict, word: str) -> int | None:
    return next((v for k, v in levels.items() if word in k.lower()), None)


def parse_profiler(text: str) -> list[dict]:
    """Connected Bluetooth devices that report a battery, whatever the maker.

    Apple devices use device_batteryLevelMain, or Left/Right/Case for earbuds; other makers'
    devices that publish the standard Bluetooth battery service appear under similar
    battery-level keys, so any key containing "battery" with a percentage is read.
    """
    devices = []
    for name, info in _connected(text):
        levels = {k: _percent(v) for k, v in info.items() if "battery" in k.lower() and _percent(v) is not None}
        if not levels:
            continue
        left, right, case = (_level(levels, word) for word in ("left", "right", "case"))
        buds = [p for p in (left, right) if p is not None]
        main = _level(levels, "main")
        if main is None and buds:
            main = min(buds)
        if main is None:
            others = [v for k, v in levels.items() if "case" not in k.lower()]
            main = min(others) if others else case
        detail = []
        if buds:
            detail.append(f"buds {min(buds)}%")
        if case is not None:
            detail.append(f"case {case}%")
        devices.append(
            {
                "name": name,
                "kind": kind_of(name, info.get("device_minorType", "")),
                "percent": main,
                "charging": None,
                "detail": ", ".join(detail),
            }
        )
    return devices


def connected_names(text: str) -> list[tuple[str, str]]:
    """(name, type) of every connected Bluetooth device, battery or not. Used by `macdeck doctor`."""
    return [(name, str(info.get("device_minorType") or "")) for name, info in _connected(text)]


def bluetooth_report(max_age: float = 60) -> str:
    """macOS's Bluetooth report as JSON text. Slow to produce, so it's kept for a minute."""
    global _profiler_cache
    checked, text = _profiler_cache
    if time.time() - checked > max_age:
        text = run(["system_profiler", "SPBluetoothDataType", "-json"], timeout=15) or ""
        _profiler_cache = (time.time(), text)
    return text


def _profiler_devices() -> list[dict]:
    return parse_profiler(bluetooth_report())


def _minor_types() -> dict[str, str]:
    return dict(connected_names(bluetooth_report()))


def levels(home=None) -> list[dict]:
    devices = []
    try:
        mac = psutil.sensors_battery()
    except (OSError, NotImplementedError):
        mac = None
    if mac:
        devices.append(
            {"name": "Mac", "kind": "laptop", "percent": round(mac.percent), "charging": bool(mac.power_plugged)}
        )
    if not IS_MAC:
        return devices

    seen = set()
    registry = (run(["ioreg", "-r", "-k", "BatteryPercent", "-l"]) or "") + (
        run(["ioreg", "-r", "-k", "BatteryLevel", "-l"]) or ""
    )
    for device in parse_ioreg(registry) + _profiler_devices():
        if device["name"] not in seen:
            seen.add(device["name"])
            devices.append(device)

    # devices macOS shows no level for may still publish one over the Bluetooth battery service
    if home is not None:
        from .. import ble

        types = _minor_types()
        for found in ble.read(home).get("devices", []):
            name = str(found["name"]).strip()
            if name not in seen:
                seen.add(name)
                devices.append(
                    {
                        "name": name,
                        "kind": kind_of(name, types.get(name, "")),
                        "percent": found["percent"],
                        "charging": None,
                    }
                )
    return devices
