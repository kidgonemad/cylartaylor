// The inside of the house: a furnished room behind real glass. Everything in
// it is one mesh with one material. Its light (four lamps and the hearth) is
// worked out once, corner by corner, when the page loads: soft shadows from
// the furniture and the dimness of corners, so drawing it costs next to
// nothing. The hearth's share is kept apart, so it can flicker.
import { FINE, SCAN_GLSL, scan } from "./surface.js";
import { pack, finish } from "./pack.js";
import { indoors } from "./indoors.js";
import { photo } from "./tex.js";
import * as THREE from "three";
import { buildEmbers, buildCandles } from "./fire.js";
import { WIND, WIND_GLSL } from "./wind.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { extrude, solid, solidLocal, timber } from "./kit.js";
import { DAY } from "./config.js";
import { SUN, DAY_SKY, DAY_SNOW } from "./sky.js";
import { NIGHT } from "./night.js";
import { band, updateBands } from "./bands.js";
import { LAMPLIGHT, ROOMLIGHT, lampSight, lookRound } from "./roomlight.js";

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
const PH = { none: 0, wood: 1, boards: 2, rock: 3, cloth: 4, art: 5, plaid: 6, disc: 7, arm: 8, shade: 9, screen: 10, page: 11 };

// the lamps: where, colour times strength, how big the glowing thing is
const WARM = [1.0, 0.74, 0.48];
const LAMPS = [
  { p: [0, 2.72, -5.3], c: WARM, k: 0.62, r: 0.14, clear: 0.34 }, // the lantern over the room
  { p: [3.55, 1.5, -8.5], c: WARM, k: 0.42, r: 0.09, clear: 0.3, throw: [0.68, 0.76, 0.42], gain: 1.7 }, // the floor lamp by the sofa
  { p: [-3.72, 1.3, -5.05], c: WARM, k: 0.26, r: 0.06, clear: 0.22, throw: [0.7, 0.72, 0.42], gain: 1.7 }, // the desk lamp
  { p: [-3.7, 1.52, -8.15], c: WARM, k: 0.4, r: 0.09, clear: 0.28, throw: [0.68, 0.76, 0.42], gain: 1.7 }, // the lamp in his corner
  { p: [3.6, 1.95, -3.9], c: [1.0, 0.74, 0.46], k: 0.24, r: 0.05, clear: 0.2, throw: [0.42, 2, 0.05], gain: 4.4 }, // over the counter
];
const HEARTH = { p: [0, 0.72, -8.35], k: 0.85, r: 0.2 }; // (before the opening, for light laid on at the corners: it goes round nothing)
const FLAME = { p: [0, 0.66, -8.72], k: 3.2, r: 0.2, clear: 0.22 }; // (where it burns: the opening cuts its light out on the rug)
export const HEARTH_FIRE = { x: 0, y: 0.35, z: -8.84, r: 0.26, h: 0.56, gain: DAY ? 1 : 3.4 };

/** The candles on the mantel: where each stands and how tall. */
const CANDLES = [[-0.75, 0.2], [-0.62, 0.13], [0.66, 0.17]].map(([x, h]) => ({ x, z: -8.43, h, y: 1.565 + h }));

/** How far the record has turned (record.js turns it while a song plays). */
export const SPIN = { value: 0 };
/** The record changer: its arm (radians round from its rest, how far the tip
 *  is up in metres), and its five records: how far each still has to fall,
 *  and which song is on its label. record.js moves them. */
export const TURN = {
  at: [-3.15, -8.86], pivot: [-2.94, 1.05, -8.965], reach: 0.222, plate: 1.007, thick: 0.0042, wait: 0.066,
  uArm: { value: new THREE.Vector2(0, 0) }, uDrop: { value: [0, 0.066, 0.066, 0.066, 0.066] }, uSong: { value: [0, 1, 2, 3, 4] },
};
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

const SINK = [3.5, 3.86, -4.17, -3.63]; // the bowl let into the counter: x0, x1, z0, z1
const LOGC = 0xa87a56, BOARD = 0x8a5a32, DARKW = 0x4a2d1a, TRIMC = 0x6e4526;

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
  const log = (a, b) => put(timber(a, b, LOG_R, FINE ? { around: 22, step: 0.13 } : { around: 12, step: 0.22, wild: 0.8 }), LOGC, { ph: PH.wood, axis: Math.abs(a.x - b.x) > 0.01 ? 0 : 2, gloss: 0.12, jitter: 0.16 });
  const chink = (g) => put(g, 0xa3937a, { ph: PH.rock, jitter: 0.05 });
  for (const [z, holes] of [[z1 - IN, [DOOR, ...WINDOWS.front]], [z0 + IN, WINDOWS.back]])
    // (each ends inside the wall it meets: 10 cm further its corner came out
    // between the logs outside, a string of lit beads down the house's edge)
    courses(x0 + 0.21, x1 - 0.21, LOG_R, eave + 0.1, holes, (p, q, y) => { log(V(p, y, z), V(q, y, z)); chink(bx(q - p, 0.06, 0.2, (p + q) / 2, y + COURSE / 2, z)); });
  for (const [x, holes] of [[x0 + IN, WINDOWS.left], [x1 - IN, WINDOWS.right]]) {
    courses(z0 + 0.21, z1 - 0.21, LOG_R + COURSE / 2, eave + 0.1, holes, (p, q, y) => { log(V(x, y, p), V(x, y, q)); chink(bx(0.2, 0.06, q - p, x, y + COURSE / 2, (p + q) / 2)); });
    log(V(x, LOG_R - COURSE / 2, z0 + 0.21), V(x, LOG_R - COURSE / 2, z1 - 0.21)); // (the half log these walls start with, down into the floor; its mortar: sills())
    gable((p0, q0, y) => { const p = p0 + 0.09, q = q0 - 0.09; if (q - p < 0.1) return; log(V(x, y, p), V(x, y, q)); chink(bx(0.2, 0.06, q - p, x, y + COURSE / 2, (p + q) / 2)); });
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
  // (thick enough to bury the chinking of the course they cut)
  for (const e of [y0 + 0.008, y1 - 0.012]) b(w + 0.05, 0.07, 0.44, c, e, 0.19, TRIMC, flatw);
  for (const e of [a0 - 0.05, a1 + 0.05]) b(0.13, hh + 0.24, 0.03, e, m, 0.375, TRIMC, wood);
  b(w + 0.3, 0.14, 0.035, c, y1 + 0.07, 0.378, TRIMC, flatw);
  b(w + 0.34, 0.045, 0.2, c, y0 - 0.02, 0.43, TRIMC, flatw);
  const nu = Math.max(2, Math.round(w / 0.62)), nv = 2;
  for (let i = 1; i < nu; i++) b(i * 2 === nu ? 0.06 : 0.028, hh, 0.035, a0 + (w * i) / nu, m, 0.15, 0x5a3820, wood);
  b(w, 0.028, 0.035, c, m + hh * 0.16, 0.15, 0x5a3820, flatw);
  for (const e of [a0 + 0.04, a1 - 0.04]) b(0.05, hh, 0.05, e, m, 0.15, 0x5a3820, wood);
  for (const e of [y0 + 0.055, y1 - 0.055]) b(w, 0.05, 0.05, c, e, 0.15, 0x5a3820, flatw);
  PANES.push({ alongX, u: c, y: m, w: w - 0.06, h: hh - 0.06, at: face + s * 0.15, s });
  // curtains: folds of cloth on a rod, drawn back
  if (wall === "right") return;
  const rod = (p, q) => put(rodI(p, q, 0.014, 8), 0x1a1614, { gloss: 0.4 });
  const at = (u, y, d) => (alongX ? V(u, y, face + s * d) : V(face + s * d, y, u));
  // (each pleat its own width and depth, tight under the rod, open at the hem;
  //  the cloth's own measure along the folds goes with it, so the checks turn
  //  in with them, and how deep in a fold it lies, for the shade there)
  // (they end above what stands under them: the worktop, the desk)
  const topE = m - 0.02 + (hh + 0.42) / 2, hem = Math.max(topE - hh - 0.42, wall === "left" ? 0.808 : wall === "front" && a0 > 0 ? 0.948 : 0), tall = topE - hem, midE = (topE + hem) / 2;
  rod(at(a0 - 0.34, y1 + 0.2, 0.55), at(a1 + 0.34, y1 + 0.2, 0.55));
  for (const sd of [-1, 1]) {
    const cw = 0.38, nx = 44, k0 = sd + a0, g = new THREE.PlaneGeometry(cw, tall, nx, 9), q = g.attributes.position, U = g.attributes.uv, k = a0 * 3 + sd * 1.7;
    let run = 0, lu = 0, ld = 0;
    for (let i = 0; i < q.count; i++) {
      const u = q.getX(i), y = q.getY(i), f = 0.5 - y / tall, a = (u / cw) * 34 + 1.6 * Math.sin((u / cw) * 5 + k) + 0.5 * f * Math.sin(u * 23 + k), s = Math.sin(a);
      const d = (s + 0.28 * Math.sin(2 * a + k)) * (0.024 + 0.02 * f) * (0.75 + 0.35 * Math.sin(u * 17 + k)), v = u * (0.9 + 0.12 * f);
      run = i % (nx + 1) ? run + Math.hypot(v - lu, d - ld) : 0; lu = v; ld = d;
      const p = at((sd < 0 ? a0 - 0.15 : a1 + 0.15) + v, midE + y + 0.008 * s * f, 0.55 + d);
      q.setXYZ(i, p.x, p.y, p.z); U.setXY(i, run, 0.5 + 0.5 * s);
    }
    g.computeVertexNormals();
    const back = g.clone(), idx = Array.from(back.index.array);
    for (let i = 0; i < idx.length; i += 3) [idx[i], idx[i + 1]] = [idx[i + 1], idx[i]];
    back.setIndex(idx); back.computeVertexNormals();
    for (const k of [g, back]) put(k, 0x7c2f22, { ph: PH.plaid, axis: 2, uv: [k0 * 0.2, 0, 1, 1], jitter: 0 });
  }
}

/** The mortar over the half logs the side walls start with. */
function sills() {
  const { x0, x1, z0, z1 } = HOUSE;
  for (const x of [x0 + 0.2, x1 - 0.2]) put(bx(0.2, 0.06, z1 - z0 - 0.4, x, LOG_R, (z0 + z1) / 2), 0xa3937a, { ph: PH.rock, jitter: 0.05 });
}

/** The doorway from inside: jambs, casings and head like the windows', and a worn sill. */
function doorIn() {
  const [a0, a1, , y1] = DOOR, z = HOUSE.z1, w = a1 - a0, wood = { ph: PH.wood, axis: 1, gloss: 0.15 }, flat = { ph: PH.wood, axis: 0, gloss: 0.2 };
  for (const s of [-1, 1]) {
    put(bx(0.014, y1, 0.4, s * (w / 2 - 0.032), y1 / 2 + 0.05, z - 0.21, 0, 0.2), TRIMC, wood); // jamb
    put(bx(0.02, y1, 0.035, s * (w / 2 - 0.045), y1 / 2 + 0.05, z - 0.14, 0, 0.2), 0x5a3820, wood); // the strip the door shuts on
    put(bx(0.14, y1 + 0.02, 0.03, s * (w / 2 + 0.055), y1 / 2 + 0.05, z - 0.375, 0, 0.2), TRIMC, wood);
  }
  put(bx(w, 0.014, 0.4, 0, y1 - 0.03, z - 0.21, 0, 0.2), TRIMC, flat);
  put(bx(w + 0.36, 0.15, 0.036, 0, y1 + 0.08, z - 0.378, 0, 0.2), TRIMC, flat);
  put(bx(w - 0.05, 0.024, 0.3, 0, 0.062, z - 0.17, 0, 0.12), 0x7a5a3c, { ph: PH.wood, axis: 0, gloss: 0.3 });
}

/** Field stones laid in courses over a box's faces, none of them cut square:
 *  one slow wander of the whole wall leans its joints and waves its courses. */
export function stones(x0, x1, y0, y1, z0, z1, laid, hole = null) {
  let y = y0;
  const emitStone = (g) => {
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), u = x + z;
      p.setXYZ(i, x + Math.sin(y * 24 + x * 5) * 0.012 + Math.sin(y * 11 - x * 13) * 0.009, y + (Math.sin(u * 19 + y * 3) * 0.013 + Math.sin(u * 7.3 + y * 6) * 0.012) * Math.min(1, (y - y0) * 6), z + Math.sin(u * 15 + y * 21) * 0.008);
    }
    laid(g);
  };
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
  // (cut off under the back slope of the ceiling: standing up square, the ones at the back came out through the roof)
  const under = (g) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, Math.min(p.getY(i), 3.36 + 0.833 * (p.getZ(i) + 9.4))); return g; };
  stones(-0.75, 0.75, 2.0, 4.25, zb, zf - 0.1, (g) => st(under(g)));
  // the mortar behind them, open at the firebox
  const mo = { ph: PH.rock, jitter: 0.03 };
  for (const s of [-1, 1]) put(bx(w - 0.55, 1.95, 0.5, s * (0.55 + (w - 0.55) / 2), 1.0, zf - 0.32), 0x4e4840, mo);
  put(bx(2 * w - 0.1, 0.9, 0.5, 0, 1.57, zf - 0.32), 0x4e4840, mo);
  put(under(bx(1.4, 2.2, 0.4, 0, 3.1, zf - 0.36)), 0x4e4840, mo);
  // the firebox: sooty brick
  put(bx(1.1, 0.86, 0.03, 0, 0.72, zb + 0.03, 0, 0.1), 0x2a211c, mo);
  for (const s of [-1, 1]) put(bx(0.03, 0.86, 0.6, s * 0.56, 0.72, zb + 0.3, 0, 0.1), 0x2a211c, mo);
  put(bx(1.1, 0.04, 0.62, 0, 0.3, zb + 0.3, 0, 0.1), 0x332a24, mo);
  // hearthstone, mantel, iron dogs, burning logs
  put(rb(2.3, 0.26, 0.6, 0.04, 0, 0.17, zf + 0.24), 0x6f675d, { ph: PH.rock, gloss: 0.1 });
  put(rb(2.3, 0.17, 0.36, 0.03, 0, 1.48, zf + 0.1), 0x7a4c28, { ph: PH.wood, gloss: 0.2 });
  for (const s of [-1, 1]) put(cy(0.018, 0.018, 0.3, s * 0.3, 0.31, zf - 0.06, 8), 0x141210, { gloss: 0.4 });
  put(bx(0.8, 0.02, 0.4, 0, 0.325, -8.86), 0x1c1512, {}); // (the ash bed; the coals on it are fire.js)
  // on the mantel: a clock, candles, a jar, two books
  for (const { x, z, h } of CANDLES) { put(new THREE.LatheGeometry([[0, 0], [0.032, 0], [0.03, 0.01], [0.029, h * 0.5], [0.03, h - 0.004], [0.028, h], [0.022, h - 0.005], [0, h - 0.008]].map((p) => new THREE.Vector2(...p)), 18).translate(x, 1.565, z), 0xd8c8a4, { gloss: 0.12 }); put(cy(0.0016, 0.0012, 0.02, x, 1.557 + h, z, 5), 0x120c08, {}); }
  put(cy(0.05, 0.06, 0.16, 0.86, 1.565, zf + 0.1, 16), 0x4d6a70, { gloss: 0.7 });
  // firewood stacked by the hearth
  for (let k = 0; k < 11; k++) R(), R(), R(); // (firewood() lays it; the draws stay, so what comes after is where it was)
  block(-w, -0.55, 0, 2, zb - 0.2, zf + 0.04, false); block(0.55, w, 0, 2, zb - 0.2, zf + 0.04, false); block(-0.75, 0.75, 1.15, 4.4, zb - 0.2, zf - 0.05, false);
  block(1.26, 1.75, 0, 0.42, -9.05, -8.58);
  boxes.push([-1.15, 1.4, zf - 0.08, 1.15, 1.56, zf + 0.28]);
  solids.push(solid(0, -8.75, 1.15, 0.5));
}

