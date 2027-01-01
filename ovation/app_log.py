"""One log file, always on, that drops its oldest lines. Never holds titles, notes, searches or keys."""

import atexit
import faulthandler
import locale
import logging
import os
import platform
import re
import sys
import threading
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .about import APP_NAME, VERSION, system_name

ENDED = "Session ended"
log = logging.getLogger(__name__)


class TrimmedFileHandler(logging.FileHandler):
    """One log file that drops its oldest lines when it grows past max_bytes."""

    def __init__(self, path, max_bytes=1_000_000, keep_bytes=500_000):
        super().__init__(path, encoding="utf-8")
        self.max_bytes, self.keep_bytes = max_bytes, keep_bytes
        self._trim()

    def emit(self, record):
        super().emit(record)
        if self.stream and os.fstat(self.stream.fileno()).st_size > self.max_bytes:
            self._trim()

    def handleError(self, record):
        """A failure to log never disturbs the app."""

    def _trim(self):
        self.stream.close()
        path = Path(self.baseFilename)
        if path.stat().st_size > self.max_bytes:
            tail = path.read_bytes()[-self.keep_bytes :]
            tail = tail[tail.find(b"\n") + 1 :]
            path.write_bytes(b"--- older entries removed ---\n" + tail)
        self.stream = self._open()


class Formatter(logging.Formatter):
    def __init__(self, home: str | None = None):
        super().__init__()
        parts = [re.escape(p) for p in re.split(r"[\\/]+", home or str(Path.home())) if p]
        slash = r"[\\/]+"
        self.home = re.compile(f"(?:{slash})?" + slash.join(parts) + r"(?![\w.-])", re.IGNORECASE) if parts else None

    def format(self, record):
        when = datetime.fromtimestamp(record.created).astimezone()
        stamp = f"{when:%Y-%m-%d %H:%M:%S}.{int(record.msecs):03d} {when:%z}"
        text = f"{stamp[:-2]}:{stamp[-2:]} {record.levelname:<7} [{record.name.removeprefix('ovation.')}] {record.getMessage()}"
        if record.exc_info:
            text += "\n" + self.formatException(record.exc_info)
        return self.home.sub("~", text) if self.home else text


def _version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def _ended_badly(path: Path) -> bool:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    return bool(lines) and not lines[-1].endswith(ENDED)


def start(folder: Path) -> Path:
    """Start logging, write the session header and catch every unhandled error."""
    path = folder / f"{APP_NAME}.log"
    crashed = _ended_badly(path)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    try:
        handler = TrimmedFileHandler(path)
    except OSError:
        return path
    handler.setFormatter(Formatter())
    root.addHandler(handler)
    logging.captureWarnings(True)
    sys.excepthook = lambda *e: log.critical("Unhandled error", exc_info=e)
    threading.excepthook = lambda a: log.critical(
        "Unhandled error in a background thread", exc_info=(a.exc_type, a.exc_value, a.exc_traceback)
    )
    faulthandler.enable(open(path, "a", encoding="utf-8"))  # noqa: SIM115 - stays open until the app closes

    frozen = getattr(sys, "frozen", False)
    kind = "development" if VERSION.endswith("-dev") else "branch build" if "-" in VERSION else "release"
    log.info("-" * 60)
    log.info("%s %s, %s, %s", APP_NAME, VERSION, kind, "built app" if frozen else "run from source")
    log.info("%s, %s, Python %s, pywebview %s", system_name(), platform.machine(), platform.python_version(), _version("pywebview"))
    log.info("Language %s, data folder %s", locale.getlocale()[0] or "not set", folder)
    if crashed:
        log.warning("The previous session did not close normally")
    atexit.register(end)
    return path


_done = threading.Event()


def end() -> None:
    if not _done.is_set():
        _done.set()
        log.info(ENDED)
        flush()


def flush() -> None:
    for handler in logging.getLogger().handlers:
        handler.flush()
