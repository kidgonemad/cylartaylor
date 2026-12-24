// (c) 2026 DVERSO STUDIO S.R.L. All rights reserved. Used with permission
// (NOTICE). The desktop's icons and pictures on one sheet, its lettering and
// its wallpaper, made ready as theirs are.
import * as THREE from "three";
import { L, SONGS, SPOTIFY } from "./words.js";

const os = (f) => new URL("./os/" + f, import.meta.url).href, ink = (f) => new URL("../../kern/assets/ink/" + f, import.meta.url).href;
export const WALL = 1.6;
// name: [file or drawing, width, height, largest it is made]
const svg = (f, w, h) => [os(f + ".svg"), w, h];
const PICS = {
  trash: svg("trash", 64, 64), trashFull: svg("trash-full", 64, 64), folder: svg("folder", 64, 64), audio: svg("file-audio", 64, 64),
  dockFolder: svg("dock-vibes", 56, 56), dockCam: svg("dock-vibecam", 56, 56), dockPlayer: svg("dock-vibeplayer", 56, 56), dockTour: svg("dock-tour", 56, 56), dockNet: svg("dock-rete", 56, 56), dockTerm: svg("dock-terminale", 56, 56), tour: svg("dock-tour", 64, 64),
  logo: [ink("star.webp"), 16, 16], logoBig: [new URL("../../desk2/icon/apple-touch-icon.png", import.meta.url).href, 56, 56, 180],
  battery: svg("battery", 18, 12), wifi: svg("wifi", 16, 12), search: svg("search-menubar", 14, 14), power: svg("power-menubar", 14, 14), chevrons: svg("nav-chevrons", 44, 16), lens: svg("search-panel", 19, 19),
  shutter: svg("shutter-camera", 56, 56), previous: svg("player-prev", 24, 24), next: svg("player-next", 24, 24), play: svg("play", 56, 56), pause: svg("pause", 56, 56), look: svg("tube-play", 72, 72),
  spotify: ["data:image/svg+xml;utf8," + encodeURIComponent(SPOTIFY.svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace("currentColor", "#1ED760")), 28, 28],
  ...Object.fromEntries(SONGS.flatMap((s) => [[s.art, [s.src, 44, 44, 176]], [s.large, [s.src, 480, 480, 600]]])),
  ...Object.fromEntries([["star", "star.webp"], ["heart", "heart.webp"], ["hammer", "hammer.png"]].flatMap(([n, f]) => [[n, [paper(ink(f)), 56, 60, 224]], [n + "Large", [paper(ink(f)), 240, 257, 480]]])),
  mapFar: [() => chart(false), 640, 360, 1280], mapNear: [() => chart(true), 640, 360, 1280],
};
export const sizeOf = (n) => [PICS[n][1], PICS[n][2]];
const SHADE = Object.fromEntries(["trash", "trashFull", "audio", "tour", "star", "heart", "hammer", "dockFolder", "dockCam", "dockPlayer", "dockTour", "dockNet", "dockTerm"].map((k) => [k, 4]));
const image = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error("laptop: " + src.slice(0, 80))); i.src = src; });
const sheetOf = (w, h) => { const c = document.createElement("canvas"); c.width = Math.ceil(w); c.height = Math.ceil(h); return [c, c.getContext("2d")]; };

/** One of his doodles on a scrap of paper. */
function paper(src) {
  return async (w, h) => { const i = await image(src), [c, g] = sheetOf(w, h), k = Math.min((w * 0.72) / i.width, (h * 0.72) / i.height); g.fillStyle = "#efe4cd"; g.fillRect(0, 0, w, h); g.imageSmoothingQuality = "high"; g.drawImage(i, (w - i.width * k) / 2, (h - i.height * k) / 2, i.width * k, i.height * k); return c; };
}
/** The tour map: all of it, or Montana close to. */
function chart(near) {
  return async (w, h) => {
    const { VIEW, STATES, BOUNDS } = await import("../../desk2/map.js"), [c, g] = sheetOf(w, h), [[a, b], [d, e]] = BOUNDS.Montana;
    const [x, y, vw, vh] = near ? [a - 30, b - 22, d - a + 60, e - b + 44] : [-20, -14, VIEW[0] + 40, VIEW[1] + 28], k = Math.min(w / vw, h / vh), grd = g.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0, "#1b2430"); grd.addColorStop(1, "#10161e"); g.fillStyle = grd; g.fillRect(0, 0, w, h); g.translate((w - vw * k) / 2 - x * k, (h - vh * k) / 2 - y * k); g.scale(k, k); g.lineJoin = "round";
    for (const home of [false, true]) for (const s of STATES) if ((s.name === "Montana") === home) { const p = new Path2D(s.d); g.fillStyle = home ? "#d6262e" : "#e9dcc0"; g.globalAlpha = near && !home ? 0.55 : 1; g.fill(p); g.globalAlpha = 1; g.strokeStyle = "#10161e"; g.lineWidth = 1.6 / Math.sqrt(k); g.stroke(p); }
    return c;
  };
}
// the wallpaper out of focus, for glass to show
function blurred(wall, w) {
  const [c, g] = sheetOf(w, w / WALL); g.drawImage(wall, 0, 0, c.width, c.height);
  const I = g.getImageData(0, 0, c.width, c.height), { data: a, width: W, height: H } = I; let p = new Float32Array(a), q = new Float32Array(a.length);
  for (let r = 0; r < 6; r++) { const dx = r % 2 ? 0 : 1, dy = 1 - dx; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let i = 0; i < 3; i++) { let s = 0; for (let k = -2; k <= 2; k++) s += p[(Math.min(H - 1, Math.max(0, y + k * dy)) * W + Math.min(W - 1, Math.max(0, x + k * dx))) * 4 + i]; q[(y * W + x) * 4 + i] = s / 5; } [p, q] = [q, p]; }
  for (let i = 0; i < a.length; i++) if (i % 4 !== 3) a[i] = p[i];
  g.putImageData(I, 0, 0); return c;
}
// the soft shadow under an icon
function shade(pic, w, h) {
  const [c, g] = sheetOf(w + 24, h + 24); g.drawImage(pic, 12, 12, w, h);
  const I = g.getImageData(0, 0, c.width, c.height), { data: a, width: W, height: H } = I; let p = new Float32Array(W * H), q = new Float32Array(W * H); for (let i = 0; i < p.length; i++) p[i] = a[i * 4 + 3];
  for (let r = 0; r < 6; r++) { const dx = r % 2 ? 0 : 1, dy = 1 - dx; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let s = 0; for (let k = -4; k <= 4; k++) { const X = x + k * dx, Y = y + k * dy; if (X >= 0 && X < W && Y >= 0 && Y < H) s += p[Y * W + X]; } q[y * W + x] = s / 9; } [p, q] = [q, p]; }
  for (let i = 0; i < p.length; i++) a.set([0, 0, 0, p[i] * 0.35], i * 4);
  g.putImageData(I, 0, 0); return c;
}
const breath = () => new Promise((ok) => setTimeout(ok));
const plain = (t) => Object.assign(t, { colorSpace: "", magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false, flipY: false, needsUpdate: true });

