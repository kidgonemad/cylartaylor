// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// The place: Cylar Taylor's log cabin on a Montana lakeshore, a single-track
// railway between the cabin and the water, and his campfire on the shore with
// a guitar leaning on a log. A clear late-summer night: the cabin's windows
// and porch lamp, the fire, and the moon over the far mountains.
//
// The plan in 2D was agreed (round 2); these are the models on it, still
// without light, material or weather, to be drawn in lines for a second yes.
// The walker walks toward +z; +x is on the walker's LEFT.
import * as THREE from "three";
import { BODY } from "./config.js";
import { candelaFor } from "./engine.js";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";
import { box, rbox, cyl, rod, timber, beam, extrude, lathe, at, flat, vnoise, Parts, solid, solidLocal, roundSolid, runSolid } from "./kit.js";
import { paintMaterial, lampMaterial, decalMaterial, sign, emit, KIND, FINISH } from "./materials.js";
import { surface, scan } from "./surface.js";
import { photo, slopes, FINE } from "./tex.js";
import { band } from "./bands.js";
import { buildSignals, lightSignals } from "./signal.js";
import { buildTrain, headlightLamp, noseAt, trainLength, TRAIN } from "./train.js";
import { DAY } from "./config.js";
import { buildHouse, HOUSE, DOOR, WINDOWS, HEARTH_FIRE, courses, gable, stones } from "./house.js";
import { carSolid, porchSolids, placeScans, buildFence, plantNear, ROAD, LANTERN_FLAME, GLOW_AT, TRUCK } from "./yard.js";
import { guitarParts } from "./guitar.js";
import { leafy } from "./foliage.js";
import { WIND, WIND_GLSL, setWind, washAt, swayAt, gustAt, POP } from "./wind.js";
import { buildEmbers, buildCandles, buildSmoke, buildFireflies, buildMoths } from "./fire.js";
import { SHORE_Z, SHORE_GLSL, edgeAt, buildLake } from "./lake.js";
import { YARD, loadYard, lightYard, photographYard } from "./yardlight.js";
import { buildTufts, CONTACT, CONTACT_GLSL } from "./tufts.js";
import { meadowMap, buildMeadow, buildPrints, MEADOW, MEADOW_GLSL, AREA as MEADOW_AREA } from "./grass.js";
import { buildFlora } from "./flora.js";
import { hillAt, hillSheet } from "./hill.js";
import { NIGHT, MOON_DIR, MIST_GLSL, setNight, buildRange } from "./night.js";
import { MOOD } from "./moods.js";

const V = (a, b, c) => new THREE.Vector3(a, b, c);
const H = Math.PI / 2;

// Every piece its own shade: each kind of stuff comes in TONES buckets of
// slightly different colour, and each piece is put in one of them at random
// (from a random of its own, so the shapes' draws stay as they were drawn).
const TONES = 4;
let toneSeed = 0x9e3779b9;
const toneRand = () => {
  toneSeed = (toneSeed + 0x6d2b79f5) | 0;
  let t = Math.imul(toneSeed ^ (toneSeed >>> 15), 1 | toneSeed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const T = (name) => name + Math.floor(toneRand() * TONES);

const EYE = BODY.eye;

// lamp colours, linear RGB
const BULB = [1.0, 0.7, 0.42], WINDOW = [1.0, 0.62, 0.3], FIRE = [1.0, 0.48, 0.16];

// ---- layout: plain numbers the plan, the models, the lamps and the checks all read ----
// The cabin: a one-room log cabin, its door facing the lake (+z), a small
// roofed porch in front of the door.
const CABIN = HOUSE; // ridge height
const SHUTTER = { x: 3.47, z: -2.16 }; // the hinge of each front shutter (x either side)
const PORCH = { x0: -4.4, x1: 4.4, z0: -2.2, z1: -0.4, y0: 2.45, h: 2.65 }; // a roof on two posts, open underneath
const STEP = { x0: -0.7, x1: 0.7, z0: -0.4, z1: 0.05, h: 0.18 }; // a flat stone at the door
const WOODPILE = { x0: -6.6, x1: -5.2, z0: -9.6, z1: -5.6, h: 1.3 }; // against the cabin's side, clear of the window over his desk
const CHOPPING = { x: -5.6, z: -1.8, r: 0.32, h: 0.5 }; // a stump with an axe in it
// The railway: one track crossing the place from side to side, on a low bed,
// with planks laid between the rails where the path crosses it.
const RAIL = { z: 10.2, bed: 3.2, h: 0.3, gauge: 1.435 }; // h: the top of the rails
const CROSSING = { x0: 0.0, x1: 2.6 }; // the plank crossing, where the walk goes over
// The campfire on the shore, on the walker's left of the path.
const FIRE_AT = { x: 4.0, z: 20.0, r: 0.62, h: 0.32 }; // a ring of stones
const LOG = { x: 4.0, z: 18.4, w: 2.33, d: 0.83, h: 0.44, ry: 0.06 }; // the pile of logs he sits on, the guitar leaning on it
const LOG2 = { x: 6.05, z: 20.6, w: 1.9, d: 0.4, h: 0.42, ry: 1.35 }; // a second log across the fire
const GUITAR = { x: 3.55, z: 17.78, w: 0.4, d: 0.3, h: 0.97 }; // an acoustic, neck up against the pile
// The lake: its edge runs across the place; the walk stops on the shingle.
const LAKE = { x0: -70, x1: 70, z0: SHORE_Z, z1: 50 };
// Pines: tall, narrow, standing back from the walk (round: x, z, radius at the foot of the crown).
let STANDS = []; // where the card trees stand (plantTrees): [x, z, height]
const PHONE = typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches;
const TREECARDS = !new URLSearchParams(location.search).has("oldtrees");
const PINES = [
  [-9.5, -3.5, 2.2, 17], [-12.5, 5.5, 2.6, 19], [9.5, -5.5, 2.4, 18], [12.5, 3.5, 2.8, 21],
  [-8.5, 16.5, 2.2, 15], [-15, 14, 2.6, 20], [14.5, 15.5, 2.5, 18], [10.5, 23, 1.8, 12],
  [-6.5, -12.5, 2.4, 18], [6.5, -13, 2.6, 20], [-20, 2, 2.8, 22], [21, -2, 3, 23],
];

/** The plan in 2D: every thing in the place, its footprint and the height of its top. */
export const PLAN = [
  { name: "Log cabin", h: CABIN.h, box: [CABIN.x0, CABIN.z0, CABIN.x1, CABIN.z1] },
  { name: "Porch roof", y0: PORCH.y0, h: PORCH.h, box: [PORCH.x0, PORCH.z0, PORCH.x1, PORCH.z1] },
  { name: "Door step", h: STEP.h, box: [STEP.x0, STEP.z0, STEP.x1, STEP.z1] },
  { name: "Woodpile", h: WOODPILE.h, box: [WOODPILE.x0, WOODPILE.z0, WOODPILE.x1, WOODPILE.z1] },
  { name: "Chopping stump", h: CHOPPING.h, round: [CHOPPING.x, CHOPPING.z, CHOPPING.r] },
  { name: "Railway (right part)", h: RAIL.h, box: [-60, RAIL.z - RAIL.bed / 2, CROSSING.x0, RAIL.z + RAIL.bed / 2] },
  { name: "Plank crossing", h: 0.05, box: [CROSSING.x0, RAIL.z - RAIL.bed / 2, CROSSING.x1, RAIL.z + RAIL.bed / 2] },
  { name: "Railway (left part)", h: RAIL.h, box: [CROSSING.x1, RAIL.z - RAIL.bed / 2, 60, RAIL.z + RAIL.bed / 2] },
  { name: "Campfire ring", h: FIRE_AT.h, round: [FIRE_AT.x, FIRE_AT.z, FIRE_AT.r] },
  { name: "Log seat", h: LOG.h, rect: [LOG.x, LOG.z, LOG.w, LOG.d, LOG.ry] },
  { name: "Second log", h: LOG2.h, rect: [LOG2.x, LOG2.z, LOG2.w, LOG2.d, LOG2.ry] },
  { name: "Guitar", h: GUITAR.h, rect: [GUITAR.x, GUITAR.z, GUITAR.w, GUITAR.d, 0] },
  { name: "Lake", h: 0, box: [LAKE.x0, LAKE.z0, LAKE.x1, LAKE.z1] },
  ...PINES.map(([x, z, r, h], i) => ({ name: `Pine ${i + 1}`, h, round: [x, z, r] })),
];

/** The lamps (at most ten). Night by a lake: two warm windows, the porch
 *  bulb over the door, and the fire, a flame of a few hundred candela. The
 *  train's headlight, a lamp that moves, comes with the models. */
export const LAMPS = [
  // the porch bulb over the door: a bare warm bulb, down onto the step
  { pos: [0, 2.2, -1.9], aim: [0, 0, 0.6], color: BULB, cd: candelaFor(20, 2.2), angle: 1.5, penumbra: 0.7, head: 0.08, sway: 0.09 },
  // the two front windows, lit from inside: light falls out onto the ground in front
  { pos: [-2.4, 1.55, -2.08], aim: [-2.4, 0, 1.2], color: WINDOW, cd: candelaFor(2.2, 1.55), angle: 0.9, penumbra: 0.9, head: 0.3, glare: false },
  { pos: [2.4, 1.55, -2.08], aim: [2.4, 0, 1.2], color: WINDOW, cd: candelaFor(2.2, 1.55), angle: 0.9, penumbra: 0.9, head: 0.3, glare: false },
  // the campfire: low, wide, flickering
  { pos: [FIRE_AT.x, 0.55, FIRE_AT.z], aim: [FIRE_AT.x, 0, FIRE_AT.z], color: FIRE, cd: 180, angle: 1.5, penumbra: 0.9, head: 0.3, flicker: 0.8, glare: false, air: 0, fire: true },
  // the freight's headlight, which moves (train.js): one comes through every four minutes
  headlightLamp(),
  // (the porch's light thrown back, and what falls out of the windows further
  //  off, are in the traced light: yardlight.js)
];

/** Upright boxes standing on the ground: what casts the baked shadows. */
export const BLOCKERS = [
  { x0: CABIN.x0, x1: CABIN.x1, z0: CABIN.z0, z1: CABIN.z1, h: 3.4 }, // the walls up to the eaves
  { ...PORCH, h: PORCH.h },
  { x0: WOODPILE.x0, x1: WOODPILE.x1, z0: WOODPILE.z0, z1: WOODPILE.z1, h: WOODPILE.h },
];

/** The walk: out of the door, across the railway at the planks, past the fire, to the water's edge. */
const TRAIL = [
  [0.0, -0.9],
  [0.35, 2.6],
  [0.8, 6.1],
  [1.25, 9.6],
  [1.35, 13.1],
  [1.15, 16.6],
  [1.25, 20.1],
  [1.6, 23.5],
];

/** The walk itself starts inside, by the hearth. */
export const PATH = [[0.25, -6.9], [0.3, -5.4], [0.2, -3.9], [0.08, -2.4], ...TRAIL];

/** Six fixed frames, from the walk. */
export const SHOTS = [
  { name: "out of the door", pos: [0.0, EYE, -0.9], look: [2.5, 0.6, 20], roll: -0.03 },
  { name: "back at the cabin", pos: [1.6, EYE, 5.2], look: [0, 2.0, -4], roll: 0.05 },
  { name: "along the rails", pos: [1.3, EYE, 8.4], look: [30, 0.4, 10.4], roll: -0.05 },
  { name: "down to the fire", pos: [1.1, EYE, 14.6], look: [4.0, 0.3, 19.6], roll: 0.04 },
  { name: "the guitar on the log", pos: [2.2, EYE, 16.9], look: [3.6, 0.45, 18.2], roll: -0.06 },
  { name: "by the hearth", pos: [0.9, EYE, -3.3], look: [-0.5, 1.15, -9], roll: 0 },
  { name: "his corner", pos: [1.2, EYE, -5.4], look: [-3.9, 1.05, -6.6], roll: 0 },
  { name: "the window", pos: [-0.6, EYE, -7.6], look: [2.6, 1.35, -2.6], roll: 0 },
  { name: "through the glass", pos: [2.7, EYE, -0.6], look: [1.6, 1.2, -6], roll: 0 },
  { name: "from the meadow", pos: [3.6, EYE, 5.4], look: [-0.4, 2.1, -4], roll: 0 },
  { name: "the lake at night", pos: [1.6, EYE, 23.5], look: [3, 2.5, 60], roll: 0.03 },
];

// The ground: dry late-summer grass, a path worn to dirt from the door to the
// fire, trampled earth round the fire, the door and the stump, the railway's
// stone spilled either side of its bed, shingle at the shore, then the lake,
// black and glassy, which keeps the mirror (fv_bgloss) the rest gives up.
function GROUND_GLSL() {
  const pts = TRAIL.map(([x, z]) => `vec2(${x.toFixed(2)}, ${z.toFixed(2)})`).join(", ");
  const trees = PINES.map(([x, z, r]) => `vec3(${x.toFixed(2)}, ${z.toFixed(2)}, ${r.toFixed(2)})`).join(", ");
  return /* glsl */ `
const vec3 FVTREES[${PINES.length}] = vec3[${PINES.length}](${trees});
const vec2 FVROAD[${ROAD.length}] = vec2[${ROAD.length}](${ROAD.map(([x, z]) => `vec2(${x.toFixed(2)}, ${z.toFixed(2)})`).join(", ")});
const vec2 FVPATH[${TRAIL.length}] = vec2[${TRAIL.length}](${pts});
float fv_segd(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0); return length(pa - ba * h); }
// the ground's lumps and hollows as a slope: tussocks and hummocks a metre
// or two across, clods a hand across, the grit under them. A low lamp (the
// fire, the porch bulb) rakes across them, which is what shows ground is not a floor.
float fv_hgt(vec2 p) {
  return FV_F(p * 0.38 + 2.0).r * 0.22 + FV_F(p * 1.4 + 5.0).a * 0.07 + FV_N(p * 4.5).g * 0.02 + FV_N(p * 13.0).b * 0.006;
}
float fv_wetr = 0.0; vec2 fv_tslope = vec2(0.0); // the photographs' own relief, set by fv_base
vec2 fv_relief(vec2 p) {
  const float e = 0.03;
  return vec2(fv_hgt(p + vec2(e, 0.0)) - fv_hgt(p - vec2(e, 0.0)), fv_hgt(p + vec2(0.0, e)) - fv_hgt(p - vec2(0.0, e))) / (2.0 * e) * 1.4 + fv_tslope;
}
// A photographed ground (Poly Haven, CC0), layer L of tGd, s metres a tile:
// read twice, at two sizes turned against each other, and the two mixed by a
// slow noise, so the tile never lines up into a grid
const mat2 FV_TURN = mat2(0.8, 0.6, -0.6, 0.8);
vec3 fv_td(float L, vec2 p, float s) {
  vec3 a = texture(tGd, vec3(p / s, L)).rgb;
  vec3 b = texture(tGd, vec3(FV_TURN * p / (s * 2.7) + 0.37, L)).rgb;
  return mix(a, b, smoothstep(0.3, 0.7, FV_F(p * 0.13 + L * 3.1).r) * 0.65);
}
// its relief from the normal map, as a slope
vec2 fv_tn(float L, vec2 p, float s) {
  vec2 n = texture(tGn, vec3(p / s, L)).ra * 2.0 - 1.0;
  return vec2(-n.x, n.y) / sqrt(max(1.0 - dot(n, n), 0.12));
}
// and how high it stands there, 0 to 1
float fv_th(float L, vec2 p, float s) { return texture(tGd, vec3(p / s, L)).a; }
${MEADOW_GLSL}
uniform sampler2D tContact; uniform vec3 uPivot;
${CONTACT_GLSL}
${WIND_GLSL}
${SHORE_GLSL}
// the eye's line followed down between the stones and the crumbs, for the few
// steps where it can be seen (Squall's soil, used with permission)
vec2 fv_sink(vec2 p) {
  vec3 v = cameraPosition - vWp; float range = length(v); v /= range;
  if (range > 5.6) return p;
  float L = abs(p.y - ${RAIL.z.toFixed(2)}) < 2.1 ? 5.0 : p.y > ${(SHORE_Z - 1.7).toFixed(2)} ? 6.0 : 3.0, s = L == 5.0 ? 1.4 : L == 6.0 ? 1.5 : 1.8, deep = L == 3.0 ? 0.034 : 0.05;
  vec2 ray = -v.xz * deep / (0.351 + max(0.0, v.y)) * (1.0 - smoothstep(2.6, 5.6, range)), q = p, dx = dFdx(p) / s, dy = dFdy(p) / s;
  for (int i = 0; i < 4; i++) q = p + ray * (0.75 - textureGrad(tGd, vec3(q / s, L), dx, dy).a);
  return q;
}
vec4 fv_base(vec2 p, float grain, float fine) {
  ${FINE ? "p = fv_sink(p);" : ""}
  vec4 field = fvMeadow(p);
  float n1 = FV_F(p * 0.23 + 3.0).r, n2 = FV_F(p * 0.9 + 11.0).a, n3 = FV_N(p * 3.1).b, n4 = FV_N(p * 11.0).g;
  // grass: late summer, mostly cured to straw, greener in swathes where the
  // ground holds water (two photographs of grass, sparse green and withered)
  float dry = smoothstep(0.5, 0.85, n1) * 0.45 + smoothstep(0.65, 0.9, n2) * 0.2;
  vec3 grass = mix(fv_td(0.0, p, 1.9) * 0.8, fv_td(1.0, p, 2.3) * 0.5, dry);
  // at the scale of a few metres: drier and greener swathes, so no two
  // stretches of the meadow are the same colour
  float n5 = FV_F(p * 0.045 + 7.0).a, n6 = FV_F(p * 0.11 + 19.0).r;
  grass *= mix(vec3(1.08, 1.04, 0.94), vec3(0.88, 0.97, 0.9), smoothstep(0.3, 0.7, n5)) * mix(0.8, 1.12, n6);
  // near by: stems and thatch finer than the photographs hold; and cured turf
  // is the colour of straw and earth, not of moss
  float nearby = 1.0 - smoothstep(0.004, 0.018, fwidth(p.x) + fwidth(p.y));
  if (nearby > 0.0) {
    float th = texture(tGd, vec3(FV_TURN * p / 1.25, 1.0)).g / max(textureLod(tGd, vec3(0.5, 0.5, 1.0), 9.0).g, 0.02), tk = texture(tGd, vec3(p.yx / 0.83 + 0.2, 4.0)).g / max(textureLod(tGd, vec3(0.5, 0.5, 4.0), 9.0).g, 0.02);
    grass *= mix(1.0, clamp(pow(th * 0.6 + tk * 0.4, 1.4), 0.25, 2.4), 0.9 * nearby);
  }
  grass = mix(grass, vec3(dot(grass, vec3(0.38, 0.5, 0.12))) * vec3(1.16, 1.0, 0.74), 0.45);
  // under each spruce: fallen needles and dark earth, with no grass
  float duff = 0.0;
  for (int i = 0; i < ${PINES.length}; i++) {
    float dt = length(p - FVTREES[i].xy);
    duff = max(duff, 1.0 - smoothstep(FVTREES[i].z * 0.55, FVTREES[i].z + 0.9 + n2 * 0.8, dt));
  }
  // the woods' own floor: moss and needles and rotted sticks, in patches,
  // needles alone close round the trunks; what stands highest shows through
  float wood = max(smoothstep(13.0, 20.0, length(p - vec2(0.0, 6.0)) + (n1 - 0.5) * 7.0), smoothstep(0.0, 0.35, duff)) * (1.0 - smoothstep(0.55, 0.9, field.r) * 0.5);
  float hg = fv_th(0.0, p, 1.9), hw = fv_th(7.0, p, 2.6), hd = fv_th(4.0, p, 1.9);
  wood = smoothstep(0.3, 0.7, wood + (hw - hg) * 0.7 * wood * (1.0 - wood) * 2.0);
  duff = smoothstep(0.25, 0.75, duff + (hd - hw) * 0.5 * min(1.0, 4.0 * duff * (1.0 - duff)));
  vec3 floor_ = fv_td(7.0, p, 2.6); floor_ = mix(vec3(dot(floor_, vec3(0.34, 0.5, 0.16))) * vec3(1.05, 1.0, 0.8), floor_, 0.55) * mix(0.55, 0.85, n6);
  grass = mix(grass, floor_, wood);
  grass = mix(grass, fv_td(4.0, p, 1.9) * vec3(0.8, 0.68, 0.56), duff * 0.92);
  // worn earth
  float d = 1e3;
  for (int i = 0; i < ${TRAIL.length - 1}; i++) d = min(d, fv_segd(p, FVPATH[i], FVPATH[i + 1]));
  d += (n3 - 0.5) * 0.26 + (n4 - 0.5) * 0.1; // (a trodden edge is ragged)
  float wear = 1.0 - smoothstep(0.22, 0.5 + n2 * 0.35, d);
  wear = max(wear, 1.0 - smoothstep(1.7, 2.9 + n1, length(p - vec2(${FIRE_AT.x.toFixed(2)}, ${FIRE_AT.z.toFixed(2)}))));
  wear = max(wear, 1.0 - smoothstep(1.0, 2.2 + n1, length((p - vec2(0.0, -0.8)) * vec2(0.75, 1.0))));
  wear = max(wear, 1.0 - smoothstep(0.7, 1.5 + n2, length(p - vec2(${CHOPPING.x.toFixed(2)}, ${CHOPPING.z.toFixed(2)}))));
  // the road in: two wheel tracks, grass standing between them
  float dr = 1e3;
  for (int i = 0; i < ${ROAD.length - 1}; i++) dr = min(dr, fv_segd(p, FVROAD[i], FVROAD[i + 1]));
  wear = max(wear, (1.0 - smoothstep(0.2, 0.42 + n2 * 0.25, abs(dr - 0.74))) * 0.95);
  wear *= smoothstep(0.1, 0.4, n3 + wear * 0.6);
  // the path: trodden earth in the middle, tufts and bare patches at its edges
  vec3 dirt = mix(fv_td(2.0, p, 2.0) * 1.7, fv_td(3.0, p, 1.8) * 0.62, smoothstep(0.45, 0.9, wear + (fv_th(3.0, p, 1.8) - 0.5) * 0.5));
  { float ht = fv_th(3.0, p, 1.8), k = min(1.0, 4.0 * wear * (1.0 - wear)); wear = clamp(wear + (ht - mix(hg, hw, wood)) * 0.7 * k, 0.0, 1.0); wear = mix(wear, smoothstep(0.25, 0.75, wear), 0.8); }
  // up close the earth has grit and crumbs of its own, finer than the photograph holds
  float crumb = 1.0 - smoothstep(0.004, 0.016, fwidth(p.x) + fwidth(p.y));
  if (crumb > 0.0) dirt *= mix(1.0, clamp(texture(tGd, vec3(FV_TURN * p / 0.43, 3.0)).g / max(textureLod(tGd, vec3(0.5, 0.5, 3.0), 9.0).g, 0.02), 0.45, 1.9), 0.75 * crumb);
  // ash and charcoal trodden out round the ring
  float ash = 1.0 - smoothstep(0.6, 1.3 + n2 * 0.4, length(p - vec2(${FIRE_AT.x.toFixed(2)}, ${FIRE_AT.z.toFixed(2)})));
  dirt = mix(dirt, vec3(0.05, 0.047, 0.043), ash * 0.7);
  // the railway's stone, spilled off its bed
  float bal = 1.0 - smoothstep(1.55, 2.0 + n2 * 0.7, abs(p.y - ${RAIL.z.toFixed(2)}));
  vec3 gravel = fv_td(5.0, p, 1.4) * 1.3;
  // shingle along the shore, wet and dark at the water's edge
  // the water's edge wanders: small bays and points of shingle
  float edge = fvEdge(p.x);
  float shore = smoothstep(edge - 1.9 - n1, edge - 0.9, p.y);
  vec3 shingle = fv_td(6.0, p, 1.5) * 0.62;
  // (a stone lies in the turf or it does not: they come up through it, the
  //  tallest first, until there is nothing but stones)
  { float st = clamp(dot(shingle, vec3(0.3, 0.5, 0.2)) / max(dot(textureLod(tGd, vec3(0.5, 0.5, 6.0), 9.0).rgb, vec3(0.15, 0.25, 0.1)), 0.01), 0.2, 1.9) - 1.0; shore = smoothstep(0.36, 0.64, shore + st * 0.55 * smoothstep(0.0, 0.25, shore) * (1.0 - smoothstep(0.75, 1.0, shore))); }
 ${DAY ? `  shingle *= 1.0 - smoothstep(edge - 0.6, edge, p.y) * 0.5;
  float water = smoothstep(edge - 0.02, edge + 0.08, p.y);` : `  // this country's stones, brick red and sage and slate blue, which show
  // their colours only where they are wet
  float water = 0.0; vec3 wash = fvWash(p.x, uTime); float deep = p.y - edge, soak = smoothstep(-0.62 - 0.3 * (n2 - 0.5), -0.3, deep), film = soak * mix(wash.y, 1.0, step(0.0, deep)) * smoothstep(edge - wash.z - 0.07, edge - wash.z + 0.05, p.y + 0.06 * (n2 - 0.5));
  if (shore > 0.0) {
    vec3 hue = mix(mix(vec3(1.35, 0.78, 0.68), vec3(0.8, 1.08, 0.86), smoothstep(0.42, 0.5, FV_N(p * 8.0).g)), mix(vec3(0.74, 0.92, 1.25), vec3(1.2, 1.02, 0.72), smoothstep(0.5, 0.56, FV_N(p * 8.0 + 31.0).b)), smoothstep(0.47, 0.54, FV_N(p * 6.3 + 9.0).g));
    shingle *= mix(vec3(1.0), hue, 0.25 + 0.6 * soak) * mix(1.0, 0.5, soak);
    // under the water: the light that goes down and comes back, red lost first,
    // drawn into a slow net by the waves over it
    float dp = max(deep, 0.0) * 0.21;
    if (dp > 0.0) { float net = FV_N(p * 2.6 + vec2(uTime * 0.11, 0.0)).g + FV_N(p * 3.4 - vec2(0.04, uTime * 0.09)).b; net = 1.0 - abs(net - 1.0) * 3.2; shingle *= exp(-dp * vec3(4.6, 2.1, 1.8)) * mix(1.0, 0.72 + 0.9 * max(net, 0.0) * max(net, 0.0), smoothstep(0.0, 0.1, dp)); }
  }`}
  vec3 col = mix(grass, dirt, wear * 0.92);
  col = mix(col, gravel, bal);
  col = mix(col, shingle, shore);
  // between the blades: dead stems and shade; and close to whatever stands
  // on it, the ground sees less of the sky
  col *= mix(vec3(1.0), vec3(0.5, 0.52, 0.42), field.r * (1.0 - shore)) * mix(0.3, 1.0, field.a);
  // the ground after rain, which is how most nights find it (Rainy Worlds):
  // damp and dark in the hollows and where he has trodden it, and water still
  // standing in the lowest of them; how low a place lies is one slow noise
  if (uWet < 0.5) {
    float low = FV_F(p * 0.31 + 41.0).r * 0.62 + FV_F(p * 0.92 + 5.0).a * 0.38, dry = smoothstep(1.7, 4.2, length(p - vec2(${FIRE_AT.x.toFixed(2)}, ${FIRE_AT.z.toFixed(2)}))), soil = wear * (1.0 - bal) * (1.0 - shore) * dry; // (the fire has dried what lies round it)
    float damp = smoothstep(0.42, 0.62, low + 0.05 * wear) * (0.45 + 0.55 * wear) * (1.0 - bal) * (1.0 - shore) * dry;
    fv_pool = smoothstep(0.532, 0.568, low - (fv_th(3.0, p, 1.8) - 0.5) * 0.05) * smoothstep(0.35, 0.8, soil) * (1.0 - uWet);
    col *= mix(vec3(1.0), vec3(0.56, 0.54, 0.5), damp) * mix(1.0, 0.2, fv_pool); fv_wetr = max(damp * 0.55, fv_pool);
  }
  // the soft dark under each thing that grows there (tufts.js)
  col *= 1.0 - 0.641 * fvContact(p);
  // (the fire's lamp is a point; the flames it stands for are as wide as this
  // ground is far from them, which holds down what falls right beside them)
  col *= mix(0.06, 1.0, smoothstep(0.5, 2.5, length(p - vec2(${FIRE_AT.x.toFixed(2)}, ${FIRE_AT.z.toFixed(2)}))));
  // each photograph's relief, weighted as its colour is
  float wGrass = (1.0 - wear * 0.92) * (1.0 - bal) * (1.0 - shore);
  fv_tslope = (mix(mix(fv_tn(0.0, p, 1.9), fv_tn(7.0, p, 2.6), wood), fv_tn(4.0, p, 1.9), duff) * wGrass * 0.9
    + fv_tn(3.0, p, 1.8) * wear * 0.92 * (1.0 - bal) * (1.0 - shore) * 1.2
    + fv_tn(5.0, p, 1.4) * bal * (1.0 - shore)
    + fv_tn(6.0, p, 1.5) * shore * 1.1) * (1.0 - water);
  float r = mix(0.97, 0.92, wear); r = mix(r, 0.42, fv_wetr); r = mix(r, 0.045, fv_pool);
${DAY ? `  r = mix(r, 0.55, smoothstep(edge - 0.5, edge, p.y));
  col = mix(col, vec3(0.004, 0.005, 0.006), water);` : `  r = mix(r, mix(0.6, 0.3, film), soak); if (deep > 0.0) r = 0.9;
  fv_film = film * step(deep, 0.0); fv_bgloss = 0.2 * fv_film;`}
  // a gust roughs the lake in patches that run over it, and goes on
  float paw = water > 0.0 ? smoothstep(0.25, 0.75, fvGust(p) * (0.7 + 0.6 * n2)) : 0.0;
  ${DAY ? "r = mix(r, 0.04 + 0.09 * paw, water); fv_bgloss = water * (0.92 - 0.3 * paw);" : ""}
  return vec4(col, r);
}`;
}

/** How the place looks where the kit has to know. */
/** How much brighter the moon itself is than the sky it stands in (ambient): the shadows it throws are as deep as that. */
// (lookdev: ?bal=moon,sky,air)
const BAL = new URLSearchParams(location.search).get("bal")?.split(",").map(Number) ?? [1.8, 0.7, 1];
const MOONLIGHT = BAL[0];
export const PLACE = {
  duration: 23, // the walk is about 25 m at 1.45 m/s
  still: 12,
  lit: [[0, -1.2, 14], [FIRE_AT.x, FIRE_AT.z, 9]], // where a lamp or the fire gives light enough: his eyes open less (main.js unlit)
  // a clear Montana night far from any town: stars, the Milky Way, and a
  // waxing gibbous moon low over the lake, a little to the walker's right
  sky: {
    clear: true,
    toward: [0, 1],
    glow: [0.5, 0.6, 1.0],
    night: [5e-3, 7e-3, 12e-3], // a moonlit sky: ten times the dark sky, and bluer
    gain: 1,
    below: [0.0004, 0.0005, 0.0007],
    moon: { dir: MOON_DIR, r: 0.0047, radiance: 1.6, glow: 0.012 },
    // the stars and the Milky Way as a camera took them (Poly Haven
    // rogland_clear_night, CC0), its Milky Way over the lake
    ...(new URLSearchParams(location.search).has("madesky") ? {} : { photo: { url: new URL("./textures/sky.jpg", import.meta.url).href, yaw: 0.6, gain: 2.2, floor: 24, air: [0.0021, 0.0036, 0.0076] } }),
  },
  ambient: { sky: [0.32, 0.4, 0.62], ground: [0.02, 0.02, 0.018], strength: BAL[1] }, // moonlight: a few hundredths of a lux
  flames: DAY ? 1400 : 13,
  // the air: a clear, dry night's thin haze, low over the lake, and none of
  // the glowing ball the kit puts round every lamp head for damp air (a
  // halo three metres across round the fire, frame 4, rounds 1 to 4)
  medium: {
    g: 0.6,
    halo: 0,
    ...(DAY ? {} : { after: MIST_GLSL, uniforms: { uMoonGain: NIGHT.uMoonGain, uWindG: WIND.uWindG, uMistM: NIGHT.uMistM } }),
    glsl: /* glsl */ `
float fv_density(vec3 p, float t) {
  vec3 q = p * vec3(0.04, 0.1, 0.04) - uWindV * uTime * 0.02;
  float banks = fv_vnoise(q) * 0.6 + fv_vnoise(q * 2.3 + 5.0) * 0.4;
  float d = uDensity * (0.4 + 1.0 * smoothstep(0.35, 0.8, banks)) * exp(-max(p.y, 0.0) / 6.0);
  // rain: sheets of it blown through, streaked along its fall, and none under a roof
  if (uRain > 0.01 && !(abs(p.x) < 4.45 && p.z > -9.5 && p.z < -0.4 && p.y < 6.4)) {
    vec3 r = p * vec3(0.06, 0.1, 0.06) - uWindV * uTime * 0.06, qq = p - uRainV * uTime;
    float sh = fv_vnoise(r) * 0.65 + fv_vnoise(r * 2.7 + 3.0) * 0.35, al = dot(qq, uRainDir), cur = fv_vnoise((qq - uRainDir * al) * 0.3 + uRainDir * al * 0.05);
    d += uRain * 0.0034 * (0.35 + 1.4 * smoothstep(0.35, 0.8, sh)) * (0.15 + 1.9 * smoothstep(0.35, 0.75, cur)) * (1.0 - smoothstep(40.0, 70.0, p.y));
  }
  return d;
}`,
  },
  surface: {
    gloss: 0.02,
    oil: 0,
    base: GROUND_GLSL(),
    uniforms: { uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash },
  },
};

/** The main things drawn one by one, close, beside each round's sheet. */
export const CLOSEUPS = [
  "Log cabin",
  "Woodpile",
  "Plank crossing",
  "Campfire ring",
  "Guitar",
  { name: "The doorway", size: "2.05 m high", pos: [1.2, EYE, 1.4], look: [0, 1.2, -2.2] },
];

// ---- the models ----
// Each builder adds its parts to P by material and returns what stops a walker.

const LOG_R = 0.15; // the cabin's wall logs
const CUT = FINE ? { around: 26, step: 0.13 } : { around: 14, step: 0.5 }; // how finely they are cut
const COURSE = 0.285; // one course of logs to the next

/** A boulder the ice left: broken along a few planes, its edges worn round,
 *  its faces dented. */
function boulder(w, h, d, seed, fine = 14) {
  const g = mergeVertices(new THREE.IcosahedronGeometry(0.5, fine).deleteAttribute("uv").deleteAttribute("normal"), 1e-4), p = g.attributes.position, v = new THREE.Vector3(), rnd = (k) => { const s = Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453; return s - Math.floor(s); }, cuts = [];
  for (let k = 0; k < 15; k++) { const y = 1 - (2 * (k + 0.5)) / 15, a = k * 2.39996 + rnd(k) * 1.1, r = Math.sqrt(1 - y * y); cuts.push([new THREE.Vector3(Math.cos(a) * r, y + (rnd(k + 20) - 0.5) * 0.4, Math.sin(a) * r).normalize(), 0.36 + 0.11 * rnd(k + 40)]); }
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).normalize();
    // how far out along v before the first plane; near an edge the two are blended, which rounds it
    let s = 0; for (const [n, o] of cuts) { const c = v.dot(n); if (c > 0.05) s += (c / o) ** 22; }
    const r = s ** (-1 / 22), e = seed * 7.3, dent = 0.035 * (vnoise(v.x * 4 + e, v.z * 4 + v.y * 2.7, 3) - 0.5) + 0.014 * (vnoise(v.x * 13 + e, v.y * 13 + v.z * 9, 5) - 0.5);
    v.multiplyScalar(r + dent); p.setXYZ(i, v.x * w, v.y * h, v.z * d);
  }
  g.computeVertexNormals();
  return g;
}

