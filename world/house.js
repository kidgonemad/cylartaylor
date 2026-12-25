// The inside of the house: a furnished room behind real glass. Everything in
// it is one mesh with one material. Its light (four lamps and the hearth) is
// worked out once, corner by corner, when the page loads: soft shadows from
// the furniture and the dimness of corners, so drawing it costs next to
// nothing. The hearth's share is kept apart, so it can flicker.
import { LITE } from "./quality.js";
import { NEON_ROOM, NEON_U } from "./xmas.js";
import { FINE } from "./surface.js";
import { pack, finish } from "./pack.js";
import { indoors, WEAVE } from "./indoors.js";
import { GRAIN, GRAIN_GLSL } from "./grain.js";
import { NEAR, NEAR_GLSL, loadNear } from "./near.js";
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
import { TURN, DISC_GLSL, disc, smoked } from "./deck.js";
import { TOUCH, LEAF_SOLID } from "./touch.js";
import { LAMPLIGHT, ROOMLIGHT, lampSight, lookRound, looking } from "./roomlight.js";
import { inPortions } from "./pace.js";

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
  { p: [0, 2.72, -5.3], c: WARM, k: 0.62, r: 0.14, clear: 0.34, shade: [0.15, 0.17] }, // the lantern over the room
  { p: [3.55, 1.5, -8.5], shade: [0.19, 0.13], c: WARM, k: 0.42, r: 0.14, clear: 0.3, throw: [0.68, 0.76, 0.42], gain: 1.7 }, // the floor lamp by the sofa
  { p: [-3.72, 1.3, -5.05], shade: [0.13, 0.09], c: WARM, k: 0.26, r: 0.10, clear: 0.22, throw: [0.7, 0.72, 0.42], gain: 1.7 }, // the desk lamp
  { p: [-3.7, 1.52, -8.15], shade: [0.19, 0.13], c: WARM, k: 0.4, r: 0.14, clear: 0.28, throw: [0.68, 0.76, 0.42], gain: 1.7 }, // the lamp in his corner
  { p: [3.6, 1.95, -3.9], c: [1.0, 0.74, 0.46], k: 0.24, r: 0.05, clear: 0.2, throw: [0.42, 2, 0.05], gain: 4.4 }, // over the counter
];
const HEARTH = { p: [0, 0.72, -8.35], k: 0.85, r: 0.2 }; // (before the opening, for light laid on at the corners: it goes round nothing)
const FLAME = { p: [0, 0.66, -8.72], k: 3.2, r: 0.2, clear: 0.22 }; // (where it burns: the opening cuts its light out on the rug)
/** The fire in the hearth: one flame in the middle of the logs and a lower one at either end. */
export const HEARTH_FIRES = [[0, 0.35, -8.84, 0.24, 0.52], [-0.19, 0.34, -8.8, 0.17, 0.34], [0.18, 0.34, -8.86, 0.18, 0.4]].map(([x, y, z, r, h]) => ({ x, y, z, r, h, gain: DAY ? 1 : 6.0 }));

/** The candles on the mantel: where each stands and how tall. */
const CANDLES = [[-0.75, 0.2], [-0.62, 0.13], [0.66, 0.17]].map(([x, h]) => ({ x, z: -8.43, h, y: 1.565 + h }));

/** The monitors on the desk: the middle of each one's ring, and which way it looks. */
const EMBLEM = [[[-3.6174, 0.99817, -4.05991], [0.95115, 0.06976, -0.30076]], [[-3.61502, 0.99817, -4.62632], [0.95497, 0.06976, 0.28838]]];

const parts = [], boxes = [], solids = [];
/** One piece: its shape, colour, photograph, how glossy, how much it glows. */
function put(g, color, { ph = 0, gloss = 0, emit = 0, axis = 0, uv = null, jitter = 0.1, glow = null } = {}) {
  const n = g.attributes.position.count, c = new THREE.Color(color), l = 1 + (R() - 0.5) * 2 * jitter;
  const col = new Float32Array(n * 3), m = new Float32Array(n * 4), uvs = new Float32Array(n * 2), seed = R() * 7;
  const src = g.attributes.uv;
  for (let i = 0; i < n; i++) {
    col.set([c.r * l, c.g * l, c.b * l], i * 3);
    m.set([ph + axis * 0.25, gloss, glow ? emit * glow(g.attributes.position.getX(i), g.attributes.position.getY(i), g.attributes.position.getZ(i)) : emit, seed], i * 4);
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
/** Something that stood here is built in Blender now (bake/blend/desk.py): its throws of the dice are still made, so the rest of the room keeps its luck. */
const gone = (pieces) => { for (let k = 0; k < pieces * 2; k++) R(); };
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
  // (walls, mortar, floor, ceiling and skirting: bake/blend/room.py; the draws stay, so that the rest falls as it did)
  const { x0, x1, z0, z1, eave } = HOUSE;
  for (const holes of [[DOOR, ...WINDOWS.front], WINDOWS.back]) courses(x0 + 0.21, x1 - 0.21, LOG_R, eave + 0.1, holes, () => gone(2));
  for (const holes of [WINDOWS.left, WINDOWS.right]) { courses(z0 + 0.21, z1 - 0.21, LOG_R + COURSE / 2, eave + 0.1, holes, () => gone(2)); gone(1); gable((p, q) => { if (q - p - 0.18 >= 0.1) gone(2); }); }
  for (let x = x0 + 0.2; x < x1 - 0.2; x += 0.17) for (let z = z0 + 0.2 - R() * 2; z < z1 + 0.02; ) { const l = 1.6 + R() * 2.2; if (Math.min(z + l, Math.abs(x + 0.085) < 0.62 ? z1 + 0.02 : z1 - 0.2) - Math.max(z, z0 + 0.2) > 0.05) gone(1); z += l; }
  gone(2 * (24 + 9) + 5);
}

/** Frames, sills, bars and curtains round one opening; the glass is separate. */
export const PANES = [];
function windowIn(wall, a0, a1, y0, y1) {
  const { x0, x1, z0, z1 } = HOUSE, w = a1 - a0, hh = y1 - y0, c = (a0 + a1) / 2, m = (y0 + y1) / 2;
  const alongX = wall === "front" || wall === "back";
  const s = wall === "front" || wall === "right" ? -1 : 1; // the way into the room
  const face = { front: z1, back: z0, left: x0, right: x1 }[wall];
  // (lining, casings, stool, sash and bars: bake/blend/hearth.py; the draws stay)
  const nu = Math.max(2, Math.round(w / 0.62));
  for (let k = 0; k < 8 + (nu - 1) + 1 + 4; k++) R(), R();
  PANES.push({ nu, full: [w, hh], alongX, u: c, y: m, w: w - 0.06, h: hh - 0.06, at: face + s * 0.15, s });
  if (wall === "right") return;
  R(), R(), gone(2); // (its curtains hang in models/cloth.glb, bake/blend/cloth.py: two draws for the rod, two a side's face)
  gone(2);
}

/** (The mortar over the half logs the side walls start with: room.py; its draws.) */
function sills() { gone(2); }

/** The doorway from inside is built (bake/blend/hearth.py); its draws stay. */
function doorIn() { for (let k = 0; k < 9; k++) R(), R(); }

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
  const st = () => (R(), R(), R()); // (the masonry, firebox, slabs, mantel and dogs: bake/blend/hearth.py; the draws of the old one stay)
  const hole = [-0.55, 0.55, 0.3, 1.12];
  stones(-w, w, 0.06, 2.0, zb, zf, st, hole);
  stones(-0.75, 0.75, 2.0, 4.25, zb, zf - 0.1, st);
  for (let k = 0; k < 13; k++) R(), R();
  // on the mantel: a clock, candles, somebody's cup (indoors.js)
  gone(2 * CANDLES.length); // (their wax, the plate and the stick: bake/blend/mantel.py)
  // firewood stacked by the hearth
  for (let k = 0; k < 11; k++) R(), R(), R(); // (firewood() lays it; the draws stay, so what comes after is where it was)
  block(-w, -0.55, 0, 2, zb - 0.2, zf + 0.04, false); block(0.55, w, 0, 2, zb - 0.2, zf + 0.04, false); block(-0.75, 0.75, 1.15, 4.4, zb - 0.2, zf - 0.05, false);
  block(1.26, 1.75, 0, 0.42, -9.05, -8.58);
  boxes.push([-1.15, 1.4, zf - 0.08, 1.15, 1.56, zf + 0.28]);
  solids.push(solid(0, -8.75, 1.15, 0.5), solid(-1.42, -8.6, 0.12, 0.12)); // (and the poker's stand)
}

/** Firewood by the hearth is built (bake/blend/hearth.py); its draws stay. */
function firewood() { for (let k = 0; k < 13 * 12; k++) R(); }

/** On the desk: the two written pages of the notebook that lies open there. */
function writing() {
  // (a page's own frame: x to the writer's right, y up the page, z off the desk)
  const M = new THREE.Matrix4().makeBasis(V(0, 0, -1), V(-1, 0, 0), V(0, 1, 0)).premultiply(new THREE.Matrix4().makeRotationY(0.08)).setPosition(-3.49, 0.786, -3.775), on = (g) => g.applyMatrix4(M);
  gone(1);
  for (const s of [-1, 1]) {
    // the leaves swell up from the spine and lie down to their edge
    const rise = (u) => 0.006 + 0.0085 * Math.exp(-(((u - 0.032) / 0.05) ** 2)) * Math.min(1, u / 0.014);
    gone(1);
    const leaf = new THREE.PlaneGeometry(0.148, 0.208, 14, 1), p = leaf.attributes.position;
    for (let i = 0; i < p.count; i++) { const u = s * p.getX(i) + 0.074; p.setZ(i, rise(u)); p.setX(i, p.getX(i) + s * 0.075); }
    leaf.computeVertexNormals(); put(on(leaf), 0xe2d5b6, { ph: PH.page, jitter: 0, uv: [s < 0 ? 0 : 1, 0, 1, 1] });
  }
  gone(18); // (its covers and leaves, the pencil, the headphones and their lead)
}
/** The lantern's glowing floor. */
function keys() {
  put(cy(0.138, 0.138, 0.006, 0, 2.532, -5.3, 28), 0xffbe78, { emit: 1.0, jitter: 0 }); // the lantern's floor: frosted glass, the lamp glowing down through it
  gone(58);
}

function lampBody(x, y0, z, y, r, h, stand = 0x1c1815) {
  gone(2); // (all that carries the shade: bake/blend/desk.py)
  const shade = new THREE.CylinderGeometry(r * 0.68, r, h, 28, 3, true).translate(x, y, z);
  put(shade, 0xffc27a, { emit: 0.75, jitter: 0, ph: PH.shade, uv: [0, 0, 1, 1] });
  const inner = shade.clone(), ix = Array.from(inner.index.array); for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]];
  inner.setIndex(ix); put(inner, 0xffd9a0, { emit: 1.1, jitter: 0 });
  put(new THREE.SphereGeometry(0.035, 10, 8).translate(x, y - h * 0.1, z), 0xffe0b0, { emit: 5 });
}

