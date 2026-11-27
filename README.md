# MacDeck

[macdeck.parzival.site](https://macdeck.parzival.site)

Turn any spare phone, tablet or iPad into a desk panel for your Mac. It shows the time, your
next meetings, what's playing, your devices' batteries and how much of your Claude plan you've
used, and gives you a grid
of Stream Deck-style keys that open apps, press shortcuts and run commands on the Mac.

![MacDeck's home page in the Tahoe theme: a large clock with battery rings for the Mac,
keyboard, mouse and AirPods, the next two calendar events, the song playing, and Claude
session and weekly usage](docs/home.png)

MacDeck is two pieces: a small Python server that runs on your Mac and reads what's happening
there, and a web panel that any phone or tablet opens full screen in its browser. Nothing leaves your desk
except the requests MacDeck makes for you (Claude usage, iCal links you add, and website icons).

## What it does

- **Keys.** Open an app or a link, press a key combination, run a shell command, or run several
  steps in a row. Keys show the app's real icon, group into folders, and fill in when they're
  on (muted, dark mode, an app that's open). A folder named after an app comes to the front
  while you use that app.
- **Music.** Play, pause and skip in Spotify, Apple Music, or YouTube Music and YouTube in
  Safari, Chrome, Brave, Edge or Arc. Any other player works with the optional
  [`media-control`](https://github.com/ungive/media-control) tool.
- **Calendar.** Upcoming events from Apple Calendar (and every account added to it) and from
  iCal links, such as a Google Calendar's secret address.
- **Claude usage.** Your 5-hour session and weekly limits with their reset times, and an alert
  before you run out.
- **Alerts.** A banner on the panel when Claude usage crosses a threshold or is on pace to run
  out early, before a meeting, when the Mac or a Bluetooth device is low on battery, or when one
  of your scripts asks.
- **Notes and to-dos.** A checklist and a sticky note, kept in MacDeck or in Apple Reminders.
- **Batteries.** Rings for the Mac, Apple and third-party Bluetooth keyboards, mice and
  headphones, and the device showing the panel, with an alert when one runs low. Devices that macOS shows no
  level for are read through Bluetooth's standard battery service.
- **Mac.** CPU, memory, storage, network and the busiest apps.
- **Five themes,** and screen care for a screen that's always on: the panel goes dark when the
  Mac is idle and shifts by a few pixels over time.

| | |
|---|---|
| ![Keys page with app icons](docs/keys.png) | ![Music page with playback controls](docs/music.png) |
| ![Mac page in the Graphite theme](docs/mac.png) | ![Calendar page in the Daylight theme](docs/calendar.png) |
| ![Keys in the Aqua theme](docs/aqua.png) | ![Home page in the Night theme](docs/night.png) |

## Requirements

- A Mac with macOS 13 or later and Python 3.9 or later (`python3` ships with Apple's
  Command Line Tools; macOS offers to install them the first time you run it).
- Any phone or tablet with a current browser, on the same Wi-Fi: an Android device with Chrome
  (Android 10 or later), or an iPhone or iPad with Safari. Tested on Android phones and iPad.
- Node.js 18 or later, only if you build the panel from source.

## Install

Download the latest `macdeck-*.zip` from [Releases](../../releases), unzip it somewhere outside
Desktop, Documents and Downloads (for example `~/macdeck`), then in Terminal:

```sh
cd ~/macdeck
./macdeck
```

The first run creates a private Python environment in `.venv` and takes about a minute. MacDeck
then prints a QR code. Scan it with your phone or tablet's camera and the panel opens in its
browser. On Android, tap once to go full screen; on an iPhone or iPad, use Share → Add to Home
Screen and open MacDeck from there.

To build from source instead, clone the repository and run `./macdeck` the same way. It builds
the panel with npm the first time.

### Commands

```
./macdeck              start
./macdeck usb          start, and link an Android device plugged in by USB
./macdeck demo         start with made-up data, to try it or take screenshots
./macdeck doctor       check music, calendar and Claude access, and say what to switch on
./macdeck login on     start automatically when you log in (login off to undo)
./macdeck update       reinstall dependencies and rebuild the panel
```

Settings live at <http://localhost:8765/#settings> on the Mac. When the menu-bar item is shown,
it has a link there too.

### Connecting a phone or tablet

**Wi-Fi.** Scan the QR code from the Terminal or from Settings. The link carries a pairing key;
devices without it are refused.

**iPhone and iPad.** Connect over Wi-Fi as above, then choose Share → **Add to Home Screen** in
Safari. Opened from the Home Screen, the panel fills the screen. Turn off Auto-Lock while it's on
the desk (Settings → Display & Brightness), or use Guided Access to keep it on the panel.

**Android over USB.** Turn on *Developer options → USB debugging*, plug it in, and run
`./macdeck usb`. MacDeck downloads Google's `adb` into `.tools/` if it isn't installed. Then open
<http://localhost:8765> in Chrome on the device. Over USB the screen stays awake by itself, and
Chrome offers *Install app*, which opens MacDeck full screen from the home screen.

On Android over Wi-Fi, turn on *Developer options → Stay awake* so the screen doesn’t sleep while charging.

## Permissions

macOS asks for each permission the first time it's needed. Permissions belong to the app that
started MacDeck: Terminal, iTerm, VS Code, or `python` when it starts at login. If something
doesn't show up, run `./macdeck doctor`.

| Feature | What to allow |
|---|---|
| Spotify, Music | Control of that app (asked once) |
| YouTube Music in Safari | Safari Settings → Advanced → *Show features for web developers*, then Settings → Developer → *Allow JavaScript from Apple Events* |
| YouTube Music in Chrome, Brave, Edge, Arc | View → Developer → *Allow JavaScript from Apple Events* |
| Calendar | System Settings → Privacy & Security → Calendars → **Full Access**. *Add Events Only* isn't enough to read events. |
| Reminders | Control of Reminders (asked once) |
| Batteries of non-Apple Bluetooth devices | Allow **MacDeck Bluetooth** to use Bluetooth (asked once). This small native helper is compiled on your Mac the first time, lives in MacDeck’s settings folder, and only reads battery levels. |
| *Press keys* keys, dark mode | System Settings → Privacy & Security → Accessibility |
| Claude usage | Sign in to [Claude Code](https://docs.claude.com/en/docs/claude-code) once on the Mac |

## Keys

Each key has a kind:

| Kind | Value |
|---|---|
| Open app | The app's name, as in `/Applications`: `Safari`, `Visual Studio Code` |
| Open link | Any URL, or an app link such as `obsidian://` |
| Press keys | A combination: `cmd+shift+4`, `ctrl+left`, `cmd+space` |
| Run command | A shell command, run with `zsh -l` |
| Run steps | Steps separated by `;`, each `kind:value`. Kinds: `app`, `url`, `keys`, `shell`, `builtin`, `wait` (seconds). Example: `app:Safari; wait:1; keys:cmd+l; url:https://github.com` |
| Built-in action | Mute, volume, dark mode, screenshot, Mission Control, Launchpad, sleep display, play/pause |

Leave the icon on *Auto* to use the app's or website's own icon, type one of the icon names
offered in the list, or type an emoji.

## Alerts from your own scripts

```sh
curl -X POST localhost:8765/api/notify \
  -H 'Content-Type: application/json' \
  -d '{"title": "Build finished", "body": "main is green", "level": "info"}'
```

`level` is `info`, `warn` or `urgent`. Urgent alerts stay on the panel until tapped.

## Privacy and security

- The server listens on port 8765. Requests from the Mac itself and from an Android device on USB are
  trusted. Any other device must send the pairing key, and can press keys and edit notes but
  can't change what a key does. Cross-site requests from web pages are refused.
- The panel only ever learns a key's name, icon and colour; the command behind it stays on
  the Mac.
- Settings and notes are stored in `~/Library/Application Support/MacDeck/`, readable only by
  you. Delete `config.json` there to reset everything, including the pairing key.
- The connection is plain HTTP on your local network. Use it on a network you trust, or over USB.
- Claude usage comes from the endpoint Claude Code's `/usage` command uses. It isn't publicly
  documented and may change. MacDeck reads your Claude Code sign-in from the Keychain and
  sends it only to `api.anthropic.com`.

## Development

```
server/macdeck/        the Python package
  server.py            HTTP API and the panel's static files
  sources/             one module per data source (music, calendar, Claude, ...)
  keys.py alerts.py    keys, macros and alert rules
server/tests/          pytest suite
panel/src/             the React panel
  pages/ components/   one file per page and per shared component
  styles/tokens.css    every theme's colours and fonts
```

```sh
# server
python3 -m venv .venv && .venv/bin/pip install -r server/requirements-dev.txt
cd server && ../.venv/bin/pytest && ../.venv/bin/ruff check .

# panel, with live reload against a running server
cd panel && npm install && npm run dev
```

`./macdeck demo` runs everything with made-up data, so the panel can be worked on from any
machine. To add a theme, copy a block in `panel/src/styles/tokens.css` and add it to
`panel/src/themes.js`.

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## Trademarks

MacDeck isn't affiliated with Apple or Anthropic. Mac, macOS, iPhone and iPad are trademarks of
Apple Inc.

## License

[MIT](LICENSE)
