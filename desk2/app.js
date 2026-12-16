// Cylar Taylor, desk 2: the songs with their covers (tap a cover for where
// to listen), a tour map, the store and about. A brown page.
import { TRACKS } from "./tracks.js";
import { PLATFORMS } from "../shared/platforms.js";
import { VIEW, STATES, BOUNDS, CITIES } from "./map.js";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const here = (p) => new URL(p, import.meta.url).href;
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// ---------------------------------------------------------------- music
const ICON = {
  play: '<svg viewBox="0 0 16 16" fill="currentColor"><path d="M4 2.5v11l9-5.5z"/></svg>',
  pause: '<svg viewBox="0 0 16 16" fill="currentColor"><rect x="3.5" y="2.5" width="3" height="11" rx="1"/><rect x="9.5" y="2.5" width="3" height="11" rx="1"/></svg>',
  next: '<svg viewBox="0 0 16 16" fill="currentColor"><path d="M2.5 2.5v11l7-5.5z"/><rect x="10.5" y="2.5" width="3" height="11" rx="1"/></svg>',
};
const audio = new Audio();
audio.preload = "none";
audio.volume = 0.75;
let current = 0;
const playing = () => !audio.paused && !audio.ended;
function load(i) { current = (i + TRACKS.length) % TRACKS.length; audio.src = here(TRACKS[current].file); }
function play(i) {
  if (i != null && i !== current) load(i);
  if (!audio.src) load(current);
  audio.play().catch(() => {});
}
audio.addEventListener("ended", () => play(current + 1));
["play", "pause", "emptied"].forEach((e) => audio.addEventListener(e, render));

// the bar's title: one line always; a long one runs slowly across
const run = $("#songTitle .run");
function setTitle(t) {
  run.textContent = "♪ " + t;
  const box = $("#songTitle");
  box.classList.remove("long");
  run.style.removeProperty("--d");
  requestAnimationFrame(() => {
    const over = run.scrollWidth - box.clientWidth;
    if (over > 2 && !reduced) {
      run.innerHTML = `<span>♪ ${esc(t)}</span><span aria-hidden="true">♪ ${esc(t)}</span>`;
      box.classList.add("long");
      run.style.setProperty("--d", (run.scrollWidth / 2 / 28).toFixed(1) + "s");
    }
  });
}
function render() {
  const on = playing();
  $("#playBtn").innerHTML = on ? ICON.pause : ICON.play;
  $("#playBtn").setAttribute("aria-label", on ? "Pause music" : "Play music");
  if (run.dataset.t !== TRACKS[current].title) { run.dataset.t = TRACKS[current].title; setTitle(TRACKS[current].title); }
  $("#aboutSong").textContent = TRACKS[current].title;
  $$("#covers li.song").forEach((li, i) => {
    const now = i === current && on;
    li.classList.toggle("now", now);
    const b = $(".play", li);
    b.innerHTML = now ? ICON.pause : ICON.play;
    b.setAttribute("aria-label", (now ? "Pause " : "Play ") + TRACKS[i].title);
  });
}
$("#nextBtn").innerHTML = ICON.next;
$("#playBtn").onclick = () => (playing() ? audio.pause() : play());
$("#nextBtn").onclick = () => play(current + 1);

// the covers
const year = (d) => new Date(d + "T12:00:00").toLocaleDateString("en-US", { month: "short", year: "numeric" });
$("#covers").innerHTML = TRACKS.map((t, i) => `<li class="song">
  <div class="art"><button class="cover" data-i="${i}" aria-label="Where to listen to ${esc(t.title)}" aria-expanded="false"><img src="${t.cover.replace("covers/", "covers/cut/")}" alt="" loading="lazy" width="660" height="660"></button>
  <button class="play" data-i="${i}"></button></div>
  <span class="t hand">${esc(t.title)}</span><span class="d">${year(t.out)}</span>
</li>`).join("");
$$("#covers .play").forEach((b) => (b.onclick = () => (+b.dataset.i === current && playing() ? audio.pause() : play(+b.dataset.i))));
$$("#covers .cover").forEach((b) => (b.onclick = () => toggleListen(+b.dataset.i)));

