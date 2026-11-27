"""Menu-bar icon (needs the optional `rumps` package). Shows the Claude session percentage."""

from __future__ import annotations

import subprocess
import threading
import webbrowser


def run_with_menu_bar(app, port: int) -> bool:
    """Start the server in a thread and the menu-bar app on the main thread. False if rumps is missing."""
    try:
        import rumps
    except ImportError:
        return False
    import uvicorn

    server = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    deck = app.state.deck

    class MenuBar(rumps.App):
        def __init__(self):
            super().__init__("MacDeck", title="MacDeck", quit_button="Quit MacDeck")
            self.menu = ["Open settings", "Copy pairing link"]
            rumps.Timer(self.refresh, 30).start()

        def refresh(self, _):
            usage = deck.state.get("claude") or {}
            session = usage.get("session") if usage.get("available") else None
            self.title = f"MacDeck {session['percent']}%" if session else "MacDeck"

        @rumps.clicked("Open settings")
        def open_settings(self, _):
            webbrowser.open(f"http://localhost:{port}/#settings")

        @rumps.clicked("Copy pairing link")
        def copy_link(self, _):
            subprocess.run(["pbcopy"], input=deck.pair_url().encode(), check=False)

    MenuBar().run()
    return True
