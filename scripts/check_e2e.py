"""Opens the real window with invented data and uses it like a person would.

Run: .venv/bin/python scripts/check_e2e.py [folder for the exported images]
Quicker, in separate windows at the same time: --steps [NAME ...] does all but the layouts and saves images of
those designs, --layouts NAME ... draws only those designs.
Your own lists are never touched: it works in a temporary folder and goes online for nothing.
"""

import io
import json
import sys
import tempfile
import threading
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ovation import search, store, window

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
DESIGNS = store.DESIGNS
results: list[tuple[bool, str]] = []
offline = tmdb_down = False

HELPERS = """
window.T={q:s=>document.querySelector(s),a:s=>[...document.querySelectorAll(s)],w:ms=>new Promise(r=>setTimeout(r,ms)),
 async until(f,n=120){for(let i=0;i<n;i++){if(f())return true;await T.w(50)}return false},
 type(e,v){e.focus();e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},
 key(e,k,x={}){e.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true,cancelable:true,...x}))},
 ptr(e,t,x,y){e.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,clientX:x,clientY:y,button:0}))},
 titles:()=>T.a('.row[data-id] b').map(b=>b.textContent),
 async add(q){T.type(T.q('#q'),q);await T.until(()=>T.q('.res:not(:disabled)'));T.key(T.q('#q'),'Enter');await T.until(()=>!T.a('.row small').some(s=>/Getting/.test(s.textContent)))}};
"""


def check(name: str, ok) -> None:
    results.append((bool(ok), name))
    print(("pass " if ok else "FAIL ") + name, flush=True)


def js(win, code: str, wait: float = 60):
    """Run async code in the page and return its result."""
    key = f"r{time.monotonic_ns()}"
    win.evaluate_js(
        f"window.{key}=null;(async()=>{{{code}}})().then(v=>window.{key}={{v}},e=>window.{key}={{e:String(e)+(e.stack||'')}});0"
    )
    end = time.monotonic() + wait
    while time.monotonic() < end:
        got = win.evaluate_js(f"window.{key}&&JSON.stringify(window.{key})")
        if got:
            got = json.loads(got)
            if "e" in got:
                raise RuntimeError(got["e"])
            return got.get("v")
        time.sleep(0.03)
    raise TimeoutError(code[:120])


def fake_get(url, headers=None):
    if offline:
        raise search.SearchError("offline")
    if "themoviedb" in url:
        path = url.split("/3")[1].split("?")[0]
        if tmdb_down:
            raise search.SearchError("busy")
        hit = {"id": 77, "title": "Brass Lighthouse", "name": "Brass Lighthouse", "poster_path": "/b9.jpg"}
        posters = [{"file_path": "/b9.jpg"}, {"file_path": "/b8.jpg"}]
        crew = [{"job": "Director", "name": "Film Director"}]
        hits = [hit | {"id": 77 + i} for i in range(12 if "Many" in url else 1)]
        return json.dumps({"results": hits} if "/search/" in path else {"created_by": [{"name": "Show Maker"}], "posters": posters, "crew": crew}).encode()
    if "search.json" in url:
        word = url.split("q=")[1].split("&")[0].replace("+", " ")
        n = sum(map(ord, word))
        return json.dumps(
            {"docs": [{"key": f"/works/OL{n}W", "title": word, "author_name": ["Ines Marrow"], "cover_i": n}]}
        ).encode()
    if "editions.json" in url:
        return json.dumps({"entries": [{"covers": [501, 502]}, {"covers": [-1]}]}).encode()
    n = int("".join(c for c in (url.split("/id/")[1].split("-")[0] if "/id/" in url else url.split("/")[-1]) if c.isdigit()))
    out = io.BytesIO()
    Image.new("RGB", (400, 600), (n * 37 % 255, n * 71 % 255, n * 13 % 255)).save(out, "JPEG")
    return out.getvalue()


