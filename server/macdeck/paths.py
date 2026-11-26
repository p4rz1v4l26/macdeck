"""Where MacDeck keeps its files, and the settings that come from the environment."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
STATIC_DIR = PACKAGE_DIR / "static"
REPO_DIR = PACKAGE_DIR.parent.parent

PORT = int(os.environ.get("MACDECK_PORT", "8765"))
DEMO = os.environ.get("MACDECK_DEMO") == "1"


def home() -> Path:
    """Settings and notes live outside the repo, so updates and git never touch them."""
    if os.environ.get("MACDECK_HOME"):
        path = Path(os.environ["MACDECK_HOME"]).expanduser()
    else:
        path = Path.home() / "Library" / "Application Support" / "MacDeck"
    path.mkdir(parents=True, exist_ok=True)
    _adopt_old_files(path)
    return path


def _adopt_old_files(path: Path) -> None:
    # Early versions kept config.json and data.json next to the start script.
    for name in ("config.json", "data.json"):
        old, new = REPO_DIR / name, path / name
        if old.exists() and not new.exists():
            shutil.copy2(old, new)
