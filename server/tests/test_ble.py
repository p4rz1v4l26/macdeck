import plistlib

from macdeck import ble
from macdeck.sources import batteries


def test_helper_app_declares_bluetooth_and_hides_from_dock():
    info = plistlib.loads(ble.info_plist())
    assert info["NSBluetoothAlwaysUsageDescription"]
    assert info["LSUIElement"] is True
    assert info["CFBundleExecutable"] == ble.EXECUTABLE


def test_swift_helper_reads_the_standard_battery_service():
    assert 'CBUUID(string: "180F")' in ble.SWIFT_SOURCE
    assert 'CBUUID(string: "2A19")' in ble.SWIFT_SOURCE
    assert "retrieveConnectedPeripherals" in ble.SWIFT_SOURCE


def test_explain():
    assert "Privacy & Security" in ble.explain("unauthorized")
    assert "xcode-select" in ble.explain("build: xcrun: error: invalid active developer path")
    assert ble.explain(None) is None


def test_service_levels_fill_in_devices_macos_has_no_level_for(monkeypatch, tmp_path):
    monkeypatch.setattr(batteries, "IS_MAC", True)
    monkeypatch.setattr(batteries, "run", lambda *a, **k: "")
    monkeypatch.setattr(batteries.psutil, "sensors_battery", lambda: None)
    monkeypatch.setattr(batteries, "_minor_types", lambda: {"Gravastar M2": "Mouse", "AULA-F75 5.0 KB": "Keyboard"})
    monkeypatch.setattr(
        ble,
        "read",
        lambda home: {
            "devices": [{"name": "Gravastar M2", "percent": 63}, {"name": "AULA-F75 5.0 KB", "percent": 88}],
            "error": None,
        },
    )
    found = {d["name"]: (d["kind"], d["percent"]) for d in batteries.levels(tmp_path)}
    assert found == {"Gravastar M2": ("mouse", 63), "AULA-F75 5.0 KB": ("keyboard", 88)}


def test_device_names_are_trimmed(monkeypatch, tmp_path):
    monkeypatch.setattr(batteries, "IS_MAC", True)
    monkeypatch.setattr(batteries, "run", lambda *a, **k: "")
    monkeypatch.setattr(batteries.psutil, "sensors_battery", lambda: None)
    monkeypatch.setattr(batteries, "_minor_types", lambda: {"AULA-F75 5.0 KB": "Keyboard"})
    monkeypatch.setattr(ble, "read", lambda home: {"devices": [{"name": "AULA-F75 5.0 KB ", "percent": 71}]})
    assert batteries.levels(tmp_path) == [
        {"name": "AULA-F75 5.0 KB", "kind": "keyboard", "percent": 71, "charging": None}
    ]