def steps(win, folder: Path, out: Path, designs) -> None:
    global offline, tmdb_down
    ready = "return await T.until(()=>document.documentElement.dataset.ready)"
    win.evaluate_js(HELPERS + "0")
    check("window opens", js(win, ready))

    def saved():
        js(win, "await ovation.settled()")
        return [json.loads(p.read_text()) for p in sorted((folder / "lists").glob("*.json"))]

    check("empty app writes no list", not saved())
    js(win, "T.type(T.q('#title'),'My best of 2026')")
    words = ["Salt Garden", "Night Ferry", "Small Weather", "Tin Moon", "Orchard Ledger", "Nine Rooms", "Kestrel"]
    words += ["Halogen", "Marguerite", "Glass Tide", "Late Harbour", "Paper Lantern"]
    for w in words:
        js(win, f"await T.add({w!r})")
    got = saved()
    check("12 searched items saved to disk", len(got) == 1 and [i["title"] for i in got[0]["items"]] == words)
    check("covers saved to disk", all((folder / "covers" / i["cover"]).exists() for i in got[0]["items"]))
    js(win, "await ovation.idle()")
    check("image uses the top 10", js(win, "return T.a('.view .cover').length") == 10)
    check("divider before item 11", js(win, "return T.q('.rest').nextElementSibling.querySelector('b').textContent") == "Late Harbour")
    js(win, "T.type(T.q('#q'),'salt garden');await T.w(600)")
    js(win, "T.type(T.q('#q'),'Salt Garden');await T.until(()=>T.q('.res'))")
    check("item already in the list is marked", js(win, "return !!T.q('.res:disabled')"))
    offline = True
    js(win, "T.type(T.q('#q'),'Anything else');await T.until(()=>/No connection/.test(T.q('.pop').textContent))")
    check("no connection is explained", "No connection" in js(win, "return T.q('.pop').textContent"))
    js(win, "T.key(T.q('#q'),'Enter');T.type(T.q('[data-f=creator]'),'By hand');T.q('[data-a=edit][aria-expanded=true]').click()")
    offline = False
    check("added by hand while offline", saved()[0]["items"][-1]["creator"] == "By hand")

    # Order
    js(
        win,
        """T.q('.rows').scrollTop=0;const r=T.a('.row[data-id] .r'),p=i=>{const q=r[i].getBoundingClientRect();return[q.left+150,q.top+q.height*.3]};
        const[x,y]=p(0),[,y2]=p(3);T.ptr(r[0],'pointerdown',x,y);T.ptr(window,'pointermove',x,y+20);T.ptr(window,'pointermove',x,y2);await T.w(60);T.ptr(window,'pointerup',x,y2)""",
    )
    order = [i["title"] for i in saved()[0]["items"]]
    check("drag moves number 1 to 3", order[:4] == ["Night Ferry", "Small Weather", "Salt Garden", "Tin Moon"])
    js(win, "await T.w(20);T.q('#undo').click()")
    check("undo is saved too", saved()[0]["items"][0]["title"] == "Salt Garden")
    js(win, "T.key(T.q('.grip'),'ArrowDown')")
    check("arrow key moves an item", saved()[0]["items"][1]["title"] == "Salt Garden")
    js(win, "T.q('#undo').click();T.q('[data-t=\"-1\"]').click();await ovation.idle()")
    check("fewer items on the image", js(win, "return T.a('.view .cover').length") == 9 and saved()[0]["top"] == 9)
    js(win, "T.q('[data-t=\"1\"]').click()")

    # Covers
    js(win, "T.q('[data-a=edit]').click();T.q('[data-a=cover]').click();await T.until(()=>T.a('.covers button').length==4)")
    before = saved()[0]["items"][0]["cover"]
    js(win, "T.a('.covers button')[2].click();T.q('[data-usecover]').click();await T.until(()=>!T.q('#dlg').open)")
    check("another edition's cover is used", saved()[0]["items"][0]["cover"] not in (None, before))
    js(
        win,
        """T.q('[data-a=cover]').click();const c=document.createElement('canvas');c.width=300;c.height=300;const g=c.getContext('2d');g.fillStyle='#c33';g.fillRect(0,0,300,300);
        const b=await new Promise(r=>c.toBlob(r)),d=new DataTransfer();d.items.add(new File([b],'mine.png',{type:'image/png'}));
        document.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}));await T.until(()=>/Yours/.test(T.q('.covers').textContent));T.q('[data-usecover]').click();await T.until(()=>!T.q('#dlg').open)""",
    )
    check("own image dropped in as a cover", saved()[0]["items"][0]["r"] == 1)
    js(win, "T.q('#undo').click();T.q('#undo').click()")

    # Export
    for design, ground in zip(designs, ("cover", "light", "dark") * 3, strict=False):
        js(win, f"T.q('[data-d={design}]').click();T.q('[data-g={ground}]').click();T.type(T.q('#title'),'{design} 2026');T.q('#export').click()")
        js(win, "for(const b of T.a('[data-x]'))if(b.getAttribute('aria-checked')!='true')T.q(`[data-x=${b.dataset.x}]`).click()")
        js(win, "T.q('[data-save]').click();if(!await T.until(()=>/images saved/.test(T.q('#dlg').textContent),600))throw T.q('#dlg').textContent;T.q('[data-close]').click()")
        sizes = {p.stem.split("-")[-1]: Image.open(p).size for p in out.glob(f"{design}-2026-*.png")}
        want = {"portrait": (1080, 1350), "tall": (1080, 1440), "square": (1080, 1080)}
        want |= {"story": (1080, 1920), "pin": (1000, 1500), "wide": (1920, 1080)}
        check(f"{design}: six images at the right sizes", sizes == want)

    # Fonts and covers only
    js(win, "T.q('[data-d=grand-tier]').click();T.q('[data-f=oswald]').click();await ovation.idle()")
    look = js(win, "return [getComputedStyle(T.q('.view .ser')).fontFamily,document.activeElement.dataset.f,T.a('.view [data-t]').length>0]")
    check("a font changes the image and is saved", "Oswald" in look[0] and look[1:] == ["oswald", True] and saved()[0]["font"] == "oswald")
    check("each font is drawn with its own letters", js(win, "const w=[];for(const f of Object.keys(FONTS)){T.q(`.fonts [data-f=${f}]`).click();await ovation.idle();const r=document.createRange();r.selectNodeContents(T.q('.view .h1'));w.push(r.getBoundingClientRect().width)}T.q('[data-f=original]').click();return new Set(w).size") == 9)
    js(win, "T.q('[data-b]').click();await ovation.idle()")
    check("covers only removes every word", js(win, "return [T.a('.view [data-t]').length,T.a('.view .cover').length,!!T.q('[data-n]')]") == [0, 10, False] and saved()[0]["bare"] is True)
    js(win, "T.q('#undo').click();await ovation.idle()")
    check("undo brings the words back", js(win, "return T.a('.view [data-t]').length") > 0)

    # Lists
    js(win, "T.q('[data-m=duplicate]').click()")
    check("duplicate is saved", len(saved()) == 2)
    js(win, "T.q('[data-m=delete]').click();await T.until(()=>/Trash|Recycle/.test(T.q('.toast').textContent))")
    check("delete goes to the Trash", len(saved()) == 1 and len(trash) == 1)
    js(win, "T.q('.toast button').click();await T.until(()=>T.a('[data-l]').length==2)")
    check("undo delete", len(saved()) == 2)
    js(win, "T.type(T.q('#title'),'Typed just before closing')")
    js(win, "await ovation.settled()")
    titles = js(win, "return T.titles()")
    win.evaluate_js("location.reload()")
    time.sleep(1)
    win.evaluate_js(HELPERS + "0")
    js(win, ready)
    check("reopening shows the same list", js(win, "return T.q('#title').value") == "Typed just before closing" and js(win, "return T.titles()") == titles)

    # Settings and looks
    js(win, "T.q('#set').click();T.type(T.q('#key'),'abc');T.q('[data-key-save]').click();await T.until(()=>/Key saved/.test(T.q('#keymsg').textContent));T.q('[data-key-remove]').click();await T.until(()=>/removed/.test(T.q('#keymsg').textContent));T.q('[data-close]').click()")
    check("film key saved and removed", json.loads((folder / "settings.json").read_text())["tmdb_key"] == "")

    # TV shows
    js(win, "T.q('#set').click();T.type(T.q('#key'),'abc');T.q('[data-key-save]').click();await T.until(()=>/Key saved/.test(T.q('#keymsg').textContent));T.q('[data-close]').click()")
    js(win, "T.type(T.q('#q'),'Brass');await T.until(()=>T.a('.res').length==3)")
    heads = js(win, "return T.a('.pop h3').map(h=>h.textContent)")
    check("books, films and TV shows are found", heads == ["Books from Open Library", "Films from TMDB", "TV shows from TMDB"])
    js(win, "T.a('.res')[2].click();await T.w(50);await T.until(()=>!T.a('.row small').some(s=>/Getting/.test(s.textContent)))")
    show = next((i for each in saved() for i in each["items"] if i["source"] == "/tv/77"), {})
    check("TV show saved with its creator and cover", show.get("type") == "TV Show" and show["creator"] == "Show Maker" and show["cover"])
    js(win, "const r=T.a('.row[data-id]').pop();r.querySelector('[data-a=edit]').click()")
    check("type shown in the editor", js(win, "return T.q('[data-f=type]').value") == "TV Show")
    js(win, "T.q('[data-a=cover]').click();await T.until(()=>!/Looking/.test(T.q('#dlg').textContent))")
    check("other posters offered for a TV show", js(win, "return T.a('.covers button').length") == 4)  # current, title only, two posters
    js(win, "T.q('[data-close]').click()")
    js(win, "T.type(T.q('#q'),'Many');await T.until(()=>T.a('.res').length==9)")
    check("four results in each section", js(win, "return T.a('.pop h3 [data-part]').map(b=>b.textContent)") == ["More films", "More TV shows"])
    js(win, "T.q('h3 [data-part=shows]').click();await T.until(()=>T.a('.res').length==12)")
    alone = js(win, "return [T.a('.pop h3').length,T.q('.parts [aria-checked=true]').textContent,document.activeElement.id,T.q('#q').value]")
    check("one section opens with more results", alone == [1, "TV shows", "q", "Many"])
    js(win, "T.type(T.q('#q'),'Many more');await T.until(()=>T.a('.res').length==12)")
    check("typing stays in the section", js(win, "return T.a('.pop h3').length") == 1)
    js(win, "T.q('.parts [data-part=\"\"]').click();await T.until(()=>T.a('.res').length==9)")
    check("All brings every section back", js(win, "return T.a('.pop h3').length") == 3)
    tmdb_down = True
    js(win, "T.type(T.q('#q'),'Copper');await T.until(()=>/TMDB isn/.test(T.q('.pop').textContent))")
    check("a TMDB problem is named once", js(win, "return T.q('.pop').textContent.split('TMDB isn').length") == 2)
    tmdb_down = False
    js(win, "T.type(T.q('#q'),'')")