/** density: how many screen pixels a page pixel has at most. fine: the large wallpaper. */
export async function loadKit(density, fine) {
  const [type, letters, wall] = await Promise.all([fetch(os("type.json")).then((r) => r.json()), image(os("type.webp")), image(os(fine ? "wallpaper.webp" : "wallpaper1.webp"))]);
  const names = Object.keys(PICS), list = await Promise.all(names.map(async (name) => {
    const [from, w, h, most] = PICS[name], k = Math.min(density, (most ? most / w : 9) * (fine || w < 300 ? 1 : 0.8)), W = Math.ceil(w * k), H = Math.ceil(h * k); let pic = typeof from === "function" ? await from(W, H) : await image(from);
    if (typeof pic === "function") pic = await pic(W, H);
    if (typeof from !== "function" && !most) { const [c, g] = sheetOf(W, H), r = Math.min(W / (pic.naturalWidth || W), H / (pic.naturalHeight || H)), a = (pic.naturalWidth || W) * r, b = (pic.naturalHeight || H) * r; g.imageSmoothingQuality = "high"; g.drawImage(pic, (W - a) / 2, (H - b) / 2, a, b); pic = c; }
    return { name, pic, w: W, h: H };
  }));
  await breath();
  const all = [...list];
  for (const n of Object.keys(SHADE)) { const { pic } = list.find((q) => q.name === n), [w, h] = sizeOf(n); all.push({ name: n + ":shade", pic: shade(pic, w, h), w: w + 24, h: h + 24 }); }
  const glass = blurred(wall, L.look.glass); all.push({ name: "glass", pic: glass, w: glass.width + 16, h: glass.height + 16 });
  all.sort((a, b) => b.h - a.h); await breath();
  const gap = 8, wide = Math.max(2048, ...all.map((q) => q.w + gap * 2)), at = new Map(); let x = gap, y = gap, row = 0;
  for (const q of all) { if (x + q.w + gap > wide) { x = gap; y += row + gap; row = 0; } at.set(q.name, [x, y]); x += q.w + gap; row = Math.max(row, q.h); }
  const [c, g] = sheetOf(wide, y + row + gap), places = {}; g.imageSmoothingQuality = "high";
  for (const q of all) { const [a, b] = at.get(q.name), r = q.name === "glass" ? gap : 0; g.drawImage(q.pic, a, b, q.w, q.h); if (r) g.drawImage(q.pic, a + r, b + r, q.w - r * 2, q.h - r * 2); places[q.name] = [(a + r) / c.width, (b + r) / c.height, (a + q.w - r) / c.width, (b + q.h - r) / c.height]; }
  const sheet = plain(new THREE.CanvasTexture(c)); sheet.premultiplyAlpha = true; sheet.generateMipmaps = true; sheet.minFilter = THREE.LinearMipmapLinearFilter;
  sheet.onUpdate = () => { sheet.onUpdate = null; c.width = c.height = 1; }; // (on the graphics card now: a phone has little room for it twice)
  const T = [sheet, plain(new THREE.Texture(letters)), plain(new THREE.Texture(wall))];
  return { type, sheet, letters: T[1], wall: T[2], places, shades: Object.fromEntries(Object.entries(SHADE).map(([n, drop]) => [n, { place: places[n + ":shade"], drop }])), glass: places.glass, dispose() { T.forEach((t) => t.dispose()); } };
}
