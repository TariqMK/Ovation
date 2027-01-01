"""Saves lists, covers and settings in one portable folder next to the app."""

import hashlib
import io
import json
import logging
import os
import re
import shutil
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps
from send2trash import send2trash

log = logging.getLogger(__name__)
SCHEMA = 1
MAX_ITEMS = 500
COVER_EDGE = 2000  # longest side of a saved cover, in pixels
ID = re.compile(r"[0-9a-f]{32}")
COVER = re.compile(r"[0-9a-f]{32}\.(jpg|png)")
DESIGNS = ("headliner", "full-house", "standing-room", "line-up", "box-seats", "programme", "grand-tier", "in-the-wings")
FONTS = ("original", "caslon", "fraunces", "instrument", "figtree", "outfit", "grotesk", "oswald", "courier")
GROUNDS = ("cover", "dark", "light")
SIZES = ("portrait", "tall", "square", "story", "pin", "wide")
TYPES = ("Book", "Film", "TV Show", "Other")

Image.MAX_IMAGE_PIXELS = 80_000_000


class StoreError(Exception):
    """A problem worth telling the user about, in words they can act on."""


def data_folder() -> Path:
    """Ovation-data, beside the app. From source, that is the project folder."""
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).resolve()
        bundle = next((p for p in exe.parents if p.suffix == ".app"), None)
        return (bundle or exe).parent / "Ovation-data"
    return Path(__file__).resolve().parent.parent / "Ovation-data"


def _text(value, limit: int) -> str:
    return value[:limit] if isinstance(value, str) else ""


def _pick(value, allowed: tuple) -> str:
    return value if value in allowed else allowed[0]


def clean_item(raw: dict) -> dict:
    ratio = raw.get("r")
    ok = isinstance(ratio, (int, float)) and not isinstance(ratio, bool)
    cover = raw.get("cover")
    return {
        "id": _text(raw.get("id"), 40) or uuid.uuid4().hex,
        "title": _text(raw.get("title"), 400),
        "creator": _text(raw.get("creator"), 400),
        "year": _text(raw.get("year"), 10),
        "type": _pick(raw.get("type"), TYPES),
        "note": _text(raw.get("note"), 600),
        "cover": cover if isinstance(cover, str) and COVER.fullmatch(cover) else None,
        "r": min(1.8, max(0.5, ratio)) if ok else 2 / 3,
        "source": _text(raw.get("source"), 80),
        "added": _text(raw.get("added"), 40) or now(),
    }


def clean_list(raw: dict, list_id: str) -> dict:
    """Keep only known fields with safe values, so a bad edit can't break the file."""
    items = raw.get("items")
    items = [clean_item(i) for i in items if isinstance(i, dict)] if isinstance(items, list) else []
    if len(items) > MAX_ITEMS:
        raise StoreError(f"A list can hold up to {MAX_ITEMS} items")
    top = raw.get("top")
    return {
        "schema_version": SCHEMA,
        "id": list_id,
        "name": _text(raw.get("name"), 300),
        "design": _pick(raw.get("design"), DESIGNS),
        "font": _pick(raw.get("font"), FONTS),
        "bare": raw["bare"] if isinstance(raw.get("bare"), bool) else None,  # None: as the design was drawn
        "ground": _pick(raw.get("ground"), GROUNDS),
        "size": _pick(raw.get("size"), SIZES),
        "nums": raw.get("nums") is not False,
        "top": min(10, max(3, top)) if type(top) is int else 10,
        "created": _text(raw.get("created"), 40) or now(),
        "items": items,
    }


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="microseconds")


