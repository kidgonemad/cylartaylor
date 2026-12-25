// The freight's cars (built and worn in bake/blend/cars.py): one shape for
// the hoppers, one for the box cars, one for the tanks, each drawn once for all of its kind.
// What a car keeps to itself (its coat, how far that has gone, its rust, its
// dirt, its number) comes with the instance and is worked out here in the
// car's own metres, over what the bake says of each spot: how open it lies,
// how near a worn edge, how tight a corner, and what it is made of.
// How paint grows old follows Tokyo Platforms' ageing (MIT, (c) 2026 norio):
// broad, middling and fine wear added up with runs drawn long by the rain,
// and past a threshold the coat has let go.
import * as THREE from "three";
import { built } from "./built.js";
import { photo, FINE } from "./tex.js";
import { surface } from "./surface.js";
import { paintMaterial, KIND } from "./materials.js";
import { NIGHT, MOON_DIR } from "./night.js";
import { YARD } from "./yardlight.js";
import { SNOW } from "./snow.js";

const MOON = `vec3(${MOON_DIR.map((v) => (v / Math.hypot(...MOON_DIR)).toFixed(4)).join(", ")})`;

const COATS = { grey: [0.3, 0.285, 0.25], pale: [0.4, 0.385, 0.34], oxide: [0.17, 0.052, 0.032], tan: [0.33, 0.235, 0.13], green: [0.085, 0.125, 0.085], ochre: [0.34, 0.2, 0.055], slate: [0.095, 0.125, 0.145], black: [0.030, 0.029, 0.029], brown: [0.13, 0.065, 0.042] };
// the string, from the engine back: kind, coat, how worn (-.1 .. .1), how dirty (0 .. 1), turned about
const LIST = [
  ["hopper", "grey", 0.0, 0.55, 0], ["hopper", "oxide", 0.045, 0.7, 1], ["boxcar", "ochre", 0.02, 0.5, 0], ["tank", "black", -0.01, 0.55, 0], ["hopper", "slate", 0.03, 0.8, 1],
  ["boxcar", "brown", 0.05, 0.75, 1], ["tank", "pale", -0.03, 0.7, 0], ["boxcar", "green", 0.0, 0.6, 0], ["hopper", "green", 0.02, 0.5, 1],
];
export const LONG = 16.9;

/** What is painted on them, as coverage. Above: the stencils, a cell a car, twice
 *  as high as wide (red). Below, four wide fields: three pieces of the yards'
 *  night painters (red the fill, green the line round it, blue the light on
 *  it) and the small stencils (red the letters, green the black under them). */