/** A field stone: a sphere pushed about by smooth noise, flattened, its
 *  facets broken, so no two are alike (w, h, d its size). */
function fieldStone(w, h, d, seed) {
  const g = new THREE.IcosahedronGeometry(0.5, Math.max(w, h, d) < 0.16 ? 1 : 2), q = g.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < q.count; i++) {
    v.fromBufferAttribute(q, i);
    const n = vnoise(v.x * 2.2 + seed, v.y * 2.2 + v.z * 1.7, seed) * 0.28 + vnoise(v.x * 6 + v.z * 4, v.y * 6 - seed, seed + 3) * 0.08;
    v.multiplyScalar(0.82 + n);
    // a flatter base where it sits in the ground
    if (v.y < -0.18) v.y = -0.18 + (v.y + 0.18) * 0.3;
    q.setXYZ(i, v.x * w, v.y * h, v.z * d);
  }
  g.computeVertexNormals();
  return g;
}

/** A log in its bark: the trunk's radius r along x from -len/2 to len/2, the
 *  bark in ridges and plates, a little out of round, tapering. */
function barkLog(len, r, seed, around = 56, along = 30) {
  const g = new THREE.CylinderGeometry(r, r, len, around, Math.max(10, Math.round(len * along)), true), q = g.attributes.position;
  // (and its colour on every corner: under a lamp beside the lens relief
  // hardly shades, so bark reads by its colour, black in the fissures, grey
  // brown on the plates, worn pale where it rubbed, lichen in patches)
  const col = new Float32Array(q.count * 3);
  for (let i = 0; i < q.count; i++) {
    const x = q.getX(i), y = q.getY(i), z = q.getZ(i), a = Math.atan2(z, x);
    const fis = Math.abs(Math.sin(a * 6 + vnoise(y * 3, a, seed) * 4 + vnoise(y * 11, a * 3, seed + 5) * 1.2));
    const ridge = Math.pow(fis, 0.4) * 0.16;
    const plate = vnoise(a * 5 + seed, y * 12, seed + 1) * 0.09 + vnoise(a * 14, y * 30, seed + 2) * 0.03;
    const knob = vnoise(a * 1.3 + seed * 2, y * 1.6, seed + 7) * 0.12 - 0.06;
    const k = (1 - ridge * 0.5 + plate + knob) * (1 + 0.09 * Math.sin(a * 2 + seed) + 0.05 * Math.sin(a * 3 + y * 2)) * (1 - 0.07 * (y / len));
    q.setXYZ(i, x * k, y, z * k);
    // fissure dark, plate lighter, a few tones in big patches
    const crack = Math.min(1, fis * 2.2), patch = vnoise(a * 2 + seed, y * 2.5, seed + 9);
    let c = [0.05, 0.039, 0.029].map((v) => v * (0.25 + 0.75 * crack) * (0.75 + 0.6 * patch + 0.25 * vnoise(a * 20, y * 40, seed + 4)));
    // lichen, grey green, on the top where rain sits
    const lichen = Math.max(0, vnoise(a * 6 + seed, y * 7, seed + 11) - 0.62) * 3 * Math.max(0, Math.sin(a + H));
    c = c.map((v, j) => v + ([0.13, 0.14, 0.105][j] - v) * Math.min(0.8, lichen) * crack);
    // the top worn smooth and pale where he sits
    const seat = Math.max(0, Math.sin(a + H) - 0.8) * 5 * Math.max(0, 1 - Math.abs(y) / (len * 0.35));
    c = c.map((v, j) => v + ([0.09, 0.068, 0.049][j] - v) * Math.min(0.85, seat));
    col.set(c, i * 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  // (the kit's coloured corners are its lettering's: aFar what a mark turns
  // to far off, here never, and aLayer its step over a plate, here none)
  const far = new Float32Array(q.count * 4);
  for (let i = 0; i < q.count; i++) far.set([col[i * 3], col[i * 3 + 1], col[i * 3 + 2], 0], i * 4);
  g.setAttribute("aFar", new THREE.BufferAttribute(far, 4));
  g.setAttribute("aLayer", new THREE.BufferAttribute(new Float32Array(q.count), 1));
  g.computeVertexNormals();
  return g.rotateZ(H);
}

/** A roof's seam: its sides and its foot look up too, or the lamp under the
 *  roof lights them through it. */
const upward = (g) => { const n = g.attributes.normal; for (let i = 0; i < n.count; i++) { const v = V(n.getX(i) * 0.8, 1, 0).normalize(); n.setXYZ(i, v.x, v.y, v.z); } return g; };
/** A log's sawn end, r across, facing along x (sg: which way): rings round an
 *  off-centre heart, drying cracks run in from the edge, a rim of bark, all
 *  gone grey brown in the weather. */
function sawnEnd(r, sg, seed, around = 24) {
  const g = new THREE.RingGeometry(0.001, r, around, 1), q = g.attributes.position, n = q.count, saw = new Float32Array(n * 3), far = new Float32Array(n * 4), sd = ((seed * 0.731) % 1 + 1) % 1;
  for (let i = 0; i < n; i++) saw.set([q.getX(i) / r, q.getY(i) / r, sd], i * 3), far.set([0.13, 0.1, 0.07, 0], i * 4);
  g.setAttribute("aSaw", new THREE.BufferAttribute(saw, 3));
  g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
  g.setAttribute("aFar", new THREE.BufferAttribute(far, 4));
  g.setAttribute("aLayer", new THREE.BufferAttribute(new Float32Array(n), 1));
  return g.rotateY(sg * H);
}
/** The end of a sawn log: one of four (bake/ends.py), turned its own way; its
 *  height is in the fourth channel, and the light falls into the splits. */
const SAWN = `
{
  float s = vSaw.z * 61.0, an = fract(s * 0.317) * 6.2832, ca = cos(an), sa = sin(an); fvEnd = vec3(mat2(ca, sa, -sa, ca) * vSaw.xy * 0.488 + 0.5, floor(fract(s * 0.713) * 4.0));
  vec4 e = texture(tEnds, fvEnd); fvEndH = e.a;
  diffuseColor.rgb = pow(e.rgb, vec3(1.25)) * vec3(0.44, 0.355, 0.275) * (0.62 + 0.55 * fract(s * 0.913));
}
`, SAWN_RELIEF = `
{ vec2 dx = dFdx(fvEnd.xy), dy = dFdy(fvEnd.xy); vec3 p = -vViewPosition, px = dFdx(p), py = dFdy(p); float deep = 0.05 * length(px) / max(length(dx), 1e-6) * 0.5;
  vec2 dh = (vec2(textureGrad(tEnds, fvEnd + vec3(dx, 0.0), dx, dy).a, textureGrad(tEnds, fvEnd + vec3(dy, 0.0), dx, dy).a) - fvEndH) * deep;
  vec3 a = cross(py, normal), b = cross(normal, px); float det = dot(px, a); normal = normalize(abs(det) * normal - sign(det) * (dh.x * a + dh.y * b)); }
`;

/** One wall of stacked logs along x (z fixed) or along z (x fixed), cut round
 *  its openings ([a0, a1, y0, y1] along the wall). */
function logWall(P, along, fixed, a0, a1, yFirst, top, holes) {
  for (let y = yFirst; y < top; y += COURSE) {
    let segs = [[a0, a1]];
    for (const [h0, h1, hy0, hy1] of holes) {
      if (y < hy0 - LOG_R * 0.5 || y > hy1 + LOG_R * 0.5) continue;
      segs = segs.flatMap(([s0, s1]) => [[s0, Math.min(s1, h0)], [Math.max(s0, h1), s1]]).filter(([s0, s1]) => s1 - s0 > 0.05);
    }
    for (const [s0, s1] of segs) {
      const a = along === "x" ? V(s0, y, fixed) : V(fixed, y, s0);
      const b = along === "x" ? V(s1, y, fixed) : V(fixed, y, s1);
      P.add(T("logs"), rod(a, b, LOG_R, 10));
      // the chinking: pale mortar pressed into the gap over each log
      const len = s1 - s0, mid = (s0 + s1) / 2, cy = y + COURSE / 2, cw = 0.045, cd = LOG_R * 1.15;
      if (y + COURSE < top) P.add(T("chink"), along === "x" ? box(len, cw, cd, mid, cy, fixed) : box(cd, cw, len, fixed, cy, mid));
      // the saw-cut ends where the logs cross at the corners: lighter end grain
      for (const e of [s0, s1])
        if (e === a0 || e === a1) {
          const sg = e === a0 ? -1 : 1;
          P.add("sawn", along === "x" ? at(sawnEnd(LOG_R, sg, e + y * 3.7 + fixed), e + sg * 0.004, y, fixed) : at(sawnEnd(LOG_R, sg, e + y * 3.7 + fixed), fixed, y, e + sg * 0.004, -H));
        }
    }
  }
}

function buildCabin(P) {
  const { x0, x1, z0, z1, h, eave } = CABIN, cz = (z0 + z1) / 2, over = 0.28;
  const wall = (along, fixed, a0, a1, y0, holes) => courses(a0, a1, y0, eave + 0.1, holes, (p, q, y) => {
    const X = along === "x";
    // (the top log stops at the corner: run on, it came up through the porch's roof)
    if (!X && y + LOG_R > 3.05) { if (p === a0) a0 = p = z0 - 0.03; if (q === a1) a1 = q = z1 - 0.012; }
    P.add(T("logs"), timber(X ? V(p, y, fixed) : V(fixed, y, p), X ? V(q, y, fixed) : V(fixed, y, q), LOG_R, CUT));
    P.add(T("chink"), X ? box(q - p, 0.06, 0.18, (p + q) / 2, y + COURSE / 2, fixed) : box(0.18, 0.06, q - p, fixed, y + COURSE / 2, (p + q) / 2));
    for (const [e, sg] of [[p, -1], [q, 1]]) if (e === a0 || e === a1) P.add("sawn", X ? at(sawnEnd(LOG_R, sg, e + y * 3.7 + fixed), e + sg * 0.004, y, fixed) : at(sawnEnd(LOG_R, sg, e + y * 3.7 + fixed), fixed, y, e + sg * 0.004, -H));
  });
  wall("x", z1 - LOG_R, x0 - over, x1 + over, LOG_R, [DOOR, ...WINDOWS.front]);
  wall("x", z0 + LOG_R, x0 - over, x1 + over, LOG_R, WINDOWS.back);
  wall("z", x0 + LOG_R, z0 - over, z1 + over, LOG_R + COURSE / 2, WINDOWS.left);
  wall("z", x1 - LOG_R, z0 - over, z1 + over, LOG_R + COURSE / 2, WINDOWS.right);
  for (const x of [x0 + LOG_R, x1 - LOG_R]) gable((p, q, y) => { P.add(T("logs"), timber(V(x, y, p), V(x, y, q), LOG_R, CUT)); P.add(T("chink"), box(0.18, 0.06, q - p, x, y + COURSE / 2, (p + q) / 2)); });
  // a footing of field stone all round
  for (const z of [z0 + 0.02, z1 - 0.02]) for (let x = x0; x < x1; ) { const w = 0.3 + toneRand() * 0.35; if (Math.abs(x + w / 2) > 0.8 || z < cz) P.add(T("stone"), at(boulder(w * 1.16, 0.3, 0.42, x * 5.3 + z, z > cz ? 5 : 2), x + w / 2, 0.05, z)); x += w; }
  for (const x of [x0 + 0.02, x1 - 0.02]) for (let z = z0; z < z1; ) { const w = 0.3 + toneRand() * 0.35; P.add(T("stone"), at(boulder(0.42, 0.42, w * 1.16, z * 5.3 + x, 2), x, 0.08, z + w / 2)); z += w; }
  // the roof: standing-seam steel, its ridge cap, rafter tails under the eaves
  const pitch = Math.atan2(h - eave, (z1 - z0) / 2), run = (z1 - z0) / 2 + 0.55, len = run / Math.cos(pitch), W = x1 - x0 + 1.1;
  for (const s of [1, -1]) {
    const zc = cz + (s * run) / 2, yc = h + 0.1 - (run / 2) * Math.tan(pitch);
    P.add("roof", at(box(W, 0.06, len, 0, 0, 0), 0, yc, zc, 0, s * pitch));
    for (let x = -W / 2 + 0.02; x <= W / 2; x += 0.42) P.add("roof", at(upward(box(0.028, 0.05, len, 0, 0.05, 0)), x, yc, zc, 0, s * pitch));
    const ze = cz + s * run, ye = h + 0.1 - run * Math.tan(pitch);
    P.add("trim", box(W + 0.02, 0.22, 0.04, 0, ye - 0.08, ze));
    if (s < 0) for (let x = x0 - 0.3; x <= x1 + 0.31; x += 0.68) P.add(T("logs"), rod(V(x, ye - 0.15, ze - s * 0.03), V(x, ye - 0.15 + 0.62 * Math.tan(pitch), ze - s * 0.65), 0.055, 8));
    for (const sx of [-1, 1]) P.add("trim", beam(V(sx * W / 2, ye - 0.09, ze), V(sx * W / 2, h + 0.04, cz), 0.04, 0.22));
  }
  // (its cap, folded over both slopes: laid flat, its edge caught every light as a pale bar)
  for (const s of [1, -1]) P.add("roof", at(box(W + 0.02, 0.012, 0.26, 0, 0, 0), 0, h + 0.175 - 0.11 * Math.tan(pitch), cz + s * 0.11, 0, s * pitch));
  for (const [y, z] of [[h - 0.12, cz], [eave + 0.05, z0 + 0.15], [eave + 0.05, z1 - 0.15]]) P.add(T("logs"), timber(V(-W / 2 + 0.06, y, z), V(W / 2 - 0.06, y, z), 0.14, CUT));
  // the chimney: field stone up through the back slope, a slab on top, two pots
  P.add(T("stone"), box(0.96, 5.0, 0.44, 0, 5.95, -9.0));
  stones(-0.55, 0.55, 4.15, 8.45, -9.25, -8.55, (g) => P.add(T("stone"), g));
  P.add(T("stone"), rbox(1.3, 0.1, 0.92, 0.03, 0, 8.5, -8.9));
  for (const x of [-0.24, 0.24]) P.add("pot", cyl(0.13, 0.11, 0.34, x, 8.55, -8.9, 16));
  // casings outside
  const zf = z1, dw = DOOR[1], dh = DOOR[3];
  for (const s of [-1, 1]) P.add("trim", box(0.16, dh + 0.06, 0.06, s * (dw + 0.08), dh / 2, zf + 0.02), box(0.05, dh, 0.36, s * dw, dh / 2, zf - 0.16));
  P.add("trim", box(2 * dw + 0.5, 0.18, 0.08, 0, dh + 0.09, zf + 0.03), box(2 * dw, 0.05, 0.36, 0, dh, zf - 0.16));
  const frame = (along, face, s, [a0, a1, y0, y1]) => {
    const w = a1 - a0, hh = y1 - y0, c = (a0 + a1) / 2, m = (y0 + y1) / 2, b = (du, dy, dd, u, y, d) => P.add("trim", along === "x" ? box(du, dy, dd, u, y, face + s * d) : box(dd, dy, du, face + s * d, y, u));
    for (const e of [a0 - 0.05, a1 + 0.05]) b(0.14, hh + 0.1, 0.06, e, m, 0.02);
    b(w + 0.4, 0.16, 0.08, c, y1 + 0.08, 0.03); b(w + 0.36, 0.06, 0.18, c, y0 - 0.03, 0.06);
  };
  for (const o of WINDOWS.front) frame("x", z1, 1, o);
  for (const o of WINDOWS.back) frame("x", z0, -1, o);
  for (const o of WINDOWS.left) frame("z", x0, -1, o);
  for (const o of WINDOWS.right) frame("z", x1, 1, o);
  // a plank shutter hung on the outer side of each front window, folded back on the logs
  for (const s of [-1, 1]) {
    const W = 0.82, y0 = 0.86, H1 = 1.43, x = s * SHUTTER.x, name = s < 0 ? "shutter" : "shutterhung", ir = s < 0 ? "shutteriron" : "dark", z = SHUTTER.z;
    for (let k = 0; k < 5; k++) P.add(name, rbox(W / 5 - 0.008, H1 - (k % 2) * 0.012, 0.026, 0.004, x + s * (W * (k + 0.5)) / 5, y0 + H1 / 2, z));
    for (const y of [y0 + 0.2, y0 + H1 - 0.2]) {
      P.add(name, rbox(W - 0.06, 0.1, 0.024, 0.004, x + (s * W) / 2, y, z + 0.025));
      P.add(ir, box(0.34, 0.03, 0.006, x + s * 0.15, y, z + 0.04), cyl(0.011, 0.011, 0.07, x - s * 0.012, y - 0.035, z + 0.03, 8));
    }
    P.add(name, at(box(Math.hypot(W - 0.12, H1 - 0.52), 0.09, 0.022, 0, 0, 0), x + (s * W) / 2, y0 + H1 / 2, z + 0.025, 0, 0, s * Math.atan2(H1 - 0.52, W - 0.12)));
  }
  // the porch: a deck of planks, log posts with braces, a rail either side of the step, its own steel roof
  const { x0: px0, x1: px1, z0: pz0, z1: pz1, y0: py0 } = PORCH;
  for (let x = px0; x < px1; x += 0.15) P.add("planks", box(0.144, 0.04, pz1 - pz0 + 0.02, x + 0.075, 0.03, (pz0 + pz1) / 2));
  const ptop = 3.05, pl = Math.hypot(pz1 - pz0 + 0.25, ptop - py0), pp = Math.atan2(ptop - py0, pz1 - pz0 + 0.25);
  P.add("roof", at(box(px1 - px0 + 0.5, 0.05, pl, 0, 0, 0), 0, (ptop + py0) / 2 + 0.05, (pz0 + pz1 + 0.25) / 2, 0, pp));
  for (let x = px0 - 0.2; x <= px1 + 0.25; x += 0.42) P.add("roof", at(upward(box(0.028, 0.045, pl, 0, 0.045, 0)), x, (ptop + py0) / 2 + 0.05, (pz0 + pz1 + 0.25) / 2, 0, pp));
  P.add("trim", box(px1 - px0 + 0.52, 0.12, 0.035, 0, py0, pz1 + 0.24));
  // (boards under the steel, seen from the deck, on three purlins)
  for (let x = px0 - 0.13; x < px1 + 0.2; x += 0.182) P.add("planks", at(box(0.176, 0.018, pl - 0.07, 0, 0, 0), x, (ptop + py0) / 2 + 0.012, (pz0 + pz1 + 0.25) / 2, 0, pp));
  const zp = pz1 - 0.12, stops = [];
  P.add(T("logs"), timber(V(px0 - 0.1, py0 - 0.1, zp), V(px1 + 0.1, py0 - 0.1, zp), 0.11, CUT));
  for (const x of [px0 + 0.15, -1.25, 1.25, px1 - 0.15]) {
    P.add(T("logs"), timber(V(x, 0, zp), V(x, py0 - 0.15, zp), 0.11, { ...CUT, r1: 0.1 }));
    P.add(T("stone"), rbox(0.36, 0.14, 0.36, 0.04, x, 0.06, zp));
    for (const s of [-1, 1]) if (Math.abs(x + s * 0.5) < px1) P.add(T("logs"), rod(V(x, py0 - 0.6, zp), V(x + s * 0.42, py0 - 0.16, zp), 0.045, 8));
    stops.push(solid(x, zp, 0.12, 0.12));
  }
  for (const s of [-1, 1]) {
    for (const y of [0.22, 0.88]) P.add(T("logs"), rod(V(s * 1.25, y, zp), V(s * (px1 - 0.15), y, zp), 0.045, 8));
    for (let x = 1.42; x < px1 - 0.25; x += 0.17) P.add(T("logs"), rod(V(s * x, 0.22, zp), V(s * x, 0.88, zp), 0.022, 7));
    stops.push(solid(s * (1.25 + px1 - 0.15) / 2, zp, (px1 - 1.4) / 2, 0.07));
  }
  buildBarrel(P, 3.95, 0.05, -1.72);
  P.add("dark", cyl(0.06, 0.05, 0.06, 0, 2.27, -1.9, 12), rod(V(0, 2.75, -2.2), V(0, 2.3, -1.9), 0.012, 6));
  P.add("bulb", cyl(0.035, 0.035, 0.07, 0, 2.2, -1.9, 10));
  P.add(T("stone"), rbox(STEP.x1 - STEP.x0, STEP.h, STEP.z1 - STEP.z0, 0.05, 0, STEP.h / 2 - 0.13, (STEP.z0 + STEP.z1) / 2 + 0.24));
  return stops;
}

/** The rain barrel at the end of the porch: two and twenty staves bent round a
 *  bellied middle, a head let in below their ends, six iron hoops. */
function buildBarrel(P, x, y, z) {
  const H0 = 0.84, N = 22, R = (h) => 0.283 + 0.052 * (1 - (2 * h / H0 - 1) ** 2), h1 = (i) => { const s = Math.sin(i * 53.1 + 2) * 43758.5453; return s - Math.floor(s); };
  for (let k = 0; k < N; k++) {
    const a0 = (k / N) * Math.PI * 2, wide = (Math.PI * 2) / N - 0.012, out = (h1(k) - 0.5) * 0.003, g = new THREE.BoxGeometry(1, H0 - 0.004 * h1(k + 30), 1, 3, 8, 1), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) { const yy = q.getY(i) + H0 / 2, a = a0 + q.getX(i) * wide, r = R(yy) + out - (0.5 - q.getZ(i)) * 0.024 - (Math.abs(q.getX(i)) > 0.4 && q.getZ(i) > 0 ? 0.002 : 0); q.setXYZ(i, Math.sin(a) * r, yy, Math.cos(a) * r); }
    g.computeVertexNormals();
    P.add("barrel", at(g, x, y, z));
  }
  for (const [yy, s] of [[H0 - 0.042, 1], [0.05, -1]]) {
    P.add("barrel", at(new THREE.CylinderGeometry(0.272, 0.272, 0.012, 28), x, y + yy - 0.006, z)); // (seen in the joints)
    for (let k = 0; k < 6; k++) { // each cut to the round
      const r = 0.27, a = (k - 3) * 0.09 + 0.0015, b = a + 0.087, p = [], w = (c) => Math.sqrt(Math.max(0, r * r - c * c));
      for (let i = 0; i <= 6; i++) { const c = a + ((b - a) * i) / 6; p.push([w(c), c]); }
      for (let i = 6; i >= 0; i--) { const c = a + ((b - a) * i) / 6; p.push([-w(c), c]); }
      P.add("barrel", at(extrude(p, 0.02).rotateX(-H), x, y + yy + 0.004, z, 0.5));
    }
  }
  for (const [yy, w] of [[0.022, 0.036], [0.125, 0.03], [0.25, 0.03], [0.59, 0.03], [0.715, 0.03], [0.817, 0.036]]) {
    const o = 0.0035, p = [[R(yy - w / 2) - 0.004, yy - w / 2], [R(yy - w / 2) + o, yy - w / 2 + 0.001], [R(yy) + o, yy], [R(yy + w / 2) + o, yy + w / 2 - 0.001], [R(yy + w / 2) - 0.004, yy + w / 2]].map((v) => new THREE.Vector2(...v));
    P.add("hoop", at(new THREE.LatheGeometry(p, 44), x, y, z));
    for (const e of [-0.012, 0.012]) P.add("hoop", at(new THREE.SphereGeometry(0.006, 7, 4), x + Math.sin(yy * 9 + e * 3) * (R(yy) + 0.003), y + yy + e * 0.6, z + Math.cos(yy * 9 + e * 3) * (R(yy) + 0.003)));
  }
  P.add("barrel", at(cyl(0.02, 0.016, 0.03, 0, 0, 0, 12), x + Math.sin(0.72) * (R(0.42) + 0.006), y + 0.42, z + Math.cos(0.72) * (R(0.42) + 0.006), 0.72, H)); // the bung
}

/** A cord of split wood, its pieces lying along x with their ends out: the
 *  face of it is parted into wedges that fit against each other, as they come
 *  to when they are stacked and settle. Some keep their bark, each is cut to
 *  its own length, and the top is as it was left. */
function cord(P, x, z0, z1, y0, y1) {
  let s = 1777 + Math.round(x * 100); const R = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  const W = FINE ? 0.135 : 0.165, HT = W * 0.82, sites = [];
  for (let j = 0, y = y0 + HT * 0.45; y < y1; y += HT, j++) for (let z = z0 + W * (j % 2 ? 0.5 : 0); z <= z1; z += W) {
    const p = [z + (R() - 0.5) * W * 0.75, y + (R() - 0.5) * HT * 0.7, R() < 0.16 ? 0.78 : 1];
    if (p[1] < y1 - 0.05 - 0.1 * Math.abs(Math.sin(z * 2.7 + x)) - 0.05 * R()) sites.push(p);
  }
  for (const [cz, cy, own] of sites) {
    // (its outline: a rough round, cut back halfway to every piece beside it)
    let poly = Array.from({ length: 9 }, (_, k) => { const a = (k / 9) * 6.283 + cz * 9, r = W * 0.86; return [cz + Math.cos(a) * r, Math.max(y0, cy + Math.sin(a) * r)]; });
    for (const [oz, oy] of sites) {
      const dz = oz - cz, dy = oy - cy, dd = dz * dz + dy * dy; if (!dd || dd > W * W * 6) continue;
      const gap = Math.sqrt(dd) * 0.5 - 0.0035, l = Math.sqrt(dd), f = ([z, y]) => ((z - cz) * dz + (y - cy) * dy) / l - gap, out = [];
      poly.forEach((p, k) => { const q = poly[(k + 1) % poly.length], a = f(p), b = f(q); if (a <= 0) out.push(p); if (a * b < 0) { const t = a / (a - b); out.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); } });
      poly = out; if (poly.length < 3) break;
    }
    if (poly.length < 3) continue;
    poly = poly.filter((p, k) => { const q = poly[(k + 1) % poly.length]; return Math.hypot(p[0] - q[0], p[1] - q[1]) > 0.012; }); if (poly.length < 3) continue;
    const n = poly.length, half = 0.26 + 0.05 * R(), off = x + (R() - 0.5) * 0.07, tilt = (R() - 0.5) * 0.05, steps = FINE ? 4 : 1, bark = R() < 0.42 ? Math.floor(R() * n) : -9, wide = R() < 0.5 ? 1 : 2;
    const at3 = (k, i) => { const u = (i / steps) * 2 - 1, [z, y] = poly[k % n], w = i > 0 && i < steps ? 0.94 + 0.1 * R() : 0.97 + 0.03 * R(); return [off + u * half, cy + (y - cy) * w, cz + (z - cz) * w + tilt * u * half]; };
    const ring = Array.from({ length: n }, (_, k) => Array.from({ length: steps + 1 }, (_, i) => at3(k, i))), wood = [], skin = [];
    for (let k = 0; k < n; k++) for (let i = 0; i < steps; i++) { const a = ring[k][i], b = ring[(k + 1) % n][i], c = ring[(k + 1) % n][i + 1], d = ring[k][i + 1]; ((k - bark + n) % n < wide && bark >= 0 ? skin : wood).push(...a, ...b, ...c, ...a, ...c, ...d); }
    for (const [i, o] of [[0, 1], [steps, 0]]) for (let k = 1; k + 1 < n; k++) { const a = ring[0][i], b = ring[k][i], c = ring[k + 1][i]; wood.push(...a, ...(o ? c : b), ...(o ? b : c)); }
    const made = (v) => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); g.computeVertexNormals(); return g; };
    const nm = made(wood); { // (which way round the outline ran: its faces look out)
      const q = nm.attributes.position, m = nm.attributes.normal; if ((q.getY(0) - cy) * m.getY(0) + (q.getZ(0) - cz) * m.getZ(0) < 0) { for (const v of [wood, skin]) for (let i = 0; i < v.length; i += 9) for (let c = 0; c < 3; c++) [v[i + 3 + c], v[i + 6 + c]] = [v[i + 6 + c], v[i + 3 + c]]; }
    }
    P.add((own < 1 ? "logs" : "split") + Math.floor(R() * TONES), made(wood)); if (skin.length) P.add("bark" + Math.floor(R() * TONES), made(skin));
  }
}

