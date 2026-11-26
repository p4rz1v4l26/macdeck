"""Claude plan usage: the 5-hour session window and the weekly window.

Reads the sign-in Claude Code stores in the Keychain and asks Anthropic's usage endpoint,
the same one Claude Code's /usage command uses. The endpoint is not publicly documented,
so its shape may change; anything unexpected is reported as unavailable.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import httpx

from ..util import IS_MAC, run

USAGE_URL = "https://api.anthropic.com/api/oauth/usage"


def _token() -> tuple[str | None, float | None]:
    raw = None
    if IS_MAC:
        raw = run(["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"])
    if not raw:
        path = Path.home() / ".claude" / ".credentials.json"
        if path.exists():
            raw = path.read_text()
    if not raw:
        return None, None
    try:
        oauth = json.loads(raw).get("claudeAiOauth", {})
    except (ValueError, AttributeError):
        return None, None
    return oauth.get("accessToken"), oauth.get("expiresAt")


def parse(payload: dict) -> dict:
    def window(w):
        if not w:
            return None
        return {"percent": round(float(w.get("utilization") or 0)), "resets_at": w.get("resets_at")}

    return {"available": True, "session": window(payload.get("five_hour")), "week": window(payload.get("seven_day"))}


async def usage() -> dict:
    token, expires = _token()
    if not token:
        return {"available": False, "hint": "Sign in to Claude Code on this Mac once (run `claude`) to see usage."}
    if expires and expires / 1000 < time.time():
        return {"available": False, "hint": "Your Claude sign-in has expired. Open Claude Code once to refresh it."}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                USAGE_URL, headers={"Authorization": f"Bearer {token}", "anthropic-beta": "oauth-2025-04-20"}
            )
    except httpx.HTTPError as e:
        return {"available": False, "hint": f"Couldn't reach Anthropic ({type(e).__name__})."}
    if r.status_code != 200:
        return {"available": False, "hint": f"Claude usage couldn't be read (HTTP {r.status_code})."}
    try:
        return parse(r.json())
    except (ValueError, TypeError, AttributeError):
        return {"available": False, "hint": "Claude usage came back in a format MacDeck doesn't recognise."}
