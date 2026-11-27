"""python -m macdeck [serve | demo | doctor]"""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__, paths


def _print_pairing(app) -> None:
    deck = app.state.deck
    url = deck.pair_url()
    print(f"\n  MacDeck {__version__} is running{' with demo data' if deck.demo else ''}.\n")
    print(f"  Settings, on this Mac   http://localhost:{paths.PORT}/#settings")
    print(f"  Android on USB          http://localhost:{paths.PORT}   (start with: ./macdeck usb)")
    print(f"  Devices on Wi-Fi        {url}\n")
    try:
        import qrcode

        code = qrcode.QRCode(border=1)
        code.add_data(url)
        code.print_ascii(invert=True)
        print("  Scan this with a phone or tablet camera to open the panel over Wi-Fi.\n")
    except ImportError:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="macdeck", description="Any phone, tablet or iPad as a desk panel for your Mac."
    )
    parser.add_argument("command", nargs="?", default="serve", choices=["serve", "demo", "doctor"])
    parser.add_argument("--no-menu-bar", action="store_true", help="don't show the menu-bar icon")
    parser.add_argument("--version", action="version", version=f"macdeck {__version__}")
    args = parser.parse_args(argv)

    if args.command == "doctor":
        from . import doctor

        return doctor.run(paths.home())

    if args.command == "demo":
        os.environ["MACDECK_DEMO"] = "1"
        paths.DEMO = True

    from .server import create_app
    from .util import IS_MAC

    if not paths.STATIC_DIR.exists():
        print("The panel hasn't been built yet. Run ./macdeck again, or: cd panel && npm install && npm run build")
        return 1

    app = create_app(demo_mode=paths.DEMO)
    _print_pairing(app)
    if IS_MAC and not args.no_menu_bar:
        from .menubar import run_with_menu_bar

        if run_with_menu_bar(app, paths.PORT):
            return 0

    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=paths.PORT, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