function buildWoodpile(P, rand) {
  const { x0, x1, z0, z1, h } = WOODPILE, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
  // split firewood in two rows, ends out, on two rails, under a lean-to roof
  for (const rx of [x0 + 0.33, x1 - 0.33])
    for (let layer = 0; layer < 8; layer++) {
      const y = 0.17 + layer * 0.135;
      for (let z = z0 + 0.12 + (layer % 2) * 0.07; z < z1 - 0.08; z += 0.15) {
        for (let k = 0; k < 6; k++) rand(); T(""); // (what stood here first drew these: all that is strewn after it stays where it was)
      }
    }
  for (const rx of [x0 + 0.33, x1 - 0.33]) cord(P, rx, z0 + 0.06, z1 - 0.06, 0.17, h - 0.02);
  for (const x of [x0 + 0.33, x1 - 0.33]) for (const z of [z0 + 0.3, z1 - 0.3]) P.add(T("logs"), box(0.62, 0.1, 0.1, x, 0.05, z));
  for (const z of [z0 + 0.3, z1 - 0.3]) P.add(T("logs"), box(0.09, 0.1, z1 - z0 - 0.1, x0 + 0.33, 0.12, cz, 0), box(0.09, 0.1, z1 - z0 - 0.1, x1 - 0.33, 0.12, cz));
  for (const [x, top] of [[x0 + 0.05, h + 0.05], [x1 - 0.05, h + 0.3]])
    for (const z of [z0 + 0.05, z1 - 0.05]) P.add(T("logs"), box(0.09, top, 0.09, x, top / 2, z));
  P.add("roof", at(box(x1 - x0 + 0.5, 0.04, z1 - z0 + 0.4, 0, 0, 0), cx, h + 0.22, cz, 0, 0, 0.17));
  return [solid(cx, cz, (x1 - x0) / 2 + 0.05, (z1 - z0) / 2 + 0.05)];
}

function buildStump(P, rand) {
  const { x, z, r, h } = CHOPPING;
  {
    const g = new THREE.CylinderGeometry(r, r + 0.03, h, FINE ? 56 : 24, FINE ? 8 : 1, true), q = g.attributes.position; // (never quite round, flaring to where the roots were)
    for (let i = 0; i < q.count; i++) { const a = Math.atan2(q.getZ(i), q.getX(i)), s = 1 + 0.022 * Math.sin(a * 3 + 1) + 0.014 * Math.sin(a * 5 + 2.2) + 0.008 * Math.sin(a * 11 + q.getY(i) * 5); q.setX(i, q.getX(i) * s); q.setZ(i, q.getZ(i) * s); }
    g.computeVertexNormals(); P.add(T("bark"), g.translate(x, h / 2, z));
    const e = sawnEnd(r, 1, 0.614, 56).rotateZ(H), k = e.attributes.position;
    for (let i = 0; i < k.count; i++) { const a = Math.atan2(k.getZ(i), k.getX(i)), s = 1 + 0.022 * Math.sin(a * 3 + 1) + 0.014 * Math.sin(a * 5 + 2.2) + 0.008 * Math.sin(a * 11 + h * 2.5); if (Math.hypot(k.getX(i), k.getZ(i)) > r / 2) { k.setX(i, k.getX(i) * s); k.setZ(i, k.getZ(i) * s); } }
    P.add("sawn", e.translate(x, h, z));
  }
  // (the axe in it: yard.js)
  // a few split pieces lying about
  for (let k = 0; k < 4; k++) {
    const a = rand() * 6.28, d = r + 0.2 + rand() * 0.35;
    P.add(T("split"), at(flat(rod(V(-0.17, 0, 0), V(0.17, 0, 0), 0.06, 5)), x + Math.cos(a) * d, 0.05, z + Math.sin(a) * d, rand() * 6.28, rand() * 6));
  }
  return roundSolid(x, z, r + 0.06);
}

