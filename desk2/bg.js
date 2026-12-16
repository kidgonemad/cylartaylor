// BG: Cylar's photos as backgrounds you can move. Each photo is cut into
// four layers by depth (far land and sky, middle, near ground, Cylar cut
// out like the old desk's pictures); they slide at different rates with the
// mouse, a drag, or the phone's tilt, so the photo reads in depth.
// Only transforms on four images: cheap enough for phones.
const here = (p) => new URL(p, import.meta.url).href;
const PHOTOS = [
  { id: "lake", x: 47.5 },
  { id: "sunset", x: 61 },
  { id: "peaks", x: 47.5 },
];
const DEPTH = [0.1, 0.35, 0.65, 1]; // how far each layer moves, back to front
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

let stage, dots, scenes = [], cur = 0, running = false, raf = 0;
const pos = { x: 0, y: 0 }, aim = { x: 0, y: 0 };
let tilt = null, asked = false;

const reach = () => Math.min(30, Math.max(18, innerWidth * 0.03)); // px, front layer

function scene(i) {
  if (scenes[i]) return scenes[i];
  const p = PHOTOS[i], s = document.createElement("div");
  s.className = "bg-scene";
  s.style.setProperty("--fx", p.x + "%");
  s.innerHTML = DEPTH.map((_, k) => `<img alt="" decoding="async" src="${here(`bg/${p.id}/${k}.webp`)}">`).join("");
  stage.appendChild(s);
  return (scenes[i] = s);
}

function go(i) {
  cur = (i + PHOTOS.length) % PHOTOS.length;
  scene(cur);
  scenes.forEach((s, k) => s && s.classList.toggle("on", k === cur));
  scene((cur + 1) % PHOTOS.length); // the next one loads in the background
  dots.querySelectorAll("button").forEach((b, k) => b.setAttribute("aria-current", k === cur ? "true" : "false"));
  place();
}

function place() {
  const s = scenes[cur]; if (!s) return;
  const r = reach();
  s.querySelectorAll("img").forEach((im, k) => {
    im.style.transform = `translate3d(${(-pos.x * DEPTH[k] * r).toFixed(2)}px, ${(-pos.y * DEPTH[k] * r * 0.5).toFixed(2)}px, 0)`;
  });
}

function frame() {
  raf = 0;
  if (!running) return;
  const t = tilt || aim;
  pos.x += (t.x - pos.x) * 0.12;
  pos.y += (t.y - pos.y) * 0.12;
  place();
  if (tilt || Math.abs(t.x - pos.x) + Math.abs(t.y - pos.y) > 0.002) raf = requestAnimationFrame(frame);
}
const kick = () => { if (running && !raf && !reduced) raf = requestAnimationFrame(frame); };
const clamp = (v) => Math.max(-1, Math.min(1, v));

// mouse: where the pointer is on the page
function onMove(e) {
  if (e.pointerType !== "mouse") return;
  aim.x = clamp((e.clientX / innerWidth - 0.5) * 2);
  aim.y = clamp((e.clientY / innerHeight - 0.5) * 2);
  kick();
}
// touch: drag to look; a quick flick changes the photo
let drag = null;
function onDown(e) {
  if (e.pointerType === "mouse") return;
  askTilt();
  drag = { x: e.clientX, y: e.clientY, ax: aim.x, ay: aim.y, t: performance.now() };
}
function onDrag(e) {
  if (!drag || e.pointerType === "mouse") return;
  aim.x = clamp(drag.ax - (e.clientX - drag.x) / 140);
  aim.y = clamp(drag.ay - (e.clientY - drag.y) / 220);
  kick();
}
function onUp(e) {
  if (!drag) return;
  const dx = e.clientX - drag.x, dt = performance.now() - drag.t;
  if (Math.abs(dx) > 70 && dt < 320) go(cur + (dx < 0 ? 1 : -1));
  drag = null;
}
// phone tilt (iOS asks first, and only from a tap)
function onTilt(e) {
  if (e.gamma == null) return;
  tilt = { x: clamp(e.gamma / 25), y: clamp((e.beta - 45) / 25) };
  kick();
}
async function askTilt() {
  if (asked) return; asked = true;
  try {
    const D = window.DeviceOrientationEvent;
    if (D && typeof D.requestPermission === "function" && (await D.requestPermission()) !== "granted") return;
    if (D) addEventListener("deviceorientation", onTilt);
  } catch { /* no tilt: drag still works */ }
}

export function start(el) {
  if (!stage) {
    stage = el.querySelector(".bg-stage");
    dots = el.querySelector(".bg-dots");
    dots.innerHTML = PHOTOS.map((p, i) => `<button type="button" aria-label="Photo ${i + 1}"></button>`).join("");
    dots.querySelectorAll("button").forEach((b, i) => (b.onclick = () => go(i)));
    el.querySelector(".bg-prev").onclick = () => go(cur - 1);
    el.querySelector(".bg-next").onclick = () => go(cur + 1);
    stage.addEventListener("pointerdown", onDown);
    stage.addEventListener("pointermove", onDrag);
    stage.addEventListener("pointerup", onUp);
    stage.addEventListener("pointercancel", () => (drag = null));
    go(0);
  }
  running = true;
  addEventListener("pointermove", onMove);
  if (asked && window.DeviceOrientationEvent) addEventListener("deviceorientation", onTilt);
  kick();
}

export function stop() {
  running = false;
  removeEventListener("pointermove", onMove);
  removeEventListener("deviceorientation", onTilt);
  tilt = null;
  if (raf) cancelAnimationFrame(raf), (raf = 0);
}
