"""Apple Reminders as the to-do list, through AppleScript."""

from __future__ import annotations

from ..util import applescript_string, osa


def _list(name: str) -> str:
    return f'list "{applescript_string(name)}"' if name else "default list"


def open_items(list_name: str = "") -> list[dict] | None:
    """Open reminders as [{id, title, done}], or None if Reminders can't be reached."""
    script = f"""
set out to ""
tell application "Reminders"
  repeat with r in (reminders of {_list(list_name)} whose completed is false)
    set out to out & (id of r) & (character id 9) & (name of r) & linefeed
  end repeat
end tell
return out"""
    out = osa(script, timeout=40)
    if out is None:
        return None
    items = []
    for line in out.splitlines():
        rid, _, title = line.partition("\t")
        if rid and title:
            items.append({"id": rid, "title": title, "done": False})
    return items[:40]


def add(title: str, list_name: str = "") -> bool:
    script = (
        f'tell application "Reminders" to make new reminder at end of {_list(list_name)} '
        f'with properties {{name:"{applescript_string(title)}"}}'
    )
    return osa(script, timeout=20) is not None


def complete(reminder_id: str) -> bool:
    script = (
        f'tell application "Reminders" to set completed of '
        f'(first reminder whose id is "{applescript_string(reminder_id)}") to true'
    )
    return osa(script, timeout=20) is not None
