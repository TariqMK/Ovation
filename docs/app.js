// Runs the page's live previews with the app's own layout engine, and points the download buttons at the latest release
(() => {
const $ = (q, root = document) => root.querySelector(q), $$ = (q, root = document) => [...root.querySelectorAll(q)];
const calm = matchMedia("(prefers-reduced-motion: reduce)");

/* ---------- The list. Every title, name and cover is invented ---------- */
const items = [
  ["The Salt Cartographer", "Ines Marrow", .65, "I finished it, then went back to page one"],
  ["Night Ferry to Osmund", "Tomas Brandthal", .675, "The last ten minutes, in silence"],
  ["A Field Guide to Leaving", "Oona Pellard", .72, "Kind, and very funny about it"],
  ["Kestrel, Descending", "Mirela Vossberg", .675, "See it on the biggest screen you can"],
  ["Nine Rooms, No Doors", "Caspian Thornley", .65, "A puzzle that plays fair"],
  ["Halogen Summer", "Priya Castellane", .675, "Smells of chlorine and trouble"],
  ["Small Weather", "Edith Quarrie", .78, "Twelve short stories, no weak ones"],
  ["Marguerite Goes Under", "Anselm Dufray", .675, "Claustrophobic in the best way"],
  ["The Orchard Ledger", "Bram Okonleigh", .65, "Three generations and one bad harvest"],
  ["Tin Moon Motel", "Jonah Vesterlund", .675, "Best soundtrack of the year"],
].map(([title, creator, r, note], id) => ({ id, title, creator, r, note }));
const SIZE = { portrait: [1080, 1350], tall: [1080, 1440], square: [1080, 1080], story: [1080, 1920], pin: [1000, 1500], wide: [1920, 1080] };
// covers: 0 is the cover, 1 to 3 are other editions, "title" has no picture, "own" is the visitor's picture
let state = { order: items.map((d) => d.id), covers: {}, design: "headliner", font: "original", ground: "cover", size: "portrait", count: 10, numbers: true };
const NAMES = Object.fromEntries($$(".designs [data-set=design]").map((b) => [b.dataset.v, b.textContent]));
const own = {}; // the visitor's pictures, by item. They never leave the page
let past = [], future = [], touched = false;

const choice = (id) => state.covers[id] ?? 0;
function dressed(id) {
  const d = items[id], c = choice(id);
  if (c === "title") return { ...d, r: 2 / 3 };
  if (c === "own") return { ...d, ...own[id] };
  return { ...d, img: `covers/${id + 1}-${c}.webp` };
}

/* ---------- Drawing ---------- */
const host = document.body.appendChild(Object.assign(document.createElement("div"), { id: "host" }));
host.setAttribute("aria-hidden", "true");
const made = new Map(), waiting = new Set(), seen = new Set();
let drawing = false;
const wants = (box) => ({
  d: box.dataset.design || state.design, ground: box.dataset.ground || state.ground,
  size: box.id === "stage" ? state.size : box.dataset.size || "portrait", num: state.numbers,
  font: state.font, bare: (box.dataset.design || state.design) === "line-up", // the app starts Line-Up with covers only
  list: state.order.slice(0, state.count).map(dressed), head: "My best of 2026",
});
const keyOf = (o) => JSON.stringify([o.d, o.font, o.ground, o.size, o.num, o.list.map((d) => [d.id, d.img || ""])]);

function scale(box) {
  const page = box.lastElementChild;
  if (page) for (const p of box.children) p.style.transform = `scale(${box.clientWidth / p.offsetWidth})`;
}
function fitStage() { // the largest image that fits the stage, with an even margin
  const stage = $("#stage"), area = stage.parentElement, [w, h] = SIZE[state.size];
  const k = Math.min((area.clientWidth - 56) / w, (area.clientHeight - 96) / h);
  Object.assign(stage.style, { width: `${w * k}px`, height: `${h * k}px`, margin: `${(-h * k) / 2}px 0 0 ${(-w * k) / 2}px` });
}
async function draw() { // one at a time: the engine measures real text, so it can't share the page
  if (drawing) return;
  drawing = true;
  for (let box; (box = [...waiting].find((b) => seen.has(b)));) {
    waiting.delete(box);
    const o = wants(box), key = keyOf(o);
    if (box.dataset.key === key) continue;
    try {
      if (!made.has(key)) {
        await Promise.all(o.list.filter((d) => d.img).map((d) => Object.assign(new Image(), { src: d.img }).decode()));
        await render(o, host);
        made.set(key, host.lastElementChild);
        host.lastElementChild.remove();
        if (made.size > 120) made.delete(made.keys().next().value);
      }
      if (keyOf(wants(box)) !== key) { waiting.add(box); continue; } // changed while drawing
      show(box, made.get(key).cloneNode(true), key, o);
    } catch (e) { console.warn("This image could not be drawn", e); }
    await new Promise(requestAnimationFrame);
  }
  drawing = false;
}
function show(box, page, key, o) {
  const old = [...box.children];
  box.dataset.key = key;
  if (box.id === "stage") { fitStage(); $("#cap").textContent = SIZE[o.size].join(" × ") + " px"; }
  box.append(page);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", `${NAMES[o.d]} image with ${o.list[0].title} at number 1`);
  scale(box);
  if (calm.matches || !old.length) return old.forEach((e) => e.remove());
  page.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 240, easing: "ease-out" }).finished.finally(() => old.forEach((e) => e.remove()));
}
const shots = $$(".shot");
const watcher = new IntersectionObserver((found) => {
  found.forEach((f) => (f.isIntersecting ? seen.add(f.target) : seen.delete(f.target)));
  draw();
}, { rootMargin: "300px" });

