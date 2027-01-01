"""Finds books (Open Library), films and TV shows (TMDB). The only code that goes online."""

import http.client
import json
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from .web import ssl_context

BOOKS = "https://openlibrary.org"
BOOK_COVERS = "https://covers.openlibrary.org/b/id"
TMDB = "https://api.themoviedb.org/3"
TMDB_COVERS = "https://image.tmdb.org/t/p"
# What a cover address looks like inside Ovation: "ol:123" or "tmdb:/abc.jpg"
SOURCE = re.compile(r"ol:\d{1,12}|tmdb:/[\w-]{1,80}\.(?:jpg|png)", re.ASCII)
LIMIT = 15_000_000
FEW, MANY = 5, 20  # results from each search together, or from one alone. The page shows 4 of 5 and offers more
log = logging.getLogger(__name__)


class SearchError(Exception):
    """kind is offline, busy, key or missing."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


def _get(url: str, headers: dict | None = None) -> bytes:
    """Fetch an address. The log gets the site, the result and the time, never the address: it holds the search."""
    site, started = urllib.parse.urlsplit(url).hostname, time.monotonic()
    try:
        data = _fetch(url, headers)
    except SearchError as e:
        log.warning("%s: %s (%s) after %.1f s", site, e.kind, e.__cause__, time.monotonic() - started)
        raise
    log.info("%s: %d bytes in %.1f s", site, len(data), time.monotonic() - started)
    return data


def _fetch(url: str, headers: dict | None) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "DesktopListApp", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=15, context=ssl_context()) as reply:
            data = reply.read(LIMIT + 1)
    except urllib.error.HTTPError as e:
        raise SearchError({401: "key", 404: "missing"}.get(e.code, "busy")) from e
    except TimeoutError as e:
        raise SearchError("busy") from e
    except urllib.error.URLError as e:
        raise SearchError("busy" if isinstance(e.reason, TimeoutError) else "offline") from e
    except (OSError, http.client.HTTPException) as e:
        raise SearchError("busy") from e
    if len(data) > LIMIT:
        raise SearchError("missing")
    return data


def _json(url: str, headers: dict | None = None) -> dict:
    try:
        data = json.loads(_get(url, headers))
    except ValueError as e:
        raise SearchError("busy") from e
    if not isinstance(data, dict):
        raise SearchError("busy")
    return data


def _tmdb(path: str, key: str, **params) -> dict:
    """TMDB accepts a short API key in the address or a long token in a header."""
    headers = {}
    if len(key) > 60:
        headers["Authorization"] = f"Bearer {key}"
    else:
        params["api_key"] = key
    return _json(f"{TMDB}{path}?{urllib.parse.urlencode(params)}", headers)


def find_books(text: str, limit: int) -> list[dict]:
    query = urllib.parse.urlencode(
        {"q": text, "limit": limit, "fields": "key,title,author_name,first_publish_year,cover_i"}
    )
    found = []
    for d in _json(f"{BOOKS}/search.json?{query}").get("docs", []):
        if d.get("title") and re.fullmatch(r"/works/OL\d+W", d.get("key", "")):
            found.append(
                {
                    "source": d["key"],
                    "title": d["title"],
                    "creator": ", ".join((d.get("author_name") or [])[:2]),
                    "year": str(d.get("first_publish_year") or ""),
                    "type": "Book",
                    "image": f"ol:{d['cover_i']}" if (d.get("cover_i") or 0) > 0 else None,
                }
            )
    return found


def find_films(text: str, key: str, limit: int) -> list[dict]:
    found = []
    for d in _tmdb("/search/movie", key, query=text).get("results", [])[:limit]:
        if d.get("title") and d.get("id"):
            found.append(
                {
                    "source": f"/movie/{int(d['id'])}",
                    "title": d["title"],
                    "creator": "",
                    "year": (d.get("release_date") or "")[:4],
                    "type": "Film",
                    "image": f"tmdb:{d['poster_path']}" if d.get("poster_path") else None,
                }
            )
    return found


def find_shows(text: str, key: str, limit: int) -> list[dict]:
    found = []
    for d in _tmdb("/search/tv", key, query=text).get("results", [])[:limit]:
        if d.get("name") and d.get("id"):
            found.append(
                {
                    "source": f"/tv/{int(d['id'])}",
                    "title": d["name"],
                    "creator": "",
                    "year": (d.get("first_air_date") or "")[:4],
                    "type": "TV Show",
                    "image": f"tmdb:{d['poster_path']}" if d.get("poster_path") else None,
                }
            )
    return found


def search(text: str, key: str, only: str = "") -> dict:
    """Every search at once, or only books, films or shows. One failing doesn't hide the others' results."""
    limit = MANY if only else FEW
    jobs = {"books": lambda: find_books(text, limit)}
    if key:
        jobs["films"] = lambda: find_films(text, key, limit)
        jobs["shows"] = lambda: find_shows(text, key, limit)
    if only:
        jobs = {name: job for name, job in jobs.items() if name == only}
    out = {"books": [], "films": [], "shows": [], "errors": {}, "needs_key": not key}
    with ThreadPoolExecutor(3) as pool:
        running = {name: pool.submit(job) for name, job in jobs.items()}
        for name, job in running.items():
            try:
                out[name] = job.result()
            except SearchError as e:
                out["errors"][name] = e.kind
    return out


def creator(source: str, key: str) -> str:
    """A film's directors, or a TV show's creators. TMDB doesn't know the creators of every show."""
    if source.startswith("/tv/"):
        people = _tmdb(source, key).get("created_by") or []
    else:
        people = [c for c in _tmdb(f"{source}/credits", key).get("crew", []) if c.get("job") == "Director"]
    return ", ".join([p["name"] for p in people if p.get("name")][:2])


def other_covers(source: str, key: str) -> list[str]:
    """Covers of other editions, or other posters, for the cover picker."""
    if re.fullmatch(r"/works/OL\d+W", source):
        data = _json(f"{BOOKS}{source}/editions.json?limit=100")
        ids = [c for e in data.get("entries", []) for c in (e.get("covers") or [])]
        found = [f"ol:{c}" for c in ids if isinstance(c, int) and c > 0]
    elif re.fullmatch(r"/(movie|tv)/\d+", source) and key:
        data = _tmdb(f"{source}/images", key, include_image_language="en,null")
        found = [f"tmdb:{p.get('file_path')}" for p in data.get("posters", [])]
    else:
        found = []
    return [c for c in dict.fromkeys(found) if SOURCE.fullmatch(c)][:16]


def image(source: str, large: bool) -> bytes:
    if not SOURCE.fullmatch(source):
        raise SearchError("missing")
    kind, _, name = source.partition(":")
    if kind == "ol":
        return _get(f"{BOOK_COVERS}/{name}-{'L' if large else 'M'}.jpg?default=false")
    return _get(f"{TMDB_COVERS}/{'w780' if large else 'w185'}{name}")