function buildRailway(P) {
  const zc = RAIL.z, half = RAIL.gauge / 2 + 0.036;
  // the bed: crushed stone in a trapezoid, the sleepers half sunk in it
  // (the stone packed up to the sleepers' shoulders, uneven, its edge ragged)
  const rnd = (i) => { const s = Math.sin(i * 78.233 + 4.1) * 43758.5453; return s - Math.floor(s); }, { x0, x1 } = CROSSING;
  const over = (x) => x > x0 - 0.12 && x < x1 + 0.12, TOP = 0.148;
  {
    const zs = [-2.35, -1.72, -1.48, -1.3, -0.95, -0.6, -0.2, 0.2, 0.6, 0.95, 1.3, 1.48, 1.72, 2.35], xs = [];
    for (let x = -60; x < 60.01; x += Math.abs(x) < 15.9 ? 0.2 : 1) xs.push(x);
    const p = [], id = [];
    xs.forEach((x, i) => zs.forEach((z, j) => {
      const e = Math.abs(z), n = vnoise(x * 2.3, z * 3.1, 11) - 0.5, wide = 0.22 * (vnoise(x * 0.9, Math.sign(z) * 9, 5) - 0.5);
      p.push(x, e > 2 ? 0.006 : e > 1.7 ? 0.022 + n * 0.02 : e > 1.4 ? 0.085 + n * 0.05 : TOP + n * 0.035, zc + z + (e > 1.4 ? Math.sign(z) * wide : 0));
      if (i && j) { const a = (i - 1) * zs.length + j - 1, b = a + 1, c = a + zs.length, d = c + 1; id.push(a, b, c, b, d, c); }
    }));
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array((p.length / 3) * 2), 2)); g.setIndex(id); g.computeVertexNormals();
    P.add("ballast", g);
  }
  // the loose stones on it, thick where the walk comes close and thinning away
  for (let k = 0, n = PHONE ? 1300 : 3400; k < n; k++) {
    const side = k % 2 ? 1 : -1, x = side > 0 ? x1 + 0.1 + rnd(k) ** 1.7 * 13 : x0 - 0.1 - rnd(k) ** 1.7 * 13, z = (rnd(k + 0.3) * 2 - 1) * (rnd(k + 0.9) < 0.16 ? 2.45 : 1.66);
    const tie = Math.abs(((x + 59.7) / 0.62 + 0.5) % 1 - 0.5) * 0.62 < 0.125 && Math.abs(z) < 1.3;
    if (tie && rnd(k + 0.7) > 0.07) continue;
    if (Math.abs(Math.abs(z) - half) < 0.09) continue; // (under the rails)
    const s = 0.019 + 0.021 * rnd(k + 0.1), g = new THREE.IcosahedronGeometry(s, 0), q = g.attributes.position, seen = {};
    for (let i = 0; i < q.count; i++) { // broken, not rolled: each corner pushed its own way
      const key = `${q.getX(i).toFixed(4)},${q.getY(i).toFixed(4)},${q.getZ(i).toFixed(4)}`, m = (seen[key] ??= 0.72 + 0.5 * rnd(k * 3.7 + Object.keys(seen).length));
      q.setXYZ(i, q.getX(i) * m * 1.2, q.getY(i) * m * 0.85, q.getZ(i) * m);
    }
    g.computeVertexNormals();
    const e = Math.abs(z), y = tie ? 0.18 : e < 1.3 ? TOP : TOP * Math.max(0.06, 1 - (e - 1.3) / 0.42);
    P.add("crush" + (k % TONES), at(g, x, y + s * 0.3, zc + z, rnd(k + 0.5) * 6.28, rnd(k + 0.6) * 1.2, 0));
  }
  // the sleepers: hewn timber, no two quite alike or quite square to the rails
  for (let x = -59.7, k = 0; x < 60; x += 0.62, k++) {
    const w = 0.215 + 0.04 * rnd(k), l = 2.52 + 0.14 * rnd(k + 0.2), y = 0.112 + 0.012 * rnd(k + 0.4), near = Math.abs(x) < 16;
    P.add("sleeper" + Math.floor(rnd(k + 0.8) * TONES), near ? rbox(w, 0.14, l, 0.012, x, y, zc + (rnd(k + 0.6) - 0.5) * 0.08, (rnd(k + 0.5) - 0.5) * 0.05, 0, 0, 1) : box(w, 0.14, l, x, y, zc));
    if (!near || over(x)) continue;
    // what holds the rails down: a plate under each, spikes through its corners
    for (const s of [-1, 1]) {
      const z = zc + s * half;
      P.add("dark", box(0.18, 0.01, 0.3, x, y + 0.073, z));
      for (const [dx, dz] of [[-0.055, -0.082], [0.055, 0.082], [0.05, -0.082], [-0.05, 0.082]]) {
        if (rnd(k + dx * 31 + dz * 17 + s) < 0.12) continue; // (one worked out years ago)
        P.add("rail", box(0.018, 0.03 + 0.012 * rnd(k + dx + s), 0.018, x + dx, 0.202, z + dz), box(0.03, 0.011, 0.04, x + dx, 0.216, z + dz - Math.sign(dz) * 0.009, 0, 0.12 * Math.sign(dz)));
      }
    }
  }
  // the rails: foot, web and head
  for (const s of [-1, 1]) {
    const z = zc + s * half;
    // (rolled steel: a foot that slopes up to the web, a head with a crown)
    const p = [[0.07, 0.187], [0.07, 0.194], [0.022, 0.206], [0.009, 0.216], [0.009, 0.247], [0.017, 0.255], [0.035, 0.26], [0.036, 0.284], [0.031, 0.291], [0.018, 0.2945], [0, 0.295]];
    const ring = [...p, ...p.slice(0, -1).reverse().map(([a, b]) => [-a, b])];
    P.add("rail", at(extrude(ring, 120), 0, 0, z, H));
    // the joints: two lengths butted together, held by a bar and four bolts a side
    for (const x of [-9.42, 4.84, 15.1]) {
      P.add("dark", box(0.006, 0.05, 0.0745, x + s * 0.31, 0.2715, z));
      for (const e of [-1, 1]) {
        P.add("rail", box(0.6, 0.036, 0.013, x + s * 0.31, 0.2315, z + e * 0.0165));
        for (let b = 0; b < 4; b++) P.add("rail", at(cyl(0.0125, 0.0125, 0.012, 0, 0, 0, 6), x + s * 0.31 + (b - 1.5) * 0.14, 0.2315, z + e * 0.028, 0, H));
      }
    }
  }
  // the plank crossing: planks along the track, flush with the rail heads,
  // a gap for the flanges inside each rail
  const cx = (x0 + x1) / 2, w = x1 - x0;
  const planks = [-1.42, -1.18, -0.52, -0.26, 0, 0.26, 0.52, 1.18, 1.42];
  for (const dz of planks) P.add("planks", box(w, 0.07, 0.22, cx, 0.255, zc + dz));
  // a crossbuck on its post on the walker's right as they come to the track
  const bx = x0 - 0.9, bz = zc - 2.2;
  P.add(T("logs"), box(0.1, 2.9, 0.1, bx, 1.45, bz));
  // (the two boards one in front of the other, each lettered on the face the
  // walker sees: RAILROAD rising to the right, CROSSING falling)
  for (const [word, r, zb] of [["RAILROAD", -0.6, bz - 0.085], ["CROSSING", 0.6, bz - 0.06]]) {
    P.add("sign", at(box(1.2, 0.22, 0.02, 0, 0, 0), bx, 2.45, zb, 0, 0, r));
    // (the word on the board behind is parted, clear of the one in front)
    for (const [t, w, x] of word === "CROSSING" ? [["CROSS", 0.44, -0.38], ["ING", 0.4, 0.4]] : [[word, 1.2, 0]]) P.add("decal", at(sign(w, 0.22, "#89867c", "#0c0c0c", [[t, 0.74]], null).translate(x, 0, 0).rotateY(Math.PI).rotateZ(r), bx, 2.45, zb - 0.014));
  }
  for (const [dx, dy] of [[0.035, 0.03], [-0.035, -0.03]]) {
    P.add("dark", at(cyl(0.012, 0.012, 0.012, 0, 0, 0, 8), bx + dx, 2.45 + dy, bz - 0.1, 0, H)); // its bolts
  }
  return [
    runSolid([-60, zc], [x0 - 0.9, zc], 0.9),
    runSolid([x1 + 0.9, zc], [60, zc], 0.9),
    solid(bx, bz, 0.08, 0.08),
  ];
}

function buildFire(P, rand) {
  const { x, z, r } = FIRE_AT;
  // a ring of rounded stones, the ash bed inside, a few logs leaned together
  const n = 11;
  for (let k = 0; k < n; k++) {
    // (the draws stay, so everything built after the ring is where it was)
    rand(), rand(), rand(), rand();
  }
  // (the wood and the coals: fire.js)
  // (the ring itself is a scan: yard.js)
  P.add("ringstone", at(boulder(0.24, 0.17, 0.2, 77, 7), x - 0.95, 0.04, z - 0.35, 0.8)); // one that was left over
  return roundSolid(x, z, r + 0.04);
}

function buildLog(P, L) {
  const rr = L.h / 2;
  P.group(L.x, L.z, L.ry, (p) => {
    p.add("logbark", at(barkLog(L.w, rr, L.x * 7.1), 0, rr, 0));
    for (const s of [-1, 1]) {
      // the sawn ends: pale wood in rings, a dark rim of bark
      // (an old seat log: its ends weathered grey, checked in radial cracks)
      p.add("sawn", at(sawnEnd(rr * 0.97, s, L.x + s * 3.3, 40), (s * L.w) / 2 + s * 0.004, rr, 0));
    }
    p.add(T("bark"), rod(V(0.4, rr + 0.12, 0.05), V(0.5, rr + 0.3, 0.12), 0.03, 6)); // a sawn-off branch
  });
  return [solidLocal(L.x, L.z, L.ry, -L.w / 2 - 0.03, L.w / 2 + 0.03, -L.d / 2 - 0.03, L.d / 2 + 0.03)];
}


/** One spruce bough: a flat, tapering spray of needles from the trunk out,
 *  drooping by `droop`, turned to `az` round the trunk. */
function bough(len, wide, droop, az, x, y, z) {
  const g = new THREE.CylinderGeometry(0.015, wide, len, 6, 3);
  g.translate(0, len / 2, 0).scale(1, 1, 0.28);
  // the spray sags along its length and lifts again at the tip
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const t = p.getY(i) / len;
    p.setZ(i, p.getZ(i) + Math.sin(t * Math.PI) * len * 0.07 - t * t * len * 0.04);
  }
  g.computeVertexNormals();
  g.rotateX(H + droop).rotateY(az).translate(x, y, z);
  return g;
}

function buildPines(P, rand) {
  // Engelmann spruce: a straight grey trunk, whorls of drooping boughs from
  // near the ground to a narrow spire, every whorl a little different
  const out = [];
  for (const [x, z, r, h] of PINES) {
    const trunkR = 0.14 + r * 0.05, base = 0.5 + rand() * 0.9, top = h + 0.4;
    P.add(T("bark"), cyl(trunkR, 0.03, top, x, 0, z, 10));
    let az0 = rand() * 6.28;
    for (let y = base; y < h - 0.3; y += 0.32 + rand() * 0.12) {
      const t = (y - base) / (h - base), R = (r * Math.pow(1 - t, 0.9) + 0.25) * (0.85 + rand() * 0.3);
      const n = t > 0.8 ? 4 : 6 + Math.floor(rand() * 2);
      az0 += 0.6 + rand() * 0.4;
      for (let k = 0; k < n; k++) {
        const az = az0 + (k / n) * 6.28 + (rand() - 0.5) * 0.5, len = R * (0.75 + rand() * 0.35);
        P.add(T("needles"), bough(len, Math.min(0.55, 0.16 + len * 0.18), 0.25 + (1 - t) * 0.35 + rand() * 0.15, az, x, y, z));
      }
    }
    P.add(T("needles"), cyl(0.22, 0.0, 1.2, x, h - 0.5, z, 6)); // the leader
    // dead stubs on the bare trunk below the lowest boughs
    for (let y = 0.4; y < base; y += 0.25) P.add(T("bark"), rod(V(x, y, z), V(x + Math.cos(y * 9) * 0.35, y - 0.08, z + Math.sin(y * 9) * 0.35), 0.015, 4));
    out.push(...roundSolid(x, z, (r + 0.25) * 1.3)); // the low boughs reach to the ground: no walking in under them
  }
  return out;
}

function buildShore(P, rand) {
  // the water, a band of shingle where it meets the grass, a few boulders
  const { x0, x1, z0, z1 } = LAKE;
  if (DAY) P.add("water", box(800, 0.02, 170, 0, -0.01, z1 + 85)); // past the ground's end, out to the far shore (by night: lake.js)
  for (let k = 0; k < 150; k++) {
    const x = -24 + rand() * 48, z = z0 - 1.4 + rand() * 1.6, s = 0.06 + rand() * 0.14;
    P.add(T("stone"), rbox(s * 1.4, s * 0.6, s, s * 0.3, x, s * 0.2, z, rand() * 6, 0, 0, 1));
  }
  const out = [solid(0, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2)];
  for (const [x, z, s] of [[-3.2, 24.6, 0.7], [7.8, 25.0, 0.9], [-9.5, 25.4, 1.1], [13, 24.8, 0.6]]) {
    const ry = rand() * 3;
    P.add(T("stone"), at(boulder(s * 1.6, s * 1.05, s * 1.15, x * 3.1 + z), x, s * 0.13, z, ry));
    out.push(solid(x, z, s * 0.8, s * 0.55, ry));
  }
  return out;
}

function buildFar(P, rand) {
  // the far shore: a black line of forest across the water; behind it a
  // nearer forested ridge, and the range standing up behind that
  const zf = 210, pts = [[-400, 0]];
  if (DAY) for (let x = -400; x <= 400; x += 2.2) pts.push([x, 7 + rand() * 5 + (rand() < 0.3 ? 5 + rand() * 4 : 0)]);
  // (each a spruce of its own size, foot to tip, some standing over the rest)
  else for (let x = -400; x < 400; ) { const w = 1.3 + rand() * 1.5, h = (1.6 + rand() * 1.7) * (0.75 + 0.5 * Math.sin(x * 0.021 + 1) ** 2); /* (what is under the real ones: plantTrees) */ pts.push([x, h * 0.42], [x + w * 0.3, h * 0.72], [x + w * 0.5, h], [x + w * 0.7, h * 0.7]); x += w; }
  pts.push([400, 0]);
  P.add("farTrees", at(extrude(pts, 4), 0, 0, zf));
  // (and round both ends of the lake, where the range's foot stands clear of the water)
  if (!DAY) for (const s of [-1, 1]) { const line = [[-120, 0]]; for (let u = -120; u < 120; ) { const w = 2 + rand() * 3, h = 4.6 + rand() * 1.6; line.push([u, h * 0.86], [u + w * 0.5, h]); u += w; } line.push([120, 0]); P.add("farTrees", at(extrude(line, 4), s * 236, 0, 118, s * H)); }
  // the forest behind the house and to either side: black, tree by tree, so no
  // sky shows between the trunks at the height of his eye (only behind him: from
  // the rails round to the lake the real hills stand there, night.js)
  if (!DAY) for (const [r0, h0, lift] of [[66, 13, 0], [92, 17, 2]]) for (let k = 0; k < 11; k++) {
    const a = Math.PI * (0.61 + (k / 10) * 0.78), w = r0 * 0.34, line = [[-w / 2, 0]];
    for (let x = -w / 2; x < w / 2; ) { const s = 1.6 + rand() * 2.2, h = h0 * (0.22 + rand() * 0.24); line.push([x, h * 0.7], [x + s * 0.3, h * 0.85], [x + s * 0.5, h], [x + s * 0.7, h * 0.84]); x += s; }
    line.push([w / 2, 0]);
    const g = extrude(line, 0.2), n = g.attributes.normal; for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, 0, -1);
    P.add("backTrees", at(g, Math.sin(a) * r0, -0.2, 6 + Math.cos(a) * r0, a));
  }
  const range = (z, w, step, h0, amp, seed, bucket) => {
    const r = [[-w, 0]];
    for (let x = -w; x <= w; x += step) {
      let y = h0;
      for (let o = 0, f = 0.0035, a = amp; o < 5; o++, f *= 2.1, a *= 0.48) y += a * Math.sin(x * f + seed * (o + 1.7)) * Math.sin(x * f * 0.37 + seed);
      r.push([x, Math.max(h0 * 0.3, y + rand() * step * 0.15)]);
    }
    r.push([w, 0]);
    P.add(bucket, at(extrude(r, 30), 0, 0, z));
  };
  // (they stand between him and the moon: every face he sees is its dark
  //  side. Lit, the cut-out's own edges showed as white slivers)
  const dark = (g) => { const n = g.attributes.normal; for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, 0, -1); return g; };
  if (DAY) { range(430, 1200, 6, 45, 30, 1.3, "farTrees"); range(1100, 2600, 14, 150, 120, 4.1, "far"); } // (by night the real range stands there: night.js)
  for (const b of ["far", "farTrees"]) P.buckets.get(b)?.forEach(dark);
}

/** How worn the ground is at (x, z), 0 grass to 1 bare: the same places the
 *  ground's shader wears (GROUND_GLSL), so no tuft stands on the path. */
function wornAt(x, z) {
  let d = 1e3;
  for (let i = 0; i < TRAIL.length - 1; i++) {
    const [ax, az] = TRAIL[i], [bx, bz] = TRAIL[i + 1], vx = bx - ax, vz = bz - az;
    const h = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)));
    d = Math.min(d, Math.hypot(x - ax - vx * h, z - az - vz * h));
  }
  if (d < 0.52) return 1; // (the grass leans in over a trodden edge)
  for (let i = 0; i < ROAD.length - 1; i++) {
    const [ax, az] = ROAD[i], [bx, bz] = ROAD[i + 1], vx = bx - ax, vz = bz - az, h = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)));
    if (Math.hypot(x - ax - vx * h, z - az - vz * h) < 1.15) return 1;
  }
  if (Math.hypot(x - FIRE_AT.x, z - FIRE_AT.z) < 2.6) return 1;
  if (Math.hypot(x - GUITAR.x, (z - GUITAR.z + 0.5) * 0.7) < 0.75) return 1; // (trodden where he sits down to play)
  if (Math.hypot((x - 0) * 0.75, z + 0.8) < 2.0) return 1;
  if (Math.hypot(x - CHOPPING.x, z - CHOPPING.z) < 1.3) return 1;
  if (Math.abs(z - RAIL.z) < 2.0) return 1;
  if (z > SHORE_Z - 1.6) return 1;
  if (x > CABIN.x0 - 0.3 && x < CABIN.x1 + 0.3 && z > CABIN.z0 - 0.3 && z < PORCH.z1) return 1;
  if (x > WOODPILE.x0 - 0.3 && x < WOODPILE.x1 + 0.3 && z > WOODPILE.z0 - 0.3 && z < WOODPILE.z1 + 0.3) return 1;
  return 0;
}

/** What lies on the ground, piece by piece, where the walk sees it up close:
 *  cones and dead twigs under the spruces, twigs and pebbles along the path,
 *  chips and bark round the stump and the woodpile, charcoal round the ring,
 *  wet pebbles at the water, and weeds in the grass. Every piece small, so
 *  none of it stops a walker; every piece its own shade. */
