// The inside of the house: a furnished room behind real glass. Everything in
// it is one mesh with one material. Its light (four lamps and the hearth) is
// worked out once, corner by corner, when the page loads: soft shadows from
// the furniture and the dimness of corners, so drawing it costs next to
// nothing. The hearth's share is kept apart, so it can flicker.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { solid } from "./kit.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z), H = Math.PI / 2;
export const LOG_R = 0.15, COURSE = 0.285;
export const HOUSE = { x0: -4.4, x1: 4.4, z0: -9.4, z1: -2.2, h: 6.3, eave: 3.3 };
// openings: [from, to, bottom, top] along each wall; heights fall between logs
export const DOOR = [-0.65, 0.65, 0, 2.2875];
export const WINDOWS = {
  front: [[1.45, 3.35, 0.8625, 2.2875], [-3.35, -1.45, 0.8625, 2.2875]],
  back: [[1.7, 3.1, 1.1475, 2.2875]],
  left: [[-5.2, -3.6, 1.005, 2.145]], // x0's wall
  right: [[-4.6, -3.2, 1.29, 2.145]], // x1's wall
};
const R = (() => { let s = 7717; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; })();
const PH = { none: 0, wood: 1, boards: 2, rock: 3, cloth: 4, art: 5, plaid: 6 };

// the lamps: where, colour times strength, how big the glowing thing is
const WARM = [1.0, 0.74, 0.48];
const LAMPS = [
  { p: [0, 2.72, -5.3], c: WARM, k: 0.62, r: 0.14 }, // the lantern over the room
  { p: [3.55, 1.5, -8.5], c: WARM, k: 0.42, r: 0.13 }, // the floor lamp by the sofa
  { p: [-3.72, 1.3, -5.05], c: WARM, k: 0.26, r: 0.09 }, // the desk lamp
  { p: [-3.7, 1.52, -8.15], c: WARM, k: 0.4, r: 0.13 }, // the lamp in his corner
  { p: [3.6, 1.95, -3.9], c: [1.0, 0.74, 0.46], k: 0.24, r: 0.1 }, // over the counter
];
const HEARTH = { p: [0, 0.72, -8.35], k: 0.85, r: 0.2 };
export const HEARTH_FIRE = { x: 0, y: 0.34, z: -8.86, r: 0.2, h: 0.42 };