const MARKS = 5.9; // its height, in cells' widths
function stencils() {
  const k = FINE ? 384 : 256, c = document.createElement("canvas"), g = ((c.width = 5 * k), (c.height = Math.round(MARKS * k)), c.getContext("2d")), u = k / 100;
  g.fillStyle = "#000"; g.fillRect(0, 0, c.width, c.height); g.fillStyle = "#f00"; g.textBaseline = "alphabetic";
  const put = (s, x, y, h, w) => { g.font = `700 ${h}px "Arial Narrow", "Liberation Sans Narrow", "Roboto Condensed", Arial, sans-serif`; g.save(); g.translate(x, y); g.scale(w / g.measureText(s).width, 1); g.fillText(s, 0, 0); g.restore(); };
  LIST.forEach(([kind], i) => {
    const x = (i % 5) * k, y = Math.floor(i / 5) * 2 * k, r = (a, m) => a + ((i * 7919 + 1301) % m), box = kind === "boxcar", tank = kind === "tank", at = (s, a, b, h, w) => put(s, x + a * u, y + b * u, h * u, w * u);
    at(tank ? "QTKX" : box ? "QRNW" : "QVLX", 5, 30, 33, box ? 84 : 78); at(String(tank ? r(23100, 800) + i : box ? r(161200, 700) + i : r(44100, 879) + i), 5, 66, 33, box ? 90 : 84);
    const lt = r(60, 5) * 1000 + 100 * (3 + i);
    [["CAPY", String(box ? r(154, 9) * 1000 : r(200, 5) * 1000)], ["LD LMT", String((box ? 220000 : 263000) - lt)], ["LT WT", String(lt)], [tank ? "GALS" : "CU FT", tank ? String(30100 + i * 7) : box ? "5277" : "4750"]].forEach(([a, b], n) => { at(a, 5, 96 + n * 13, 10.5, a.length * 4.7); at(b, 40, 96 + n * 13, 10.5, b.length * 5.8); });
    // the small print: when it was weighed, when built, a frame for what was tested
    at(`NEW ${3 + (i * 5) % 9}-${78 + i}`, 5, 150, 6.5, 30); at(`BLT ${1 + (i * 7) % 11}-${78 + i}`, 40, 150, 6.5, 30);
    g.strokeStyle = "#f00"; g.lineWidth = 1.1 * u; g.strokeRect(x + 6 * u, y + 160 * u, 62 * u, 32 * u); g.beginPath(); g.moveTo(x + 6 * u, y + 170 * u); g.lineTo(x + 68 * u, y + 170 * u); g.moveTo(x + 37 * u, y + 160 * u); g.lineTo(x + 37 * u, y + 192 * u); g.stroke();
    at("AB TEST", 9, 167.5, 5.5, 22); at("LUBE", 43, 167.5, 5.5, 14); at(`${4 + (i % 6)}-${91 + (i % 7)}`, 10, 179, 6, 18); at("QS 114", 10, 188.5, 6, 20); at(`${2 + (i % 8)}-${92 + (i % 6)}`, 42, 179, 6, 18);
  });
  const W = 2.5 * k, H = 0.95 * k, field = (n) => [(n % 2) * W, 4 * k + Math.floor(n / 2) * H];
  // the small stencils: a panel of what was tested and when; two lines for the sill
  { const [X, Y] = field(3), a = (s, x, y, h, w) => put(s, X + x * W, Y + y * H, h * H, w * W);
    g.fillStyle = "#0f0"; g.fillRect(X + 0.02 * W, Y + 0.05 * H, 0.17 * W, 0.9 * H); g.fillRect(X + 0.205 * W, Y + 0.05 * H, 0.175 * W, 0.62 * H);
    g.globalCompositeOperation = "lighter"; g.fillStyle = g.strokeStyle = "#f00"; g.lineWidth = 0.008 * H;
    g.strokeRect(X + 0.027 * W, Y + 0.075 * H, 0.156 * W, 0.85 * H); g.strokeRect(X + 0.212 * W, Y + 0.075 * H, 0.161 * W, 0.57 * H);
    ["COTS", "LUB 12-94", "INSP 3-01", "QS 114", "RPKD 7-98", "QV 88"].forEach((s, i) => { a(s, 0.034, 0.2 + i * 0.132, 0.095, 0.13 - (s.length < 7) * 0.05); if (i) g.fillRect(X + 0.027 * W, Y + (0.095 + i * 0.132) * H, 0.156 * W, 0.006 * H); });
    ["SHOP 2-99", "WHL 36", "BRG 6X11", "OIL 0"].forEach((s, i) => a(s, 0.22, 0.2 + i * 0.132, 0.095, 0.13 - (s.length < 7) * 0.04));
    a("KEEP HANDS CLEAR OF GATE", 0.41, 0.27, 0.19, 0.55); a("DO NOT STRIKE   SILL JACK HERE", 0.41, 0.57, 0.19, 0.55); g.globalCompositeOperation = "source-over"; }
  // letters that are none: fat, leaning on each other, sprayed in one go
  const P = [ // each: closed strokes through these points, in the field's own shares
    [[[0.05, 0.62], [0.07, 0.24], [0.19, 0.16], [0.25, 0.36], [0.17, 0.5], [0.26, 0.74], [0.12, 0.84]], [[0.27, 0.8], [0.25, 0.42], [0.34, 0.18], [0.45, 0.2], [0.42, 0.44], [0.36, 0.5], [0.46, 0.66], [0.38, 0.86]], [[0.46, 0.76], [0.49, 0.3], [0.6, 0.14], [0.69, 0.32], [0.6, 0.44], [0.68, 0.6], [0.63, 0.86], [0.52, 0.88]], [[0.69, 0.82], [0.68, 0.46], [0.74, 0.14], [0.9, 0.16], [0.95, 0.4], [0.86, 0.52], [0.95, 0.78], [0.82, 0.9]]],
    [[[0.04, 0.5], [0.12, 0.2], [0.27, 0.22], [0.24, 0.44], [0.3, 0.66], [0.18, 0.86], [0.07, 0.76]], [[0.28, 0.56], [0.33, 0.14], [0.46, 0.22], [0.48, 0.5], [0.55, 0.8], [0.38, 0.88]], [[0.53, 0.7], [0.5, 0.3], [0.6, 0.12], [0.73, 0.26], [0.7, 0.52], [0.74, 0.8], [0.62, 0.9]], [[0.75, 0.84], [0.72, 0.36], [0.82, 0.12], [0.96, 0.3], [0.9, 0.56], [0.95, 0.82]]],
    [[[0.04, 0.34], [0.2, 0.2], [0.31, 0.34], [0.27, 0.56], [0.33, 0.8], [0.14, 0.86], [0.08, 0.6]], [[0.33, 0.7], [0.32, 0.3], [0.45, 0.16], [0.57, 0.34], [0.52, 0.6], [0.58, 0.82], [0.4, 0.88]], [[0.59, 0.78], [0.58, 0.3], [0.7, 0.13], [0.79, 0.3], [0.88, 0.14], [0.96, 0.34], [0.9, 0.62], [0.94, 0.86], [0.76, 0.8]]],
  ];
  P.forEach((letters, n) => {
    const [X, Y] = field(n); let s = 7 + n * 31; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647), pt = ([a, b]) => [X + a * W, Y + b * H];
    const path = (l, off = 0) => { const q = l.map(pt), mid = (a, b) => [(a[0] + b[0]) / 2 + off, (a[1] + b[1]) / 2 + off]; g.beginPath(); g.moveTo(...mid(q[q.length - 1], q[0])); q.forEach((a, i) => g.quadraticCurveTo(a[0] + off, a[1] + off, ...mid(a, q[(i + 1) % q.length]))); g.closePath(); };
    g.save(); g.beginPath(); g.rect(X + 2, Y + 2, W - 4, H - 4); g.clip(); g.globalCompositeOperation = "lighter"; g.lineJoin = g.lineCap = "round";
    // (its shadow behind it, thick; the fill in passes that miss a little; the line; drips)
    g.strokeStyle = "#0b0"; g.lineWidth = 0.075 * H; for (const l of letters) { path(l, 0.03 * H); g.stroke(); }
    g.globalCompositeOperation = "source-over"; for (const l of letters) { path(l); g.fillStyle = "#c00"; g.fill(); }
    g.globalCompositeOperation = "lighter"; for (const l of letters) { g.save(); path(l); g.clip(); g.strokeStyle = "#500"; g.lineWidth = 0.05 * H; for (let i = 0; i < 16; i++) { const y = Y + (i / 15) * H; g.globalAlpha = 0.35 + 0.65 * rnd(); g.beginPath(); g.moveTo(X, y); g.lineTo(X + W, y - 0.1 * H + 0.05 * H * rnd()); g.stroke(); } g.restore(); }
    g.shadowColor = "#0f0"; g.shadowBlur = 0.03 * H; g.strokeStyle = "#0f0"; for (const l of letters) { g.lineWidth = (0.034 + 0.008 * rnd()) * H; path(l); g.stroke(); }
    // inner strokes that make them look like letters
    g.lineWidth = 0.028 * H; letters.forEach((l, i) => { const c = l.reduce((a, p) => [a[0] + p[0] / l.length, a[1] + p[1] / l.length], [0, 0]), [x, y] = pt(c), go = (...q) => { g.beginPath(); g.moveTo(x + q[0] * W, y + q[1] * H); for (let j = 2; j < q.length; j += 4) g.quadraticCurveTo(x + q[j] * W, y + q[j + 1] * H, x + q[j + 2] * W, y + q[j + 3] * H); g.stroke(); };
      [() => go(-0.05, 0.05, 0, -0.06, 0.045, -0.1), () => { go(-0.03, -0.2, -0.01, -0.1, -0.035, -0.02); go(0.03, 0.06, 0.015, 0.14, 0.032, 0.24); }, () => { go(0.045, -0.12, -0.02, -0.08, -0.015, 0.02, 0, 0.12, 0.045, 0.12); }, () => { go(-0.05, -0.08, 0.01, -0.02, 0.02, -0.2); go(-0.04, 0.2, 0, 0.1, 0.035, 0.18); }, () => { go(-0.012, 0.24, -0.01, 0.1, -0.02, 0.02); go(0.02, -0.24, 0.022, -0.14, 0.012, -0.05); }][(i * 2 + n * 3) % 5](); });
    // (and an arrow out of the last of them)
    { const [x, y] = pt([0.955, 0.3]); g.lineWidth = 0.04 * H; g.beginPath(); g.moveTo(x - 0.03 * W, y + 0.12 * H); g.quadraticCurveTo(x + 0.01 * W, y + 0.02 * H, x + 0.016 * W, y - 0.16 * H); g.moveTo(x - 0.004 * W, y - 0.09 * H); g.lineTo(x + 0.017 * W, y - 0.19 * H); g.lineTo(x + 0.034 * W, y - 0.07 * H); g.stroke(); }
    g.shadowBlur = 0; g.lineWidth = 0.007 * H; for (let i = 0; i < 9; i++) { const l = letters[Math.floor(rnd() * letters.length)], [x, y] = pt(l[Math.floor(rnd() * l.length)]); g.globalAlpha = 0.8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + 1, y + (0.06 + 0.2 * rnd()) * H); g.stroke(); }
    g.globalAlpha = 1; g.strokeStyle = "#00f"; g.lineWidth = 0.022 * H; for (const l of letters) { const [a, b] = [pt(l[1]), pt(l[2])]; g.beginPath(); g.moveTo(a[0] * 0.7 + b[0] * 0.3 + 0.012 * W, a[1] * 0.7 + b[1] * 0.3 + 0.07 * H); g.lineTo(a[0] * 0.35 + b[0] * 0.65 + 0.012 * W, a[1] * 0.35 + b[1] * 0.65 + 0.07 * H); g.stroke(); }
    // a scrawl beside it, by a thinner can
    g.strokeStyle = "#0d0"; g.lineWidth = 0.014 * H; g.beginPath(); let [x, y] = pt([0.78, 0.95]); g.moveTo(x, y); for (let i = 0; i < 7; i++) { const a = x + (0.012 + 0.02 * rnd()) * W, b = Y + (0.86 + 0.11 * rnd()) * H; g.quadraticCurveTo(x + 0.02 * W * rnd(), Y + (0.82 + 0.16 * rnd()) * H, a, b); x = a; } g.stroke();
    g.restore();
  });
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}

