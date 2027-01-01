"""The Windows menu bar uses the app's own colours. How it looks can only be checked on Windows."""

import re
from pathlib import Path

import pytest

from ovation import windows_menu

CSS = (Path(windows_menu.__file__).parent / "static" / "app.css").read_text()


def tokens(block: str) -> dict:
    return {k: "#" + "".join(c * 2 for c in v) if len(v) == 3 else "#" + v for k, v in re.findall(r"--(\w+):#(\w+)", block)}


def light(colour: str) -> float:
    parts = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


@pytest.mark.parametrize(("ours", "start"), [(windows_menu.LIGHT, ":root{"), (windows_menu.DARK, "prefers-color-scheme:dark){:root{")])
def test_menu_colours_match_the_app(ours, start):
    css = tokens(CSS.split(start, 1)[1].split("}", 1)[0])
    assert {k: ours[k] for k in ("side", "raise", "tx")} == {k: css[k] for k in ("side", "raise", "tx")}


@pytest.mark.parametrize("ours", [windows_menu.LIGHT, windows_menu.DARK])
def test_menu_words_are_readable(ours):
    for behind in ("side", "raise", "hover"):
        low, high = sorted((light(ours["tx"]), light(ours[behind])))
        assert (high + 0.05) / (low + 0.05) >= 7


def test_a_menu_that_cannot_be_coloured_does_not_stop_the_app():
    class Window:
        native = None

    windows_menu.follow_system(Window())
