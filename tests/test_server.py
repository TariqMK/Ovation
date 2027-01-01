"""The local server: who may use it, search results in plain data, and export."""

import io
import json
import urllib.error

import pytest
from PIL import Image

from ovation import search
from ovation.server import create_app, file_name
from ovation.store import Store

PNG = b"\x89PNG\r\n\x1a\nrest"


class FakeShell:
    trash_name = "Trash"
    can_copy = True
    files_name = "Finder"
    file = folder = copied = None

    def choose_file(self, name):
        return self.file

    def choose_folder(self):
        return self.folder

    def reveal(self, path):
        self.shown = path

    def copy_image(self, png):
        self.copied = png
        return True


@pytest.fixture
def shell():
    return FakeShell()


@pytest.fixture
def app(tmp_path, shell):
    return create_app(Store(tmp_path / "data"), shell)


@pytest.fixture
def page(app):
    client = app.test_client()
    assert client.get(f"/?t={app.token}", base_url="http://127.0.0.1").status_code == 200
    return lambda method, path, **k: client.open(path, method=method, base_url="http://127.0.0.1", **k)


def test_other_pages_and_hosts_are_refused(app):
    client = app.test_client()
    assert client.get("/api/state", base_url="http://127.0.0.1").status_code == 403
    assert client.get("/?t=wrong", base_url="http://127.0.0.1").status_code == 403
    client.get(f"/?t={app.token}", base_url="http://127.0.0.1")
    assert client.get("/api/state", base_url="http://evil.example").status_code == 403


def test_policy_keeps_the_window_connected(page):
    policy = page("GET", "/api/state").headers["Content-Security-Policy"]
    assert "'unsafe-eval'" in policy
    assert "connect-src 'self'" in policy


def test_key_is_never_sent_to_the_page(page):
    page("PUT", "/api/settings", json={"tmdb_key": " secret "})
    reply = page("GET", "/api/state")
    assert reply.json["film_key"] is True
    assert b"secret" not in reply.data


def test_book_results(page, monkeypatch):
    docs = [
        {"key": "/works/OL1W", "title": "A Salt Garden", "author_name": ["W. Oduya"], "first_publish_year": 2019, "cover_i": 7},
        {"key": "/works/OL2W", "title": "Coverless"},
        {"title": "No key"},
    ]
    monkeypatch.setattr(search, "_get", lambda url, headers=None: json.dumps({"docs": docs}).encode())
    found = page("GET", "/api/search?q=salt").json
    assert [(b["title"], b["image"]) for b in found["books"]] == [("A Salt Garden", "ol:7"), ("Coverless", None)]
    assert found["needs_key"] is True


def test_one_source_failing_keeps_the_other(page, monkeypatch):
    page("PUT", "/api/settings", json={"tmdb_key": "k"})

    def fake(url, headers=None):
        if "openlibrary" in url:
            raise search.SearchError("busy")
        return json.dumps({"results": [{"id": 5, "title": "Night Ferry", "release_date": "2026-02-01"}]}).encode()

    monkeypatch.setattr(search, "_get", fake)
    found = page("GET", "/api/search?q=night").json
    assert found["errors"] == {"books": "busy"}
    assert found["films"][0]["year"] == "2026"


def test_no_connection_is_named(monkeypatch):
    def down(*a, **k):
        raise urllib.error.URLError("no route")

    monkeypatch.setattr(search.urllib.request, "urlopen", down)
    assert search.search("salt", "")["errors"] == {"books": "offline"}


@pytest.mark.parametrize("source", ["http://evil.example/x", "ol:1/../2", "tmdb:/../x.jpg", ""])
def test_covers_come_only_from_the_two_sources(source):
    with pytest.raises(search.SearchError):
        search.image(source, large=True)


def test_fetched_cover_is_saved(page, monkeypatch):
    out = io.BytesIO()
    Image.new("RGB", (200, 300)).save(out, "JPEG")
    monkeypatch.setattr(search, "_get", lambda url, headers=None: out.getvalue())
    made = page("POST", "/api/covers/fetch", json={"src": "ol:7"}).json
    assert page("GET", f"/covers/{made['cover']}").mimetype == "image/jpeg"


def test_export_several_never_replaces_files(page, shell, tmp_path):
    shell.folder = str(tmp_path)
    (tmp_path / "best-of-2026-story.png").write_bytes(b"mine")
    key = page("POST", "/api/export/choose", json={"name": "Best of 2026", "sizes": ["story", "square"]}).json["id"]
    assert page("POST", f"/api/export/{key}/story", data=PNG).json["name"] == "best-of-2026-story-2.png"
    assert (tmp_path / "best-of-2026-story.png").read_bytes() == b"mine"
    assert page("POST", f"/api/export/{key}/pin", data=PNG).status_code == 400
    assert page("POST", f"/api/export/{key}/square", data=b"no").status_code == 400


def test_export_one_and_cancel(page, shell, tmp_path):
    body = {"name": "x", "sizes": ["story"]}
    assert page("POST", "/api/export/choose", json=body).json == {"cancelled": True}
    shell.file = str(tmp_path / "v1.5 best")
    key = page("POST", "/api/export/choose", json=body).json["id"]
    assert page("POST", f"/api/export/{key}/story", data=PNG).json["name"] == "v1.5 best.png"


def test_file_names():
    assert file_name("My best: 2026 / films?", "pin") == "my-best-2026-films-pin.png"
    assert file_name("سال", "pin") == "سال-pin.png"
    assert file_name("../..", "pin") == "untitled-pin.png"