def layouts(win, designs) -> None:
    """Every sample list, design, size and count. A slow layout fails too: it would freeze typing."""
    win.evaluate_js(HELPERS + "0")
    js(win, "return await T.until(()=>document.documentElement.dataset.ready)")
    fixtures = (FIXTURES / "covers.js").read_text() + ";" + (FIXTURES / "lists.js").read_text()
    win.evaluate_js("(()=>{" + fixtures + ";window.SETS=SETS})();0")
    for design in designs:
        one_design(win, design)
    if "headliner" in designs:
        backgrounds(win)


def one_design(win, design: str) -> None:
    bad = js(
        win,
        f"const only={design!r};" + """const im=d=>({...d,img:d.svg?'data:image/svg+xml,'+encodeURIComponent(d.svg.replace('<svg ',`<svg xmlns="http://www.w3.org/2000/svg" width="400" height="${Math.round(400/d.r)}" `)):null,svg:null});
        const out=[];let n=0,cut=0,max=0;await ovation.idle();for(const set of Object.keys(SETS)){const list=SETS[set]().map(im);for(const d of[only])for(const size of['portrait','tall','square','story','pin','wide'])for(let k=3;k<=10;k++){
        const t=performance.now(),r=await render({d,size,ground:['cover','dark','light'][k%3],list:list.slice(0,k),num:set!='unnumbered',font:'original',head:set=='long_heading'?'The books and films that carried me through the long winter of 2025 into 2026':'My best of 2026'},T.q('#host'));n++;cut+=r.cut>0;max=Math.max(max,performance.now()-t);if(/Ovation/.test(T.q('#host .page').textContent))r.err.push('app name on the image');if(r.err.length)out.push([set,d,size,k,...r.err].join(' '))}}
        // the other fonts, on the two hardest lists and the plainest
        for(const font of Object.keys(FONTS).slice(1))for(const set of['normal','long_titles','shapes']){const list=SETS[set]().map(im);for(const size of['portrait','square','story','wide'])for(const k of[3,5,7,10]){const r=await render({d:only,size,font,ground:'cover',num:k!=5,list:list.slice(0,k),head:'My best of 2026'},T.q('#host'));n++;cut+=r.cut>0;if(r.err.length)out.push([font,set,size,k,...r.err].join(' '))}}
        T.q('#host').replaceChildren();return{n,cut,max:Math.round(max),out}""",
        wait=150,
    )
    check(f"{design}: {bad['n']} layouts fit, {bad['cut']} with shortened text. {len(bad['out'])} problems {bad['out'][:6]}", not bad["out"])
    check(f"{design}: slowest layout {bad['max']} ms, under 1000", bad["max"] < 1000)


