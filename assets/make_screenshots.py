"""Retakes the README pictures from the real app, with invented titles and covers only.

Run: uv run --with playwright python assets/make_screenshots.py
The first time, get its browser too: uv run --with playwright playwright install chromium
It uses a temporary folder, never your own lists, and goes online for nothing.
"""

import base64
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ovation import search, server, window
from ovation.store import DESIGNS, Store

OUT = ROOT / "assets" / "screenshots"
VERSION = "v1.0.0"  # the version the pictures show: set it to the newest release
SIZE = {"width": 1280, "height": 800}
# Turns an SVG drawing into PNG bytes. hue gives the same cover in other colours, like another edition.
RASTER = """async([svg,w,h,hue])=>{const i=new Image();i.src='data:image/svg+xml,'+encodeURIComponent(
svg.replace('<svg ',`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" `));await i.decode();
const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.filter=`hue-rotate(${hue}deg)`;
g.drawImage(i,0,0,w,h);return c.toDataURL('image/png').split(',')[1]}"""
RESULTS = [  # what the sample search for "tide" finds
    ("Glass Tide", "Wren Aldous", "2019", "Book", "#12343b", "#e1b382"),
    ("The Tide Clock", "Imre Salloway", "2022", "Book", "#7a2e2e", "#f2e3c6"),
    ("Tidewater Radio", "", "2016", "Film", "#2b2d42", "#ef8354"),
    ("Low Tide, High Street", "", "2024", "Film", "#e8d8b4", "#234e52"),
    ("The Tide Office", "", "2023", "TV Show", "#3c4f3a", "#f0d9a0"),
    ("Spring Tide", "", "2025", "TV Show", "#8c4a5a", "#f6e7d8"),
]


def simple_cover(title: str, back: str, front: str) -> str:
    lines = "".join(
        f'<text x="40" y="{400 + i * 56}" font-size="50" font-family="Georgia,serif" fill="{front}">{w}</text>'
        for i, w in enumerate(title.split())
    )
    waves = "".join(
        f'<path d="M0 {170 + i * 34}Q100 {130 + i * 34} 200 {170 + i * 34}T400 {170 + i * 34}" fill="none" '
        f'stroke="{front}" stroke-width="5"/>'
        for i in range(5)
    )
    return f'<svg viewBox="0 0 400 600"><rect width="400" height="600" fill="{back}"/>{waves}{lines}</svg>'


def sample_data(page, store: Store) -> None:
    """Three lists of invented titles, and search replies that never leave this computer."""
    pictures: dict[str, bytes] = {}

    def draw(key: str, svg: str, ratio: float, hue: int = 0) -> None:
        size = [svg, 800, round(800 / ratio), hue]
        pictures[key] = base64.b64decode(page.evaluate(RASTER, size))

    page.evaluate("(()=>{" + (ROOT / "tests/fixtures/covers.js").read_text(encoding="utf-8") + ";window.ITEMS=items})()")
    items = []
    for n, d in enumerate(page.evaluate("ITEMS"), 1):
        draw(f"ol:{n}", d["svg"], d["r"])
        item = {"title": d["title"], "creator": d["creator"], "type": d["type"], "note": d.get("note", "")}
        items.append(item | {"id": f"item{n}", "source": f"/works/OL{n}W"} | store.add_cover(pictures[f"ol:{n}"]))
        if n == 1:
            for k, hue in enumerate((150, 210, 300), 101):
                draw(f"ol:{k}", d["svg"], d["r"], hue)
    later = [("The Lantern Keeper’s Year", "Found in November", "Book"), ("Paper Harbour", "Sunniva Crail", "Film")]
    items += [{"id": f"later{i}", "title": t, "creator": c, "type": k} for i, (t, c, k) in enumerate(later)]
    hits: dict = {"books": [], "films": [], "shows": [], "errors": {}, "needs_key": False}
    for n, (title, creator, year, kind, back, front) in enumerate(RESULTS, 201):
        draw(f"ol:{n}", simple_cover(title, back, front), 2 / 3)
        hit = {"source": f"/works/OL{n}W", "title": title, "creator": creator, "year": year, "type": kind}
        hits[{"Book": "books", "Film": "films", "TV Show": "shows"}[kind]].append(hit | {"image": f"ol:{n}"})

    search.search = lambda text, key, only: hits
    search.image = lambda source, large: pictures[source]
    search.other_covers = lambda source, key: ["ol:101", "ol:102", "ol:103"]
    films, books = ([i for i in items if i["type"] == k] for k in ("Film", "Book"))
    for name, made, chosen, design, ground in (
        ("My best of 2026", "2026-01-01", items, "headliner", "cover"),
        ("Films of the summer", "2025-06-01", films[:5], "full-house", "dark"),
        ("Books I lend to friends", "2024-03-01", books[:5], "full-house", "light"),
    ):
        look = {"name": name, "created": made, "items": chosen, "design": design, "ground": ground}
        store.save_list(made.replace("-", "").ljust(32, "0"), look)
    store.set_setting("tmdb_key", "sample")
    store.set_setting("last_list", "20260101".ljust(32, "0"))