const parts = [], boxes = [], solids = [];
/** One piece: its shape, colour, photograph, how glossy, how much it glows. */
function put(g, color, { ph = 0, gloss = 0, emit = 0, axis = 0, uv = null, jitter = 0.1 } = {}) {
  const n = g.attributes.position.count, c = new THREE.Color(color), l = 1 + (R() - 0.5) * 2 * jitter;
  const col = new Float32Array(n * 3), m = new Float32Array(n * 4), uvs = new Float32Array(n * 2), seed = R() * 7;
  const src = g.attributes.uv;
  for (let i = 0; i < n; i++) {
    col.set([c.r * l, c.g * l, c.b * l], i * 3);
    m.set([ph + axis * 0.25, gloss, emit, seed], i * 4);
    if (uv) uvs.set([uv[0] + src.getX(i) * uv[2], uv[1] + src.getY(i) * uv[3]], i * 2);
  }
  const o = new THREE.BufferGeometry();
  o.setAttribute("position", g.attributes.position);
  o.setAttribute("normal", g.attributes.normal);
  o.setAttribute("aCol", new THREE.BufferAttribute(col, 3));
  o.setAttribute("aM", new THREE.BufferAttribute(m, 4));
  o.setAttribute("aUv", new THREE.BufferAttribute(uvs, 2));
  o.setIndex(g.index ?? [...Array(n).keys()]);
  parts.push(o);
}
const seg = (l, s = 0.22) => Math.max(1, Math.min(48, Math.round(l / s)));
const bx = (w, h, d, x, y, z, ry = 0, s) => { const g = new THREE.BoxGeometry(w, h, d, seg(w, s), seg(h, s), seg(d, s)); if (ry) g.rotateY(ry); return g.translate(x, y, z); };
const rb = (w, h, d, r, x, y, z, ry = 0, rx = 0, rz = 0) => new RoundedBoxGeometry(w, h, d, r < 0.045 ? 1 : 2, r).rotateX(rx).rotateZ(rz).rotateY(ry).translate(x, y, z);
const cy = (r0, r1, h, x, y, z, n = 20) => new THREE.CylinderGeometry(r1, r0, h, n, seg(h)).translate(x, y + h / 2, z);
function rodI(a, b, r, n = 10, r1 = r) {
  const d = b.clone().sub(a), l = d.length();
  return new THREE.CylinderGeometry(r1, r, l, n, seg(l)).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize())).translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
}
/** What a piece of furniture shades, and (stop) what a walker bumps into. */
function block(x0, x1, y0, y1, z0, z1, stop = true) {
  boxes.push([x0, y0, z0, x1, y1, z1]);
  if (stop) solids.push(solid((x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2));
}

const LOGC = 0xa8764c, BOARD = 0x8a5a32, DARKW = 0x4a2d1a, TRIMC = 0x6e4526;

/** Courses of a log wall, cut round its openings. each(from, to, y) */
export function courses(a0, a1, y0, top, holes, each) {
  for (let y = y0; y < top; y += COURSE) {
    let s = [[a0, a1]];
    for (const [h0, h1, b, t] of holes) if (y > b && y < t) s = s.flatMap(([p, q]) => [[p, Math.min(q, h0)], [Math.max(p, h1), q]]).filter(([p, q]) => q - p > 0.04);
    for (const [p, q] of s) each(p, q, y);
  }
}
/** The gable's courses over the eaves, shortening to the ridge. */
export function gable(each) {
  const { z0, z1, h, eave } = HOUSE, cz = (z0 + z1) / 2;
  for (let y = LOG_R + COURSE / 2 + COURSE * 11; y < h - 0.25; y += COURSE) {
    const half = Math.min((z1 - z0) / 2, ((h - y - 0.1) / (h - eave)) * ((z1 - z0) / 2));
    if (half > 0.15) each(cz - half, cz + half, y);
  }
}

function shell() {
  const { x0, x1, z0, z1, h, eave } = HOUSE, cz = (z0 + z1) / 2, IN = 0.2;
  const log = (a, b) => put(rodI(a, b, LOG_R, 10), LOGC, { ph: PH.wood, axis: Math.abs(a.x - b.x) > 0.01 ? 0 : 2, gloss: 0.12, jitter: 0.16 });
  const chink = (g) => put(g, 0xa3937a, { ph: PH.rock, jitter: 0.05 });
  for (const [z, holes] of [[z1 - IN, [DOOR, ...WINDOWS.front]], [z0 + IN, WINDOWS.back]])
    courses(x0 + 0.1, x1 - 0.1, LOG_R, eave + 0.1, holes, (p, q, y) => { log(V(p, y, z), V(q, y, z)); chink(bx(q - p, 0.06, 0.2, (p + q) / 2, y + COURSE / 2, z)); });
  for (const [x, holes] of [[x0 + IN, WINDOWS.left], [x1 - IN, WINDOWS.right]]) {
    courses(z0 + 0.1, z1 - 0.1, LOG_R + COURSE / 2, eave + 0.1, holes, (p, q, y) => { log(V(x, y, p), V(x, y, q)); chink(bx(0.2, 0.06, q - p, x, y + COURSE / 2, (p + q) / 2)); });
    chink(bx(0.2, 0.3, z1 - z0 - 0.4, x, 0.1, cz));
    gable((p, q, y) => { log(V(x, y, p), V(x, y, q)); chink(bx(0.2, 0.06, q - p, x, y + COURSE / 2, (p + q) / 2)); });
  }
  // the floor, board by board
  for (let x = x0 + 0.2; x < x1 - 0.2; x += 0.17) {
    let z = z0 + 0.2 - R() * 2;
    while (z < z1 + 0.02) {
      const l = 1.6 + R() * 2.2, a = Math.max(z, z0 + 0.2), b = Math.min(z + l, Math.abs(x + 0.085) < 0.62 ? z1 + 0.02 : z1 - 0.2);
      if (b - a > 0.05) put(bx(0.166, 0.03, b - a - 0.004, x + 0.085, 0.045, (a + b) / 2, 0, 0.09), 0x7a4e2c, { ph: PH.boards, axis: 2, gloss: 0.35, jitter: 0.2 });
      z += l;
    }
  }
  // the ceiling: boards on the roof's slope, rafters, purlins, three tied trusses
  const run = (z1 - z0) / 2 - 0.1, rise = h - eave, pitch = Math.atan2(rise, (z1 - z0) / 2), len = run / Math.cos(pitch);
  for (const s of [1, -1]) {
    const tan = Math.tan(pitch);
    for (let k = 0; k < 24; k++) {
      const t = (k + 0.5) / 24, z = cz + s * run * t, y = h - 0.1 - run * t * tan;
      const g = new THREE.BoxGeometry(x1 - x0 - 0.5, 0.02, len / 24 - 0.006, 36, 1, 1).rotateX(s * pitch).translate(0, y, z);
      put(g, BOARD, { ph: PH.boards, axis: 0, gloss: 0.08, jitter: 0.16 });
    }
    for (let x = x0 + 0.6; x < x1 - 0.3; x += 0.95) put(rodI(V(x, h - 0.2, cz), V(x, h - 0.2 - run * tan, cz + s * run), 0.06, 8), DARKW, { ph: PH.wood, axis: 2 });
  }
  put(rodI(V(x0 + 0.3, h - 0.28, cz), V(x1 - 0.3, h - 0.28, cz), 0.14, 12), 0x6b4426, { ph: PH.wood });
  for (const x of [-2.2, 2.2]) {
    put(rodI(V(x, eave + 0.05, z0 + 0.3), V(x, eave + 0.05, z1 - 0.3), 0.13, 12), 0x7a5030, { ph: PH.wood, axis: 2 });
    put(rodI(V(x, eave, cz), V(x, h - 0.3, cz), 0.09, 10), 0x7a5030, { ph: PH.wood, axis: 1 });
  }
}

/** Frames, sills, bars and curtains round one opening; the glass is separate. */
export const PANES = [];
function windowIn(wall, a0, a1, y0, y1) {
  const { x0, x1, z0, z1 } = HOUSE, w = a1 - a0, hh = y1 - y0, c = (a0 + a1) / 2, m = (y0 + y1) / 2;
  const alongX = wall === "front" || wall === "back";
  const s = wall === "front" || wall === "right" ? -1 : 1; // the way into the room
  const face = { front: z1, back: z0, left: x0, right: x1 }[wall];
  // u along the wall, y up, d metres in from the outer face
  const b = (du, dy, dd, u, y, d, color, o = {}) => put(alongX ? bx(du, dy, dd, u, y, face + s * d, 0, 0.2) : bx(dd, dy, du, face + s * d, y, u, 0, 0.2), color, o);
  const wood = { ph: PH.wood, axis: 1, gloss: 0.15 }, flatw = { ph: PH.wood, axis: alongX ? 0 : 2, gloss: 0.2 };
  for (const e of [a0, a1]) b(0.05, hh, 0.44, e, m, 0.19, TRIMC, wood);
  for (const e of [y0, y1]) b(w + 0.05, 0.05, 0.44, c, e, 0.19, TRIMC, flatw);
  for (const e of [a0 - 0.05, a1 + 0.05]) b(0.13, hh + 0.24, 0.03, e, m, 0.375, TRIMC, wood);
  b(w + 0.3, 0.14, 0.035, c, y1 + 0.07, 0.378, TRIMC, flatw);
  b(w + 0.34, 0.045, 0.2, c, y0 - 0.02, 0.43, TRIMC, flatw);
  const nu = Math.max(2, Math.round(w / 0.62)), nv = 2;
  for (let i = 1; i < nu; i++) b(i * 2 === nu ? 0.06 : 0.028, hh, 0.035, a0 + (w * i) / nu, m, 0.15, 0x5a3820, wood);
  b(w, 0.028, 0.035, c, m + hh * 0.16, 0.15, 0x5a3820, flatw);
  for (const e of [a0 + 0.04, a1 - 0.04]) b(0.05, hh, 0.05, e, m, 0.15, 0x5a3820, wood);
  for (const e of [y0 + 0.04, y1 - 0.04]) b(w, 0.05, 0.05, c, e, 0.15, 0x5a3820, flatw);
  PANES.push({ alongX, u: c, y: m, w: w - 0.06, h: hh - 0.06, at: face + s * 0.15, s });
  // curtains: folds of cloth on a rod, drawn back
  if (wall === "right") return;
  const rod = (p, q) => put(rodI(p, q, 0.014, 8), 0x1a1614, { gloss: 0.4 });
  const at = (u, y, d) => (alongX ? V(u, y, face + s * d) : V(face + s * d, y, u));
  rod(at(a0 - 0.32, y1 + 0.2, 0.5), at(a1 + 0.32, y1 + 0.2, 0.5));
  for (const sd of [-1, 1]) {
    const cw = 0.36, g = new THREE.PlaneGeometry(cw, hh + 0.42, 28, 10), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) {
      const u = q.getX(i), y = q.getY(i), p = at((sd < 0 ? a0 - 0.14 : a1 + 0.14) + u, m + y - 0.02, 0.5 + Math.sin((u / cw) * 31 + sd) * 0.028 * (1 + 0.3 * Math.sin(y * 3)));
      q.setXYZ(i, p.x, p.y, p.z);
    }
    g.computeVertexNormals();
    const back = g.clone(), idx = Array.from(back.index.array);
    for (let i = 0; i < idx.length; i += 3) [idx[i], idx[i + 1]] = [idx[i + 1], idx[i]];
    back.setIndex(idx); back.computeVertexNormals();
    for (const k of [g, back]) put(k, 0x7c2f22, { ph: PH.plaid, jitter: 0 });
  }
}