const WORN = /* glsl */ `
uniform sampler2D tCar, tCarN, tStencil; uniform vec3 uCSky, uCHouse; uniform vec2 uCOut; uniform vec4 uCSnow; uniform float uCDirect;
varying vec2 vCuv; varying vec3 vCoat; varying vec4 vCar; varying float vWay;
float fvAged = 0.6, fvMoonly = 1.0, fvSheen = 1.0, fvCave = 1.0;
// (a noise with its slope, for sheets that must bend smoothly)
vec3 cnG(vec2 p) { vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f), d = 6.0 * f * (1.0 - f); float a = fv_hash12(i), b = fv_hash12(i + vec2(1.0, 0.0)), c = fv_hash12(i + vec2(0.0, 1.0)), e = fv_hash12(i + 1.0); return vec3(mix(mix(a, b, u.x), mix(c, e, u.x), u.y), d * (vec2(b - a, c - a) + (a - b - c + e) * u.yx)); }
void cnCut(inout vec2 t, float at, float rate) { rate = abs(rate) < 1e-4 ? 1e-4 : rate; float q = -at / rate; if (rate > 0.0) t.y = min(t.y, q); else t.x = max(t.x, q); }
/** How much of the moon a place on the car still sees past the car itself (the place's shadow map stands still, the train does not). */
float cnMoon(vec3 p, vec3 n, float kind, float way) {
  vec3 m = ${MOON}; m.xz *= way; p += n * 0.012; p.x -= 8.45;
  if (kind > 1.5) { // (a round one: how long the way to the moon is inside it)
    float a = m.z * m.z + m.y * m.y, b = p.z * m.z + (p.y - 2.61) * m.y, c = p.z * p.z + (p.y - 2.61) * (p.y - 2.61) - 2.0, d = b * b - a * c, q = sqrt(max(d, 0.0)), t1 = (-b + q) / a, xx = p.x - b / a * m.x;
    return 1.0 - step(0.0, d) * smoothstep(0.04, 0.3, t1 - max((-b - q) / a, 0.02)) * smoothstep(7.4, 7.0, abs(xx));
  }
  vec2 t = vec2(0.02, 60.0); cnCut(t, p.z - 1.47, m.z); cnCut(t, -p.z - 1.47, -m.z); cnCut(t, p.y - 4.36, m.y); cnCut(t, 1.22 - p.y, -m.y);
  float half_ = kind < 0.5 ? 7.5 : 8.28; cnCut(t, p.x - half_, m.x); cnCut(t, -p.x - half_, -m.x);
  if (kind < 0.5) { cnCut(t, p.x - 5.03 - (p.y - 1.16) * 1.0556, m.x - m.y * 1.0556); cnCut(t, -p.x - 5.03 - (p.y - 1.16) * 1.0556, -m.x - m.y * 1.0556); }
  float lit = 1.0 - smoothstep(0.05, 0.3, t.y - t.x);
  // what hangs under it: the gates between the trucks, the sill, the tanks
  t = vec2(0.02, 60.0); cnCut(t, p.z - 1.05, m.z); cnCut(t, -p.z - 1.05, -m.z); cnCut(t, p.y - 1.3, m.y); cnCut(t, 0.45 - p.y, -m.y); cnCut(t, abs(p.x) - 7.6, 1e-4);
  return lit * (1.0 - 0.85 * smoothstep(0.1, 0.7, t.y - t.x));
}
float cnBox(vec2 p, vec2 a, vec2 b, float e) { vec2 q = smoothstep(a - e, a + e, p) * smoothstep(b + e, b - e, p); return q.x * q.y; }
void fvCar(inout vec3 col) {
  vec4 m = texture2D(tCar, vCuv); m.rgb = pow(m.rgb, vec3(0.4545));
  float open = m.r, edge = m.g, tight = m.b, seed = vCar.x, worn = vCar.y, grimy = vCar.z, kind = vCar.w, y = vWp2.y, x = vWp2.x - seed * 19.0;
  vec3 n0 = normalize(vNw), an = abs(n0);
  // the bake's own relief, in the sheet's slopes
  vec3 px = dFdx(vWp2), py = dFdy(vWp2); vec2 ux = dFdx(vCuv), uy = dFdy(vCuv); float fp = max(length(px), length(py));
  vec3 r1 = cross(py, n0), r2 = cross(n0, px), T = r1 * ux.x + r2 * uy.x, B = r1 * ux.y + r2 * uy.y; float big_ = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
  vec2 sl = texture2D(tCarN, vCuv).ra * 2.0 - 1.0; float det = dot(px, r1);
  vec3 Nb = normalize(T * big_ * sl.x * sign(det) + B * big_ * sl.y * sign(det) + n0 * sqrt(max(0.05, 1.0 - dot(sl, sl))));
  bool flat_ = an.y > 0.68;
  // (a tank is one round skin: its height is taken along the bend of it)
  bool tank = kind > 1.5; float round_ = length(vec2(vWp2.z, y - 2.61)); bool shell = tank && m.a > 0.83 && abs(round_ - 1.42) < 0.035 && min(x, ${LONG.toFixed(1)} - x) > 1.5;
  if (shell) flat_ = false;
  vec2 u = shell ? vec2(vWp2.x + (n0.z > 0.0 ? 0.0 : 7.3), 1.42 * asin(clamp((y - 2.61) / 1.42, -1.0, 1.0)) + 2.61) : flat_ ? vWp2.xz : an.x > 0.7 ? vec2(vWp2.z + seed * 3.0, y) : vec2(vWp2.x + (n0.z > 0.0 ? 0.0 : 7.3), y);
  float big = fv_fbm(u * 0.85 + seed * 7.3), mid = fv_fbm(u * 4.3 + seed * 3.1), fine = fv_noise(u * 41.0), grit = fv_noise(u * 137.0 + 5.0), small = fv_noise(mat2(0.8, 0.6, -0.6, 0.8) * u * 12.0 + 2.0 * mid), tex = mid * 0.46 + small * 0.27 + fine * 0.17 + grit * 0.10, grain = dot(fvSc, vec3(0.333)) - 1.0;
  float run = flat_ ? mid : fv_fbm(vec2(u.x * 7.0 + seed * 5.0, u.y * 0.42)), thread = flat_ ? fine : fv_noise(vec2(u.x * 38.0 + 3.0 * mid, u.y * 0.9 + seed)) * 0.6 + fv_noise(vec2(u.x * 91.0, u.y * 2.3)) * 0.4;
  float isBody = step(0.83, m.a), isZinc = step(0.5, m.a) - isBody, isUnder = 1.0 - step(0.16, m.a), isIron = 1.0 - isBody - isZinc - isUnder;
  vec3 iron = mix(vec3(0.050, 0.025, 0.017), vec3(0.165, 0.066, 0.027), clamp(mid * 1.25 + fine * 0.45 - 0.38, 0.0, 1.0)) * mix(vec3(1.0), fvSc, 0.85);
  float side = shell ? 1.0 : step(0.8, an.z), far_ = side * (n0.z > 0.0 ? 1.0 : 0.0), xm = min(x, ${LONG.toFixed(1)} - x), half2 = step(8.45, x);
  // where its sheets are joined: posts along it, a weld half way up, a chord above and a sill below
  bool hop = kind < 0.5; float b0 = tank ? 1.58 : hop ? 0.98 : 0.30, bw = tank ? (xm < 5.02 ? 3.44 : 6.86) : hop ? 1.245 : 1.0683, foot = tank ? 1.1 : hop ? 1.41 : 1.44, seam = tank ? (xm < 5.02 ? 2.02 : 2.40) : hop ? 2.62 : 2.70, head = tank ? 4.03 : hop ? 4.15 : 4.13, skin = hop ? 1.49 : 1.44;
  float bay = tank ? (xm < 5.02 ? (xm - 1.58) / 3.44 : 1.0 + (xm - 5.02) / 6.86) : (xm - b0) / bw, bi = floor(bay), s = fract(bay), door = hop || tank ? 0.0 : step(6.72, xm), sheet = tank ? float(shell) : side * isBody * (1.0 - door) * step(abs(vWp2.z), skin + 0.03) * step(foot, y) * step(y, head);
  float toPost = min(s, 1.0 - s) * bw, toSeam = abs(y - seam), upper = step(seam, y); vec2 id = vec2(bi + 13.0 * half2 + 31.0 * far_, upper + seed * 5.0);
  float r0 = fv_hash12(id + 0.37), r5 = fv_hash12(id + 7.7);
  // no sheet is flat: each has sprung in or out between its posts, drawn itself into short waves along its welds, and been hit
  vec2 dent = vec2(0.0); float ding = 0.0;
  if (side > 0.5) {
    vec3 g1 = cnG(u * 1.45 + seed * 3.7), g2 = cnG(u * vec2(5.1, 3.6) + seed), g3 = cnG(u * 2.3 + seed * 11.0 + 40.0);
    dent += g1.yz * 1.45 * 0.015 * (0.35 + 0.65 * sheet) + g2.yz * vec2(5.1, 3.6) * 0.0022;
    float hit = smoothstep(0.80, 0.93, g3.x) * (hop ? smoothstep(2.6, 1.6, y) * 0.8 + 0.2 : 1.0); dent -= g3.yz * 2.3 * 0.05 * hit; ding = hit;
    if (sheet > 0.5) {
      float z0 = upper > 0.5 ? seam : foot, zh = upper > 0.5 ? head - seam : seam - foot, v = clamp((y - z0) / zh, 0.0, 1.0), A = (tank ? 0.010 : 0.034) * (r0 - 0.36), A2 = (tank ? 0.0 : 0.014) * (r5 - 0.5), dir = half2 > 0.5 ? -1.0 : 1.0;
      dent += vec2(dir * A * 3.1416 / bw * cos(3.1416 * s) * sin(3.1416 * v), A * 3.1416 / zh * sin(3.1416 * s) * cos(3.1416 * v));
      dent += vec2(dir * A2 * 3.1416 / bw * cos(3.1416 * s) * sin(6.2832 * v), A2 * 6.2832 / zh * sin(3.1416 * s) * cos(6.2832 * v));
      float w1 = u.x * 21.0 + 5.0 * g1.x, w2 = y * 17.0 + 6.0 * g1.x + r0 * 9.0, near1 = exp(-toSeam * 9.0), near2 = exp(-toPost * 13.0);
      dent += vec2(0.062 * cos(w1) * near1 * (0.4 + g2.x), -sign(y - seam) * 0.026 * sin(w1) * near1) + vec2(0.0, 0.055 * cos(w2) * near2 * (0.4 + g2.x));
    }
  }
  // rivets, where it was riveted: two rows down each post of a box car, one along its sill
  float rivet = 0.0, ring = 0.0; vec2 dome = vec2(0.0);
  if (!hop && !tank && side > 0.5 && isBody > 0.5 && door < 0.5 && fp < 0.02) {
    vec2 q = vec2(min(abs(s * bw - 0.092), abs((1.0 - s) * bw - 0.092)), (fract(y / 0.105) - 0.5) * 0.105); float sx = s < 0.5 ? sign(s * bw - 0.092) : -sign((1.0 - s) * bw - 0.092); if (half2 > 0.5) sx = -sx;
    float d = length(q), R = 0.0125, ok = step(foot + 0.06, y) * step(y, head - 0.05) * smoothstep(0.02, 0.008, fp);
    rivet = smoothstep(R + fp * 0.6, R - fp * 0.6, d) * ok; ring = smoothstep(0.034, 0.012, d) * ok; dome = vec2(q.x * sx, q.y) / R * rivet * 0.85;
  }
  dent *= min(1.0, 0.17 / max(length(dent), 1e-4)); // (never so steep that snow would lie on it)
  // --- the paint: an older coat under the last one, chalked by the sun, washed by the rain
  float lum = dot(vCoat, vec3(0.26, 0.6, 0.14)), h1 = fv_hash12(vec2(seed, 3.3)); vec3 old = lum < 0.05 ? vec3(0.085, 0.066, 0.054) : lum > 0.22 ? (h1 < 0.5 ? vec3(0.155, 0.062, 0.043) : vec3(0.10, 0.125, 0.12)) : (h1 < 0.5 ? vec3(0.31, 0.28, 0.215) : vec3(0.235, 0.145, 0.062));
  float high = smoothstep(1.5, 4.3, y), ink = 0.0;
  vec3 coat = vCoat * mix(1.0, 0.80 + 0.40 * r5, sheet); // (a sheet renewed, a sheet that took the paint otherwise)
  float chalk = clamp(0.10 + 0.36 * high * smoothstep(0.25, 0.7, big) + 0.22 * (mid - 0.4) + 0.25 * step(0.86, r0) * sheet, 0.0, 0.72);
  coat = mix(coat, vec3(lum * 1.35 + 0.045) * vec3(1.0, 0.985, 0.95), chalk);
  float wash = smoothstep(0.38, 0.72, run) * 0.6 + smoothstep(0.45, 0.8, thread) * 0.4; coat *= 0.74 + 0.30 * mid + 0.34 * wash;
  // soot and black water off the roof, longest beside the posts
  float drop = max(head - y, 0.0), soot = flat_ ? 0.0 : smoothstep(0.42, 0.7, thread * 0.5 + run * 0.5 + 0.10 * exp(-toPost * 9.0) * sheet) * exp(-drop * mix(0.65, 2.2, fv_noise(vec2(u.x * 5.0, seed)))) * step(foot, y);
  coat *= 1.0 - 0.50 * soot;
  // --- stencils
  float from = n0.z > 0.0 ? x : ${LONG.toFixed(1)} - x; bool plate_ = tank ? shell : side > 0.5 && abs(abs(vWp2.z) - skin) < 0.06; vec2 sx_ = dFdx(vec2(from, y)), sy_ = dFdy(vec2(from, y)); float rubbed = smoothstep(0.80, 0.52, mid * 0.6 + thread * 0.3 + 0.16 * fine + grain * 0.2);
  vec3 white = vec3(0.50, 0.485, 0.44) * (0.8 + 0.3 * mid), black = vec3(0.032, 0.031, 0.030), inkc = lum > 0.17 ? black : white;
  vec4 cell_ = tank ? vec4(2.75, 1.78, 0.9, 1.72) : hop ? vec4(3.575, 1.86, 1.0, 2.0) : vec4(2.545, 1.72, 0.86, 1.9); vec2 q = (vec2(from, y) - cell_.xy) / cell_.zw;
  if (plate_ && q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
    // (painted over a patch where an earlier owner's mark was)
    float patch_ = cnBox(q, vec2(0.02, 0.635 + 0.01 * mid), vec2(0.97, 0.985), 0.006); coat = mix(coat, mix(vCoat * (h1 < 0.4 ? 0.62 : 1.18), coat, 0.25), patch_ * 0.8);
    float c = floor(seed + 0.5); vec2 a = vec2((mod(c, 5.0) + q.x) / 5.0, 1.0 - (floor(c / 5.0) + 1.0 - q.y) * 2.0 / ${MARKS.toFixed(2)}), k = vec2(0.2 / cell_.z, 2.0 / (cell_.w * ${MARKS.toFixed(2)}));
    ink = textureGrad(tStencil, a, sx_ * k, sy_ * k).r * (0.40 + 0.6 * rubbed); coat = mix(coat, inkc, ink * 0.92);
  }
  // the small ones: a black panel of tests by the far end, lines of warning low down, all from the last strip
  if (side > 0.5) {
    vec4 at_ = vec4(0.0); // left, foot, width, height; where it lies in the strip
    vec2 o = vec2(0.0), z = vec2(1.0); bool panel = false;
    if (plate_) { vec2 p1 = tank ? vec2(12.3, 1.74) : hop ? vec2(12.33, 1.52) : vec2(12.52, 1.56); if (from > p1.x && from < p1.x + 0.62 && y > p1.y && y < p1.y + 0.52) { q = (vec2(from, y) - p1) / vec2(0.62, 0.52); o = vec2(0.02, 0.05); z = vec2(0.36, 0.9); panel = true; at_.z = 0.62; at_.w = 0.52; } }
    float sy0 = hop ? 1.235 : 1.27; // (on the sill)
    if (!panel && !tank && abs(vWp2.z) > skin && y > sy0 && y < sy0 + 0.115) { float w = 1.5, k0 = from < 8.45 ? 4.9 : 10.4; if (from > k0 && from < k0 + w) { q = vec2((from - k0) / w, (y - sy0) / 0.115); o = vec2(0.40, from < 8.45 ? 0.70 : 0.40); z = vec2(0.58, 0.24); at_.z = w; at_.w = 0.115; } }
    if (at_.z > 0.0) {
      vec2 cell = vec2(0.5, 0.95 / ${MARKS.toFixed(2)}), a = vec2(0.5, 0.0) + (o + q * z) * cell, k = z * cell / at_.zw; vec3 t = textureGrad(tStencil, a, sx_ * k, sy_ * k).rgb;
      coat = mix(coat, black * 1.3, t.g * 0.93); coat = mix(coat, panel ? white : inkc, t.r * (0.5 + 0.5 * rubbed)); ink = max(ink, t.r);
    }
    // strips of yellow foil along the foot, for a car across a road at night
    float e1 = fract((from - 0.35) / 2.9) * 2.9, yb = tank ? 1.60 : hop ? 1.445 : 1.475, foil = plate_ ? cnBox(vec2(e1, y), vec2(1.62, yb), vec2(2.08, yb + 0.095), 0.004) * step(0.12, fv_hash12(vec2(floor((from - 0.35) / 2.9), seed))) * (1.0 - smoothstep(0.62, 0.7, mid + 0.2 * thread)) : 0.0;
    coat = mix(coat, mix(vec3(0.62, 0.40, 0.045), vec3(0.75, 0.55, 0.12), step(0.5, fract((from + y) * 26.0)) * step(0.5, fract((from - y) * 26.0))), foil * 0.92); fvSheen += 1.2 * foil;
  }
  // --- where the last coat has flaked to the one before, that to the primer, and that to the iron; by its welds first
  float seams = sheet * max(exp(-toSeam * 22.0), 0.75 * exp(-toPost * 20.0) + 0.0), low1 = exp(-max(y - foot, 0.0) * 5.0) * side * (hop ? 1.0 : 0.8), hung = side * exp(-abs(y - head) * 14.0);
  // (under the ladder's feet, round the gate and at the foot of the slope sheet it never dried)
  float ends_ = side * (smoothstep(0.75, 0.35, xm) * 0.5 + (hop ? 0.8 * exp(-abs(y - (3.5 - (xm - 0.95) * 0.947)) * 9.0) * step(xm, 3.6) : 0.0)) + (hop && y < 1.2 ? 0.5 : 0.0);
  float peel = big * 0.55 + tex * 0.75 + 0.12 * seams + 0.10 * low1 + 0.06 * ends_ + 0.12 * edge + worn * 0.8, older = smoothstep(0.775, 0.79, peel);
  coat = mix(coat, old * (0.78 + 0.45 * mid) * (0.8 + 0.3 * wash), older * 0.86 * isBody);
  float v = big * 0.30 + tex * 0.95 + run * 0.10 + grain * 0.08 + 0.24 * edge + 0.10 * tight + 0.24 * seams + 0.16 * low1 + 0.13 * ends_ + 0.12 * hung + 0.12 * ding + 0.12 * ring + worn;
  float bare = smoothstep(0.945, 0.975, v), by_ = smoothstep(0.78, 0.96, v), primer = smoothstep(0.925, 0.935, v);
  coat = mix(coat, coat * vec3(0.86, 0.60, 0.40) + vec3(0.012, 0.004, 0.0), by_ * 0.8);
  // what has run down from every weld and bolt that bled: thin threads, each of its own length
  float lineage = 0.0;
  if (!flat_) {
    float col_ = fv_noise(vec2(u.x * 23.0, seed + bi)), colb = fv_noise(vec2(u.x * 57.0 + 9.0, seed)), len = 0.10 + 1.15 * col_ * col_ * col_, th = smoothstep(0.50, 0.80, col_ * 0.62 + colb * 0.38 + 0.10 * worn);
    float d1 = seam - y, d2 = head - y; lineage = sheet * (step(0.0, d1) * exp(-d1 / len) + 0.7 * step(0.0, d2) * exp(-d2 / (len * 0.8))) * th;
    lineage = max(lineage, smoothstep(0.52, 0.76, run + 0.12 * tight + 0.08 * ends_) * (0.25 + 0.75 * smoothstep(0.42, 0.64, big + worn)) * 0.8 * smoothstep(0.3, 0.65, thread + 0.1));
  }
  coat = mix(coat, mix(vec3(0.19, 0.078, 0.030), vec3(0.085, 0.038, 0.022), mid), clamp(lineage, 0.0, 1.0) * 0.66);
  coat = mix(coat, vec3(0.20, 0.072, 0.045), (primer - bare) * 0.8);
  // (what was spilled at the manway, dried on its way down)
  if (shell) { float spill = smoothstep(1.35, 0.25, abs(x - 8.45) + 1.3 * (thread - 0.5) + 0.7 * (run - 0.45)) * smoothstep(1.2 + 1.2 * run, 3.4, y); coat = mix(coat, h1 < 0.5 ? vec3(0.21, 0.19, 0.155) * (0.6 + 0.8 * thread) : vec3(0.022, 0.019, 0.016), spill * 0.72); }
  // --- what was sprayed on it in the yards at night
  float tag = 0.0;
  if (side > 0.5) {
    float c = floor(seed + 0.5), w = -1.0; vec2 p0 = vec2(0.0), sz = vec2(3.7, 1.42); vec3 fill = vec3(0.4), line = black; bool ours = n0.z * vWay < 0.0;
    if (c == 1.0) { w = ours ? 0.0 : 2.0; p0 = vec2(ours ? 6.2 : 9.0, 1.44); fill = ours ? vec3(0.34, 0.40, 0.44) : vec3(0.5, 0.26, 0.05); line = ours ? vec3(0.025, 0.03, 0.05) : vec3(0.12, 0.02, 0.03); }
    if (c == 2.0) { w = 1.0; p0 = vec2(ours ? 1.0 : 11.7, 1.42); fill = vec3(0.10, 0.27, 0.29); line = vec3(0.04, 0.035, 0.05); }
    if (c == 5.0) { w = ours ? 2.0 : 0.0; p0 = vec2(ours ? 11.4 : 1.2, 1.42); fill = vec3(0.38, 0.17, 0.24); line = vec3(0.42, 0.41, 0.38); }
    if (w >= 0.0) {
      q = (vec2(from, y) - p0) / sz;
      if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
        vec2 cell = vec2(0.5, 0.95 / ${MARKS.toFixed(2)}), a = vec2(mod(w, 2.0) * 0.5, (1.0 - floor(w / 2.0)) * cell.y) + q * cell, k = cell / sz; vec3 t = textureGrad(tStencil, a, sx_ * k, sy_ * k).rgb;
        float fade = (0.55 + 0.45 * smoothstep(0.78, 0.5, mid * 0.7 + thread * 0.35)) * (1.0 - 0.75 * bare), mist = 0.8 + 0.35 * fv_noise(u * vec2(3.0, 9.0)) ; tag = max(t.r, t.g) * fade;
        coat = mix(coat, fill * mist * mix(1.12, 0.72, q.y), smoothstep(0.25, 0.7, t.r) * 0.82 * fade); coat = mix(coat, line, smoothstep(0.32, 0.6, t.g) * 0.9 * fade); coat = mix(coat, vec3(0.55, 0.54, 0.5), smoothstep(0.35, 0.65, t.b) * 0.75 * fade);
      }
    }
  }
  coat = mix(coat, iron * mix(0.70, 1.15, smoothstep(0.97, 1.1, v)), bare);
  vec3 zinc = vec3(0.225, 0.235, 0.24) * (0.62 + 0.6 * mid) * mix(vec3(1.0), fvSc, 0.3); zinc = mix(zinc, iron, smoothstep(0.56, 0.74, mid + 0.35 * tight + 0.3 * worn + 0.2 * run + 0.15 * edge));
  vec3 rod_ = mix(iron * 1.15, mix(vCoat, old, 0.3) * 0.75, 0.6 * smoothstep(0.54, 0.42, mid + 0.25 * edge)), under = mix(vec3(0.062, 0.051, 0.043) * mix(vec3(1.0), fvSc, 0.6) * (0.7 + 0.7 * mid), iron, 0.65 * smoothstep(0.4, 0.62, mid));
  // (rungs and grabs are rubbed to bright iron where gloves take them)
  rod_ = mix(rod_, vec3(0.17, 0.155, 0.14), 0.55 * smoothstep(0.45, 0.8, edge + 0.3 * mid) * step(1.25, y));
  col = coat * isBody + zinc * isZinc + rod_ * isIron + under * isUnder;
  // the road's dirt: a pale dust all along the foot, brown brake dust in a fan over each truck, thrown up in streaks; held in corners, lying on what is flat
  float truck = exp(-(xm - 1.95) * (xm - 1.95) / 1.32), low = smoothstep(1.0, -0.15, y - 0.95 - 1.25 * truck * (0.35 + grimy) - 1.7 * (mid - 0.46) - 1.5 * (run - 0.45)) * (0.40 + 0.5 * grimy), held = smoothstep(0.25, 0.8, tight + 0.5 * (mid - 0.5)) * (0.35 + 0.45 * grimy), lie = smoothstep(0.7, 0.95, n0.y) * 0.4 * smoothstep(0.3, 0.7, big + 0.2 * mid);
  float dirt = clamp(max(low, held) + lie, 0.0, 0.88) * (0.72 + 0.28 * fine) * (0.75 + 0.35 * thread);
  col = mix(col, mix(vec3(0.125, 0.105, 0.080), vec3(0.082, 0.050, 0.034), clamp(truck + 0.6 * (run - 0.5), 0.0, 1.0)) * (0.65 + 0.7 * mid), dirt);
  // black grease and oil at the gates' racks and where the cylinder and the journals weep
  float oil = isIron * (1.0 - step(0.75, y)) * smoothstep(0.35, 0.6, big + 0.3 * tight) + isUnder * smoothstep(0.62, 0.75, run) * 0.6; col = mix(col, vec3(0.016, 0.014, 0.012), clamp(oil, 0.0, 1.0) * 0.7);
  fvCave = mix(0.42, 1.0, smoothstep(0.05, 0.85, open)) * (1.0 - 0.4 * smoothstep(0.35, 0.9, tight)); col *= mix(1.0, fvCave, 0.75) * (1.0 - 0.35 * (ring - rivet));
  fvAged = mix(mix(0.50 + 0.22 * mid + 0.22 * chalk + 0.12 * grain, 0.92, dirt), 0.86, bare * isBody); if (isBody < 0.5) fvAged = mix(isZinc > 0.5 ? 0.60 : 0.74, 0.92, dirt); fvAged = mix(fvAged, 0.30, clamp(oil, 0.0, 1.0) * 0.8);
  // relief: the film's edge and its blisters, and what the scan says of bare iron
  float h = 0.0014 * (1.0 - bare) + 0.0009 * (1.0 - older) + 0.0022 * mid * by_;
  vec3 scan = normalize(fvSn) - n0, G = (dFdx(h) * r1 + dFdy(h) * r2) * sign(det) / max(abs(det), 1e-9);
  G *= min(1.0, 0.6 / max(length(G), 1e-5)) * (1.0 - smoothstep(0.003, 0.01, fp)) * isBody;
  fvSn = normalize(Nb + scan * mix(0.16, 0.9, max(bare, 1.0 - isBody)) - G - vec3(dent.x - dome.x, 0.0, 0.0) - (dent.y - dome.y) * normalize(vec3(0.0, 1.0, 1e-3) - n0 * n0.y)); fvSn.xz *= vWay;
  fvMoonly = cnMoon(vec3(x, y, vWp2.z), n0, kind, vWay);
}
/** What reaches the side in the moon's shade: the sky over the trees, the snow's light from below, and the house, whose windows slide along the sheets as they pass, bent by every dent. */
vec3 cnFill(vec3 p, vec3 n, vec3 eye, vec3 alb) {
  float ro = fvAged, nov = clamp(dot(n, eye), 0.0, 1.0), snow = 0.25 + 0.75 * smoothstep(0.0, 0.5, uCSnow.x);
  vec3 moonlit = uCDirect * vec3(0.62, 0.74, 1.0), sky = uCSky + 0.03 * moonlit;
  // (sharper than a plain fill, so that a sheet's bulge has a light and a dark side)
  float up = clamp(0.5 + 0.5 * dot(n, normalize(vec3(0.12, 0.78, -0.62))) * 1.0, 0.0, 1.0), dn = clamp(0.5 - 0.62 * n.y, 0.0, 1.0);
  vec3 E = sky * 1.05 * up * up + (sky * 0.35 + moonlit * 0.11) * dn * dn * snow * mix(1.0, 0.55, smoothstep(1.0, 4.4, p.y));
  vec3 out_ = alb * 0.318 * E * fvCave;
  vec3 r = reflect(-eye, n); float F = (0.05 + 0.20 * pow(1.0 - nov, 3.0)) * (1.0 - 0.75 * smoothstep(0.55, 0.95, ro)) * fvSheen, soft = 0.08 + 0.75 * ro * ro;
  vec3 seen = 0.6 * mix(moonlit * 0.055 * snow + sky * 0.08, mix(sky * 0.05, sky * 0.55 + moonlit * 0.03, smoothstep(0.16 - soft * 0.4, 0.34 + soft * 0.4, r.y)), smoothstep(-soft * 0.4, soft * 0.4, r.y));
  if (r.z < -0.04) {
    float t = (p.z + 2.08) / -r.z, w = t * soft * 0.42; vec2 at = p.xy + r.xy * t; vec3 warm = uCHouse;
    if (t > 0.0) { for (int i = 0; i < 2; i++) { vec2 q = abs(at - vec2(i == 0 ? -2.4 : 2.4, 1.55)); vec2 c = smoothstep(vec2(0.62, 0.58) + w, vec2(0.62, 0.58) - w, q) * min(vec2(1.0), vec2(0.62, 0.58) / w * 0.8); seen += warm * uCOut.y * 8.0 * c.x * c.y; }
      vec2 q = at - vec2(0.0, 2.2); seen += warm * uCOut.x * 3.0 * exp(-dot(q, q) / (w * w * 0.5 + 0.02)) / (w * w + 0.05); }
  }
  out_ += seen * F * fvCave;
  // the two signals down the line, red on whatever stands beside them
  for (int i = 0; i < 2; i++) { vec3 L = (i == 0 ? vec3(40.4, 4.73, 7.85) : vec3(-35.4, 4.73, 12.55)) - p; float d2 = dot(L, L); out_ += (alb * 0.318 + 0.02) * vec3(1.0, 0.03, 0.015) * 1.3 * max(dot(n, L) / sqrt(d2) + 0.15, 0.0) / (d2 + 1.0); }
  return out_;
}`;

