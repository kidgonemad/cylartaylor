// His laptop on the desk under the left window. From the room its screen is a
// picture that lives with the record; tapped, the visitor leans in to it and
// it can be used: his songs, where to listen, the tour map, the store and a
// note about him, on a desktop of his own ink and paper. The desktop is real
// page content laid exactly on the screen, so it is sharp, can be read out and
// its links are links.
import * as THREE from "three";
import { TRACKS } from "../desk2/tracks.js";
import { PEAKS } from "./peaks.js";

// the lit picture (bake/blend/laptop.py builds the body round it): its middle,
// its size in metres, how far it leans back
export const SCREEN = { at: [-3.768, 0.902, -4.35], w: 0.31, h: 0.2, tilt: 0.25 };
const MID = new THREE.Vector3(...SCREEN.at), OUT = new THREE.Vector3(Math.cos(SCREEN.tilt), Math.sin(SCREEN.tilt), 0);
const UP = new THREE.Vector3(-Math.sin(SCREEN.tilt), Math.cos(SCREEN.tilt), 0), RIGHT = new THREE.Vector3(0, 0, -1);
const CORNER = MID.clone().addScaledVector(RIGHT, -SCREEN.w / 2).addScaledVector(UP, SCREEN.h / 2);
const FACING = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(RIGHT, UP, OUT));
export const SEAT = [-2.72, -4.35, Math.PI / 2]; // where he stands before it, and the way he faces

const here = (p) => new URL(p, import.meta.url).href, INK = "../kern/assets/ink/";
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const cover = (k) => here("../desk2/" + TRACKS[k].cover);
const year = (d) => new Date(d + "T12:00:00").toLocaleDateString("en-US", { month: "short", year: "numeric" });
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
// what each song does to the night outside (moods.js)
const NIGHTS = { "Love Doesn't Leave": "a clear, quiet night", Alone: "a storm over the lake", "Must We": "fog on the lake", "Blue Mountain": "a big, bright moon", "Somebody's Knockin'": "wind, and a loose shutter" };
const APPS = [["songs", "Songs", ["star.webp"]], ["listen", "Listen", ["heart.webp"]], ["tour", "Tour", ["hammer.png"]], ["store", "Store", ["sheet.webp"]], ["about", "About", ["eyes-out.webp", "eyes-in.webp"]]];
const loud = (t) => [...PEAKS[t][1]].map((c) => 0.06 + 0.94 * (parseInt(c, 36) / 35));

// a scrap of paper torn by hand: points round it, 0..1
function scrap(seed, ax = 1, ay = 1) {
  let s = seed * 9301 + 49297; const r = () => ((s = (s * 9301 + 49297) % 233280) / 233280), out = [], n = 9;
  for (let side = 0; side < 4; side++) for (let i = 0; i < n; i++) {
    const u = i / n, d = (side % 2 ? ax : ay) * (0.012 + r() * 0.03 + (i === 0 ? 0.03 : 0)), q = [[u, d], [1 - d, u], [1 - u, 1 - d], [d, 1 - u]][side];
    out.push(q);
  }
  return out;
}
const SCRAPS = APPS.map((_, i) => scrap(i + 3)), NOTE = scrap(11, 0.42, 1);
const cut = (pts) => `polygon(${pts.map(([x, y]) => `${(x * 100).toFixed(1)}% ${(y * 100).toFixed(1)}%`).join(",")})`;

/** Where everything lies on a desktop of w x h page pixels: the picture and the page both follow it. */
function plan(w, h) {
  const small = w < 560, bar = small ? 25 : 30, tile = small ? Math.min(50, h * 0.17) : Math.min(64, h * 0.105), cell = small ? w / 5 : 96, row = tile + (small ? 21 : 30);
  const icons = APPS.map((_, i) => small ? [cell * (i + 0.5), h - row - 5] : [58, bar + 20 + i * row]);
  const nw = small ? w - 28 : Math.min(400, w * 0.46), nh = small ? h - bar - row - 26 : nw * 0.4;
  return { small, bar, tile, row, icons, note: small ? [14, bar + 10, nw, nh] : [w - nw - 26, h - nh - 26, nw, nh] };
}

// (a page without sound still shows the first song)
const STILL = { state: () => ({ title: TRACKS[0].title, index: 0, playing: false, wanted: false, time: 0, length: PEAKS[TRACKS[0].title][0] }), play() {}, next() {}, toggle() {}, seek() {} };

