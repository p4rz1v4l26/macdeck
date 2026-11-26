"""Pictures for keys: the real icon of a Mac app, or a website's touch icon. Cached on disk."""

from __future__ import annotations

import hashlib
import plistlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx

from .util import IS_MAC, run

SIZE = 256


def _cache(home: Path, name: str) -> Path:
    folder = home / "icons"
    folder.mkdir(exist_ok=True)
    return folder / (hashlib.sha1(name.encode()).hexdigest()[:16] + ".png")


def _find_app(name: str) -> str | None:
    for folder in (
        "/Applications",
        "/System/Applications",
        "/System/Applications/Utilities",
        "/System/Volumes/Preboot/Cryptexes/App/System/Applications",
        str(Path.home() / "Applications"),
    ):
        path = Path(folder) / f"{name}.app"
        if path.exists():
            return str(path)
    found = run(["mdfind", f'kMDItemContentType == "com.apple.application-bundle" && kMDItemDisplayName == "{name}"'])
    return found.splitlines()[0] if found else None


def _render_with_appkit(app_path: str) -> bytes | None:
    try:
        from AppKit import NSBitmapImageRep, NSGraphicsContext, NSWorkspace
        from Foundation import NSMakeRect, NSZeroRect
    except ImportError:
        return None
    image = NSWorkspace.sharedWorkspace().iconForFile_(app_path)
    rep = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(  # noqa: E501
        None, SIZE, SIZE, 8, 4, True, False, "NSDeviceRGBColorSpace", 0, 0
    )
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep))
    image.drawInRect_fromRect_operation_fraction_(NSMakeRect(0, 0, SIZE, SIZE), NSZeroRect, 1, 1.0)
    NSGraphicsContext.restoreGraphicsState()
    data = rep.representationUsingType_properties_(4, {})  # 4 = PNG
    return bytes(data) if data else None


def _render_with_sips(app_path: str, out: Path) -> bytes | None:
    try:
        info = plistlib.loads((Path(app_path) / "Contents" / "Info.plist").read_bytes())
    except (OSError, plistlib.InvalidFileException):
        return None
    name = info.get("CFBundleIconFile")
    if not name:
        return None
    icns = Path(app_path) / "Contents" / "Resources" / (name if name.endswith(".icns") else name + ".icns")
    if not icns.exists() or run(["sips", "-s", "format", "png", "-Z", str(SIZE), str(icns), "--out", str(out)]) is None:
        return None
    return out.read_bytes()


def app_icon(home: Path, name: str) -> bytes | None:
    if not IS_MAC or not name:
        return None
    path = _cache(home, "app:" + name)
    if path.exists():
        return path.read_bytes()
    app = _find_app(name)
    if not app:
        return None
    png = _render_with_appkit(app) or _render_with_sips(app, path)
    if png:
        path.write_bytes(png)
    return png


async def site_icon(home: Path, url: str) -> bytes | None:
    host = urlparse(url).netloc
    if not host:
        return None
    path = _cache(home, "site:" + host)
    if path.exists():
        return path.read_bytes() or None  # an empty file remembers "this site has none"
    base = f"https://{host}/"
    async with httpx.AsyncClient(
        timeout=8, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 MacDeck"}
    ) as client:
        candidates = []
        try:
            page = await client.get(base)
            for tag in re.findall(r"<link[^>]+>", page.text[:200_000], re.I):
                if re.search(r'rel=["\'][^"\']*(apple-touch-icon|icon)', tag, re.I):
                    href = re.search(r'href=["\']([^"\']+)', tag)
                    if href:
                        big = "apple-touch" in tag.lower() or re.search(r"(180|192|512)", tag)
                        candidates.insert(0 if big else len(candidates), urljoin(str(page.url), href.group(1)))
        except httpx.HTTPError:
            pass
        candidates += [base + "apple-touch-icon.png", base + "favicon.ico"]
        for candidate in candidates[:6]:
            try:
                r = await client.get(candidate)
            except httpx.HTTPError:
                continue
            kind = r.headers.get("content-type", "")
            if r.status_code == 200 and kind.startswith("image/") and "svg" not in kind and len(r.content) > 200:
                path.write_bytes(r.content)
                return r.content
    path.write_bytes(b"")
    return None
