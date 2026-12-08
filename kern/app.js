// Cylar Taylor · Desk — a messy desk of paper things you can throw around, plus songs and links.
import { SONGS } from "../shared/music.js";
import { PLATFORMS } from "../shared/platforms.js";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const A = (p) => new URL("assets/" + p, import.meta.url).href;
const SONG_BASE = new URL("../clyartaylor-journey/game/b/", import.meta.url).href;
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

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
function load(i) { current = (i + SONGS.length) % SONGS.length; audio.src = SONG_BASE + SONGS[current].file; }
function play(i) {
  if (i != null && i !== current) load(i);
  if (!audio.src) load(current);
  audio.play().catch(() => {});
}
function toggle() { playing() ? audio.pause() : play(); }
audio.addEventListener("ended", () => play(current + 1));
["play", "pause", "emptied"].forEach((e) => audio.addEventListener(e, render));
function render() {
  $("#playBtn").innerHTML = playing() ? ICON.pause : ICON.play;
  $("#playBtn").setAttribute("aria-label", playing() ? "Pause music" : "Play music");
  $("#songTitle").textContent = "♪ " + SONGS[current].title;
  $("#aboutSong").textContent = SONGS[current].title;
  $$("#songs li").forEach((li, i) => {
    li.classList.toggle("now", i === current && playing());
    const b = $("button", li); b.innerHTML = (i === current && playing() ? ICON.pause : ICON.play) + (i === current && playing() ? "Pause" : "Play");
  });
}
$("#nextBtn").innerHTML = ICON.next;
$("#playBtn").onclick = toggle;
$("#nextBtn").onclick = () => play(current + 1);

$("#songs").innerHTML = SONGS.map((s, i) => `<li><span class="n">${i + 1}</span><span class="t hand">${s.title}</span><button class="btn" data-song="${i}"></button></li>`).join("");
$$("#songs button").forEach((b) => (b.onclick = () => (b.dataset.song == current && playing() ? audio.pause() : play(+b.dataset.song))));
$$("#songs .btn").forEach((b) => b.style.setProperty("gap", "6px"));
$$("#songs svg, .player svg").forEach((s) => s.setAttribute("width", "12"));
// platform icons: same set as the rest of the site, all in one ink colour
$("#platforms").innerHTML = PLATFORMS.map((p) => `<a href="${p.url}" target="_blank" rel="noopener" title="${p.name}" aria-label="${p.name}">${p.svg.replace("#b3202c", "#ece3cb")}</a>`).join("");
load(0); render();

// ---------------------------------------------------------------- panels
const panels = ["music", "explore", "store", "about", "contact"];
let open = "home";
function show(name) {
  if (name === open) name = "home";
  for (const p of panels) {
    const el = $("#" + p);
    if (p === name) { el.hidden = false; requestAnimationFrame(() => el.classList.add("show")); }
    else if (!el.hidden) { el.classList.remove("show"); setTimeout(() => { if (open !== p) el.hidden = true; }, 350); }
  }
  open = name;
  $$(".pill[data-open]").forEach((b) => b.classList.toggle("active", b.dataset.open === name));
  $(".pill.back").hidden = name === "home";
  closeMenu();
  if (name !== "home") history.replaceState(null, "", "#" + name); else history.replaceState(null, "", location.pathname);
}
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-open]"); if (!t) return;
  e.preventDefault();
  if (t.classList.contains("pill")) { t.classList.remove("squish"); void t.offsetWidth; t.classList.add("squish"); }
  show(t.dataset.open);
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") show("home"); });
$$(".panel.dim").forEach((p) => p.addEventListener("click", (e) => { if (e.target === p) show("home"); }));
const menuBtn = $("#menuBtn");
function closeMenu() { $("#pills").classList.remove("open"); menuBtn.setAttribute("aria-expanded", "false"); }
menuBtn.onclick = () => {
  const o = !$("#pills").classList.contains("open");
  $("#pills").classList.toggle("open", o); menuBtn.setAttribute("aria-expanded", String(o));
  menuBtn.classList.remove("squish"); void menuBtn.offsetWidth; menuBtn.classList.add("squish");
};
$("#noteDate").textContent = new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
$("#mail").addEventListener("submit", (e) => {
  e.preventDefault();
  const msg = $("#msg").value.trim();
  if (msg && navigator.clipboard) navigator.clipboard.writeText(msg).catch(() => {});
  window.open("https://ig.me/m/cylartaylor", "_blank", "noopener");
});