function furnish(art) {
  gone(1); // (the rug, its fringe and the mat: bake/blend/cloth.py)
  // the desk under the left window: laptop, notebook, lamp, headphones
  const dz = -4.45;
  gone(7);
  R(); R(); // (the laptop's screen: laptop.js)
  for (let k = 0; k < 10; k++) R(); // (the notebook, the pencil and the headphones come last: writing())
  lampBody(-3.82, 0.785, -5.05, 1.24, 0.13, 0.18, 0x6a4a1c);
  block(-4.04, -3.36, 0.72, 0.79, dz - 0.85, dz + 0.85);
  // the lit rings of his two monitors (bake/blend/monitors.py, whose "emblem" lines are these), and the record shelf with the turntable
  gone(9);
  put(mergeGeometries(EMBLEM.map(([at, n]) => { const m = new THREE.Matrix4().compose(new THREE.Vector3(...at), new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...n)), new THREE.Vector3(1, 1, 1)); return new THREE.RingGeometry(0.0033, 0.0051, 40, 1).translate(0, 0, 0.0004).applyMatrix4(m); })), 0xe9eeff, { emit: 0.9, gloss: 0.6 });
  const sx0 = -3.55, sx1 = -1.75, sz = -8.86;
  gone(7);
  for (const y of [0.1, 0.49]) for (let x = sx0 + 0.03; x < sx1 - 0.04; ) { const w = 0.008 + R() * 0.014; R(); if (Math.abs(x - (sx0 + sx1) / 2) > 0.035 && R() > 0.04) { R(); gone(1); } x += w; }
  gone(3 + 1 + 65); // (the changer, the plant)
  block(sx0, sx1, 0.06, 0.88, -9.05, -8.67);
  // his records, framed: three over the shelf, two by the door
  const fr = (k, w, x, y, z, ry) => { const m = new THREE.Matrix4().makeRotationY(ry).setPosition(x, y, z);
    gone(4); // (their frames and mounts)
    put(new THREE.PlaneGeometry(w, w, 5, 5).translate(0, 0, 0.004).applyMatrix4(m), 0xffffff, { ph: PH.art, gloss: 0.1, uv: [(k + 0.003) / 5, 0.004, 0.994 / 5, 0.992], jitter: 0 }); };
  fr(2, 0.52, -3.3, 1.75, -8.99, 0); fr(0, 0.52, -2.65, 1.75, -8.99, 0); fr(1, 0.52, -2.0, 1.75, -8.99, 0);
  fr(3, 0.42, 3.98, 1.72, -7.2, -H); fr(4, 0.42, 3.98, 1.72, -6.5, -H);
  // the kitchen along the right wall
  const kz0 = -5.05, kz1 = -2.62, kc = (kz0 + kz1) / 2, kl = kz1 - kz0;
  for (let k = 0; k < 28; k++) R(); // (the worktop, the cupboards and the mugs: built in Blender, bake/blend/kitchen.py, indoors.js; the dice go on as before)
  R(); R(); R(); R(); R(); R(); // (the sink and its tap)
  R(); R(); R(); R(); // (the kettle)
  block(3.4, 4.05, 0.06, 0.92, kz0, kz1);
  // his corner: a lamp, and the state on the wall, on old paper
  lampBody(-3.7, 0.06, -8.15, 1.52, 0.19, 0.26); solids.push(solid(-3.7, -8.15, 0.14, 0.14));
  mapOnWall();
  // lamps, and the lantern on its chain over the room
  lampBody(3.55, 0.06, -8.5, 1.5, 0.21, 0.28); solids.push(solid(3.55, -8.5, 0.14, 0.14));
  gone(3 + 6); // (its iron and its chain: bake/blend/furniture.py)
  // its glass: a frosted chimney, drawn in a little at both ends, brightest where the wick burns behind it
  const hot = (y) => 0.16 + 0.84 * Math.exp(-(((y - 2.675) / 0.062) ** 2)) + 0.12 * Math.exp(-(((y - 2.6) / 0.05) ** 2));
  put(new THREE.LatheGeometry([[0.05, 2.547], [0.062, 2.549], [0.071, 2.56], [0.076, 2.58], [0.079, 2.61], [0.08, 2.64], [0.08, 2.67], [0.079, 2.7], [0.076, 2.73], [0.07, 2.76], [0.062, 2.79], [0.055, 2.815], [0.052, 2.84], [0.054, 2.848]].map((q) => new THREE.Vector2(...q)), 36).translate(0, 0, -5.3), 0xffb566, { emit: 2.6, jitter: 0, glow: (x, y) => hot(y) });
  R(); R(); R(); R(); /* (its shade and cord: bake/blend/kitchen.py) */ put(new THREE.SphereGeometry(0.045, 12, 10).translate(3.6, 1.98, -3.9), 0xffd9a0, { emit: 4 });
  // the door, open against the wall inside, and the mat
  for (let k = 0; k < 9; k++) R(), R(); // (the leaf and its iron: bake/blend/hearth.py)
  boxes.push([-0.76, 0, -3.8, -0.6, 2.27, -2.6]); solids.push(LEAF_SOLID); // (the leaf where it stands open; touch.js moves it)
  gone(1); // (the mat)
  solids.push(solid(1.675, -2.83, 0.3, 0.22), solid(2.68, -2.8, 0.42, 0.26), solid(-3.9, -2.95, 0.14, 0.34), solid(-3.82, -5.875, 0.22, 0.36), solid(3.55, -5.3, 0.46, 0.2), solid(2.69, -8.55, 0.4, 0.28)); // (the boots on their tray, snowshoes and shovel, what hangs in the corner, the trunk, the crate and the wool, the dog's bed: bake/blend/lived.py)
  // hats on pegs by the door
  R(); R(); // (the rail and its pegs: bake/blend/hearth.py)
}

/** Photo-scanned furniture and small things (Poly Haven, CC0; packed by
 *  bake/room.mjs): what of the pack, size, place, turn (tip: forward, roll: to
 *  the side), and the boxes [x0, x1, y0, y1, z0, z1] it shades with, in its own
 *  frame. made: it stands there out of models/furniture.glb now (bake/blend/furniture.py), but for
 *  the part named; its boxes stay. */