/* ---------- The list in the window ---------- */
const rows = $("#rows");
const rowOf = items.map((d) => {
  const li = document.createElement("li");
  li.className = "row";
  li.innerHTML = `<button><span class="rk"></span><span class="th"></span><span><b></b><small></small></span></button>`;
  $("b", li).textContent = d.title;
  $("small", li).textContent = d.creator;
  li.dataset.id = d.id;
  return li;
});
const picture = (d) => Object.assign(new Image(), { src: d.img, alt: "", draggable: false });
function art(box, d, w) { // a cover, or one made from the title, which the engine draws at this size
  box.textContent = "";
  d.img ? box.append(picture(d)) : coverArt(d, w, w * 1.5, box);
}
function refresh() {
  const held = document.activeElement?.closest?.(".row"), before = new Map(rowOf.map((e) => [e, e.getBoundingClientRect().top]));
  state.order.forEach((id, i) => {
    const li = rowOf[id], rank = $(".rk", li), look = String(choice(id)) + (own[id]?.img || "");
    li.style.transform = "";
    li.classList.remove("shift", "drag");
    li.classList.toggle("out", i >= state.count);
    rank.textContent = i + 1;
    rank.classList.toggle("off", !state.numbers);
    $("button", li).setAttribute("aria-label", `${items[id].title}, number ${i + 1}. Select to make it number 1, or use the up and down arrow keys`);
    if (li.dataset.look !== look) { li.dataset.look = look; if (li.isConnected) art($(".th", li), dressed(id), 30); else li.dataset.look = ""; }
    if (rows.children[i] !== li) rows.insertBefore(li, rows.children[i] || null);
    if (!li.dataset.look) { li.dataset.look = look; art($(".th", li), dressed(id), 30); }
  });
  if (held && document.activeElement !== $("button", held)) $("button", held).focus({ preventScroll: true });
  if (!calm.matches) for (const [li, top] of before) {
    const gap = top - li.getBoundingClientRect().top;
    if (top && gap) li.animate([{ transform: `translateY(${gap}px)` }, { transform: "none" }], { duration: 320, easing: "cubic-bezier(.2,.7,.2,1)" });
  }
  $$("[data-set]").forEach((b) => b.setAttribute("aria-pressed", state[b.dataset.set] === b.dataset.v));
  $("#count").textContent = state.count;
  $("#less").disabled = state.count <= 3;
  $("#more").disabled = state.count >= 10;
  $("#numbers").setAttribute("aria-checked", state.numbers);
  $("#undo").disabled = !past.length;
  $("#redo").disabled = !future.length;
  const first = dressed(state.order[0]);
  $("#chip").src = first.img || `covers/${first.id + 1}-0.webp`;
  choices();
  shots.forEach((b) => waiting.add(b));
  draw();
}
function change(next) {
  touched = true;
  past.push(state);
  future = [];
  state = { ...state, ...next };
  refresh();
}
function move(id, to) {
  const from = state.order.indexOf(id);
  to = Math.max(0, Math.min(items.length - 1, to));
  if (from === to) return refresh();
  const order = state.order.filter((x) => x !== id);
  order.splice(to, 0, id);
  change({ order });
  $("#say").textContent = `${items[id].title} is now number ${to + 1}`;
}

