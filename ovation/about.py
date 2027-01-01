"""The app's name, version, home on GitHub, and the address for reporting a problem."""

import platform
import sys
from urllib.parse import urlencode

from ._version import __version__

APP_NAME = "Ovation"
REPOSITORY = "TariqMK/Ovation"
VERSION = f"v{__version__}"
RELEASES_PAGE = f"https://github.com/{REPOSITORY}/releases"


def system_name() -> str:
    """The system as a person would say it, for example macOS 26.1."""
    if sys.platform == "darwin":
        return f"macOS {platform.mac_ver()[0]}"
    if sys.platform == "win32":
        return f"Windows {platform.release()}"
    try:
        return platform.freedesktop_os_release()["PRETTY_NAME"]
    except (OSError, KeyError):
        return f"Linux {platform.release()}"


def report_url(version: str, system: str) -> str:
    query = urlencode({"template": "bug.yml", "version": version, "os": system})
    return f"https://github.com/{REPOSITORY}/issues/new?{query}"
