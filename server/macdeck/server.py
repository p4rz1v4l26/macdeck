"""The web server: serves the panel and the API the panel polls.

Trust model: requests from this Mac (and from an Android device on USB, which arrives through an
`adb reverse` tunnel as localhost) are trusted. Any other device must send the pairing key,
and can press keys or edit notes but never change what a key does.
"""

from __future__ import annotations

import asyncio
import io
import secrets
import socket
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, icons, keys, paths
from .alerts import Alerts
from .sources import batteries, calendars, claude, demo, mac, media, reminders, system
from .store import Store

LOCAL_HOSTS = {"localhost", "127.0.0.1"}


def lan_address() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; this only picks the outgoing interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def image_type(data: bytes) -> str:
    if data.startswith(b"\x89PNG"):
        return "image/png"
    if data.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if data.startswith(b"GIF8"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/x-icon"


class Deck:
    """Everything the server knows: settings, the latest readings and the alerts."""

    def __init__(self, home: Path, demo_mode: bool):
        self.home = home
        self.demo = demo_mode
        self.store = Store(home)
        self.alerts = Alerts()
        self.state: dict = {
            "system": None,
            "media": None,
            "claude": None,
            "calendar": None,
            "mac": None,
            "notes": None,
            "batteries": None,
        }

    @property
    def config(self) -> dict:
        return self.store.config

    def pair_url(self) -> str:
        return f"http://{lan_address()}:{paths.PORT}/?key={self.config['key']}"

    def notes(self) -> dict:
        todo_cfg = self.config["todos"]
        hint = None
        if todo_cfg["source"] == "reminders":
            items = reminders.open_items(todo_cfg["list"])
            if items is None:
                hint = "Can't read Apple Reminders. Allow access when macOS asks, or check the list name in Settings."
                items = []
        else:
            items = self.store.data["todos"]
        return {"text": self.store.data["note"], "todos": items, "source": todo_cfg["source"], "hint": hint}

    def readers(self):
        """(seconds between readings, state key, function, is it async)."""
        if self.demo:
            return [
                (2, "system", system.stats, False),
                (2, "media", demo.media, False),
                (180, "claude", demo.claude, True),
                (300, "calendar", lambda: demo.calendar(self.config), True),
                (3, "mac", demo.mac, False),
                (60, "notes", self.notes, False),
                (30, "batteries", demo.batteries, False),
            ]
        return [
            (2, "system", system.stats, False),
            (2, "media", media.now_playing, False),
            (180, "claude", claude.usage, True),
            (300, "calendar", lambda: calendars.upcoming(self.config["calendar"]), True),
            (3, "mac", mac.state, False),
            (60, "notes", self.notes, False),
            (30, "batteries", lambda: batteries.levels(self.home), False),
        ]

    async def keep_reading(self, seconds, key, fn, is_async):
        loop = asyncio.get_running_loop()
        while True:
            try:
                self.state[key] = await fn() if is_async else await loop.run_in_executor(None, fn)
            except Exception as e:  # noqa: BLE001  one failing source must not stop the others
                self.state[key] = {"available": False, "hint": f"Reading {key} failed ({type(e).__name__})."}
            await asyncio.sleep(seconds)

    async def keep_checking_alerts(self):
        await asyncio.sleep(6)
        while True:
            try:
                self.alerts.check(self.state, self.config["alerts"])
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(5)

    def public_keys(self) -> list[dict]:
        # The panel only learns what a key looks like, never the command behind it.
        mac_state, playing = self.state.get("mac") or {}, self.state.get("media") or {}
        return [
            {
                "id": k["id"],
                "icon": k["icon"],
                "label": k["label"],
                "color": k["color"],
                "folder": k["folder"],
                "type": k["type"],
                "builtin": k["value"] if k["type"] == "builtin" else None,
                "on": keys.is_on(k, mac_state, playing),
            }
            for k in self.config["shortcuts"]
        ]


def create_app(home: Path | None = None, demo_mode: bool | None = None, background: bool = True) -> FastAPI:
    deck = Deck(home or paths.home(), paths.DEMO if demo_mode is None else demo_mode)

    @asynccontextmanager
    async def lifespan(_app):
        tasks = []
        if background:
            tasks = [asyncio.create_task(deck.keep_reading(*r)) for r in deck.readers()]
            tasks.append(asyncio.create_task(deck.keep_checking_alerts()))
        yield
        for t in tasks:
            t.cancel()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.deck = deck

    @app.middleware("http")
    async def guard(request: Request, call_next):
        request.state.local = False
        if request.url.path.startswith("/api/"):
            host = request.headers.get("host") or ""
            origin = request.headers.get("origin")
            if origin and urlparse(origin).netloc != host:
                return JSONResponse({"error": "Cross-site request refused."}, status_code=403)
            client = request.client.host if request.client else ""
            if client in ("127.0.0.1", "::1"):
                if host.split(":")[0] not in LOCAL_HOSTS:
                    return JSONResponse({"error": "Unexpected host."}, status_code=403)
                request.state.local = True
            else:
                # images can't send headers, so icons may carry the key in the query string
                given = request.headers.get("x-key") or request.query_params.get("k") or ""
                if not secrets.compare_digest(given.encode(), deck.config["key"].encode()):
                    return JSONResponse({"error": "This device isn't paired."}, status_code=401)
        return await call_next(request)

    def from_this_mac(request: Request) -> None:
        if not request.state.local:
            raise HTTPException(403, "Change this on the Mac, or with the device connected by USB.")

    async def in_thread(fn, *args):
        return await asyncio.get_running_loop().run_in_executor(None, fn, *args)

    async def notes_now():
        deck.state["notes"] = await in_thread(deck.notes)
        return deck.state["notes"]

    @app.get("/api/state")
    async def state(request: Request):
        mac_state = deck.state.get("mac") or {}
        return {
            "version": __version__,
            "now": time.time(),
            "local": request.state.local,
            "shortcuts": deck.public_keys(),
            "alerts": deck.alerts.items,
            "front": mac_state.get("front"),
            "idle": mac_state.get("idle", 0),
            "rest_minutes": deck.config["rest_minutes"],
            "sound": deck.config["alerts"]["sound"],
            **{k: v for k, v in deck.state.items() if k != "mac"},
        }

    @app.post("/api/media/{action}")
    async def media_action(action: str):
        if action not in ("toggle", "next", "prev"):
            raise HTTPException(404)
        ok = deck.demo or await in_thread(media.control, action)
        if not deck.demo:
            deck.state["media"] = await in_thread(media.now_playing)
        return {"ok": ok, "media": deck.state["media"]}

    @app.post("/api/volume")
    async def volume(request: Request):
        level = (await request.json()).get("level", 50)
        return {"ok": deck.demo or await in_thread(mac.set_volume, level)}

    @app.post("/api/shortcut/{key_id}")
    async def press(key_id: str):
        key = deck.store.key(key_id)
        if not key:
            raise HTTPException(404, "No such key.")
        return {"ok": await in_thread(keys.press, key)}

    @app.get("/api/icon/{key_id}")
    async def key_icon(key_id: str):
        key = deck.store.key(key_id)
        if not key:
            raise HTTPException(404)
        data = None
        if key["type"] == "app":
            data = await in_thread(icons.app_icon, deck.home, key["value"])
        elif key["type"] == "url":
            data = await icons.site_icon(deck.home, key["value"])
        if not data:
            raise HTTPException(404)
        return Response(data, media_type=image_type(data), headers={"Cache-Control": "max-age=86400"})

    @app.post("/api/notify")
    async def notify(request: Request):
        body = await request.json()
        deck.alerts.push(
            "custom",
            str(body.get("title") or "Alert")[:80],
            str(body.get("body") or "")[:200],
            body.get("level") or "info",
        )
        return {"ok": True}

    @app.put("/api/note")
    async def put_note(request: Request):
        deck.store.data["note"] = str((await request.json()).get("text") or "")[:4000]
        deck.store.save_data()
        return await notes_now()

    @app.post("/api/todos")
    async def add_todo(request: Request):
        title = str((await request.json()).get("title") or "").strip()[:140]
        if not title:
            raise HTTPException(400, "Type something first.")
        if deck.config["todos"]["source"] == "reminders":
            await in_thread(reminders.add, title, deck.config["todos"]["list"])
        else:
            deck.store.data["todos"].append({"id": uuid.uuid4().hex[:8], "title": title, "done": False})
            deck.store.save_data()
        return await notes_now()

    @app.post("/api/todos/toggle")
    async def toggle_todo(request: Request):
        todo_id = str((await request.json()).get("id") or "")
        if deck.config["todos"]["source"] == "reminders":
            await in_thread(reminders.complete, todo_id)
        else:
            for t in deck.store.data["todos"]:
                if t["id"] == todo_id:
                    t["done"] = not t["done"]
            deck.store.save_data()
        return await notes_now()

    @app.post("/api/todos/clear")
    async def clear_done():
        deck.store.data["todos"] = [t for t in deck.store.data["todos"] if not t["done"]]
        deck.store.save_data()
        return await notes_now()

    @app.get("/api/config")
    async def get_config(request: Request):
        from_this_mac(request)
        import qrcode
        import qrcode.image.svg

        svg = io.BytesIO()
        qrcode.make(deck.pair_url(), image_factory=qrcode.image.svg.SvgPathImage, border=1).save(svg)
        cfg = deck.config
        return {
            "shortcuts": cfg["shortcuts"],
            "calendar": cfg["calendar"],
            "alerts": cfg["alerts"],
            "todos": cfg["todos"],
            "rest_minutes": cfg["rest_minutes"],
            "builtins": sorted(keys.BUILTINS),
            "pair_url": deck.pair_url(),
            "pair_qr": svg.getvalue().decode(),
        }

    @app.put("/api/config")
    async def put_config(request: Request):
        from_this_mac(request)
        body = await request.json()
        deck.store.update(body)
        if "calendar" in body and not deck.demo:
            deck.state["calendar"] = await calendars.upcoming(deck.config["calendar"])
        if "todos" in body:
            await notes_now()
        return {"ok": True}

    if paths.STATIC_DIR.exists():
        app.mount("/assets", StaticFiles(directory=paths.STATIC_DIR / "assets"), name="assets")

        @app.get("/{path:path}")
        async def panel(path: str):
            file = (paths.STATIC_DIR / path).resolve()
            if path and file.is_file() and paths.STATIC_DIR in file.parents:
                return FileResponse(file)
            return FileResponse(paths.STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})

    return app