function buildLitter(P) {
  const R = toneRand;
  const near = (x, z) => {
    let d = 1e3;
    for (let i = 0; i < TRAIL.length - 1; i++) {
      const [ax, az] = TRAIL[i], [bx, bz] = TRAIL[i + 1], vx = bx - ax, vz = bz - az;
      const h = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)));
      d = Math.min(d, Math.hypot(x - ax - vx * h, z - az - vz * h));
    }
    return d;
  };
  const clearOf = (x, z) => !(x > CABIN.x0 - 0.35 && x < CABIN.x1 + 0.35 && z > CABIN.z0 - 0.35 && z < CABIN.z1 + 0.1) && Math.abs(z - RAIL.z) > 1.7 && Math.hypot(x - FIRE_AT.x, z - FIRE_AT.z) > FIRE_AT.r + 0.05 && z < SHORE_Z - 0.05;
  const twig = (x, z, len, r) => {
    const a = R() * 6.28, b = (R() - 0.5) * 0.5, ca = Math.cos(a), sa = Math.sin(a);
    const y = hillAt(x, z), mid = V(x + ca * len * 0.45, y + r, z + sa * len * 0.45);
    P.add(T("twig"), rod(V(x - ca * len / 2, y + r, z - sa * len / 2), mid, r, 5, r * 0.85), rod(mid, V(x + Math.cos(a + b) * len / 2, y + r * 0.8, z + Math.sin(a + b) * len / 2), r * 0.85, 5, r * 0.5));
    if (R() < 0.4) P.add(T("twig"), rod(mid, V(mid.x + Math.cos(a + 0.7) * len * 0.3, y + r, mid.z + Math.sin(a + 0.7) * len * 0.3), r * 0.5, 4, r * 0.3));
  };
  const pebble = (bucket, x, z, s) => {
    const g = mergeVertices(new THREE.IcosahedronGeometry(s, 1).deleteAttribute("uv").deleteAttribute("normal"), s * 1e-3), q = g.attributes.position; // (smooth: water had them)
    for (let i = 0; i < 240; i++) { // (as many draws as before, so what comes after lies where it lay)
      const k = 0.8 + R() * 0.35;
      if (i < q.count) q.setXYZ(i, q.getX(i) * k * 1.25, q.getY(i) * k * 0.55, q.getZ(i) * k);
    }
    g.computeVertexNormals();
    P.add(T(bucket), at(g, x, s * 0.18, z, R() * 6.28));
  };
  // under each spruce: cones and dead twigs, thickest near the trunk
  for (const [px, pz, r] of PINES)
    for (let k = 0; k < 40; k++) {
      const a = R() * 6.28, d = 0.4 + Math.pow(R(), 0.7) * (r + 0.6), x = px + Math.cos(a) * d, z = pz + Math.sin(a) * d;
      if (!clearOf(x, z)) continue;
      if (k % 3) {
        // a spruce cone: a little spindle of scales, lying on its side
        const len = 0.05 + R() * 0.04, g = new THREE.LatheGeometry([[0, 0], [0.012, 0.005], [0.017, len * 0.4], [0.013, len * 0.8], [0, len]].map(([u, v]) => new THREE.Vector2(u, v)), 7);
        P.add(T("cone"), at(g, x, hillAt(x, z) + 0.014, z, R() * 6.28, H));
      } else twig(x, z, 0.2 + R() * 0.5, 0.006 + R() * 0.008);
    }
  // along the walk: twigs, pebbles and a few loose stones on and beside the path
  for (let k = 0; k < (PHONE ? 600 : 1400); k++) {
    const i = Math.floor(R() * (TRAIL.length - 1)), f = R(), side = (R() - 0.5) * 2;
    const x = TRAIL[i][0] + (TRAIL[i + 1][0] - TRAIL[i][0]) * f + side * (0.3 + R() * 4), z = TRAIL[i][1] + (TRAIL[i + 1][1] - TRAIL[i][1]) * f + (R() - 0.5) * 2;
    if (!clearOf(x, z)) continue;
    const d = near(x, z), u = R();
    if (u < 0.55) pebble("pebble", x, z, 0.008 + R() * R() * (d < 0.6 ? 0.03 : 0.05));
    else if (u < 0.85) twig(x, z, 0.08 + R() * 0.35, 0.003 + R() * 0.006);
    else if (d > 0.5 && R() < 0.35) pebble("stone", x, z, 0.025 + R() * 0.04); // (larger ones are scans: flora.js)
  }
  // round the stump and the woodpile: chips and curls of bark
  for (let k = 0; k < 420; k++) {
    const nearStump = k < 260, cx = nearStump ? CHOPPING.x : (WOODPILE.x0 + WOODPILE.x1) / 2 + 0.9, cz = nearStump ? CHOPPING.z : (WOODPILE.z0 + WOODPILE.z1) / 2;
    const a = R() * 6.28, d = 0.35 + Math.pow(R(), 1.5) * (nearStump ? 1.4 : 2.2), x = cx + Math.cos(a) * d * (nearStump ? 1 : 0.5), z = cz + Math.sin(a) * d;
    if (!clearOf(x, z) || (x > WOODPILE.x0 - 0.05 && x < WOODPILE.x1 + 0.05 && z > WOODPILE.z0 && z < WOODPILE.z1)) continue;
    const w = 0.02 + R() * 0.07;
    if (R() < 0.7) { // a chip: split along the grain, thick where the axe came in and feathered out, no corner like the next
      const g = box(w * 1.15, 0.005 + R() * 0.011, w * (0.3 + R() * 0.5), 0, 0, 0), q = g.attributes.position, j = (i, n) => { const v = Math.sin((i + 1) * 37.7 + n * 71.3 + k * 12.9) * 43758.5; return v - Math.floor(v); };
      for (let i = 0; i < q.count; i++) { const c = (q.getX(i) > 0 ? 1 : 0) + (q.getZ(i) > 0 ? 2 : 0), e = c & 1; q.setXYZ(i, q.getX(i) * (0.55 + 0.75 * j(c, 1)), q.getY(i) * (e ? 0.25 + 0.3 * j(c, 3) : 1), q.getZ(i) * (e ? 0.12 + 0.75 * j(c, 2) : 0.6 + 0.55 * j(c, 2)) + 0.2 * w * (j(9, 4) - 0.5) * e); }
      g.computeVertexNormals(); P.add(T("split"), at(g, x, 0.006, z, R() * 6.28, (R() - 0.5) * 0.3, (R() - 0.5) * 0.3));
    }
    else P.add(T("bark"), box(w * 1.4, 0.012, w * 0.6, x, 0.008, z, R() * 6.28, 0, (R() - 0.5) * 0.4));
  }
  // round the ring: charcoal, a half-burnt end, and the coffee pot on a stone
  for (let k = 0; k < 120; k++) {
    const a = R() * 6.28, d = FIRE_AT.r + 0.05 + Math.pow(R(), 2) * 1.3, x = FIRE_AT.x + Math.cos(a) * d, z = FIRE_AT.z + Math.sin(a) * d;
    if (Math.hypot(x - LOG.x, (z - LOG.z) * 2) < 1.2 || Math.hypot(x - LOG2.x, z - LOG2.z) < 1.0) continue;
    const w = 0.015 + R() * 0.04;
    // (a chunk broken off a burnt branch: few sharp facets, never a cube)
    const g = mergeVertices(new THREE.IcosahedronGeometry(w * 0.42, 1).deleteAttribute("uv").deleteAttribute("normal"), w * 1e-3), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) { const s = 0.72 + 0.5 * (((Math.sin(i * 12.99 + k * 78.2) * 43758.5) % 1 + 1) % 1); q.setXYZ(i, q.getX(i) * s, q.getY(i) * s, q.getZ(i) * s); }
    g.computeVertexNormals(); g.scale(1 + R() * 0.8, 0.5 + R() * 0.3, 0.7 + R() * 0.4);
    P.add(T("charcoal"), at(g, x, w * 0.15, z, R() * 6.28, R(), R()));
  }
  {
    // a blackened enamel coffee pot on the ring's stone nearest the logs
    const a = Math.atan2(LOG.z - FIRE_AT.z, LOG.x - FIRE_AT.x) + 0.55, x = FIRE_AT.x + Math.cos(a) * (FIRE_AT.r + 0.12), z = FIRE_AT.z + Math.sin(a) * (FIRE_AT.r + 0.12), y = 0.0; // on the ground by the ring
    const n = FINE ? 40 : 16, tube = (pts, r, k = 1) => { // (r: the pipe's, and k times that at its far end)
      const c = new THREE.CatmullRomCurve3(pts.map(([p, q]) => V(p, q, 0))), g = new THREE.TubeGeometry(c, FINE ? 20 : 8, r, FINE ? 12 : 6), at_ = g.attributes.position, o = V();
      for (let i = 0; i < at_.count; i++) { const u = g.attributes.uv.getX(i), m = c.getPointAt(u); o.fromBufferAttribute(at_, i).sub(m).multiplyScalar(1 + (k - 1) * u).add(m); at_.setXYZ(i, o.x, o.y, o.z); }
      return g;
    };
    // the body with its rolled foot and rim, the lid with its bead and knob, a gooseneck spout and a bowed handle
    P.add("pot", ...[
      lathe([[0, 0.004], [0.07, 0.004], [0.078, 0], [0.083, 0.004], [0.084, 0.011], [0.0835, 0.03], [0.08, 0.075], [0.073, 0.12], [0.063, 0.158], [0.055, 0.176], [0.054, 0.186], [0.058, 0.19], [0.059, 0.194], [0.056, 0.197]], n),
      lathe([[0.057, 0.196], [0.058, 0.2], [0.053, 0.205], [0.04, 0.214], [0.02, 0.221], [0.009, 0.223], [0.007, 0.229], [0.012, 0.236], [0.0125, 0.243], [0.007, 0.249], [0, 0.25]], n),
      tube([[0.07, 0.07], [0.1, 0.085], [0.118, 0.125], [0.132, 0.165], [0.15, 0.18]], 0.0155, 0.5),
      tube([[-0.052, 0.18], [-0.092, 0.184], [-0.122, 0.155], [-0.122, 0.105], [-0.1, 0.066], [-0.079, 0.06]], 0.0062),
    ].map((g) => at(g, x, y, z, 0, -a - 1.1)));
  }
  // the water's edge: wet pebbles in a band along the shore
  for (let k = 0; k < 900; k++) {
    const x = -18 + R() * 36, e = DAY ? SHORE_Z : edgeAt(x) - 0.1, z = e - 1.3 + Math.pow(R(), 0.6) * (DAY ? 1.32 : 1.75);
    pebble(z > e - 0.45 ? "wetstone" : "pebble", x, z, 0.012 + R() * R() * 0.07);
  }
  // weeds in the grass: yarrow's flat white heads, mullein's tall spikes,
  // and seed-headed stalks of grass standing over the rest
  for (let k = 0; k < 700; k++) {
    const i = Math.floor(R() * (TRAIL.length - 1)), f = R();
    const x = TRAIL[i][0] + (TRAIL[i + 1][0] - TRAIL[i][0]) * f + (R() < 0.5 ? -1 : 1) * (0.8 + Math.pow(R(), 1.4) * 12), z = TRAIL[i][1] + (TRAIL[i + 1][1] - TRAIL[i][1]) * f + (R() - 0.5) * 3;
    if (!clearOf(x, z) || wornAt(x, z)) continue;
    const u = R(), lean = V((R() - 0.5) * 0.12, 1, (R() - 0.5) * 0.12).normalize();
    if (u < 0.3) {
      const h = 0.35 + R() * 0.3, top = V(x, 0, z).addScaledVector(lean, h);
      P.add(T("stalk"), rod(V(x, 0, z), top, 0.003, 4, 0.002));
      const n = 5 + Math.floor(R() * 6), spread = 0.025 + R() * 0.025;
      for (let f = 0; f < n; f++) {
        const fa = R() * 6.28, fd = Math.sqrt(R()) * spread, fx = top.x + Math.cos(fa) * fd, fz = top.z + Math.sin(fa) * fd, fy = top.y + 0.01 - fd * 0.3;
        P.add(T("stalk"), rod(V(top.x, top.y - 0.03, top.z), V(fx, fy, fz), 0.0012, 3));
        P.add(T("yarrow"), at(new THREE.IcosahedronGeometry(0.006 + R() * 0.004, 0), fx, fy + 0.004, fz));
      }
    } else {
      const h = 0.45 + R() * 0.45, top = V(x, 0, z).addScaledVector(lean, h);
      P.add(T("stalk"), rod(V(x, 0, z), top, 0.0025, 3, 0.0015), rod(top, V(top.x + lean.x * 0.12, top.y + 0.1, top.z + lean.z * 0.12), 0.007, 4, 0.002));
    }
  }
}

/** The first metres of ground as geometry, not a pattern (solid-and-detailed.md,
 *  under a headlamp): last year's grass lying matted under this year's, low
 *  rosettes of plantain and dandelion, clover, and a few fallen leaves,
 *  densest within four metres of the walk, where the lamp shows them one by
 *  one. Every piece a few centimetres tall, so a walker goes through it. */
function buildCover(P) {
  const R = toneRand;
  const B = {};
  const put = (name, tris) => {
    const b = (B[name] ??= { p: [], n: [] });
    for (let i = 0; i < tris.length; i += 9) {
      const ax = tris[i], ay = tris[i + 1], az = tris[i + 2];
      const ux = tris[i + 3] - ax, uy = tris[i + 4] - ay, uz = tris[i + 5] - az;
      const vx = tris[i + 6] - ax, vy = tris[i + 7] - ay, vz = tris[i + 8] - az;
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      // every face turned up, its front the side seen from above
      const flip = ny < 0;
      if (flip) (nx = -nx), (ny = -ny), (nz = -nz);
      const l = Math.hypot(nx, ny, nz) || 1;
      // half the face's own normal, half up: lit as a leaf lying in grass is
      nx = (nx / l) * 0.55; ny = (ny / l) * 0.55 + 0.45; nz = (nz / l) * 0.55;
      const m = Math.hypot(nx, ny, nz);
      for (const k of flip ? [0, 6, 3] : [0, 3, 6]) b.p.push(tris[i + k], tris[i + k + 1], tris[i + k + 2]), b.n.push(nx / m, ny / m, nz / m);
    }
  };
  // a leaf: an outline that swells and narrows along its length, cupped
  // across and arched along, lying at angle a from (x, z), its base at y0
  const leaf = (name, x, z, y0, len, wid, a, lift, cup, tip = 0.5) => {
    const ca = Math.cos(a), sa = Math.sin(a), N = 4, out = [];
    const pt = (u, v) => {
      const half = wid * 0.5 * Math.pow(Math.sin(Math.PI * Math.pow(u, tip / 0.5)), 0.8);
      const w = v * half, h = y0 + lift * len * Math.sin(u * 2.4) * (1 - u * 0.6) + cup * (v * v) * wid;
      const along = u * len;
      return [x + ca * along - sa * w, h, z + sa * along + ca * w];
    };
    for (let i = 0; i < N; i++) {
      const u0 = i / N, u1 = (i + 1) / N;
      for (const [v0, v1] of [[-1, 0], [0, 1]]) {
        const A = pt(u0, v0), Bq = pt(u1, v0), C = pt(u1, v1), D = pt(u0, v1);
        out.push(...A, ...Bq, ...C, ...A, ...C, ...D);
      }
    }
    put(name, out);
  };
  // a fallen one: folded along its rib, dried into a twist, its edge let go in
  // places, on a thread of a stalk; smooth, for these are seen from a foot away
  const fallen = (name, x, z, y0, len, wid, a, lift, cup) => {
    const ca = Math.cos(a), sa = Math.sin(a), N = FINE ? 9 : 4, M = FINE ? 3 : 1, G = [], s = x * 91.7 + z * 57.3, wob = (k) => Math.sin(s * k + k * k);
    for (let i = 0; i <= N; i++) for (let j = -M; j <= M; j++) {
      const u = i / N, v = j / M, half = wid * 0.62 * Math.pow(Math.sin(Math.PI * Math.pow(u, 0.62)), 0.75) * (1 - 0.35 * u) * (1 + (Math.abs(v) > 0.9 ? 0.05 * Math.sin(u * 31 + s + j) + 0.05 * Math.sin(u * 13 + s * 2) : 0));
      const curl = lift * Math.sin(u * 2.4) * len * (1 - u * 0.5) + (cup * v * v + 0.16 * Math.abs(v) + 0.2 * wob(3) * v * u * u + 0.07 * Math.sin(u * 9 + v * 4 + s)) * wid, w = v * half;
      G.push([x + ca * u * len - sa * w, y0 + curl, z + sa * u * len + ca * w]);
    }
    const low = Math.min(...G.map((p) => p[1])); G.forEach((p) => (p[1] += y0 - low));
    const b = (B[name] ??= { p: [], n: [] }), W = 2 * M + 1, nr = G.map(() => [0, 0, 0]), T3 = [];
    for (let i = 0; i < N; i++) for (let j = 0; j < 2 * M; j++) { const q = i * W + j; T3.push([q, q + 1, q + W], [q + 1, q + W + 1, q + W]); }
    for (const t of T3) {
      const [A, C, D] = t.map((k) => G[k]), ux = C[0] - A[0], uy = C[1] - A[1], uz = C[2] - A[2], vx = D[0] - A[0], vy = D[1] - A[1], vz = D[2] - A[2];
      const n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx]; if (n[1] < 0) { n[0] *= -1; n[1] *= -1; n[2] *= -1; t.reverse(); }
      for (const k of t) for (let c = 0; c < 3; c++) nr[k][c] += n[c];
    }
    for (const t of T3) for (const k of t) { const [p, q, r] = nr[k], l = Math.hypot(p, q, r) || 1; b.p.push(...G[k]); b.n.push(p / l, q / l, r / l); }
    if (FINE) { const l = len * 0.5, e = 0.0011, tx = x - ca * l, tz = z - sa * l; put(name, [x - sa * e, G[M][1], z + ca * e, x + sa * e, G[M][1], z - ca * e, tx, y0 + 0.002 + 0.01 * Math.abs(wob(5)), tz]); }
  };
  const nearWalk = () => {
    const i = Math.floor(R() * (TRAIL.length - 1)), f = R();
    return [TRAIL[i][0] + (TRAIL[i + 1][0] - TRAIL[i][0]) * f, TRAIL[i][1] + (TRAIL[i + 1][1] - TRAIL[i][1]) * f];
  };
  const clear = (x, z) => !wornAt(x, z) && z < SHORE_Z - 1.7 && Math.abs(z - RAIL.z) > 2;
  const pick = (n) => Math.floor(R() * n);
  // matted dead grass: thin blades lying nearly flat in swirls, thousands of them
  for (let k = 0; k < (PHONE ? 3500 : 12000); k++) {
    const [cx, cz] = nearWalk(), side = R() < 0.5 ? -1 : 1, d = 0.7 + Math.pow(R(), 1.8) * 7;
    const x = cx + side * d, z = cz + (R() - 0.5) * 2.5;
    if (!clear(x, z)) continue;
    // the swirl: blades lie mostly one way in a patch, another in the next
    const a = Math.sin(x * 0.9) * 2 + Math.cos(z * 1.1) * 2 + (R() - 0.5) * 0.9, len = 0.08 + R() * 0.22, w = 0.004 + R() * 0.003;
    const ca = Math.cos(a), sa = Math.sin(a), y = 0.004 + R() * 0.03;
    put("thatch" + pick(4), [x - sa * w, y, z + ca * w, x + sa * w, y, z - ca * w, x + ca * len, y + 0.01 + R() * 0.03, z + sa * len]);
  }
  // rosettes: four to eight leaves round a centre, pressed to the ground
  for (let k = 0; k < (PHONE ? 420 : 1600); k++) {
    const [cx, cz] = nearWalk(), side = R() < 0.5 ? -1 : 1, d = 0.75 + Math.pow(R(), 2) * 6;
    const x = cx + side * d, z = cz + (R() - 0.5) * 2.5;
    if (!clear(x, z)) continue;
    const kind = R(), name = "rosette" + pick(4), n = 4 + pick(5), a0 = R() * 6.28;
    if (kind < 0.45) {
      // plantain: broad, ribbed, egg-shaped leaves
      const len = 0.05 + R() * 0.07;
      for (let j = 0; j < n; j++) leaf(name, x, z, 0.006, len * (0.7 + R() * 0.5), len * 0.55, a0 + (j / n) * 6.28 + (R() - 0.5) * 0.4, 0.25 + R() * 0.3, 0.25);
    } else if (kind < 0.75) {
      // dandelion: long narrow leaves
      const len = 0.06 + R() * 0.08;
      for (let j = 0; j < n + 2; j++) leaf(name, x, z, 0.005, len * (0.7 + R() * 0.5), len * 0.22, a0 + (j / (n + 2)) * 6.28 + (R() - 0.5) * 0.3, 0.12 + R() * 0.2, 0.1);
    } else {
      // clover: a few stems of three round leaflets, a little above the thatch
      for (let j = 0; j < 3 + pick(5); j++) {
        const sx = x + (R() - 0.5) * 0.12, sz = z + (R() - 0.5) * 0.12, h = 0.03 + R() * 0.05, b = R() * 6.28;
        for (let l = 0; l < 3; l++) leaf("clover" + pick(2), sx, sz, h, 0.014, 0.016, b + (l * 6.28) / 3, 0.15, 0.3);
      }
    }
  }
  // fallen leaves: a few, curled, from the aspens by the shore and the willow scrub
  for (let k = 0; k < (PHONE ? 900 : 1800); k++) {
    const [cx, cz] = nearWalk(), x = cx + (R() - 0.5) * 6, z = cz + (R() - 0.5) * 3;
    if (Math.abs(z - RAIL.z) < 1.6 || z > SHORE_Z - 0.1 || Math.hypot(x - FIRE_AT.x, z - FIRE_AT.z) < FIRE_AT.r + 0.1) continue;
    if (x > CABIN.x0 - 0.2 && x < CABIN.x1 + 0.2 && z > CABIN.z0 - 0.2 && z < PORCH.z1) continue;
    const len = 0.03 + R() * 0.04;
    fallen("dryleaf" + pick(4), x, z, 0.003 + R() * 0.006, len, len * (0.6 + R() * 0.3), R() * 6.28, (R() - 0.3) * 0.6, (R() - 0.3) * 0.9);
  }
  // and blown up onto the porch, lying where the wind leaves them: along the wall and in its corners
  if (!DAY) for (let k = 0; k < 150; k++) {
    const c = k % 3, sx = R() < 0.5 ? -1 : 1, x = c ? sx * (4.3 - R() * R() * 2.6) : -4.3 + R() * 8.6, z = c === 2 ? -2.12 + R() * 1.6 * R() : -2.12 + R() * R() * 0.5, len = 0.035 + R() * 0.045;
    if (Math.abs(x) < 0.85) continue;
    fallen("dryleaf" + pick(4), x, z, 0.055 + R() * 0.018, len, len * (0.6 + R() * 0.3), R() * 6.28, (R() - 0.3) * 0.8, (R() - 0.3) * 0.9);
  }
  for (const [name, b] of Object.entries(B)) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(b.p, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(b.n, 3));
    P.add(name, g);
  }
}

const GUITAR_IN = new THREE.Matrix4(); // from the place to the guitar's own measures (guitar.js)
/** The pile of logs he sits on, stacked three and two, and the guitar
 *  leaning on it, its face to the walker. */
function buildSeat(P) {
  const pile = []; // (the logs as they are cut, for what leans on them)
  P.group(LOG.x, LOG.z, LOG.ry, (p) => {
    [[-0.27, 0.13, 0.14], [0.005, 0.13, 0.135], [0.28, 0.13, 0.14], [-0.135, 0.355, 0.132], [0.14, 0.355, 0.128]].forEach(([z, y, r], i) => {
      const len = LOG.w - 0.08 - ((i * 0.37) % 1) * 0.16, dx = (((i * 0.61) % 1) - 0.5) * 0.1;
      const g = at(barkLog(len, r, i * 5.3 + 2, 40, 16), dx, y, z); pile.push(...g.attributes.position.array); p.add("logbark", g);
      for (const s of [-1, 1]) {
        p.add("sawn", at(sawnEnd(r * 1.02, s, i * 5.3 + s, 32), dx + (s * len) / 2 + s * 0.006, y, z));
      }
    });
  });
  const names = { top: "gtop", back: "gback", binding: "binding", dark: "char", board: "gboard", neck: "gneck", fret: "fret", string: "string" };
  // (its back against the pile: tipped until it lies on the lowest log and the
  // one over it both, and moved up until the bark touches it. All in the pile's
  // own measures, whatever the cut of the logs)
  const gx = -0.42, half = 0.05, low = (tip) => { const c = Math.cos(tip), s = Math.sin(tip); let d = [9, 9]; for (let i = 0; i < pile.length; i += 3) if (Math.abs(pile[i] - gx) < 0.19) { const k = pile[i + 1] > 0.262 ? 1 : 0; d[k] = Math.min(d[k], pile[i + 2] * c - pile[i + 1] * s); } return d; };
  let tip = 0.2; while (tip < 0.7 && low(tip)[1] > low(tip)[0]) tip += 0.005;
  const gy = half * Math.sin(tip) - 0.004, gz = (Math.min(...low(tip)) - 0.0015 - half + gy * Math.sin(tip)) / Math.cos(tip);
  const m = new THREE.Matrix4().makeRotationY(LOG.ry).setPosition(LOG.x, 0, LOG.z).multiply(new THREE.Matrix4().makeTranslation(gx, gy, gz)).multiply(new THREE.Matrix4().makeRotationX(tip)).multiply(new THREE.Matrix4().makeRotationY(Math.PI));
  GUITAR_IN.copy(m).invert();
  for (const [n, g] of guitarParts(FINE)) P.add(names[n], g.applyMatrix4(m));
}
/** Where the woods stand. The nearest of them are whole trees (yard.js), those
 *  behind them pictures of the same trees. */
function woods() {
  // (where they stand: the place's spruces, and the woods further out, the
  // young ones at the edge of it)
  let seed = 4471;
  const R = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  const stands = PINES.map(([x, z, , h]) => [x, z, h]), most = PHONE ? 130 : 230;
  const offRoad = (x, z) => ROAD.every(([ax, az], i) => { const [bx, bz] = ROAD[i + 1] ?? ROAD[i], dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))); return Math.hypot(x - ax - dx * t, z - az - dz * t) > 2.6; });
  for (let k = 0; stands.length < most && k < 6000; k++) {
    const a = R() * 6.283, d = 24 + 46 * R() ** 0.8, x = Math.cos(a) * d, z = 6 + Math.sin(a) * d, far = Math.min(1, (d - 24) / 30);
    if (z > SHORE_Z - 3 || Math.abs(z - RAIL.z) < 3.5 || !offRoad(x, z)) continue;
    const young = R() < 0.3 * (1 - far) + 0.06, h = young ? 4.5 + R() * 6 : 14 + R() * 10;
    if (stands.some(([sx, sz, sh]) => Math.hypot(sx - x, sz - z) < (young || sh < 11 ? 2.2 : 3.6))) continue;
    stands.push([x, z, h]);
  }
  // the wood behind them, two rows of it all round the back
  for (const [r, step] of [[61, 2.5], [87, 3]]) for (let a = Math.PI * 0.53; a < Math.PI * 1.47; a += (step * (0.5 + R())) / r) { const d = r + R() * 7, x = Math.sin(a) * d, z = 6 + Math.cos(a) * d; if (Math.abs(z - RAIL.z) > 3.5 && z < SHORE_Z - 3 && offRoad(x, z)) stands.push([x, z, 13 + R() * 10]); }
  const by = stands.slice(PINES.length).sort((a, b) => Math.hypot(a[0], a[1] - 6) - Math.hypot(b[0], b[1] - 6)), whole = by.slice(0, PHONE ? 16 : 72);
  STANDS = stands;
  return { mid: whole, cards: by.slice(whole.length) };
}
/** The forest behind: sixteen spruces grown by the same rule as the ones by
 *  the walk, each photographed once (bake/firs.mjs) into one sheet, colour
 *  and the way every needle faces. A tree is one card that turns about its
 *  trunk to face the walker, some the other way round; the needles' facings
 *  light it by the lamps, the fire and the train as a real crown would be. */