const SCANS = [
  { f: "sofa", made: 1, s: 0.88, at: [3.42, 0.06, -6.75], ry: -H, box: [[-1.32, 1.32, 0.1, 0.46, -0.45, 0.45], [-1.32, 1.32, 0.46, 0.95, -0.45, -0.18]], stop: [-1.2, 1.2, -0.41, 0.41] },
  { f: "table", made: 1, s: 0.74, at: [2.12, 0.075, -6.75], ry: H, box: [[-0.88, 0.88, 0.46, 0.54, -0.31, 0.31]], stop: [-0.67, 0.67, -0.25, 0.25] },
  { f: "armchair", made: 1, s: 0.95, at: [-3.28, 0.06, -7.2], ry: 1.95, box: [[-0.34, 0.34, 0.32, 0.46, -0.32, 0.36], [-0.32, 0.32, 0.46, 0.98, -0.42, -0.26]], stop: [-0.4, 0.4, -0.45, 0.45] },
  { f: "stool", made: 1, s: 1.05, at: [-3.0, 0.06, -4.45], ry: 0.5, box: [[-0.15, 0.15, 0.4, 0.44, -0.15, 0.15]], stop: [-0.18, 0.18, -0.18, 0.18] },
  { f: "stool", made: 1, s: 1, at: [-1.98, 0.06, -7.72], ry: 0, box: [[-0.15, 0.15, 0.33, 0.37, -0.15, 0.15]], stop: [-0.17, 0.17, -0.17, 0.17] }, // (the milking stool by the hearth: bake/blend/made.py)
  { f: "clock", made: 1, s: 0.95, at: [0, 1.565, -8.44], ry: 0 },
  { f: "lantern", made: 1, s: 0.8, at: [-0.92, 0.3, -8.24], ry: 0.4 },
  { f: "cases", made: 1, s: 0.95, at: [-2.35, 0.06, -2.72], ry: Math.PI + 0.08, box: [[-0.8, 0.8, 0, 0.5, -0.1, 0.1]], stop: [-0.8, 0.8, -0.14, 0.14] },
  // what a man leaves lying about
  { f: "teapot", made: 1, s: 1, at: [2.06, 0.482, -6.42], ry: 0.7 },
  { f: "saucer", made: 1, s: 1, at: [2.27, 0.482, -6.86], ry: 0 }, { f: "cup", made: 1, s: 1, at: [2.27, 0.49, -6.86], ry: 2.2 },
  { f: "book", made: 1, s: 1, at: [2.02, 0.482, -7.08], ry: 0.35, roll: H }, { f: "book", made: 1, s: 1, at: [2.03, 0.52, -7.07], ry: 0.62, roll: H },
  { f: "books", made: 1, s: 1, at: [-2.42, 0.878, -8.86], ry: 0 },
  { f: "basket", made: 1, s: 1.15, at: [1.42, 0.06, -8.5], ry: 0.3 },
  { f: "brasspot", made: 1, s: 0.72, at: [0.98, 0.3, -8.28], ry: 0.8 },
  { f: "bowl", s: 1, at: [3.66, 0.926, -4.35], ry: 0.4 }, { f: "apple", s: 0.9, at: [3.63, 0.945, -4.31], ry: 0.4, tip: 0.2 }, { f: "apple", s: 0.86, at: [3.7, 0.945, -4.37], ry: 2.4, tip: -0.3 }, { f: "apple", s: 0.88, at: [3.65, 0.985, -4.38], ry: 4.1, tip: 0.5 },
  { f: "pan", s: 0.95, at: [3.7, 0.926, -3.115], ry: H - 0.05 }, { f: "board", s: 0.9, at: [3.61, 0.926, -3.44], ry: 1.67 },
  { f: "lamp", s: 0.62, at: [3.78, 0.926, -4.82], ry: 0.9 },
  { f: "binocular", made: 1, s: 1, at: [-3.56, 0.786, -3.82], ry: 0.9 },
];
/** Each scan as one mesh per finish, standing where it goes, ready to be lit. */
async function furniture() {
  const { head, shape } = await pack();
  return SCANS.flatMap((d) => {
    const h = head[d.f], M = new THREE.Matrix4().compose(V(...d.at), new THREE.Quaternion().setFromEuler(new THREE.Euler(d.tip ?? 0, d.ry, 0, "YXZ")), V(d.s, d.s, d.s));
    // (laid on its side: it turns about its own long middle and lies on what it lies on)
    if (d.roll) M.multiply(new THREE.Matrix4().makeTranslation(0, h.b[3], 0)).multiply(new THREE.Matrix4().makeRotationZ(d.roll)).multiply(new THREE.Matrix4().makeTranslation(0, -h.b[4] / 2, 0));
    const out = h.parts.filter((q) => !/glass/.test(q.m) && (!d.made || (d.made !== 1 && q.m.includes(d.made)))).map((q) => ({ name: d.f, lift: d.lift, geo: shape(h, q).applyMatrix4(M), m: q.m }));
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

/** Montana hangs on its nail as a sheet of its own (indoors.js, bake/map.py): its draws stay. */
function mapOnWall() { gone(4); gone(1); }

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
  for (int i=0;i<${NL - 1};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d), w = (LC[i]*uLamp[i]).r/((l2+.08)*sqrt(l2)); p += w*max(dot(n,d),0.0); q += w*max(dot(b,d),0.0); }
  vec3 d = normalize(LP[${NL - 1}] + vec3(.07*sin(uTime*5.1) + .04*sin(uTime*11.3), .05*sin(uTime*8.7), 0.) - vW); return clamp(vec2((q+.012)/(p+.012), (max(dot(b,d),0.0)+.15)/(max(dot(n,d),0.0)+.15)), .25, 2.2); }`;
// ---- bounced light: probes every 20 cm through the room, worked out beforehand
// by path tracing (bake/room.py) and looked up per pixel. The baker and this
// lookup (six cosine lobes side by side in one volume) are adapted from
// tokyo-platform, https://github.com/norio/tokyo-platform (MIT, bake/LICENSE).
export const PROBES = { n: [43, 30, 36], at: [-4.2, 0.12, -9.2], pitch: 0.2 };
const GAIN = DAY ? 60 : 22; // (by day the lamps are drawn brighter: the camera stops down for the sun)
const FILL = DAY ? 2.8 : 1.4; // the room against the view: a camera could not hold both, so the room is lifted as a film crew would light it
const glv = (a) => `vec3(${[...a].map((v) => Number(v).toFixed(5)).join(",")})`;
// what shines in from over the lake: by night the moon that stands in the sky there (scene.js PLACE.sky.moon)
const KEY = SUN ?? { dir: [-0.35, 0.36, 1].map((v) => v / Math.hypot(0.35, 0.36, 1)), color: [0.52, 0.72, 1.0], lux: 0.26 * GAIN }; // (beside lamps the moon is a thin thing: stronger, it lay on the boards as purple)
const HAZE = SUN ? 1 : 2.4; // how thick the lit air in the room is drawn
const SUNGL = { dir: glv(KEY.dir), e: glv(KEY.color.map((c) => (c * KEY.lux) / GAIN)), sky: SUN ? glv(DAY_SKY.map((c, i) => (c * [1.5, 1.15, 0.95][i]) / GAIN / 0.36)) : glv([0.0016, 0.0024, 0.0045]) };
const RECTS = [...WINDOWS.front.map((w) => [...w, Math.max(2, Math.round((w[1] - w[0]) / 0.62))]), [DOOR[0], DOOR[1], 0, DOOR[3], 0]];
// whose the bounced light is at a place: a share for each lamp and the moon's (every 40 cm; bake/room.py once for each lamp), asked only while one is out
const SHARE = { n: [22, 15, 18], pitch: 0.4 };
const LIGHT = `${NEON_ROOM}
uniform highp sampler3D tStill, tFire, tShare; uniform float uSteps, uMoonGain, uAllLit;
vec3 fvLobe(highp sampler3D t, vec3 p, vec3 n){
  const vec3 N = ${glv(PROBES.n)}; vec3 q = clamp((p + n*.14 - ${glv(PROBES.at)})/${PROBES.pitch.toFixed(2)}, vec3(0.), N - 1.) + .5; q /= N;
  vec3 w = n*n, f = vec3(n.x>=0.?0.:1., n.y>=0.?2.:3., n.z>=0.?4.:5.);
  return textureLod(t, vec3((f.x+q.x)/6., q.yz), 0.).rgb*w.x + textureLod(t, vec3((f.y+q.x)/6., q.yz), 0.).rgb*w.y + textureLod(t, vec3((f.z+q.x)/6., q.yz), 0.).rgb*w.z; }

vec3 fvStill(vec3 p, vec3 n){ vec3 c = fvLobe(tStill, p, n); if (uAllLit > .5) return c;
  const vec3 N = ${glv(SHARE.n)}; vec3 q = (clamp((p + n*.14 - ${glv(PROBES.at)})/${SHARE.pitch.toFixed(2)}, vec3(0.), N - 1.) + .5)/N; q.x *= .5;
  vec4 a = textureLod(tShare, q, 0.); vec2 b = textureLod(tShare, q + vec3(.5, 0., 0.), 0.).rg; float on = dot(a, vec4(uLamp[0], uLamp[1], uLamp[2], uLamp[3])) + b.r*uLamp[4], all = dot(a, vec4(1.)) + b.r;
  return c*on + mix(vec3(.60, 1.02, 1.55)*dot(c, vec3(.3, .59, .11)), c, on/max(all, 1e-3))*b.g*.7*min(uMoonGain*1.2 + .15, 1.); }

// what a bar of half-width h leaves of a light whose edge has gone s soft: thin bars fade, they do not vanish
float fvBar(float g, float h, float s){ return 1. - min(1., h/s)*(1. - smoothstep(max(0., h - s), h + s, g)); }
// what a straight line out of the room toward d meets: 1 through a pane or the door, 0 at the wall
uniform float uShut;
float fvOut(vec3 p, vec3 d, float s, out vec2 at){
  float t = (-2.35 - p.z)/d.z; at = p.xy + d.xy*t; if (d.z <= .001 || t < 0.) return 0.; float o = 0.;
${RECTS.map(([a, b, y0, y1, nu]) => `  { vec2 c = vec2(${((a + b) / 2).toFixed(3)}, ${((y0 + y1) / 2).toFixed(3)}), h = vec2(${((b - a) / 2 - (nu ? 0.06 : 0)).toFixed(3)}, ${((y1 - y0) / 2 - (nu ? 0.06 : 0)).toFixed(3)}); vec2 e = h - abs(at - c); float k = smoothstep(-s, s, e.x)*smoothstep(-s, s, e.y);
${nu ? `    float g = abs(fract((at.x - ${a.toFixed(3)})/${((b - a) / nu).toFixed(4)} + .5) - .5)*${((b - a) / nu).toFixed(4)}; k *= fvBar(g, .022, s)*fvBar(abs(at.y - ${((y0 + y1) / 2 + (y1 - y0) * 0.16).toFixed(3)}), .022, s);
` : ""}    o = max(o, k${nu ? "" : "*(1. - uShut)"}); }`).join("\n")}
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
// what the laptop's lit screen (laptop.js) throws on the desk before it
vec3 fvScreen(vec3 p, vec3 n){ vec3 q = vec3(-3.7782, .9204, -4.35) - p; float d2 = dot(q, q); if (d2 > 4.) return vec3(0.); q /= sqrt(d2); return vec3(.3,.56,.9)*.024*max(dot(n, q), 0.)*max(-dot(q, vec3(.9394, .3429, 0.)), 0.)/(d2 + .012); }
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
  return textureLod(tRoom, p + r*d - ${glv(EYE_AT)}, soft*clamp(.3 + .35*d, .3, 1.)).rgb/uGain*uRoom; }`;
const VERT = `${WIND_GLSL}
uniform vec2 uRec;
attribute vec3 aCol; attribute vec4 aM; attribute vec2 aUv; attribute vec4 aBake;
varying vec3 vW, vN, vC; varying vec4 vM; varying vec2 vU; varying vec3 vB; varying float vS;
void main(){ vS = aBake.w; vec4 w = modelMatrix * vec4(position, 1.0);
  // the curtains stir with the wind through the open door
  if (floor(aM.x + .01) == 6. && position.y > .5) { float g = fvGust(vec2(position.x, -2.)), low = (1. - smoothstep(1., 2.35, position.y)); vec3 k = abs(position.x) > 3.4 ? vec3(-sign(position.x), 0., .25) : vec3(.25, 0., 1.); w.xyz += k*low*(.012 + .13*g)*(.45 + .55*sin(uWTime*1.6 + position.x*2.1 + position.z*3.3 + position.y*1.4))*(position.z > -8. || abs(position.x) > 3.4 ? 1. : .6); }
  vN = normal; vU = aUv;
  // the record: how far it has turned (deck.js)
  if (floor(aM.x + .01) == 7.) { vU = vec2(uRec.x, uRec.y); }
  vW = w.xyz; vC = aCol; vM = aM; vB = vec3(aBake.x*aBake.x, aBake.y*aBake.y, aBake.z)*vec3(1.6,1.6,1.0); gl_Position = projectionMatrix * viewMatrix * w; }`;
const lampGLSL = [...LAMPS.map((L) => ({ ...L })), { ...(LAMPLIGHT ? FLAME : HEARTH), c: [1, 0.5, 0.18] }];
const CLOTH = { value: null };
/** One weave of the cloth's scans laid over a surface: u its place in threads' own measure, s and t the ways they run. */
const YARN = `float fvYarn(int k, vec2 u, vec3 s, vec3 t, float sl, inout vec3 n){
  vec2 dx = dFdx(u), dy = dFdy(u), e = textureGrad(tCl, vec3(u, k), dx, dy).ra - .502, l = textureGrad(tCl, vec3(u, 2.), dx, dy).ra / max(textureLod(tCl, vec3(.5, .5, 2.), 12.0).ra, vec2(.02));
  n = normalize(n + 2.*sl*(s*e.x + t*e.y)); return k == 0 ? l.x : l.y; }`;
const CANDLELIT = `uniform float uOut[4]; const vec3 CN[3] = vec3[3](${CANDLES.map((c) => `vec3(${c.x.toFixed(3)}, ${(c.y + 0.022).toFixed(3)}, ${c.z.toFixed(3)})`)});`;
const FRAG = `uniform sampler2D tRock, tArt; uniform float uTime, uGain, uSong[2]; uniform bool uMapped;
${MIRROR}
varying vec3 vW, vN, vC; varying vec4 vM; varying vec2 vU; varying vec3 vB; varying float vS;
${CANDLELIT}
uniform float uLamp[${NL}], uPorch;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
${RELIEF}
${SIGHT}
${LIGHT}
${NEAR_GLSL}
const vec2 SPOT = vec2(${TURN.at.map((v) => v.toFixed(4))});
${DISC_GLSL}
void main(){
  vec3 n = normalize(vN), v = normalize(cameraPosition - vW), alb = vC; if (dot(n,v) < 0.0 && uMapped) n = -n;
  float id = floor(vM.x + .01); float gloss = vM.y;
  vec3 nb = vec3(0.); float lum = 1.0;
  if (uMapped) alb = texture2D(tArt, vU).rgb * vC;
  else if (id == 5.0) alb = texture2D(tArt, vU).rgb;
  // a record: its label the song's own cover, cut round, pressed into the vinyl; its grooves and what lies on them (deck.js)
  vec3 di = vec3(0.); if (id == 7.0) { vec2 d = vW.xz - SPOT; float r = length(d), a = atan(d.y, d.x) - vU.y, px = max(fwidth(d.x), fwidth(d.y)), sg = mix(uSong[0], uSong[1], step(.5, vU.x));
    if (n.y > .5 && r < .0502) { vec2 q = vec2(cos(a), sin(a))*r/.0502*.47; q = vec2(.5 + q.x, .5 - q.y); vec2 gx = dFdx(d)*vec2(9.4/5., 9.4), gy = dFdy(d)*vec2(9.4/5., 9.4), at = vec2((.003 + q.x*.994)/5., .004 + q.y*.992); alb = mix(textureGrad(tArt, at + vec2(uSong[0]/5., 0.), gx, gy).rgb, textureGrad(tArt, at + vec2(uSong[1]/5., 0.), gx, gy).rgb, vU.x)*.86; gloss = .32; alb *= 1. - .45*smoothstep(.0012, .0, abs(r - .0166)) - .55*smoothstep(.0484, .0502, r) - .25*smoothstep(.0090, .0036, r); alb = mix(alb, vec3(.2,.18,.15), .10 + .10*step(.985, fract(sin(dot(floor(vec2(cos(a), sin(a))*r*1400.), vec2(12.9898,78.233)))*43758.5453))); }
    else if (n.y > .5) { di = fvDisc(r, a, sg, px); alb = mix(vec3(.0095,.009,.009)*(1. + .5*di.y*di.x), vec3(.20,.175,.14), di.z*.8 + .012); gloss = mix(.86, .66, di.x)*(1. - .6*di.z); } else alb = vec3(.012); }
  // the notebook: ruled, a red margin, the left leaf and half the right gone over in pencil
  if (id == 11.0) { float leaf = step(1., vU.x), px = max(fwidth(vU.y)*24., .02); vec2 p = vec2(fract(vU.x), vU.y); float row = floor(p.y*24.), ry = fract(p.y*24.), h = fract(sin(row*31.7 + leaf*9.1)*437.5);
    alb *= mix(vec3(1.), vec3(.55,.66,.8), .75*(1. - smoothstep(.05, .05 + px, abs(ry - .12)))*step(p.y, .9)*min(1., .12/px)); alb *= mix(vec3(1.), vec3(.85,.42,.38), 1. - smoothstep(.004, .004 + fwidth(p.x), abs(p.x - .15)));
    float word = step(.22, fract(sin(floor(p.x*(8. + 5.*h) + h*7.)*12.9 + row*3.3)*43.7)), end = .55 + .38*h, wrote = step(.18, p.x)*step(p.x, end)*word*step(leaf < .5 ? .1 : .52, p.y)*step(p.y, .9)*step(.16, h);
    float hand = .36 + .2*sin(p.x*190. + 5.*sin(p.x*37. + row))*(.55 + .45*sin(p.x*71. + row*2.)) + .06*sin(p.x*23.); alb = mix(alb, vec3(.09), wrote*(.72 - .25*h)*(1. - smoothstep(.055, .055 + px*1.5, abs(ry - hand)))*min(1., .16/px)*smoothstep(1.6, .5, px));
    alb *= .9 + .14*texture2D(tRock, vW.xz*1.3).g; }
  // a lampshade: linen over wire, the bulb behind it, a bound edge top and bottom
  // a linen shade: slubbed threads both ways, eight wires standing dark against the light, the seam lapped and sewn at one of them,
  // the cloth sagged and browned between them over the bulb, a tide mark where it once got wet, flies and dust along its foot
  float lit = 1.; if (id == 9.0) { float near = 1. - smoothstep(.0006, .0035, fwidth(vW.y)), t = max(dot(n, v), 0.), h = vU.y - .42, turn = vU.x*8. + vW.x*.7, w = abs(fract(turn) - .5), sl = texture2D(tRock, vU*vec2(2.1, .35)).g, sl2 = texture2D(tRock, vU.yx*vec2(1.7, .3) + .37).g, blot = texture2D(tRock, vU*vec2(.55, .4) + .13).g;
    lit = (.40 + 1.00*exp(-h*h*9.)*pow(t, 1.5) + .34*exp(-h*h*34.)*pow(t, 6.))*(1. + near*(.13*sin(vU.y*430. + 5.*sl)*(.4 + sl) + .11*sin(vU.x*1500. + 5.*sl2)*(.4 + sl2)))*(.80 + .40*sl)*(.84 + .32*sl2);
    lit *= 1. - .30*smoothstep(.470, .492, w) + .05*smoothstep(.30, .47, w); // (the wires' shadow, a paler strip beside each)
    float seam = abs(fract(vU.x + .1) - .5); lit *= 1. - .34*(1. - smoothstep(.007, .009, seam)); lit *= 1. + near*.5*(1. - smoothstep(.0006, .0014, abs(seam - .0062)))*step(.0, sin(vU.y*230.));
    lit *= mix(.42, 1., smoothstep(.030, .044, vU.y)*(1. - smoothstep(.945, .960, vU.y)));
    float tide = .22 + .10*blot + .05*sin(vU.x*9. + 1.), wet = smoothstep(.25, .32, vU.x)*(1. - smoothstep(.58, .66, vU.x)); vec3 old = mix(vec3(1.), vec3(1., .80, .54), .30 + .55*exp(-h*h*14.)*smoothstep(.35, .7, blot));
    old *= 1. - wet*(.22*(1. - smoothstep(.0, .016, abs(vU.y - tide))) + .06*step(vU.y, tide)); old *= 1. - .38*(1. - smoothstep(.0, .16, vU.y))*smoothstep(.42, .62, blot); alb *= .8*old; }
  // what years of living leave: dust on what is high and flat, dirt where the
  // room closes in, and the boards worn pale and smooth where he walks
  { float shut = 1. - vB.z, speck = fract(sin(dot(floor(vW.xz*90.), vec2(12.9898,78.233)))*43758.5453);
    if (!uMapped && id != 5.0) { alb *= 1. - .5*smoothstep(.25, .8, shut); if (n.y > .75 && vW.y > 1.9) alb = mix(alb, vec3(.2,.17,.135), .3 + .12*speck); }
    // soot: the firebox black, a tongue of it up the stones over the opening
    if (abs(vW.x) < .6 && vW.y > .3 && vW.y < 1.16 && vW.z < -8.58) alb *= vec3(.1,.085,.075)*(.6 + .8*(1. - smoothstep(.3, 1.1, vW.y)));
  }
  vec3 n0 = n; float air = vB.z*fvShut(vW, normalize(vN));
  if (dot(nb, nb) > .5) n = nb;
  float fl = .82 + .1*sin(uTime*7.3) + .07*sin(uTime*12.9+1.7) + .05*sin(uTime*23.1), fs = .84 + .085*sin(uTime*7.3 - .9) + .04*sin(uTime*12.9 + .5) + .05*sin(uTime*1.9);
  vec3 red = mix(vec3(1.12,.86,.7), vec3(.97,1.03,1.08), smoothstep(.68, 1., fs));
  vec3 warm = vec3(1.,.765,.63), fire = vec3(1.,.56,.27)*fl*red;
  ${LAMPLIGHT ? "vec2 dl = fvDirect(vW, n0, n);" : "vec2 rl = relief(n0, n), dl = vB.xy*rl;"}
  vec3 E = (warm*dl.x + fire*dl.y)*mix(.5, 1.0, air);
  E += (fvStill(vW, n) + uLamp[${NL - 1}]*fvLobe(tFire, vW, n)*fs*red)*${DAY ? "5.4" : LAMPLIGHT ? "5.0" : "7.0"}*mix(.14, 1.0, air); { float c = max(dot(n, SD), 0.); if (c > 0.) E += SE*${DAY ? "1." : "(vW.z < -2.46 ? .3 : 1. - smoothstep(1.35, 1.62, vW.y))"}*c*fvSun(vW + n0*.02, ${DAY ? ".006" : ".03"} + max(-2.35 - vW.z, 0.)*${DAY ? ".003" : ".02"})*smoothstep(.25, .75, vS); }
  // the lamp over the porch, on the outer side of the door and the window bars
  if (vW.z > -2.46) { vec3 to = vec3(0., 2.2, -1.88) - vW; float d2 = dot(to, to); E += uPorch*vec3(1.,.72,.46)*.62*max(dot(n, to)/sqrt(d2), 0.)/(d2 + .15) + mix(vec3(.018,.021,.026), vec3(.062,.056,.05), uPorch); }
  E += fvNeon(vW, n)*air*step(vW.z, -2.44);
  // the candles on the mantel, on what is near them; and their own wax, which the flame shines down into
  if (vW.z < -7.6 && vW.y > 1.4) for (int i = 0; i < 3; i++) { vec3 to = CN[i] - vW; float d2 = dot(to, to), own = step(dot(to.xz, to.xz), .0012)*step(0., to.y); E += (1. - uOut[i])*vec3(1.,.55,.24)*(.9 + .1*sin(uTime*(8.3 + float(i)) + float(i)*2.))*mix(.011*max(dot(n, to)/sqrt(d2), 0.)/(d2 + .006), 1.9*exp(-max(to.y, 0.)*26.), own); }
  vec3 s = vec3(0.0); float pw = mix(12.0, 260.0, gloss), kg = gloss * clamp(lum, .5, 1.5);
  if (gloss > .01) { vec3 r = reflect(-v, ${FINE ? "n" : "normalize(mix(n, n0, .5))"}); float fr = .04 + .96*pow(1.0 - max(dot(n,v),0.0), 5.0);
    for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d); float sp = pow(max(dot(r, d/sqrt(l2)),0.0), pw)*(pw+2.0)/8.0; s += (i==${NL - 1}?fl:1.0)*(LC[i]*uLamp[i])*sp*fr/(l2+.3)${LAMPLIGHT ? "*fvSv[i]" : ""}; }
    s += fvNeonShine(vW, r, 1. - gloss)*fr*step(vW.z, -2.44); s *= kg*2.0; vec3 e = fvStill(vW + r*.6, r) + uLamp[${NL - 1}]*fvLobe(tFire, vW + r*.6, r)*fl; if (uRoom > .5) e = mix(e, fvRoom(vW, normalize(mix(r, reflect(-v, n0), .6)), 6.4*(1. - gloss)), smoothstep(.12, .35, gloss));
    vec2 a; float w0 = fvOut(vW, r, mix(.35, .03, gloss), a); e = mix(e, fvSkyAt(r), w0); s += min(fr,.6)*e*(id == 7.0 ? 1.1 : 2.0)*air*smoothstep(.0, .35, gloss)*clamp(lum, .6, 1.3); }
  // a record's grooves: they run round and round, so every lamp draws a bright wedge across the disc, broken up by the quieter bands between the songs
  if (id == 7.0 && n0.y > .9) { vec2 q = vW.xz - SPOT; float rr = length(q); if (rr > .0528 && rr < .1466) { vec3 T = vec3(-q.y, 0., q.x)/rr; float wob = .010*sin(atan(q.y, q.x) - vU.y + mix(uSong[0], uSong[1], step(.5, vU.x))*2.1), k = di.x*di.y*(1. - .7*di.z); // (no record lies quite flat: its shine sways as it turns)
    vec3 g = vec3(0.); for (int i=0;i<${NL};i++){ vec3 d = LP[i] - vW; float l2 = dot(d, d); vec3 h = normalize(d/sqrt(l2) + v); float th = dot(T, h) + wob; g += (i==${NL - 1}?fl:1.0)*(LC[i]*uLamp[i])*(pow(max(1. - th*th, 0.), 420.) + .07*pow(max(1. - th*th, 0.), 60.))*pow(max(h.y, 0.), 1.5)*max(d.y, 0.)/sqrt(l2)/(l2+.3)${LAMPLIGHT ? "*mix(.35, 1., fvSv[i])" : ""}; } s += g*k*.46*air; } }
  // the fire's own shape in whatever is polished, drawn out by the boards
  if (gloss > .15) { vec3 r = reflect(-v, n0); if (r.z < -.02) { float t = (-8.62 - vW.z)/r.z; vec3 h = vW + r*t; float sf = .06 + .3*(1. - gloss)*min(t, 2.5);
    float k = (1. - smoothstep(.42 - .6*sf, .42 + sf, abs(h.x)))*smoothstep(.3 - sf, .42 + sf, h.y)*(1. - smoothstep(.62 - sf, .98 + 2.5*sf, h.y)); if (t > 0.) s += uLamp[${NL - 1}]*vec3(1.,.36,.08)*k*fl*(.05 + .95*pow(1. - max(dot(n0,v),0.), 5.))*gloss*clamp(lum, .4, 1.5)*air*2.4*smoothstep(0., .03, vB.y); } }
  if (vM.z > .9 && vM.z < 1.1 && vW.y < 2.56) { float d = length(vW.xz - vec2(0., -5.3)); lit = .5 + 1.5*exp(-d*d*190.) - .35*smoothstep(.12, .138, d); } // (frosted: the lamp behind it a soft round)
  float lamp = 1.; if (vM.z > .01) for (int i = 0; i < ${NL - 1}; i++) if (distance(LP[i], vW) < .4) lamp = uLamp[i]; // (which lamp's own glow this is)
  if (vM.z > .3) alb *= mix(.30, 1., lamp); // (its glass with no light behind it is dull)
  vec3 c = alb*E*.36 + s*.5 + lamp*vC*vM.z*.28*lit*(id == 9. ? vec3(1., .93 + .07*min(lit, 1.), .82 + .18*min(lit, 1.)) : vec3(1.));
  c += fvBeam(vW) + fvScreen(vW, n)*alb;
  gl_FragColor = vec4(c.r + c.g + c.b < 1e6 ? max(c, 0.)*uGain : vec3(0.), 1.0); // (one point that is no number would spread through the whole mirror image)
  #include <colorspace_fragment>
}`;

// the scans: their own colour, relief and roughness, in the same baked light
const SVERT = `${WIND_GLSL}
attribute vec4 aBake; varying vec3 vW, vN; varying vec2 vU; varying vec3 vB; varying float vS;
#ifdef FV_TONE
attribute vec4 color; varying vec4 vT;
#endif
#ifdef FV_GRAIN
attribute vec3 aGr; varying vec3 vGr;
#endif
#ifdef FV_PART
attribute vec3 aPart; uniform mat4 uMove[FV_PART]; varying vec2 vPart; // (the record player: which part it moves with, how much of a metal it is, how much it glows, deck.js)
#endif
void main(){ vS = aBake.w; vW = position; vN = normal; vU = uv;
#ifdef FV_PART
  { mat4 m = uMove[int(aPart.x + .5)]; vW = (m*vec4(position, 1.)).xyz; vN = mat3(m)*normal; vPart = aPart.yz; }
#endif
#ifdef FV_SWUNG
  vW = (modelMatrix*vec4(position, 1.)).xyz; vN = mat3(modelMatrix)*normal; // (the front door's leaf, touch.js)
#endif
#ifdef FV_GRAIN
  vGr = aGr;
#endif
#ifdef FV_TONE
  vT = color;
#endif
#ifdef FV_HUNG
  // the curtains stir with the wind through the open door
  { float g = fvGust(vec2(position.x, -2.)), low = 1. - smoothstep(1., 2.35, position.y); vec3 k = abs(position.x) > 3.4 ? vec3(-sign(position.x), 0., .25) : vec3(.25, 0., 1.); vW += k*low*(.012 + .13*g)*(.45 + .55*sin(uWTime*1.6 + position.x*2.1 + position.z*3.3 + position.y*1.4))*(position.z > -8. || abs(position.x) > 3.4 ? 1. : .6); }
#endif
  vB = vec3(aBake.x*aBake.x, aBake.y*aBake.y, aBake.z)*vec3(1.6,1.6,1.0); gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }`;
const SFRAG = `uniform sampler2D tMap, tNor, tMet; uniform float uTime, uGain; uniform vec2 uLift; ${MIRROR}
varying vec3 vW, vN; varying vec2 vU; varying vec3 vB; varying float vS;
#ifdef FV_PART
varying vec2 vPart;
#endif
#ifdef FV_TONE
varying vec4 vT; // (what a shape carries at its corners: shade, soot, its own tone, bake/blend/hearth.py; the shell's, room.py, how dull it is as well)
#endif
uniform float uLamp[${NL}], uPorch;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
${CANDLELIT}
${RELIEF}
${SIGHT}
${LIGHT}
${NEAR_GLSL}
#ifdef FV_YARN
uniform highp sampler2DArray tCl;
${YARN}
#endif
#ifdef FV_GRAIN
${GRAIN_GLSL}
#endif
#if defined(FV_SOOT) || defined(FV_HEARTH) || defined(FV_FLOOR)
float fvStH(vec3 p){ p = fract(p*.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y)*p.z); }
float fvStO(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3. - 2.*f); vec2 e = vec2(0., 1.); return mix(mix(mix(fvStH(i), fvStH(i + e.yxx), f.x), mix(fvStH(i + e.xyx), fvStH(i + e.yyx), f.x), f.y), mix(mix(fvStH(i + e.xxy), fvStH(i + e.yxy), f.x), mix(fvStH(i + e.xyy), fvStH(i + e.yyy), f.x), f.y), f.z); }
float fvSt(vec3 p){ return .55*fvStO(p) + .3*fvStO(p*2.1 + 3.) + .15*fvStO(p*4.3 + 7.); }
#endif
void main(){
  vec3 n0 = vN/max(length(vN), 1e-5), v = normalize(cameraPosition - vW), alb; vec4 cl = texture2D(tMap, vU); alb = pow(cl.rgb, vec3(uLift.x))*uLift.y; if (!gl_FrontFacing) n0 = -n0; float air = vB.z*fvShut(vW, n0);
#ifdef FV_TONE
#if FV_TONE == 4
  alb *= vT.rgb*1.6; cl.a *= vT.a*1.6;
#else
  alb *= vT.rgb*vT.rgb*1.6;
#endif
#endif
#if defined(FV_SOOT) || defined(FV_HEARTH)
  float matt = 1.; // (soot throws nothing back)
#endif
#ifdef FV_SOOT
  // the firebox: velvet black where the smoke goes up, brown at the sides,
  // burnt off again to pale brick close round the coals, tar run down out of the
  // flue, ash drifted into its corners
  { vec3 q = vW - vec3(0., .36, -8.88); float n1 = fvSt(q*9.), n2 = fvSt(q*31. + 5.), n3 = fvSt(q*vec3(46., 5., 46.) + 9.), up = max(q.y, 0.), side = abs(q.x)/(.34 + .5*up);
    float plume = (1. - smoothstep(.5, 1.5, side + .8*(n1 - .5)))*smoothstep(-.02, .14, q.y + .12*(n1 - .5)), front = smoothstep(.16, .40, q.z + .12*(n2 - .5));
    float bare = (1. - smoothstep(.13, .30, length(q*vec3(.72, 1.25, .9)) + .20*(n1 - .5) + .10*(n2 - .5)))*step(-.1, q.y), soot = clamp(.74 + .4*plume - .22*front - .72*bare - .22*smoothstep(.58, .75, n2), 0., 1.);
    alb = mix(vec3(dot(alb, vec3(.3, .55, .15))), alb, .55); alb *= mix(vec3(1.), vec3(.085, .076, .072)*(.6 + .9*n2), soot); alb *= mix(1., .45, smoothstep(.56, .70, n3)*smoothstep(.25, .75, q.y + .2*n1)); alb = mix(alb, alb*vec3(1.35, 1.2, 1.08), bare); cl.a = mix(cl.a, 1., soot*(.75 + .25*n1));
    float ash = smoothstep(.62, .9, n0.y)*smoothstep(.30, .62, n1 + .35*n2); alb = mix(alb, vec3(.21, .195, .18)*(.55 + .8*n2), ash*.8); cl.a = mix(cl.a, 1., ash); matt = 1. - .9*max(soot, ash); }
#endif
#ifdef FV_HEARTH
  // smoke that came out into the room up the stones over the opening; on the
  // slabs before it ash, trodden about, and where sparks went out
  if (abs(vW.x) < 1.3 && vW.y > .2 && vW.z > -8.72) { float n1 = fvSt(vW*7.), n2 = fvSt(vW*34. + 5.);
    if (vW.y > 1.0) { float up = vW.y - 1.1, w = abs(vW.x)/(.60 - .16*min(up, 1.6)), s = (1. - smoothstep(.55, 1.35, w + .7*(n1 - .5)))*(1. - smoothstep(.1, 1.35, up + .7*(n1 - .5)))*(.62 + .6*fvSt(vW*vec3(21., 3.2, 21.))); s = clamp(s*.92 + .3*(1. - smoothstep(0., .16, up))*step(abs(vW.x), .7), 0., .93); alb *= mix(vec3(1.), vec3(.13, .115, .105)*(.7 + .6*n2), s); cl.a = mix(cl.a, 1., s); matt = 1. - .8*s; }
    else if (n0.y > .45 && vW.y < .36) { float d = length(vec2(vW.x*.62, vW.z + 8.62)), a = smoothstep(.62, .05, d + .55*(n1 - .5)), g = smoothstep(.40, .66, n2 + .30*a - .1); alb *= mix(1., .42, a*(.55 + .6*n1)); alb = mix(alb, vec3(.20, .185, .17)*(.6 + .7*n2), a*g*.62); cl.a = mix(cl.a, 1., a*.8);
      vec2 c = vW.xz*13., k = floor(c); vec3 h = fract(sin(vec3(dot(k, vec2(12.9, 78.2)), dot(k, vec2(39.3, 11.1)), dot(k, vec2(73.1, 52.2))))*43758.5); float r = length(fract(c) - .25 - .5*h.xy); alb *= mix(1., .16, step(.62, h.z)*(1. - smoothstep(.05, .10 + .12*h.x, r + .12*(n2 - .5)))*smoothstep(1.3, .2, d)); matt = 1. - .6*a; } }
#endif
#ifdef FV_FLOOR
  // boards oiled every spring: dull and pale where he walks and sits, still
  // satin where nobody goes, dark with old dirt along the walls
  { vec2 q = vW.xz; float n1 = fvSt(vec3(q.x, 0., q.y)*1.6 + 4.), n2 = fvSt(vec3(q.x, 0., q.y)*8.), n3 = fvSt(vec3(q.x*34., 0., q.y*3.) + 7.);
    float way = abs(q.x + .12*sin(q.y*1.4)), sit = min(length(q - vec2(-3.05, -4.5)), length(q - vec2(2.95, -3.75))), trod = clamp(max(smoothstep(1.05, .2, way + .8*(n1 - .5)), smoothstep(.95, .25, sit + .6*(n1 - .5)))*(.75 + .5*(n2 - .5)), 0., 1.);
    float wall = smoothstep(.55, .0, min(4. - abs(q.x), min(q.y + 9.1, -2.42 - q.y)) + .3*(n2 - .5));
    alb *= mix(1., .62, wall*(.4 + .8*n2)); alb = mix(alb, alb*vec3(1.14, 1.1, 1.05), trod*.7); alb *= 1. - .22*(1. - trod)*smoothstep(.35, .75, n1);
    cl.a = clamp(mix(.36 + .16*n2 + .14*(n3 - .5), .82, trod) + .3*wall, .26, .95); }
#endif
#ifdef FV_CUT
  if (cl.a < .35) discard;
#endif
  vec3 px = dFdx(vW), py = dFdy(vW); vec2 ux = dFdx(vU), uy = dFdy(vU); vec3 a = cross(py, n0), b = cross(n0, px), T = a*ux.x + b*uy.x, B = a*ux.y + b*uy.y;
  float k = inversesqrt(max(max(dot(T,T), dot(B,B)), 1e-20)); vec2 t = texture2D(tNor, vU).ra*2.0 - 1.0; vec3 n = normalize(T*k*t.x - B*k*t.y + n0*sqrt(max(1. - dot(t, t), .02))); // (the pictures' down is v's up)
#ifdef FV_YARN
  alb *= mix(1., fvYarn(FV_YARN, vU*FV_WIDE, normalize(T), normalize(B), .7, n), .75); alb *= 1. + .45*pow(1. - max(dot(n, v), 0.), 3.); // (its threads, finer than the sheet; the nap catches light at a slant)
#endif
#ifdef FV_CUT
  float ro = .85;
#else
  float ro = clamp(cl.a, .12, 1.0);
#endif
#ifdef FV_GRAIN
  fvGrain(vW, alb, ro, n);
#endif
#ifdef FV_METAL
  float me = texture2D(tMet, vU).r;
#elif defined(FV_PART)
  float me = .92*vPart.x;
#elif defined(FV_BARE)
  float me = .92;
#else
  float me = 0.;
#endif
  float fl = .82 + .1*sin(uTime*7.3) + .07*sin(uTime*12.9+1.7) + .05*sin(uTime*23.1), fs = .84 + .085*sin(uTime*7.3 - .9) + .04*sin(uTime*12.9 + .5) + .05*sin(uTime*1.9);
  vec3 red = mix(vec3(1.12,.86,.7), vec3(.97,1.03,1.08), smoothstep(.68, 1., fs));
  ${LAMPLIGHT ? "vec2 dl = fvDirect(vW, n0, n);" : "vec2 rl = relief(n0, n), dl = vB.xy*rl;"}
  // the frames' outer side has stood in the weather as long as the logs round it
  if (vW.z > -2.42 && vW.y < 3. && n0.z > -.3) alb = mix(alb, vec3(dot(alb, vec3(.3, .59, .11)))*vec3(.94, .97, 1.02), .8)*.7;
  vec3 E = vec3(1.,.765,.63)*dl.x + vec3(1.,.56,.27)*fl*red*dl.y; E *= mix(.5, 1.0, air);
  E += (fvStill(vW, n) + uLamp[${NL - 1}]*fvLobe(tFire, vW, n)*fs*red)*${DAY ? "5.4" : LAMPLIGHT ? "5.0" : "7.0"}*mix(.14, 1.0, air); { float c = max(dot(n, SD), 0.); if (c > 0.) E += SE*${DAY ? "1." : "(vW.z < -2.46 ? .3 : 1. - smoothstep(1.35, 1.62, vW.y))"}*c*fvSun(vW + n0*.02, ${DAY ? ".006" : ".03"} + max(-2.35 - vW.z, 0.)*${DAY ? ".003" : ".02"})*smoothstep(.25, .75, vS); }
#ifdef FV_CANDLE
  if (vW.z < -7.6 && vW.y > 1.4) for (int i = 0; i < 3; i++) { vec3 to = CN[i] - vW; float d2 = dot(to, to), own = step(dot(to.xz, to.xz), .0014)*step(0., to.y)*FV_CANDLE; E += (1. - uOut[i])*vec3(1.,.55,.24)*(.9 + .1*sin(uTime*(8.3 + float(i)) + float(i)*2.))*mix(.011*max(dot(n, to)/sqrt(d2), 0.)/(d2 + .006)*air, 1.9*exp(-max(to.y, 0.)*26.), own); }
#endif
  E += fvNeon(vW, n)*air*step(vW.z, -2.44);
  E += vec3(.075,.085,.105)*smoothstep(-2.36, -2.24, vW.z)*(.7 + .3*n.z)*air; // (outside the front windows the night sky reaches in, where the porch lamp does not)
  vec3 inl = vec3(vW.x, vW.y - 2.67, vW.z + 5.3); float own = step(dot(inl.xz, inl.xz), .045)*step(abs(inl.y - .06), .36); if (own > .5) { float d2 = dot(inl, inl); E += uLamp[0]*vec3(1.,.70,.42)*.34*max(-dot(n, inl)/sqrt(d2), 0.)/(d2 + .02); } // (the lantern's own iron, lit from inside)
  vec3 F0 = mix(vec3(.04), alb, me), s = vec3(0.0), r = reflect(-v, n); float pw = 2.0/(ro*ro*ro*ro) - 1.0; pw = clamp(pw, 2.0, 700.0); vec3 fr = F0 + (1.0-F0)*pow(1.0 - max(dot(n,v),0.0), 5.0)*(1.0-ro*.7);
  float open = clamp((vB.x + vB.y)*4.0, .15, 1.0);
  for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d); s += (i==${NL - 1}?fl:1.0)*(LC[i]*uLamp[i])*pow(max(dot(r, d/sqrt(l2)),0.0), pw*.25)*(pw*.25+2.0)/8.0/(l2+.3)${LAMPLIGHT ? "*fvSv[i]" : ""}; }
  s += fvNeonShine(vW, r, ro)*step(vW.z, -2.44); s = s*fr${LAMPLIGHT ? "" : "*open"}; { vec3 e = fvStill(vW + r*.4, r) + uLamp[${NL - 1}]*fvLobe(tFire, vW + r*.4, r)*fl; if (uRoom > .5) e = mix(e, fvRoom(vW, r, 7.*ro), smoothstep(.75, .4, ro)); vec2 a; e = mix(e, fvSkyAt(r), fvOut(vW, r, ro*.6, a)*vS); s += fr*e*1.6*air*(1.0-ro*.6); }