/** Firewood by the hearth: rounds split in three and four, the bark still on. */
function firewood() {
  const N = 13;
  for (let k = 0; k < N; k++) {
    const row = k < 4 ? 0 : k < 8 ? 1 : k < 11 ? 2 : 3, i = k - [0, 4, 8, 11][row], r = 0.082 + R() * 0.02, a = 1.25 + R() * 0.75, l = 0.33 + R() * 0.05;
    const x = 1.32 + i * 0.122 + (row % 2) * 0.05 + (R() - 0.5) * 0.015, y = 0.105 + row * 0.092, turn = (i + row) % 2 ? Math.PI * 1.5 - a / 2 : H - a / 2, up = (i + row) % 2 ? 0.045 : -0.045;
    const arc = (q, n = 7) => Array.from({ length: n + 1 }, (_, j) => { const w = turn + (a * j) / n, d = q * (1 + 0.03 * Math.sin(w * 5 + k)); return [Math.cos(w) * d, Math.sin(w) * d + up]; });
    const ry = (R() - 0.5) * 0.09, z = -8.82 + (R() - 0.5) * 0.03, pale = [0xb08a58, 0x9c7646, 0xa8804c][k % 3];
    for (const [g, c] of [
      [extrude([[0, up], ...arc(r)], l), pale],
      [extrude([...arc(r + 0.006), ...arc(r - 0.002).reverse()], l + 0.002), 0x3b2a1e],
      [new THREE.ShapeGeometry(new THREE.Shape([[0, up], ...arc(r - 0.002)].map((p) => new THREE.Vector2(...p)))).translate(0, 0, l / 2 + 0.0015), 0xc4a06a],
    ]) put(g.rotateY(ry).translate(x, y, z), c, { ph: PH.wood, axis: 2, jitter: 0.12 });
  }
}

/** On the desk: a notebook lying open, half filled, a pencil across it, and
 *  the headphones, their lead running to the laptop. */
function writing() {
  // (a page's own frame: x to the writer's right, y up the page, z off the desk)
  const M = new THREE.Matrix4().makeBasis(V(0, 0, -1), V(-1, 0, 0), V(0, 1, 0)).premultiply(new THREE.Matrix4().makeRotationY(0.17)).setPosition(-3.57, 0.786, -3.93), on = (g) => g.applyMatrix4(M);
  put(on(new RoundedBoxGeometry(0.312, 0.222, 0.005, 1, 0.002).translate(0, 0, 0.0025)), 0x3a1f16, { ph: PH.cloth, gloss: 0.2 });
  for (const s of [-1, 1]) {
    // the leaves swell up from the spine and lie down to their edge
    const rise = (u) => 0.006 + 0.0085 * Math.exp(-(((u - 0.032) / 0.05) ** 2)) * Math.min(1, u / 0.014);
    const block3 = new THREE.BoxGeometry(0.148, 0.208, 1, 14, 1, 1), q = block3.attributes.position;
    for (let i = 0; i < q.count; i++) { const u = q.getX(i) + 0.074; q.setXYZ(i, s * (u + 0.001), q.getY(i), q.getZ(i) > 0 ? rise(u) - 0.0004 : 0.004); }
    if (s < 0) { const ix = block3.index.array; for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]]; }
    block3.computeVertexNormals(); put(on(block3), 0xcfc0a0, { jitter: 0 });
    const leaf = new THREE.PlaneGeometry(0.148, 0.208, 14, 1), p = leaf.attributes.position;
    for (let i = 0; i < p.count; i++) { const u = s * p.getX(i) + 0.074; p.setZ(i, rise(u)); p.setX(i, p.getX(i) + s * 0.075); }
    leaf.computeVertexNormals(); put(on(leaf), 0xe2d5b6, { ph: PH.page, jitter: 0, uv: [s < 0 ? 0 : 1, 0, 1, 1] });
  }
  // the pencil: six-sided, sharpened, chewed at the end
  const a = V(0.028, 0.055, 0.0165), b = V(0.112, -0.075, 0.0125), d = b.clone().sub(a).normalize(), along = (k) => a.clone().addScaledVector(d, k);
  const bit = (k0, k1, r0, r1, n) => { const p = along(k0), q = along(k1), g = new THREE.CylinderGeometry(r1, r0, k1 - k0, n); return on(g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d)).translate((p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2)); };
  put(bit(0.02, 0.135, 0.0037, 0.0037, 6), 0xb8791c, { gloss: 0.5, jitter: 0 }); put(bit(0.005, 0.02, 0.0011, 0.0036, 8), 0xc49a68, { jitter: 0 }); put(bit(0, 0.005, 0.0002, 0.0011, 6), 0x1c1c1e, { gloss: 0.4, jitter: 0 });
  put(bit(0.135, 0.146, 0.0039, 0.0039, 10), 0x8d8468, { gloss: 0.8, jitter: 0 }); put(bit(0.146, 0.154, 0.0036, 0.0033, 10), 0x9c4c40, { jitter: 0 });
  // the headphones, laid flat: two cups, their cushions up, a sprung band with its pad
  const hx = -3.64, hz = -4.76, y0 = 0.786, lathe = (pts, n = 28) => new THREE.LatheGeometry(pts.map(([p, q]) => new THREE.Vector2(p, q)), n);
  const band = (R0, w, th, a0, a1, y) => { const s = new THREE.Shape(); s.absarc(0, 0, R0 + th / 2, a0, a1, false); s.absarc(0, 0, R0 - th / 2, a1, a0, true); return new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: true, bevelThickness: 0.0015, bevelSize: 0.0015, bevelSegments: 1, curveSegments: 26 }).rotateX(-H).scale(1, 1, 1.22).translate(hx, y, hz); };
  put(band(0.088, 0.022, 0.0025, 0.12, Math.PI - 0.12, y0 + 0.006), 0x8f8a80, { gloss: 0.85, jitter: 0 });
  put(band(0.0835, 0.025, 0.008, 0.75, Math.PI - 0.75, y0 + 0.0045), 0x2a1c14, { ph: PH.cloth, gloss: 0.3, jitter: 0 });
  for (const s of [-1, 1]) {
    const c = [hx + s * 0.08, y0, hz + 0.004];
    put(lathe([[0, 0], [0.03, 0], [0.038, 0.003], [0.0405, 0.009], [0.0405, 0.016], [0.038, 0.019], [0, 0.019]]).translate(...c), 0x1b1a1a, { gloss: 0.5, jitter: 0 });
    put(lathe([[0.0408, 0.0105], [0.0418, 0.0112], [0.0418, 0.0138], [0.0408, 0.0145]]).translate(...c), 0xa8a294, { gloss: 0.9, jitter: 0 });
    put(new THREE.TorusGeometry(0.0295, 0.0105, 10, 28).rotateX(H).scale(1, 0.95, 1).translate(c[0], y0 + 0.026, c[2]), 0x2b1d15, { ph: PH.cloth, gloss: 0.35, jitter: 0 });
    put(lathe([[0.0, 0.0215], [0.022, 0.0215]]).translate(...c), 0x0b0b0c, { ph: PH.cloth, jitter: 0 });
    put(bx(0.008, 0.014, 0.03, hx + s * 0.0885, y0 + 0.016, hz - 0.018), 0x1b1a1a, { gloss: 0.5, jitter: 0 });
  }
  const lead = new THREE.CatmullRomCurve3([[hx + 0.08, 0.791, hz + 0.043], [hx + 0.11, 0.788, hz + 0.09], [hx + 0.03, 0.788, hz + 0.14], [hx - 0.05, 0.788, hz + 0.1], [hx - 0.02, 0.791, hz + 0.07], [hx + 0.05, 0.788, hz + 0.12], [hx + 0.03, 0.788, hz + 0.2], [-3.6, 0.7945, -4.522]].map((p) => V(...p)));
  put(new THREE.TubeGeometry(lead, 70, 0.0016, 5), 0x141414, { gloss: 0.3, jitter: 0 });
}
/** The laptop's keys, and the pad under them. */
function keys() {
  put(cy(0.138, 0.138, 0.006, 0, 2.532, -5.3, 28), 0xffbe78, { emit: 1.0, jitter: 0 }); // the lantern's floor: frosted glass, the lamp glowing down through it
  for (let i = 0; i < 5; i++) for (let j = 0; j < 12; j++) {
    if (i === 4 && j > 3 && j < 8) continue;
    put(bx(0.0155, 0.0022, 0.0195, -3.722 + i * 0.0195, 0.8038, -4.4795 + j * 0.0235), 0x17181a, { gloss: 0.25, jitter: 0.05 });
  }
  put(bx(0.0155, 0.0022, 0.09, -3.644, 0.8038, -4.35), 0x17181a, { gloss: 0.25, jitter: 0 });
  put(bx(0.062, 0.001, 0.1, -3.572, 0.8034, -4.35), 0x7c7c7f, { gloss: 0.7, jitter: 0 });
}

function lampBody(x, y0, z, y, r, h, stand = 0x1c1815) {
  put(cy(0.13 * (r / 0.2), 0.12 * (r / 0.2), 0.025, x, y0, z), stand, { gloss: 0.5 });
  put(cy(0.012, 0.012, y - y0, x, y0, z, 8), stand, { gloss: 0.5 });
  const shade = new THREE.CylinderGeometry(r * 0.68, r, h, 28, 3, true).translate(x, y, z);
  put(shade, 0xffc27a, { emit: 0.75, jitter: 0, ph: PH.shade, uv: [0, 0, 1, 1] });
  const inner = shade.clone(), ix = Array.from(inner.index.array); for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]];
  inner.setIndex(ix); put(inner, 0xffd9a0, { emit: 1.1, jitter: 0 });
  put(new THREE.SphereGeometry(0.035, 10, 8).translate(x, y - h * 0.1, z), 0xffe0b0, { emit: 5 });
}