export function createLaptop({ scene, player, camera, record: his, fine = true, calm = false, onChange = () => {} }) {
  const record = () => his() ?? STILL;
  // ---- the picture on the screen, from the room
  const pw = fine ? 1024 : 512, ph = Math.round((pw * SCREEN.h) / SCREEN.w), cv = document.createElement("canvas"); cv.width = pw; cv.height = ph;
  const g = cv.getContext("2d"), map = new THREE.CanvasTexture(cv);
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(SCREEN.w, SCREEN.h), new THREE.MeshBasicMaterial({ map, color: new THREE.Color(0.62, 0.62, 0.62) }));
  quad.position.copy(MID); quad.quaternion.copy(FACING); quad.name = "laptop screen"; quad.matrixAutoUpdate = false; quad.updateMatrix();
  scene.add(quad);
  g.fillStyle = "#0d1420"; g.fillRect(0, 0, pw, ph);
  const pics = {}; let have = null;
  const load = () => (have ??= Promise.all([
    ...[["wall", here(`./textures/laptop-wall${fine ? "" : "1"}.webp`)], ...APPS.flatMap(([, , f]) => f.map((x) => [x, here(INK + x)])), ...TRACKS.map((_, k) => ["c" + k, cover(k)])]
      .map(([n, src]) => new Promise((ok) => { const im = new Image(); im.onload = () => { pics[n] = im; ok(); }; im.onerror = ok; im.src = src; })),
    document.fonts?.load('20px "UglyDave"').catch(() => {}),
  ]).then(paint));
  let size = [800, 516];
  function paint() {
    if (!pics.wall) return;
    const [w, h] = size, k = pw / w, L = plan(w, h), s = record().state(), i = s.index;
    const path = (pts, x, y, a, b) => { g.beginPath(); pts.forEach(([u, v], j) => g[j ? "lineTo" : "moveTo"](x + u * a, y + v * b)); g.closePath(); };
    const text = (t, x, y, px, face = "UglyDave", align = "left") => { g.font = `${px}px "${face}", sans-serif`; g.textAlign = align; g.fillText(t, x, y); };
    g.setTransform(k, 0, 0, ph / h, 0, 0); g.drawImage(pics.wall, 0, 0, w, h);
    g.fillStyle = "rgba(20,14,10,.72)"; g.fillRect(0, 0, w, L.bar); g.fillStyle = "#efe4cd"; text("cylar", 12, L.bar * 0.72, L.bar * 0.72);
    text(new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }), w - 12, L.bar * 0.68, L.bar * 0.44, "Inter Variable", "right");
    APPS.forEach(([, name, files], j) => {
      const [x, y] = L.icons[j]; g.fillStyle = "#eadfc7"; path(SCRAPS[j], x - L.tile / 2, y, L.tile, L.tile); g.fill();
      for (const f of files) { const im = pics[f]; if (!im) continue; const q = (L.tile * 0.7) / Math.max(im.width, im.height); g.drawImage(im, x - (im.width * q) / 2, y + (L.tile - im.height * q) / 2, im.width * q, im.height * q); }
      g.fillStyle = "#f3ead8"; text(name, x, y + L.tile + (L.small ? 14 : 18), L.small ? 14 : 17, "UglyDave", "center");
    });
    const [x, y, a, b] = L.note; g.fillStyle = "#eadfc7"; path(NOTE, x, y, a, b); g.fill();
    const pad = b * 0.12, art = b - pad * 2, tx = x + pad + art + b * 0.12, tw = x + a - pad * 1.2 - tx; if (pics["c" + i]) g.drawImage(pics["c" + i], x + pad, y + pad, art, art);
    g.fillStyle = "#241a12"; let px = Math.min(30, b * 0.2); g.font = `${px}px "UglyDave"`; const over = g.measureText(s.title).width / tw; if (over > 1) px /= over; text(s.title, tx, y + pad + b * 0.17, px);
    const v = loud(s.title), bars = L.small ? 48 : 64, u = s.length ? s.time / s.length : 0;
    for (let j = 0; j < bars; j++) { const m = Math.max(...v.slice(Math.floor((j * 160) / bars), Math.floor(((j + 1) * 160) / bars))), hh = b * 0.3 * m; g.fillStyle = j / bars < u ? "#8d2f1d" : "rgba(36,26,18,.38)"; g.fillRect(tx + (j * tw) / bars, y + b * 0.53 - hh / 2, (tw / bars) * 0.6, hh); }
    g.setTransform(1, 0, 0, 1, 0, 0); map.needsUpdate = true;
  }

  // ---- leaning in: so far away that the screen fills the picture, straight before it
  let vw = 0, vh = 0, box = [0, 0, 800, 516];
  const fit = () => {
    const w = innerWidth, h = document.documentElement.clientHeight || innerHeight; if (w === vw && h === vh) return false;
    vw = w; vh = h; const tall = w / h < 1.05, s = Math.min((w * (tall ? 0.975 : 0.9)) / SCREEN.w, (h * (h < 480 ? 0.86 : 0.8)) / SCREEN.h);
    const W = Math.round(s * SCREEN.w), H = Math.round(s * SCREEN.h);
    box = [Math.round((w - W) / 2), Math.round((h - H) / 2 - (tall ? h * 0.07 : h * 0.035)), W, H]; size = [W, H];
    return true;
  };
  fit();
  const lean = (pos, quat) => {
    fit(); const per = SCREEN.h / box[3], far = (SCREEN.h * vh) / box[3] / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    pos.copy(MID).addScaledVector(OUT, far).addScaledVector(UP, (box[1] + box[3] / 2 - vh / 2) * per).addScaledVector(RIGHT, (vw / 2 - box[0] - box[2] / 2) * per);
    quat.copy(FACING);
  };

  // ---- the desktop
  // (who uses the keys is taken along by the focus; a finger or a mouse sees nothing of it)
  let keyed = false; addEventListener("keydown", () => { keyed = true; }, true); addEventListener("pointerdown", () => { keyed = false; }, true);
  const focus = (b) => (keyed ? b : el)?.focus({ preventScroll: true });
  let el = null, on = false, seen = -1, top = 5;
  const $ = (q, r = el) => r.querySelector(q);
  const button = (f) => { const b = document.createElement("button"); b.type = "button"; f(b); return b; };
  function build() {
    el = document.createElement("div"); el.className = "lap"; el.hidden = true; el.tabIndex = -1; el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "Cylar's laptop");
    el.innerHTML = `<div class="lap-wall"></div>
      <div class="lap-bar"><span class="hand">cylar</span><button type="button" class="lap-out">Step back</button><time></time></div>
      <div class="lap-icons"></div>
      <section class="lap-note" aria-label="Now playing"><div class="lap-paper"></div><button type="button" class="lap-art" aria-label="Songs"><img alt=""></button>
        <div class="lap-now"><p class="hand"></p><div class="lap-wave" role="slider" tabindex="0" aria-label="Place in the song" aria-valuemin="0" aria-valuemax="100"></div>
        <div class="lap-keys"><button type="button" class="lap-play"></button><button type="button" class="lap-next" aria-label="Next song"><svg viewBox="0 0 24 24"><path d="M5 5c3 2 6.5 4.5 9.5 7.200C11.500 14.800 8.300 17 5.300 19.200C5 14.500 5 9.700 5 5zM18.200 5c.3 4.700.2 9.400 0 14"/></svg></button><span class="lap-time"></span></div></div></section>
      <div class="lap-glass" aria-hidden="true"></div>`;
    document.body.append(el);
    $(".lap-wall").style.backgroundImage = `url(${here(`./textures/laptop-wall${fine ? "" : "1"}.webp`)})`;
    $(".lap-paper").style.clipPath = cut(NOTE);
    APPS.forEach(([id, name, files], i) => $(".lap-icons").append(button((b) => {
      b.className = "lap-icon"; b.dataset.app = id; b.innerHTML = `<span class="lap-tile"><i style="clip-path:${cut(SCRAPS[i])}"></i>${files.map((f) => `<img src="${here(INK + f)}" alt="">`).join("")}</span><span class="hand">${name}</span>`; b.onclick = () => open(id);
    })));
    $(".lap-out").onclick = () => leave();
    $(".lap-art").onclick = () => open("songs");
    $(".lap-play").onclick = () => record().toggle();
    $(".lap-next").onclick = () => record().next();
    const wave = $(".lap-wave"), seek = (u) => { record().seek(Math.max(0, Math.min(0.995, u))); tick(true); };
    wave.innerHTML = `<svg preserveAspectRatio="none" viewBox="0 0 160 40"><path/><path class="gone"/></svg>`;
    let drag = false; const at = (e) => { const r = wave.getBoundingClientRect(); return (e.clientX - r.left) / r.width; };
    wave.onpointerdown = (e) => { drag = true; wave.setPointerCapture(e.pointerId); seek(at(e)); };
    wave.onpointermove = (e) => { if (drag) seek(at(e)); };
    wave.onpointerup = wave.onpointercancel = () => { drag = false; };
    wave.onkeydown = (e) => { const d = { ArrowLeft: -5, ArrowRight: 5 }[e.key], s = record().state(); if (d) { e.preventDefault(); e.stopPropagation(); seek((s.time + d) / s.length); } };
    lay(); tick(true); document.fonts?.ready.then(() => tick(true));
  }
  const lay = () => {
    if (!el) return; const [, , w, h] = box, L = plan(w, h);
    el.style.width = w + "px"; el.style.height = h + "px"; el.classList.toggle("small", L.small); el.style.setProperty("--bar", L.bar + "px"); el.style.setProperty("--tile", L.tile + "px"); el.style.setProperty("--note", L.note[3] + "px");
    [...$(".lap-icons").children].forEach((b, i) => { b.style.left = L.icons[i][0] + "px"; b.style.top = L.icons[i][1] + "px"; });
    const n = $(".lap-note"); [n.style.left, n.style.top, n.style.width, n.style.height] = L.note.map((v) => v + "px");
    for (const q of el.querySelectorAll(".lap-win")) place(q);
  };
  const PLAY = '<svg viewBox="0 0 24 24"><path d="M7 4.5c4 2.300 8 4.800 11.800 7.600C15 14.900 11 17.300 7.200 19.600C6.900 14.600 6.900 9.500 7 4.500z"/></svg>', PAUSE = '<svg viewBox="0 0 24 24"><path d="M8 5c-.2 4.700-.1 9.300.1 14M16 5c.2 4.700.1 9.300-.1 14"/></svg>';
  let shown = {};
  /** What is playing and how far it is, on the desktop. */
  function tick(all) {
    if (!el) return; const s = record().state(), u = s.length ? s.time / s.length : 0;
    if (all || s.title !== shown.title) {
      const v = loud(s.title), d = v.map((a, i) => `M${i + 0.5} ${20 - a * 19}V${20 + a * 19}`).join("");
      const p0 = $(".lap-now p"); p0.textContent = s.title; p0.style.fontSize = ""; const over = p0.scrollWidth / p0.clientWidth; if (over > 1) p0.style.fontSize = (parseFloat(getComputedStyle(p0).fontSize) / over) * 0.985 + "px"; $(".lap-art img").src = cover(s.index);
      for (const p of el.querySelectorAll(".lap-wave path")) p.setAttribute("d", d);
    }
    if (all || s.playing !== shown.playing || s.title !== shown.title) {
      const b = $(".lap-play"); b.innerHTML = s.playing ? PAUSE : PLAY; b.setAttribute("aria-label", s.playing ? "Pause" : "Play");
      for (const r of el.querySelectorAll(".lap-song")) { const now = +r.dataset.k === s.index && s.wanted; r.classList.toggle("now", now); r.classList.toggle("on", now && s.playing); r.firstElementChild.setAttribute("aria-label", `${now && s.playing ? "Pause" : "Play"} ${TRACKS[r.dataset.k].title}`); }
      for (const r of el.querySelectorAll("[data-now]")) r.textContent = s.title;
    }
    $(".lap-wave .gone").style.clipPath = `inset(0 ${(100 - u * 100).toFixed(2)}% 0 0)`; $(".lap-wave").setAttribute("aria-valuenow", Math.round(u * 100));
    const t = `${clock(s.time)} / ${clock(s.length)}`; if (t !== shown.t) $(".lap-time").textContent = t;
    const c = new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }); if (all || c !== shown.c) $("time").textContent = c;
    shown = { title: s.title, playing: s.playing, t, c };
  }

  // ---- windows: sheets of paper; on a small screen one at a time, and it fills it
  const TITLE = Object.fromEntries(APPS.map(([a, b]) => [a, b])), WANT = { songs: [470, 400], listen: [420, 330], tour: [540, 400], store: [340, 220], about: [360, 330] };
  const FILL = {
    songs: (b) => { b.innerHTML = `<ol class="lap-songs">${TRACKS.map((t, k) => `<li class="lap-song" data-k="${k}"><button type="button"><img src="${cover(k)}" alt=""><span><b class="hand">${esc(t.title)}</b><em>${NIGHTS[t.title]}</em></span><i class="lap-eq" aria-hidden="true"><s></s><s></s><s></s><s></s></i></button><a href="${t.apple}" target="_blank" rel="noopener" aria-label="${esc(t.title)} on Apple Music">${year(t.out)}</a></li>`).join("")}</ol>`;
      for (const r of b.querySelectorAll(".lap-song")) r.firstElementChild.onclick = () => { const s = record().state(), k = +r.dataset.k; if (k === s.index && s.wanted) record().toggle(); else record().play(k); }; },
    listen: async (b) => { const { PLATFORMS } = await import("../shared/platforms.js"); b.innerHTML = `<ul class="lap-links">${PLATFORMS.map((p) => `<li><a href="${esc(p.url)}" target="_blank" rel="noopener">${p.svg.replace("#b3202c", "#eadfc7")}<span>${esc(p.name)}</span></a></li>`).join("")}</ul>`; },
    tour: async (b) => {
      const { VIEW, STATES, BOUNDS, CITIES } = await import("../desk2/map.js"), all = [0, 0, ...VIEW], [[x0, y0], [x1, y1]] = BOUNDS.Montana, near = [x0 - 14, y0 - 22, x1 - x0 + 28, y1 - y0 + 44];
      b.innerHTML = `<svg class="lap-map" viewBox="${all.join(" ")}" role="img" aria-label="Map of the United States. Montana can be opened.">${STATES.map((s) => `<path d="${s.d}"${s.name === "Montana" ? ' class="home"' : ""}/>`).join("")}<g class="lap-towns">${CITIES.Montana.map((c) => `<circle cx="${c.x}" cy="${c.y}" r="${c.capital ? 2 : 1.5}"/><text x="${c.x + 3}" y="${c.y + 2}">${c.n}</text>`).join("")}</g></svg><button type="button" class="hand lap-say">Dates coming soon. Tap Montana</button>`;
      const svg = b.querySelector("svg"); let v = [...all], inn = false, raf = 0;
      const go = () => { inn = !inn; svg.classList.toggle("in", inn); b.querySelector(".lap-say").textContent = inn ? "Montana, where he's from. Tap to go back" : "Dates coming soon. Tap Montana"; const a = [...v], z = inn ? near : all, t0 = performance.now(); cancelAnimationFrame(raf);
        const step = (t) => { const u = calm ? 1 : Math.min(1, (t - t0) / 850), e = u * u * (3 - 2 * u); v = a.map((q, i) => q + (z[i] - q) * e); svg.setAttribute("viewBox", v.map((q) => q.toFixed(2)).join(" ")); if (u < 1) raf = requestAnimationFrame(step); }; raf = requestAnimationFrame(step); };
      svg.onclick = (e) => { if (inn || e.target.classList.contains("home")) go(); }; b.querySelector(".lap-say").onclick = go;
    },
    store: (b) => { b.innerHTML = `<p class="hand lap-soon">Coming soon</p>`; },
    about: (b) => { b.innerHTML = `<div class="lap-about"><p><b>Name</b>Cylar Taylor</p><p><b>Job</b>making music</p><p><b>From</b>Montana</p><p><b>Now playing</b><span data-now></span></p><p><b>New music</b>${esc(TRACKS[0].title)}, out now</p><p><b>Find me</b><a href="https://www.instagram.com/cylartaylor/" target="_blank" rel="noopener">@cylartaylor</a></p></div>`; },
  };
  const place = (q) => {
    const [, , w, h] = box, L = plan(w, h), [a, b] = WANT[q.dataset.app];
    if (L.small) { q.style.cssText = `left:5px;top:${L.bar + 4}px;width:${w - 10}px;height:${h - L.bar - 9}px;z-index:${q.style.zIndex}`; return; }
    const W = Math.min(a, w - 150), H = Math.min(b, h - L.bar - 40), i = APPS.findIndex(([n]) => n === q.dataset.app);
    q.style.width = W + "px"; q.style.height = H + "px"; q.style.left = Math.min(w - W - 16, 128 + i * 30) + "px"; q.style.top = Math.min(h - H - 14, L.bar + 16 + i * 22) + "px";
  };
  function open(id) {
    let q = $(`.lap-win[data-app="${id}"]`);
    if (!q) {
      q = document.createElement("section"); q.className = "lap-win"; q.dataset.app = id; q.setAttribute("aria-label", TITLE[id]);
      q.innerHTML = `<div class="lap-sheet"></div><header><h2 class="hand">${TITLE[id]}</h2><button type="button" class="lap-x" aria-label="Close ${TITLE[id]}"><img src="${here(INK + "cross-6.webp")}" alt=""></button></header><div class="lap-in"></div>`;
      $(".lap-sheet", q).style.backgroundImage = `url(${here("../desk2/paper/crease.webp")})`;
      el.insertBefore(q, $(".lap-glass")); place(q);
      $(".lap-x", q).onclick = () => { const back = $(`.lap-icon[data-app="${id}"]`); q.classList.add("shut"); setTimeout(() => q.remove(), calm ? 0 : 150); focus(back); };
      q.onpointerdown = () => { q.style.zIndex = ++top; };
      const bar = $("header", q); let from = null; // (dragged by its top edge)
      bar.onpointerdown = (e) => { if (el.classList.contains("small") || e.target.closest("button")) return; from = [e.clientX - q.offsetLeft, e.clientY - q.offsetTop]; bar.setPointerCapture(e.pointerId); };
      bar.onpointermove = (e) => { if (!from) return; q.style.left = Math.max(60 - q.offsetWidth, Math.min(box[2] - 60, e.clientX - from[0])) + "px"; q.style.top = Math.max(plan(box[2], box[3]).bar, Math.min(box[3] - 40, e.clientY - from[1])) + "px"; };
      bar.onpointerup = bar.onpointercancel = () => { from = null; };
      Promise.resolve(FILL[id]($(".lap-in", q))).then(() => tick(true));
      focus($(".lap-x", q));
    }
    q.style.zIndex = ++top;
  }

  // ---- in and out
  const enter = () => {
    if (on) return; on = true; load(); fit(); if (!el) build(); lay(); paint();
    player.lean(lean); document.body.classList.add("at-laptop"); onChange(true);
  };
  const leave = () => {
    if (!on) return; on = false; paint(); if (el) { el.classList.remove("up"); el.inert = true; }
    player.lean(null); document.body.classList.remove("at-laptop"); onChange(false);
  };
  addEventListener("keydown", (e) => { if (on && (e.key === "Escape" || /^Key[WASD]$/.test(e.code))) { e.preventDefault(); leave(); } });
  const m = new THREE.Matrix4(), c = [0, 1, 2].map(() => new THREE.Vector4()), eye = new THREE.Vector3(), d = new THREE.Vector3();
  let wait = 0;
  return {
    get open() { return on; },
    load, enter, leave,
    /** Is the laptop under a tap at (x, y), -1..1 across the picture, and near enough? Then lean in. */
    tap(x, y) {
      camera.getWorldPosition(eye); d.set(x, y, 0.5).unproject(camera).sub(eye).normalize();
      if (eye.z > -2.2 || eye.z < -9.4 || Math.abs(eye.x) > 4.4) return false;
      const to = MID.clone().addScaledVector(OUT, 0.06).sub(eye), along = to.dot(d); if (along < 0 || along > 4) return false;
      if (to.addScaledVector(d, -along).length() > 0.25) return false;
      enter(); return true;
    },
    /** Once a frame, after the camera is where it will be. */
    update(dt) {
      camera.getWorldPosition(eye); const room = eye.z < -1.2 && eye.z > -9.4 && Math.abs(eye.x) < 4.4;
      wait -= dt; if (room && !on && wait < 0) { wait = 1; load(); if (pics.wall && eye.distanceTo(MID) < 5) paint(); }
      const k = player.leaned; if (!el || (k === 0 && seen === 0 && !on)) return;
      if (on && fit()) lay();
      const show = on && k > 0.72; el.hidden = !(show || (el.classList.contains("up") || k > 0.6)); el.classList.toggle("up", show); el.inert = !(on && k > 0.95);
      if (show && seen <= 0.72) tick(true);
      if (on && k >= 1 && seen < 1) { if (!el.contains(document.activeElement)) focus($(".lap-icon")); }
      seen = k; if (el.hidden) return;
      tick(false);
      if (k >= 1) { el.style.transform = `translate(${box[0]}px,${box[1]}px)`; return; }
      // laid on the screen as the camera sees it
      m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
      c[0].set(...RIGHT.toArray(), 0).multiplyScalar(SCREEN.w / box[2]).applyMatrix4(m); c[1].set(...UP.toArray(), 0).multiplyScalar(-SCREEN.h / box[3]).applyMatrix4(m); c[2].set(...CORNER.toArray(), 1).applyMatrix4(m);
      const f = (v) => [(v.x + v.w) * 0.5 * vw, (v.w - v.y) * 0.5 * vh, 0, v.w].map((q) => q.toFixed(9)).join(","); 
      el.style.transform = `matrix3d(${f(c[0])},${f(c[1])},0,0,1,0,${f(c[2])})`;
    },
  };
}