#if defined(FV_SOOT) || defined(FV_HEARTH)
  s *= matt;
#endif
  s *= mix(vec3(1.), vec3(.62,.44,.28), own);
  vec3 c = alb*(1.0-me)*E*.36*1.25 + s*.6; c += fvBeam(vW) + fvScreen(vW, n)*alb*(1. - me);
#ifdef FV_PART
  c += alb*vPart.y*.20;
#endif
  gl_FragColor = vec4(c.r + c.g + c.b < 1e6 ? max(c, 0.)*uGain : vec3(0.), 1.0); // (one point that is no number would spread through the whole mirror image)
  #include <colorspace_fragment>
}`;

const GLASS = `uniform float uTime, uGain; ${MIRROR}
varying vec3 vW, vN; varying vec2 vQ; varying vec4 vP; varying vec2 vF;
float pn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec4 h = fract(sin(vec4(dot(i,vec2(12.9,78.2)), dot(i+vec2(1.,0.),vec2(12.9,78.2)), dot(i+vec2(0.,1.),vec2(12.9,78.2)), dot(i+1.,vec2(12.9,78.2))))*4375.5); return mix(mix(h.x,h.y,f.x), mix(h.z,h.w,f.x), f.y); }
uniform float uLamp[${NL}], uPorch;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
void main(){
  vec3 v = normalize(cameraPosition - vW), n = normalize(vN); bool inside = dot(n, v) > 0.0; if (!inside) n = -n; // vN looks into the room
  // old panes: never quite flat, each hung a hair differently
  float pw = vF.x/vP.z, hz = vF.y*.66; vec2 pane = vec2(floor(vP.x/pw), step(hz, vP.y)), at = vec2(vP.x - pane.x*pw, pane.y > .5 ? vP.y - hz : vP.y), size = vec2(pw, pane.y > .5 ? vF.y - hz : hz);
  // (what is left of each pane inside its frame and bars)
  vec2 a0 = vec2(pane.x < .5 ? .071 : (vP.z*.5 == pane.x ? .031 : .014), pane.y > .5 ? .014 : .108), a1 = size - vec2(pane.x > vP.z - 1.5 ? .071 : (vP.z*.5 == pane.x + 1. ? .031 : .014), pane.y > .5 ? .097 : .014), lo = max(at - a0, 0.), hi = max(a1 - at, 0.);
  vec2 sd = pane*vec2(3.7,9.1) + vP.w*17.; float edge = min(min(lo.x, hi.x), min(lo.y, hi.y));
  // drawn glass: long ripples across the draw, a slow belly, more of both by the edges
  vec2 g = vec2(at.x*9. + .5*pn(at*4. + sd), at.y*2.2) + sd; const float E = .02; float w0 = pn(g) + .3*pn(g*3.1);
  vec2 rip = vec2(pn(g + vec2(E*9.,0.)) + .3*pn((g + vec2(E*9.,0.))*3.1) - w0, pn(g + vec2(0.,E*2.2)) + .3*pn((g + vec2(0.,E*2.2))*3.1) - w0);
  vec3 wob = vec3(rip*(.075 + .12*exp(-edge*28.))*(inside ? .1 : 1.) + vec2(sin(pane.x*7.1+pane.y*3.3+sd.x), sin(pane.y*5.7+pane.x+sd.x))*.008, 0.0);
  n = normalize(n + (abs(n.z) > .5 ? wob.xyz : wob.zyx));
  float fr = .08 + .92*pow(1.0 - max(dot(n, v), 0.0), 5.0); vec3 r = reflect(-v, n), c;
  if (inside) { c = uRoom > .5 ? fvRoom(vW, r, .4) : vec3(.012,.009,.007)*(.8+.5*r.y); // the room, on dark glass
    { vec3 d = LP[${NL - 1}]-vW; float l = length(d); vec3 q = r*l - d; q.y = q.y*.6 + .06; c += uLamp[${NL - 1}]*vec3(1.,.42,.1)*.7*exp(-dot(q,q)*34.)*(.85 + .15*sin(uTime*9.)); } c *= uGain; }
  else { // the night: sky over a black treeline, the moon, the campfire
    float sky = smoothstep(.12, .34, r.y + .05*sin(r.x*31.)*sin(r.x*13.+1.)); c = mix(vec3(.0006,.0008,.0012), vec3(.012,.018,.032)*(1.3-r.y*.6), sky);
    vec3 m = normalize(vec3(-.35,.36,1.)); c += vec3(.8,.9,1.)*(.8*smoothstep(.99985,.99995,dot(r,m)) + .03*pow(max(dot(r,m),0.),180.));
    vec3 f = vec3(4.,.45,20.)-vW; float a = acos(clamp(dot(r,normalize(f)),-1.,1.))*length(f); c += vec3(1.,.42,.12)*.9*exp(-a*a*3.0); }
  ${SUN ? `if (!inside) { c = mix(vec3(.02,.02,.022), ${SUNGL.sky}*.36*vec3(1.1,.95,.9), smoothstep(-.02,.1,r.y)); c += ${SUNGL.e}*.05*pow(max(dot(r,${SUNGL.dir}),0.),40.); c *= uGain; }` : ""}
  // dust: blown into the corners, more along the bottom, a film with the marks of a rag in it
  vec2 q = min(lo, hi); float n1 = pn(at*38. + sd), n2 = pn(at*170. + sd), cor = exp(-length(vec2(q.x, lo.y))*(17. + 14.*n1)) + .5*exp(-length(q)*(26. + 14.*n1)) + .45*exp(-lo.y*(70. + 50.*n1)) + .22*exp(-edge*110.);
  float dust = clamp(cor*(.55 + .7*n2) + .035*(.4 + pn(vec2(at.x*3. + at.y*2., at.y*21. - at.x*9.) + sd)), 0., .8); vec3 lit = vec3(0.);
  for (int i=0;i<${NL};i++){ vec3 d = LP[i]-vW; float l2 = dot(d,d); lit += (LC[i]*uLamp[i])*(.25 + .75*abs(dot(n, d/sqrt(l2))))/(l2+.3); }
  ${SUN ? `lit += ${SUNGL.sky}*.5;` : ""} vec3 du = vec3(.36,.32,.26)*dust*lit*.32*uGain*.6;
  gl_FragColor = vec4(c*fr*(inside ? 1.5 : 1.4)*(1. - .7*dust) + du, dust*.5); // (two faces to a pane, and a dark night behind it)
  #include <colorspace_fragment>
}`;

/** Clear glass that stands about (a lamp's chimney, jars, the panes before the pictures): the room and its lamps in it, a film of dust, green and dark at its edges. */
const CLEAR = `uniform float uGain; ${MIRROR}
varying vec3 vW, vN;
uniform float uLamp[${NL}], uPorch;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});
const vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});
const vec2 LS[${NL}] = vec2[${NL}](${lampGLSL.map((L) => `vec2(${(L.shade ?? [L.r, 0]).map((v) => v.toFixed(3))})`)}); // (radius and half the height of the shade)
void main(){
  vec3 v = normalize(cameraPosition - vW), n = normalize(vN); if (dot(n, v) < 0.) n = -n;
  float c = max(dot(n, v), 0.), f = .05 + .95*pow(1. - c, 5.); vec3 r = reflect(-v, n), s = uRoom > .5 ? fvRoom(vW, r, .5)*f*1.2 : vec3(0.), d = vec3(0.);
  for (int i = 0; i < ${NL}; i++) { vec3 to = LP[i] - vW; float l2 = dot(to, to); to /= sqrt(l2); { // (the lamp itself, by its outline: a shade is a drum, the bulb over the sink a ball; and the faint bloom old glass gives it)
      vec3 q = LP[i] - vW; q -= r*dot(q, r); vec2 z = LS[i]; float w = .01 + .005*sqrt(l2), x = abs(dot(q, normalize(vec3(-r.z, 0., r.x))));
      float in_ = step(0., dot(r, to))*(z.y > 0. ? smoothstep(w, -w, x - z.x*(1. + .22*clamp(q.y/z.y, -1., 1.)))*smoothstep(w, -w, abs(q.y) - z.y) : smoothstep(w, -w, length(q) - z.x));
      s += uLamp[i]*(LC[i]/max(max(LC[i].r, LC[i].g), 1e-4)*in_*.62 + LC[i]*pow(max(dot(r, to), 0.), 90.)*.35/(l2 + .3))*f; } d += LC[i]*uLamp[i]*(.3 + .7*abs(dot(n, to)))/(l2 + .3); }
  float dust = .035 + .05*pow(1. - c, 2.), edge = .30*pow(1. - c, 3.);
  gl_FragColor = vec4((s + vec3(.34, .31, .26)*d*dust*.32)*uGain, clamp(dust + edge + f*.5, 0., .8));
  #include <colorspace_fragment>
}`;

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
  // by night the bounce of lamps and moon together (bake/room.py twice, the moon at .7), a little nearer white
  else for (const [vol, gain, white] of [[lamps, 1.05, 0.36], [fire, 0.9, 0.36]]) for (let i = 0; i < count; i += 4) {
    const c = [0, 1, 2].map((k) => H16.fromHalfFloat(vol[i + k])), l = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
    for (let k = 0; k < 3; k++) vol[i + k] = H16.toHalfFloat(gain * (c[k] * (1 - white) + l * [1.25, 0.95, 0.68][k] * white));
  }
  return [lamps, fire].map((d) => { const t = new THREE.Data3DTexture(d, nx * 6, ny, nz); t.format = THREE.RGBAFormat; t.type = THREE.HalfFloatType; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; });
}

async function shares() {
  const [nx, ny, nz] = SHARE.n, r = await fetch(new URL("./light/share.bin", import.meta.url)), b = r.ok ? new Uint8Array(await r.arrayBuffer()) : null, t = new THREE.Data3DTexture(b?.length === nx * ny * nz * 8 ? b : new Uint8Array(nx * ny * nz * 8).fill(42), nx * 2, ny, nz);
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}

/** The record player's five records (deck.js); the player itself stands in models/player.glb. */
function turntable() {
  gone(3);
  put(disc(), 0x0c0b0b, { ph: PH.disc, gloss: 0.8, jitter: 0, uv: [0, 0, 0, 0] });
  gone(4 + 2 + 5 + 3); // (the old changer's arm and body)
}
/** The kitchen stands in models/kitchen.glb (bake/blend/kitchen.py, indoors.js):
 *  here only the throws of the dice it used to take. */
function kitchen() {
  for (let k = 0; k < 142; k++) R();
  for (let k = 0; k < 2 * 98 * 7; k++) R(); // (the rug's fringe)
  for (let k = 0; k < 16; k++) R(); // (the towel)
}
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
  const cv = document.createElement("canvas"); const fine = LITE ? 1.25 : 2.5; cv.width = 1280 * fine; cv.height = 256 * fine; const ink = cv.getContext("2d"); ink.imageSmoothingQuality = "high"; ink.scale(fine, fine); pics.forEach((b, i) => ink.drawImage(b, i * 256, 0, 256, 256)); // (as fine as the covers themselves)
  const tArt = new THREE.CanvasTexture(cv); tArt.colorSpace = THREE.SRGBColorSpace; tArt.anisotropy = 8;
  shell(); for (const [w, list] of Object.entries(WINDOWS)) for (const o of list) windowIn(w, ...o); doorIn(); hearth(); furnish(); turntable(); kitchen(); firewood(); keys(); writing(); sills();
  const [[still, fire], share] = await Promise.all([probes(), shares(), loadNear().catch((e) => console.warn(e))]);
  const LIT = { uLamp: TOUCH.uLamp, uPorch: TOUCH.uPorch, uAllLit: TOUCH.uAllLit, ...NEON_U };
  const vol = { tStill: { value: still }, tFire: { value: fire }, uMoonGain: DAY ? { value: 1 } : NIGHT.uBeam, uShut: TOUCH.uShut, uOut: TOUCH.uOut, tShare: { value: share }, ...LIT, tRoom: { value: null }, uRoom: { value: 0 }, uSteps: { value: matchMedia("(pointer: coarse)").matches ? 6 : 16 } };
  const cloth = photo("room/cloth", { wrap: true, anisotropy: FINE ? 16 : 4 }).then((c) => (CLOTH.value = c));
  const scans = await furniture(); // (first: what it shades is baked into the room)
  await cloth;
  const g = mergeGeometries(parts); bake(g);
  const mat = (map) => new THREE.ShaderMaterial({ uniforms: { tRock: { value: tRock }, tArt: { value: map ?? tArt }, ...(LAMPLIGHT ? ROOMLIGHT : {}), uTime: uniforms.uTime, uRec: TURN.uRec, uSong: TURN.uSong, uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, ...vol, ...NEAR, uGain: { value: GAIN * FILL }, uMapped: { value: !!map } }, vertexShader: VERT, fragmentShader: FRAG, side: map ? THREE.DoubleSide : THREE.FrontSide });
  const add = (geo, m, name) => { const o = new THREE.Mesh(geo, m); o.name = name; o.userData.indoor = true; scene.add(o); return o; };
  band(add(g, mat(), "house inside"), { step: 0.9 });
  const coats = {};
  await Promise.all([...new Set(scans.map((s) => s.m))].map(async (m) => { const f = await finish(m); coats[m] = { on: { ...(f.k ? { FV_METAL: 1 } : {}), ...(f.soft ? { FV_CUT: 1 } : {}) }, u: { tMap: { value: f.c }, tNor: { value: f.n }, tMet: { value: f.k } } }; }));
  for (const s of scans) { bake(s.geo);
    add(s.geo, new THREE.ShaderMaterial({ defines: coats[s.m].on, uniforms: { ...coats[s.m].u, ...(LAMPLIGHT ? ROOMLIGHT : {}), uLift: { value: new THREE.Vector2(...(s.lift ?? [1, 1])) }, uTime: uniforms.uTime, ...vol, ...NEAR, uGain: { value: GAIN * FILL } }, vertexShader: SVERT, fragmentShader: SFRAG, side: THREE.DoubleSide }), "scan " + s.name); }
  // what was built in Blender for the room (indoors.js), in the same light
  const made = await indoors();
  for (const s of made) { if (s.glass) { const m = add(s.geo, new THREE.ShaderMaterial({ uniforms: { ...LIT, tRoom: vol.tRoom, uRoom: vol.uRoom, uGain: { value: GAIN * FILL } }, vertexShader: "varying vec3 vW, vN; void main(){ vW = position; vN = normal; gl_Position = projectionMatrix*viewMatrix*vec4(position, 1.); }", fragmentShader: CLEAR, transparent: true, premultipliedAlpha: true, depthWrite: false, side: THREE.DoubleSide }), "glass " + s.name); m.renderOrder = 4; continue; }
    bake(s.geo);
    if (s.name === "player-cover") { add(s.geo, smoked({ NL, head: `${MIRROR}\nuniform float uLamp[${NL}], uPorch;