// all the places, artist pages, at the foot of the songs
// the UnitedMasters letters take the colour behind the icon, so they show
const ink = (p, bg) => p.svg.replace("#b3202c", bg);
// a band of names that keeps moving (pauses under the pointer). The second
// copy only closes the loop, so screen readers and tabbing skip it.
{
  const one = (hide) => PLATFORMS.map((p) => `<a href="${p.url}" target="_blank" rel="noopener" class="hand"${hide ? ' tabindex="-1"' : ""}>${ink(p, "#5b3f2c")}${p.name}</a>`).join("");
  $("#platforms").innerHTML = `<div class="run"><div>${one(false)}</div><div aria-hidden="true">${one(true)}</div></div>`;
}

// Store: "Coming soon", each letter wiggling on its own beat, dots after
{
  const s = $("#store .soon"), txt = s.textContent;
  s.setAttribute("aria-label", txt);
  s.innerHTML = [...txt].map((ch, i) => `<span aria-hidden="true" style="--i:${i}">${ch === " " ? "&nbsp;" : ch}</span>`).join("") +
    `<span class="dots" aria-hidden="true"><b>.</b><b>.</b><b>.</b></span>`;
}

// where to listen to one song: a strip that opens right under its row of
// covers, on the page. Its own page on Apple Music, the artist on the rest.
const LISTEN = ["Apple Music", "Spotify", "YouTube", "UnitedMasters", "Shazam"];
const coversEl = $("#covers");
let strip = null, openI = -1;
const songLis = () => $$("li.song", coversEl);
function stripHTML(i) {
  const t = TRACKS[i];
  return `<div class="in"><p class="lbl">Listen to <span class="hand">${esc(t.title)}</span></p><div class="links">${
    LISTEN.map((n) => PLATFORMS.find((p) => p.name === n)).filter(Boolean).map((p) =>
      `<a href="${p.name === "Apple Music" ? t.apple : p.url}" target="_blank" rel="noopener">${ink(p, "#5b3f2c")}<span>${p.name}</span></a>`).join("")
  }</div></div>`;
}
function rowEnd(li) {
  // the last cover on the same row as this one
  let end = li;
  for (const o of songLis()) if (Math.abs(o.offsetTop - li.offsetTop) < 4) end = o;
  return end;
}
function mark(i) {
  songLis().forEach((li, k) => { li.classList.toggle("open", k === i); $(".cover", li).setAttribute("aria-expanded", String(k === i)); });
}
function closeListen(instant) {
  if (!strip) return;
  const s = strip; strip = null; openI = -1; mark(-1);
  if (instant || reduced) return s.remove();
  s.classList.remove("show");
  setTimeout(() => s.remove(), 380);
}
function toggleListen(i) {
  if (i === openI) return closeListen();
  const li = songLis()[i];
  // the same row: change what it says, in place
  if (strip && strip.previousElementSibling === rowEnd(li)) {
    strip.innerHTML = stripHTML(i); openI = i; mark(i); return;
  }
  closeListen(true);
  const s = document.createElement("li");
  s.className = "listen";
  s.innerHTML = stripHTML(i);
  rowEnd(li).after(s);
  strip = s; openI = i; mark(i);
  requestAnimationFrame(() => requestAnimationFrame(() => s.classList.add("show")));
  // (if it opened out of sight, bring it in once it has grown)
  setTimeout(() => s.isConnected && s.scrollIntoView({ block: "nearest", behavior: reduced ? "auto" : "smooth" }), 400);
}
// the row can change with the window
addEventListener("resize", () => { if (strip && openI >= 0) { const i = openI; closeListen(true); toggleListen(i); } });
load(0); render();

