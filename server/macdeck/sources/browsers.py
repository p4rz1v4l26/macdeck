"""YouTube Music and YouTube playing in a browser tab.

The tab is read with a few lines of JavaScript sent through AppleScript, so the browser has to
allow that once: in Safari, Settings > Advanced > "Show features for web developers", then
Settings > Developer > "Allow JavaScript from Apple Events". Chrome, Brave, Edge and Arc have the
same switch under View > Developer.
"""

from __future__ import annotations

import json

from ..util import applescript_string, launched_from, number, osa_full, run

BROWSERS = ["Safari", "Google Chrome", "Brave Browser", "Microsoft Edge", "Arc"]

READ_JS = (
    "(function(){var v=document.querySelector('video');"
    "var m=navigator.mediaSession&&navigator.mediaSession.metadata;"
    "var t=(m&&m.title)||'',a=(m&&m.artist)||'',al=(m&&m.album)||'',art='';"
    "if(m&&m.artwork&&m.artwork.length){art=m.artwork[m.artwork.length-1].src}"
    "if(!t){t=document.title.replace(/ - YouTube( Music)?$/,'')}"
    "return JSON.stringify({t:t,a:a,al:al,art:art,"
    "d:(v&&isFinite(v.duration))?v.duration:0,p:v?v.currentTime:0,"
    "playing:!!(v&&!v.paused&&!v.ended),music:location.hostname.indexOf('music.')===0})})()"
)

CONTROL_JS = (
    "(function(k){var q=function(s){return document.querySelector(s)};var v=q('video');"
    "var ym=location.hostname.indexOf('music.')===0;var b=null;"
    "if(k=='toggle'){b=ym?q('ytmusic-player-bar #play-pause-button'):q('.ytp-play-button');"
    "if(!b&&v){if(v.paused){v.play()}else{v.pause()}return 'ok'}}"
    "if(k=='next'){b=ym?q('ytmusic-player-bar .next-button'):q('.ytp-next-button')}"
    "if(k=='prev'){if(ym){b=q('ytmusic-player-bar .previous-button')}"
    "else if(v){if(v.currentTime>3){v.currentTime=0}else{history.back()}return 'ok'}}"
    "if(b){b.click();return 'ok'}return 'none'})('%s')"
)

# Inside `tell application "Safari"`, the word `tab` means a browser tab, so the separator is a comma.
LIST_TABS = """
tell application "%s"
  set out to ""
  set wi to 0
  repeat with w in windows
    set wi to wi + 1
    set ti to 0
    try
      repeat with t in tabs of w
        set ti to ti + 1
        set u to URL of t
        if u is not missing value then
          if u contains "music.youtube.com" or u contains "youtube.com/watch" then set out to out & wi & "," & ti & linefeed
        end if
      end repeat
    end try
  end repeat
  return out
end tell
"""

hint: str | None = None  # why nothing could be read, for the panel


def is_running(app: str) -> bool:
    # Checked first: talking to a browser that isn't open would launch it, or ask where it is.
    return run(["pgrep", "-x", app], timeout=3) is not None


def run_js(app: str, window: int, tab: int, js: str) -> tuple[str | None, str]:
    code = applescript_string(js)
    if app == "Safari":
        script = f'tell application "Safari" to do JavaScript "{code}" in tab {tab} of window {window}'
    else:
        script = f'tell application "{app}" to execute tab {tab} of window {window} javascript "{code}"'
    return osa_full(script)


def explain(app: str, err: str) -> str | None:
    err = err or ""
    if "timed out" in err.lower():
        return f"macOS is asking whether MacDeck may control {app}. Click OK on the Mac."
    if "-1743" in err or "Not authorized" in err:
        return (
            f"macOS blocked MacDeck from controlling {app}. Open System Settings > Privacy & Security > "
            f"Automation and turn on {app} under {launched_from()}."
        )
    if "JavaScript" in err:
        if app == "Safari":
            return (
                'To show YouTube Music from Safari, open Safari Settings > Advanced and tick "Show features for '
                'web developers", then Settings > Developer > "Allow JavaScript from Apple Events".'
            )
        return f'To show YouTube Music from {app}, choose View > Developer > "Allow JavaScript from Apple Events".'
    return None


def parse(raw: str) -> dict | None:
    try:
        d = json.loads(raw)
    except ValueError:
        return None
    if not d.get("t"):
        return None
    return {
        "available": True,
        "playing": bool(d.get("playing")),
        "title": d["t"],
        "artist": d.get("a") or "",
        "album": d.get("al") or "",
        "duration": number(d.get("d")),
        "position": number(d.get("p")),
        "artwork": d.get("art") or None,
        "site": "YouTube Music" if d.get("music") else "YouTube",
    }


def now_playing() -> list[dict]:
    """Everything playing (or paused) in YouTube tabs of open browsers. Each item carries `_tab`."""
    global hint
    hint = None
    items = []
    for app in BROWSERS:
        if not is_running(app):
            continue
        tabs, err = osa_full(LIST_TABS % app, timeout=30)  # long enough to answer macOS's first prompt
        if tabs is None:
            hint = hint or explain(app, err) or f"Couldn't read {app}'s tabs ({(err or 'no answer')[:120]})."
            continue
        for line in tabs.splitlines()[:4]:
            try:
                window, tab = (int(x) for x in line.split(",")[:2])
            except ValueError:
                continue
            out, err = run_js(app, window, tab, READ_JS)
            if out is None:
                hint = hint or explain(app, err)
                continue
            item = parse(out)
            if item:
                item["player"] = f"{item.pop('site')} in {app}"
                item["_tab"] = (app, window, tab)
                items.append(item)
    return items


def control(where: tuple[str, int, int], action: str) -> bool:
    app, window, tab = where
    out, _ = run_js(app, window, tab, CONTROL_JS % action)
    return out == "ok"