function furnish(art) {
  // the rug, and the bench table on it
  const rug = new THREE.BoxGeometry(2.7, 0.016, 2.0, 60, 1, 44).translate(0.35, 0.07, -6.75), rp = rug.attributes.position;
  // (wool that has been walked on: never quite flat, nor quite straight along its edges)
  for (let i = 0; i < rp.count; i++) { const x = rp.getX(i), z = rp.getZ(i); if (rp.getY(i) > 0.07) rp.setY(i, rp.getY(i) + 0.003 * Math.sin(x * 5.1 + z * 2.3) * Math.sin(z * 6.7 - x) + 0.0015 * Math.sin(x * 17 + z * 11)); rp.setXYZ(i, x + 0.006 * Math.sin(z * 4.1), rp.getY(i), z + 0.01 * Math.sin(x * 2.9 + 1)); }
  rug.computeVertexNormals();
  put(rug, 0x8a3a28, { ph: PH.plaid, axis: 1, jitter: 0 });
  // the desk under the left window: laptop, notebook, lamp, headphones
  const dz = -4.45;
  put(rb(0.68, 0.05, 1.7, 0.015, -3.7, 0.76, dz), 0x8c5a30, { ph: PH.wood, axis: 2, gloss: 0.4 });
  for (const a of [-3.98, -3.42]) for (const b of [dz - 0.78, dz + 0.78]) put(bx(0.06, 0.7, 0.06, a, 0.4, b), DARKW, { ph: PH.wood, axis: 1 });
  put(rb(0.24, 0.016, 0.34, 0.006, -3.62, 0.795, -4.35), 0x8a8a8c, { gloss: 0.6 }); put(rb(0.012, 0.23, 0.34, 0.005, -3.78, 0.9, -4.35, 0, 0, 0.25), 0x777779, { gloss: 0.6 });
  put(new THREE.PlaneGeometry(0.31, 0.2).rotateY(H).rotateZ(0.25).translate(-3.768, 0.902, -4.35), 0x050607, { ph: PH.screen, gloss: 0.6, jitter: 0, uv: [0, 0, 1, 1] });
  for (let k = 0; k < 10; k++) R(); // (the notebook, the pencil and the headphones come last: writing())
  lampBody(-3.82, 0.785, -5.05, 1.24, 0.13, 0.18, 0x6a4a1c);
  block(-4.04, -3.36, 0.72, 0.79, dz - 0.85, dz + 0.85);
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
  put(rb(0.46, 0.1, 0.35, 0.015, -3.1, 0.935, sz), 0x5a3018, { ph: PH.wood, gloss: 0.4 }); R(); R(); R(); R(); // (the changer itself: turntable(), last of all, so the rest of the room keeps its luck)
  put(cy(0.06, 0.09, 0.14, -2.05, 0.878, sz, 18), 0x9a5a3a, { gloss: 0.2 });
  for (let k = 0; k < 26; k++) { const a = R() * 6.3, l = 0.16 + R() * 0.2, g = new THREE.SphereGeometry(0.5, 6, 5).scale(0.045, 0.012, 0.13).translate(0, 0, 0.06).rotateX(-0.9 + R() * 0.9).rotateY(a).translate(-2.05 + Math.sin(a) * 0.05, 0.98 + l * 0.6, sz + Math.cos(a) * 0.05); put(g, 0x3f5e34, { gloss: 0.2, jitter: 0.3 }); }
  block(sx0, sx1, 0.06, 0.88, -9.05, -8.67);
  // his records, framed: three over the shelf, two by the door
  const fr = (k, w, x, y, z, ry) => { const m = new THREE.Matrix4().makeRotationY(ry).setPosition(x, y, z);
    for (const s of [-1, 1]) { put(new THREE.BoxGeometry(w + 0.07, 0.035, 0.03).translate(0, s * (w / 2 + 0.017), 0).applyMatrix4(m), 0x2a1a10, { ph: PH.wood, gloss: 0.06 }); put(new THREE.BoxGeometry(0.035, w, 0.03).translate(s * (w / 2 + 0.017), 0, 0).applyMatrix4(m), 0x2a1a10, { ph: PH.wood, gloss: 0.06 }); }
    put(new THREE.PlaneGeometry(w, w, 5, 5).translate(0, 0, 0.004).applyMatrix4(m), 0xffffff, { ph: PH.art, gloss: 0.1, uv: [(k + 0.003) / 5, 0.502, 0.994 / 5, 0.496], jitter: 0 }); };
  fr(2, 0.52, -3.3, 1.75, -8.99, 0); fr(0, 0.52, -2.65, 1.75, -8.99, 0); fr(1, 0.52, -2.0, 1.75, -8.99, 0);
  fr(3, 0.42, 3.98, 1.72, -7.2, -H); fr(4, 0.42, 3.98, 1.72, -6.5, -H);
  // the kitchen along the right wall
  const kz0 = -5.05, kz1 = -2.62, kc = (kz0 + kz1) / 2, kl = kz1 - kz0;
  put(bx(0.58, 0.6, kl, 3.74, 0.38, kc), 0x4a4f45, { ph: PH.boards, axis: 1, jitter: 0 }); put(rb(0.66, 0.05, SINK[2] - kz0 + 0.02, 0.012, 3.71, 0.9, (SINK[2] + kz0 - 0.02) / 2), 0xa87848, { ph: PH.wood, axis: 2, gloss: 0.5, jitter: 0.02 }); // (cut round the sink; the rest of it: kitchen())
  for (let k = 0; k < 4; k++) { const z = kz0 + (k + 0.5) * (kl / 4); put(rb(0.02, 0.66, kl / 4 - 0.05, 0.006, 3.445, 0.5, z), 0x565c50, { ph: PH.boards, axis: 1, jitter: 0.03 }); put(new THREE.SphereGeometry(0.016, 10, 8).translate(3.425, 0.7, z + 0.2), 0xb08a4a, { gloss: 0.8 }); }
  R(); R(); R(); R(); R(); R(); // (the sink and its tap)
  R(); R(); R(); R(); // (the kettle)
  for (let k = 0; k < 4; k++) put(new THREE.LatheGeometry([[0, 0], [0.032, 0], [0.036, 0.006], [0.039, 0.082], [0.0375, 0.084], [0.036, 0.08], [0.033, 0.012], [0, 0.009]].map(([p, q]) => new THREE.Vector2(p, q)), 20).translate(3.62 + (k % 2) * 0.12 + (k > 1 ? 0.03 : 0), 0.926, -2.95 + Math.floor(k / 2) * 0.12), [0xc8b48c, 0x7a3a28, 0x3d5c66, 0xd8d0c0][k], { gloss: 0.6 });
  block(3.4, 4.05, 0.06, 0.92, kz0, kz1);
  // his corner: a lamp, and the state on the wall, on old paper
  lampBody(-3.7, 0.06, -8.15, 1.52, 0.19, 0.26); solids.push(solid(-3.7, -8.15, 0.14, 0.14));
  mapOnWall();
  // lamps, and the lantern on its chain over the room
  lampBody(3.55, 0.06, -8.5, 1.5, 0.21, 0.28); solids.push(solid(3.55, -8.5, 0.14, 0.14));
  put(cy(0.008, 0.008, 2.2, 0, 3.0, -5.3, 6), 0x15120f); put(cy(0.19, 0.03, 0.12, 0, 2.86, -5.3, 24), 0x1a1613, { gloss: 0.4 }); put(new THREE.LatheGeometry([[0.135, 0], [0.17, 0], [0.172, 0.012], [0.17, 0.025], [0.135, 0.025], [0.135, 0]].map(([p, q]) => new THREE.Vector2(p, q)), 28).translate(0, 2.52, -5.3), 0x1a1613, { gloss: 0.4 });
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

/** Photo-scanned furniture and small things (Poly Haven, CC0; packed by
 *  bake/room.mjs): what of the pack, size, place, turn (tip: forward, roll: to
 *  the side), and the boxes [x0, x1, y0, y1, z0, z1] it shades with, in its own
 *  frame. fine: only on a computer. */
const SCANS = [
  { f: "sofa", lift: [0.78, 1.75], s: 0.88, at: [3.42, 0.06, -6.75], ry: -H, box: [[-1.32, 1.32, 0.1, 0.46, -0.45, 0.45], [-1.32, 1.32, 0.46, 0.95, -0.45, -0.18]], stop: [-1.2, 1.2, -0.41, 0.41] },
  { f: "table", s: 0.74, at: [2.12, 0.075, -6.75], ry: H, box: [[-0.88, 0.88, 0.46, 0.54, -0.31, 0.31]], stop: [-0.67, 0.67, -0.25, 0.25] },
  { f: "rocker", s: 1.05, at: [-1.55, 0.06, -6.95], ry: 2.45, box: [[-0.28, 0.28, 0.38, 0.45, -0.25, 0.28]], stop: [-0.36, 0.36, -0.4, 0.4] },
  { f: "armchair", s: 0.95, at: [-3.28, 0.06, -7.2], ry: 1.95, box: [[-0.34, 0.34, 0.32, 0.46, -0.32, 0.36], [-0.32, 0.32, 0.46, 0.98, -0.42, -0.26]], stop: [-0.4, 0.4, -0.45, 0.45] },
  { f: "stool", s: 1.05, at: [-3.0, 0.06, -4.45], ry: 0.5, box: [[-0.15, 0.15, 0.4, 0.44, -0.15, 0.15]], stop: [-0.18, 0.18, -0.18, 0.18] },
  { f: "clock", s: 0.95, at: [0, 1.565, -8.44], ry: 0 },
  { f: "lantern", s: 0.8, at: [-0.92, 0.3, -8.24], ry: 0.4 },
  { f: "cases", s: 0.95, at: [-2.35, 0.06, -2.72], ry: Math.PI + 0.08, box: [[-0.8, 0.8, 0, 0.5, -0.1, 0.1]], stop: [-0.8, 0.8, -0.14, 0.14] },
  { f: "axe", s: 1.1, at: [1.94, 0.06, -8.8], ry: 1.2, tip: -0.16 },
  // what a man leaves lying about
  { f: "pillows", s: 0.9, at: [3.47, 0.44, -7.32], ry: -H },
  { f: "teapot", s: 1, at: [2.06, 0.482, -6.42], ry: 0.7 },
  { f: "saucer", s: 1, at: [2.27, 0.482, -6.86], ry: 0 }, { f: "cup", s: 1, at: [2.27, 0.49, -6.86], ry: 2.2 },
  { f: "book", s: 1, at: [2.02, 0.482, -7.08], ry: 0.35, roll: H }, { f: "book", s: 1, at: [2.03, 0.52, -7.07], ry: 0.62, roll: H },
  { f: "books", s: 1, at: [-2.42, 0.878, -8.86], ry: 0 },
  { f: "basket", s: 1.15, at: [1.42, 0.06, -8.5], ry: 0.3 },
  { f: "brasspot", s: 0.72, at: [0.98, 0.3, -8.28], ry: 0.8 },
  { f: "bowl", s: 1, at: [3.66, 0.926, -4.35], ry: 0.4 }, { f: "apple", s: 0.9, at: [3.63, 0.945, -4.31], ry: 0.4, tip: 0.2 }, { f: "apple", s: 0.86, at: [3.7, 0.945, -4.37], ry: 2.4, tip: -0.3 }, { f: "apple", s: 0.88, at: [3.65, 0.985, -4.38], ry: 4.1, tip: 0.5 },
  { f: "pan", s: 0.95, at: [3.7, 0.926, -3.115], ry: H - 0.05 }, { f: "board", s: 0.9, at: [3.61, 0.926, -3.44], ry: 1.67 },
  { f: "lamp", s: 0.62, at: [3.78, 0.926, -4.82], ry: 0.9 },
  { f: "boots", s: 0.95, at: [1.02, 0.06, -2.7], ry: Math.PI - 0.12 },
  { f: "hat", s: 1, at: [0.78, 1.7, -2.62], ry: 0, tip: -H },
  { f: "binocular", s: 1, at: [-3.56, 0.786, -3.82], ry: 0.9 },
];
/** Each scan as one mesh per finish, standing where it goes, ready to be lit. */
async function furniture() {
  const { head, shape } = await pack();
  return SCANS.flatMap((d) => {
    const h = head[d.f], M = new THREE.Matrix4().compose(V(...d.at), new THREE.Quaternion().setFromEuler(new THREE.Euler(d.tip ?? 0, d.ry, 0, "YXZ")), V(d.s, d.s, d.s));
    // (laid on its side: it turns about its own long middle and lies on what it lies on)
    if (d.roll) M.multiply(new THREE.Matrix4().makeTranslation(0, h.b[3], 0)).multiply(new THREE.Matrix4().makeRotationZ(d.roll)).multiply(new THREE.Matrix4().makeTranslation(0, -h.b[4] / 2, 0));
    const out = h.parts.filter((q) => !/glass/.test(q.m)).map((q) => ({ name: d.f, lift: d.lift, geo: shape(h, q).applyMatrix4(M), m: q.m }));
    // what it shades, as boxes along the room's axes
    for (const [x0, x1, y0, y1, z0, z1] of d.box ?? []) {
      const co = Math.cos(d.ry), si = Math.sin(d.ry), xs = [], zs = [];
      for (const x of [x0, x1]) for (const z of [z0, z1]) { xs.push(d.at[0] + d.s * (x * co + z * si)); zs.push(d.at[2] + d.s * (z * co - x * si)); }
      const k = Math.abs(Math.sin(2 * d.ry)) * 0.14; // (turned: a little less than the box round it)
      block(Math.min(...xs) + k, Math.max(...xs) - k, d.at[1] + y0 * d.s, d.at[1] + y1 * d.s, Math.min(...zs) + k, Math.max(...zs) - k, false);
    }
    if (d.stop) solids.push(solidLocal(d.at[0], d.at[2], d.ry, ...d.stop));
    return out;
  });
}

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
    let l = 0, f = 1.6; if (!LAMPLIGHT) { for (const L of LAMPS) l += one(L, x, y, z, nx, ny, nz); f = one(HEARTH, x, y, z, nx, ny, nz); } // (else every pixel asks the lamps itself: roomlight.js)
    let open = 0, tot = 0; for (const [dx, dy, dz] of dome) { const c = dx * nx + dy * ny + dz * nz; if (c <= 0.05) continue; tot += c; if (!hit(x, y, z, dx, dy, dz, 0.9)) open += c; }
    const { x0, x1, z0, z1 } = HOUSE, wall = Math.min(x - x0 - 0.3, x1 - 0.3 - x, z - z0 - 0.3, z1 - 0.3 - z), ao = (tot ? open / tot : 1) * (0.62 + 0.38 * Math.min(1, Math.max(0, wall) / 0.45));
    out.set([enc(l), enc(f), Math.round(255 * ao), hit(x, y, z, ...KEY.dir, 14) ? 0 : 255], i * 4);
  }
  g.setAttribute("aBake", new THREE.BufferAttribute(out, 4, true));
}

const NL = LAMPS.length + 1; // the hearth last
// how much more (or less) of the lamps' and the fire's light a tilted grain takes
const SIGHT = LAMPLIGHT ? lampSight([...LAMPS.map((L) => ({ ...L, k: L.k * (L.gain ?? 1) * 1.45 })), { ...FLAME, k: FLAME.k * 2.1 }]) : "";
const RELIEF = `vec2 relief(vec3 n, vec3 b){ float p = 0.0, q = 0.0;
  for (int i=0;i<${NL - 1};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d), w = LC[i].r/((l2+.08)*sqrt(l2)); p += w*max(dot(n,d),0.0); q += w*max(dot(b,d),0.0); }
  vec3 d = normalize(LP[${NL - 1}] + vec3(.07*sin(uTime*5.1) + .04*sin(uTime*11.3), .05*sin(uTime*8.7), 0.) - vW); return clamp(vec2((q+.012)/(p+.012), (max(dot(b,d),0.0)+.15)/(max(dot(n,d),0.0)+.15)), .25, 2.2); }`;