/** Field stones laid in courses over a box's faces. */
export function stones(x0, x1, y0, y1, z0, z1, emitStone, hole = null) {
  let y = y0;
  while (y < y1 - 0.02) {
    const hh = Math.min(y1 - y, 0.13 + R() * 0.12);
    for (const side of ["f", "b", "l", "r"]) {
      const lo = side === "f" || side === "b" ? x0 : z0, hi = side === "f" || side === "b" ? x1 : z1;
      let u = lo - 0.02;
      while (u < hi) {
        let w = 0.17 + R() * 0.26;
        if (u + w > hi - 0.08) w = hi + 0.02 - u;
        const c = u + w / 2, d = 0.13 + R() * 0.05;
        const inHole = hole && side === "f" && c + w / 2 > hole[0] + 0.03 && c - w / 2 < hole[1] - 0.03 && y + hh > hole[2] + 0.03 && y < hole[3] - 0.03;
        if (!inHole) {
          const g = side === "f" || side === "b" ? rb(w - 0.014, hh - 0.014, d, 0.035, c, y + hh / 2, side === "f" ? z1 - 0.03 : z0 + 0.03) : rb(d, hh - 0.014, w - 0.014, 0.035, side === "r" ? x1 - 0.03 : x0 + 0.03, y + hh / 2, c);
          emitStone(g);
        }
        u += w;
      }
    }
    y += hh;
  }
}

function hearth() {
  const zb = -9.15, zf = -8.55, w = 1.05;
  const st = (g) => put(g, [0x8b8378, 0x756c60, 0x9a8f7e, 0x6a655f, 0x84705a][Math.floor(R() * 5)], { ph: PH.rock, gloss: 0.02, jitter: 0.18 });
  const hole = [-0.55, 0.55, 0.3, 1.12];
  stones(-w, w, 0.06, 2.0, zb, zf, st, hole);
  stones(-0.75, 0.75, 2.0, 4.25, zb, zf - 0.1, st);
  // the mortar behind them, open at the firebox
  const mo = { ph: PH.rock, jitter: 0.03 };
  for (const s of [-1, 1]) put(bx(w - 0.55, 1.95, 0.5, s * (0.55 + (w - 0.55) / 2), 1.0, zf - 0.32), 0x4e4840, mo);
  put(bx(2 * w - 0.1, 0.9, 0.5, 0, 1.57, zf - 0.32), 0x4e4840, mo);
  put(bx(1.4, 2.2, 0.4, 0, 3.1, zf - 0.36), 0x4e4840, mo);
  // the firebox: sooty brick
  put(bx(1.1, 0.86, 0.03, 0, 0.72, zb + 0.03, 0, 0.1), 0x2a211c, mo);
  for (const s of [-1, 1]) put(bx(0.03, 0.86, 0.6, s * 0.56, 0.72, zb + 0.3, 0, 0.1), 0x2a211c, mo);
  put(bx(1.1, 0.04, 0.62, 0, 0.3, zb + 0.3, 0, 0.1), 0x332a24, mo);
  // hearthstone, mantel, iron dogs, burning logs
  put(rb(2.3, 0.26, 0.6, 0.04, 0, 0.17, zf + 0.24), 0x6f675d, { ph: PH.rock, gloss: 0.1 });
  put(rb(2.3, 0.17, 0.36, 0.03, 0, 1.48, zf + 0.1), 0x7a4c28, { ph: PH.wood, gloss: 0.2 });
  for (const s of [-1, 1]) put(cy(0.018, 0.018, 0.3, s * 0.3, 0.31, zf - 0.06, 8), 0x141210, { gloss: 0.4 });
  for (const [a, b, r] of [[V(-0.36, 0.4, -8.8), V(0.36, 0.41, -8.84), 0.06], [V(-0.32, 0.41, -8.98), V(0.34, 0.4, -8.95), 0.065], [V(-0.22, 0.51, -8.95), V(0.28, 0.5, -8.82), 0.052]])
    put(rodI(a, b, r, 10), 0x2c1c12, { ph: PH.wood, emit: 0.5 });
  put(bx(0.7, 0.03, 0.34, 0, 0.335, -8.88), 0xff5a14, { emit: 1.4 });
  // on the mantel: a clock, candles, a jar, two books
  put(rb(0.22, 0.26, 0.09, 0.03, 0, 1.7, zf + 0.12), 0x5a3018, { ph: PH.wood, gloss: 0.4 });
  put(new THREE.CylinderGeometry(0.075, 0.075, 0.012, 24).rotateX(H).translate(0, 1.72, zf + 0.168), 0xe8dcc0, { gloss: 0.5 });
  for (const [x, h] of [[-0.75, 0.2], [-0.62, 0.13], [0.66, 0.17]]) { put(cy(0.03, 0.03, h, x, 1.565, zf + 0.12, 14), 0xd8c8a4, {}); put(new THREE.SphereGeometry(0.014, 8, 8).scale(1, 2, 1).translate(x, 1.6 + h, zf + 0.12), 0xffa040, { emit: 7 }); }
  put(cy(0.05, 0.06, 0.16, 0.86, 1.565, zf + 0.1, 16), 0x4d6a70, { gloss: 0.7 });
  // firewood stacked by the hearth
  for (let k = 0; k < 11; k++) put(rodI(V(1.32 + (k % 4) * 0.12, 0.13 + Math.floor(k / 4) * 0.11, -9.0), V(1.32 + (k % 4) * 0.12 + (R() - 0.5) * 0.03, 0.13 + Math.floor(k / 4) * 0.11, -8.62), 0.053, 7), [0x7a5a3a, 0x9a7a52, 0x5a4230][k % 3], { ph: PH.wood, axis: 2 });
  block(-w, -0.55, 0, 2, zb - 0.2, zf + 0.04, false); block(0.55, w, 0, 2, zb - 0.2, zf + 0.04, false); block(-0.75, 0.75, 1.15, 4.4, zb - 0.2, zf - 0.05, false);
  block(1.26, 1.75, 0, 0.42, -9.05, -8.58);
  boxes.push([-1.15, 1.4, zf - 0.08, 1.15, 1.56, zf + 0.28]);
  solids.push(solid(0, -8.75, 1.15, 0.5));
}

