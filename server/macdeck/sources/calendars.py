"""Upcoming events from Apple Calendar (and every account added to it) and from iCal links,
such as a Google Calendar's "secret address in iCal format"."""

from __future__ import annotations

import asyncio
import datetime as dt
import threading

import httpx

from ..util import IS_MAC, applescript_string, launched_from, number, osa

# Calendars macOS fills in by itself; they are noise on a desk panel and slow to query.
SKIP = {"Siri Suggestions", "Scheduled Reminders", "Found in Natural Language", "Found in Mail"}
PALETTE = ["#0a84ff", "#30d158", "#ff9f0a", "#bf5af2", "#ff375f", "#64d2ff"]

_store = None
_note: str | None = None


def _event(title, start, end, all_day, calendar, color=None, location="") -> dict:
    return {
        "title": str(title or "Untitled"),
        "start": start.date().isoformat() if all_day and isinstance(start, dt.datetime) else start.isoformat(),
        "end": end.date().isoformat() if all_day and isinstance(end, dt.datetime) else end.isoformat(),
        "all_day": bool(all_day),
        "calendar": str(calendar),
        "color": color,
        "location": str(location or ""),
    }


# ---------------------------------------------------------------- EventKit (fast, direct)


def _access_note(status: int) -> str | None:
    app = launched_from()
    if status in (2, 4):  # denied, or "add events only": macOS will not ask again
        kind = "add-only" if status == 4 else "no"
        return (
            f"macOS gives {app} {kind} access to your calendars, so events can't be read. Open System Settings > "
            f"Privacy & Security > Calendars, set {app} to Full Access, then restart MacDeck."
        )
    if status == 1:
        return "Calendar access is blocked on this Mac by a device policy."
    return None


def _eventkit(start: dt.datetime, end: dt.datetime) -> list[dict] | None:
    global _store, _note
    _note = None
    try:
        from EventKit import EKEventStore
        from Foundation import NSDate
    except ImportError:
        return None

    if _store is None:
        status = EKEventStore.authorizationStatusForEntityType_(0)
        _note = _access_note(status)
        if _note:
            return None
        store = EKEventStore.alloc().init()
        done, result = threading.Event(), {"granted": False}

        def handler(granted, _error):
            result["granted"] = bool(granted)
            done.set()

        if hasattr(store, "requestFullAccessToEventsWithCompletion_"):
            store.requestFullAccessToEventsWithCompletion_(handler)
        else:
            store.requestAccessToEntityType_completion_(0, handler)
        done.wait(30)
        if not result["granted"]:
            _note = (
                f"Calendar access wasn't given. Open System Settings > Privacy & Security > Calendars, "
                f"set {launched_from()} to Full Access, then restart MacDeck."
            )
            return None
        _store = store

    predicate = _store.predicateForEventsWithStartDate_endDate_calendars_(
        NSDate.dateWithTimeIntervalSince1970_(start.timestamp()),
        NSDate.dateWithTimeIntervalSince1970_(end.timestamp()),
        None,
    )
    events = []
    for ev in _store.eventsMatchingPredicate_(predicate) or []:
        calendar = str(ev.calendar().title())
        if calendar in SKIP:
            continue
        events.append(
            _event(
                ev.title(),
                dt.datetime.fromtimestamp(ev.startDate().timeIntervalSince1970()).astimezone(),
                dt.datetime.fromtimestamp(ev.endDate().timeIntervalSince1970()).astimezone(),
                ev.isAllDay(),
                calendar,
                _colour(ev.calendar()),
                ev.location(),
            )
        )
    return events


def _colour(calendar) -> str | None:
    try:
        c = calendar.color().colorUsingColorSpaceName_("NSCalibratedRGBColorSpace")
        red, green, blue = (int(x * 255) for x in (c.redComponent(), c.greenComponent(), c.blueComponent()))
        return f"#{red:02x}{green:02x}{blue:02x}"
    except (AttributeError, TypeError):
        return None