const HOOK = "getDirectionalLightInfo( directionalLight, directLight );";
const NEAR = 14, KINDS = ["hopper", "boxcar", "tank"];
/** The cars' meshes, two or three draws in all, in the train's frame; first: the first car's front, step: from one to the next, top: the rails. */
export async function cars({ env, uniforms, first, step, top }) {
  const [shapes, light, ...pics] = await Promise.all([built("cars"), built("carsfar", ""), ...KINDS.flatMap((k) => [k, k + "-n"]).map((f) => photo("built/" + f + (FINE ? "" : "1"), { anisotropy: FINE ? 12 : 4 }))]), tStencil = { value: stencils() }, out = [];
  for (const [n, kind] of KINDS.entries()) {
    const mine = LIST.map((l, i) => [l, i]).filter(([l]) => l[0] === kind), N = mine.length;
    const each = mine.map(([[, c, worn, dirt, turned], i]) => ({ at: first + (i + 0.5) * step, coat: COATS[c], car: [i, worn, dirt, n], way: turned ? -1 : 1, set: new THREE.Matrix4().makeRotationY(turned ? Math.PI : 0).setPosition(first + i * step + (turned ? LONG : 0), top, 0) }));
    const own = (g) => { const geo = g.clone(); for (const [k, w] of [["aCoat", 3], ["aCar", 4], ["aWay", 1]]) geo.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(N * w), w)); return geo; };
    const fill = (mesh, list) => { list.forEach((q, k) => { mesh.setMatrixAt(k, q.set); mesh.geometry.attributes.aCoat.array.set(q.coat, k * 3); mesh.geometry.attributes.aCar.array.set(q.car, k * 4); mesh.geometry.attributes.aWay.array[k] = q.way; }); for (const k of ["aCoat", "aCar", "aWay"]) mesh.geometry.attributes[k].needsUpdate = true; mesh.instanceMatrix.needsUpdate = true; mesh.count = list.length; };
    const m = paintMaterial({ env, uniforms, color: 0xffffff, rough: 0.6, metal: 0, rust: 0, kind: KIND.paint }), ob = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      ob(s, r);
      Object.assign(s.uniforms, { uTrainT: uniforms.uTime, tCar: { value: pics[n * 2] }, tCarN: { value: pics[n * 2 + 1] }, tStencil, uCSky: YARD.uYSky, uCHouse: YARD.uYHouse, uCOut: YARD.uOutside, uCSnow: SNOW.uSnow, uCDirect: NIGHT.uDirect });
      s.vertexShader = s.vertexShader
        .replace("#include <common>", "#include <common>\nuniform float uTrainT; attribute vec3 aCoat; attribute vec4 aCar; attribute float aWay; varying vec2 vCuv; varying vec3 vCoat; varying vec4 vCar; varying float vWay;")
        // (each car rocks on its springs, a beat of its own)
        .replace("#include <begin_vertex>", `#include <begin_vertex>
  vCuv = uv; vCoat = aCoat; vCar = aCar; vWay = aWay;
  { float up = max(position.y - 0.7, 0.0); transformed.z += up * (0.0045 * sin(uTrainT * 4.1 + aCar.x * 2.3) + 0.0025 * sin(uTrainT * 9.7 + aCar.x * 5.1)); transformed.y += 0.006 * sin(uTrainT * 6.3 + aCar.x * 1.7); }`)
        .replace(/vWp2 = \(modelMatrix \* vec4\((?:position|transformed), 1\.0\)\)\.xyz; vNw = normalize\([^;]*;/, "vWp2 = position + vec3(aCar.x * 19.0, 0.0, 0.0); vNw = normal;");
      if (!s.vertexShader.includes("vNw = normal;")) console.warn("cars.js: materials.js has changed");
    };
    m.customProgramCacheKey = () => "fv-cars";
    surface(m, "rust", { size: 0.9, k: 0, axis: 0, sl: 1.2, code: "fvCar(diffuseColor.rgb);", key: "cars" });
    const o2 = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => { o2(s, r); s.fragmentShader = s.fragmentShader.replace("fv_r = fvSr;", "fv_r = fvAged;").replace("void main() {", `${WORN}\nvoid main() {`)
        .replace(HOOK, `${HOOK}\ndirectLight.color *= fvMoonly * 0.62;`)
        .replace("#include <lights_physical_fragment>", "#include <lights_physical_fragment>\ntotalEmissiveRadiance += cnFill((-vViewPosition - viewMatrix[3].xyz) * mat3(viewMatrix), normalize(normal * mat3(viewMatrix)), normalize(vViewPosition) * mat3(viewMatrix), diffuseColor.rgb);");
      if (!s.fragmentShader.includes("*= fvMoonly")) console.warn("cars.js: the light loop has changed"); };
    m.envMapIntensity = 0.03;
    // whole where one stands by it, a lighter shape from NEAR metres on
    const [near, away] = [shapes, light].map((from) => { const o = new THREE.InstancedMesh(own(from[kind].geo), m, N); o.name = kind; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.userData.moves = true; out.push(o); return o; });
    const eye = new THREE.Vector3(), back = new THREE.Matrix4(); let was = "";
    fill(near, each); fill(away, []);
    near.onBeforeRender = (r, sc, cam) => {
      if (cam.isOrthographicCamera) return;
      eye.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(back.copy(near.matrixWorld).invert());
      const is = each.map((q, k) => (Math.hypot(Math.max(0, Math.abs(q.at - eye.x) - step / 2), eye.z) < NEAR + (was[k] === "1" ? 1 : 0) ? "1" : "0")).join("");
      if (is === was) return;
      was = is; fill(near, each.filter((q, k) => is[k] === "1")); fill(away, each.filter((q, k) => is[k] !== "1"));
    };
  }
  return out;
}