// ---------------------------------------------------------------- tour map
const NS = "http://www.w3.org/2000/svg";
const map = $("#map");
const open = new Set(Object.keys(CITIES));
map.innerHTML = `<svg viewBox="0 0 ${VIEW[0]} ${VIEW[1]}" role="img" aria-label="Map of the United States. Montana can be opened.">
  <image class="paper" href="paper/us-cut.webp" x="-24" y="-24" width="1023" height="658" preserveAspectRatio="none"/>
  <g class="states">${[...STATES].sort((x, y) => open.has(x.name) - open.has(y.name)).map((s) => `<path d="${s.d}" data-name="${s.name}" class="${open.has(s.name) ? "open" : ""}"${open.has(s.name) ? ` tabindex="0" role="button" aria-label="${s.name}: show cities"` : ""}/>`).join("")}</g>
  <g class="cities"></g>
</svg>`;
const svg = $("svg", map);
let vb = [0, 0, ...VIEW], zoomed = null, anim = 0;
function setVB(to) {
  cancelAnimationFrame(anim);
  const from = vb.slice(), t0 = performance.now(), dur = reduced ? 0 : 650;
  const step = (t) => {
    const k = dur ? Math.min(1, (t - t0) / dur) : 1, e = 1 - (1 - k) ** 3;
    vb = from.map((v, i) => v + (to[i] - v) * e);
    svg.setAttribute("viewBox", vb.join(" "));
    svg.style.setProperty("--z", (VIEW[0] / vb[2]).toFixed(3));
    if (k < 1) anim = requestAnimationFrame(step);
  };
  anim = requestAnimationFrame(step);
}
// the line under the map: what to do, and what is happening. Over the 3D
// view it moves to the top layer (out of the page, which sits below it).
const line = $("#cityline"), lineHome = line.parentNode, lineAfter = line.nextSibling;
const REST = ["Dates coming soon", "Tap Montana to interact"];
let restGen = 0;
function say(text) { restGen++; line.classList.remove("swap"); line.textContent = text; }
function rest() {
  const gen = ++restGen;
  let i = 0;
  line.classList.remove("swap");
  line.textContent = REST[0];
  const tick = () => {
    if (gen !== restGen) return;
    line.classList.add("swap"); // fade out, change, fade in
    setTimeout(() => {
      if (gen !== restGen) return;
      line.textContent = REST[(i = (i + 1) % REST.length)];
      line.classList.remove("swap");
      setTimeout(tick, 2800);
    }, 300);
  };
  setTimeout(tick, 2800);
}
function floatLine(on) {
  if (on) { document.body.appendChild(line); line.classList.add("float"); }
  else { lineHome.insertBefore(line, lineAfter); line.classList.remove("float"); }
}
rest();

function openState(name) {
  zoomed = name;
  // Montana in 3D: the map stays put, the camera comes down over it
  if (name === "Montana" && !reduced) {
    lifting = true;
    // show the tap landed while the land loads
    const pth = $(`.states path[data-name="${name}"]`, svg);
    pth.classList.add("wait");
    floatLine(true);
    say("Opening Montana...");
    (async () => {
      try {
        const mod = await import("./montana3d.js");
        if (zoomed !== name) return;
        if (!mod.canLift()) return zoom2D(name);
        lifted = await mod.openMontana({
          svgEl: svg,
          onRequestClose: closeState,
          onPick: (n) => say(n),
        });
        if (lifted && line.textContent === "Opening Montana...") say("Tap a town");
      } catch (err) {
        console.warn("3D map unavailable", err);
        if (zoomed === name) zoom2D(name);
      } finally {
        lifting = false;
        pth.classList.remove("wait");
        if (!lifted) { floatLine(false); if (!zoomed) rest(); }
        if (closeWanted) { closeWanted = false; closeState(); }
      }
    })();
    return;
  }
  zoom2D(name);
}
// the flat zoom: where there is no 3D, or motion is turned down
function zoom2D(name) {
  const [[x0, y0], [x1, y1]] = BOUNDS[name];
  const pad = 40, w = x1 - x0 + pad * 2, h = y1 - y0 + pad * 2;
  // keep the map's shape: grow the short side
  const r = VIEW[0] / VIEW[1];
  let W = w, H = h;
  if (W / H < r) W = H * r; else H = W / r;
  setVB([(x0 + x1) / 2 - W / 2, (y0 + y1) / 2 - H / 2, W, H]);
  svg.classList.add("zoomed");
  $$(".states path", svg).forEach((p) => p.classList.toggle("on", p.dataset.name === name));
  const g = $(".cities", svg);
  g.innerHTML = CITIES[name].map((c, i) => `<g class="city" style="--i:${i}" transform="translate(${c.x} ${c.y})">
    <circle r="${c.capital ? 2.6 : 2}"/>${c.capital ? '<circle class="ring" r="4.4"/>' : ""}<text x="4.5" y="-3.5">${c.n}</text></g>`).join("");
  say(CITIES[name].map((c) => c.n).join(" · "));
}
let lifted = null, lifting = false, closeWanted = false;
async function closeState() {
  if (!zoomed) return;
  if (lifting) { closeWanted = true; return; }
  if (lifted) {
    const l = lifted;
    lifted = null;
    await l.close();
  }
  floatLine(false);
  zoomed = null;
  setVB([0, 0, ...VIEW]);
  svg.classList.remove("zoomed");
  $$(".states path.on", svg).forEach((p) => p.classList.remove("on"));
  $(".cities", svg).innerHTML = "";
  rest();
}
svg.addEventListener("click", (e) => {
  if (lifting) return; // still loading: a second tap must not cancel it
  const p = e.target.closest(".states path.open");
  if (p && zoomed !== p.dataset.name) openState(p.dataset.name); else closeState();
});
svg.addEventListener("keydown", (e) => {
  const p = e.target.closest(".states path.open");
  if (p && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); zoomed ? closeState() : openState(p.dataset.name); }
});

