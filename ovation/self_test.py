"""Opens the window out of sight, loads everything a build could be missing, and draws one image.

Prints "Ovation vX.Y.Z" last and returns 0, or says what's missing and returns 1.
"""

import io
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

from .about import APP_NAME, VERSION

LIMIT = 90  # seconds, before it gives up
PAGE = """(async()=>{const fonts=['400 20px Baskervville','500 20px Inter',...Object.values(FONTS).filter(Boolean).map(f=>`400 20px '${f[0]}'`)];
for(const f of fonts)if(!(await document.fonts.load(f)).length)throw 'Font missing: '+f;
const host=document.querySelector('#host'),list=['One','Two','Three','Four'].map(t=>({title:t,creator:'Self-test',note:'',r:2/3,img:null}));
for(const d of [...document.querySelectorAll('[data-d]')].map(b=>b.dataset.d)){await ovation.idle();const r=await render({d,size:'square',ground:'dark',num:true,head:'Self-test',list},host);if(r.err.length)throw r.err.join();
const b=await rasterise(host.querySelector('.page'));if(b.size<5000)throw 'The image is empty'}
const h=await fetch('/api/state');if(!h.ok)throw 'The app did not answer';return 'ok'})()"""


def say(text: str) -> None:
    if sys.stdout:
        print(text, flush=True)


def check_parts() -> None:
    """Files and native libraries a packaged build could leave out."""
    from PIL import Image

    from .server import STATIC
    from .web import ssl_context

    for name in ("index.html", "app.js", "app.css", "page.css", "engine.js", "raster.js", "icon.png", "tmdb.svg"):
        if not (STATIC / name).is_file():
            raise RuntimeError(f"Missing file: {name}")
    if getattr(sys, "frozen", False) and not (STATIC / "licences.txt").is_file():
        raise RuntimeError("Missing file: licences.txt")
    for kind in ("JPEG", "PNG", "WEBP"):
        out = io.BytesIO()
        Image.new("RGB", (40, 60), "#333").save(out, kind)
        Image.open(io.BytesIO(out.getvalue())).load()
    ssl_context()
    import send2trash  # noqa: F401 - only needs to load

    if sys.platform == "darwin":
        import AppKit  # noqa: F401 - only needs to load


def check_page(window, result: dict) -> None:
    try:
        if not window.events.loaded.wait(LIMIT):
            raise RuntimeError("The window did not load")
        end = time.monotonic() + LIMIT
        while not window.evaluate_js("!!document.documentElement.dataset.ready"):
            if time.monotonic() > end:
                raise RuntimeError("The page did not start")
            time.sleep(0.1)
        window.evaluate_js(f"window.selfTest=null;{PAGE}.then(v=>selfTest=v,e=>selfTest='Failed: '+e);0")
        while not (answer := window.evaluate_js("window.selfTest")):
            if time.monotonic() > end:
                raise RuntimeError("The test image was not drawn")
            time.sleep(0.1)
        if answer != "ok":
            raise RuntimeError(answer)
        result["ok"] = True
    except Exception as e:  # noqa: BLE001 - any failure is the result
        result["error"] = f"{type(e).__name__}: {e}"
    finally:
        window.destroy()


def run() -> int:
    from .window import open_window

    def give_up():
        say(f"{APP_NAME} self-test failed: no answer after {LIMIT} seconds")
        os._exit(1)

    timer = threading.Timer(LIMIT, give_up)
    timer.daemon = True
    timer.start()
    result: dict = {}
    try:
        check_parts()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            open_window(
                Path(folder),
                ready=lambda w: threading.Thread(target=check_page, args=(w, result), daemon=True).start(),
                hidden=True,
            )
    except Exception as e:  # noqa: BLE001 - any failure is the result
        result["error"] = f"{type(e).__name__}: {e}"
    timer.cancel()
    if not result.get("ok"):
        say(f"{APP_NAME} self-test failed: {result.get('error', 'the window closed early')}")
        return 1
    say(f"{APP_NAME} {VERSION}")
    return 0