let drag = null;
rows.addEventListener("pointerdown", (e) => {
  const li = e.target.closest(".row");
  touched = true;
  if (!li || e.button || e.pointerType !== "mouse") return; // touch scrolls the page, and a tap moves a title to number 1
  drag = { li, id: +li.dataset.id, y: e.clientY, h: li.offsetHeight, from: state.order.indexOf(+li.dataset.id), on: false };
});
addEventListener("pointermove", (e) => {
  if (!drag) return;
  const dy = e.clientY - drag.y;
  if (!drag.on && Math.abs(dy) < 5) return;
  drag.on = true;
  drag.li.classList.add("drag");
  const shown = $$(".row", rows).filter((r) => r.offsetHeight).length;
  const y = Math.max(-drag.from * drag.h, Math.min((shown - 1 - drag.from) * drag.h, dy));
  drag.to = drag.from + Math.round(y / drag.h);
  drag.li.style.transform = `translateY(${y}px)`;
  state.order.forEach((id, i) => {
    if (id === drag.id) return;
    const by = i > drag.from && i <= drag.to ? -drag.h : i < drag.from && i >= drag.to ? drag.h : 0;
    rowOf[id].classList.add("shift");
    rowOf[id].style.transform = by ? `translateY(${by}px)` : "";
  });
});
addEventListener("pointerup", () => {
  if (drag?.on) {
    const { id, to } = drag;
    setTimeout(() => (justDragged = false), 50); // the click that ends a drag isn't a choice
    justDragged = true;
    move(id, to);
  }
  drag = null;
});
addEventListener("pointercancel", () => { if (drag?.on) refresh(); drag = null; });
let justDragged = false;
rows.addEventListener("click", (e) => {
  const li = e.target.closest(".row");
  if (li && !justDragged) move(+li.dataset.id, 0);
});
rows.addEventListener("keydown", (e) => {
  const li = e.target.closest(".row");
  if (!li || !/^Arrow(Up|Down)$/.test(e.key)) return;
  e.preventDefault();
  const id = +li.dataset.id;
  move(id, state.order.indexOf(id) + (e.key === "ArrowUp" ? -1 : 1));
});

/* ---------- Controls ---------- */
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-set]");
  if (b && state[b.dataset.set] !== b.dataset.v) change({ [b.dataset.set]: b.dataset.v });
});
$("#less").onclick = () => change({ count: state.count - 1 });
$("#more").onclick = () => change({ count: state.count + 1 });
$("#numbers").onclick = () => change({ numbers: !state.numbers });
$("#undo").onclick = () => { future.push(state); state = past.pop(); refresh(); };
$("#redo").onclick = () => { past.push(state); state = future.pop(); refresh(); };

