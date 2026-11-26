import json

from macdeck.alerts import Alerts
from macdeck.sources import batteries

IOREG = """+-o AppleDeviceManagementHIDEventService  <class AppleDeviceManagementHIDEventService>
    {
      "Product" = "Magic Keyboard with Touch ID"
      "BatteryPercent" = 74
    }
+-o AppleDeviceManagementHIDEventService  <class AppleDeviceManagementHIDEventService>
    {
      "Product" = "Magic Mouse"
      "BatteryPercent" = 25
    }
+-o SomethingElse  <class IOService>
    {
      "Product" = "No battery here"
    }
"""

PROFILER = json.dumps(
    {
        "SPBluetoothDataType": [
            {
                "device_connected": [
                    {
                        "AirPods Pro": {
                            "device_batteryLevelLeft": "80%",
                            "device_batteryLevelRight": "76%",
                            "device_batteryLevelCase": "40%",
                            "device_minorType": "Headphones",
                        }
                    },
                    {"Magic Trackpad": {"device_batteryLevelMain": "55%", "device_minorType": "Trackpad"}},
                    {"Speaker": {"device_minorType": "Speaker"}},
                ]
            }
        ]
    }
)


def test_parse_ioreg():
    assert batteries.parse_ioreg(IOREG) == [
        {"name": "Magic Keyboard with Touch ID", "kind": "keyboard", "percent": 74, "charging": None},
        {"name": "Magic Mouse", "kind": "mouse", "percent": 25, "charging": None},
    ]


def test_parse_profiler():
    pods, pad = batteries.parse_profiler(PROFILER)
    assert pods["kind"] == "headphones" and pods["percent"] == 76 and pods["detail"] == "buds 76%, case 40%"
    assert pad["kind"] == "trackpad" and pad["percent"] == 55
    assert batteries.parse_profiler("not json") == []


def test_kind_of():
    assert batteries.kind_of("Beats Studio Buds") == "headphones"
    assert batteries.kind_of("Xbox Wireless Controller") == "gamepad"
    assert batteries.kind_of("Pencil") == "device"


def test_low_device_alert_once_until_charged():
    a = Alerts()
    low = {"batteries": [{"name": "Magic Mouse", "kind": "mouse", "percent": 15}]}
    a.check(low, {"battery": 20})
    a.check(low, {"battery": 20})
    a.check({"batteries": [{"name": "Magic Mouse", "kind": "mouse", "percent": 80}]}, {"battery": 20})
    a.check(low, {"battery": 20})
    assert [x["title"] for x in a.items] == ["Magic Mouse at 15%", "Magic Mouse at 15%"]


def test_mac_itself_is_left_to_the_mac_battery_rule():
    a = Alerts()
    a.check({"batteries": [{"name": "Mac", "kind": "laptop", "percent": 5}]}, {"battery": 20})
    assert a.items == []


def test_other_makers_devices_are_read():
    report = json.dumps(
        {
            "SPBluetoothDataType": [
                {
                    "device_connected": [
                        {"MX Master 3S": {"device_batteryLevel": "68%", "device_minorType": "Mouse"}},
                        {"Keychron K2": {"device_batteryPercent": "41 %", "device_minorType": "Keyboard"}},
                        {"Galaxy Buds2": {"device_batteryLevelLeft": "90%", "device_batteryLevelRight": "88%"}},
                        {"JBL Flip": {"device_minorType": "Speaker", "device_batteryStatus": "Unknown"}},
                    ]
                }
            ]
        }
    )
    found = {d["name"]: (d["kind"], d["percent"]) for d in batteries.parse_profiler(report)}
    assert found == {"MX Master 3S": ("mouse", 68), "Keychron K2": ("keyboard", 41), "Galaxy Buds2": ("headphones", 88)}
    assert ("JBL Flip", "Speaker") in batteries.connected_names(report)


def test_ioreg_other_key_names():
    text = '+-o Device  <class X>\n  {\n    "DeviceName" = "Logitech Pebble"\n    "BatteryLevel" = 57\n  }\n'
    assert batteries.parse_ioreg(text) == [
        {"name": "Logitech Pebble", "kind": "device", "percent": 57, "charging": None}
    ]
