"""Collects the licence of everything a build carries into ovation/static/licences.txt.

Run it just before PyInstaller, in the Python that builds the app: python scripts/make_licences.py
"""

import re
import sys
import sysconfig
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "ovation" / "static"
TEXT = re.compile(r"(^|/)(licen[cs]es?|copying|notice|authors)[^/]*$|/licenses/", re.IGNORECASE)

LGPL = ROOT / "assets" / "licences" / "LGPL-3.0.txt"  # it adds to the GPL, which is the first text in the file
QT_NOTE = "Qt and its web engine contain other open source parts: https://doc.qt.io/qt-6/licenses-used-in-qt.html"


def packages(name: str, seen: dict) -> dict:
    """The package and everything it needs on this system."""
    from packaging.requirements import Requirement

    key = re.sub(r"[-_.]+", "-", name).lower()
    if key in seen:
        return seen
    try:
        seen[key] = found = distribution(name)
    except PackageNotFoundError:
        return seen
    for line in found.requires or []:
        need = Requirement(line)
        if need.marker is None or need.marker.evaluate({"extra": ""}):
            packages(need.name, seen)
    return seen


def main() -> None:
    parts = [("Ovation", "GPL-3.0-or-later", (ROOT / "LICENSE").read_text(encoding="utf-8"))]
    python = [Path(sysconfig.get_path("stdlib")) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE.txt"]
    text = next((p.read_text(encoding="utf-8", errors="replace") for p in python if p.exists()), "See https://docs.python.org/3/license.html")
    parts.append((f"Python {sys.version.split()[0]}", "PSF-2.0", text))
    found = packages("ovation", {})
    found.pop("ovation", None)
    packages("pyinstaller", found)  # its loader starts every build
    for key in sorted(found):
        d = found[key]
        named = d.metadata.get("License-Expression") or d.metadata.get("License") or ""
        classifiers = [c.split(" :: ")[-1] for c in d.metadata.get_all("Classifier") or [] if c.startswith("License")]
        kind = named.splitlines()[0] if named and len(named) < 200 else ", ".join(classifiers) or "See below"
        files = [f for f in d.files or [] if TEXT.search(f.as_posix()) and f.suffix.lower() not in (".py", ".pyc")]
        texts = [p.read_text(encoding="utf-8", errors="replace").strip() for f in files if (p := Path(d.locate_file(f))).is_file()]
        home = d.metadata.get("Home-page") or next(iter(d.metadata.get_all("Project-URL") or []), "").split(", ")[-1]
        if not texts and "LGPL" in kind:
            texts = [f"Source code: {home}", QT_NOTE, LGPL.read_text(encoding="utf-8").strip()]
        parts.append((f"{d.metadata['Name']} {d.version}", kind, "\n\n".join(texts) or f"Licence text: {home}"))
    for font in sorted((STATIC / "fonts").glob("*-OFL.txt")):
        parts.append((f"{font.name.removesuffix('-OFL.txt')} (font)", "OFL-1.1", font.read_text(encoding="utf-8")))
    line = "=" * 40
    out = "\n\n".join(f"{line}\n{name}\n{kind}\n{line}\n\n{text.strip()}" for name, kind, text in parts)
    (STATIC / "licences.txt").write_text(out + "\n", encoding="utf-8")
    print(f"{len(parts)} licences: " + ", ".join(name for name, _, _ in parts))


if __name__ == "__main__":
    main()
