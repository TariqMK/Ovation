"""The local web server behind the window. It answers only this app, on this computer."""

import hmac
import logging
import re
import secrets
import time
from functools import lru_cache
from pathlib import Path

from flask import Flask, Response, abort, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from . import app_log, search, update_check
from .about import VERSION, report_url, system_name
from .store import COVER, Store, StoreError

log = logging.getLogger(__name__)
STATIC = Path(__file__).parent / "static"
# pywebview needs 'unsafe-eval' to talk to the page. Scripts still load only from the app.
POLICY = (
    "default-src 'none'; script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; form-action 'none'; "
    "base-uri 'none'; frame-ancestors 'none'"
)
PNG = b"\x89PNG\r\n\x1a\n"


def file_name(name: str, size: str) -> str:
    """A safe file name for an exported image."""
    words = re.sub(r"[^\w]+", "-", name.lower()).strip("-_")[:80].strip("-_")
    return f"{words or 'untitled'}-{size}.png"


def free_path(path: Path) -> Path:
    """Never replace a file the user didn't pick: add a number instead."""
    n, out = 2, path
    while out.exists():
        out = path.with_name(f"{path.stem}-{n}{path.suffix}")
        n += 1
    return out


def create_app(store: Store, shell) -> Flask:
    """shell opens dialogs, shows files and copies images. See window.py."""
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 60_000_000
    app.token = secrets.token_urlsafe(32)
    targets: dict[str, dict] = {}  # where the user chose to save, by export
    thumb = lru_cache(maxsize=200)(lambda source: search.image(source, large=False))

    @app.before_request
    def only_this_app():
        host = request.host.partition(":")[0]
        given = request.args.get("t", "") if request.path == "/" else request.cookies.get("ovation", "")
        if host != "127.0.0.1" or not hmac.compare_digest(given.encode(), app.token.encode()):
            abort(403)

    @app.after_request
    def headers(reply):
        reply.headers["Content-Security-Policy"] = POLICY
        reply.headers["X-Content-Type-Options"] = "nosniff"
        reply.headers["Referrer-Policy"] = "no-referrer"
        reply.headers.setdefault("Cache-Control", "no-store")
        return reply

    @app.errorhandler(StoreError)
    def store_error(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(search.SearchError)
    def search_error(e):
        return jsonify(error=e.kind), 502

    @app.errorhandler(Exception)
    def other_error(e):
        if isinstance(e, HTTPException):
            return jsonify(error=e.description), e.code
        log.exception("Request failed: %s", request.path)
        return jsonify(error="Something went wrong"), 500

    @app.get("/")
    def index():
        reply = send_from_directory(STATIC, "index.html")
        reply.set_cookie("ovation", app.token, httponly=True, samesite="Strict")
        return reply

    @app.get("/static/<path:name>")
    def static_file(name):
        return send_from_directory(STATIC, name)

    @app.get("/covers/<name>")
    def cover(name):
        if not COVER.fullmatch(name):
            abort(404)
        reply = send_from_directory(store.covers, name)
        reply.headers["Cache-Control"] = "private, max-age=31536000, immutable"
        return reply

    @app.get("/api/state")
    def state():
        lists = store.all_lists()
        return jsonify(
            lists=lists,
            notices=store.notices,
            last=store.setting("last_list"),
            film_key=bool(store.setting("tmdb_key")),
            version=VERSION,
            trash=shell.trash_name,
            native_copy=shell.can_copy,
            files=shell.files_name,
        )

    @app.put("/api/lists/<list_id>")
    def save(list_id):
        raw = request.get_json()
        if not isinstance(raw, dict):
            abort(400)
        store.save_list(list_id, raw)
        return jsonify(ok=True)

    @app.delete("/api/lists/<list_id>")
    def delete(list_id):
        store.delete_list(list_id)
        return jsonify(ok=True)

    @app.post("/api/lists/<list_id>/restore")
    def restore(list_id):
        store.restore_list(list_id)
        return jsonify(ok=True)

    @app.put("/api/settings")
    def settings():
        raw = request.get_json()
        for key in ("tmdb_key", "last_list"):
            if isinstance(raw.get(key), str):
                store.set_setting(key, raw[key].strip())
                if key == "tmdb_key":
                    log.info("TMDB key %s", "saved" if raw[key].strip() else "removed")
        return jsonify(ok=True)

    # Online

    @app.get("/api/search")
    def find():
        text = request.args.get("q", "").strip()[:200]
        only = request.args.get("in", "")
        if only not in ("", "books", "films", "shows"):
            abort(400)
        return jsonify(search.search(text, store.setting("tmdb_key"), only) if text else {})

    @app.get("/api/thumb")
    def thumbnail():
        return Response(
            thumb(request.args.get("src", "")),
            mimetype="image/jpeg",
            headers={"Cache-Control": "private, max-age=3600"},
        )

    @app.get("/api/creator")
    def who():
        source = request.args.get("source", "")
        key = store.setting("tmdb_key")
        if not key or not re.fullmatch(r"/(movie|tv)/\d+", source):
            return jsonify(creator="")
        return jsonify(creator=search.creator(source, key))

    @app.get("/api/editions")
    def editions():
        return jsonify(search.other_covers(request.args.get("source", ""), store.setting("tmdb_key")))

    @app.post("/api/covers/fetch")
    def fetch_cover():
        return jsonify(store.add_cover(search.image(request.get_json().get("src", ""), large=True)))

    @app.post("/api/covers")
    def upload_cover():
        return jsonify(store.add_cover(request.get_data()))

    # Export

    @app.post("/api/export/choose")
    def choose():
        """Ask where to save, before any image is drawn."""
        raw = request.get_json()
        sizes = [s for s in raw.get("sizes", []) if isinstance(s, str) and re.fullmatch(r"[a-z]{3,10}", s)]
        if not sizes:
            abort(400)
        names = {s: file_name(str(raw.get("name", "")), s) for s in sizes}
        if len(sizes) == 1:
            path = shell.choose_file(names[sizes[0]])
            if not path:
                return jsonify(cancelled=True)
            path = Path(path)
            files = {sizes[0]: path if path.suffix.lower() == ".png" else Path(f"{path}.png")}
        else:
            folder = shell.choose_folder()
            if not folder:
                return jsonify(cancelled=True)
            files = {s: free_path(Path(folder) / n) for s, n in names.items()}
        key = secrets.token_hex(8)
        targets.clear()
        targets[key] = {"files": files, "written": []}
        return jsonify(id=key)

    @app.post("/api/export/<key>/<size>")
    def write_image(key, size):
        target, data = targets.get(key), request.get_data()
        if not target or size not in target["files"] or not data.startswith(PNG):
            abort(400)
        path = target["files"][size]
        try:
            path.write_bytes(data)
        except OSError as e:
            log.exception("Export failed: %s", size)
            raise StoreError(f"{path.name} couldn't be saved. Check the folder and free space") from e
        target["written"].append(path)
        log.info("Exported %s: %d bytes", size, len(data))
        return jsonify(name=path.name)

    @app.post("/api/export/<key>/reveal")
    def reveal_export(key):
        target = targets.get(key)
        if not target or not target["written"]:
            abort(400)
        shell.reveal(target["written"][0])
        return jsonify(ok=True)

    @app.post("/api/copy")
    def copy():
        data = request.get_data()
        if not data.startswith(PNG) or not shell.copy_image(data):
            raise StoreError("The image couldn't be copied")
        return jsonify(ok=True)

    @app.post("/api/reveal-data")
    def reveal_data():
        shell.reveal(store.lists)
        return jsonify(ok=True)

    # Help

    page = {"release": update_check.RELEASES_PAGE}

    @app.post("/api/update")
    def update():
        started = time.monotonic()
        try:
            info = update_check.check(VERSION)
        except update_check.UpdateError as e:
            log.warning("Update check: %s (%.1f s)", e, time.monotonic() - started)
            return jsonify(title="Check for updates", detail=str(e), failed=True)
        title, detail = update_check.summary(info)
        log.info("Update check: %s (%.1f s)", title, time.monotonic() - started)
        page["release"] = info.url
        offer = info.offer_page
        return jsonify(
            title=title, detail=detail, offer=offer, notes=info.notes if offer else "", newer=info.newer, latest=info.latest
        )

    @app.post("/api/open/<what>")
    def open_page(what):
        """The page can only ask for these two addresses. It never supplies one."""
        urls = {"release": page["release"], "report": report_url(VERSION, system_name())}
        if what not in urls:
            abort(404)
        return jsonify(ok=bool(shell.open_page(urls[what])), url=urls[what])

    @app.post("/api/logs")
    def logs():
        app_log.flush()
        path = shell.log_file
        if path is None:
            raise StoreError("There is no log file")
        return jsonify(ok=path.exists() and shell.reveal(path), path=str(path))

    @app.post("/api/log")
    def page_error():
        log.error("In the window: %s", str(request.get_json().get("text", ""))[:3000])
        return jsonify(ok=True)

    @app.get("/api/licences")
    def licences():
        path = STATIC / "licences.txt"
        text = path.read_text(encoding="utf-8") if path.exists() else "The licences are collected when the app is built."
        return jsonify(text=text)

    return app