// ---- bounced light: probes every 30 cm through the room, worked out beforehand
// by path tracing (bake/bake.mjs) and looked up per pixel. The baker and this
// lookup (six cosine lobes side by side in one volume) are adapted from
// tokyo-platform, https://github.com/norio/tokyo-platform (MIT, bake/LICENSE).
export const PROBES = { n: [29, 20, 24], at: [-4.2, 0.12, -9.2], pitch: 0.3 };
const GAIN = DAY ? 60 : 22; // (by day the lamps are drawn brighter: the camera stops down for the sun)
const FILL = DAY ? 2.8 : 1.4; // the room against the view: a camera could not hold both, so the room is lifted as a film crew would light it
const glv = (a) => `vec3(${[...a].map((v) => Number(v).toFixed(5)).join(",")})`;
// what shines in from over the lake: by night the moon that stands in the sky there (scene.js PLACE.sky.moon)
const KEY = SUN ?? { dir: [-0.35, 0.36, 1].map((v) => v / Math.hypot(0.35, 0.36, 1)), color: [0.52, 0.72, 1.0], lux: 0.26 * GAIN }; // (beside lamps the moon is a thin thing: stronger, it lay on the boards as purple)
const HAZE = SUN ? 1 : 2.4; // how thick the lit air in the room is drawn
const SUNGL = { dir: glv(KEY.dir), e: glv(KEY.color.map((c) => (c * KEY.lux) / GAIN)), sky: SUN ? glv(DAY_SKY.map((c, i) => (c * [1.5, 1.15, 0.95][i]) / GAIN / 0.36)) : glv([0.0016, 0.0024, 0.0045]) };
const RECTS = [...WINDOWS.front.map((w) => [...w, Math.max(2, Math.round((w[1] - w[0]) / 0.62))]), [DOOR[0], DOOR[1], 0, DOOR[3], 0]];
const LIGHT = `uniform highp sampler3D tStill, tFire; uniform float uSteps, uMoonGain;
vec3 fvLobe(highp sampler3D t, vec3 p, vec3 n){
  const vec3 N = ${glv(PROBES.n)}; vec3 q = clamp((p + n*.17 - ${glv(PROBES.at)})/${PROBES.pitch.toFixed(2)}, vec3(0.), N - 1.) + .5; q /= N;
  vec3 w = n*n, f = vec3(n.x>=0.?0.:1., n.y>=0.?2.:3., n.z>=0.?4.:5.);
  return textureLod(t, vec3((f.x+q.x)/6., q.yz), 0.).rgb*w.x + textureLod(t, vec3((f.y+q.x)/6., q.yz), 0.).rgb*w.y + textureLod(t, vec3((f.z+q.x)/6., q.yz), 0.).rgb*w.z; }

// what a bar of half-width h leaves of a light whose edge has gone s soft: thin bars fade, they do not vanish
float fvBar(float g, float h, float s){ return 1. - min(1., h/s)*(1. - smoothstep(max(0., h - s), h + s, g)); }
// what a straight line out of the room toward d meets: 1 through a pane or the door, 0 at the wall
float fvOut(vec3 p, vec3 d, float s, out vec2 at){
  float t = (-2.35 - p.z)/d.z; at = p.xy + d.xy*t; if (d.z <= .001 || t < 0.) return 0.; float o = 0.;
${RECTS.map(([a, b, y0, y1, nu]) => `  { vec2 c = vec2(${((a + b) / 2).toFixed(3)}, ${((y0 + y1) / 2).toFixed(3)}), h = vec2(${((b - a) / 2 - (nu ? 0.06 : 0)).toFixed(3)}, ${((y1 - y0) / 2 - (nu ? 0.06 : 0)).toFixed(3)}); vec2 e = h - abs(at - c); float k = smoothstep(-s, s, e.x)*smoothstep(-s, s, e.y);
${nu ? `    float g = abs(fract((at.x - ${a.toFixed(3)})/${((b - a) / nu).toFixed(4)} + .5) - .5)*${((b - a) / nu).toFixed(4)}; k *= fvBar(g, .022, s)*fvBar(abs(at.y - ${((y0 + y1) / 2 + (y1 - y0) * 0.16).toFixed(3)}), .022, s);
` : ""}    o = max(o, k); }`).join("\n")}
  return o; }
const vec3 SD = ${SUNGL.dir}, SE = ${SUNGL.e}, SKYC = ${SUNGL.sky};
// the sun's share at a point: past the panes' bars, the porch's rail, posts and eave
float fvSun(vec3 p, float s){
  // (the bars stand 15 cm in from the wall's face: what is before them they cannot shade)
  vec2 a; float o = p.z > -2.335 ? 1. : fvOut(p, SD, s, a); if (o <= 0.) return 0.;
  vec3 q = p + SD*((-.52 - p.z)/SD.z); s += (-.52 - p.z)*.005; float ax = abs(q.x);
  o *= 1. - smoothstep(2.4 - s, 2.4 + s, q.y); // the eave
  o *= fvBar(abs(ax - 1.25), .105, s); // a post
  if (ax > 1.25) { float b = abs(fract((ax - 1.42)/.17 + .5) - .5)*.17, r = min(abs(q.y - .22), abs(q.y - .88));
    o *= fvBar(r, .045, s)*mix(1., fvBar(b, .022, s), step(.22, q.y)*step(q.y, .88)); }
  return o*uMoonGain; }
// the last of the day as a line sees it, through a window
vec3 fvSkyAt(vec3 d){ float g = max(dot(d, SD), 0.); return SKYC*(.55 + .6*exp(-max(d.y,0.)*3.)) + SE*(.02*pow(g, 6.) + .10*pow(g, 60.)); }
// sunlit dust in the air between the eye and the surface
vec3 fvBeam(vec3 p){
  vec3 o = cameraPosition, v = p - o; float l = length(v); v /= l;
  // only the part of the line inside the room
  vec3 lo = (vec3(-4.2,0.,-9.2) - o)/v, hi = (vec3(4.2,6.,-2.35) - o)/v, a3 = min(lo,hi), b3 = max(lo,hi); float a = max(max(a3.x,a3.y),max(a3.z,0.)), b = min(min(b3.x,b3.y),min(b3.z,l)); if (b <= a) return vec3(0.);
  float j = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(.06711056,.00583715)))), dt = (b-a)/uSteps, sum = 0.;
  for (float i = 0.; i < uSteps; i++) { vec3 q = o + v*(a + (i + j)*dt); sum += fvSun(q, .13)*(.75 + .25*sin(q.x*3.1 + q.y*2.3 + sin(q.z*2.7))); }
  float g = max(dot(v, SD), 0.); return SE*${SUN ? "vec3(1.,.93,.8)*" : ""}sum*dt*(.0007 + .0042*pow(g, 4.))*${HAZE.toFixed(1)}; }
`;
// ---- the room in what shines: the finished room is photographed once, all
// round, from its middle (buildHouse mirror), and looked up where the line off
// a polished thing meets the walls. Farther off means softer.
const EYE_AT = [1.0, 1.55, -4.7];
const MIRROR = `uniform samplerCube tRoom; uniform float uRoom;
vec3 fvRoom(vec3 p, vec3 r, float soft){
  vec3 t = (mix(vec3(-3.98, .06, -9.), vec3(3.98, 4.1, -2.6), step(vec3(0.), r)) - p)/r; float d = max(min(t.x, min(t.y, t.z)), 0.);
  return textureLod(tRoom, p + r*d - ${glv(EYE_AT)}, soft*clamp(.3 + .35*d, .3, 1.)).rgb/uGain; }`;
const VERT = `${WIND_GLSL}
uniform vec2 uArm; uniform float uDrop[5];
attribute vec3 aCol; attribute vec4 aM; attribute vec2 aUv; attribute vec4 aBake;
varying vec3 vW, vN, vC; varying vec4 vM; varying vec2 vU; varying vec3 vB; varying float vS;
void main(){ vS = aBake.w; vec4 w = modelMatrix * vec4(position, 1.0);
  // the curtains stir with the wind through the open door
  if (floor(aM.x + .01) == 6. && position.y > .5) { float g = fvGust(vec2(position.x, -2.)), low = (1. - smoothstep(1., 2.35, position.y)); vec3 k = abs(position.x) > 3.4 ? vec3(-sign(position.x), 0., .25) : vec3(.25, 0., 1.); w.xyz += k*low*(.012 + .13*g)*(.45 + .55*sin(uWTime*1.6 + position.x*2.1 + position.z*3.3 + position.y*1.4))*(position.z > -8. || abs(position.x) > 3.4 ? 1. : .6); }
  vN = normal; vU = aUv;
  // the record changer: a record on its way down, and the tone arm round its post
  if (floor(aM.x + .01) == 7.) { float d = uDrop[int(aUv.x + .5)]; w.y += d; vU.y = d > .0005 ? 1. : 0.; }
  if (floor(aM.x + .01) == 8.) { vec3 o = vec3(${TURN.pivot.map((v) => v.toFixed(4)).join(",")}), q = w.xyz - o; float c = cos(uArm.x), s = sin(uArm.x); q.xz = mat2(c, s, -s, c)*q.xz; q.y += (uArm.y)*length(q.xz)/${TURN.reach.toFixed(4)}*(dot(q.xz, vec2(-.9, .43)) > -.02 ? 1. : -1.); w.xyz = o + q; vN.xz = mat2(c, s, -s, c)*vN.xz; }
  vW = w.xyz; vC = aCol; vM = aM; vB = vec3(aBake.x*aBake.x, aBake.y*aBake.y, aBake.z)*vec3(1.6,1.6,1.0); gl_Position = projectionMatrix * viewMatrix * w; }`;
