"""Asks GitHub for the latest release, only when the user selects the version. Downloads and installs nothing."""

import http.client
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass

from .about import APP_NAME, RELEASES_PAGE, REPOSITORY
from .web import ssl_context

LATEST_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
TIMEOUT = 10
UNREADABLE = f"GitHub sent an answer {APP_NAME} can't read. Try again later."


class UpdateError(Exception):
    """Its message is the finished text shown to the user."""


def parse_version(text: str) -> tuple[int, int, int] | None:
    found = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text.strip())
    return tuple(map(int, found.groups())) if found else None


def is_newer(latest: str, current: str) -> bool:
    a, b = parse_version(latest), parse_version(current)
    return bool(a and b and a > b)


@dataclass(frozen=True)
class UpdateInfo:
    current: str
    latest: str
    url: str
    notes: str

    @property
    def branch_build(self) -> bool:
        return bool(re.fullmatch(r"v?\d+\.\d+\.\d+-.+\.\d+", self.current))

    @property
    def dev_build(self) -> bool:
        return not self.branch_build and parse_version(self.current) is None

    @property
    def newer(self) -> bool:
        return is_newer(self.latest, self.current)

    @property
    def offer_page(self) -> bool:
        return self.branch_build or self.dev_build or self.newer


def parse_release(data, current: str) -> UpdateInfo:
    tag = data.get("tag_name") if isinstance(data, dict) else None
    if not isinstance(tag, str) or parse_version(tag) is None:
        raise UpdateError(UNREADABLE)
    url, notes = data.get("html_url"), data.get("body")
    return UpdateInfo(
        current=current,
        latest=tag,
        url=url if isinstance(url, str) and url.startswith("https://") else RELEASES_PAGE,
        notes=notes.strip() if isinstance(notes, str) else "",
    )


def check(current: str) -> UpdateInfo:
    request = urllib.request.Request(
        LATEST_URL,
        headers={"User-Agent": f"{APP_NAME}/{current.removeprefix('v')}", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT, context=ssl_context()) as reply:
            data = json.loads(reply.read(2_000_000))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise UpdateError(f"No {APP_NAME} releases are published yet.") from e
        if e.code in (403, 429):
            raise UpdateError("GitHub limits how often it can be checked. Try again in an hour.") from e
        raise UpdateError(f"GitHub answered with error {e.code}. Try again later.") from e
    except ValueError as e:
        raise UpdateError(UNREADABLE) from e
    except (OSError, http.client.HTTPException) as e:
        reason = getattr(e, "reason", None) or e
        raise UpdateError(f"Can't reach GitHub: {reason}. Check the internet connection.") from e
    return parse_release(data, current)


def summary(info: UpdateInfo) -> tuple[str, str]:
    if info.branch_build:
        return "This is a test build.", f"You are running {info.current}. The latest release is {info.latest}."
    if info.dev_build:
        return "This is a development build.", f"You are running {info.current}. The latest release is {info.latest}."
    if info.newer:
        return (
            f"{APP_NAME} {info.latest} is available.",
            f"You have {info.current}. Open the release page to download the new version.",
        )
    return f"{APP_NAME} is up to date.", f"{info.latest} is the latest release."