// "make" in ink, two frames, like a hand-drawn flipbook
const ink = $(".ink");
if (!reduced) setInterval(() => ink.classList.toggle("b"), 260);

// ---------------------------------------------------------------- desk
// w = width at a 1440px wide desk; x,y = where its centre sits (fractions of the screen); r = tilt in degrees
const ITEMS = [
  { src: "desk/note-blue.webp", w: 170, x: .2, y: .3, r: -8, song: 0, px: 0.24, py: 0.63 },
  { src: "desk/note-knock.webp", w: 165, x: .73, y: .22, r: 7, song: 1, px: 0.72, py: 0.64 },
  { src: "desk/note-must.webp", w: 160, x: .62, y: .74, r: -5, song: 2, px: 0.5, py: 0.76 },
  { src: "desk/note-store.webp", w: 150, x: .37, y: .16, r: 10, open: "store", px: 0.8, py: 0.2 },
  { src: "desk/vw-bus.webp", w: 270, x: .5, y: .84, r: 3, href: "../montana/", px: 0.3, py: 0.88 },
  { src: "desk/glacier.webp", w: 200, x: .68, y: .91, r: 4, px: 0.48, py: 0.63 },
  { src: "desk/capitol.webp", w: 160, x: .27, y: .12, r: -5, px: 0.2, py: 0.73 },
  { src: "desk/acoustic-guitar.webp", w: 150, x: .84, y: .56, r: -16, strum: true, px: 0.86, py: 0.82 },
  { src: "desk/notebook.webp", w: 180, x: .22, y: .87, r: -8, phone: false },
  { src: "desk/laptop.webp", w: 230, x: .05, y: .97, r: 12, phone: false },
  { src: "desk/pen.webp", w: 26, x: .12, y: .14, r: 24, px: 0.95, py: 0.2 },
  { src: "desk/marker.webp", w: 46, x: .07, y: .68, r: -18, phone: false },
  { src: "desk/tape.webp", w: 80, x: .25, y: .47, r: 0, px: 0.69, py: 0.765 },
  { src: "desk/scissors.webp", w: 90, x: .88, y: .3, r: 22, phone: false },
  { src: "desk/screwdriver.webp", w: 40, x: .12, y: .84, r: -30, phone: false },
  { src: "desk/yarn.webp", w: 110, x: .26, y: .62, r: 0, phone: false },
  { src: "desk/cylar-head.webp", w: 155, x: .1, y: .45, r: -6, px: 0.15, py: 0.15 },
  { src: "desk/paint.webp", w: 80, x: .7, y: .47, r: 70, phone: false },
  { src: "desk/sdcards.webp", w: 90, x: 0.62, y: 0.17, r: -12, phone: false },
  { src: "desk/rubberband.webp", w: 90, x: .8, y: .86, r: 30, phone: false },
  { src: "desk/montana-seal.webp", w: 150, x: 0.5, y: 0.13, r: -6, px: 0.42, py: 0.15 },
  { src: "desk/kings-hill-cap.webp", w: 130, x: .94, y: .14, r: 8, px: 0.66, py: 0.13 },
  { src: "desk/bitterroot.webp", w: 150, x: .2, y: .67, r: -10, px: 0.58, py: 0.855 },
  { src: "desk/f1card.webp", w: 120, x: .985, y: .47, r: -10, phone: false },
  { src: "desk/paper.webp", w: 125, x: .745, y: .64, r: 8, phone: false },
  { src: "desk/film.webp", w: 210, x: 0.31, y: 0.69, r: -10, phone: false },
];
const desk = $("#desk");
const pieces = [];
let z = 10;
const scale = () => Math.max(0.55, Math.min(1.15, innerWidth / 1440 * 1.25));
const isPhone = () => innerWidth < 760;

