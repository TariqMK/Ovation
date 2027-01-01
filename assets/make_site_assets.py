"""Refreshes the files in docs/ that are copied or drawn from the app: layout engine, fonts, icons, covers.

Run: uv run --with playwright python assets/make_site_assets.py
The first time, get its browser too: uv run --with playwright playwright install chromium
Needs a Mac, because the invented covers use fonts that come with macOS. Run it after engine.js, the icon or the
social card changes. It goes online for nothing.
"""

import base64
import shutil
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
STATIC = ROOT / "ovation" / "static"
WIDTH = 640  # pixels across each cover
HUES = (0, 150, 210, 300)  # 0 is the cover itself, the others stand in for other editions
DRAW = """async([svg,w,h,hue])=>{const i=new Image();i.src='data:image/svg+xml,'+encodeURIComponent(
svg.replace('<svg ',`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" `));await i.decode();
const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.filter=`hue-rotate(${hue}deg)`;
g.drawImage(i,0,0,w,h);return c.toDataURL('image/webp',.84).split(',')[1]}"""


def main() -> None:
    (DOCS / "fonts").mkdir(parents=True, exist_ok=True)
    (DOCS / "covers").mkdir(exist_ok=True)
    (DOCS / ".nojekyll").touch()
    shutil.copy(STATIC / "engine.js", DOCS / "engine.js")
    for font in (STATIC / "fonts").iterdir():
        shutil.copy(font, DOCS / "fonts" / font.name)
    shutil.copy(ROOT / "assets/icon/ovation.svg", DOCS / "icon.svg")
    shutil.copy(ROOT / "assets/social-card.png", DOCS / "social-card.png")
    icon = Image.open(ROOT / "assets/icon/ovation.png").convert("RGBA").resize((180, 180), Image.LANCZOS)
    icon.save(DOCS / "apple-touch-icon.png", optimize=True)
    Image.open(ROOT / "assets/screenshots/list-dark.png").convert("RGB").resize((1600, 1000), Image.LANCZOS).save(
        DOCS / "app.webp", quality=82
    )
    covers = (ROOT / "tests/fixtures/covers.js").read_text(encoding="utf-8")
    with sync_playwright() as p:
        page = p.chromium.launch().new_page()
        page.evaluate("(()=>{" + covers + ";window.ITEMS=items})()")
        for n, d in enumerate(page.evaluate("ITEMS.map(({svg,r})=>({svg,r}))"), 1):
            for k, hue in enumerate(HUES):
                data = page.evaluate(DRAW, [d["svg"], WIDTH, round(WIDTH / d["r"]), hue])
                (DOCS / "covers" / f"{n}-{k}.webp").write_bytes(base64.b64decode(data))
    total = sum(f.stat().st_size for f in DOCS.rglob("*") if f.is_file())
    print(f"docs/ is now {total / 1024:.0f} KB")


if __name__ == "__main__":
    main()
