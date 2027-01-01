"""The log, the update check, problem reports and the self-test."""

import http.client
import io
import json
import logging
import socket
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from ovation import about, app_log, search, update_check, window
from ovation.server import create_app
from ovation.store import Store
from ovation.update_check import UpdateError, parse_release, summary


@pytest.fixture
def logs(tmp_path):
    """Logging as the app starts it, undone afterwards."""
    root, hooks = logging.getLogger(), (sys.excepthook, threading.excepthook)
    before = list(root.handlers)
    yield lambda: (app_log.start(tmp_path), app_log.flush(), (tmp_path / "Ovation.log").read_text())[-1]
    for h in [h for h in root.handlers if h not in before]:
        root.removeHandler(h)
        h.close()
    logging.captureWarnings(False)
    sys.excepthook, threading.excepthook = hooks


def test_log_keeps_the_newest_lines(tmp_path):
    handler = app_log.TrimmedFileHandler(tmp_path / "a.log", max_bytes=2000, keep_bytes=1000)
    for i in range(400):
        handler.emit(logging.LogRecord("x", logging.INFO, "", 0, f"line {i}", None, None))
    handler.close()
    lines = (tmp_path / "a.log").read_text().splitlines()
    assert lines[0] == "--- older entries removed ---"
    assert lines[-1] == "line 399"
    assert all(x.startswith("line ") for x in lines[1:])
    assert (tmp_path / "a.log").stat().st_size <= 2000


@pytest.mark.parametrize(
    ("home", "text", "want"),
    [
        ("/Users/sam", "in /Users/sam/Ovation-data", "in ~/Ovation-data"),
        (r"C:\Users\Sam", r"C:\users\sam\x and C:/Users/Sam/y", r"~\x and ~/y"),
        ("/Users/sam", "/Users/samantha/x", "/Users/samantha/x"),
    ],
)
def test_log_hides_the_home_folder(home, text, want):
    record = logging.LogRecord("ovation.store", logging.INFO, "", 0, text, None, None)
    assert app_log.Formatter(home).format(record).endswith(f"[store] {want}")


def test_log_header_and_crash_warning(logs, monkeypatch):
    monkeypatch.setattr(app_log, "VERSION", "v0.0.0-dev")
    first = logs()
    assert "Ovation v0.0.0-dev" in first
    assert "development" in first
    assert about.system_name() in first
    assert "did not close normally" not in first
    assert "did not close normally" in logs()


def test_unhandled_errors_are_logged(logs, tmp_path):
    logs()
    try:
        raise ValueError("main went wrong")
    except ValueError:
        sys.excepthook(*sys.exc_info())
    t = threading.Thread(target=lambda: 1 / 0)
    t.start()
    t.join()
    text = (tmp_path / "Ovation.log").read_text()
    assert "ValueError: main went wrong" in text
    assert "ZeroDivisionError" in text
    assert "Traceback" in text


def test_searches_never_reach_the_log(caplog, monkeypatch):
    caplog.set_level(logging.INFO)

    def down(*a, **k):
        raise urllib.error.URLError("no route")

    monkeypatch.setattr(search.urllib.request, "urlopen", down)
    search.search("private words", "k" * 32)
    assert "openlibrary.org: offline" in caplog.text
    assert "private" not in caplog.text
    assert "kkkk" not in caplog.text


# Update check


@pytest.mark.parametrize(
    ("latest", "current", "newer"),
    [("v0.10.0", "v0.9.0", True), ("v1.0.0", "v1.0.0", False), ("v1.0.0", "v0.0.0-dev", False), ("v2.0.0", "v1.0.0-x.1", False)],
)
def test_versions_compare_as_numbers(latest, current, newer):
    assert update_check.is_newer(latest, current) is newer


@pytest.mark.parametrize(
    ("current", "headline", "offer"),
    [
        ("v2.4.0", "Ovation v2.5.0 is available.", True),
        ("v2.5.0", "Ovation is up to date.", False),
        ("v0.0.0-dev", "This is a development build.", True),
        ("v2.6.0-new-sync.1", "This is a test build.", True),
    ],
)
def test_update_results(current, headline, offer):
    info = parse_release({"tag_name": "v2.5.0", "html_url": "https://github.com/x", "body": " Notes "}, current)
    assert summary(info)[0] == headline
    assert info.offer_page is offer
    assert info.notes == "Notes"