function lampBody(x, y0, z, y, r, h, stand = 0x1c1815) {
  put(cy(0.13 * (r / 0.2), 0.12 * (r / 0.2), 0.025, x, y0, z), stand, { gloss: 0.5 });
  put(cy(0.012, 0.012, y - y0, x, y0, z, 8), stand, { gloss: 0.5 });
  const shade = new THREE.CylinderGeometry(r * 0.68, r, h, 28, 3, true).translate(x, y, z);
  put(shade, 0xffc27a, { emit: 0.75, jitter: 0 });
  const inner = shade.clone(), ix = Array.from(inner.index.array); for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]];
  inner.setIndex(ix); put(inner, 0xffd9a0, { emit: 1.1, jitter: 0 });
  put(new THREE.SphereGeometry(0.035, 10, 8).translate(x, y - h * 0.1, z), 0xffe0b0, { emit: 5 });
}

function furnish(art) {
  // the rug, and the bench table on it
  const rug = new THREE.BoxGeometry(2.7, 0.016, 2.0, 30, 1, 22).translate(0.35, 0.07, -6.75);
  put(rug, 0x8a3a28, { ph: PH.plaid, axis: 1, jitter: 0 });
  // the sofa against the right wall, facing in
  const L = 0x6a3a20, lo = { gloss: 0.3, ph: PH.cloth, jitter: 0.05 };
  put(rb(0.92, 0.22, 2.1, 0.05, 3.5, 0.28, -6.85), L, lo);
  put(rb(0.26, 0.62, 2.1, 0.1, 3.86, 0.62, -6.85, 0, 0, -0.1), L, lo);
  for (const s of [-1, 1]) { put(rb(0.92, 0.5, 0.22, 0.09, 3.5, 0.42, -6.85 + s * 1.02), L, lo); }
  for (const s of [-1, 1]) { put(rb(0.68, 0.17, 0.9, 0.06, 3.4, 0.46, -6.85 + s * 0.455), 0x743f22, lo); put(rb(0.18, 0.42, 0.86, 0.08, 3.68, 0.72, -6.85 + s * 0.455, 0, 0, -0.16), 0x743f22, lo); }
  put(rb(0.14, 0.38, 0.4, 0.07, 3.5, 0.73, -7.52, 0.25, 0, -0.3), 0xc9a566, { ph: PH.cloth });
  put(rb(0.14, 0.38, 0.4, 0.07, 3.5, 0.73, -6.2, -0.2, 0, -0.3), 0x3f5a50, { ph: PH.cloth });
  put(rb(0.34, 0.03, 0.62, 0.014, 3.84, 0.945, -6.5, 0, 0, -0.1), 0x9a3426, { ph: PH.plaid });
  for (const a of [3.12, 3.88]) for (const b of [-7.75, -5.95]) put(cy(0.03, 0.03, 0.14, a, 0.05, b, 8), DARKW);
  block(3.05, 4.0, 0.12, 0.55, -7.95, -5.75); block(3.7, 4.0, 0.5, 0.95, -7.95, -5.75, false);
  // the low table: a slab of log on iron legs, a mug, a book, a candle
  put(rb(0.62, 0.07, 1.15, 0.025, 2.25, 0.42, -6.85), 0x9a6436, { ph: PH.wood, axis: 2, gloss: 0.45 });
  for (const a of [2.02, 2.48]) for (const b of [-7.32, -6.38]) put(bx(0.035, 0.34, 0.035, a, 0.22, b), 0x15120f, { gloss: 0.4 });
  put(cy(0.04, 0.042, 0.095, 2.2, 0.455, -6.6, 18), 0x3d5c66, { gloss: 0.7 });
  put(rb(0.17, 0.028, 0.24, 0.006, 2.3, 0.47, -7.05, 0.35), 0x2f4a3a); put(rb(0.16, 0.024, 0.22, 0.006, 2.31, 0.496, -7.04, 0.1), 0xa8602c);
  block(1.94, 2.56, 0.36, 0.46, -7.42, -6.28);
  // the armchair, turned to the fire
  { const x = -1.85, z = -6.95, a = Math.PI - 0.75, q = new THREE.Matrix4().makeRotationY(a).setPosition(x, 0, z), G = 0x59633f, o = { ph: PH.cloth, jitter: 0.05 };
    const p = (g, c = G) => put(g.applyMatrix4(q), c, o);
    p(rb(0.78, 0.2, 0.74, 0.06, 0, 0.3, 0)); p(rb(0.56, 0.16, 0.6, 0.06, 0, 0.45, 0.04), 0x656f48); p(rb(0.76, 0.66, 0.2, 0.09, 0, 0.72, -0.3, 0, -0.16));
    for (const s of [-1, 1]) p(rb(0.15, 0.38, 0.72, 0.07, s * 0.34, 0.48, 0.02));
    for (const s of [-1, 1]) for (const t of [-1, 1]) p(cy(0.03, 0.02, 0.16, s * 0.3, 0.05, t * 0.28, 8), DARKW);
    block(x - 0.42, x + 0.42, 0.18, 0.6, z - 0.42, z + 0.42); }
  // the desk under the left window: laptop, notebook, lamp, headphones
  const dz = -4.45;
  put(rb(0.68, 0.05, 1.7, 0.015, -3.7, 0.76, dz), 0x8c5a30, { ph: PH.wood, axis: 2, gloss: 0.4 });
  for (const a of [-3.98, -3.42]) for (const b of [dz - 0.78, dz + 0.78]) put(bx(0.06, 0.7, 0.06, a, 0.4, b), DARKW, { ph: PH.wood, axis: 1 });
  put(rb(0.24, 0.016, 0.34, 0.006, -3.62, 0.795, -4.35), 0x8a8a8c, { gloss: 0.6 }); put(rb(0.012, 0.23, 0.34, 0.005, -3.78, 0.9, -4.35, 0, 0, 0.25), 0x777779, { gloss: 0.6 });
  put(new THREE.PlaneGeometry(0.31, 0.2).rotateY(H).rotateZ(0.25).translate(-3.768, 0.902, -4.35), 0x5a86a8, { emit: 0.35 });
  put(rb(0.2, 0.012, 0.28, 0.004, -3.58, 0.792, -3.95, 0.2), 0xe6d9ba, {}); put(rodI(V(-3.52, 0.806, -3.88), V(-3.6, 0.806, -4.0), 0.004, 6), 0x1a1a1a);
  put(new THREE.TorusGeometry(0.085, 0.012, 8, 24, Math.PI).rotateX(-H).translate(-3.66, 0.81, -4.78), 0x151515, { gloss: 0.4 });
  for (const s of [-1, 1]) put(cy(0.038, 0.038, 0.035, -3.66 + s * 0.085, 0.79, -4.78, 16), 0x201d1b);
  lampBody(-3.82, 0.785, -5.05, 1.24, 0.13, 0.18, 0x6a4a1c);
  block(-4.04, -3.36, 0.72, 0.79, dz - 0.85, dz + 0.85);
  put(cy(0.17, 0.17, 0.05, -3.0, 0.46, -4.45, 24), 0x7a4a26, { ph: PH.wood, gloss: 0.4 }); for (let k = 0; k < 4; k++) { const a = k * H + 0.6; put(rodI(V(-3 + Math.cos(a) * 0.17, 0.05, -4.45 + Math.sin(a) * 0.17), V(-3 + Math.cos(a) * 0.1, 0.47, -4.45 + Math.sin(a) * 0.1), 0.016, 8), DARKW); }
  block(-3.16, -2.84, 0.4, 0.51, -4.61, -4.29);
  // his amp, and the record shelf with the turntable
  put(rb(0.28, 0.5, 0.58, 0.03, -3.85, 0.31, -6.2), 0x1d1a18, { ph: PH.cloth }); put(rb(0.012, 0.31, 0.5, 0.004, -3.705, 0.25, -6.2), 0x8a744c, { ph: PH.cloth }); put(rb(0.012, 0.09, 0.5, 0.004, -3.705, 0.48, -6.2), 0xb8a070, { gloss: 0.5 });
  for (let k = 0; k < 6; k++) put(new THREE.CylinderGeometry(0.014, 0.014, 0.02, 12).rotateZ(H).translate(-3.692, 0.48, -6.38 + k * 0.07), 0x16120e, { gloss: 0.5 });
  put(new THREE.SphereGeometry(0.009, 8, 8).translate(-3.69, 0.48, -5.98), 0xff3018, { emit: 5 });
  block(-4.0, -3.7, 0.06, 0.56, -6.5, -5.9);
  const sx0 = -3.55, sx1 = -1.75, sz = -8.86;
  for (const y of [0.08, 0.47, 0.86]) put(bx(sx1 - sx0, 0.035, 0.38, (sx0 + sx1) / 2, y, sz), 0x7d4e2a, { ph: PH.wood, gloss: 0.3 });
  for (const x of [sx0, (sx0 + sx1) / 2, sx1]) put(bx(0.035, 0.8, 0.38, x, 0.46, sz), 0x7d4e2a, { ph: PH.wood, axis: 1 });
  put(bx(sx1 - sx0, 0.8, 0.02, (sx0 + sx1) / 2, 0.46, sz - 0.18), 0x4a2d1a, { ph: PH.boards });
  const spine = [0x7a2e22, 0x2c4a5a, 0xc9b07a, 0x1e1c1a, 0x4a5a34, 0x9a5a28, 0xd8cdb4, 0x3a2a4a, 0x6a6a64];
  for (const y of [0.1, 0.49]) for (let x = sx0 + 0.03; x < sx1 - 0.04; ) { const w = 0.008 + R() * 0.014, h = 0.3 + R() * 0.02; if (Math.abs(x - (sx0 + sx1) / 2) > 0.035 && R() > 0.04) put(new THREE.BoxGeometry(w * 0.9, h, 0.3).translate(x, y + h / 2, sz + 0.02), spine[Math.floor(R() * 9)], { gloss: 0.15 }); x += w; }
  put(rb(0.46, 0.1, 0.35, 0.015, -3.1, 0.935, sz), 0x5a3018, { ph: PH.wood, gloss: 0.4 }); put(cy(0.15, 0.15, 0.012, -3.15, 0.985, sz, 40), 0x0c0b0b, { gloss: 0.8 }); put(cy(0.05, 0.05, 0.002, -3.15, 0.998, sz, 24), 0xb0422a);
  put(rodI(V(-2.93, 1.02, sz - 0.1), V(-3.05, 1.005, sz + 0.09), 0.006, 6), 0xb0b0b0, { gloss: 0.8 });
  put(cy(0.06, 0.09, 0.14, -2.05, 0.878, sz, 18), 0x9a5a3a, { gloss: 0.2 });
  for (let k = 0; k < 26; k++) { const a = R() * 6.3, l = 0.16 + R() * 0.2, g = new THREE.SphereGeometry(0.5, 6, 5).scale(0.045, 0.012, 0.13).translate(0, 0, 0.06).rotateX(-0.9 + R() * 0.9).rotateY(a).translate(-2.05 + Math.sin(a) * 0.05, 0.98 + l * 0.6, sz + Math.cos(a) * 0.05); put(g, 0x3f5e34, { gloss: 0.2, jitter: 0.3 }); }
  block(sx0, sx1, 0.06, 0.88, -9.05, -8.67);
  // his records, framed: three over the shelf, two by the door
  const fr = (k, w, x, y, z, ry) => { const m = new THREE.Matrix4().makeRotationY(ry).setPosition(x, y, z);
    for (const s of [-1, 1]) { put(new THREE.BoxGeometry(w + 0.07, 0.035, 0.03).translate(0, s * (w / 2 + 0.017), 0).applyMatrix4(m), 0x2a1a10, { gloss: 0.4 }); put(new THREE.BoxGeometry(0.035, w, 0.03).translate(s * (w / 2 + 0.017), 0, 0).applyMatrix4(m), 0x2a1a10, { gloss: 0.4 }); }
    put(new THREE.PlaneGeometry(w, w, 5, 5).translate(0, 0, 0.004).applyMatrix4(m), 0xffffff, { ph: PH.art, gloss: 0.35, uv: [(k + 0.003) / 5, 0.502, 0.994 / 5, 0.496], jitter: 0 }); };
  frameOf = fr;
  fr(2, 0.52, -3.3, 1.75, -8.99, 0); fr(0, 0.52, -2.65, 1.75, -8.99, 0); fr(1, 0.52, -2.0, 1.75, -8.99, 0);
  fr(3, 0.42, 3.98, 1.72, -7.2, -H); fr(4, 0.42, 3.98, 1.72, -6.5, -H);
  // the kitchen along the right wall
  const kz0 = -5.05, kz1 = -2.62, kc = (kz0 + kz1) / 2, kl = kz1 - kz0;
  put(bx(0.58, 0.8, kl, 3.74, 0.48, kc), 0x4c5a4a, { ph: PH.wood, axis: 1, jitter: 0 }); put(rb(0.66, 0.05, kl + 0.04, 0.012, 3.71, 0.9, kc), 0xa87848, { ph: PH.wood, axis: 2, gloss: 0.5 });
  for (let k = 0; k < 4; k++) { const z = kz0 + (k + 0.5) * (kl / 4); put(rb(0.02, 0.66, kl / 4 - 0.05, 0.006, 3.445, 0.5, z), 0x55654f, { ph: PH.wood, axis: 1, jitter: 0.03 }); put(new THREE.SphereGeometry(0.016, 10, 8).translate(3.425, 0.7, z + 0.2), 0xb08a4a, { gloss: 0.8 }); }
  put(rb(0.42, 0.02, 0.56, 0.008, 3.72, 0.925, -3.9), 0x9a9a98, { gloss: 0.8 }); put(new THREE.TorusGeometry(0.08, 0.011, 8, 18, Math.PI).translate(3.86, 1.14, -3.9), 0xb08a4a, { gloss: 0.9 }); put(cy(0.012, 0.012, 0.22, 3.94, 0.925, -3.9, 8), 0xb08a4a, { gloss: 0.9 });
  put(cy(0.085, 0.07, 0.15, 3.72, 0.925, -4.75, 20), 0x20303a, { gloss: 0.6 }); put(new THREE.TorusGeometry(0.06, 0.008, 6, 16, Math.PI).translate(3.72, 1.09, -4.75), 0x111111);
  for (let k = 0; k < 4; k++) put(cy(0.034, 0.036, 0.08, 3.62 + (k % 2) * 0.12, 0.925, -2.95 + Math.floor(k / 2) * 0.12, 16), [0xc8b48c, 0x7a3a28, 0x3d5c66, 0xd8d0c0][k], { gloss: 0.6 });
  block(3.4, 4.05, 0.06, 0.92, kz0, kz1);
  // his corner: a lamp, and the state on the wall, on old paper
  lampBody(-3.7, 0.06, -8.15, 1.52, 0.19, 0.26); solids.push(solid(-3.7, -8.15, 0.14, 0.14));
  mapOnWall();
  // lamps, and the lantern on its chain over the room
  lampBody(3.55, 0.06, -8.5, 1.5, 0.21, 0.28); solids.push(solid(3.55, -8.5, 0.14, 0.14));
  put(cy(0.008, 0.008, 2.2, 0, 3.0, -5.3, 6), 0x15120f); put(cy(0.19, 0.03, 0.12, 0, 2.86, -5.3, 24), 0x1a1613, { gloss: 0.4 }); put(cy(0.17, 0.17, 0.025, 0, 2.52, -5.3, 24), 0x1a1613, { gloss: 0.4 });
  for (let k = 0; k < 6; k++) { const a = k * 1.0472; put(cy(0.007, 0.007, 0.34, Math.cos(a) * 0.16, 2.53, -5.3 + Math.sin(a) * 0.16, 6), 0x1a1613, { gloss: 0.4 }); }
  put(cy(0.075, 0.075, 0.24, 0, 2.58, -5.3, 18), 0xffc88a, { emit: 2.2 });
  put(cy(0.09, 0.03, 0.1, 3.6, 2.0, -3.9, 18), 0x1a1613, { gloss: 0.4 }); put(cy(0.006, 0.006, 1.4, 3.6, 2.1, -3.9, 6), 0x15120f); put(new THREE.SphereGeometry(0.045, 12, 10).translate(3.6, 1.98, -3.9), 0xffd9a0, { emit: 4 });
  // the door, open against the wall inside, and the mat
  const lx = -0.72; for (let k = 0; k < 6; k++) put(bx(0.045, 2.2, 0.205, lx, 1.17, -2.7 - k * 0.21, 0, 0.3), 0x7a4a28, { ph: PH.wood, axis: 1, gloss: 0.2 });
  for (const y of [0.45, 1.85]) put(bx(0.03, 0.12, 1.2, lx + 0.035, y, -3.22), 0x6a3f22, { ph: PH.wood, axis: 2 }); put(new THREE.SphereGeometry(0.03, 12, 10).translate(lx + 0.06, 1.05, -3.75), 0xb08a4a, { gloss: 0.9 });
  block(-0.76, -0.68, 0, 2.27, -3.85, -2.6);
  put(rb(0.9, 0.018, 0.5, 0.005, 0.05, 0.07, -2.95), 0x5a4a34, { ph: PH.cloth });
  // hats on pegs by the door
  put(bx(0.9, 0.1, 0.03, 1.02 + 0.0, 1.85, -2.57 + 0.0), 0x6e4526, { ph: PH.wood });
}