const vec3 LP[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.p.map((v) => v.toFixed(3))})`)});\nconst vec3 LC[${NL}] = vec3[${NL}](${lampGLSL.map((L) => `vec3(${L.c.map((v) => (v * L.k).toFixed(3))})`)});`, uniforms: { uTime: uniforms.uTime, ...LIT, tRoom: vol.tRoom, uRoom: vol.uRoom, uGain: { value: GAIN * FILL } } }), "house glass cover").renderOrder = 4; continue; }
    const o = add(s.geo, new THREE.ShaderMaterial({ defines: { ...(s.name === "player" ? { FV_PART: TURN.parts } : {}), ...(s.swung ? { FV_SWUNG: 1 } : {}), ...(s.name === "floor" ? { FV_FLOOR: 1 } : {}), ...(s.metal ? { FV_BARE: 1 } : {}), ...(s.geo.attributes.color ? { FV_TONE: s.geo.attributes.color.itemSize } : {}), ...(s.geo.attributes.aGr ? { FV_GRAIN: 1 } : {}), ...(/^firebox/.test(s.name) ? { FV_SOOT: 1 } : {}), ...(/^stone/.test(s.name) ? { FV_HEARTH: 1 } : {}), ...(/^(stone|mantel|candle)/.test(s.name) ? { FV_CANDLE: /^candle/.test(s.name) ? "1." : "0." } : {}), ...(/^curtain/.test(s.name) ? { FV_HUNG: 1 } : {}), ...(WEAVE[s.sheet] ? { FV_YARN: WEAVE[s.sheet][1], FV_WIDE: (WEAVE[s.sheet][0] * WEAVE[s.sheet][2]).toFixed(3) } : {}) }, uniforms: { ...GRAIN, uMove: TURN.uMove, tCl: CLOTH, uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, tMap: { value: s.map }, tNor: { value: s.nor }, ...(LAMPLIGHT ? ROOMLIGHT : {}), uLift: { value: new THREE.Vector2(1, 1) }, uTime: uniforms.uTime, ...vol, ...NEAR, uGain: { value: GAIN * FILL } }, vertexShader: SVERT, fragmentShader: SFRAG, side: THREE.DoubleSide }), "made " + s.name); if (s.swung) { o.matrixAutoUpdate = false; o.matrix = TOUCH.move; o.frustumCulled = false; } }
  // (?dump: the room as the baker wants it, bake/bake.mjs)
  if (new URLSearchParams(location.search).has("dump")) window.__room = dumpRoom([{ geo: g }, ...scans, ...made.filter((s) => !s.glass)]);
  { const e = buildEmbers({ scene, uniforms, at: { x: 0, y: 0.32, z: -8.86 }, k: 0.82, gain: 3.2, fire: TOUCH.uHearth, coals: TOUCH.uCoals }); e.userData.indoor = true; }
  buildCandles({ scene, uniforms, at: CANDLES.map(({ x, y, z }, i) => [x, y + 0.004, z, 0.036 + 0.004 * i, 46]) }).userData.indoor = true;
  // the glass
  const pg = mergeGeometries(PANES.map(({ alongX, u, y, w, h, at, s, nu, full }, k) => { const q = new THREE.PlaneGeometry(w, h), uv = q.attributes.uv, P = [], F = []; for (let i = 0; i < 4; i++) { const x = (uv.getX(i) - 0.5) * w + full[0] / 2; P.push(x, (uv.getY(i) - 0.5) * h + full[1] / 2, nu, k); F.push(...full); } q.setAttribute("aP", new THREE.Float32BufferAttribute(P, 4)); q.setAttribute("aF", new THREE.Float32BufferAttribute(F, 2)); if (alongX) { if (s < 0) q.rotateY(Math.PI); q.translate(u, y, at); } else { q.rotateY(s * H); q.translate(at, y, u); } return q; }));
  const glass = add(pg, new THREE.ShaderMaterial({ uniforms: { uTime: uniforms.uTime, ...LIT, tRoom: vol.tRoom, uRoom: vol.uRoom, uGain: { value: GAIN * FILL } }, vertexShader: "attribute vec4 aP; attribute vec2 aF; varying vec4 vP; varying vec2 vF; varying vec3 vW, vN; varying vec2 vQ; void main(){ vP = aP; vF = aF; vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; vN = normal; vQ = vec2(abs(normal.z)>.5?w.x:w.z, w.y); gl_Position = projectionMatrix*viewMatrix*w; }", fragmentShader: GLASS, transparent: true, premultipliedAlpha: true, blending: THREE.NormalBlending, depthWrite: false, side: THREE.DoubleSide }), "house glass");
  glass.renderOrder = 4;
  { // dust hanging in the moonlight: a grain shows only where the light finds it
    const n = 1400, p = new Float32Array(n * 3); for (let i = 0; i < n; i++) p.set([Math.random() * 8 - 4, Math.random() * 2.6, Math.random() * 6.8 - 9], i * 3);
    const dg = new THREE.BufferGeometry(); dg.setAttribute("position", new THREE.BufferAttribute(p, 3));
    const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: { uTime: uniforms.uTime, uTarget: uniforms.uTarget, ...vol, uGain: { value: GAIN * FILL } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: "uniform float uTime; uniform vec2 uTarget; varying vec3 vW; varying float vK; void main(){ vec3 p = position; float s = p.x*7. + p.z*13.; p += .16*vec3(sin(uTime*.13 + s), sin(uTime*.09 + s*1.7), cos(uTime*.11 + s*.6)); vW = p; vec4 v = viewMatrix*vec4(p, 1.); gl_Position = projectionMatrix*v; float z = max(-v.z, .3), px = uTarget.y*.0024/z; gl_PointSize = clamp(px, 1.2, 4.); vK = (.35 + .65*pow(.5 + .5*sin(uTime*.7 + s*3.), 2.))*smoothstep(.5, 1.4, z)*smoothstep(8., 3., z)*min(1., px*px/1.44); }",
      fragmentShader: `uniform float uGain, uLamp[${NL}]; varying vec3 vW; varying float vK; ${LIGHT}\nvoid main(){ float d = length(gl_PointCoord - .5); if (d > .5) discard; gl_FragColor = vec4(SE*fvSun(vW, .02)*vK*.075*smoothstep(.5, .1, d)*uGain, 1.); }` }));
    dust.name = "dust"; dust.frustumCulled = false; dust.userData.indoor = true; dust.renderOrder = 5; scene.add(dust);
  }
  // the walls stop a walker; the doorway does not
  const { x0, x1, z0, z1 } = HOUSE, cz = (z0 + z1) / 2, half = 0.2, d = DOOR[1];
  for (const s of [-1, 1]) solids.push(solid(s * (d + (4.7 - d) / 2), z1 - 0.17, (4.7 - d) / 2, half), solid(s * (x1 - 0.17), cz, half, (z1 - z0) / 2 + 0.28));
  solids.push(solid(0, z0 + 0.17, 4.7, half));
  // the room photographed all round, once it stands and is lit
  const seen = scene.children.filter((o) => o.userData.indoor && o.isMesh && !/glass|ember|candle/.test(o.name));
  const room = new THREE.Scene(), taken = []; let cam = null, side = -1;
  room.background = new THREE.Color(0.02, 0.03, 0.055);
  const shoot = (renderer, from, to) => {
    room.children = seen; // (only looked at: they stay the place's own)
    const was = [renderer.autoClear, renderer.toneMapping, renderer.getRenderTarget()]; renderer.autoClear = true; renderer.toneMapping = THREE.NoToneMapping;
    updateBands(null);
    for (let k = from; k < to; k++) { taken[1].texture.generateMipmaps = k === 5; renderer.setRenderTarget(taken[1], k); renderer.render(room, cam.children[k]); }
    renderer.autoClear = was[0]; renderer.toneMapping = was[1]; renderer.setRenderTarget(was[2]); room.children = [];
    if (to === 6) { taken.reverse(); vol.tRoom.value = taken[0].texture; vol.uRoom.value = TOUCH.uAllLit.value ? 1 : 0.6; } // (in a dim room the glass over his pictures would show only the room)
  };
  // (rest: an old phone gets it a lamp, a few things and a side at a time)
  const mirror = async (renderer, size = 256, rest = null) => {
    for (const _ of looking(renderer, seen.filter((o) => !o.material.defines?.FV_CUT), [...LAMPS, FLAME])) if (rest) await rest();
    for (let k = 0; k < 2; k++) taken.push(new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }));
    cam = new THREE.CubeCamera(0.05, 40, taken[1]); cam.position.set(...EYE_AT); cam.coordinateSystem = renderer.coordinateSystem; cam.updateCoordinateSystem(); cam.updateMatrixWorld(true);
    if (!rest) return shoot(renderer, 0, 6);
    for (let k = 0; k < 6; k++) {
      const look = Object.assign(new THREE.Scene(), { background: room.background }); look.children = seen; updateBands(null);
      const tone = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping;
      await inPortions(renderer, look, cam.children[k], { rest }); renderer.toneMapping = tone;
      shoot(renderer, k, k + 1); await rest();
    }
  };
  /** Once a frame: when a lamp has gone out or come on, what shines in the room takes another picture of it, a side a frame. */
  const refresh = (renderer) => { if (!cam) return; if (TOUCH.stale) { TOUCH.stale = false; side = 0; } if (side >= 0) { shoot(renderer, side, side + 1); side = side === 5 ? -1 : side + 1; } };
  /** The door has come to rest: what the lamps see of the room, looked at again. */
  const relight = (renderer) => { const was = ROOMLIGHT.tLampD.value; for (const o of seen) o.updateMatrixWorld(true); lookRound(renderer, seen.filter((o) => !o.material.defines?.FV_CUT), [...LAMPS, FLAME]); was?.renderTarget?.dispose(); };
  return { solids, mirror, relight, refresh, stats: { triangles: g.index.count / 3, corners: g.attributes.position.count } };
}