function alphaMask(img) {
  const c = document.createElement("canvas");
  const w = (c.width = Math.min(240, img.naturalWidth)), h = (c.height = Math.round(img.naturalHeight * w / img.naturalWidth));
  const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(img, 0, 0, w, h);
  return { w, h, data: x.getImageData(0, 0, w, h).data };
}
function place(p) { p.el.style.transform = `translate(${p.x - p.w / 2}px, ${p.y - p.h / 2}px) rotate(${p.r}deg) scale(${p.s})`; }
function layout(first) {
  const s = scale();
  pieces.forEach((p, i) => {
    const it = ITEMS[i];
    p.w = it.w * s * (isPhone() ? 0.95 : 1);
    p.h = p.w * p.img.naturalHeight / p.img.naturalWidth;
    p.el.style.width = p.w + "px";
    p.off = isPhone() && it.phone === false; // fewer things on a phone desk
    p.el.style.display = p.off ? "none" : "";
    if (first) {
      let fx = it.x, fy = it.y;
      if (isPhone() && it.px != null) { fx = it.px; fy = it.py; }
      p.x = fx * innerWidth; p.y = fy * innerHeight; p.r = it.r;
    }
    p.x = Math.min(Math.max(p.x, 20), innerWidth - 20); p.y = Math.min(Math.max(p.y, 60), innerHeight - 20);
    place(p);
  });
}

function hit(p, cx, cy) {
  const dx = cx - p.x, dy = cy - p.y, a = -p.r * Math.PI / 180;
  const lx = (dx * Math.cos(a) - dy * Math.sin(a)) / p.s + p.w / 2, ly = (dx * Math.sin(a) + dy * Math.cos(a)) / p.s + p.h / 2;
  if (lx < 0 || ly < 0 || lx >= p.w || ly >= p.h) return false;
  const m = p.mask, X = Math.floor(lx / p.w * m.w), Y = Math.floor(ly / p.h * m.h);
  return m.data[(Y * m.w + X) * 4 + 3] > 60;
}

async function buildDesk() {
  await Promise.all(ITEMS.map((it) => new Promise((res) => {
    const img = new Image(); img.decoding = "async"; img.src = A(it.src); img.alt = "";
    img.className = "piece"; img.draggable = false;
    const p = { it, img, el: img, x: 0, y: 0, r: 0, s: 1, vx: 0, vy: 0, vr: 0, z: z++ };
    img.onload = () => { p.mask = alphaMask(img); res(); };
    img.onerror = res;
    pieces.push(p);
  })));
  pieces.sort((a, b) => ITEMS.indexOf(a.it) - ITEMS.indexOf(b.it));
  pieces.forEach((p) => { p.el.style.zIndex = p.z; desk.appendChild(p.el); });
  layout(true);
  addEventListener("resize", () => layout(false));
}

// drag + throw
let drag = null;
desk.addEventListener("pointerdown", (e) => {
  const hits = pieces.filter((p) => p.mask && !p.off && hit(p, e.clientX, e.clientY)).sort((a, b) => b.z - a.z);
  const p = hits[0];
  if (!p) { burst(e.clientX, e.clientY); return; }
  e.preventDefault();
  desk.setPointerCapture(e.pointerId);
  p.z = ++z; p.el.style.zIndex = p.z; p.el.classList.add("held");
  p.vx = p.vy = p.vr = 0;
  drag = { p, id: e.pointerId, ox: e.clientX - p.x, oy: e.clientY - p.y, sx: e.clientX, sy: e.clientY, t: performance.now(), hist: [[e.clientX, e.clientY, performance.now()]] };
  animateTo(p, "s", 1.06);
});
desk.addEventListener("pointermove", (e) => {
  if (!drag || e.pointerId !== drag.id) return;
  const p = drag.p;
  const nx = e.clientX - drag.ox, ny = e.clientY - drag.oy;
  p.r += Math.max(-1.5, Math.min(1.5, (nx - p.x) * 0.03)); // a little swing while dragging
  p.x = nx; p.y = ny; place(p);
  drag.hist.push([e.clientX, e.clientY, performance.now()]); if (drag.hist.length > 6) drag.hist.shift();
});
const endDrag = (e) => {
  if (!drag || e.pointerId !== drag.id) return;
  const { p, hist, sx, sy, t } = drag; drag = null;
  p.el.classList.remove("held"); animateTo(p, "s", 1);
  const moved = Math.hypot(e.clientX - sx, e.clientY - sy), dt = performance.now() - t;
  if (moved < 6 && dt < 400) { tap(p); return; }
  const [x0, y0, t0] = hist[0], [x1, y1, t1] = hist[hist.length - 1], d = Math.max(16, t1 - t0);
  p.vx = (x1 - x0) / d * 16; p.vy = (y1 - y0) / d * 16; p.vr = Math.max(-4, Math.min(4, p.vx * 0.12));
  if (!reduced) glide();
};
desk.addEventListener("pointerup", endDrag);
desk.addEventListener("pointercancel", endDrag);