async function plantTrees(scene, cards) {
  const base = new URL("./textures/trees/", import.meta.url).href;
  const [info, albedo, normal] = await Promise.all([
    fetch(base + "forest" + (FINE ? "" : "1") + ".json").then((r) => r.json()),
    photo("trees/forest" + (FINE ? "" : "1")),
    photo("trees/forest" + (FINE ? "" : "1") + "-n"),
  ]);
  albedo.colorSpace = THREE.SRGBColorSpace;
  for (const t of [albedo, normal]) t.anisotropy = 8;
  const { TW, TH, COLS, W, H } = info;
  let seed = 9127;
  const R = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646, n = cards.length; // (the ones by the walk are whole trees: yard.js)
  const g = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0);
  const aTree = new Float32Array(n * 4), grown = info.trees.map((t, i) => [t.H, i]).filter(([h]) => h > 11).map(([, i]) => i), spires = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11], small = info.trees.map((t, i) => [t.H, i]).filter(([h]) => h <= 11).map(([, i]) => i);
  cards.forEach(([, , h], i) => {
    const of = h < 11 ? small : R() < 0.8 ? spires : grown, t = of[Math.floor(R() * of.length)], wide = 0.78 + R() * 0.3; // (a mountain wood: spruces, and a dead one here and there)
    aTree.set([t, R() * 6.283, h, ((h * TW) / TH) * wide * (R() < 0.5 ? -1 : 1)], i * 4);
  });
  g.setAttribute("aTree", new THREE.InstancedBufferAttribute(aTree, 4));
  const m = new THREE.MeshStandardMaterial({ map: albedo, normalMap: normal, alphaTest: 0.42, roughness: 0.85, metalness: 0, side: THREE.DoubleSide });
  m.color.setRGB(0.25, 0.28, 0.27);
  m.envMapIntensity = 0.025;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uSkyLit: { value: 0.3 }, uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash });
    // (a flat card takes the moon all over: a tree keeps it for its outer
    // boughs, darker in its depths and toward its foot, each its own shade)
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uSkyLit; varying float vFvUp, vFvSelf; varying vec3 vFvRound;").replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += fvBare * vec3(0.62, 0.74, 0.96) * uSkyLit * (0.35 + 0.65 * vFvUp) * (0.7 + 0.6 * max(0.0, normalize(vNormal).y)); // (what the sky alone gives it)").replace("#include <map_fragment>", "#include <map_fragment>\nvec3 fvBare = diffuseColor.rgb;\n{ float l = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(l), diffuseColor.rgb, 0.6) * (0.25 + 1.5 * smoothstep(0.004, 0.03, l)) * mix(0.18, 0.75, smoothstep(0.05, 0.85, vFvUp)) * (0.55 + 0.6 * vFvSelf); { float x = clamp(vFvRound.x * 2.4, -0.98, 0.98); diffuseColor.rgb *= 0.3 + 1.15 * max(0.0, x * vFvRound.y + sqrt(1.0 - x * x) * vFvRound.z); } }"); // (and round: the side turned from the moon is dark)
    sh.vertexShader = sh.vertexShader
      .replace(
        "#include <common>",
        `#include <common>
${WIND_GLSL}
varying float vFvUp, vFvSelf; varying vec3 vFvRound;
attribute vec4 aTree; // which tree, its own beat, the card's height and width (less than nothing: the other way round)
vec3 fv_face; vec3 fv_right; vec2 fv_tile;`,
      )
      .replace(
        "#include <beginnormal_vertex>",
        `vec3 fv_c = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
vec2 fv_d = cameraPosition.xz - fv_c.xz;
fv_d = length(fv_d) > 1e-4 ? normalize(fv_d) : vec2(0.0, 1.0);
fv_face = vec3(fv_d.x, 0.0, fv_d.y);
fv_right = vec3(fv_d.y, 0.0, -fv_d.x);
fv_tile = vec2(mod(aTree.x, ${COLS.toFixed(1)}), floor(aTree.x / ${COLS.toFixed(1)}));
vec3 objectNormal = fv_face;
#ifdef USE_TANGENT
vec3 objectTangent = fv_right;
#endif`,
      )
      .replace("#include <begin_vertex>", "vec3 transformed = fv_right * position.x * aTree.w + vec3(0.0, position.y * aTree.z, 0.0); vFvUp = position.y; vFvSelf = fract(aTree.y * 7.3); vFvRound = vec3(position.x * sign(aTree.w), dot(vec2(-0.3304, 0.9439), fv_right.xz), dot(vec2(-0.3304, 0.9439), fv_face.xz));\n{ float gu = fvGust(fv_c.xz); transformed.xz += uWindG.xy * (position.y * position.y * gu * (0.5 + 0.22 * sin(uWTime * 0.9 + aTree.y * 5.0))); }")
      .replace(
        "#include <uv_vertex>",
        `#include <uv_vertex>
#ifdef USE_MAP
vMapUv = (fv_tile + vec2(uv.x, 1.0 - uv.y)) * vec2(${(TW / W).toFixed(6)}, ${(TH / H).toFixed(6)});
vMapUv.y = 1.0 - vMapUv.y;
#endif
#ifdef USE_NORMALMAP
vNormalMapUv = (fv_tile + vec2(uv.x, 1.0 - uv.y)) * vec2(${(TW / W).toFixed(6)}, ${(TH / H).toFixed(6)});
vNormalMapUv.y = 1.0 - vNormalMapUv.y;
#endif`,
      );
  };
  // (the scan's bark came out pale beside the needles: the grey of the
  //  sheet, where there is no green, is taken down to a wet trunk's)
  {
    const ob = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      ob(sh, r);
      sh.fragmentShader = sh.fragmentShader.replace(
        "#include <map_fragment>",
        `#include <map_fragment>
{ vec2 fvD = max(abs(dFdx(vMapUv)), abs(dFdy(vMapUv)))*vec2(${W.toFixed(1)}, ${H.toFixed(1)}); diffuseColor.a *= 1.0 + 0.28*max(0.0, log2(max(fvD.x, fvD.y))); } // (the sheet's small levels keep their needles)
{ diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), diffuseColor.rgb, 0.55); // (needles by moonlight: hardly green)
  vec3 c = diffuseColor.rgb; float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b));
  diffuseColor.rgb *= mix(0.4, 1.0, smoothstep(0.06, 0.2, (hi - lo) / max(hi, 1e-3))); }`,
      );
    };
  }
  slopes(m);
  { // (a card turned the other way round still faces him: lit from its front, not its back)
    const ob = m.onBeforeCompile, begin = THREE.ShaderChunk.normal_fragment_begin.replace("gl_FrontFacing ? 1.0 : - 1.0", "1.0");
    if (begin === THREE.ShaderChunk.normal_fragment_begin) console.warn("scene.js: three's facing chunk has changed");
    m.onBeforeCompile = (sh, r) => { ob(sh, r); sh.fragmentShader = sh.fragmentShader.replace("#include <normal_fragment_begin>", begin); };
  }
  const plain = m.onBeforeCompile;
  leafy(m, { key: "tree-card", through: 0.35, tame: 0.12, sheen: 0, silver: 0.3 }); // (by the rails the headlight turned the young ones to white paper)
  const mesh = new THREE.InstancedMesh(g, m, n);
  const M = new THREE.Matrix4();
  cards.forEach(([x, z, h], i) => mesh.setMatrixAt(i, M.makeTranslation(x, hillAt(x, z) - 0.012 * h - 0.05, z)));
  mesh.frustumCulled = false; // (the cards turn in the shader: their box is not where three thinks)
  mesh.receiveShadow = true;
  scene.add(mesh);
  if (DAY) return;
  // the far shore: the same trees across the water, two and three deep, thick
  // in some places and thin in others
  const over = [];
  for (const [z, step, lift] of [[207, 2.2, 0.72], [213, 1.6, 0.98], [220, 1.5, 1.2], [230, 1.7, 1.42]])
    for (let x = -330; x < 330; x += step * (0.5 + R())) { const thick = 0.62 + 0.55 * Math.sin(x * 0.021 + 1) ** 2 + 0.25 * Math.sin(x * 0.067 + z); if (R() < thick) over.push([x, z + R() * 4, (4.6 + 5.2 * R() ** 1.6 + (R() < 0.07 ? 3.4 : 0)) * lift * (0.72 + 0.34 * thick)]); }
  for (const s of [-1, 1]) for (let z = 2; z < 214; z += 2.2 * (0.5 + R())) over.push([s * (222 + R() * 10), z, 7 + 6 * R()]);
  const fg = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0), fa = new Float32Array(over.length * 4);
  over.forEach(([, , h], i) => fa.set([R() < 0.9 ? spires[Math.floor(R() * spires.length)] : grown[Math.floor(R() * grown.length)], R() * 6.283, h, ((h * TW) / TH) * (0.95 + R() * 0.45) * (R() < 0.5 ? -1 : 1)], i * 4));
  fg.setAttribute("aTree", new THREE.InstancedBufferAttribute(fa, 4));
  // (across the water they stand against the moon, and nothing of it comes through a wood)
  const fm = m.clone(); fm.color.multiplyScalar(0.35); fm.envMapIntensity = 0.01;
  fm.onBeforeCompile = (sh, r) => { plain(sh, r); sh.uniforms.uSkyLit = { value: 1.4 };
    sh.fragmentShader = sh.fragmentShader.replace("1.0 + 0.28*max", "1.0 + 0.12*max")
      .replace("#include <emissivemap_fragment>\n", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(0.0011, 0.0016, 0.0027) * (1.15 - 0.6 * vFvUp); // (two hundred metres of night air, thicker over the water)\n"); };
  fm.customProgramCacheKey = () => "fv-far-shore";
  const far = new THREE.InstancedMesh(fg, fm, over.length);
  over.forEach(([x, z, h], i) => far.setMatrixAt(i, M.makeTranslation(x, -0.012 * h, z)));
  far.frustumCulled = false;
  far.name = "farTrees"; // (the lake keeps it in its mirror: main.js)
  scene.add(far);
}

/** How far (x, z) is from the walk. */
function walkAt(x, z) {
  let d = 1e3;
  for (let i = 0; i < TRAIL.length - 1; i++) {
    const [ax, az] = TRAIL[i], [bx, bz] = TRAIL[i + 1], vx = bx - ax, vz = bz - az, h = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)));
    d = Math.min(d, Math.hypot(x - ax - vx * h, z - az - vz * h));
  }
  return d;
}
/** Where nothing taller than his knee may stand: before the house, and
 *  between the fire and the lake. */
const openView = (x, z) => (Math.abs(x) < 8.5 && z > -2 && z < 12) || (Math.abs(x) < 9 && z >= 12);
/** Whether a plant or a stone may stand at (x, z), r metres round it free. */
function growsAt(x, z, r = 0) {
  if (wornAt(x, z) || z > SHORE_Z - 1.8 - r || Math.abs(z - RAIL.z) < 2.1 + r) return false;
  if (x > CABIN.x0 - 0.35 - r && x < CABIN.x1 + 0.35 + r && z > CABIN.z0 - 0.35 - r && z < PORCH.z1 + r) return false;
  { const ca = Math.cos(TRUCK.ry), sa = Math.sin(TRUCK.ry), dx = x - TRUCK.x, dz = z - TRUCK.z; if (Math.abs(ca * dx - sa * dz) < 2.45 + r && Math.abs(sa * dx + ca * dz) < 0.95 + r) return false; }
  return !PINES.some(([px, pz]) => Math.hypot(x - px, z - pz) < 0.42 + r);
}
/** What is not where it may be, for a look from the console. */
export const misplaced = () => Object.entries(BIG).filter(([n]) => n !== "cliffs" && n !== "broad").flatMap(([n, l]) => l.map(([x, z, s]) => [n, x, z, growsAt(x, z, 0.4 * s), +walkAt(x, z).toFixed(1), openView(x, z)])).filter((a) => !a[3] || a[4] < 2.4);
/** Half-grown firs close to the walk, clear of the house, the moon and the
 *  fire as he sees them from the door: [x, z, height, near, how wide]. */
const HALF = [[-5.6, 3.3, 6.6, true, 0.2], [6.4, 4.7, 8.2, true, 0.19], [-7.2, 14.4, 6.4, true, 0.21], [7.3, 14.3, 7.2, true, 0.2], [-7.4, -0.6, 7.6, true, 0.19], [8.6, 21.6, 4.6, true, 0.23], [-4.7, 6.3, 2.7, true, 0.27], [4.9, 6.4, 3.1, true, 0.26], [-4.4, 15.3, 2.2, true, 0.28]];
/** The young firs: round the old ones and along the edge of the woods. [x, z, height, whether he comes near it] */
function youngFirs() {
  let s = 5171;
  const R = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646, out = [], most = PHONE ? 34 : 78;
  for (let k = 0; k < 4000 && out.length < most; k++) {
    const near = R() < 0.42, p = PINES[Math.floor(R() * PINES.length)], a = R() * 6.283, d = near ? 1.4 + R() * 4 : 13 + 27 * R(), x = near ? p[0] + Math.cos(a) * d : Math.cos(a) * d, z = near ? p[1] + Math.sin(a) * d : 5 + Math.sin(a) * d, h = near ? 0.7 + 2.9 * R() * R() : 1.2 + 4.6 * R();
    if (openView(x, z) || !growsAt(x, z, 0.3 + h * 0.2) || walkAt(x, z) < 2.2 + h * 0.35 || out.some(([ox, oz, oh]) => Math.hypot(ox - x, oz - z) < 0.6 + (oh + h) * 0.17)) continue;
    if (ROAD.some(([ax, az], i) => { const [bx, bz] = ROAD[i + 1] ?? ROAD[i], vx = bx - ax, vz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz || 1))); return Math.hypot(x - ax - vx * t, z - az - vz * t) < 1.8 + h * 0.3; })) continue;
    out.push([x, z, h, walkAt(x, z) < 8]);
  }
  // and seedlings in the grass on either side of the walk
  for (let k = 0, n = 0; k < 600 && n < (PHONE ? 6 : 15); k++) {
    const x = -7.5 + 15 * R(), z = 0.5 + 22 * R(), h = 0.5 + 1.5 * R() * R(), w = walkAt(x, z);
    if (w < 1.7 + h * 0.4 || w > 6.5 || !growsAt(x, z, 0.25) || Math.hypot(x - FIRE_AT.x, z - FIRE_AT.z) < 3.6 || [...HALF, ...out].some(([ox, oz, oh]) => Math.hypot(ox - x, oz - z) < 0.7 + oh * 0.12)) continue;
    out.push([x, z, h, true]); n++;
  }
  return out;
}
/** What is too big to step over: [x, z, scale, ...]. (Kept off the walk.) */
const BIG = {
  rocks: [[-6.6, 6.2, 0.62, 0, 0.4], [6.9, 7.2, 0.5, 2, 2.1], [-7.4, 14.0, 0.8, 1, 1.2], [6.3, 17.6, 0.7, 4, 0.2], [-5.6, 19.6, 0.55, 5, 2.6], [13.4, 6.6, 0.9, 3, 1.0], [-13.5, 1.0, 1.0, 2, 0.6], [15.5, -7.5, 1.1, 0, 2.0], [-11.0, -9.0, 0.9, 4, 1.7]],
  trunks: [[-11.6, 5.0, 1.15, 0.55], [12.6, 18.4, 1.2, 2.5], [14.6, -2.6, 1.1, 1.2], [-15.5, -4.5, 1.25, 2.0]],
  stumps: [[-7.6, 3.9, 0.9, 1], [8.4, 14.6, 1.0, 0], [-12.0, 18.0, 1.0, 1], [9.4, -9.6, 0.95, 0]],
  logs: [[-5.3, 5.3, 1.0, 0, 0.9], [6.6, 14.0, 1.0, 1, 0.35], [10.6, 15.6, 1.05, 0, 2.3], [-10.2, 17.2, 1.0, 1, 2.0]], // felled: x, z, size, long or short, turned
  balls: [[-14.8, 5.6, 0.85, 0.8], [17.6, 5.2, 0.9, 2.4]],
  // cottonwood and alder at the wood's edge and along the shore, some turning: x, z, size, which, turned, its leaves' colour
  broad: [[13.2, 21.4, 1.0, 0, 0.6, [1.12, 1, 0.66]], [17.6, 19.6, 0.95, 1, 2.2, [0.86, 1, 0.8]], [-12.2, 21.2, 0.95, 1, 1.2, [0.95, 1, 0.78]], [-17.2, 18.8, 1.1, 0, 3.4, [1.25, 1, 0.55]], [-11.4, 1.3, 0.95, 2, 0.3, [1.1, 1, 0.68]], [13.8, -1.0, 0.95, 3, 4.1, [0.9, 1, 0.8]], [-17.4, -1.6, 1.05, 0, 5.2, [0.88, 1, 0.8]], [16.8, -5.6, 1.1, 1, 0.9, [1.3, 1, 0.52]], [-3.6, -15.4, 1.0, 2, 2.6, [0.95, 1, 0.75]], [10.6, -11.6, 1.05, 0, 1.9, [1.05, 1, 0.7]], [10.6, 13.4, 0.9, 3, 0.2, [1.22, 1, 0.58]], [20.4, 13.6, 1.05, 2, 3.1, [0.9, 1, 0.78]], [-19.6, 8.4, 1.0, 1, 4.6, [1.05, 1, 0.7]], [-10.2, 12.9, 0.85, 3, 2.9, [0.92, 1, 0.78]]],
  cliffs: [[-19.5, -7.5, 1.25, 0, 1.25, 0.06], [2.5, -18.5, 1.35, 0, 0.05, 0.08], [20.5, -10.5, 1.5, 1, -1.05, 0.08], [-12.5, -17.5, 1.3, 1, 0.6, 0.1], [25.5, 1.8, 1.3, 0, -1.9, 0.1], [-26, 4.2, 1.6, 1, 1.9, 0.1]], // x, z, size, which, the way it faces, how deep it sits
};
const bigSolids = () => [...BIG.rocks.map(([x, z, s]) => solid(x, z, 0.75 * s, 0.75 * s)), ...BIG.trunks.map(([x, z, s, ry]) => solid(x, z, 2.0 * s, 0.32 * s, ry)), ...BIG.stumps.map(([x, z, s]) => solid(x, z, 0.45 * s, 0.45 * s)), ...BIG.logs.map(([x, z, s, i, ry]) => solid(x, z, i ? 0.98 * s : 0.3 * s, i ? 0.36 * s : 1.55 * s, ry)), ...BIG.balls.map(([x, z, s]) => solid(x, z, 1.3 * s, 1.0 * s))];
let FLORA = null, TUFTS = null;
async function growFlora(scene) {
  const px = MEADOW.tMeadow.value.image, F = MEADOW_AREA;
  FLORA = await buildFlora(scene, { light: PHONE, place: {
    trees: PINES, x0: -34, x1: 34, z0: -26, z1: SHORE_Z, pathAt: walkAt, clearAt: growsAt, view: openView, big: BIG,
    field: (x, z) => { const i = Math.floor(((x - F.x) / F.w) * px.width), j = Math.floor(((z - F.z) / F.d) * px.height); return i < 0 || j < 0 || i >= px.width || j >= px.height ? 0 : px.data[(j * px.width + i) * 4] / 255; },
  } });
}

/** Every shade of one stuff (logs0 ... logs3) as one mesh, each piece's
 *  shade carried on its corners: a quarter of the draws, the same picture. */
function joinTones(P, mats, paint) {
  const out = {}, families = {};
  for (const [name, m] of Object.entries(mats)) {
    const f = /^([a-z]+)\d$/i.exec(name)?.[1];
    if (f) (families[f] ??= []).push([name, m]);
    else out[name] = m;
  }
  for (const [f, list] of Object.entries(families)) {
    const all = [];
    for (const [name, m] of list) {
      const c = [m.color.r, m.color.g, m.color.b].map((v) => Math.round(v * 65535));
      for (const g of P.buckets.get(name) ?? []) {
        const n = g.attributes.position.count, col = new Uint16Array(n * 3);
        for (let i = 0; i < n; i++) col.set(c, i * 3);
        g.setAttribute("color", new THREE.BufferAttribute(col, 3, true));
        g.setAttribute("aFar", new THREE.BufferAttribute(new Uint8Array(n * 4), 4, true));
        g.setAttribute("aLayer", new THREE.BufferAttribute(new Uint8Array(n), 1, true));
        all.push(g);
      }
      P.buckets.delete(name);
    }
    if (!all.length) continue;
    P.buckets.set(f, all);
    const m0 = list[0][1], m = (out[f] = paint(0xffffff, m0.roughness, m0.metalness, 0, m0.userData.kind));
    m.vertexColors = true;
  }
  return out;
}

