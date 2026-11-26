# Contributing

Thanks for helping. Bug reports with the output of `./macdeck doctor` are the most useful
thing you can send.

## Before a pull request

- Open an issue first for anything larger than a fix, so we can agree on the approach.
- Keep changes focused. One feature or fix per pull request.
- Run the checks:

  ```sh
  cd server && ../.venv/bin/ruff check . && ../.venv/bin/ruff format --check . && ../.venv/bin/pytest
  cd ../panel && npm run build
  ```

- Add a test for server logic that can run without a Mac (parsing, alert rules, settings
  checks). Code that talks to macOS should fail softly and explain what to switch on.
- Panel styles take colours and fonts only from `panel/src/styles/tokens.css`, and animate only
  `transform` and `opacity`.
- Interface text: sentence case, plain verbs, and say what to do when something is missing.

## Data sources

Each source in `server/macdeck/sources/` returns plain dicts. When it can't read anything, it
returns `{"available": False, "hint": "..."}` with a sentence the panel shows as is. Add demo
data for new fields in `sources/demo.py` so `./macdeck demo` keeps working.

## Releases

Maintainers tag `vX.Y.Z`. The release workflow builds the panel and attaches a zip that runs
without Node.