def test_only_secure_release_pages_open():
    assert parse_release({"tag_name": "v1.0.0", "html_url": "http://x"}, "v1.0.0").url == about.RELEASES_PAGE
    for bad in ([], {}, {"tag_name": "nightly"}):
        with pytest.raises(UpdateError, match="can't read"):
            parse_release(bad, "v1.0.0")


@pytest.mark.parametrize(
    ("error", "words"),
    [
        (urllib.error.HTTPError("", 404, "", http.client.HTTPMessage(), None), "No Ovation releases"),
        (urllib.error.HTTPError("", 403, "", http.client.HTTPMessage(), None), "Try again in an hour"),
        (urllib.error.HTTPError("", 500, "", http.client.HTTPMessage(), None), "error 500"),
        (urllib.error.URLError("no route"), "Can't reach GitHub: no route"),
        (TimeoutError("timed out"), "Can't reach GitHub: timed out"),
    ],
)
def test_update_errors_say_what_to_do(monkeypatch, error, words):
    def fail(*a, **k):
        raise error

    monkeypatch.setattr(update_check.urllib.request, "urlopen", fail)
    with pytest.raises(UpdateError, match=words):
        update_check.check("v1.0.0")


@pytest.mark.parametrize(("module", "call"), [(update_check, lambda: update_check.check("v1.0.0")), (search, lambda: search._get("https://x"))])
def test_every_request_checks_certificates_with_the_system(monkeypatch, module, call):
    import truststore

    seen = {}

    def fake(request, timeout, context):
        seen["context"] = context
        return io.BytesIO(json.dumps({"tag_name": "v1.0.0"}).encode())

    monkeypatch.setattr(module.urllib.request, "urlopen", fake)
    call()
    assert isinstance(seen["context"], truststore.SSLContext)
    assert seen["context"].verify_mode == ssl.CERT_REQUIRED
    assert seen["context"].check_hostname


# Help


def test_report_address_holds_only_version_and_system():
    url = about.report_url("v0.0.0-dev", "macOS 26.1")
    assert url.endswith("/Ovation/issues/new?template=bug.yml&version=v0.0.0-dev&os=macOS+26.1")


@pytest.mark.parametrize(
    ("system", "command"),
    [("darwin", ["open", "-R", "/d/Ovation.log"]), ("win32", 'explorer /select,"/d/Ovation.log"'), ("linux", ["xdg-open", "/d"])],
)
def test_view_logs_command(monkeypatch, system, command):
    monkeypatch.setattr(window.sys, "platform", system)
    got = window.Shell.reveal_command(Path("/d/Ovation.log"))
    assert (got.replace("\\", "/") if isinstance(got, str) else [g.replace("\\", "/") for g in got]) == command


@pytest.mark.parametrize(
    ("screen", "size"), [((2560, 1440), (1440, 900)), ((1280, 720), (1203, 619)), ((1512, 982), (1421, 844))]
)
def test_window_fits_the_screen(screen, size):
    assert window.fit(*screen) == size


def test_page_can_open_only_known_addresses(tmp_path, monkeypatch):
    opened = []
    shell = window.Shell(tmp_path / "missing.log")
    monkeypatch.setattr(shell, "open_page", lambda url: opened.append(url) or True)
    app = create_app(Store(tmp_path), shell)
    client = app.test_client()
    client.get(f"/?t={app.token}", base_url="http://127.0.0.1")

    def post(path):
        return client.post(path, base_url="http://127.0.0.1")

    assert post("/api/open/report").json["ok"]
    assert post("/api/open/elsewhere").status_code == 404
    assert len(opened) == 1
    assert post("/api/logs").json == {"ok": False, "path": str(tmp_path / "missing.log")}


def test_starting_never_looks_up_a_name(tmp_path, monkeypatch):
    """The lookup held the built macOS app before its window appeared, and it goes on the network."""

    def refuse(*a):
        raise AssertionError("looked up a name")

    for name in ("getfqdn", "gethostbyaddr", "gethostbyname"):
        monkeypatch.setattr(socket, name, refuse)
    server, url = window.start_server(create_app(Store(tmp_path), window.Shell()))
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=5) as reply:
            assert b"Ovation" in reply.read()
    finally:
        server.shutdown()
        server.server_close()


def test_self_test_passes_from_source():
    done = subprocess.run([sys.executable, "-m", "ovation", "--self-test"], capture_output=True, text=True, timeout=120, check=False)
    assert done.stdout.strip().splitlines()[-1:] == [f"Ovation {about.VERSION}"], done.stdout + done.stderr
    assert done.returncode == 0