def no_network(route) -> None:
    here = route.request.url.startswith(("http://127.0.0.1", "data:", "blob:"))
    route.continue_() if here else route.abort()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    server.VERSION = VERSION
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        exports = Path(tmp) / "exports"
        exports.mkdir()
        window.Shell.choose_folder = lambda self: str(exports)
        window.Shell.can_copy = True
        window.Shell.files_name = "the file manager"
        store = Store(Path(tmp) / "Ovation-data")
        running, url = window.start_server(server.create_app(store, window.Shell()))
        browser = p.chromium.launch()

        def show(theme: str):
            page = browser.new_context(viewport=SIZE, device_scale_factor=2, color_scheme=theme).new_page()
            page.route("**/*", no_network)
            page.goto(url)
            page.wait_for_function("document.documentElement.dataset.ready")
            # The same letters on every system, in place of each system's own font
            page.add_style_tag(content="body{font-family:Inter,sans-serif!important}")
            page.evaluate("ovation.idle()")
            return page

        sample_data(show("light"), store)
        for theme in ("light", "dark"):
            page = show(theme)

            def shoot(name: str, page=page, theme=theme) -> None:
                page.evaluate("ovation.idle()")
                time.sleep(0.4)
                page.screenshot(path=OUT / f"{name}-{theme}.png")

            shoot("list")
            page.fill("#q", "tide")
            page.wait_for_selector(".res")
            page.wait_for_load_state("networkidle")
            shoot("search")
            page.fill("#q", "")
            page.click("[data-a=edit]", force=True)
            page.click("[data-a=cover]")
            page.wait_for_function("document.querySelectorAll('.covers button').length>=4")
            page.wait_for_load_state("networkidle")
            shoot("covers")
            page.keyboard.press("Escape")
            page.click("[data-a=edit][aria-expanded=true]")
            page.click("#export")
            for size in ("square", "story", "wide"):
                page.click(f"[data-x={size}]")
            shoot("export")
            if theme == "light":
                page.click("[data-save]")
                page.wait_for_function("/images saved/.test(document.querySelector('#dlg').textContent)", timeout=60000)
            page.keyboard.press("Escape")

        # One list in every design, as the app saved them
        page = show("light")
        chosen = []
        for design in DESIGNS:
            page.click(f"[data-d={design}]")
            page.click("#export")
            before = set(exports.glob("*.png"))
            page.click("[data-x=square]")  # a second size, so the app asks for a folder
            page.click("[data-save]")
            page.wait_for_function("/images saved/.test(document.querySelector('#dlg').textContent)", timeout=60000)
            page.keyboard.press("Escape")
            chosen.append(next(f for f in set(exports.glob("*.png")) - before if "portrait" in f.stem))
        row = "".join(f'<img src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}">' for f in chosen)
        sheet = browser.new_context(viewport={"width": 1280, "height": 824}, device_scale_factor=2).new_page()
        sheet.set_content(f"<style>body{{margin:0;height:824px;display:grid;grid-template-columns:repeat(4,304px);gap:24px 21px;align-content:center;justify-content:center}}img{{width:304px;height:380px;border-radius:6px}}</style>{row}")
        sheet.wait_for_timeout(500)
        sheet.screenshot(path=OUT / "designs.png", omit_background=True)
        browser.close()
        running.shutdown()
    print("Saved", *sorted(f.name for f in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