const lampGLSL = [...LAMPS.map((L) => ({ ...L })), { ...(LAMPLIGHT ? FLAME : HEARTH), c: [1, 0.5, 0.18] }];
const CLOTH = { value: null };
const FRAG = `uniform highp sampler2DArray tCl; uniform sampler2D tWc, tWn, tBc, tBn, tKc, tKn, tRock, tArt${FINE ? ", tWh, tKh" : ""}; uniform float uTime, uGain, uSpin, uSong[5]; uniform bool uMapped;
${MIRROR}
varying vec3 vW, vN, vC; varying vec4 vM; varying vec2 vU; varying vec3 vB; varying float vS;
const float FLOOR0 = ${(HOUSE.x0 + 0.2).toFixed(3)};
const vec3 CN[3] = vec3[3](${CANDLES.map((c) => `vec3(${c.x.toFixed(3)}, ${(c.y + 0.022).toFixed(3)}, ${c.z.toFixed(3)})`)});
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
${RELIEF}
${SIGHT}
${LIGHT}
${SCAN_GLSL}
// a scanned cloth (0 the carpet's pile, 1 a plain weave) laid on along s and
// t: its light and dark comes back, and n leans with its yarn
float fvYarn(int k, vec2 u, vec3 s, vec3 t, float sl, inout vec3 n){
  vec2 dx = dFdx(u), dy = dFdy(u), e = textureGrad(tCl, vec3(u, k), dx, dy).ra - .502, l = textureGrad(tCl, vec3(u, 2.), dx, dy).ra / max(textureLod(tCl, vec3(.5, .5, 2.), 12.0).ra, vec2(.02));
  n = normalize(n + 2.*sl*(s*e.x + t*e.y)); return k == 0 ? l.x : l.y; }
// the tartan's threads in their order, from the middle of a square (0) to its
// edge (1): near black, red, a gold line, red, a green band, red, cream
vec3 fvSett(float u, float e, vec3 red){
  #define FV_BAND(a, b) (smoothstep((a) - e, (a) + e, u)*(1. - smoothstep((b) - e, (b) + e, u)))
  vec3 c = red; c = mix(c, vec3(.03,.022,.02), 1. - smoothstep(.27 - e, .27 + e, u)); c = mix(c, vec3(.46,.27,.075), FV_BAND(.36, .4)); c = mix(c, vec3(.035,.06,.04), FV_BAND(.6, .78)); return mix(c, vec3(.52,.42,.27), smoothstep(.95 - e, .95 + e, u)); }
vec3 tri(sampler2D t, vec3 p, vec3 w, int g){
  vec2 a = g == 2 ? p.yz : p.zy, b = g == 0 ? p.zx : p.xz, c = g == 0 ? p.yx : p.xy;
  vec3 s = texture2D(t,a).rgb*w.x + texture2D(t,b+.37).rgb*w.y + texture2D(t,c+.71).rgb*w.z;
  return s / max(textureLod(t, vec2(.5), 12.0).rgb, vec3(.02)); }
void main(){
  vec3 n = normalize(vN), v = normalize(cameraPosition - vW), alb = vC; if (dot(n,v) < 0.0 && uMapped) n = -n;
  float id = floor(vM.x + .01); int ax = int((vM.x - id) * 4.0 + .2); float gloss = vM.y;
  vec3 nb = vec3(0.); float near = 1. - smoothstep(1.6, 3.4, length(cameraPosition - vW)); vec3 w = pow(abs(n), vec3(5.0)); w /= dot(w, vec3(1.0)); vec3 q = vW + vec3(vM.w, vM.w*.7, vM.w*1.3); float lum = 1.0;
  if (uMapped) alb = texture2D(tArt, vU).rgb * vC;
  // (a floorboard is one board of the photograph, cut where no other is)
  else if (id == 2.0 && ax == 2 && n.y > .9 && vW.y < .075) { float r = fract(vM.w*7.31), u = fract((vW.x - FLOOR0)/.17), j = floor(r*13.); vec2 k = vec2(.034 + .0772*(j + .05 + .9*u), vW.z*.5 + r*17.), kx = dFdx(vW.xz)*vec2(.409, .5), ky = dFdy(vW.xz)*vec2(.409, .5);
    vec4 tb = textureGrad(tBc, k, kx, ky); vec3 t = tb.rgb/max(textureLod(tBc, vec2(.5), 12.0).rgb, vec3(.02)), m = vec3(textureGrad(tBn, k, kx, ky).ra, tb.a); alb *= mix(vec3(dot(t, vec3(.33))), t, .8); lum = t.g; nb = normalize(vec3((m.x - .502)*3., 1., (m.y - .502)*3.)); gloss = clamp(gloss*mix(1.5, .35, smoothstep(.25, .75, m.z)), 0., 1.); }
  else if (id == 1.0 || id == 2.0) { FvScan t = fvScan(tWc, tWn, ${FINE ? "tWh" : "tWn"}, q*1.7, n, ax, v, near*.009, 1.25); vec3 c = t.col/max(textureLod(tWc, vec2(.5), 12.0).rgb, vec3(.02)); alb *= pow(c, vec3(.92))*(1. - .4*t.deep); lum = c.g; nb = t.n; gloss *= mix(1.7, .4, t.rough);
    // (every log its own: one redder, one greyed; and paint fills the grain of what it covers)
    if (id == 1.0) { float o1 = fract(vM.w*3.37), o2 = fract(vM.w*7.91); alb *= mix(vec3(.66,.63,.6), vec3(1.2,1.17,1.12), o1)*mix(vec3(1.05,.97,.88), vec3(.95,1.,1.06), o2); }
    else if (vC.g > vC.r*1.02) { alb = vC*pow(c, vec3(.34))*(.86 + .22*fract(vM.w*5.3)); lum = mix(1., lum, .4); nb = normalize(mix(n, t.n, .4)); float bare = smoothstep(1.55, 1.9, c.g + .5*t.rough); alb = mix(alb, vec3(.2,.13,.075)*c.g, bare*.7); gloss = max(gloss, .3); } }
  // (chinking is lime mortar, drawn along with a trowel: hardly any grit in it, hair cracks, smoke in its lower edge)
  else if (id == 3.0 && gloss < .001 && vC.b > .12) { vec3 t = tri(tRock, q*vec3(.5, 1.6, .5), w, 1); float s = tri(tRock, q*4.3, w, 1).g; alb *= mix(vec3(1.), t, .5)*(.8 + .26*min(s, 1.6)); lum = .7 + .24*min(s, 1.6);
    // (pressed in hollow between two logs: it faces down at its top, up at its foot, and is dark where the logs close on it)
    if (abs(n.y) < .5) { float dy = (fract((vW.y - ${(LOG_R).toFixed(3)})/${COURSE.toFixed(3)} + (abs(n.x) > .5 ? .5 : 0.)) - .5)*${COURSE.toFixed(3)} + .004*sin(q.x*7. + q.z*7.)*sin(q.x*2.3 + q.z*3.1), e = .0305 - abs(dy); alb *= mix(.34, 1., smoothstep(-.002, .017, e)); nb = normalize(n + vec3(0., -.7*clamp(dy/.03, -1., 1.), 0.)); } }
  else if (id == 3.0) { FvScan t = fvScan(tKc, tKn, ${FINE ? "tKh" : "tKn"}, q*.95, n, 1, v, near*.012, 1.5); vec3 c = t.col/max(textureLod(tKc, vec2(.5), 12.0).rgb, vec3(.02)); alb *= pow(c, vec3(gloss < .001 ? .8 : 1.25))*(1. - .4*t.deep); lum = c.g; nb = t.n; }
  // (the mat at the door: coir, in short stiff tufts, two dark bands, trodden pale in the middle)
  else if (id == 4.0 && abs(vW.x - .05) < .455 && vW.z > -3.205 && vW.z < -2.695 && vW.y < .09) { vec2 p = vW.xz - vec2(.05, -2.95), e = vec2(.45, .25) - abs(p); float r = min(e.x, e.y), near = 1. - smoothstep(.006, .016, fwidth(p.x) + fwidth(p.y));
    vec2 c = p*vec2(95., 110.), i = floor(c), f = fract(c) - .5; float h = fract(sin(dot(i, vec2(12.9898, 78.233)))*43758.5453); lum = mix(1., (.45 + .9*h)*(1.15 - 1.5*dot(f, f)), near);
    float grit = texture2D(tRock, p*2.3).g; lum *= .72 + .7*grit; alb = mix(vec3(.13, .07, .024), vec3(.17, .1, .045), smoothstep(.26, .04, length(p*vec2(.7, 1.)) + .2*grit))*lum; alb *= mix(1., .28, step(.035, r)*step(r, .05) + step(.062, r)*step(r, .07)); }
  else if (id == 4.0) { vec3 an = abs(n), s = an.y > .7 ? vec3(1., 0., 0.) : normalize(cross(vec3(0., 1., 0.), n)), k = cross(n, s); nb = n; lum = fvYarn(1, vec2(dot(q, s), dot(q, k))*4.5, s, k, .8, nb); alb *= mix(1., lum, .8); }
  else if (id == 5.0) alb = texture2D(tArt, vU).rgb;
  // (plaid wool: every yarn is one colour, so the squares are cut along the yarn)
  else if (id == 6.0) { vec3 rugK = texture2D(tRock, vW.xz*.55).rgb*1.9; bool rug = ax == 1; vec2 at = rug ? vW.xz : vec2(vU.x, vW.y); float cell = rug ? .0065 : .0015, near = 1. - smoothstep(.15*cell, .6*cell, max(fwidth(at.x), fwidth(at.y)));
    vec2 y = mix(at, (floor(at/cell) + .5)*cell, near), c = rug ? y*2.6 + (texture2D(tRock, y*4.1).rg - .5)*.05 : y*5.0, k = abs(fract(c)-.5)*2., e = max(fwidth(y), vec2(cell))*(rug ? 2.6 : 5.)*1.4;
    // (twill: where the two colours cross, one yarn over, one under)
    float over = mix(.5, step(.5, fract((floor(at.x/cell) + floor(at.y/cell))*.25 + .1)), near*(rug ? .35 : .8));
    alb = mix(fvSett(k.x, e.x, alb), fvSett(k.y, e.y, alb), over);
    nb = n;
    if (rug) { lum = fvYarn(0, vW.xz*2.4, vec3(1., 0., 0.), vec3(0., 0., 1.), 1.1, nb); alb *= mix(1., lum, .85)*(.62 + .5*rugK.g + .25*rugK.r); alb = mix(alb, vec3(dot(alb, vec3(.35,.5,.15))), .16); }
    else { vec3 s = normalize(cross(vec3(0., 1., 0.), n)); lum = fvYarn(1, at*4.5, s, vec3(0., 1., 0.), .8, nb); alb *= mix(.3, 1.12, smoothstep(0., .8, vU.y))*mix(.85, 1.1, rugK.g)*mix(1., lum, .8); }
    // (the nap of wool catches light at a slant)
    alb *= 1. + .55*pow(1. - max(dot(n, v), 0.), 3.); }
  else if (id == 7.0) { vec2 d = vW.xz - vec2(-3.15, -8.86); float r = length(d), a = atan(d.y, d.x) + (vU.y > .5 ? 0. : uSpin);
    // (its label is the song's own cover, cut round)
    if (n.y > .5 && r < .051) { vec2 k = vec2(cos(a), sin(a))*r/.051*.47; k = vec2(.5 + k.x, .5 - k.y); alb = texture2D(tArt, vec2((uSong[int(vU.x + .5)] + .003 + k.x*.994)/5., .502 + k.y*.496)).rgb*(1. - .5*smoothstep(.0485, .0505, r))*step(.0036, r); gloss = .25; }
    else { float g = .8 + .35*sin(r*2600.)*(1. - smoothstep(.0002, .001, fwidth(r))); for (int i = 0; i < 4; i++) g -= .4*(1. - smoothstep(.0006, .0016, abs(r - .064 - .0213*float(i)))); alb *= g + .5*pow(abs(cos(atan(d.y, d.x) + .8)), 40.0); } }
  // the notebook: ruled, a red margin, the left leaf and half the right gone over in pencil
  if (id == 11.0) { float leaf = step(1., vU.x), px = max(fwidth(vU.y)*24., .02); vec2 p = vec2(fract(vU.x), vU.y); float row = floor(p.y*24.), ry = fract(p.y*24.), h = fract(sin(row*31.7 + leaf*9.1)*437.5);
    alb *= mix(vec3(1.), vec3(.55,.66,.8), .75*(1. - smoothstep(.05, .05 + px, abs(ry - .12)))*step(p.y, .9)*min(1., .12/px)); alb *= mix(vec3(1.), vec3(.85,.42,.38), 1. - smoothstep(.004, .004 + fwidth(p.x), abs(p.x - .15)));
    float word = step(.22, fract(sin(floor(p.x*(8. + 5.*h) + h*7.)*12.9 + row*3.3)*43.7)), end = .55 + .38*h, wrote = step(.18, p.x)*step(p.x, end)*word*step(leaf < .5 ? .1 : .52, p.y)*step(p.y, .9)*step(.16, h);
    float hand = .36 + .2*sin(p.x*190. + 5.*sin(p.x*37. + row))*(.55 + .45*sin(p.x*71. + row*2.)) + .06*sin(p.x*23.); alb = mix(alb, vec3(.09), wrote*(.72 - .25*h)*(1. - smoothstep(.055, .055 + px*1.5, abs(ry - hand)))*min(1., .16/px)*smoothstep(1.6, .5, px));
    alb *= .9 + .14*texture2D(tRock, vW.xz*1.3).g; }
  // the laptop: a song being put together, six tracks of it and the line that runs across
  vec3 scr = vec3(0.); if (id == 10.0) { vec2 p = vU; float px = fwidth(p.x), row = floor((p.y - .1)*7.5), ry = fract((p.y - .1)*7.5), h = fract(sin(row*17.3)*43.7), h2 = fract(h*91.7);
    scr = vec3(.055,.058,.064); if (p.y > .9) scr = vec3(.1,.1,.105)*(1. + step(.45, p.x)*step(p.x, .55)*step(.93, p.y)*step(p.y, .97)*3.); else if (p.y < .1) scr = vec3(.075,.077,.085);
    else if (row < 6.) { if (p.x < .16) scr = vec3(.09,.092,.1) + step(.3, ry)*step(ry, .7)*step(.02, p.x)*step(p.x, .035)*vec3(.2);
      else { float a = .16 + h*.2, b = .62 + h2*.36, on = step(a, p.x)*step(p.x, b)*(1. - step(abs(p.x - mix(a, b, .3 + .4*h2)), .006))*step(.08, ry)*step(ry, .92);
        vec3 c = mix(mix(vec3(.52,.27,.12), vec3(.16,.36,.34), step(.35, h)), vec3(.42,.36,.2), step(.7, h2)); float q = floor(p.x*230.), amp = (.12 + .8*fract(sin(q*12.9 + row*7.)*437.5))*(.35 + .65*abs(sin(p.x*(9. + 14.*h) + row)));
        scr = mix(scr, c*.55, on); scr = mix(scr, c*2.1, on*step(abs(ry - .5)*2., amp*.8)*(1. - smoothstep(.006, .02, px))); } }
    float run = .16 + .82*fract(uTime*.013); if (p.y < .9 && p.y > .1) scr = mix(scr, vec3(.9), 1. - smoothstep(.001, .001 + px*1.4, abs(p.x - run)));
    scr *= .42*pow(max(dot(n, v), 0.), .5); }
  // a lampshade: linen over wire, the bulb behind it, a bound edge top and bottom
  float lit = 1.; if (id == 9.0) { float near = 1. - smoothstep(.0008, .004, fwidth(vW.y)), t = max(dot(n, v), 0.), h = vU.y - .42;
    lit = (.42 + 1.05*exp(-h*h*9.)*pow(t, 1.6) + .3*exp(-h*h*40.)*pow(t, 6.))*(1. + near*(.07*sin(vU.y*520. + sin(vU.x*60.)) + .06*sin(vU.x*900.)))*(.94 + .12*texture2D(tRock, vU*vec2(3., 1.)).g);
    lit *= mix(.5, 1., smoothstep(.035, .05, vU.y)*(1. - smoothstep(.95, .965, vU.y)))*(1. - .35*(1. - smoothstep(.002, .006, abs(fract(vU.x + .1) - .5)))); alb *= .8; }
  // what years of living leave: dust on what is high and flat, dirt where the
  // room closes in, and the boards worn pale and smooth where he walks
  { float shut = 1. - vB.z, speck = fract(sin(dot(floor(vW.xz*90.), vec2(12.9898,78.233)))*43758.5453);
    if (!uMapped && id != 5.0) { alb *= 1. - .5*smoothstep(.25, .8, shut); if (n.y > .75 && vW.y > 1.9) alb = mix(alb, vec3(.2,.17,.135), .3 + .12*speck); }
    // soot: the firebox black, a tongue of it up the stones over the opening
    if (abs(vW.x) < .6 && vW.y > .3 && vW.y < 1.16 && vW.z < -8.58) alb *= vec3(.1,.085,.075)*(.6 + .8*(1. - smoothstep(.3, 1.1, vW.y)));
    else if (id == 3.0 && vW.z < -8.3) alb *= 1. - .7*(1. - smoothstep(.15, .62, abs(vW.x) + .1*sin(vW.y*9.)))*smoothstep(1.08, 1.16, vW.y)*(1. - smoothstep(1.2, 1.75, vW.y));
    if (id == 2.0 && n.y > .9 && vW.y < .075) { vec2 p = vW.xz; float d = 9.;
${[[[0, -2.3], [0.15, -4.4]], [[0.15, -4.4], [-0.3, -7.9]], [[-0.3, -7.9], [-2.9, -8.4]], [[0.15, -4.4], [2.9, -3.9]]].map(([a, b]) => `      { vec2 a = vec2(${a.map((v) => v.toFixed(2))}), b = vec2(${b.map((v) => v.toFixed(2))}) - a; d = min(d, length(p - a - b*clamp(dot(p - a, b)/dot(b, b), 0., 1.))); }`).join("\n")}
      float worn = 1. - smoothstep(.12, .62, d + .12*sin(p.x*7. + sin(p.y*5.)));
      alb = mix(alb*mix(.78, 1., smoothstep(0., .5, min(4.1 - abs(p.x), min(-2.45 - p.y, p.y + 9.1)))), alb*vec3(1.5,1.42,1.3) + vec3(.012,.009,.006), worn*.75); gloss = mix(gloss, .55, worn); } }
  // the grain and the grit stand up a little
  vec3 n0 = n;
  if (dot(nb, nb) > .5) n = nb;
  else if (id == 3.0) { float h = min(lum, 2.0)*.012;
    vec3 px = dFdx(vW), py = dFdy(vW), r1 = cross(py, n), r2 = cross(n, px); float det = dot(px, r1); vec3 gr = sign(det)*(dFdx(h)*r1 + dFdy(h)*r2);
    float far = 1.0 - smoothstep(.002, .009, max(length(px), length(py))); n = normalize(mix(n, normalize(abs(det)*n - gr + n*1e-9), far*.8)); }
  float fl = .82 + .1*sin(uTime*7.3) + .07*sin(uTime*12.9+1.7) + .05*sin(uTime*23.1), fs = .84 + .085*sin(uTime*7.3 - .9) + .04*sin(uTime*12.9 + .5) + .05*sin(uTime*1.9);
  vec3 red = mix(vec3(1.12,.86,.7), vec3(.97,1.03,1.08), smoothstep(.68, 1., fs));
  vec3 warm = vec3(1.,.765,.63), fire = vec3(1.,.56,.27)*fl*red;
  ${LAMPLIGHT ? "vec2 dl = fvDirect(vW, n0, n);" : "vec2 rl = relief(n0, n), dl = vB.xy*rl;"}
  vec3 E = (warm*dl.x + fire*dl.y)*mix(.7, 1.0, vB.z);
  E += (fvLobe(tStill, vW, n) + fvLobe(tFire, vW, n)*fs*red)*${DAY ? "5.4" : LAMPLIGHT ? "5.0" : "7.0"}*mix(.35, 1.0, vB.z); { float c = max(dot(n, SD), 0.); if (c > 0.) E += SE*${DAY ? "1." : "(vW.z < -2.46 ? .3 : 1.)"}*c*fvSun(vW + n0*.02, ${DAY ? ".006" : ".03"} + max(-2.35 - vW.z, 0.)*${DAY ? ".003" : ".02"})*smoothstep(.25, .75, vS); }
  // the lamp over the porch, on the outer side of the door and the window bars
  if (vW.z > -2.46) { vec3 to = vec3(0., 2.2, -1.88) - vW; float d2 = dot(to, to); E += vec3(1.,.72,.46)*.62*max(dot(n, to)/sqrt(d2), 0.)/(d2 + .15) + vec3(.062,.056,.05); }
  // the candles on the mantel, on what is near them; and their own wax, which the flame shines down into
  if (vW.z < -7.6 && vW.y > 1.4) for (int i = 0; i < 3; i++) { vec3 to = CN[i] - vW; float d2 = dot(to, to), own = step(dot(to.xz, to.xz), .0012)*step(0., to.y); E += vec3(1.,.55,.24)*(.9 + .1*sin(uTime*(8.3 + float(i)) + float(i)*2.))*mix(.011*max(dot(n, to)/sqrt(d2), 0.)/(d2 + .006), 1.9*exp(-max(to.y, 0.)*26.), own); }
  vec3 s = vec3(0.0); float pw = mix(12.0, 260.0, gloss), kg = gloss * clamp(lum, .5, 1.5);
  if (gloss > .01) { vec3 r = reflect(-v, ${FINE ? "n" : "normalize(mix(n, n0, .5))"}); float fr = .04 + .96*pow(1.0 - max(dot(n,v),0.0), 5.0);
    for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d); float sp = pow(max(dot(r, d/sqrt(l2)),0.0), pw)*(pw+2.0)/8.0; s += (i==${NL - 1}?fl:1.0)*LC[i]*sp*fr/(l2+.3)${LAMPLIGHT ? "*fvSv[i]" : ""}; }
    s *= kg*2.0; vec3 e = fvLobe(tStill, vW + r*.6, r) + fvLobe(tFire, vW + r*.6, r)*fl; if (uRoom > .5) e = mix(e, fvRoom(vW, normalize(mix(r, reflect(-v, n0), .6)), 6.4*(1. - gloss)), smoothstep(.12, .35, gloss));
    vec2 a; float w0 = fvOut(vW, r, mix(.35, .03, gloss), a); e = mix(e, fvSkyAt(r), w0); s += min(fr,.6)*e*2.0*vB.z*smoothstep(.0, .35, gloss)*clamp(lum, .6, 1.3); }
  // the fire's own shape in whatever is polished, drawn out by the boards
  if (gloss > .15) { vec3 r = reflect(-v, n0); if (r.z < -.02) { float t = (-8.62 - vW.z)/r.z; vec3 h = vW + r*t; float sf = .06 + .3*(1. - gloss)*min(t, 2.5);
    float k = (1. - smoothstep(.42 - .6*sf, .42 + sf, abs(h.x)))*smoothstep(.3 - sf, .42 + sf, h.y)*(1. - smoothstep(.62 - sf, .98 + 2.5*sf, h.y)); if (t > 0.) s += vec3(1.,.36,.08)*k*fl*(.05 + .95*pow(1. - max(dot(n0,v),0.), 5.))*gloss*clamp(lum, .4, 1.5)*vB.z*2.4*smoothstep(0., .03, vB.y); } }
  if (vM.z > .9 && vM.z < 1.1 && vW.y < 2.56) { float d = length(vW.xz - vec2(0., -5.3)); lit = .5 + 1.5*exp(-d*d*190.) - .35*smoothstep(.12, .138, d); } // (frosted: the lamp behind it a soft round)
  vec3 c = alb*E*.36 + s*.5 + vC*vM.z*.28*lit*(id == 9. ? vec3(1., .93 + .07*min(lit, 1.), .82 + .18*min(lit, 1.)) : vec3(1.));
  c += fvBeam(vW) + scr;
  gl_FragColor = vec4(c*uGain, 1.0);
  #include <colorspace_fragment>
}`;