class Store:
    def __init__(self, folder: Path):
        self.folder = folder
        self.lists = folder / "lists"
        self.covers = folder / "covers"
        self.settings_file = folder / "settings.json"
        self._lock = threading.RLock()
        self._deleted: dict[str, bytes] = {}
        self.notices: list[str] = []
        try:
            self.lists.mkdir(parents=True, exist_ok=True)
            self.covers.mkdir(exist_ok=True)
            probe = folder / f".write-test-{uuid.uuid4().hex}"
            probe.write_bytes(b"")
            probe.unlink()
        except OSError as e:
            if "AppTranslocation" in str(folder):
                raise StoreError(
                    "macOS is running Ovation from a temporary place, so it can't save your lists. "
                    "In Finder, move Ovation to your Applications folder, then open it again."
                ) from e
            raise StoreError(
                f"Ovation can't save in {folder.parent}. Move the app to a folder you can "
                "write to, such as your Applications or Documents folder, then open it again."
            ) from e
        self._settings = self._load_settings()

    def _write(self, path: Path, data: bytes) -> None:
        """Write beside the file, then swap, so a crash never leaves half a file."""
        tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with open(tmp, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        except OSError as e:
            tmp.unlink(missing_ok=True)
            log.exception("Couldn't write %s", path.name)
            raise StoreError("Your changes couldn't be saved. Check the disk isn't full") from e

    @staticmethod
    def _dump(data: dict) -> bytes:
        return json.dumps(data, ensure_ascii=False, indent=2).encode()

    # Lists

    def _path(self, list_id: str) -> Path:
        if not ID.fullmatch(list_id):
            raise StoreError("That list doesn't exist")
        return self.lists / f"{list_id}.json"

    def all_lists(self) -> list[dict]:
        """Every readable list, newest first. Unreadable files are left as they are."""
        found, self.notices = [], [n for n in self.notices if "settings" in n]
        for path in self.lists.glob("*.json"):
            if not ID.fullmatch(path.stem):
                continue
            try:
                raw = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
                    raise TypeError("not a list")
                if raw.get("schema_version", 0) > SCHEMA:
                    self.notices.append(
                        f"A list was made by a newer version of Ovation and wasn't opened: {path.name}"
                    )
                    continue
                found.append(clean_list(raw, path.stem))
            except (OSError, ValueError, TypeError, StoreError):
                log.exception("Couldn't read %s", path.name)
                self.notices.append(f"A list couldn't be read. The file is unchanged: {path.name}")
        log.info("Opened %d lists with %d items", len(found), sum(len(d["items"]) for d in found))
        return sorted(found, key=lambda d: d["created"], reverse=True)

    def save_list(self, list_id: str, raw: dict) -> dict:
        with self._lock:
            path = self._path(list_id)
            data = clean_list(raw, list_id)
            self._write(path, self._dump(data))
            return data

    def delete_list(self, list_id: str) -> None:
        """Move the list to the Trash and remember it, so Undo restores it exactly."""
        with self._lock:
            path = self._path(list_id)
            if not path.exists():
                return
            data = path.read_bytes()
            try:
                send2trash(str(path))
            except OSError as e:
                log.exception("Couldn't move %s to the Trash", path.name)
                raise StoreError("The list couldn't be moved to the Trash or Recycle Bin") from e
            self._deleted[list_id] = data
            log.info("List %s moved to the Trash", list_id)

    def restore_list(self, list_id: str) -> None:
        with self._lock:
            path, data = self._path(list_id), self._deleted.get(list_id)
            if data is None or path.exists():
                raise StoreError("That list can't be restored here. Look for it in the Trash or Recycle Bin")
            self._write(path, data)
            del self._deleted[list_id]

    # Covers

    def add_cover(self, data: bytes) -> dict:
        """Check and save an image. Returns its file name and its width over height."""
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.load()
                im = ImageOps.exif_transpose(im)
                alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
                im = im.convert("RGBA" if alpha else "RGB")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
            raise StoreError("That file isn't an image Ovation can read") from e
        if min(im.size) < 20:
            raise StoreError("That image is too small to use as a cover")
        im.thumbnail((COVER_EDGE, COVER_EDGE))
        out = io.BytesIO()
        if alpha:
            im.save(out, "PNG", optimize=True)
        else:
            im.save(out, "JPEG", quality=92, subsampling=0)
        data = out.getvalue()
        name = hashlib.sha256(data).hexdigest()[:32] + (".png" if alpha else ".jpg")
        path = self.covers / name
        if not path.exists():
            self._write(path, data)
        return {"cover": name, "r": min(1.8, max(0.5, im.width / im.height))}

    # Settings

    def _load_settings(self) -> dict:
        try:
            raw = json.loads(self.settings_file.read_text(encoding="utf-8-sig"))
            if not isinstance(raw, dict):
                raise TypeError("not settings")
            return raw
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, TypeError):
            stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
            copy = self.settings_file.with_name(f"settings.broken-{stamp}.json")
            try:
                shutil.copy2(self.settings_file, copy)
            except OSError as e:
                raise StoreError("The settings file can't be read or copied") from e
            log.warning("Settings couldn't be read and were reset. Copy: %s", copy.name)
            self.notices.append(f"Your settings couldn't be read, so they were reset. Copy kept: {copy.name}")
            return {}

    def setting(self, key: str) -> str:
        return _text(self._settings.get(key), 1000)

    def set_setting(self, key: str, value: str) -> None:
        with self._lock:
            self._settings = {**self._settings, "schema_version": SCHEMA, key: value}
            self._write(self.settings_file, self._dump(self._settings))
