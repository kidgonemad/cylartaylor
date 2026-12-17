// Cylar Taylor, desk 2: the songs with their covers (tap a cover and it
// turns over to where to listen), a tour map, the store and about. A brown page.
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
  run.textContent = t;
  const box = $("#songTitle");
  box.classList.remove("long");
  run.style.removeProperty("--d");
  requestAnimationFrame(() => {
    const over = run.scrollWidth - box.clientWidth;
    if (over > 2 && !reduced) {
      run.innerHTML = `<span>${esc(t)}</span><span aria-hidden="true">${esc(t)}</span>`;
      box.classList.add("long");
      run.style.setProperty("--d", (run.scrollWidth / 2 / 28).toFixed(1) + "s");
    }
  });
}
function render() {
  const on = playing();
  $("#playBtn").innerHTML = on ? ICON.pause : ICON.play;
  $("#playBtn").setAttribute("aria-label", on ? "Pause music" : "Play music");
  $("#player").classList.toggle("on", on);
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

// the UnitedMasters letters take the colour behind the icon, so they show
const ink = (p, bg) => p.svg.replace("#b3202c", bg);
const LISTEN = ["Apple Music", "Spotify", "YouTube", "UnitedMasters", "Shazam"];
// the covers. Tap one and it turns over: where to listen is written on the back
const year = (d) => new Date(d + "T12:00:00").toLocaleDateString("en-US", { month: "short", year: "numeric" });
$("#covers").innerHTML = TRACKS.map((t, i) => `<li class="song" style="view-transition-name: song-${i}">
  <div class="art"><div class="card">
    <button class="cover" data-i="${i}" aria-label="Where to listen to ${esc(t.title)}" aria-expanded="false"><img src="${t.cover.replace("covers/", "covers/cut/")}" alt="" loading="lazy" width="660" height="660"></button>
    <div class="back" inert><img src="${t.cover.replace("covers/", "covers/back/")}?v=2" alt="" loading="lazy" width="660" height="660">
      <div class="note"><p class="hand">Listen to<br>${esc(t.title)}</p><ul>${backLinks(t)}</ul></div></div>
  </div><button class="play" data-i="${i}"></button></div>
  <span class="t hand">${esc(t.title)}</span><span class="d">${year(t.out)}</span>
</li>`).join("");
$$("#covers .play").forEach((b) => (b.onclick = () => (+b.dataset.i === current && playing() ? audio.pause() : play(+b.dataset.i))));
$$("#covers .cover").forEach((b) => (b.onclick = (e) => turn(+b.dataset.i, e.detail === 0)));
// a tap on the back, anywhere but a link, turns it face up again
$$("#covers .back").forEach((b) => (b.onclick = (e) => { if (!e.target.closest("a")) turn(-1); }));

// all the places, artist pages, at the foot of the songs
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

// where to listen to one song: its own page on Apple Music, the artist on the rest
function backLinks(t) {
  return LISTEN.map((n) => PLATFORMS.find((p) => p.name === n)).filter(Boolean).map((p) =>
    `<li><a href="${p.name === "Apple Music" ? t.apple : p.url}" target="_blank" rel="noopener" aria-label="${esc(t.title)} on ${p.name}" title="${p.name}">${ink(p, "#f2ecde")}</a></li>`).join("");
}
// one cover turned over at a time; -1 turns them all face up
let openI = -1;
function turn(i, keys) {
  if (i === openI) i = -1;
  // (focus on a back that turns away goes back to its cover)
  const f = document.activeElement?.closest?.("#covers .back");
  if (f && i !== openI) f.closest(".card").querySelector(".cover").focus({ preventScroll: true });
  openI = i;
  $$("#covers li.song").forEach((li, k) => {
    const on = k === i;
    li.classList.toggle("open", on);
    $(".cover", li).setAttribute("aria-expanded", String(on));
    $(".back", li).inert = !on;
  });
  if (i >= 0 && keys) $$("#covers li.song")[i].querySelector(".back a").focus({ preventScroll: true });
}
document.addEventListener("pointerdown", (e) => { if (openI >= 0 && !e.target.closest("#covers .art")) turn(-1); });

// three ways to lay the covers out: a grid, a pile you deal through, or a
// strip that scrolls sideways. The choice is remembered.
{
  const ol = $("#covers"), lis = $$("#covers li.song"), n = lis.length, nav = $(".stacknav");
  let view = "grid", top = 0;
  const paint = () => {
    lis.forEach((li, k) => {
      const d = (k - top + n) % n;
      li.style.setProperty("--k", d);
      li.classList.toggle("lead", d === 0);
      li.inert = view === "stack" && d !== 0;
    });
    $("#stCount").textContent = `${top + 1} / ${n}`;
  };
  // the top one goes off the side it's pushed to, and under the pile
  const toss = (dir) => {
    if (openI >= 0) turn(-1);
    const li = lis[top];
    if (reduced) { top = (top + 1) % n; paint(); return; }
    li.classList.remove("dragging");
    li.classList.add("leaving");
    li.style.transform = `translate(${dir * 125}%, 26px) rotate(${dir * 18}deg)`;
    setTimeout(() => { li.classList.remove("leaving"); li.style.transform = ""; top = (top + 1) % n; paint(); }, 300);
  };
  const apply = (v) => {
    view = v;
    ol.classList.toggle("stack", v === "stack");
    ol.classList.toggle("row", v === "row");
    nav.hidden = v !== "stack";
    $$(".views button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === v)));
    paint();
    if (v === "row") lis[top].scrollIntoView({ inline: "center", block: "nearest" });
  };
  const set = (v) => {
    if (v === view) return;
    if (openI >= 0) turn(-1);
    try { localStorage.setItem("desk2-view", v); } catch {}
    if (document.startViewTransition && !reduced) document.startViewTransition(() => apply(v)); else apply(v);
  };
  $$(".views button").forEach((b) => (b.onclick = () => set(b.dataset.view)));
  // the switch shows only the layout in use; tap it for the other two
  const views = $("#views"), vb = $$("#views button");
  const fold = (open) => {
    views.classList.toggle("open", open);
    vb.forEach((b) => { const on = b.getAttribute("aria-pressed") === "true"; b.tabIndex = open || on ? 0 : -1; if (on) b.setAttribute("aria-expanded", String(open)); else b.removeAttribute("aria-expanded"); });
  };
  vb.forEach((b) => (b.onclick = () => {
    if (!views.classList.contains("open")) return fold(true);
    set(b.dataset.view); fold(false);
  }));
  document.addEventListener("pointerdown", (e) => { if (!e.target.closest("#views")) fold(false); });
  views.addEventListener("keydown", (e) => { if (e.key === "Escape") { fold(false); $('#views [aria-pressed="true"]').focus(); } });
  // stack: drag the top cover sideways; let go past a little way and it's
  // tossed under the pile, otherwise it springs back. A drag isn't a tap.
  // Fingers go through touch events: the first move decides, sideways is
  // the card's (the page mustn't scroll), up or down is the page's.
  let drag = null, swiped = false;
  const grab = (x, y, t) => {
    if (view !== "stack" || openI >= 0 || !t.closest("li.lead")) return;
    drag = { x, y, li: lis[top], dx: 0, on: false };
  };
  const pull = (x, y) => {
    const dx = x - drag.x;
    if (!drag.on) { drag.on = true; drag.li.classList.add("dragging"); }
    drag.dx = dx;
    drag.li.style.transform = `translate(${dx}px, ${-Math.abs(dx) * 0.05}px) rotate(${dx / 18}deg)`;
  };
  const drop = (commit) => {
    const d = drag; drag = null;
    if (!d || !d.on) return;
    swiped = true; setTimeout(() => (swiped = false), 0);
    if (commit && Math.abs(d.dx) > 60) toss(d.dx < 0 ? -1 : 1);
    else { d.li.classList.remove("dragging"); d.li.style.transform = ""; }
  };
  // mouse and pen
  ol.addEventListener("pointerdown", (e) => { if (e.pointerType !== "touch") grab(e.clientX, e.clientY, e.target); });
  addEventListener("pointermove", (e) => {
    if (!drag || e.pointerType === "touch") return;
    if (!drag.on && Math.abs(e.clientX - drag.x) < 6) return;
    pull(e.clientX, e.clientY);
  });
  addEventListener("pointerup", (e) => { if (e.pointerType !== "touch") drop(true); });
  // touch
  let lock = null;
  ol.addEventListener("touchstart", (e) => {
    if (e.touches.length !== 1) { drop(false); return; }
    lock = null;
    grab(e.touches[0].clientX, e.touches[0].clientY, e.target);
  }, { passive: true });
  ol.addEventListener("touchmove", (e) => {
    if (!drag) return;
    const t = e.touches[0], dx = t.clientX - drag.x, dy = t.clientY - drag.y;
    if (!lock) lock = Math.abs(dx) >= Math.abs(dy) ? "x" : "y";
    if (lock === "y") { drag = null; return; }
    e.preventDefault();
    pull(t.clientX, t.clientY);
  }, { passive: false });
  ol.addEventListener("touchend", () => drop(true));
  ol.addEventListener("touchcancel", () => drop(false));
  ol.addEventListener("click", (e) => { if (swiped) { e.stopPropagation(); e.preventDefault(); } }, true);
  ol.addEventListener("keydown", (e) => {
    if (view !== "stack" || openI >= 0 || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
    e.preventDefault(); toss(e.key === "ArrowLeft" ? -1 : 1);
    setTimeout(() => lis[top].querySelector(".cover").focus({ preventScroll: true }), 320);
  });
  let saved = "grid";
  try { saved = localStorage.getItem("desk2-view") || "grid"; } catch {}
  apply(["grid", "stack", "row"].includes(saved) ? saved : "grid");
}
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
  brollArm();
}
// b-roll: after 5s with no touch the camera drifts over the map (CSS);
// a touch brings it back flat, and a tap on Montana snaps it flat at once,
// so the zoom and the 3D lift measure the map where it lies
let brollT = 0;
function brollStop(instant) {
  clearTimeout(brollT);
  if (!map.classList.contains("broll")) return;
  const cur = getComputedStyle(svg).transform;
  map.classList.remove("broll");
  svg.style.transition = "none";
  svg.style.transform = instant ? "" : cur;
  svg.getBoundingClientRect();
  svg.style.transition = svg.style.transform = "";
}
function brollArm() {
  clearTimeout(brollT);
  if (reduced) return;
  brollT = setTimeout(() => { if (shown === "tour" && !zoomed && !lifting && !document.hidden) map.classList.add("broll"); }, 5000);
}
// the flight ends over Montana; a few seconds there, then back up
svg.addEventListener("animationend", (e) => {
  if (e.animationName !== "fly") return;
  brollT = setTimeout(() => { brollStop(false); brollArm(); }, 3000);
});
const tourPanel = $("#tour");
tourPanel.addEventListener("pointerdown", (e) => { brollStop(!!e.target.closest(".states path.open")); brollArm(); }, true);
tourPanel.addEventListener("keydown", () => { brollStop(true); brollArm(); }, true);
tourPanel.addEventListener("wheel", () => { brollStop(false); brollArm(); }, { passive: true });
document.addEventListener("visibilitychange", () => { if (!document.hidden && shown === "tour" && !zoomed) brollArm(); });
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
// leaving a page: it crumples into a ball of paper and gets tossed,
// and the next page is there underneath
// (the creases are a photo; fetch it once the page has settled, so the
// first crumple has it)
addEventListener("load", () => setTimeout(() => { new Image().src = here("paper/crease.webp"); }, 1500));
function crumple(el, done) {
  const W = innerWidth, H = innerHeight, cx = W / 2, cy = H / 2, N = 56, R = Math.min(W, H) * 0.16;
  const rnd = (a, b) => a + Math.random() * (b - a);
  const ang = Array.from({ length: N }, (_, k) => (k / N) * Math.PI * 2);
  // where a ray from the middle leaves the screen (a little past it)
  const edge = (a) => { const c = Math.cos(a), s = Math.sin(a), t = Math.min(Math.abs(cx / (c || 1e-6)), Math.abs(cy / (s || 1e-6))) * 1.06; return [cx + c * t, cy + s * t]; };
  const poly = (pts) => `polygon(${pts.map(([x, y]) => `${x.toFixed(1)}px ${y.toFixed(1)}px`).join(",")})`;
  const sq = [1, .8, .5]; // the page shrinks as it's balled up
  const flat = ang.map(edge);
  // lumpy, not spiky: a few slow waves round the edge and a little jitter
  const ph = Array.from({ length: 4 }, () => rnd(0, 6.28));
  const lump = (a, amp) => 1 + amp * (Math.sin(2 * a + ph[0]) * .5 + Math.sin(3 * a + ph[1]) * .35 + Math.sin(5 * a + ph[2]) * .2) + rnd(-amp, amp) * .35;
  const crinkle = ang.map((a) => { const [x, y] = edge(a), f = Math.min(.6 * lump(a, .16) / sq[1], 1.06); return [cx + (x - cx) * f, cy + (y - cy) * f]; });
  const ball = ang.map((a) => { const r = R * lump(a, .22) / sq[2]; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
  const toss = `translate(${(W * rnd(.18, .3)).toFixed(0)}px, ${(H / 2 + R * 2).toFixed(0)}px) rotate(${rnd(150, 230).toFixed(0)}deg) scale(${(sq[2] * .85).toFixed(2)})`;
  const frames = [
    { offset: 0, clipPath: poly(flat), transform: "none", easing: "cubic-bezier(.4, 0, .6, 1)" },
    { offset: .3, clipPath: poly(crinkle), transform: `rotate(-5deg) scale(${sq[1]})`, easing: "cubic-bezier(.3, 0, .2, 1)" },
    { offset: .56, clipPath: poly(ball), transform: `rotate(12deg) scale(${sq[2]})`, easing: "ease-out" },
    { offset: .68, clipPath: poly(ball), transform: `translate(8px, -22px) rotate(40deg) scale(${sq[2]})`, easing: "cubic-bezier(.55, 0, .9, .5)" },
    { offset: 1, clipPath: poly(ball), transform: toss },
  ];
  const opt = { duration: 1000, fill: "forwards" };
  const sheet = document.createElement("div");
  sheet.className = "crease";
  document.body.append(sheet);
  el.classList.add("crumpling");
  const a = el.animate(frames, opt);
  sheet.animate(frames.map((f, i) => ({ ...f, opacity: [0, .8, 1, 1, 1][i] })), opt);
  const end = () => { sheet.remove(); el.classList.remove("crumpling"); el._crumple = null; };
  el._crumple = a;
  a.finished.then(() => { done(); end(); a.cancel(); }, end);
}
function show(name) {
  if (!panels.includes(name)) name = "music";
  if (name === shown) { closeMenu(); return; }
  for (const p of panels) {
    const el = $("#" + p);
    if (p === name) { el._crumple?.cancel(); el.hidden = false; requestAnimationFrame(() => el.classList.add("show")); }
    else if (!el.hidden && p === shown && !reduced) crumple(el, () => { if (shown !== p) { el.classList.remove("show"); el.hidden = true; } });
    else if (!el.hidden) { el.classList.remove("show"); setTimeout(() => { if (shown !== p) el.hidden = true; }, 350); }
  }
  shown = name;
  if (name !== "tour") { closeState(); brollStop(true); }
  else { brollArm(); if (!reduced) import("./montana3d.js").then((m) => m.preload()).catch(() => {}); }
  // BG: the moving photos run only while their page is open
  if (name === "bg") import("./bg.js").then((m) => m.start($("#bg"))).catch((e) => console.warn("BG unavailable", e));
  else if (bgLoaded) import("./bg.js").then((m) => m.stop());
  if (name === "bg") bgLoaded = true;
  $$(".pill[data-open]").forEach((b) => b.classList.toggle("active", b.dataset.open === name));
  // the phone's menu button says where you are: that page's icon and name
  const here_ = $(`.pill[data-open="${name}"]`);
  $(".face.now", menuBtn).innerHTML = here_.innerHTML;
  menuBtn.setAttribute("aria-label", `Menu, now on ${here_.textContent.trim()}`);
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
  if (openI >= 0) turn(-1);
  else if (zoomed) closeState();
  else show("music");
});
$$(".panel.dim").forEach((p) => p.addEventListener("click", (e) => { if (e.target === p) show("music"); }));
const menuBtn = $("#menuBtn");
// now and then the button turns over to say "Menu" for a few seconds, so
// people know it opens the rest (once soon after the page opens, then every so often)
{
  const hint = () => {
    if (menuBtn.getAttribute("aria-expanded") === "true" || document.hidden) return;
    menuBtn.classList.add("hinting");
    setTimeout(() => menuBtn.classList.remove("hinting"), 3000);
  };
  setTimeout(hint, 1800);
  setInterval(hint, 14000);
}
function closeMenu() { $("#pills").classList.remove("open"); menuBtn.setAttribute("aria-expanded", "false"); }
menuBtn.onclick = () => {
  const o = !$("#pills").classList.contains("open");
  menuBtn.classList.remove("hinting");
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