// the scans: their own colour, relief and roughness, in the same baked light
const SVERT = `attribute vec4 aBake; varying vec3 vW, vN; varying vec2 vU; varying vec3 vB; varying float vS;
void main(){ vS = aBake.w; vW = position; vN = normal; vU = uv; vB = vec3(aBake.x*aBake.x, aBake.y*aBake.y, aBake.z)*vec3(1.6,1.6,1.0); gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`;
const SFRAG = `uniform sampler2D tMap, tNor, tMet; uniform float uTime, uGain; uniform vec2 uLift; ${MIRROR}
varying vec3 vW, vN; varying vec2 vU; varying vec3 vB; varying float vS;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
${RELIEF}
${SIGHT}
${LIGHT}
void main(){
  vec3 n0 = normalize(vN), v = normalize(cameraPosition - vW), alb; vec4 cl = texture2D(tMap, vU); alb = pow(cl.rgb, vec3(uLift.x))*uLift.y; if (!gl_FrontFacing) n0 = -n0;
#ifdef FV_CUT
  if (cl.a < .35) discard;
#endif
  vec3 px = dFdx(vW), py = dFdy(vW); vec2 ux = dFdx(vU), uy = dFdy(vU); vec3 a = cross(py, n0), b = cross(n0, px), T = a*ux.x + b*uy.x, B = a*ux.y + b*uy.y;
  float k = inversesqrt(max(max(dot(T,T), dot(B,B)), 1e-20)); vec2 t = texture2D(tNor, vU).ra*2.0 - 1.0; vec3 n = normalize(T*k*t.x - B*k*t.y + n0*sqrt(max(1. - dot(t, t), .02))); // (the pictures' down is v's up)
#ifdef FV_CUT
  float ro = .85;
#else
  float ro = clamp(cl.a, .12, 1.0);
#endif
#ifdef FV_METAL
  float me = texture2D(tMet, vU).r;
#elif defined(FV_BARE)
  float me = .92;
#else
  float me = 0.;
#endif
  float fl = .82 + .1*sin(uTime*7.3) + .07*sin(uTime*12.9+1.7) + .05*sin(uTime*23.1), fs = .84 + .085*sin(uTime*7.3 - .9) + .04*sin(uTime*12.9 + .5) + .05*sin(uTime*1.9);
  vec3 red = mix(vec3(1.12,.86,.7), vec3(.97,1.03,1.08), smoothstep(.68, 1., fs));
  ${LAMPLIGHT ? "vec2 dl = fvDirect(vW, n0, n);" : "vec2 rl = relief(n0, n), dl = vB.xy*rl;"}
  vec3 E = vec3(1.,.765,.63)*dl.x + vec3(1.,.56,.27)*fl*red*dl.y; E *= mix(.7, 1.0, vB.z);
  E += (fvLobe(tStill, vW, n) + fvLobe(tFire, vW, n)*fs*red)*${DAY ? "5.4" : LAMPLIGHT ? "5.0" : "7.0"}*mix(.35, 1.0, vB.z); { float c = max(dot(n, SD), 0.); if (c > 0.) E += SE*${DAY ? "1." : "(vW.z < -2.46 ? .3 : 1.)"}*c*fvSun(vW + n0*.02, ${DAY ? ".006" : ".03"} + max(-2.35 - vW.z, 0.)*${DAY ? ".003" : ".02"})*smoothstep(.25, .75, vS); }
  vec3 F0 = mix(vec3(.04), alb, me), s = vec3(0.0), r = reflect(-v, n); float pw = 2.0/(ro*ro*ro*ro) - 1.0; pw = clamp(pw, 2.0, 700.0); vec3 fr = F0 + (1.0-F0)*pow(1.0 - max(dot(n,v),0.0), 5.0)*(1.0-ro*.7);
  float open = clamp((vB.x + vB.y)*4.0, .15, 1.0);
  for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d); s += (i==${NL - 1}?fl:1.0)*LC[i]*pow(max(dot(r, d/sqrt(l2)),0.0), pw*.25)*(pw*.25+2.0)/8.0/(l2+.3)${LAMPLIGHT ? "*fvSv[i]" : ""}; }
  s = s*fr${LAMPLIGHT ? "" : "*open"}; { vec3 e = fvLobe(tStill, vW + r*.4, r) + fvLobe(tFire, vW + r*.4, r)*fl; if (uRoom > .5) e = mix(e, fvRoom(vW, r, 7.*ro), smoothstep(.75, .4, ro)); vec2 a; e = mix(e, fvSkyAt(r), fvOut(vW, r, ro*.6, a)*vS); s += fr*e*1.6*vB.z*(1.0-ro*.6); }
  vec3 c = alb*(1.0-me)*E*.36*1.25 + s*.6; c += fvBeam(vW);
  gl_FragColor = vec4(c*uGain, 1.0);
  #include <colorspace_fragment>
}`;