let gliding = false;
function glide() {
  if (gliding) return; gliding = true;
  const step = () => {
    let any = false;
    for (const p of pieces) {
      if (Math.abs(p.vx) + Math.abs(p.vy) + Math.abs(p.vr) < 0.05) { p.vx = p.vy = p.vr = 0; continue; }
      any = true;
      p.x += p.vx; p.y += p.vy; p.r += p.vr;
      p.vx *= 0.93; p.vy *= 0.93; p.vr *= 0.86;
      // bounce off the edges of the desk
      if (p.x < 10 || p.x > innerWidth - 10) { p.vx *= -0.6; p.x = Math.min(Math.max(p.x, 10), innerWidth - 10); }
      if (p.y < 50 || p.y > innerHeight - 10) { p.vy *= -0.6; p.y = Math.min(Math.max(p.y, 50), innerHeight - 10); }
      place(p);
    }
    if (any) requestAnimationFrame(step); else gliding = false;
  };
  requestAnimationFrame(step);
}
function animateTo(p, key, to) {
  const from = p[key], t0 = performance.now();
  const f = (t) => { const k = Math.min(1, (t - t0) / 160); p[key] = from + (to - from) * (1 - (1 - k) ** 3); place(p); if (k < 1) requestAnimationFrame(f); };
  requestAnimationFrame(f);
}
function wiggle(p) {
  if (reduced) return;
  const r0 = p.r, t0 = performance.now();
  const f = (t) => { const k = (t - t0) / 600; p.r = r0 + Math.sin(k * 22) * 6 * (1 - k); place(p); if (k < 1) requestAnimationFrame(f); else { p.r = r0; place(p); } };
  requestAnimationFrame(f);
}
function tap(p) {
  const it = p.it;
  wiggle(p);
  if (it.song != null) { it.song === current && playing() ? audio.pause() : play(it.song); }
  else if (it.open) show(it.open);
  else if (it.href) setTimeout(() => (location.href = it.href), 350);
  else if (it.strum) { if (!playing()) play(); }
}

// little ink bursts where you tap the empty desk
const BURSTS = ["star.webp", "circle-42.webp", "circle-81.webp", "circle-83.webp", "circle-85.webp", "cross-6.webp", "cross-7.webp", "cross-8.webp", "heart.webp"];
function burst(x, y) {
  if (reduced) return;
  const b = new Image(); b.src = A("ink/" + BURSTS[(Math.random() * BURSTS.length) | 0]); b.className = "burst"; b.alt = "";
  b.style.left = x + "px"; b.style.top = y + "px"; b.style.setProperty("--r", (Math.random() * 60 - 30) + "deg");
  desk.appendChild(b); setTimeout(() => b.remove(), 750);
}

// ---------------------------------------------------------------- loader
const flower = $(".flower");
const petals = Array.from({ length: 8 }, (_, i) => { const im = new Image(); im.src = A(`ink/petal-${i + 1}.webp`); im.alt = ""; flower.appendChild(im); return im; });
let k = 0;
const petalTimer = setInterval(() => { petals[k % 8].classList.toggle("on", k < 8 || !petals[k % 8].classList.contains("on")); k++; }, 110);
const ready = Promise.all([buildDesk(), document.fonts.ready, new Promise((r) => setTimeout(r, 900))]);
ready.then(() => {
  clearInterval(petalTimer);
  $("#loader").classList.add("done");
  const h = location.hash.slice(1); if (panels.includes(h)) show(h);
});