let shown = "";
function choices() {
  const id = state.order[0], box = $("#choices"), now = choice(id), key = id + (own[id]?.img || "");
  if (shown !== key) {
    shown = key;
    box.textContent = "";
    for (const [v, label] of [[0, "Current cover"], ["title", "Title only"], [1, "Another edition"], [2, "Another edition"], [3, "Another edition"], ["own", "Your own picture"]]) {
      const b = box.appendChild(document.createElement("button")), w = b.appendChild(document.createElement("span"));
      b.dataset.cover = v;
      w.className = "w";
      b.append(Object.assign(document.createElement("span"), { textContent: label }));
      if (v === "title") coverArt({ title: items[id].title, creator: items[id].creator }, w.clientWidth, w.clientHeight, w);
      else if (v !== "own") w.append(picture({ img: `covers/${id + 1}-${v}.webp` }));
      else if (own[id]) w.append(picture(own[id]));
      else { w.classList.add("own"); w.innerHTML = '<svg class="i" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10"/></svg>'; }
    }
  }
  $$("button", box).forEach((b) => b.setAttribute("aria-pressed", b.dataset.cover === String(now)));
}
$("#choices").addEventListener("click", (e) => {
  const b = e.target.closest("button"), id = state.order[0];
  if (!b) return;
  const v = b.dataset.cover;
  if (v === "own" && (!own[id] || choice(id) === "own")) return $("#file").click();
  change({ covers: { ...state.covers, [id]: /\d/.test(v) ? +v : v } });
});
$("#file").addEventListener("change", async (e) => {
  const file = e.target.files[0], id = state.order[0];
  e.target.value = "";
  if (!file) return;
  const img = URL.createObjectURL(file), pic = Object.assign(new Image(), { src: img });
  try {
    await pic.decode();
    own[id] = { img, r: pic.naturalWidth / pic.naturalHeight };
    change({ covers: { ...state.covers, [id]: "own" } });
    $("#cover-note").textContent = "Your picture stays in this page";
  } catch { $("#cover-note").textContent = "That file can’t be opened as a picture. Try a JPEG or PNG"; }
});

/* ---------- Downloads ---------- */
const REPO = "TariqMK/Ovation";
const ASSET = { windows: /windows-x64\.exe$/i, macos: /macos-arm64\.zip$/i, linux: /linux-x64\.tar\.gz$/i };
const OS_NAME = { windows: "Windows", macos: "macOS", linux: "Linux" };
function detectOS() {
  const platform = (navigator.userAgentData?.platform || navigator.platform || "").toLowerCase(), ua = navigator.userAgent.toLowerCase();
  if (/android|iphone|ipad|ipod/.test(ua) || (platform.includes("mac") && navigator.maxTouchPoints > 1)) return null; // phones and tablets
  return platform.includes("win") ? "windows" : platform.includes("mac") ? "macos" : platform.includes("linux") ? "linux" : null;
}
async function wireDownloads() {
  const os = detectOS(), hero = $("#hero-download");
  if (os) {
    hero.textContent = `Download for ${OS_NAME[os]}`;
    $(`.platform[data-os="${os}"]`).classList.add("detected");
  }
  try {
    const res = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`, { headers: { Accept: "application/vnd.github+json" } });
    if (!res.ok) return;
    const rel = await res.json();
    for (const [key, pattern] of Object.entries(ASSET)) {
      const asset = rel.assets?.find((a) => pattern.test(a.name));
      if (!asset) continue;
      const card = $(`.platform[data-os="${key}"]`);
      $(".get", card).href = asset.browser_download_url;
      $(".size", card).textContent = `· ${(asset.size / 1048576).toFixed(0)} MB`;
      if (key === os) hero.href = asset.browser_download_url;
    }
    const date = new Date(rel.published_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
    $("#dl-version").textContent = `${rel.tag_name} · released ${date}`;
    $("#hero-meta").textContent = `${rel.tag_name} · Free · No account · No tracking`;
  } catch {
    // Offline, rate-limited (60 requests an hour) or no release yet: change nothing.
  }
}

/* ---------- Start ---------- */
async function start() {
  await Promise.allSettled(["400 20px Baskervville", "500 20px Figtree", "500 20px Inter"].map((f) => document.fonts.load(f)));
  fitStage();
  refresh();
  shots.forEach((b) => watcher.observe(b));
  new ResizeObserver(() => { fitStage(); shots.forEach(scale); }).observe(document.body);
  // One demonstration, once: a title moves to number 1 and the image follows. Anything the visitor does cancels it
  if (!calm.matches) setTimeout(() => {
    if (touched || document.hidden || scrollY > innerHeight) return;
    const order = [3, ...state.order.filter((id) => id !== 3)];
    state = { ...state, order };
    refresh();
  }, 2600);
}
wireDownloads();
start();
})();