// ---------------------------------------------------------------- panels
const panels = ["music", "tour", "bg", "store", "about"];
let shown = null, bgLoaded = false;
function show(name) {
  if (!panels.includes(name)) name = "music";
  if (name === shown) { closeMenu(); return; }
  for (const p of panels) {
    const el = $("#" + p);
    if (p === name) { el.hidden = false; requestAnimationFrame(() => el.classList.add("show")); }
    else if (!el.hidden) { el.classList.remove("show"); setTimeout(() => { if (shown !== p) el.hidden = true; }, 350); }
  }
  shown = name;
  if (name !== "tour") closeState();
  else if (!reduced) import("./montana3d.js").then((m) => m.preload()).catch(() => {});
  // BG: the moving photos run only while their page is open
  if (name === "bg") import("./bg.js").then((m) => m.start($("#bg"))).catch((e) => console.warn("BG unavailable", e));
  else if (bgLoaded) import("./bg.js").then((m) => m.stop());
  if (name === "bg") bgLoaded = true;
  $$(".pill[data-open]").forEach((b) => b.classList.toggle("active", b.dataset.open === name));
  closeMenu();
  history.replaceState(null, "", name === "music" ? location.pathname : "#" + name);
}
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-open]"); if (!t) return;
  e.preventDefault();
  if (t.classList.contains("pill")) { t.classList.remove("squish"); void t.offsetWidth; t.classList.add("squish"); }
  show(t.dataset.open);
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (strip) closeListen();
  else if (zoomed) closeState();
  else show("music");
});
$$(".panel.dim").forEach((p) => p.addEventListener("click", (e) => { if (e.target === p) show("music"); }));
const menuBtn = $("#menuBtn");
function closeMenu() { $("#pills").classList.remove("open"); menuBtn.setAttribute("aria-expanded", "false"); }
menuBtn.onclick = () => {
  const o = !$("#pills").classList.contains("open");
  $("#pills").classList.toggle("open", o); menuBtn.setAttribute("aria-expanded", String(o));
  menuBtn.classList.remove("squish"); void menuBtn.offsetWidth; menuBtn.classList.add("squish");
};
$("#noteDate").textContent = new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });

// ---------------------------------------------------------------- loader
const flower = $(".flower");
const petals = Array.from({ length: 8 }, (_, i) => { const im = new Image(); im.src = here(`../kern/assets/ink/petal-${i + 1}.webp`); im.alt = ""; flower.appendChild(im); return im; });
let k = 0;
const petalTimer = setInterval(() => { petals[k % 8].classList.toggle("on", k < 8 || !petals[k % 8].classList.contains("on")); k++; }, 110);
Promise.all([document.fonts.ready, new Promise((r) => setTimeout(r, 900))]).then(() => {
  clearInterval(petalTimer);
  $("#loader").classList.add("done");
  show(location.hash.slice(1) || "music");
  // (the title's width is known once the font is in)
  run.dataset.t = ""; render();
});
