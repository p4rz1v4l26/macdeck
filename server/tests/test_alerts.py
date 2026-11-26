import datetime as dt

from macdeck.alerts import Alerts

NOW = 1_800_000_000.0


def iso(seconds_from_now):
    return dt.datetime.fromtimestamp(NOW + seconds_from_now, dt.timezone.utc).isoformat()


def usage(percent, resets_in):
    return {"claude": {"available": True, "session": {"percent": percent, "resets_at": iso(resets_in)}}}


SETTINGS = {"claude": [75, 90], "meeting_minutes": 5, "battery": 20}


def test_threshold_alert_fires_once():
    a = Alerts()
    a.check(usage(80, 3600), SETTINGS, NOW)
    a.check(usage(80, 3600), SETTINGS, NOW)
    titles = [x["title"] for x in a.items]
    assert titles.count("Claude session limit: 80% used") == 1
    assert a.items[0]["level"] == "warn"


def test_highest_threshold_is_urgent():
    a = Alerts()
    a.check(usage(95, 3600), SETTINGS, NOW)
    assert a.items[0]["level"] == "urgent"


def test_pace_warning():
    a = Alerts()
    # 50% used after 1h of a 5h window -> runs out in about 1h, 3h before the reset
    a.check(usage(50, 4 * 3600), {"claude": []}, NOW)
    assert [x["title"] for x in a.items] == ["Claude: on pace to run out early"]


def test_no_pace_warning_when_on_track():
    a = Alerts()
    a.check(usage(50, 2 * 3600), {"claude": []}, NOW)
    assert a.items == []


def test_meeting_alert():
    start = dt.datetime.fromtimestamp(NOW + 180).astimezone().isoformat()
    state = {"calendar": {"events": [{"title": "Standup", "start": start, "location": "Room 2"}]}}
    a = Alerts()
    a.check(state, SETTINGS, NOW)
    assert a.items[0]["title"] == "Standup"
    assert a.items[0]["body"] == "Starts in 3 min at Room 2."


def test_battery_alert_resets_after_charging():
    a = Alerts()
    low = {"system": {"battery": {"percent": 15, "charging": False}}}
    a.check(low, SETTINGS, NOW)
    a.check(low, SETTINGS, NOW)
    a.check({"system": {"battery": {"percent": 30, "charging": True}}}, SETTINGS, NOW)
    a.check(low, SETTINGS, NOW)
    assert len(a.items) == 2


def test_keeps_only_recent():
    a = Alerts(keep=3)
    for i in range(5):
        a.push("custom", f"n{i}")
    assert [x["title"] for x in a.items] == ["n2", "n3", "n4"]
