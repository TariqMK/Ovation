"""The app window, and the jobs only the desktop can do: dialogs, files, the browser and the clipboard."""

import logging
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

if sys.platform == "linux":
    os.environ["PYWEBVIEW_GUI"] = "qt"  # the web view that comes with the app
    os.environ["QT_API"] = "pyside6"
    # Keep Qt's drawing caches off the disk: they would go outside the data folder.
    os.environ["QT_DISABLE_SHADER_DISK_CACHE"] = os.environ["QSG_RHI_DISABLE_DISK_CACHE"] = "1"

import webview
from webview.menu import Menu, MenuAction, MenuSeparator
from werkzeug.serving import WSGIRequestHandler, make_server

from . import app_log, windows_menu
from .about import APP_NAME
from .server import STATIC, create_app
from .store import Store, StoreError, data_folder

log = logging.getLogger(__name__)


class Shell:
    can_copy = sys.platform == "darwin"
    files_name = {"darwin": "Finder", "win32": "File Explorer"}.get(sys.platform, "File Manager")
    trash_name = "Recycle Bin" if sys.platform == "win32" else "Trash"

    def __init__(self, log_file: Path | None = None):
        self.window = None
        self.log_file = log_file

    def _dialog(self, kind, **options):
        found = self.window.create_file_dialog(kind, **options)
        return (found if isinstance(found, str) else found[0]) if found else None

    def choose_file(self, name: str):
        return self._dialog(webview.FileDialog.SAVE, save_filename=name)

    def choose_folder(self):
        return self._dialog(webview.FileDialog.FOLDER)

    @staticmethod
    def reveal_command(path: Path):
        if sys.platform == "darwin":
            return ["open", "-R", str(path)]
        if sys.platform == "win32":
            return f'explorer /select,"{path}"'
        return ["xdg-open", str(path.parent)]

    def reveal(self, path: Path) -> bool:
        """Show a file in the file manager, without waiting for it."""
        try:
            subprocess.Popen(self.reveal_command(path), env=outside_env())
        except OSError:
            log.exception("The file manager didn't open")
            return False
        return True

    def open_page(self, url: str) -> bool:
        if sys.platform == "linux":
            try:
                subprocess.Popen(["xdg-open", url], env=outside_env())
            except OSError:
                log.exception("The browser didn't open")
                return False
            return True
        return webbrowser.open(url)

    def copy_image(self, png: bytes) -> bool:
        if not self.can_copy:
            return False
        from AppKit import NSPasteboard, NSPasteboardTypePNG
        from Foundation import NSData

        board = NSPasteboard.generalPasteboard()
        board.clearContents()
        return bool(board.setData_forType_(NSData.dataWithBytes_length_(png, len(png)), NSPasteboardTypePNG))


def outside_env() -> dict:
    """A packaged Linux app points programs at its own libraries. Other programs need the system's."""
    env = dict(os.environ)
    if getattr(sys, "frozen", False) and sys.platform == "linux":
        original = env.pop("LD_LIBRARY_PATH_ORIG", None)
        env.pop("LD_LIBRARY_PATH", None)
        if original:
            env["LD_LIBRARY_PATH"] = original
    return env


class Quiet(WSGIRequestHandler):
    """No request log: it would print the window's private address, and packaged apps have no console."""

    def log(self, type, message, *args):
        pass


def start_server(app):
    """Serve the page to this computer only.

    The port is opened here, not by the server: Python's server looks its own address up in DNS first.
    That goes on the network, and on macOS it holds an app opened from Finder before its window appears.
    """
    with socket.create_server(("127.0.0.1", 0), backlog=128) as door:
        server = make_server("127.0.0.1", 0, app, threaded=True, request_handler=Quiet, fd=door.fileno())
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.port}/?t={app.token}"


def menus(window) -> list[Menu]:
    def act(name):
        return lambda: window.evaluate_js(f"window.ovation && ovation.command('{name}')")

    settings = MenuAction("Settings…", act("settings"))
    file = [
        MenuAction("New List", act("new")),
        MenuAction("Duplicate List", act("duplicate")),
        MenuAction("Delete List", act("delete")),
        MenuSeparator(),
        MenuAction("Export…", act("export")),
    ]
    mac = sys.platform == "darwin"
    return [
        *([Menu("__app__", [settings])] if mac else []),
        Menu("File", file if mac else [*file, MenuSeparator(), settings]),
        Menu("Item", [MenuAction("Add Book, Film or TV Show", act("add"))]),
        Menu("Lists", [MenuAction("Show or Hide Lists", act("lists"))]),
        Menu("Help", [MenuAction("View Logs", act("logs")), MenuAction("Report a Problem…", act("report"))]),
    ]


def show_problem(message: str) -> None:
    text = message.replace("&", "&amp;").replace("<", "&lt;")
    webview.create_window(
        APP_NAME,
        html=f"<body style='font:15px/1.5 system-ui;padding:32px;color-scheme:light dark'>{text}",
        width=520,
        height=260,
    )
    webview.start()


def window_size() -> tuple[int, int]:
    """1440 x 900, or smaller to fit the main screen."""
    try:
        if sys.platform == "win32":
            import ctypes

            user = ctypes.windll.user32
            scale = user.GetDpiForSystem() / 96  # 1 until the app asks for real pixels, so this is right either way
            wide, high = user.GetSystemMetrics(0) / scale, user.GetSystemMetrics(1) / scale
        else:
            wide, high = webview.screens[0].width, webview.screens[0].height
    except Exception:
        log.exception("The screen couldn't be measured")
        return 1440, 900
    return fit(wide, high)


def fit(wide: float, high: float) -> tuple[int, int]:
    return min(1440, int(wide * 0.94)), min(900, int(high * 0.86))


def background() -> str:
    """The colour behind the page. On Linux the menu bar takes it too, so it has to match the system's look."""
    if sys.platform == "linux":
        from qtpy.QtWidgets import QApplication

        if app := QApplication.instance():
            return app.palette().window().color().name()
    return "#FFFFFF"


def open_window(folder: Path, ready=None, hidden=False, log_file: Path | None = None) -> None:
    """Show the window until it closes. ready(window) runs once it exists."""
    started = time.monotonic()
    shell = Shell(log_file)
    server, url = start_server(create_app(Store(folder), shell))
    width, height = window_size()
    least = (min(960, width), min(640, height))
    window = webview.create_window(
        APP_NAME, url, width=width, height=height, min_size=least, hidden=hidden, background_color=background()
    )
    shell.window = window
    window.events.loaded += lambda: log.info("Window loaded after %.1f s", time.monotonic() - started)
    if log_file:
        window.events.closing += app_log.end  # Quit on macOS ends the app without returning here
    options = {"icon": str(STATIC / "icon.png")} if sys.platform == "linux" else {}
    if sys.platform == "win32":
        options["storage_path"] = str(folder / "window")  # or WebView2 writes outside the data folder
        window.events.before_show += windows_menu.follow_system
    try:
        webview.start(ready, (window,) if ready else None, menu=menus(window), **options)
    finally:
        server.shutdown()


def run() -> None:
    folder = data_folder()
    try:
        Store(folder)  # checks the folder can be written to, before anything else
    except StoreError as e:
        show_problem(str(e))
        return
    log_file = app_log.start(folder)
    try:
        open_window(folder, log_file=log_file)
    finally:
        app_log.end()