export async function buildPlace({ scene, uniforms, env, rand }) {
  const moon = new THREE.DirectionalLight(new THREE.Color(0.62, 0.74, 1.0), 0.8);
  moon.position.set(...PLACE.sky.moon.dir).multiplyScalar(60); // (from where it stands in the sky)
  if (!DAY) scene.add(moon, moon.target); // (by day the sun is the engine's: sky.js)
  // its shadow is still: drawn once, when the page starts
  // (its shadows give way at the edge of what they were drawn for, not in one straight line across the track)
  { const C = THREE.ShaderChunk, k = "return mix( 1.0, shadow, shadowIntensity );"; if (!C.shadowmap_pars_fragment.includes(k)) console.warn("scene.js: three's shadow chunk has changed");
    C.shadowmap_pars_fragment = C.shadowmap_pars_fragment.replace(k, "vec2 fvEdge = min( shadowCoord.xy, 1.0 - shadowCoord.xy ); return mix( 1.0, shadow, shadowIntensity * smoothstep( 0.0, 0.09, min( fvEdge.x, fvEdge.y ) ) );"); }
  moon.castShadow = true; moon.shadow.autoUpdate = false; moon.shadow.needsUpdate = true;
  moon.shadow.mapSize.setScalar(FINE ? 4096 : 2048); moon.shadow.bias = FINE ? -0.0002 : -0.0006; moon.shadow.normalBias = FINE ? 0.02 : 0.04; moon.shadow.radius = FINE ? 2.5 : 1.5; // (the moon is half a degree wide, and the air is not clear)
  Object.assign(moon.shadow.camera, { left: -20, right: 20, top: 22, bottom: -14, near: 10, far: 130 }); moon.shadow.camera.updateProjectionMatrix();
  // a dry, clear night: no damp air round the lamps (lookdev.md, the soft glow)
  if (!new URLSearchParams(location.search).has("glow")) uniforms.uGlow.value.x = 0;
  const [tGd, tGn] = await Promise.all([photo(FINE ? "ground/g" : "ground/g1", { wrap: true, anisotropy: 8 }), photo(FINE ? "ground/n" : "ground/n1", { wrap: true, anisotropy: 4 }), DAY ? null : loadYard()]);
  PLACE.surface.textures = { tGd, tGn };
  PLACE.surface.uniforms = CONTACT;
  PLACE.surface.lie = (area) => hillSheet(THREE, area, PHONE ? 2 : 1.2);
  let hemi = null, spots = null, range = null, shows = null, nextHiss = 0, clock = 0, rode = 0, lastHorn = -1e3, lastPop = -1e3, lastCreak = 0;
  // the shutter on the left window has lost its catch: a windy night swings it
  // out and knocks it back on the logs
  const loose = { a: 0, w: 0, t: null, last: 0, parts: null };
  const shutter = (t, sound, steady) => {
    loose.parts ??= ["shutter", "shutteriron"].map((n) => meshes[n]).filter(Boolean);
    const k = MOOD.now.shutter, dt = Math.min(0.05, Math.max(0, t - (loose.t ?? t))); loose.t = t;
    if (steady) loose.a = 0.42 * k;
    else if (k > 0.02 || loose.a > 0.001) {
      const g = gustAt(-3.8, -1.9), pull = Math.max(0, Math.sin(t * 1.7) * 0.6 + Math.sin(t * 2.9 + 1.3) * 0.5 + Math.sin(t * 0.63) * 0.4);
      for (let i = 0; i < 2; i++) {
        loose.w += (k * (3 + 34 * g) * pull - 5.5 * loose.a - 3.2 - 0.9 * loose.w) * dt * 0.5; loose.a += loose.w * dt * 0.5;
        if (loose.a > 1.25) { loose.a = 1.25; loose.w = Math.min(0, loose.w); }
        if (loose.a < 0) { if (loose.w < -0.9 && t - loose.last > 0.4) { loose.last = t; sound?.callAt?.("shutter", [-3.9, 1.6, -2.1]); } loose.a = 0; loose.w = loose.w < -0.5 ? -0.28 * loose.w : 0; }
      }
    }
    const c = Math.cos(loose.a), s = Math.sin(loose.a), x = -SHUTTER.x, z = SHUTTER.z;
    for (const m of loose.parts) { m.rotation.y = loose.a; m.position.set(x - (x * c + z * s), 0, z - (-x * s + z * c)); }
  };
  const P = new Parts({ pieces: /^(logs|fence|split|chink|trim|planks|handle|stone|ringstone|barrel|sleeper)$/ });
  const train = buildTrain({ scene, env, uniforms });
  buildSignals(P); const signals = lightSignals({ scene, uniforms });
  const house = await buildHouse({ scene, uniforms });
  const solids = [
    ...house.solids,
    ...bigSolids(),
    carSolid(),
    ...porchSolids(),
    ...buildFence(P, sawnEnd, FINE),
    ...buildCabin(P),
    ...buildWoodpile(P, rand),
    ...buildStump(P, rand),
    ...buildRailway(P),
    ...buildFire(P, rand),
    solidLocal(LOG.x, LOG.z, LOG.ry, -LOG.w / 2 - 0.03, LOG.w / 2 + 0.03, -LOG.d / 2 - 0.03, LOG.d / 2 + 0.03),
    ...buildLog(P, LOG2),
    solid(GUITAR.x, GUITAR.z, 0.22, 0.15),
    // (the cards' trunks stop a walker, not the old skirts of boughs; the
    //  draws stay as they were, cards or not)
    ...(TREECARDS ? (buildPines({ add() {} }, rand), PINES.flatMap(([x, z]) => roundSolid(x, z, 0.5))) : buildPines(P, rand)),
    ...buildShore(P, rand),
  ];
  buildFar(P, rand);
  if (!DAY) await buildRange(scene);
  const lake = DAY ? null : buildLake({ scene, uniforms, light: PHONE });
  buildSeat(P);
  if (!DAY) {
    buildEmbers({ scene, uniforms, at: FIRE_AT });
    buildSmoke({ scene, uniforms, sources: [[FIRE_AT.x, 0.42, FIRE_AT.z, 0.16, 1.15, 5.2, 0.3, 0.3], [-0.1, 8.85, -8.9, 0.16, 1.7, 7.5, 0.6, 0]] });
    // over the open grass along the trees, never on the path
    const at = [];
    for (let k = 0; at.length < (PHONE ? 20 : 42) && k < 900; k++) {
      const h = (n) => { const s = Math.sin((k * 7 + n) * 127.1) * 43758.5453; return s - Math.floor(s); }, x = -17 + 34 * h(1), z = -7 + 29 * h(2);
      if (Math.abs(x) < 5.4 && z < 0.6 || wornAt(x, z) || Math.hypot(x - FIRE_AT.x, z - FIRE_AT.z) < 3.5 || !PINES.some(([a, b, r]) => Math.hypot(a - x, b - z) < r + 4.5)) continue;
      at.push([x, hillAt(x, z) + 0.45 + 0.9 * h(3), z]);
    }
    buildFireflies({ scene, uniforms, at });
    buildMoths({ scene, uniforms, at: [0, 2.2, -1.9] });
    buildCandles({ scene, uniforms, at: [LANTERN_FLAME] });
  }
  if (TREECARDS) {
    const { mid, cards } = woods();
    await plantNear(scene, P, PINES, { light: PHONE, mid, young: [...HALF, ...youngFirs()], bark: () => { const m = paintMaterial({ env, uniforms, color: 0x2f2c29, rough: 0.96, metal: 0, rust: 0, kind: KIND.wood }); m.envMapIntensity = 0.025; surface(m, "bark", { size: 1.3, axis: 1, deep: 0.02, sl: 1.4, rough: [0.85, 1.15] }); return m; } });
    await plantTrees(scene, cards);
  }
  const box4 = (b, h, k) => ({ x0: b.x0, x1: b.x1, z0: b.z0, z1: b.z1, h, k });
  PLACE.surface.textures.tMeadow = meadowMap({
    worn: wornAt, trees: PINES,
    things: [box4(CABIN, 1.6, 0.8), box4(PORCH, 0.3, 0.75), box4(WOODPILE, 1), { x: CHOPPING.x, z: CHOPPING.z, r: CHOPPING.r, h: 0.5 }, { x: FIRE_AT.x, z: FIRE_AT.z, r: FIRE_AT.r, h: 0.2, k: 0.4 },
      ...[LOG, LOG2].flatMap((L) => [-0.35, -0.12, 0.12, 0.35].map((f) => ({ x: L.x + Math.cos(L.ry) * L.w * f, z: L.z - Math.sin(L.ry) * L.w * f, r: L.d / 2, h: 0.35, k: 0.45 })))],
  });
  const meadow = new URLSearchParams(location.search).has("nograss") ? null : buildMeadow(scene, { uTarget: uniforms.uTarget, light: PHONE });
  const prints = buildPrints(scene, (x, z) => wornAt(x, z) && !(z < 0.1 && z > -9.6 && Math.abs(x) < 4.6) && Math.abs(z - RAIL.z) > 1.9);
  buildLitter(P);
  if (!new URLSearchParams(location.search).has("nograss")) buildCover(P); // after the litter: its draws come last
  // plain stand-in finishes: the look is settled in lookdev, not here
  const paint = (color, rough, metal = 0, rust = 0, kind = KIND.paint) => {
    const m = paintMaterial({ env, uniforms, color, rough, metal, rust, kind });
    m.userData.kind = kind;
    return m;
  };
  // a bucket per tone: the colour moved a little in lightness and hue each way
  const tones = (name, hex, rough, kind, spread = 0.18, metal = 0, rust = 0) => {
    const out = {};
    for (let i = 0; i < TONES; i++) {
      const c = new THREE.Color(hex), hsl = {};
      c.getHSL(hsl);
      const t = i / (TONES - 1) - 0.5;
      c.setHSL(hsl.h + t * 0.025 * (i % 2 ? 1 : -1), hsl.s * (1 + t * 0.3), Math.max(0, hsl.l * (1 + t * spread * 2)));
      out[name + i] = paint(c.getHex(), Math.min(1, rough + (i % 2) * 0.05), metal, rust, kind);
    }
    return out;
  };
  const meshes = emit(scene, P, joinTones(P, {
    ...tones("logs", 0x5a432f, 0.8, KIND.wood, 0.22),
    fence: paint(0x6d6257, 0.9, 0, 0, KIND.wood),
    ...tones("bark", 0x3b2f27, 0.92, KIND.wood, 0.25),
    ...tones("split", 0x9a7a55, 0.85, KIND.wood, 0.2),
    ...tones("chink", 0x6f695e, 0.95, KIND.concrete, 0.12),
    barrel: paint(0x7d4a20, 0.72, 0, 0, KIND.wood),
    hoop: paint(0x3c3732, 0.5, 0.75, 0.65, KIND.metal),
    ringstone: paint(0x6e6860, 0.92, 0, 0, KIND.stone),
    ...tones("stone", 0x4b4945, 0.9, KIND.stone, 0.35),
    ...tones("pebble", 0x45413c, 0.85, KIND.stone, 0.45),
    ...tones("wetstone", 0x37322c, 0.55, KIND.stone, 0.12),
    ...tones("needles", 0x1b281d, 0.9, KIND.cloth, 0.3),
    ...tones("twig", 0x4a3b2e, 0.9, KIND.wood, 0.35),
    ...tones("cone", 0x5c4230, 0.85, KIND.wood, 0.3),
    ...tones("charcoal", 0x080706, 0.95, KIND.stone, 0.4),
    ...tones("stalk", 0x6b5f3e, 0.9, KIND.cloth, 0.3),
    ...tones("yarrow", 0xb9b4a0, 0.9, KIND.cloth, 0.15),
    ...tones("mullein", 0x5f6a4e, 0.95, KIND.cloth, 0.2),
    // the ground cover: dull, a fifth of the way to grey (a warm lamp and a
    // camera's white balance turn anything saturated to orange clay)
    thatch0: paint(0x6a5f45, 0.95, 0, 0),
    thatch1: paint(0x564d3a, 0.95, 0, 0),
    thatch2: paint(0x7a7260, 0.95, 0, 0),
    thatch3: paint(0x4a4234, 0.95, 0, 0),
    rosette0: paint(0x3c4a2c, 0.85, 0, 0),
    rosette1: paint(0x46502f, 0.85, 0, 0),
    rosette2: paint(0x33402a, 0.85, 0, 0),
    rosette3: paint(0x4f5034, 0.88, 0, 0),
    clover0: paint(0x3b4c30, 0.85, 0, 0),
    clover1: paint(0x44543a, 0.85, 0, 0),
    dryleaf0: paint(0x5e4a2c, 0.9, 0, 0), // tan
    dryleaf1: paint(0x4f2f1e, 0.9, 0, 0), // russet
    dryleaf2: paint(0x342c24, 0.92, 0, 0), // grey, rotting
    dryleaf3: paint(0x6e5c26, 0.9, 0, 0), // an aspen's yellow, dulled
    char: paint(0x1a1715, 0.95, 0, 0, KIND.wood),
    ash: paint(0x45423e, 1.0, 0, 0, KIND.concrete),
    pot: paint(0x1b2024, 0.3, 0, 0, KIND.plastic), // (enamel: no zinc to weather)
    curtain: paint(0x5a2a1e, 0.95, 0, 0, KIND.cloth), // faded red plaid, as dark as cloth against a lit room
    handle: paint(0x8a6a44, 0.6, 0, 0, KIND.wood),
    door: paint(0x6a4c33, 0.75, 0, 0, KIND.wood),
    floor: paint(0x4d3a2a, 0.7, 0, 0, KIND.wood),
    trim: paint(0x4a3626, 0.75, 0, 0, KIND.wood),
    planks: paint(0x5c4c3a, 0.85, 0, 0, KIND.wood),
    shutter: paint(0x36423a, 0.85, 0, 0, KIND.wood), // an old green, gone grey
    shutterhung: paint(0x36423a, 0.85, 0, 0, KIND.wood),
    shutteriron: paint(0x1c1a18, 0.6, 0.4, 0.5, KIND.metal),
    ...tones("sleeper", 0x4a4036, 0.92, KIND.wood, 0.3),
    ...tones("crush", 0x5c5851, 0.92, KIND.stone, 0.4),
    roof: paint(0x454b47, 0.45, 0.4, 0.4, KIND.metal),
    rail: paint(0x3a2a20, 0.82, 0.25, 0.35, KIND.metal),
    dark: paint(0x1c1a18, 0.6, 0.4, 0.5, KIND.metal),
    sign: paint(0x89867c, 0.75, 0, 0.5),
    decal: decalMaterial(env, uniforms),
    sawn: (() => {
      const m = paint(0xffffff, 0.95, 0, 0, KIND.wood), ob = m.onBeforeCompile;
      m.vertexColors = true;
      m.onBeforeCompile = (sh, r) => {
        ob(sh, r);
        sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec3 aSaw; varying vec3 vSaw;").replace("#include <worldpos_vertex>", "#include <worldpos_vertex>\nvSaw = aSaw;");
        const at0 = "fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));";
        sh.fragmentShader = sh.fragmentShader.replace("uniform float uWet;", "varying vec3 vSaw; uniform highp sampler2DArray tEnds; vec3 fvEnd; float fvEndH; uniform float uWet;").replace(at0, SAWN + at0).replace("#include <lights_physical_fragment>", SAWN_RELIEF + "#include <lights_physical_fragment>");
        sh.uniforms.tEnds = scan("ends", "c");
      };
      m.customProgramCacheKey = () => "fv-paint-sawn";
      return m;
    })(),
    logbark: (() => {
      const m = paint(0xffffff, 0.95, 0, 0, KIND.wood); // (its colour is on its corners)
      m.vertexColors = true;
      return m;
    })(),
    ballast: paint(0x55524d, 0.95, 0, 0, KIND.stone),
    gtop: paint(0xffffff, 0.34, 0, 0, KIND.plastic), // the spruce top, amber under lacquer
    gback: paint(0xffffff, 0.3, 0, 0, KIND.plastic),
    binding: paint(0x9a8560, 0.6, 0, 0, KIND.plastic),
    truck: paint(0x54180c, 0.42, 0.15, 0.55, KIND.paint), // barn red, gone chalky
    truckband: paint(0xb8a784, 0.45, 0.1, 0.5, KIND.paint),
    truckglass: paint(0x0a0d10, 0.06, 0, 0, KIND.glass),
    trucklamp: paint(0xb9b6a6, 0.15, 0, 0, KIND.glass),
    trucktail: paint(0x5a0d08, 0.25, 0, 0, KIND.plastic),
    chrome: paint(0x9a9a98, 0.28, 0.85, 0.35, KIND.metal),
    tyre: paint(0x121212, 0.92, 0, 0, KIND.rubber),
    gboard: paint(0xffffff, 0.4, 0, 0, KIND.plastic),
    fret: paint(0xb8b0a0, 0.3, 0.9, 0, KIND.metal),
    string: paint(0xb59a5e, 0.3, 0.9, 0.2, KIND.metal),
    tuner: paint(0xc9c6c0, 0.25, 0.9, 0, KIND.metal),
    gneck: paint(0xffffff, 0.3, 0, 0, KIND.plastic),
    water: paint(0x0a1216, 0.08, 0, 0, KIND.glass),
    far: paint(DAY ? 0xc0a0a0 : 0x0d0f13, 1.0),
    backTrees: paint(0x05070a, 1.0, 0, 0, KIND.cloth),
    farTrees: paint(DAY ? 0x6a5a58 : 0x040506, 1.0, 0, 0, KIND.cloth),
    bulb: lampMaterial(uniforms, new THREE.Color(...BULB), 4000),
  }, paint));
  // Photographs on the made things (Poly Haven scans, CC0): the kit's parts
  // carry no uv, so each is laid on in the world from the three sides and
  // blended by the surface's facing. The photo moves the paint's colour by
  // its own light and dark about its mean, so the tuned colour stays the
  // colour and the photo brings the grain, the checks, the rust.
  // a split log's end: its rings, near straight across a wedge this small, the
  // checks it dried into along them, some ends greyer than others
  const ENDS = `
{ int g = int(vPiece.x * 255.0 + 0.5); vec2 q = g == 0 ? vWp2.yz : g == 1 ? vWp2.xz : vWp2.xy; float a = vPiece.y * 6.283, u = dot(q, vec2(cos(a), sin(a))), v = dot(q, vec2(-sin(a), cos(a))), px = fwidth(u) + fwidth(v);
  float en = smoothstep(0.62, 0.8, abs(normalize(vNw)[g])), bow = u + 0.9 * (v - 0.4 * sin(v * 5.0 + a)) * 0.03 + 0.004 * sin(v * 60.0 + a * 5.0);
  float ring = mix(0.5, smoothstep(0.1, 0.9, fract(bow / 0.0062)), 1.0 - smoothstep(0.0012, 0.0035, px)), crack = 1.0 - smoothstep(0.0, 0.05, abs(fv_noise(vec2(v * 85.0 + a * 9.0, u * 6.0)) - 0.5));
  vec3 e = mix(vec3(0.4, 0.27, 0.14), vec3(0.24, 0.2, 0.155), vPiece.z) * (0.62 + 0.5 * ring) * (1.0 - 0.65 * crack * (1.0 - smoothstep(0.002, 0.008, px))) * (0.8 + 0.4 * vPiece.w);
  diffuseColor.rgb = mix(diffuseColor.rgb, e, en); }`;
  if (!new URLSearchParams(location.search).has("nophoto"))
    for (const [name, mesh] of Object.entries(meshes)) {
      const m = mesh.material;
      if (!m || Array.isArray(m)) continue;
      if (/^(logs|split|chink)$/.test(name) || /^(trim|planks|handle)$/.test(name)) { if (name === "chink") surface(m, "stone", { size: 0.6, k: 0.6, axis: 0, sl: 0.9, key: "chink", code: `
{ // pressed in hollow between two logs: it faces down at its top, up at its foot, and is dark where the logs close on it (house.js, the same inside)
  float dy = (fract((vWp2.y - ${LOG_R.toFixed(3)}) / ${COURSE.toFixed(3)} + (abs(vNw.x) > 0.5 ? 0.5 : 0.0)) - 0.5) * ${COURSE.toFixed(3)} + 0.004 * sin((vWp2.x + vWp2.z) * 7.0) * sin((vWp2.x + vWp2.z) * 2.3);
  if (abs(vNw.y) < 0.5) { diffuseColor.rgb *= mix(0.3, 1.0, smoothstep(-0.002, 0.017, 0.0305 - abs(dy))); fvSn = normalize(fvSn + vec3(0.0, -0.7 * clamp(dy / 0.03, -1.0, 1.0), 0.0)); } }` }); else surface(m, "log", { size: name === "logs" ? 0.62 : 0.5, k: 1, deep: name === "logs" ? 0.012 : 0.006, sl: 1.3, rough: [0.45, 1.05], code: name === "split" ? ENDS : "", key: name === "split" ? "ends" : "" }); }
      else if (/^(bark|twig|logbark)$/.test(name)) surface(m, "bark", name === "logbark" ? { size: 1.1, k: 1, deep: 0.014, sl: 1.3 } : { size: 1.6, axis: 1, deep: 0.02, sl: 1.3 });
      else if (name === "fence") surface(m, "log", { size: 0.42, k: 1.15, deep: 0.007, sl: 1.7, rough: [0.85, 1.15], key: "fence", code: `
{ // years of sun: silver on top, brown where it stays damp, green on the shaded side
  float gl = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)), n1 = fv_noise(vWp2.xz * 2.3 + vWp2.y), n2 = fv_noise(vec2(vWp2.x + vWp2.z, vWp2.y) * vec2(9.0, 21.0));
  diffuseColor.rgb = mix(diffuseColor.rgb, gl * vec3(1.06, 1.02, 0.96), 0.62 + 0.3 * n1);
  diffuseColor.rgb *= mix(vec3(0.5, 0.46, 0.4), vec3(1.0), smoothstep(0.02, 0.5, vWp2.y + (n1 - 0.5) * 0.3));
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.05, 0.062, 0.022) * (0.6 + 0.8 * n2), 0.75 * smoothstep(0.52, 0.8, n2 * 0.6 + n1 * 0.45) * smoothstep(0.2, -0.5, vNw.z)); }` });
      else if (name === "barrel") surface(m, "log", { size: 0.5, k: 1, deep: 0.004, sl: 1.1 });
      else if (name === "hoop") surface(m, "rust", { size: 0.5, k: 0.8, axis: 0 });
      else if (name === "ringstone") surface(m, "stone", { size: 0.7, k: 1.1, axis: 1, sl: 1.5, deep: 0.01 });
      else if (/^(stone|pebble|wetstone|crush)$/.test(name)) surface(m, "stone", { size: 1.1, k: 1.1, axis: 1, sl: 1.5, deep: name === "stone" ? 0.015 : 0 });
      else if (/^shutter(hung)?$/.test(name)) surface(m, "log", { size: 0.5, k: 1, axis: 1, sl: 1.1, deep: 0.004 });
      else if (name === "door" || name === "floor") surface(m, "log", { size: 0.5, axis: 1, sl: 1.1, deep: 0.004 });
      else if (name === "sleeper") surface(m, "log", { size: 0.7, k: 1, deep: 0.012, sl: 1.4, rough: [0.8, 1.1] }); // (dry: by the moon they shone like wet tin)
      else if (name === "roof") surface(m, "roof", { size: 1.3, k: 1, axis: 2, sl: 1.2, key: "roof", code: `
{ // thirty winters: each sheet faded its own way, run with rain, rust along the foot and the seams, moss where the trees drip, needles lying in it
  float sheet = floor((vWp2.x + 20.0) / 0.42), own = fract(sin(sheet * 12.9898) * 43758.5453), foot = 1.0 - smoothstep(2.6, 3.5, vWp2.y), up = smoothstep(0.2, 0.7, normalize(vNw).y);
  float n1 = fv_noise(vWp2.xz * 0.9 + 3.0), n2 = fv_fbm3(vWp2.xz * vec2(9.0, 1.1)), n3 = fv_fbm3(mat2(0.8, 0.6, -0.6, 0.8) * vWp2.xz * 9.0), seam = 1.0 - smoothstep(0.02, 0.075, abs(fract((vWp2.x + 20.0 + 0.19) / 0.42) - 0.5) * 0.42);
  diffuseColor.rgb *= (0.82 + 0.36 * own) * (0.78 + 0.44 * n2);
  float rust = smoothstep(0.56, 0.86, n2 * 0.55 + n1 * 0.4 + 0.22 * foot + 0.12 * seam), moss = smoothstep(0.6, 0.82, n1 * 0.62 + n3 * 0.3 + 0.16 * foot) * up;
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.085, 0.042, 0.022) * (0.6 + 0.8 * n3), 0.75 * rust);
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.034, 0.042, 0.016) * (0.5 + n3), 0.85 * moss);
  // (needles, blown together under the seams: strewn, each its own way)
  float ndl = 0.0;
  for (int k = 0; k < 2; k++) {
    float fk = float(k); vec2 q = mat2(0.8, 0.6, -0.6, 0.8) * vWp2.xz * (17.0 + 6.0 * fk) + fk * 5.3, c = floor(q); float h = fv_hash12(c + fk * 17.0), a = h * 40.0;
    vec2 e = fract(q) - 0.5 - (fv_hash22(c + 3.0) - 0.5) * 0.5; e = vec2(dot(e, vec2(cos(a), sin(a))), dot(e, vec2(-sin(a), cos(a)))); float px = fwidth(q.x) + fwidth(q.y);
    ndl = max(ndl, step(0.8, fv_hash12(c + 9.0) * 0.7 + 0.45 * n1 + 0.2 * seam) * (1.0 - smoothstep(0.02, 0.03 + 0.7 * px, abs(e.y))) * step(abs(e.x), 0.25) * (1.0 - smoothstep(0.15, 0.6, px)));
  }
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.1, 0.066, 0.034), ndl * 0.6 * up);
  fvSr = mix(fvSr * 0.85, 0.95, max(rust, moss)); }` });
      else if (name === "rail" || name === "dark") surface(m, "rust", { size: 0.5, k: 0.6, axis: 0 });
    }
  // The house's age, by rule: its logs damp and dark and mossy near the
  // ground, grey and dry under the eaves, streaked below the sills; the porch
  // worn pale from the step to the door, and dirty along the wall
  for (const [name, code] of [["logs", `
  if (abs(vWp2.x) < 4.95 && vWp2.z > -9.9 && vWp2.z < -0.3) {
    float y = vWp2.y, n1 = fv_noise(vec2(vWp2.x + vWp2.z, y) * vec2(1.3, 2.2)), n2 = fv_noise(vec2(vWp2.x + vWp2.z, y) * vec2(9.0, 17.0)), front = step(-2.4, vWp2.z);
    float damp = 1.0 - smoothstep(0.25, 1.15, y + (n1 - 0.5) * 0.7), dry = smoothstep(1.5, 2.9, y + (n1 - 0.5) * 0.6);
    float joint = abs(fract((y - 0.15) / 0.285) - 0.5) * 2.0;
    diffuseColor.rgb *= mix(vec3(1.0), vec3(0.42, 0.39, 0.35), damp * 0.85);
    float gl = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11));
    diffuseColor.rgb = mix(diffuseColor.rgb, gl * vec3(1.16, 1.12, 1.06), dry * 0.55);
    float moss = smoothstep(0.55, 0.8, n2 * 0.55 + n1 * 0.35 + 0.35 * joint) * (1.0 - smoothstep(0.35, 1.9, y)) * mix(1.0, 0.35, front);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.045, 0.06, 0.018) * (0.6 + 0.8 * n2), moss * 0.8);
    float under = front * smoothstep(0.86, 0.8, y) * smoothstep(0.1, 0.7, y) * step(1.4, abs(vWp2.x)) * step(abs(vWp2.x), 3.42);
    diffuseColor.rgb *= 1.0 - 0.5 * under * smoothstep(0.45, 0.8, fv_noise(vec2(vWp2.x * 34.0, y * 1.1)));
  }`.replace("smoothstep(0.86, 0.8, y)", "(1.0 - smoothstep(0.8, 0.86, y))")], ["planks", `
  if (vWp2.z < -0.2) {
    float n1 = fv_noise(vWp2.xz * vec2(1.7, 2.6)), n2 = fv_noise(vWp2.xz * vec2(46.0, 5.0));
    float walk = (1.0 - smoothstep(0.3, 1.05, abs(vWp2.x) + (n1 - 0.5) * 0.5)), along = (1.0 - smoothstep(0.12, 0.5, abs(vWp2.z + 1.05) + (n1 - 0.5) * 0.3)) * (1.0 - smoothstep(1.2, 3.9, abs(vWp2.x))) * 0.7;
    diffuseColor.rgb *= mix(1.0, 1.42, max(walk, along) * (0.65 + 0.5 * n2)) * mix(0.42, 1.0, smoothstep(0.0, 0.42, vWp2.z + 2.2 + (n1 - 0.5) * 0.25)) * mix(0.6, 1.0, smoothstep(0.0, 0.5, 4.4 - abs(vWp2.x)));
  }`], ["ringstone", `
  { // black with soot where they face the fire, licked by it over the top; ash in the hollows
    vec2 q = vWp2.xz - vec2(${FIRE_AT.x.toFixed(2)}, ${FIRE_AT.z.toFixed(2)}); float d = length(q), n1 = fv_noise(vWp2.xz * 9.0 + vWp2.y * 7.0), n2 = fv_noise(vec2(atan(q.y, q.x) * 14.0, vWp2.y * 5.0));
    float face = dot(normalize(vNw), vec3(-q.x, 0.25, -q.y) / max(d, 0.1)), soot = smoothstep(-0.35, 0.55, face + (n1 - 0.5) * 0.9) * (1.0 - smoothstep(0.58, 0.9, d + (n2 - 0.5) * 0.2));
    diffuseColor.rgb *= mix(vec3(1.0), vec3(0.2, 0.17, 0.145), soot * 0.92);
    // (the fire's lamp is a point a hand away and would burn them white: a
    // flame is as wide as they are far from it, and what reaches them is held to that)
    fvHold = mix(1.0, 0.05 + 0.1 * smoothstep(0.02, 0.22, vWp2.y), smoothstep(-0.25, 0.35, face) * (1.0 - smoothstep(0.62, 0.95, d)));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.16, 0.15, 0.14), 0.35 * soot * smoothstep(0.6, 0.75, fv_noise(vWp2.xz * 21.0)));
  }`]]) {
    const m = meshes[name]?.material, ob = m?.onBeforeCompile;
    if (!m) continue;
    m.onBeforeCompile = (sh, r) => {
      ob(sh, r);
      sh.fragmentShader = sh.fragmentShader.replace("fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));", `fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));${code}`);
    };
    m.customProgramCacheKey = () => "fv-aged-" + name;
  }
  {
    const m = meshes.ringstone.material, ob = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => { ob(sh, r); sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nfloat fvHold = 1.0;").replace("#include <opaque_fragment>", "outgoingLight *= fvHold;\n#include <opaque_fragment>"); };
  }
  // the lantern's candle on the barrel it stands on (too small for a lamp of its own)
  for (const name of ["barrel", "hoop"]) {
    const m = meshes[name].material, ob = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      ob(sh, r);
      sh.uniforms.uWTime = WIND.uWTime;
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform float uWTime;").replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
{ vec3 to = vec3(${GLOW_AT.toArray().map((v) => v.toFixed(3))}) - vWp2; float d2 = dot(to, to); totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.52, 0.2) * 0.02 * max(dot(normalize(vNw), to) / sqrt(d2), 0.0) / (d2 + 0.009) * (0.9 + 0.1 * sin(uWTime * 9.0) * sin(uWTime * 5.3)); }`);
    };
    m.customProgramCacheKey = () => "fv-by-candle";
  }
  // The rails: brown with rust, their heads worn bright by the wheels
  {
    const m = meshes.rail.material, ob = m.onBeforeCompile;
    m.onBeforeCompile = (sh, r) => {
      ob(sh, r);
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nfloat fvWorn = 0.0;")
        .replace("fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));", `fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));
{ float dz = abs(abs(vWp2.z - ${RAIL.z.toFixed(2)}) - ${(RAIL.gauge / 2 + 0.036).toFixed(4)});
  fvWorn = smoothstep(0.283, 0.291, vWp2.y) * (1.0 - smoothstep(0.024, 0.032, dz + 0.006 * (fv_noise(vec2(vWp2.x * 5.0, 3.0)) - 0.5)));
  float drawn = fv_noise(vec2(vWp2.x * 3.0, vWp2.z * 900.0)); // (scored along by the wheels)
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.36, 0.35, 0.335) * (0.8 + 0.4 * mix(0.5, drawn, 1.0 - smoothstep(0.001, 0.004, fv_fp))) * (0.85 + 0.3 * fv_noise(vWp2.xz * vec2(1.7, 40.0))), fvWorn); }`)
        .replace("float metalnessFactor = metalness", "roughnessFactor = mix(roughnessFactor, 0.36, fvWorn);\nfloat metalnessFactor = mix(metalness, 0.85, fvWorn)");
    };
    m.customProgramCacheKey = () => "fv-rail";
  }
  // The railway's bed: the shore's scan of broken rock (Poly Haven, CC0), cut
  // smaller, gone grey, with the rust off the rails and the sleepers' tar on it
  {
    const m = meshes.ballast?.material, ob = m?.onBeforeCompile;
    if (m) {
      m.onBeforeCompile = (sh, r) => {
        ob(sh, r);
        Object.assign(sh.uniforms, { tGd: { value: tGd }, tGn: { value: tGn } });
        sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform mediump sampler2DArray tGd, tGn; vec2 fvBn = vec2(0.0);").replace("fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));", `fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));
{ // (two cuts of it, turned, whichever stone stands higher on top: no tile shows)
  vec2 p = vec2(vWp2.x, vWp2.z + vWp2.y * 0.9), q = mat2(0.8, 0.6, -0.6, 0.8) * p / 0.83 + 0.31;
  vec3 a = texture(tGd, vec3(p / 0.71, 6.0)).rgb, b = texture(tGd, vec3(q, 6.0)).rgb, na = vec3(texture(tGn, vec3(p / 0.71, 6.0)).ra * 2.0 - 1.0, 1.0), nb = vec3(texture(tGn, vec3(q, 6.0)).ra * 2.0 - 1.0, 1.0);
  float w = smoothstep(-0.12, 0.12, (fv_noise(p * 2.3) - 0.5) * 0.9 + dot(a - b, vec3(0.5)));
  vec3 c = mix(b, a, w); nb.xy = mat2(0.8, -0.6, 0.6, 0.8) * nb.xy; fvBn = mix(nb.xy, na.xy, w);
  float l = dot(c, vec3(0.3, 0.55, 0.15)), dz = abs(abs(vWp2.z - ${RAIL.z.toFixed(2)}) - ${(RAIL.gauge / 2 + 0.036).toFixed(3)});
  // (its edge: fewer and fewer stones, the pale ones last, on the bare earth)
  float edge = smoothstep(1.55, 2.3, abs(vWp2.z - ${RAIL.z.toFixed(2)}) + 0.5 * (fv_noise(p * 0.9) - 0.5));
  if (edge > 0.02 && l * 1.7 + 0.35 * (fv_noise(p * 6.0) - 0.5) < edge * 1.1) discard;
  c = mix(vec3(l), c, 0.3) * 0.36;
  c = mix(c, c * vec3(1.05, 0.72, 0.52), 0.65 * exp(-dz * dz / 0.03)); // rust
  float pile = fract((vWp2.x + 59.7) / 0.62 + 0.5) - 0.5; // against a sleeper the stone is dark and packed
  if (abs(vWp2.z - ${RAIL.z.toFixed(2)}) < 1.32) c *= 0.55 + 0.45 * smoothstep(0.19, 0.3, abs(pile));
  diffuseColor.rgb = c; }`).replace("#include <lights_physical_fragment>", "normal = normalize(normal + (viewMatrix * vec4(fvBn.x, 0.0, -fvBn.y, 0.0)).xyz * 1.1);\n#include <lights_physical_fragment>");
      };
      m.customProgramCacheKey = () => "fv-ballast";
    }
  }
  // The guitar's finish: one sheet, laid on in the guitar's own measures
  // (guitar.js, bake/guitar.py); its fourth channel is how rough the lacquer is
  {
    const sheet = scan("guitar", "c");
    const AT = {
      gtop: "u = vec2(g.x / 0.8 + 0.25, (0.51 - g.y) / 0.51 * 0.6377);",
      gback: "u = abs(n.z) > 0.6 ? vec2(0.75 - g.x / 0.8, (0.51 - g.y) / 0.51 * 0.6377) : vec2(abs(n.x) > 0.6 ? g.y / 0.8 : 0.7 + g.x / 0.8, 0.862 + (g.z / 0.1 + 0.5) * 0.13);",
      gboard: "u = vec2((g.y - 0.1) / 0.92, 0.644 + clamp(g.x / 0.085 + 0.5, 0.0, 1.0) * 0.09);",
      gneck: "u = vec2((g.y - 0.4) / 0.64, 0.742 + clamp((g.x * 0.5 + g.z) / 0.14 + 0.5, 0.0, 1.0) * 0.108);",
    };
    for (const [name, at_] of Object.entries(AT)) {
      const m = meshes[name]?.material, ob = m?.onBeforeCompile;
      if (!m) continue;
      m.onBeforeCompile = (sh, r) => {
        ob(sh, r);
        Object.assign(sh.uniforms, { uGuitar: { value: GUITAR_IN }, tGuitar: sheet });
        sh.fragmentShader = sh.fragmentShader.replace("uniform float uWet;", "uniform mat4 uGuitar; uniform sampler2D tGuitar; float fvGr;\nuniform float uWet;").replace("fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));", `fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));
{ vec3 g = (uGuitar * vec4(vWp2, 1.0)).xyz, n = normalize(mat3(uGuitar) * vNw); vec2 u; ${at_}
  float px = fv_fp * ${name === "gboard" ? "1.09" : "1.25"}; vec4 c = textureGrad(tGuitar, u, vec2(px, 0.0), vec2(0.0, px)); diffuseColor.rgb = c.rgb * ${name === "gtop" ? "0.4" : name === "gboard" ? "0.24" : "0.36"}; fvGr = c.a${name === "gboard" ? " * 1.3" : ""};${name === "gback" ? " if (g.z > -0.045 && length(g.xy - vec2(0.0, 0.335)) < 0.058) diffuseColor.rgb *= 0.1 + 1.6 * max(0.0, g.z);" : ""} }`)
          .replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\nreflectedLight.directSpecular /= 1.0 + 2.5 * max(reflectedLight.directSpecular.r, reflectedLight.directSpecular.b); // (a lamp in the hand, a yard from the lacquer)").replace(FINISH, "fv_r = mix(fvGr, fvGr * 0.6, uWet);");
      };
      m.customProgramCacheKey = () => "fv-guitar-" + name;
    }
  }
  // The reflection probe holds the lamps as bright blobs with no place: its
  // light reached everything rough at any distance (the far mountains came
  // up tan). Matt stuff takes only a little of it, the far ridges none.
  for (const [name, m] of Object.entries(meshes)) {
    if (name === "roof") m.material.envMapIntensity = 0.12; // (the lamps' blobs drew its ridge as a lit tube)
    if (!m.material || m.material.metalness > 0.35) continue;
    m.material.envMapIntensity = /^(far|backTrees)/.test(name) ? 0 : name === "water" ? 0.6 : 0.025;
  }
  for (const n of Object.keys(meshes)) if (/^(stalk|yarrow|mullein|thatch|rosette|clover|dryleaf)/.test(n)) meshes[n].userData.passable = true; // and through weeds
  // small things are drawn where they can be seen (bands.js): from how far off, by kind
  const SEEN = { stone: 34, wetstone: 20, pebble: 17, stalk: 28, yarrow: 24, mullein: 28, rosette: 18, clover: 15, cone: 17, twig: 26, dryleaf: 17, thatch: 20, crush: 22 };
  for (const [n, mesh] of Object.entries(meshes)) { const far = SEEN[n.replace(/\d+$/, "")]; if (far) band(mesh, { far: far * (PHONE ? 1 : 1.5), small: true }); }
  lightYard(scene);
  return {
    solids,
    heightAt: hillAt,
    lake,
    // the scanned plants, stumps and stones: fetched once the house is up,
    // so he is not kept waiting for grass
    more: () => (new URLSearchParams(location.search).has("noscan") ? null : Promise.all([growFlora(scene), placeScans(scene), train.ready]).then((r) => (lightYard(scene), r))),
    // the fire: flames over the bed, sparks going up on its draught
    fires: [{ x: FIRE_AT.x, y: 0.06, z: FIRE_AT.z, r: 0.3, h: 0.62 }, HEARTH_FIRE],
    embers: [{ at: [FIRE_AT.x, 0.45, FIRE_AT.z], size: [0.18, 0.12, 0.18], count: 26, rise: 1.2, life: 2.2, hot: 1 }, { at: [FIRE_AT.x, 0.3, FIRE_AT.z], size: [0.16, 0.08, 0.16], count: PHONE ? 26 : 60, rise: 2.3, life: 2.6, hot: 1.3, burst: true }],
    // the boot's ground: boards in the house and on the porch, ballast, shingle, earth, litter
    groundAt: ({ x, z }) => (z < -0.4 && z > -9.4 && Math.abs(x) < 4.4 ? "boards" : Math.abs(z - RAIL.z) < 1.6 && !(x > CROSSING.x0 && x < CROSSING.x1) ? "stones" : z > SHORE_Z - 2 ? "stones" : uniforms.uWet.value > 0.35 && (wornAt(x, z) || z < 0.6) ? "mud" : wornAt(x, z) ? "earth" : z > 0.2 && z < SHORE_Z - 2 && Math.abs(x) < 13 ? "grass" : "litter"),
    update({ time, camera, sound, steady }) {
      setWind(time);
      setNight();
      lake?.update(time, sound);
      // the porch bulb on its cord (its lamp goes with it: lights.js)
      if (meshes.bulb) { const [sx, sz] = swayAt(time); meshes.bulb.position.set(sx * 0.09, 0, sz * 0.09); }
      shutter(time, sound, steady);
      // the storm's own sounds: rain on the coals, off the eaves, and the last of it dripping
      { const m = MOOD.now, wet = WIND.uDrench.value = uniforms.uWet.value;
        if (sound?.started) { sound.bed("eaves", Math.min(1, m.rain * 1.2)); sound.bed("drips", Math.min(1, wet * 2.5) * (1 - Math.min(1, m.rain * 2))); }
        if (m.rain > 0.25 && time > nextHiss) { if (nextHiss > 0) sound?.callAt?.("hiss", [FIRE_AT.x, 0.4, FIRE_AT.z]); nextHiss = time + 2.5 + 7 * Math.abs(Math.sin(time * 12.9)); } }
      moon.intensity = MOONLIGHT * NIGHT.uDirect.value;
      // (the far range by that moon too: almost gone when the sky shuts, but for the lightning)
      if (!DAY) (range ??= scene.getObjectByName("range"))?.material.color.setScalar(Math.min(1.5, 0.12 + 0.88 * NIGHT.uDirect.value + 5 * uniforms.uFlash.value));
      hemi ??= scene.getObjectByProperty("isHemisphereLight", true);
      if (hemi && !DAY) hemi.intensity = PLACE.ambient.strength * (0.35 + 0.65 * NIGHT.uMoonGain.value);
      if (hemi && !DAY) {
        spots ??= scene.getObjectsByProperty("isSpotLight", true); // (they change places with one another as he walks)
        const blaze = spots.find((l) => Math.hypot(l.position.x - FIRE_AT.x, l.position.z - FIRE_AT.z) < 0.5);
        YARD.uYSky.value.setFromColor(hemi.color).multiplyScalar(hemi.intensity);
        if (blaze) YARD.uYFire.value.setFromColor(blaze.color).multiplyScalar(blaze.intensity);
        YARD.uYHouse.value.set(...BULB);
      }
      // the night outside, a little of it through the walls
      const inside = camera.position.z < -2.2 && camera.position.z > -9.4 && Math.abs(camera.position.x) < 4.4;
      if (sound?.started) {
        sound.bed("night", (inside ? 0.16 : 1) * MOOD.now.calls);
        sound.bed("campfire", 0.25 + 0.75 * MOOD.now.fire);
        // the wind in the spruces and in the grass round his knees: the gust he can see
        const c = camera.position, g = gustAt(c.x, c.z);
        sound.bed("trees", (0.12 + 1.9 * g) * (inside ? 0.22 : 1), { pitch: 0.86 + 0.42 * g });
        sound.bed("grass", inside || c.z > SHORE_Z - 3 ? 0 : 0.05 + 2.2 * g * g);
        // the freight, from the nearest of its cars; its horn before every other one
        const nose = noseAt(time), near = Math.min(nose + trainLength(), Math.max(nose, c.x)), far = Math.hypot(near - c.x, RAIL.z - c.z);
        sound.bed("train", Math.max(0, 1 - far / 300) ** 1.6 * (inside ? 0.4 : 1), { at: [near, 1.5, RAIL.z] });
        if (nose < 262 && nose > 235 && time - lastHorn > 300) { lastHorn = time; sound.callAt("horn", [170, 5, RAIL.z]); }
        // a log gives way in the campfire as its sparks go up; the house works in a gust
        const pop = (((time - POP[1]) % POP[0]) + POP[0]) % POP[0];
        if (pop < 1 && time - lastPop > 5) { lastPop = time; if (MOOD.now.rain < 0.2) sound.callAt("logs", [FIRE_AT.x, 0.3, FIRE_AT.z]); }
        if (inside && g > 0.3 && time - lastCreak > 24) { lastCreak = time + 14 * Math.abs(Math.sin(time * 3.7)); sound.callAt("beam", [3.6 * Math.sin(time * 5.1), 2.6, -5.7 + 3 * Math.cos(time * 7.3)]); }
      }
      FLORA?.update(camera, inside);
      TUFTS?.update(camera, inside, FLORA?.each);
      if (shows && !inside && TUFTS) { NIGHT.uDisc.value = 0; shows(camera, NIGHT.uSkyM.value.x + NIGHT.uMoonGain.value); NIGHT.uDisc.value = 1; } // (without the moon's own disc: its light does that)
      meadow?.update(time, camera, inside);
      prints(time, camera);
      train.update(time); signals(time);
      clock = time;
      { const nose = noseAt(time), came = time > rode && time - rode < 0.3 ? noseAt(rode) - nose : 0; rode = time;
        uniforms.uRide?.value.set(nose, nose + trainLength(), Math.abs(came) < 12 && nose < 90 && nose > -270 ? came : 0, RAIL.z); // (post.js: its picture is built up along with it)
        WIND.uWash.value.set(nose, nose + trainLength(), RAIL.z, nose < 90 && nose > -270 ? 0.95 : 0); }
    },
    openness: (pos) => (pos.z < -2.2 && pos.z > -9.4 && Math.abs(pos.x) < 4.4 ? 0.08 : pos.z < -0.2 && Math.abs(pos.x) < 4.4 ? 0.5 : 1), // under the porch roof the wind drops
    lean: (k) => meadow?.lean(k),
    mirror: (renderer) => { house.mirror(renderer, PHONE ? 128 : 256); shows = photographYard(renderer, scene); if (!new URLSearchParams(location.search).has("nograss")) buildTufts(scene, renderer, { light: PHONE }).then((t) => { TUFTS = t; lightYard(scene); }); },
    // the freight goes by: the ground shakes under his boots, and he does not
    // stand on the track in front of it
    tremble: ({ x, z }) => washAt(x, z) * 1.6 + Math.exp(-Math.hypot(train.gap(clock, x), z - RAIL.z) / 14),
    push: (pos, dt) => {
      const off = pos.z - RAIL.z, room = 2.75 - Math.abs(off);
      if (room > 0 && train.gap(clock, pos.x) < 45) pos.z += (off < 0 ? -1 : 1) * Math.min(room, dt * 3.2);
    },
    // what there is to look at, for a visitor who has stood still a while: in
    // the room, the hearth, his records, the door and the night in it; outside, the
    // moon over the lake, the fire, and back at the house
    sights: ({ x, z }) => (z < -2.2 && Math.abs(x) < 4.4
      ? [[0, 0.8, -8.8], [-3.0, 1.25, -8.86], [-3.7, 1.35, -5.1], [0, 1.35, 3], [3.7, 1.1, -5.6]]
      : [[x + MOON_DIR[0] * 60, 9, z + MOON_DIR[2] * 60], z > SHORE_Z - 3 ? [x + 9, 2.2, z + 30] : [FIRE_AT.x, 0.8, FIRE_AT.z], [0, 1.9, -2.2], [CROSSING.x0 - 14, 1.6, RAIL.z]]),
    // where the rain runs off the porch: [x, height, z]
    spouts: DAY ? [] : Array.from({ length: PHONE ? 14 : 24 }, (_, k) => [-4.45 + (8.9 * (k + 0.5 + 0.5 * Math.sin(k * 5.3))) / (PHONE ? 14 : 24), 2.42, -0.2]),
    callFrom: () => (MOOD.now.calls > 0.3 ? undefined : null), // (no owl calls in the rain)
    facts: () => ({ meshes: Object.keys(meshes).length, pines: PINES.length }),
  };
}