# ---------------------------------------------------------------- Calendar app (slower fallback)

# One calendar per call, so a single slow calendar can't hold up the rest.
_ONE_CALENDAR = """
set out to ""
set d0 to (current date)
set time of d0 to 0
set d1 to d0 + (%d * days)
tell application "Calendar"
  repeat with e in (every event of calendar "%s" whose start date is greater than or equal to d0 and start date is less than or equal to d1)
    set out to out & (summary of e) & (character id 9) & (((start date of e) - d0) as integer) & (character id 9) & (((end date of e) - d0) as integer) & (character id 9) & (allday event of e) & linefeed
  end repeat
end tell
return out
"""


def _calendar_app(days: int) -> list[dict] | None:
    """Does not expand repeating events."""
    names = osa('tell application "Calendar" to get name of every calendar', timeout=20)
    if names is None:
        return None
    midnight = dt.datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    events = []
    for name in (n.strip() for n in names.split(", ")):
        if not name or name in SKIP:
            continue
        for line in (osa(_ONE_CALENDAR % (days, applescript_string(name)), timeout=15) or "").splitlines():
            parts = line.split("\t")
            if len(parts) < 4:
                continue
            start = midnight + dt.timedelta(seconds=number(parts[1]))
            end = midnight + dt.timedelta(seconds=number(parts[2]))
            events.append(_event(parts[0], start, end, parts[3].strip() == "true", name))
    return events


# ---------------------------------------------------------------- iCal links


async def feed_events(url: str, name: str, color: str | None, start: dt.datetime, end: dt.datetime) -> list[dict]:

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        r = await client.get(url.replace("webcal://", "https://"))
        r.raise_for_status()
    return parse_feed(r.content, name, color, start, end)


def parse_feed(content: bytes, name: str, color: str | None, start: dt.datetime, end: dt.datetime) -> list[dict]:
    import icalendar
    import recurring_ical_events

    events = []
    for ev in recurring_ical_events.of(icalendar.Calendar.from_ical(content)).between(start, end):
        s = ev.get("DTSTART").dt
        e = ev.get("DTEND").dt if ev.get("DTEND") else s
        all_day = not isinstance(s, dt.datetime)
        if not all_day:
            s, e = s.astimezone(), e.astimezone()
        events.append(_event(ev.get("SUMMARY"), s, e, all_day, name, color, ev.get("LOCATION")))
    return events


def merge(events: list[dict], limit: int = 60) -> list[dict]:
    """Sort by start and drop duplicates (the same event can arrive from Calendar and from a link)."""
    seen, unique = set(), []
    for ev in sorted(events, key=lambda x: x["start"]):
        key = (ev["title"], ev["start"][:16])
        if key not in seen:
            seen.add(key)
            unique.append(ev)
    return unique[:limit]


async def upcoming(cfg: dict) -> dict:
    days = int(cfg.get("days", 7))
    start = dt.datetime.now().astimezone()
    end = start + dt.timedelta(days=days)
    events, notes = [], []

    if cfg.get("apple", True) and IS_MAC:
        loop = asyncio.get_running_loop()
        found = await loop.run_in_executor(None, _eventkit, start, end)
        if found is None:
            if _note:
                notes.append(_note)
            found = await loop.run_in_executor(None, _calendar_app, days)
            if found is None and not _note:
                notes.append("Allow MacDeck to use Calendar when macOS asks, then wait a minute.")
        events += found or []

    for i, link in enumerate(cfg.get("ics", [])):
        url = (link.get("url") or "").strip()
        if not url:
            continue
        name = link.get("name") or f"Calendar {i + 1}"
        try:
            events += await feed_events(url, name, link.get("color") or PALETTE[i % len(PALETTE)], start, end)
        except (httpx.HTTPError, ValueError) as e:
            notes.append(f"{name} couldn't be loaded ({type(e).__name__}).")

    return {"available": True, "events": merge(events), "notes": notes}