const GLASS = `uniform float uTime, uGain; ${MIRROR}
varying vec3 vW, vN; varying vec2 vQ;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
void main(){
  vec3 v = normalize(cameraPosition - vW), n = normalize(vN); bool inside = dot(n, v) > 0.0; if (!inside) n = -n; // vN looks into the room
  // old panes: never quite flat, each hung a hair differently
  vec2 pane = floor(vQ * vec2(1.6, 1.5)); vec3 wob = vec3(sin(vQ.x*5.0+vQ.y*3.1), sin(vQ.y*6.3+vQ.x*2.0), 0.0)*.006 + vec3(sin(pane.x*7.1+pane.y*3.3), sin(pane.y*5.7+pane.x), 0.0)*.008;
  n = normalize(n + (abs(n.z) > .5 ? wob.xyz : wob.zyx));
  float fr = .08 + .92*pow(1.0 - max(dot(n, v), 0.0), 5.0); vec3 r = reflect(-v, n), c;
  if (inside) { c = uRoom > .5 ? fvRoom(vW, r, .4) : vec3(.012,.009,.007)*(.8+.5*r.y); // the room, on dark glass
    { vec3 d = LP[${NL - 1}]-vW; float l = length(d); vec3 q = r*l - d; q.y = q.y*.6 + .06; c += vec3(1.,.42,.1)*.7*exp(-dot(q,q)*34.)*(.85 + .15*sin(uTime*9.)); } c *= uGain; }
  else { // the night: sky over a black treeline, the moon, the campfire
    float sky = smoothstep(.12, .34, r.y + .05*sin(r.x*31.)*sin(r.x*13.+1.)); c = mix(vec3(.0006,.0008,.0012), vec3(.012,.018,.032)*(1.3-r.y*.6), sky);
    vec3 m = normalize(vec3(-.35,.36,1.)); c += vec3(.8,.9,1.)*(.8*smoothstep(.99985,.99995,dot(r,m)) + .03*pow(max(dot(r,m),0.),180.));
    vec3 f = vec3(4.,.45,20.)-vW; float a = acos(clamp(dot(r,normalize(f)),-1.,1.))*length(f); c += vec3(1.,.42,.12)*.9*exp(-a*a*3.0); }
  ${SUN ? `if (!inside) { c = mix(vec3(.02,.02,.022), ${SUNGL.sky}*.36*vec3(1.1,.95,.9), smoothstep(-.02,.1,r.y)); c += ${SUNGL.e}*.05*pow(max(dot(r,${SUNGL.dir}),0.),40.); c *= uGain; }` : ""}
  // a little dust at the edges of the panes
  gl_FragColor = vec4(c*fr*(inside ? 2.5 : 1.4), 0.0); // (two faces to a pane, and a dark night behind it)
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

/** The bounced light: the lamps' (with the day's added, by day) and the fire's, apart, so it can flicker. */
async function probes() {
  const [nx, ny, nz] = PROBES.n, count = nx * ny * nz * 24, H16 = THREE.DataUtils;
  const get = async (f) => { const r = await fetch(new URL(`./light/${f}.bin`, import.meta.url)); const a = r.ok ? new Uint16Array(await r.arrayBuffer()) : null; return a?.length === count ? a : new Uint16Array(count); };
  const [lamps, fire, day] = await Promise.all([get("lamps"), get("fire"), SUN ? get("sunset") : null]);
  // (the day is baked in lux: brought to the room's own units)
  // (and part way back to white, as the eye does: four bounces off old pine come out red)
  if (day) for (let i = 0; i < count; i += 4) {
    const c = [0, 1, 2].map((k) => H16.fromHalfFloat(day[i + k])), l = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
    for (let k = 0; k < 3; k++) lamps[i + k] = H16.toHalfFloat(H16.fromHalfFloat(lamps[i + k]) + (1.7 * (c[k] * 0.5 + l * [1.12, 0.97, 0.8][k] * 0.5)) / GAIN);
  }
  // by night the lamps' own bounce is brought part way back to white in the same way
  else for (const [vol, gain, white] of [[lamps, 1.9, 0.6], [fire, 1.5, 0.35]]) for (let i = 0; i < count; i += 4) {
    const c = [0, 1, 2].map((k) => H16.fromHalfFloat(vol[i + k])), l = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
    for (let k = 0; k < 3; k++) vol[i + k] = H16.toHalfFloat(gain * (c[k] * (1 - white) + l * [1.25, 0.95, 0.68][k] * white));
  }
  return [lamps, fire].map((d) => { const t = new THREE.Data3DTexture(d, nx * 6, ny, nz); t.format = THREE.RGBAFormat; t.type = THREE.HalfFloatType; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; });
}

/** The record changer on the shelf: a platter, a tall spindle with the records
 *  that wait on it, the arm that holds them level, and the tone arm. */
function turntable() {
  const [x, z] = TURN.at, y = TURN.plate, [px, py, pz] = TURN.pivot, steel = 0xb4b2ac;
  put(rb(0.43, 0.006, 0.32, 0.002, -3.1, 0.987, z), 0x2a2622, { gloss: 0.35 });
  put(cy(0.153, 0.153, 0.013, x, y - 0.015, z, 48), 0x8d8a84, { gloss: 0.7, jitter: 0 });
  put(cy(0.147, 0.147, 0.003, x, y - 0.003, z, 40), 0x17151a, { gloss: 0.1 });
  for (let k = 0; k < 5; k++) put(new THREE.CylinderGeometry(0.15, 0.15, 0.0026, 48, 1).translate(x, y + (k + 0.5) * TURN.thick, z), 0x0c0b0b, { ph: PH.disc, gloss: 0.8, jitter: 0, uv: [k, 0, 0, 0] });
  put(cy(0.0036, 0.0036, 0.112, x, y, z, 8), steel, { gloss: 0.9 });
  // the arm that rests on the waiting records
  put(cy(0.009, 0.007, 0.122, x - 0.13, 0.988, z - 0.142, 12), steel, { gloss: 0.8 });
  put(rodI(V(x - 0.13, 1.108, z - 0.142), V(x, 1.112, z), 0.0045, 8), steel, { gloss: 0.8 });
  put(cy(0.016, 0.018, 0.012, x, 1.106, z, 16), 0x1a1816, { gloss: 0.5 });
  // the tone arm, drawn at its rest: along the changer's side, off the record
  put(cy(0.022, 0.02, 0.03, px, 0.988, pz, 18), 0x35312d, { gloss: 0.6 }); put(cy(0.011, 0.011, py - 1.006, px, 1.012, pz, 14), steel, { gloss: 0.8 });
  const d = V(x - px, 0, z - pz).normalize().applyAxisAngle(V(0, 1, 0), -TURN.rest), at = (r, h = 0) => V(px + d.x * r, py + h, pz + d.z * r), part = { ph: PH.arm, gloss: 0.8, jitter: 0 };
  put(rodI(at(-0.03), at(TURN.reach - 0.018), 0.0042, 8), 0xc4c1ba, part);
  put(rodI(at(-0.052), at(-0.026), 0.0125, 14), 0x2c2927, part);
  put(rb(0.036, 0.009, 0.018, 0.002, 0, 0, 0, -Math.atan2(d.z, d.x)).translate(at(TURN.reach - 0.008).x, py - 0.003, at(TURN.reach - 0.008).z), 0x1b1917, part);
  put(rodI(at(TURN.reach, -0.006), at(TURN.reach + 0.001, -0.013), 0.0012, 5), 0xd8d2c4, part);
  put(rodI(at(TURN.reach + 0.008, 0), at(TURN.reach + 0.022, 0.006), 0.0012, 5), 0xc4c1ba, part);
  // its rest, and two knobs
  put(cy(0.005, 0.004, 0.05, at(0.13).x, 0.988, at(0.13).z, 8), 0x2a2622, { gloss: 0.4 });
  for (const k of [0, 1]) put(cy(0.013, 0.012, 0.014, -2.925 + k * 0.0, 0.99, z + 0.1 + k * 0.036, 16), k ? 0xd9d2c2 : 0x2f2b28, { gloss: 0.6 });
}
/** The kitchen, close up: a white enamel sink let into the counter, its brass
 *  tap, plates in a rack, mugs on hooks, a kettle, bread on its board, a cloth. */
function kitchen() {
  const [x0, x1, z0, z1] = SINK, zc = (z0 + z1) / 2, kz1 = -2.62, enamel = 0xd2c6ac, brass = 0xa8823e, wood = { ph: PH.wood, axis: 2, gloss: 0.5, jitter: 0.02 }, white = { gloss: 0.75, jitter: 0 };
  // the counter goes on past it, and a strip before and behind
  put(rb(0.66, 0.05, kz1 + 0.02 - z1, 0.012, 3.71, 0.9, (z1 + kz1 + 0.02) / 2), 0xa87848, wood);
  put(rb(4.04 - x1, 0.05, z1 - z0 + 0.02, 0.006, (4.04 + x1) / 2, 0.9, zc), 0xa87848, wood);
  // its cupboard under the top either side of the bowl, and the plinth the doors stand over
  for (const [a, b] of [[-5.05, z0 - 0.02], [z1 + 0.02, kz1]]) put(bx(0.58, 0.2, b - a, 3.74, 0.78, (a + b) / 2), 0x4a4f45, { ph: PH.boards, axis: 1, jitter: 0 });
  // the bowl: a front that shows, four sides and a floor seen from within, a rolled rim
  const d = 0.2, y = 0.925, w = 0.022;
  put(rb(w, d + 0.03, z1 - z0 + 0.03, 0.01, x0 - 0.045, y - d / 2, zc), enamel, white);
  put(rb(w, d, z1 - z0 + 0.03, 0.008, x1, y - d / 2 - 0.004, zc), enamel, white);
  for (const z of [z0, z1]) put(rb(x1 - x0 + 0.06, d, w, 0.008, (x0 + x1) / 2 - 0.02, y - d / 2 - 0.004, z), enamel, white);
  put(bx(x1 - x0 + 0.05, 0.014, z1 - z0, (x0 + x1) / 2 - 0.02, y - d + 0.012, zc, 0, 0.08), 0xc4b89e, white);
  for (const z of [z0, z1]) put(rodI(V(x0 - 0.045, y + 0.002, z), V(x1, y + 0.002, z), 0.0135, 10), enamel, white);
  for (const x of [x0 - 0.045, x1]) put(rodI(V(x, y + 0.002, z0), V(x, y + 0.002, z1), 0.0135, 10), enamel, white);
  for (const x of [x0 - 0.045, x1]) for (const z of [z0, z1]) put(new THREE.SphereGeometry(0.0135, 10, 8).translate(x, y + 0.002, z), enamel, white);
  put(cy(0.024, 0.024, 0.004, 3.7, y - d + 0.019, zc, 18), 0x6c6860, { gloss: 0.8 }); put(cy(0.015, 0.015, 0.002, 3.7, y - d + 0.022, zc, 14), 0x15130f, {});
  // the tap: a bridge on two legs, a swan's neck over the bowl, two crosses to turn
  const tx = 3.935, ty = 0.99, metal = { gloss: 0.9, jitter: 0 };
  for (const s of [-1, 1]) {
    put(cy(0.02, 0.016, 0.014, tx, 0.925, zc + s * 0.085, 16), brass, metal); put(cy(0.0085, 0.0085, 0.075, tx, 0.925, zc + s * 0.085, 12), brass, metal);
    put(cy(0.012, 0.01, 0.022, tx, 0.995, zc + s * 0.085, 14), brass, metal);
    for (const a of [0.5, 0.5 + H]) put(rodI(V(tx - Math.cos(a) * 0.03, 1.02, zc + s * 0.085 - Math.sin(a) * 0.03), V(tx + Math.cos(a) * 0.03, 1.02, zc + s * 0.085 + Math.sin(a) * 0.03), 0.0045, 8), brass, metal);
  }
  put(rodI(V(tx, ty, zc - 0.085), V(tx, ty, zc + 0.085), 0.0085, 12), brass, metal);
  put(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(tx, ty, zc), V(tx, 1.1, zc), V(tx - 0.012, 1.175, zc), V(tx - 0.07, 1.222, zc), V(tx - 0.14, 1.2, zc), V(tx - 0.168, 1.14, zc), V(tx - 0.17, 1.105, zc)]), 30, 0.0095, 12), brass, metal);
  put(cy(0.0125, 0.011, 0.014, tx - 0.17, 1.095, zc, 14), brass, metal);
  // by the bowl: soap in its dish, a scrubbing brush
  put(rb(0.075, 0.012, 0.11, 0.005, 3.955, 0.932, z1 + 0.09), 0xc6bfae, { gloss: 0.6 }); put(rb(0.045, 0.022, 0.075, 0.009, 3.955, 0.95, z1 + 0.09, 0.15), 0xcdbf8e, { gloss: 0.35 });
  // the kettle on its ring: a body, a shoulder, a spout, a lid, a handle over the top
  const kx = 3.72, kz = -4.72, ink = 0x24434e, coat = { gloss: 0.7, jitter: 0 };
  put(new THREE.LatheGeometry([[0, 0], [0.085, 0], [0.1, 0.018], [0.102, 0.05], [0.09, 0.095], [0.062, 0.122], [0.05, 0.128]].map(([a, b]) => new THREE.Vector2(a, b)), 28).translate(kx, 0.926, kz), ink, coat);
  put(new THREE.LatheGeometry([[0.056, 0], [0.05, 0.008], [0.03, 0.017], [0.008, 0.021], [0, 0.021]].map(([a, b]) => new THREE.Vector2(a, b)), 22).translate(kx, 1.053, kz), ink, coat); put(new THREE.SphereGeometry(0.012, 12, 8).translate(kx, 1.083, kz), 0x17130f, { gloss: 0.4 });
  put(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(kx - 0.05, 0.965, kz + 0.06), V(kx - 0.082, 0.99, kz + 0.098), V(kx - 0.1, 1.035, kz + 0.12), V(kx - 0.118, 1.052, kz + 0.14)]), 14, 0.0135, 10), ink, coat);
  put(new THREE.TorusGeometry(0.075, 0.0055, 8, 24, Math.PI).rotateY(0.9).translate(kx, 1.055, kz), 0x17130f, { gloss: 0.4 }); put(rodI(V(kx - 0.026, 1.13, kz + 0.033), V(kx + 0.026, 1.13, kz - 0.033), 0.0105, 10), 0x6a4024, { ph: PH.wood });
  // the board against the wall, the loaf and its knife on the other
  put(rb(0.02, 0.34, 0.22, 0.008, 3.965, 1.1, -4.42, 0, 0, -0.16), 0x9a6a3c, { ph: PH.wood, axis: 1, gloss: 0.15 });
  const loaf = new THREE.SphereGeometry(0.1, 24, 16).scale(0.62, 0.5, 1.15), lp = loaf.attributes.position;
  for (let i = 0; i < lp.count; i++) { const z = lp.getZ(i), u = lp.getY(i); lp.setY(i, Math.max(-0.028, u * (1 - 0.1 * Math.max(0, Math.sin(z * 62)) * (u > 0 ? 1 : 0)))); }
  loaf.computeVertexNormals(); put(loaf.rotateY(0.25).translate(3.6, 0.989, -3.44), 0x9a5f2c, { ph: PH.rock, gloss: 0.06 });
  put(rb(0.016, 0.004, 0.17, 0.0015, 3.52, 0.966, -3.44, 0.1), 0xb4b2ac, { gloss: 0.85 }); put(rb(0.02, 0.014, 0.1, 0.005, 3.51, 0.97, -3.305, 0.1), 0x3a2416, { ph: PH.wood, gloss: 0.3 });
  // the shelf over the kettle: jars above, mugs on hooks below, plates standing at the end
  const o = -2.12, a = -3.42 + o, b = -2.72 + o, sy = 1.62;
  put(rb(0.19, 0.026, b - a, 0.006, 3.9, sy, (a + b) / 2), 0x8a5a32, { ph: PH.wood, axis: 2, gloss: 0.2 });
  for (const z of [a + 0.07, b - 0.07]) put(rb(0.15, 0.022, 0.022, 0.005, 3.92, sy - 0.03, z), 0x5a3820, { ph: PH.wood }), put(rodI(V(3.85, sy - 0.03, z), V(3.975, sy - 0.15, z), 0.009, 8), 0x5a3820, { ph: PH.wood });
  [[-3.3, 0.042, 0.13, 0xb9a06a], [-3.2, 0.036, 0.1, 0x6e2f1c], [-3.115, 0.04, 0.145, 0xd8cba6]].forEach(([z_, r, h, c]) => { const z = z_ + o; put(cy(r, r * 0.97, h, 3.9, sy + 0.013, z, 18), c, { gloss: 0.7 }); put(cy(r * 0.9, r * 0.9, 0.016, 3.9, sy + 0.013 + h, z, 18), 0x7a5a34, { ph: PH.wood }); });
  for (let k = 0; k < 4; k++) put(new THREE.LatheGeometry([[0, 0], [0.045, 0], [0.07, 0.006], [0.098, 0.014], [0.1, 0.018], [0.096, 0.019], [0.066, 0.011], [0, 0.007]].map(([p, q]) => new THREE.Vector2(p, q)), 30).rotateZ(H - 0.14).translate(3.955 - k * 0.026, sy + 0.112, -2.87 + o), [0xd6d2c4, 0xcfcabb, 0x3f6470, 0xd6d2c4][k], { gloss: 0.75, jitter: 0.02 });
  [[-3.3, 0x7a2e22], [-3.16, 0xd2cbb8], [-3.02, 0x35545e], [-2.88, 0xa9853c]].forEach(([z_, c], k) => {
    const z = z_ + o, g = [new THREE.LatheGeometry([[0, 0], [0.034, 0], [0.039, 0.008], [0.04, 0.078], [0.0375, 0.08], [0.036, 0.076], [0.035, 0.012], [0, 0.009]].map(([p, q]) => new THREE.Vector2(p, q)), 20), new THREE.TorusGeometry(0.024, 0.0055, 8, 14, Math.PI).rotateZ(-H).translate(0.038, 0.042, 0)];
    put(new THREE.TorusGeometry(0.011, 0.002, 6, 10, Math.PI * 1.4).translate(3.885, sy - 0.024, z), 0x15120f, { gloss: 0.5 });
    // (by its handle, so the cup hangs mouth to the side and a little down)
    for (const q of g) put(q.translate(-0.062, -0.042, 0).rotateZ(H + 0.22 + k * 0.03).rotateY(0.35 + k * 0.4).translate(3.885, sy - 0.036, z), c, { gloss: 0.7, jitter: 0 });
  });
  // the rug's fringe, at its two ends
  // (knotted: a cord of twisted ends every two centimetres, each lying its own way)
  for (const s of [-1, 1]) for (let k = 0; k < 98; k++) {
    const z = -7.73 + k * 0.0202, l = 0.062 + R() * 0.03, an = (R() - 0.5) * 0.9, bend = (R() - 0.5) * 0.02, o = { ph: PH.cloth, jitter: 0.25 };
    const cord = new THREE.CylinderGeometry(0.0042, 0.0062, l, 6, 3).rotateZ(s * H).translate(s * (0.012 + l / 2), 0, 0), p = cord.attributes.position;
    for (let i = 0; i < p.count; i++) { const f = Math.abs(p.getX(i)) / l; p.setZ(i, p.getZ(i) * (1 + 0.5 * f * f) + bend * f * f); p.setY(i, p.getY(i) * (1 - 0.35 * f) + 0.009 * (1 - Math.min(1, f * 1.6))); }
    cord.computeVertexNormals(); put(cord.rotateY(an).translate(0.35 + s * 1.345, 0.0655, z), 0x9c8a6c, o);
    put(new THREE.SphereGeometry(0.0074, 7, 5).translate(0.35 + s * 1.354, 0.0735, z), 0x9c8a6c, o);
  }
  // a cloth over the front of the sink, three stripes near its hem
  const cloth = (v0, v1, n, lift, color) => {
    const cl = new THREE.PlaneGeometry(0.2, 1, 14, n), p = cl.attributes.position;
    for (let i = 0; i < p.count; i++) { const u = p.getX(i), v = v0 + (0.5 - p.getY(i)) * (v1 - v0), over = Math.max(0, 0.05 - v); p.setXYZ(i, x0 - 0.074 - lift + over * 1.3 + Math.sin(u * 46) * 0.006 * Math.min(1, v * 4), y + 0.02 - Math.max(0, v - 0.05) - over * 0.05, zc + 0.12 + u * (1 - 0.12 * v)); }
    cl.computeVertexNormals(); const cb = cl.clone(), ci = Array.from(cb.index.array); for (let i = 0; i < ci.length; i += 3) [ci[i], ci[i + 1]] = [ci[i + 1], ci[i]]; cb.setIndex(ci); cb.computeVertexNormals();
    for (const k of [cl, cb]) put(k, color, { ph: PH.cloth, jitter: 0 });
  };
  cloth(0, 0.4, 16, 0, 0xc9bfa6);
  for (const [q, h] of [[0.3, 0.007], [0.318, 0.022], [0.351, 0.007]]) cloth(q, q + h, 2, 0.0025, 0x7a2a20);
}
/** How far round the tone arm stands when its needle is r metres from the spindle (0: straight at it). */
export const armAt = (r) => { const D = Math.hypot(TURN.at[0] - TURN.pivot[0], TURN.at[1] - TURN.pivot[2]), L = TURN.reach; return Math.acos(Math.max(-1, Math.min(1, (D * D + L * L - r * r) / (2 * D * L)))); };
TURN.rest = armAt(0.187);

/** The room as bare triangles with their mean colours, and its lights, for bake/bake.mjs. */
function dumpRoom(list) {
  const P = [], A = [];
  for (const { geo } of list) {
    const p = geo.attributes.position, col = geo.attributes.aCol, m = geo.attributes.aM, ix = geo.index; let flat = null;
    if (!col) flat = [0.2, 0.15, 0.1]; // (a scan: old wood and brown cloth, near enough for a bounce)
    for (let i = 0; i < ix.count; i += 3) {
      const a = ix.getX(i), id = m ? Math.floor(m.getX(a) + 0.01) : 0; if (m && m.getZ(a) > 0.3) continue; // (what glows is not in its own light's way)
      for (let k = 0; k < 3; k++) { const j = ix.getX(i + k); P.push(p.getX(j), p.getY(j), p.getZ(j)); }
      A.push(...(flat ?? (id === PH.art ? [0.4, 0.33, 0.24] : [0, 1, 2].map((k) => col.array[a * 3 + k] * (id === PH.plaid ? 0.6 : 1)))));
    }
  }
  const warm = [1, 0.765, 0.63], { x0, x1, z0, z1 } = HOUSE, D = SUN ?? { dir: [0, -1, 0], color: [0, 0, 0], lux: 0 };
  const rects = [...WINDOWS.front.map((r) => ({ axis: "z", at: z1 + 0.05, r })), { axis: "z", at: z1 + 0.05, r: DOOR }, ...WINDOWS.back.map((r) => ({ axis: "z", at: z0 - 0.05, r })), ...WINDOWS.left.map((r) => ({ axis: "x", at: x0 - 0.05, r })), ...WINDOWS.right.map((r) => ({ axis: "x", at: x1 + 0.05, r }))];
  const meta = { probes: PROBES, tris: A.length / 3, lamps: LAMPS.map((L) => ({ ...L, k: L.k * (L.gain ?? 1), c: warm })), hearth: { ...FLAME, c: [1, 0.56, 0.27] }, rects, sun: { dir: D.dir, e: D.color.map((c) => c * D.lux), sky: SUN ? DAY_SKY.map((c, i) => c * [1.5, 1.15, 0.95][i]) : [0, 0, 0], ground: SUN ? DAY_SNOW : [0, 0, 0] } };
  let j = JSON.stringify(meta); while (j.length % 4) j += " ";
  return new Blob([new Uint32Array([j.length]), j, new Float32Array(P), new Float32Array(A)]);
}

export async function buildHouse({ scene, uniforms }) {
  const L = new THREE.TextureLoader(), tex = async (f) => { const t = await L.loadAsync(new URL(f, import.meta.url).href); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
  const covers = ["lovedoesntleave", "alone", "mustwe", "bluemountain", "somebodysknockin"];
  const [tRock, ...pics] = await Promise.all([tex("./textures/photo/stone.jpg"), ...covers.map((c) => fetch(new URL(`./art/${c}.webp`, import.meta.url)).then((r) => r.blob()).then(createImageBitmap))]);
  const cv = document.createElement("canvas"); cv.width = 3200; cv.height = 1280; const ink = cv.getContext("2d"); ink.imageSmoothingQuality = "high"; ink.scale(2.5, 2.5); await drawMap(ink); pics.forEach((b, i) => ink.drawImage(b, i * 256, 0, 256, 256)); // (as fine as the covers themselves)
  const tArt = new THREE.CanvasTexture(cv); tArt.colorSpace = THREE.SRGBColorSpace; tArt.anisotropy = 8;
  shell(); for (const [w, list] of Object.entries(WINDOWS)) for (const o of list) windowIn(w, ...o); doorIn(); hearth(); furnish(); turntable(); kitchen(); firewood(); keys(); writing(); sills();
  const [still, fire] = await probes();
  const vol = { tStill: { value: still }, tFire: { value: fire }, uMoonGain: DAY ? { value: 1 } : NIGHT.uBeam, tRoom: { value: null }, uRoom: { value: 0 }, uSteps: { value: matchMedia("(pointer: coarse)").matches ? 6 : 16 } };
  const cloth = photo("room/cloth", { wrap: true, anisotropy: FINE ? 16 : 4 }).then((c) => (CLOTH.value = c));
  const scans = await furniture(); // (first: what it shades is baked into the room)
  await cloth;
  const g = mergeGeometries(parts); bake(g);
  const mat = (map) => new THREE.ShaderMaterial({ uniforms: { ...Object.fromEntries([["tW", "log"], ["tB", "floor"], ["tK", "stone"]].flatMap(([u, s]) => [..."cn", ...(FINE && s !== "floor" ? "h" : "")].map((k) => [u + k, scan(s, k)]))), tRock: { value: tRock }, tCl: CLOTH, tArt: { value: map ?? tArt }, ...(LAMPLIGHT ? ROOMLIGHT : {}), uTime: uniforms.uTime, uSpin: SPIN, uArm: TURN.uArm, uDrop: TURN.uDrop, uSong: TURN.uSong, uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, ...vol, uGain: { value: GAIN * FILL }, uMapped: { value: !!map } }, vertexShader: VERT, fragmentShader: FRAG, side: map ? THREE.DoubleSide : THREE.FrontSide });
  const add = (geo, m, name) => { const o = new THREE.Mesh(geo, m); o.name = name; o.userData.indoor = true; scene.add(o); return o; };
  band(add(g, mat(), "house inside"), { step: 0.9 });
  const coats = {};
  await Promise.all([...new Set(scans.map((s) => s.m))].map(async (m) => { const f = await finish(m); coats[m] = { on: { ...(f.k ? { FV_METAL: 1 } : {}), ...(f.soft ? { FV_CUT: 1 } : {}) }, u: { tMap: { value: f.c }, tNor: { value: f.n }, tMet: { value: f.k } } }; }));
  for (const s of scans) { bake(s.geo);
    add(s.geo, new THREE.ShaderMaterial({ defines: coats[s.m].on, uniforms: { ...coats[s.m].u, ...(LAMPLIGHT ? ROOMLIGHT : {}), uLift: { value: new THREE.Vector2(...(s.lift ?? [1, 1])) }, uTime: uniforms.uTime, ...vol, uGain: { value: GAIN * FILL } }, vertexShader: SVERT, fragmentShader: SFRAG, side: THREE.DoubleSide }), "scan " + s.name); }
  // what was built in Blender for the room (indoors.js), in the same light
  const made = await indoors();
  for (const s of made) { bake(s.geo);
    add(s.geo, new THREE.ShaderMaterial({ defines: s.metal ? { FV_BARE: 1 } : {}, uniforms: { tMap: { value: s.map }, tNor: { value: s.nor }, ...(LAMPLIGHT ? ROOMLIGHT : {}), uLift: { value: new THREE.Vector2(1, 1) }, uTime: uniforms.uTime, ...vol, uGain: { value: GAIN * FILL } }, vertexShader: SVERT, fragmentShader: SFRAG, side: THREE.DoubleSide }), "made " + s.name); }
  // (?dump: the room as the baker wants it, bake/bake.mjs)
  if (new URLSearchParams(location.search).has("dump")) window.__room = dumpRoom([{ geo: g }, ...scans, ...made]);
  { const e = buildEmbers({ scene, uniforms, at: { x: 0, y: 0.32, z: -8.86 }, k: 0.82, gain: 2.6 }); e.userData.indoor = true; }
  buildCandles({ scene, uniforms, at: CANDLES.map(({ x, y, z }, i) => [x, y + 0.004, z, 0.036 + 0.004 * i, 46]) }).userData.indoor = true;
  // the glass
  const pg = mergeGeometries(PANES.map(({ alongX, u, y, w, h, at, s }) => { const q = new THREE.PlaneGeometry(w, h); if (alongX) { if (s < 0) q.rotateY(Math.PI); q.translate(u, y, at); } else { q.rotateY(s * H); q.translate(at, y, u); } return q; }));
  const glass = add(pg, new THREE.ShaderMaterial({ uniforms: { uTime: uniforms.uTime, tRoom: vol.tRoom, uRoom: vol.uRoom, uGain: { value: GAIN * FILL } }, vertexShader: "varying vec3 vW, vN; varying vec2 vQ; void main(){ vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; vN = normal; vQ = vec2(abs(normal.z)>.5?w.x:w.z, w.y); gl_Position = projectionMatrix*viewMatrix*w; }", fragmentShader: GLASS, transparent: true, premultipliedAlpha: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }), "house glass");
  glass.renderOrder = 4;
  { // dust hanging in the moonlight: a grain shows only where the light finds it
    const n = 1400, p = new Float32Array(n * 3); for (let i = 0; i < n; i++) p.set([Math.random() * 8 - 4, Math.random() * 2.6, Math.random() * 6.8 - 9], i * 3);
    const dg = new THREE.BufferGeometry(); dg.setAttribute("position", new THREE.BufferAttribute(p, 3));
    const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: { uTime: uniforms.uTime, uTarget: uniforms.uTarget, ...vol, uGain: { value: GAIN * FILL } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: "uniform float uTime; uniform vec2 uTarget; varying vec3 vW; varying float vK; void main(){ vec3 p = position; float s = p.x*7. + p.z*13.; p += .16*vec3(sin(uTime*.13 + s), sin(uTime*.09 + s*1.7), cos(uTime*.11 + s*.6)); vW = p; vec4 v = viewMatrix*vec4(p, 1.); gl_Position = projectionMatrix*v; float z = max(-v.z, .3), px = uTarget.y*.0024/z; gl_PointSize = clamp(px, 1.2, 4.); vK = (.35 + .65*pow(.5 + .5*sin(uTime*.7 + s*3.), 2.))*smoothstep(.5, 1.4, z)*smoothstep(8., 3., z)*min(1., px*px/1.44); }",
      fragmentShader: `uniform float uGain; varying vec3 vW; varying float vK; ${LIGHT}\nvoid main(){ float d = length(gl_PointCoord - .5); if (d > .5) discard; gl_FragColor = vec4(SE*fvSun(vW, .02)*vK*.075*smoothstep(.5, .1, d)*uGain, 1.); }` }));
    dust.name = "dust"; dust.frustumCulled = false; dust.userData.indoor = true; dust.renderOrder = 5; scene.add(dust);
  }
  // the walls stop a walker; the doorway does not
  const { x0, x1, z0, z1 } = HOUSE, cz = (z0 + z1) / 2, half = 0.2, d = DOOR[1];
  for (const s of [-1, 1]) solids.push(solid(s * (d + (4.7 - d) / 2), z1 - 0.17, (4.7 - d) / 2, half), solid(s * (x1 - 0.17), cz, half, (z1 - z0) / 2 + 0.28));
  solids.push(solid(0, z0 + 0.17, 4.7, half));
  // the room photographed all round, once it stands and is lit
  const seen = scene.children.filter((o) => o.userData.indoor && o.isMesh && !/glass|ember|candle/.test(o.name));
  const mirror = (renderer, size = 256) => {
    lookRound(renderer, seen.filter((o) => !o.material.defines?.FV_CUT), [...LAMPS, FLAME]);
    const rt = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const cam = new THREE.CubeCamera(0.05, 40, rt), room = new THREE.Scene(), was = [renderer.autoClear, renderer.toneMapping, renderer.getRenderTarget()];
    room.background = new THREE.Color(0.02, 0.03, 0.055);
    room.children = seen; // (only looked at: they stay the place's own)
    cam.position.set(...EYE_AT);
    updateBands(null);
    renderer.autoClear = true; renderer.toneMapping = THREE.NoToneMapping;
    cam.update(renderer, room);
    renderer.autoClear = was[0]; renderer.toneMapping = was[1]; renderer.setRenderTarget(was[2]);
    vol.tRoom.value = rt.texture; vol.uRoom.value = 1;
  };
  return { solids, mirror, stats: { triangles: g.index.count / 3, corners: g.attributes.position.count } };
}