def backgrounds(win) -> None:
    grounds = js(
        win,
        """const px=c=>{const g=document.createElement('canvas').getContext('2d');g.fillStyle=c;g.fillRect(0,0,1,1);return[...g.getImageData(0,0,1,1).data].slice(0,3)};
        const lum=c=>px(c).map(v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0),con=(a,b)=>{const[x,y]=[lum(a),lum(b)].sort((m,n)=>n-m);return(x+.05)/(y+.05)};
        const out={};for(const c of['#124b50','#1b2a4a','#3a1212','#123a1e','#2b2b2b','#000000','#e8642c','#ffffff']){const img='data:image/svg+xml,'+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="400" height="600"><rect width="400" height="600" fill="${c}"/></svg>`);
        await render({d:'headliner',size:'portrait',ground:'cover',num:true,head:'x',list:[1,2,3].map(n=>({title:'T'+n,creator:'C',note:'',r:2/3,img}))},T.q('#host'));const s=getComputedStyle(T.q('#host .page')),v=k=>s.getPropertyValue('--'+k);
        out[c]={kept:v('bg').startsWith('oklch(0.27'),gap:Math.hypot(...px(c).map((x,i)=>x-px(v('bg'))[i])),text:Math.min(...['text','muted','accent'].map(k=>con(v(k),v('bg'))))}}T.q('#host').replaceChildren();return out""",
    )
    print("    " + ", ".join(f"{c} gap {g['gap']:.0f} text {g['text']:.1f}" for c, g in grounds.items()))
    check("a dark cover stands out from its background", all(not grounds[c]["kept"] for c in ("#124b50", "#1b2a4a", "#3a1212", "#123a1e", "#2b2b2b")) and min(g["gap"] for g in grounds.values()) > 30)
    check("a clear cover keeps its own colour behind it", grounds["#e8642c"]["kept"] and grounds["#ffffff"]["kept"])
    check("words are readable on every background", min(g["text"] for g in grounds.values()) >= 4.5)


trash: list[Path] = []


def main() -> int:
    args = sys.argv[1:]
    only = [a for a in args if a in DESIGNS] or DESIGNS
    folders = [a for a in args if not a.startswith("--") and a not in DESIGNS]
    with tempfile.TemporaryDirectory() as tmp:
        folder, out = Path(tmp) / "Ovation-data", Path(folders[0] if folders else tmp) / "images"
        out.mkdir(parents=True, exist_ok=True)
        search._get = fake_get
        store.send2trash = lambda p: (trash.append(Path(p)), Path(p).unlink())
        window.Shell.choose_folder = lambda self: str(out)

        def drive(win):
            try:
                win.events.loaded.wait(20)
                if "--layouts" not in args:
                    steps(win, folder, out, only)
                if "--steps" not in args:
                    layouts(win, only)
            except Exception as e:  # noqa: BLE001 - report and close the window whatever happens
                check(f"stopped: {e!r}", False)
            finally:
                win.destroy()

        folder.mkdir()
        window.open_window(folder, ready=lambda win: threading.Thread(target=drive, args=(win,)).start())
    failed = [n for ok, n in results if not ok]
    print(f"{len(results) - len(failed)} passed, {len(failed)} failed")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())
