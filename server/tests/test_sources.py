import datetime as dt

from macdeck.sources import browsers, calendars, claude, media

ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:1
SUMMARY:Weekly sync
DTSTART:20300107T100000Z
DTEND:20300107T110000Z
RRULE:FREQ=WEEKLY;COUNT=3
LOCATION:Room 1
END:VEVENT
END:VCALENDAR
"""


def test_feed_expands_repeating_events():
    start = dt.datetime(2030, 1, 1, tzinfo=dt.timezone.utc)
    events = calendars.parse_feed(ICS, "Work", "#0a84ff", start, start + dt.timedelta(days=30))
    assert [e["title"] for e in events] == ["Weekly sync"] * 3
    assert events[0]["location"] == "Room 1"


def test_merge_drops_duplicates():
    e = {"title": "A", "start": "2030-01-01T10:00:00+00:00"}
    assert calendars.merge([e, dict(e), {"title": "B", "start": "2029-01-01"}]) == [
        {"title": "B", "start": "2029-01-01"},
        e,
    ]


def test_claude_parse():
    out = claude.parse({"five_hour": {"utilization": 41.6, "resets_at": "x"}, "seven_day": None})
    assert out == {"available": True, "session": {"percent": 42, "resets_at": "x"}, "week": None}


def test_browser_parse():
    item = browsers.parse('{"t":"Song","a":"Artist","d":200,"p":"12.5","playing":true,"music":true}')
    assert item["title"] == "Song" and item["position"] == 12.5 and item["site"] == "YouTube Music"
    assert browsers.parse('{"t":""}') is None
    assert browsers.parse("not json") is None


def test_scripts_have_no_double_quotes():
    # they are embedded in AppleScript strings
    assert '"' not in browsers.READ_JS and '"' not in browsers.CONTROL_JS


def test_explain_safari_setting():
    assert "Allow JavaScript from Apple Events" in browsers.explain("Safari", "You must enable Allow JavaScript ...")


def test_pick_prefers_playing_then_last():
    a = {"player": "Spotify", "playing": False}
    b = {"player": "YouTube Music in Safari", "playing": True}
    assert media.pick([a, b], "Spotify") is b
    assert media.pick([a, dict(b, playing=False)], "YouTube Music in Safari")["player"] == "YouTube Music in Safari"
    assert media.pick([], None) is None
