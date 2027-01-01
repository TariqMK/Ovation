"""Draws the app icon in every format (svg, png, ico, icns, and the Linux window's copy), the README banner and the social card.

Run on a Mac: uv run --with playwright python assets/make_assets.py
The banner and card use the Mac's own fonts, so other systems, or a run without Playwright, leave them as they are.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "icon"
STATIC = Path(__file__).resolve().parent.parent / "ovation" / "static"
COPPER, DARK, LIGHT, DEEP = "#e9a46c", "#19191b", "#ededee", "#c27c45"  # from the app, and a deeper copper
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
PIVOT = (512, 820)  # the covers fan out from here
# Three covers in a fan, number 1 in front. left, top, right, bottom, radius, colour, angle.
# The user chose this exact drawing for every size. Don't add to it.
SHAPES = [
    (100, 100, 924, 924, 184, COPPER, 0),
    (392, 300, 632, 660, 26, DEEP, -24),
    (392, 300, 632, 660, 26, LIGHT, 24),
    (392, 300, 632, 660, 26, DARK, 0),
]


def draw(size: int, small: bool = False) -> Image.Image:
    """Window and Windows icons fill the whole square. The Mac icon keeps its margin."""
    k = 8 if size <= 64 else 4
    x0, y0, span = (100, 100, 824) if small else (0, 0, 1024)
    z = size * k / span
    im = Image.new("RGBA", (size * k, size * k))
    for left, top, right, bottom, radius, colour, angle in SHAPES:
        layer = Image.new("RGBA", im.size, colour)
        mask = Image.new("L", im.size)
        box = [round((left - x0) * z), round((top - y0) * z), round((right - x0) * z) - 1, round((bottom - y0) * z) - 1]
        ImageDraw.Draw(mask).rounded_rectangle(box, radius * z, 255)
        if angle:
            centre = ((PIVOT[0] - x0) * z, (PIVOT[1] - y0) * z)
            mask = mask.rotate(-angle, Image.Resampling.BICUBIC, center=centre)
        im.paste(layer, (0, 0), mask)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def svg() -> str:
    body = "".join(
        f'<rect x="{a}" y="{b}" width="{c - a}" height="{d - b}" rx="{r}" fill="{f}"'
        + (f' transform="rotate({t} {PIVOT[0]} {PIVOT[1]})"/>' if t else "/>")
        for a, b, c, d, r, f, t in SHAPES
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">{body}</svg>\n'


TAGLINE = "Your favourites, in one finished image."
BANNER = """<meta charset="utf-8"><style>
*{margin:0;box-sizing:border-box}body{background:transparent}
.b{width:1280px;height:320px;border-radius:24px;background:#19191b;border:1px solid #343438;display:flex;
align-items:center;justify-content:center;gap:48px;color:#ededee}.b svg{flex:none;display:block}
h1{font:600 96px/104px -apple-system,system-ui;letter-spacing:-2px}
p{font:400 24px/32px ui-monospace,'SF Mono',Menlo,monospace;color:#a6a6ac;margin-top:10px}
</style><div class="b">ICON<div><h1>Ovation</h1><p>TAGLINE</p></div></div>"""

# The standard social card: everything at least 80 px inside each edge, icon and name centred as one block.
CARD = """<meta charset="utf-8"><style>*{margin:0}svg{display:block}
#n{font:600 112px -apple-system,system-ui;letter-spacing:-1.2px;fill:#ededee}
.m{font-family:ui-monospace,'SF Mono',Menlo,monospace;text-anchor:middle}</style>
<svg width="1280" height="640"><rect width="1280" height="640" fill="#19191b"/>
<g id="i">ICON</g><text id="n" y="273.5">Ovation</text>
<text class="m" x="640" y="420" font-size="34" fill="#a6a6ac">TAGLINE</text>
<text class="m" x="640" y="476" font-size="24" fill="#96969c">Windows · macOS · Linux</text></svg>
<script>const n=document.querySelector('#n'),left=(1280-208-n.getComputedTextLength())/2;
n.setAttribute('x',left+204);document.querySelector('#i').setAttribute('transform',`translate(${left} 150)`)</script>"""


def pictures() -> None:
    """The banner, 1280 x 320 at twice the size so it stays sharp, and the social card, 1280 x 640."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sync_playwright = None
    if sys.platform != "darwin" or not sync_playwright:
        print("The banner and social card were not redrawn: they need a Mac and Playwright")
        return
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, html, height, scale, size in (("banner", BANNER, 320, 2, 176), ("social-card", CARD, 640, 1, 168)):
            icon = svg().replace('viewBox="0 0 1024 1024"', f'viewBox="100 100 824 824" width="{size}" height="{size}"')
            page = browser.new_page(viewport={"width": 1280, "height": height}, device_scale_factor=scale)
            page.set_content(html.replace("ICON", icon).replace("TAGLINE", TAGLINE))
            page.screenshot(path=OUT.parent / f"{name}.png", omit_background=True)
        browser.close()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "ovation.svg").write_text(svg())
    big = draw(1024)
    big.save(OUT / "ovation.png")
    draw(256, small=True).save(STATIC / "icon.png")
    icons = [draw(s, small=True) for s in SIZES]
    icons[-1].save(OUT / "ovation.ico", sizes=[(s, s) for s in SIZES], append_images=icons[:-1])
    big.save(OUT / "ovation.icns", append_images=[draw(s) for s in (16, 32, 64, 128, 256, 512)])

    pictures()


if __name__ == "__main__":
    main()