let frameOf = null;
/** Montana, framed: the sixth picture on the sheet, wider than it is tall. */
function mapOnWall() {
  const w = 1.5, h = 0.98, m = new THREE.Matrix4().makeRotationY(H).setPosition(-4.0, 1.72, -7.05), o = { ph: PH.wood, gloss: 0.3 };
  for (const s of [-1, 1]) { put(new THREE.BoxGeometry(w + 0.12, 0.06, 0.04, 6).translate(0, s * (h / 2 + 0.03), 0).applyMatrix4(m), 0x4a2d1a, o); put(new THREE.BoxGeometry(0.06, h, 0.04, 1, 4).translate(s * (w / 2 + 0.03), 0, 0).applyMatrix4(m), 0x4a2d1a, o); }
  put(new THREE.PlaneGeometry(w, h, 8, 6).translate(0, 0, 0.006).applyMatrix4(m), 0xffffff, { ph: PH.art, gloss: 0.12, uv: [0, 0.002, 0.785, 0.496], jitter: 0 });
}

/** Light at every corner: lamps with soft shadows, a bounce, dim corners. */
function bake(g) {
  const p = g.attributes.position, n = g.attributes.normal, N = p.count, out = new Uint8Array(N * 4), v = V(0, 0, 0);
  const hit = (ox, oy, oz, dx, dy, dz, far) => {
    for (const b of boxes) {
      if (ox > b[0] && ox < b[3] && oy > b[1] && oy < b[4] && oz > b[2] && oz < b[5]) continue;
      let t0 = 0.03, t1 = far;
      for (let a = 0; a < 3; a++) { const o = a === 0 ? ox : a === 1 ? oy : oz, d = a === 0 ? dx : a === 1 ? dy : dz, i = 1 / (d || 1e-9); let q = (b[a] - o) * i, r = (b[a + 3] - o) * i; if (q > r) [q, r] = [r, q]; if (q > t0) t0 = q; if (r < t1) t1 = r; if (t0 >= t1) break; }
      if (t0 < t1) return true;
    }
    return false;
  };
  const jig = Array.from({ length: 6 }, (_, k) => { const y = 1 - (k + 0.5) / 3, r = Math.sqrt(1 - y * y), a = k * 2.4; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
  const dome = Array.from({ length: 12 }, (_, k) => { const y = 1 - (2 * k + 1) / 12, r = Math.sqrt(1 - y * y), a = k * 2.4; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
  const one = (L, x, y, z, nx, ny, nz) => {
    let s = 0;
    for (const [jx, jy, jz] of jig) {
      const dx = L.p[0] + jx * L.r - x, dy = L.p[1] + jy * L.r - y, dz = L.p[2] + jz * L.r - z, d = Math.hypot(dx, dy, dz) || 1e-3, c = (dx * nx + dy * ny + dz * nz) / d;
      if (c > 0 && !hit(x, y, z, dx / d, dy / d, dz / d, d - 0.02)) s += c / (d * d + 0.08);
    }
    return (s * L.k) / jig.length;
  };
  const enc = (x) => Math.min(255, Math.round(255 * Math.sqrt(Math.min(1, x / 1.6))));
  for (let i = 0; i < N; i++) {
    const nx = n.getX(i), ny = n.getY(i), nz = n.getZ(i), x = p.getX(i) + nx * 0.015, y = p.getY(i) + ny * 0.015, z = p.getZ(i) + nz * 0.015;
    let l = 0; for (const L of LAMPS) l += one(L, x, y, z, nx, ny, nz);
    const f = one(HEARTH, x, y, z, nx, ny, nz);
    let open = 0, tot = 0; for (const [dx, dy, dz] of dome) { const c = dx * nx + dy * ny + dz * nz; if (c <= 0.05) continue; tot += c; if (!hit(x, y, z, dx, dy, dz, 0.9)) open += c; }
    const { x0, x1, z0, z1 } = HOUSE, wall = Math.min(x - x0 - 0.3, x1 - 0.3 - x, z - z0 - 0.3, z1 - 0.3 - z), ao = (tot ? open / tot : 1) * (0.62 + 0.38 * Math.min(1, Math.max(0, wall) / 0.45));
    out.set([enc(l), enc(f), Math.round(255 * ao), 255], i * 4);
  }
  g.setAttribute("aBake", new THREE.BufferAttribute(out, 4, true));
}

const NL = LAMPS.length + 1; // the hearth last
const VERT = `attribute vec3 aCol; attribute vec4 aM; attribute vec2 aUv; attribute vec4 aBake;
varying vec3 vW, vN, vC; varying vec4 vM; varying vec2 vU; varying vec3 vB;
void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normal; vC = aCol; vM = aM; vU = aUv; vB = vec3(aBake.x*aBake.x, aBake.y*aBake.y, aBake.z)*vec3(1.6,1.6,1.0); gl_Position = projectionMatrix * viewMatrix * w; }`;
const lampGLSL = [...LAMPS.map((L) => ({ ...L })), { ...HEARTH, c: [1, 0.5, 0.18] }];
const FRAG = `uniform sampler2D tWood, tBoards, tRock, tArt; uniform float uTime, uGain; uniform bool uMapped;
varying vec3 vW, vN, vC; varying vec4 vM; varying vec2 vU; varying vec3 vB;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
vec3 tri(sampler2D t, vec3 p, vec3 w, int g){
  vec2 a = g == 2 ? p.yz : p.zy, b = g == 0 ? p.zx : p.xz, c = g == 0 ? p.yx : p.xy;
  vec3 s = texture2D(t,a).rgb*w.x + texture2D(t,b+.37).rgb*w.y + texture2D(t,c+.71).rgb*w.z;
  return s / max(textureLod(t, vec2(.5), 12.0).rgb, vec3(.02)); }
void main(){
  vec3 n = normalize(vN), v = normalize(cameraPosition - vW), alb = vC; if (dot(n,v) < 0.0 && uMapped) n = -n;
  float id = floor(vM.x + .01); int ax = int((vM.x - id) * 4.0 + .2); float gloss = vM.y;
  vec3 w = pow(abs(n), vec3(5.0)); w /= dot(w, vec3(1.0)); vec3 q = vW + vec3(vM.w, vM.w*.7, vM.w*1.3); float lum = 1.0;
  if (uMapped) alb = texture2D(tArt, vU).rgb * vC;
  else if (id == 1.0) { vec3 t = tri(tWood, q*1.1, w, ax); alb *= pow(t, vec3(.8)); lum = t.g; }
  else if (id == 2.0) { vec3 t = tri(tBoards, q*.9, w, ax); alb *= t; lum = t.g; }
  else if (id == 3.0) { vec3 t = tri(tRock, q*1.3, w, 1); alb *= pow(t, vec3(gloss < .001 ? .3 : .75)); lum = t.g; }
  else if (id == 4.0) { vec3 s = sin(vW*620.0); float f = 1.0 - smoothstep(.002,.006,fwidth(vW.x)+fwidth(vW.y)+fwidth(vW.z)); alb *= 1.0 + .12*f*(s.x*s.y + s.y*s.z + s.x*s.z); }
  else if (id == 5.0) alb = texture2D(tArt, vU).rgb;
  else if (id == 6.0) { vec2 c = ax == 1 ? vW.xz*2.6 : vec2(vW.x+vW.z, vW.y)*5.0; vec2 k = abs(fract(c)-.5), t = smoothstep(.27,.29,k); vec2 l = smoothstep(.03,.045,k);
    alb *= mix(1.0,.42,t.x*.6+t.y*.6); alb = mix(vec3(.62,.5,.3), alb, clamp(l.x*l.y+.35,0.,1.)); }
  float fl = .82 + .1*sin(uTime*7.3) + .07*sin(uTime*12.9+1.7) + .05*sin(uTime*23.1);
  vec3 warm = vec3(1.,.74,.6), fire = vec3(1.,.56,.27)*fl;
  vec3 E = warm*vB.x + fire*vB.y + vec3(.085,.062,.044)*vB.z*(1.15 - .3*n.y);
  E *= mix(.55, 1.0, vB.z);
  vec3 s = vec3(0.0); float pw = mix(12.0, 260.0, gloss), kg = gloss * clamp(lum, .5, 1.5);
  if (gloss > .01) { vec3 r = reflect(-v, n); float fr = .04 + .96*pow(1.0 - max(dot(n,v),0.0), 5.0);
    for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d); float sp = pow(max(dot(r, d/sqrt(l2)),0.0), pw)*(pw+2.0)/8.0; s += (i==${NL - 1}?fl:1.0)*LC[i]*sp*fr/(l2+.3); }
    s += fr*vec3(.05,.03,.017)*vB.z; s *= kg*2.0; }
  vec3 c = alb*E*.36 + s*.5 + vC*vM.z*.28*(vM.z > .3 && vM.z < 1.6 ? 1.0 : 1.0);
  gl_FragColor = vec4(c*uGain, 1.0);
  #include <colorspace_fragment>
}`;

const GLASS = `uniform float uTime, uGain; varying vec3 vW, vN; varying vec2 vQ;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
void main(){
  vec3 v = normalize(cameraPosition - vW), n = normalize(vN); bool inside = dot(n, v) > 0.0; if (!inside) n = -n; // vN looks into the room
  // old panes: never quite flat, each hung a hair differently
  vec2 pane = floor(vQ * vec2(1.6, 1.5)); vec3 wob = vec3(sin(vQ.x*5.0+vQ.y*3.1), sin(vQ.y*6.3+vQ.x*2.0), 0.0)*.006 + vec3(sin(pane.x*7.1+pane.y*3.3), sin(pane.y*5.7+pane.x), 0.0)*.008;
  n = normalize(n + (abs(n.z) > .5 ? wob.xyz : wob.zyx));
  float fr = .08 + .92*pow(1.0 - max(dot(n, v), 0.0), 5.0); vec3 r = reflect(-v, n), c;
  if (inside) { c = vec3(.012,.009,.007)*(.8+.5*r.y); // the room, on dark glass
    for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l = length(d), a = acos(clamp(dot(r, d/l),-1.,1.))*l; c += LC[i]*(1.6*exp(-a*a*60.0) + .006*exp(-a*2.2)); } c *= uGain; }
  else { // the night: sky over a black treeline, the moon, the campfire
    float sky = smoothstep(.12, .34, r.y + .05*sin(r.x*31.)*sin(r.x*13.+1.)); c = mix(vec3(.0006,.0008,.0012), vec3(.012,.018,.032)*(1.3-r.y*.6), sky);
    vec3 m = normalize(vec3(-.35,.36,1.)); c += vec3(.8,.9,1.)*(.8*smoothstep(.99985,.99995,dot(r,m)) + .03*pow(max(dot(r,m),0.),180.));
    vec3 f = vec3(4.,.45,20.)-vW; float a = acos(clamp(dot(r,normalize(f)),-1.,1.))*length(f); c += vec3(1.,.42,.12)*.9*exp(-a*a*3.0); }
  // a little dust at the edges of the panes
  gl_FragColor = vec4(c*fr*1.4, 0.0);
  #include <colorspace_fragment>
}`;

/** The map: Montana's outline (US Census shapes, public domain) inked on aged paper. */
async function drawMap(g) {
  await document.fonts.load('26px "UglyDave"').catch(() => {});
  const { STATES, BOUNDS } = await import("../desk2/map.js"), W = 1005, H0 = 256, HH = 256;
  const [[ax, ay], [bx, by]] = BOUNDS.Montana;
  g.save(); g.beginPath(); g.rect(0, H0, W, HH); g.clip();
  g.fillStyle = "#cdb184"; g.fillRect(0, H0, W, HH);
  let s = 5; const R = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${R() < 0.5 ? "90,60,25" : "240,220,180"},${R() * 0.07})`; g.beginPath(); g.arc(R() * W, H0 + R() * HH, 2 + R() * 26, 0, 7); g.fill(); }
  // (the sheet is 1005 by 256 for a frame 1.5 by 0.98: drawn squashed, hung true)
  const sy = HH / 0.98 / (W / 1.5); g.translate(W / 2, H0 + HH / 2); g.scale(1, sy);
  const kk = Math.min((W * 0.8) / (bx - ax), (W * 0.98 / 1.5 * 0.78) / (by - ay));
  g.scale(kk, kk); g.translate(-(ax + bx) / 2, -(ay + by) / 2);
  g.lineJoin = "round";
  for (const st of STATES) { const p = new Path2D(st.d), mt = st.name === "Montana"; if (mt) { g.fillStyle = "#b98d55"; g.fill(p); } g.strokeStyle = mt ? "#4a2412" : "rgba(80,50,25,.45)"; g.lineWidth = mt ? 1.7 : 0.7; g.stroke(p); }
  g.fillStyle = "#4a2412"; g.font = '34px "UglyDave", cursive'; g.textAlign = "center"; g.fillText("Montana", (ax + bx) / 2 + 12, (ay + by) / 2 + 8);
  g.restore();
}

export async function buildHouse({ scene, uniforms }) {
  const L = new THREE.TextureLoader(), tex = async (f) => { const t = await L.loadAsync(new URL(f, import.meta.url).href); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
  const covers = ["lovedoesntleave", "alone", "mustwe", "bluemountain", "somebodysknockin"];
  const [tWood, tBoards, tRock, ...pics] = await Promise.all([tex("./textures/photo/wood.jpg"), tex("./textures/photo/boards.jpg"), tex("./textures/photo/rock.jpg"), ...covers.map((c) => fetch(new URL(`./art/${c}.webp`, import.meta.url)).then((r) => r.blob()).then(createImageBitmap))]);
  const cv = document.createElement("canvas"); cv.width = 1280; cv.height = 512; await drawMap(cv.getContext("2d")); pics.forEach((b, i) => cv.getContext("2d").drawImage(b, i * 256, 0, 256, 256));
  const tArt = new THREE.CanvasTexture(cv); tArt.colorSpace = THREE.SRGBColorSpace; tArt.anisotropy = 8;
  shell(); for (const [w, list] of Object.entries(WINDOWS)) for (const o of list) windowIn(w, ...o); hearth(); furnish();
  const g = mergeGeometries(parts); bake(g);
  const mat = (map) => new THREE.ShaderMaterial({ uniforms: { tWood: { value: tWood }, tBoards: { value: tBoards }, tRock: { value: tRock }, tArt: { value: map ?? tArt }, uTime: uniforms.uTime, uGain: { value: 17.0 }, uMapped: { value: !!map } }, vertexShader: VERT, fragmentShader: FRAG, side: map ? THREE.DoubleSide : THREE.FrontSide });
  const add = (geo, m, name) => { const o = new THREE.Mesh(geo, m); o.name = name; o.userData.indoor = true; scene.add(o); return o; };
  add(g, mat(), "house inside");
  // the glass
  const pg = mergeGeometries(PANES.map(({ alongX, u, y, w, h, at, s }) => { const q = new THREE.PlaneGeometry(w, h); if (alongX) { if (s < 0) q.rotateY(Math.PI); q.translate(u, y, at); } else { q.rotateY(s * H); q.translate(at, y, u); } return q; }));
  const glass = add(pg, new THREE.ShaderMaterial({ uniforms: { uTime: uniforms.uTime, uGain: { value: 17.0 } }, vertexShader: "varying vec3 vW, vN; varying vec2 vQ; void main(){ vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; vN = normal; vQ = vec2(abs(normal.z)>.5?w.x:w.z, w.y); gl_Position = projectionMatrix*viewMatrix*w; }", fragmentShader: GLASS, transparent: true, premultipliedAlpha: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }), "house glass");
  glass.renderOrder = 4;
  // the walls stop a walker; the doorway does not
  const { x0, x1, z0, z1 } = HOUSE, cz = (z0 + z1) / 2, half = 0.2, d = DOOR[1];
  for (const s of [-1, 1]) solids.push(solid(s * (d + (4.7 - d) / 2), z1 - 0.17, (4.7 - d) / 2, half), solid(s * (x1 - 0.17), cz, half, (z1 - z0) / 2 + 0.28));
  solids.push(solid(0, z0 + 0.17, 4.7, half));
  return { solids, stats: { triangles: g.index.count / 3, corners: g.attributes.position.count } };
}
