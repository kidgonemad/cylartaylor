// Cylar Taylor's cabin (kidgonemad/cylartaylor): what lives round it. A great
// horned owl sits on the crossing's post, looks round after whoever comes, and
// goes off without a sound to a telegraph pole when he comes too near; a pair
// of loons keeps to the moon's path on the lake; trout rise, and now and then
// one leaps; geese go over before the moon. Their skins: bake/life.py. The
// rings and the wakes are the lake's (lake.js, RINGS and WAKES).
// (lookdev: ?life=leap, owl, fly or geese holds that moment, several with commas; ?life=none.)
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { photo, slopes, FINE } from "./tex.js";
import { leafy } from "./foliage.js";
import { NIGHT, MOON_DIR } from "./night.js";
import { RINGS, WAKES } from "./lake.js";
import { POLES } from "./yard.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z), PI = Math.PI, TAU = PI * 2;
const HOLD = new URLSearchParams(globalThis.location?.search).get("life") ?? "";
const h1 = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
const step = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, k) => a + (b - a) * k;
/** Rows of numbers read at s by the first of each, softly between them. */
const curve = (rows) => (s) => {
  let i = 0; while (i < rows.length - 2 && s > rows[i + 1][0]) i++;
  const at = (k) => rows[Math.max(0, Math.min(rows.length - 1, k))], [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)], t = Math.max(0, Math.min(1, (s - p1[0]) / (p2[0] - p1[0] || 1)));
  return p1.map((_, c) => { const a = p0[c], b = p1[c], d = p2[c], e = p3[c]; return b + 0.5 * t * (d - a + t * (2 * a - 5 * b + 4 * d - e + t * (3 * (b - d) + e - a))); });
};
// the sheet: [left, top, right, bottom] in its own 1024ths
const SHEET = { body: [0, 0, 512, 512], wing: [512, 0, 1024, 384], face: [0, 512, 256, 768], eye: [0, 768, 64, 832], horn: [66, 770, 126, 830], tail: [0, 832, 256, 1024], trout: [256, 512, 768, 704], fin: [768, 512, 1024, 704], loon: [256, 704, 768, 896], neck: [768, 704, 1024, 896] };
const on = (name, u, v) => { const [a, b, c, d] = SHEET[name], i = 1.5; return [mix(a + i, c - i, u) / 1024, mix(b + i, d - i, v) / 1024]; };

/** A skin over rings: at(s) gives { p, a, b } (its middle and its two half axes); uv(s, t) where it lies on the sheet. */
function loft(rings, segs, at, uv, tone = () => 1) {
  const P = [], U = [], C = [], X = [];
  for (let j = 0; j <= rings; j++) { const s = j / rings, { p, a, b, sq = 1 } = at(s); for (let i = 0; i <= segs; i++) { const t = i / segs, w = t * TAU, f = (c) => Math.sign(c) * Math.abs(c) ** sq, c = f(Math.cos(w)), d = f(Math.sin(w)); P.push(p.x + a.x * c + b.x * d, p.y + a.y * c + b.y * d, p.z + a.z * c + b.z * d); U.push(...uv(s, t)); const k = tone(s, t); C.push(k, k, k); } }
  for (let j = 0; j < rings; j++) for (let i = 0; i < segs; i++) { const o = j * (segs + 1) + i; X.push(o, o + 1, o + segs + 1, o + 1, o + segs + 2, o + segs + 1); }
  const g = made(P, U, C, X), n = g.attributes.normal; // (one skin across its seam)
  for (let j = 0; j <= rings; j++) { const a = j * (segs + 1), b = a + segs, v = V(n.getX(a) + n.getX(b), n.getY(a) + n.getY(b), n.getZ(a) + n.getZ(b)).normalize(); n.setXYZ(a, v.x, v.y, v.z); n.setXYZ(b, v.x, v.y, v.z); }
  return g;
}
function made(P, U, C, X) {
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2)); g.setAttribute("color", new THREE.Float32BufferAttribute(C, 3)); g.setIndex(X); g.computeVertexNormals(); return g;
}
/** A sheet n by m from f(u, v) -> [x, y, z]. */
function sheet(n, m, f, uv, tone = 1) {
  const P = [], U = [], C = [], X = [];
  for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { P.push(...f(i / n, j / m)); U.push(...uv(i / n, j / m)); C.push(tone, tone, tone); }
  for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const o = j * (n + 1) + i; X.push(o, o + n + 1, o + 1, o + 1, o + n + 1, o + n + 2); }
  return made(P, U, C, X);
}
/** Their one skin, wet or dry. */
async function skin(key, { cast = 0xffffff, rough = 0.85, both = false, through = both ? 0.3 : 0.01, tint = [1.1, 1, 0.8], cut = false, tame = 0.2, vertex = [], uniforms = {}, relief = 1 } = {}) {
  const small = FINE ? "" : "1", [map, normalMap] = await Promise.all([photo("life/life" + small), photo(`life/life${small}-n`)]);
  const m = new THREE.MeshStandardMaterial({ map, normalMap, color: cast, roughness: rough, metalness: 0, vertexColors: true, side: both ? THREE.DoubleSide : THREE.FrontSide, alphaTest: cut ? 0.4 : 0, alphaToCoverage: cut && FINE });
  m.normalScale.set(relief, -relief); m.envMapIntensity = 0.03;
  return slopes(leafy(m, { key: "life-" + key, vertex, uniforms, through, tint, tame, sheen: 0.7, silver: rough < 0.5 ? 1 : 0.5 }));
}
const stand = (scene, g, m, name, shadow = true) => { const o = new THREE.Mesh(g, m); Object.assign(o, { name, castShadow: shadow, receiveShadow: true }); o.userData.moves = o.userData.passable = true; o.frustumCulled = false; scene.add(o); return o; };

// ---------------------------------------------------------------- the owl
/** Its shape as it sits, feet at 0, facing +z; the head by itself about its neck. */
function owlShapes() {
  // y, how far forward, half its breadth, half its depth
  const c = curve([[0, 0.012, -0.012, 0.03, 0.035], [0.1, 0.035, -0.004, 0.066, 0.066], [0.24, 0.085, 0.004, 0.098, 0.092], [0.42, 0.155, 0.010, 0.118, 0.110], [0.6, 0.225, 0.012, 0.121, 0.111], [0.76, 0.29, 0.008, 0.110, 0.099], [0.9, 0.345, 0.002, 0.092, 0.084], [1, 0.40, -0.002, 0.070, 0.068]]);
  // (t 0: the middle of its back)
  const trunk = loft(22, 28, (s) => { const [, y, z, rx, rz] = c(1 - s); return { p: V(0, y, z), a: V(0, 0, -rz), b: V(rx, 0, 0) }; }, (s, t) => on("body", t, 0.02 + 0.95 * s), (s) => 0.72 + 0.28 * step(0.02, 0.2, s));
  const parts = [trunk];
  // the folded wings: long shells down its sides, their tips crossed over the tail
  const w = curve([[0, 0.062, 0.352, 0.004, 0.022, 0.034], [0.14, 0.086, 0.312, -0.006, 0.030, 0.066], [0.34, 0.097, 0.236, -0.026, 0.032, 0.080], [0.56, 0.086, 0.146, -0.052, 0.028, 0.072], [0.78, 0.052, 0.050, -0.082, 0.018, 0.048], [1, 0.014, -0.050, -0.108, 0.005, 0.014]]);
  for (const side of [1, -1]) parts.push(loft(18, 12, (s) => { const [, x, y, z, thick, wide] = w(s), out = V(side * 0.92, 0, -0.39 * (0.3 + s)).normalize(), back = V(0, 1, 0).cross(out).multiplyScalar(side); return { p: V(side * x, y, z), a: out.multiplyScalar(thick), b: back.multiplyScalar(wide * -side) }; }, (s, t) => { const q = t < 0.5 ? t * 2 : 2 - t * 2; return on("wing", 0.06 + 0.62 * s, 0.14 + 0.5 * q * (0.6 + 0.4 * s) + 0.08 * s); }, (s, t) => 0.95 - 0.35 * step(0.3, 0.5, Math.abs(((t + 0.25) % 1) - 0.5))));
  parts.push(sheet(6, 4, (u, v) => [(u - 0.5) * (0.075 + 0.04 * v), 0.055 - 0.185 * v, -0.082 - 0.045 * v - 0.012 * Math.cos((u - 0.5) * PI)], (u, v) => on("tail", u, 0.03 + 0.95 * v)));
  // feathered shanks, three toes over the edge
  for (const side of [1, -1]) {
    parts.push(loft(6, 10, (s) => ({ p: V(side * 0.036, mix(0.085, 0.006, s), mix(0.012, 0.026, s)), a: V(0, 0, -mix(0.040, 0.020, s)), b: V(mix(0.036, 0.018, s), 0, 0) }), (s, t) => on("body", 0.36 + 0.28 * t, 0.02 + 0.12 * s), () => 0.85));
    for (const k of [-1, 0, 1]) parts.push(loft(6, 7, (s) => { const r = 0.0082 * (1 - 0.55 * s); return { p: V(side * 0.036 + k * (0.006 + 0.017 * s), 0.010 + 0.008 * Math.sin(s * 2.4) - 0.026 * step(0.62, 1, s), 0.03 + 0.042 * s), a: V(0, r, 0), b: V(-r, 0, 0) }; }, (s, t) => (s < 0.7 ? on("body", 0.45 + 0.1 * t, 0.03 + 0.05 * s) : on("horn", s, t)), () => 0.8));
  }
  const body = mergeGeometries(parts);
  // the head, about its own middle: the back of the skull, the dish of the face before it, two horns of feathers
  const skull = curve([[0, -0.070, 0.004, 0.060, 0.056], [0.2, -0.036, 0.002, 0.081, 0.074], [0.45, 0.004, 0, 0.090, 0.079], [0.68, 0.038, -0.003, 0.080, 0.069], [0.86, 0.060, -0.006, 0.055, 0.047], [1, 0.071, -0.008, 0.004, 0.004]]);
  const H = [loft(14, 24, (s) => { const [, y, z, rx, rz] = skull(1 - s); return { p: V(0, y, z), a: V(0, 0, -rz), b: V(rx, 0, 0) }; }, (s, t) => on("body", (t * 1.0 + 0.5) % 1 < 0.5 ? t * 0.45 : 1 - (1 - t) * 0.45, 0.35 + 0.35 * s), () => 0.95)];
  H.push(sheet(16, 16, (u, v) => { const x = u * 2 - 1, y = 1 - v * 2, sq = Math.sqrt(1 - 0.5 * y * y) , X = x * sq, sy = Math.sqrt(1 - 0.5 * x * x), Y = y * sy, r = Math.hypot(X, Y), dish = 0.066 - 0.030 * r ** 3.2 + 0.012 * step(0.25, 0.0, Math.abs(X)) * step(-0.75, 0.2, -Math.abs(Y + 0.1)) - 0.010 * Math.exp(-(((Math.abs(X) - 0.36) ** 2 + (Y - 0.02) ** 2) / 0.05)); return [X * 0.083, -0.004 + Y * 0.074, dish + 0.008]; },
    (u, v) => { const x = u * 2 - 1, y = v * 2 - 1; return on("face", 0.5 + 0.5 * x * Math.sqrt(1 - 0.5 * y * y), 0.5 + 0.5 * y * Math.sqrt(1 - 0.5 * x * x)); }));
  for (const side of [1, -1]) {
    H.push(loft(7, 8, (s) => { const r = 0.017 * (1 - s) ** 0.7 + 0.001; return { p: V(side * (0.044 + 0.020 * s), 0.052 + 0.062 * s, 0.030 - 0.018 * s), a: V(0, 0, -r * 0.55), b: V(r, 0, 0) }; }, (s, t) => on("body", 0.02 + 0.10 * t, 0.4 + 0.12 * s), (s) => 0.75 - 0.3 * s));
    // the eye: a round glass of a thing, looking forward
    H.push(sheet(10, 10, (u, v) => { const x = (u * 2 - 1), y = 1 - v * 2, X = x * Math.sqrt(1 - 0.5 * y * y), Y = y * Math.sqrt(1 - 0.5 * x * x), r2 = Math.min(1, X * X + Y * Y); return [side * 0.0305 + X * 0.0145, 0.0015 + Y * 0.0145, 0.0700 + 0.0090 * Math.sqrt(1 - 0.92 * r2)]; }, (u, v) => { const x = u * 2 - 1, y = v * 2 - 1; return on("eye", 0.5 + 0.49 * x * Math.sqrt(1 - 0.5 * y * y), 0.5 + 0.49 * y * Math.sqrt(1 - 0.5 * x * x)); }, 1.35));
  }
  H.push(loft(7, 8, (s) => { const r = 0.0095 * (1 - s) ** 0.6 + 0.0004; return { p: V(0, -0.006 - 0.034 * s ** 1.4, 0.078 + 0.017 * Math.sin(Math.min(1, s * 1.25) * 1.9) - 0.006 * s), a: V(0, r * 0.6, r * 0.9), b: V(-r, 0, 0) }; }, (s, t) => on("horn", s, t)));
  const head = mergeGeometries(H);
  // in the air: stretched out along z, the wings by themselves (x: how far out, bent in the shader)
  const t2 = curve([[0, -0.155, 0.012, 0.030, 0.026], [0.2, -0.07, 0.006, 0.072, 0.062], [0.5, 0.05, 0, 0.098, 0.084], [0.8, 0.165, 0.004, 0.088, 0.076], [1, 0.235, 0.012, 0.062, 0.058]]);
  const long = mergeGeometries([loft(16, 22, (s) => { const [, z, y, rx, ry] = t2(1 - s); return { p: V(0, y, z), a: V(0, ry, 0), b: V(-rx, 0, 0) }; }, (s, t) => on("body", t, 0.02 + 0.95 * s)), sheet(8, 4, (u, v) => [(u - 0.5) * (0.10 + 0.15 * v), 0.014 + 0.006 * Math.cos((u - 0.5) * PI), -0.115 - 0.20 * v], (u, v) => on("tail", u, 0.03 + 0.95 * v))]);
  const wings = mergeGeometries([1, -1].map((side) => sheet(14, 6, (u, v) => [side * (0.055 + 0.60 * u), 0.026 + 0.03 * Math.sin(Math.min(1, v * 1.5) * PI) * (1 - 0.6 * u) , 0.185 - 0.36 * v + 0.01 * Math.sin(u * PI)], (u, v) => on("wing", 0.02 + 0.97 * u, 0.02 + 0.86 * v))));
  return { body, head, long, wings };
}

/** where: () -> the post's top and the poles' tops, [x, y, z] each. */
async function owl(scene, tops) {
  const shape = owlShapes(), uBeat = { value: new THREE.Vector2() }; // (the arm's turn, the hand's)
  const [dry, soft] = await Promise.all([skin("owl", { both: true, cut: true, relief: 1.2 }), skin("owlwing", { both: true, cut: true, uniforms: { uBeat }, vertex: [["#include <common>", "#include <common>\nuniform vec2 uBeat;"], ["#include <begin_vertex>", `vec3 transformed = position;
  { float s = sign(position.x), x = abs(position.x) - 0.05, arm = min(x, 0.26), hand = max(x - 0.26, 0.0), a = uBeat.x, b = uBeat.x + uBeat.y; transformed.x = s * (0.05 + arm * cos(a) + hand * cos(b)); transformed.y += arm * sin(a) + hand * sin(b); transformed.z -= hand * 0.18 * abs(uBeat.y); }`]] })]);
  const sits = new THREE.Group(), flies = new THREE.Group(), head = stand(sits, shape.head, dry, "owl head"), head2 = stand(flies, shape.head, dry, "owl head"); sits.name = flies.name = "owl"; head.position.set(0, 0.432, 0.008); head2.position.set(0, 0.03, 0.285); head2.rotation.x = 0.1;
  stand(sits, shape.body, dry, "owl body"); stand(flies, shape.long, dry, "owl body"); stand(flies, shape.wings, soft, "owl wings"); flies.visible = false; scene.add(sits, flies);
  let at = 0, to = -1, t0 = 0, yaw = 0, want = 0, nod = 0, wantNod = 0, next = 0, since = 0, turn = tops[0][3] ?? 0, blink = 1; const from = V(0, 0, 0), aim = V(0, 0, 0), mid = V(0, 0, 0), p = V(0, 0, 0), q = V(0, 0, 0);
  const settle = (k) => { at = k; to = -1; const [x, y, z, ry] = tops[k]; sits.position.set(x, y, z); sits.rotation.y = turn = ry; sits.visible = true; flies.visible = false; };
  settle(0);
  const path = (k, out) => { const a = (1 - k) ** 2, b = 2 * k * (1 - k), c = k * k; return out.set(from.x * a + mid.x * b + aim.x * c, from.y * a + mid.y * b + aim.y * c, from.z * a + mid.z * b + aim.z * c); };
  const go = (k, t) => {
    to = k; t0 = t; from.set(...tops[at]); aim.set(...tops[k]); const d = from.distanceTo(aim);
    // (it drops off its perch, keeps low over the grass, and swings up into the next one)
    mid.lerpVectors(from, aim, 0.45); mid.y = Math.min(from.y, aim.y) - (aim.y > from.y ? 1.0 : -0.4); mid.z += (h1(t) - 0.5) * 2; sits.visible = false; flies.visible = true; since = d / 7.2;
  };
  if (HOLD.includes("fly")) { go(1, 0); }
  return {
    update(t, eye, still) {
      if (HOLD.includes("fly")) t = t0 + since * 0.33;
      if (to >= 0) {
        const k = Math.min(1, (t - t0) / since); if (k >= 1) { settle(to); return; }
        const e = k < 0.12 ? k * k / 0.24 : k - 0.06 , K = Math.min(1, e / 0.94); path(K, p); path(Math.min(1, K + 0.02), q); if (K >= 0.98) path(K - 0.02, q).sub(p).negate().add(p);
        flies.position.copy(p); const dx = q.x - p.x, dz = q.z - p.z, up = Math.atan2(q.y - p.y, Math.hypot(dx, dz)), rise = step(0.86, 1, k);
        flies.rotation.set(-up * 0.7 - rise * 0.9, Math.atan2(dx, dz), Math.sin(k * 5) * 0.12, "YXZ"); flies.position.y += 0.16 * rise + 0.08;
        // four slow beats and a glide, five and a glide
        const beat = t * TAU * 2.5, hard = Math.max(1 - step(0.08, 0.2, k), rise, step(-0.25, 0.15, Math.sin(t * 1.9))); uBeat.value.set(0.12 + 0.72 * hard * Math.sin(beat), -0.10 + 0.55 * hard * Math.sin(beat - 1.25)); return;
      }
      const near = Math.hypot(eye.x - sits.position.x, eye.z - sits.position.z), high = sits.position.y - eye.y;
      if (!still && !HOLD.includes("owl")) {
        if (at === 0 && near < 5.2) { go(eye.x > sits.position.x ? 1 : 2, t); return; }
        if (at !== 0 && t - t0 > 70 && Math.hypot(eye.x - tops[0][0], eye.z - tops[0][2]) > 13 && !HOLD) { go(0, t); return; }
      }
      // it looks: mostly at him, else about it, and always all at once
      if (t > next || still) {
        const n = Math.floor(t * 0.7), him = near < 22 && (still || h1(n) < 0.62); let a = him ? Math.atan2(eye.x - sits.position.x, eye.z - sits.position.z) - turn : (h1(n + 0.3) - 0.5) * 4.2; a = ((a + PI * 3) % TAU) - PI;
        want = Math.max(-2.5, Math.min(2.5, a)); wantNod = him ? Math.atan2(high + 0.43, Math.max(near, 1)) : (h1(n + 0.7) - 0.4) * 0.4; next = t + 1.4 + 4 * h1(n + 0.9);
      }
      if (still) { yaw = want; nod = wantNod; } else { yaw += (want - yaw) * 0.16; nod += (wantNod - nod) * 0.16; }
      head.rotation.set(nod, yaw, Math.sin(yaw * 0.7) * 0.06, "YXZ"); sits.scale.setScalar(1 + 0.006 * Math.sin(t * 1.7));
    },
  };
}

// ---------------------------------------------------------------- the trout
const LONG = 0.52, PULL = 9.81;
function troutShape() {
  const c = curve([[0, 0.006, 0.004], [0.04, 0.026, 0.016], [0.12, 0.048, 0.029], [0.24, 0.064, 0.036], [0.4, 0.071, 0.037], [0.58, 0.062, 0.031], [0.76, 0.042, 0.020], [0.9, 0.027, 0.011], [1, 0.028, 0.006]]);
  const fin = (f, tone = 1) => sheet(6, 4, f, (u, v) => on("fin", u * 0.96, v), tone), body = 0.84;
  const g = mergeGeometries([
    // (t 0: the ridge of its back; both sides wear the same skin)
    loft(26, 18, (s) => { const [, h, w] = c(s); return { p: V(LONG * (0.5 - body * s), 0.004 * Math.sin(s * PI), 0), a: V(0, h, 0), b: V(0, 0, w) }; }, (s, t) => on("trout", s, t < 0.5 ? t * 2 : 2 - t * 2)),
    // tail: two lobes and a shallow fork
    ...[1, -1].map((k) => fin((u, v) => { const y = k * v; return [LONG * (0.5 - body + 0.02) - u * (0.062 + 0.040 * v ** 1.6), y * (0.026 + 0.056 * u) + 0.002, 0.001 * k]; })),
    fin((u, v) => { const s = 0.40 + 0.13 * v; return [LONG * (0.5 - body * s) - 0.030 * u, c(s)[1] * 0.94 + u * 0.056 * (1 - 0.55 * v), 0]; }), // on its back
    fin((u, v) => { const s = 0.80 + 0.03 * v; return [LONG * (0.5 - body * s) - 0.018 * u, c(s)[1] * 0.92 + u * 0.017, 0]; }, 0.7),
    fin((u, v) => { const s = 0.70 + 0.085 * v; return [LONG * (0.5 - body * s) - 0.030 * u, -c(s)[1] * 0.92 - u * 0.043 * (1 - 0.6 * v), 0]; }),
    ...[1, -1].flatMap((k) => [fin((u, v) => { const s = 0.25 + 0.035 * v; return [LONG * (0.5 - body * s) - 0.050 * u, -c(s)[1] * 0.62 - u * 0.026, k * (c(s)[2] * 0.75 + u * 0.034)]; }), fin((u, v) => { const s = 0.50 + 0.03 * v; return [LONG * (0.5 - body * s) - 0.036 * u, -c(s)[1] * 0.90 - u * 0.022, k * (0.010 + u * 0.020)]; })]),
  ]);
  return g;
}
// one leap or one rise every eighteen seconds or so: where, when, which way
const EVERY = 18;
function rising(n) {
  const leap = h1(n * 3.1) < 0.62, z = 31.2 + 7.5 * h1(n * 1.7), x = 3.2 - 0.35 * (z - 23) + (h1(n * 2.3) - 0.5) * 9.5, way = (h1(n * 5.9) < 0.5 ? 0 : PI) + (h1(n * 7.7) - 0.5) * 1.3, up = 3.0 + 0.7 * h1(n * 9.1), along = 1.15 + 0.5 * h1(n * 4.3);
  return { n, leap, x, z, way, up, along, at: n * EVERY + 5 + 7 * h1(n * 6.1), air: (2 * up) / PULL };
}
async function trout(scene, low) {
  const uSwing = { value: 0 }, fish = stand(scene, troutShape(), await skin("trout", { cast: 0xa9cdf2, rough: 0.2, both: true, through: 0.04, tint: [0.9, 1, 1.05], relief: 0.7, tame: 0.05, uniforms: { uSwing }, vertex: [["#include <common>", "#include <common>\nuniform float uSwing;"], ["#include <begin_vertex>", `vec3 transformed = position; { float s = 0.5 - position.x / ${LONG.toFixed(2)}, w = 0.012 + 0.085 * s * s; transformed.z += w * sin(uSwing - s * 4.2) + 0.03 * sin(uSwing * 0.5) * (s - 0.5) * (s - 0.5); }`]] }), "trout", false);
  fish.visible = false;
  // what it throws up as it breaks the water, and as it falls back
  const many = low ? 34 : 70, b = new THREE.PlaneGeometry(1, 1), g = new THREE.InstancedBufferGeometry(); g.index = b.index; g.setAttribute("position", b.attributes.position); g.setAttribute("aId", new THREE.InstancedBufferAttribute(Float32Array.from({ length: many }, (_, i) => i), 1)); g.instanceCount = many;
  const u = { uAt: { value: new THREE.Vector4() }, uAgo: { value: -1 }, uGain: NIGHT.uMoonGain }, spray = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: u, transparent: true, premultipliedAlpha: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `attribute float aId; uniform vec4 uAt; uniform float uAgo; varying vec3 vQ;
float h(float n) { return fract(sin(n * 12.9898 + uAt.x * 3.1) * 43758.5453); }
void main() {
  float a = 6.2832 * h(aId), up = 0.7 + 2.1 * h(aId + 0.3) * h(aId + 0.6), out_ = 0.25 + 0.85 * h(aId + 0.8), t = uAgo - 0.05 * h(aId + 0.1), r = 0.0035 + 0.0085 * h(aId + 0.5) * h(aId + 0.2);
  vec3 v = vec3(cos(a) * out_, up, sin(a) * out_) + vec3(uAt.z, 0.0, uAt.w) * 0.35, p = vec3(uAt.x, 0.03, uAt.y) + v * t; p.y -= 4.9 * t * t; vec3 now = v - vec3(0.0, 9.81 * t, 0.0);
  vec4 c = viewMatrix * vec4(p, 1.0); vec2 s = (viewMatrix * vec4(now, 0.0)).xy; float l = length(s); s = l > 1e-3 ? s / l : vec2(0.0, 1.0);
  r = max(r, -c.z * 0.0011); vQ = vec3(position.xy * 2.0, t > 0.0 && p.y > 0.0 ? 1.0 : 0.0); c.xy += (s * position.y * (2.0 + min(l * 1.1, 4.0)) + vec2(-s.y, s.x) * position.x * 2.0) * r;
  gl_Position = vQ.z > 0.0 ? projectionMatrix * c : vec4(2.0, 2.0, 2.0, 1.0);
}`,
    fragmentShader: /* glsl */ `uniform float uGain; varying vec3 vQ;
void main() { float r = dot(vQ.xy, vQ.xy), l = exp(-r * 3.0) * smoothstep(1.0, 0.6, r); gl_FragColor = vec4(vec3(0.62, 0.74, 1.0) * uGain * 0.34 * l + vec3(0.02, 0.05, 0.03) * l, 0.0); 
  #include <colorspace_fragment>
}`,
  })); spray.name = "spray"; spray.frustumCulled = false; spray.visible = false; spray.renderOrder = 3; spray.userData.passable = true; scene.add(spray);
  let said = -1, back = -1;
  return {
    update(t, sound) {
      if (HOLD.includes("leap")) t = rising(2).at + rising(2).air * 0.45;
      const k = Math.floor(t / EVERY), e = [k, k - 1].map(rising).find((e) => t >= e.at), s = e ? t - e.at : -1, ring = (i, x, z, age) => RINGS.value[i].set(x, z, age >= 0 && age < 11 ? age : -1);
      if (!e || s > 14) { fish.visible = spray.visible = false; ring(0, 0, 0, -1); ring(1, 0, 0, -1); return; }
      const c = Math.cos(e.way), d = Math.sin(e.way), far = e.along * e.air, X2 = e.x + c * far, Z2 = e.z - d * far;
      if (e.n !== said && s < 1) { said = e.n; if (sound?.started) sound.shot("fish"); }
      if (!e.leap) { ring(0, e.x, e.z, s); ring(1, 0, 0, -1); fish.visible = spray.visible = false; return; }
      ring(0, e.x, e.z, s); ring(1, X2, Z2, s - e.air);
      fish.visible = s < e.air + 0.12; const f = s - 0.06, vy = e.up - PULL * f; fish.position.set(e.x + c * e.along * f, e.up * f - 0.5 * PULL * f * f - 0.02, e.z - d * e.along * f);
      fish.rotation.set(Math.sin(s * 5 + e.n) * 0.5, e.way, Math.atan2(vy, e.along * 1.5), "YZX"); uSwing.value = s * 27;
      const fell = s > e.air; spray.visible = s < e.air + 0.9; u.uAt.value.set(fell ? X2 : e.x, fell ? Z2 : e.z, c * e.along, -d * e.along); u.uAgo.value = fell ? s - e.air : s;
      if (fell && back !== e.n) { back = e.n; if (sound?.started) sound.shot("fish"); }
    },
  };
}

// ---------------------------------------------------------------- the loons
function loonShape() {
  // along x, 0 where the water is: s, x, y of its middle, half its height, half its breadth
  const c = curve([[0, 0.335, 0.050, 0.006, 0.006], [0.06, 0.310, 0.040, 0.050, 0.052], [0.2, 0.225, 0.020, 0.088, 0.098], [0.42, 0.075, 0.012, 0.104, 0.124], [0.64, -0.09, 0.010, 0.094, 0.114], [0.82, -0.225, 0.016, 0.062, 0.078], [0.94, -0.315, 0.026, 0.030, 0.042], [1, -0.372, 0.034, 0.006, 0.014]]);
  const n = curve([[0, 0.245, 0.060, 0.060, 0.052], [0.22, 0.300, 0.125, 0.043, 0.036], [0.45, 0.312, 0.190, 0.033, 0.028], [0.62, 0.318, 0.238, 0.035, 0.030], [0.78, 0.345, 0.268, 0.034, 0.029], [0.92, 0.385, 0.272, 0.022, 0.019], [1, 0.405, 0.268, 0.009, 0.008]]);
  const way = (s) => { const a = n(Math.max(0, s - 0.03)), b = n(Math.min(1, s + 0.03)); return Math.atan2(b[2] - a[2], b[1] - a[1]); };
  return mergeGeometries([
    loft(24, 22, (s) => { const [, x, y, h, w] = c(s); return { p: V(x, y, 0), a: V(0, h, 0), b: V(0, 0, w), sq: 0.92 }; }, (s, t) => on("loon", s, Math.min(1, (t < 0.5 ? t * 2 : 2 - t * 2) * 1.05))),
    loft(20, 16, (s) => { const [, x, y, r, w] = n(s), a = way(s); return { p: V(x, y, 0), a: V(-Math.sin(a) * r, Math.cos(a) * r, 0), b: V(0, 0, w) }; }, (s, t) => on("neck", t, 0.97 * (1 - s))),
    loft(6, 8, (s) => { const r = 0.0085 * (1 - s) ** 0.8 + 0.0008; return { p: V(0.398 + 0.078 * s, 0.267 - 0.006 * s, 0), a: V(0, r * 1.15, 0), b: V(0, 0, r * 0.8) }; }, (s, t) => on("horn", 0.7 + 0.3 * s, t)),
    ...[1, -1].map((k) => sheet(5, 5, (u, v) => { const x = u * 2 - 1, y = 1 - v * 2; return [0.352 + x * 0.0052, 0.277 + y * 0.0052, k * (0.0268 + 0.0025 * (1 - Math.min(1, x * x + y * y)))]; }, () => on("horn", 0.2, 0.2), 1.5)),
  ]);
}
async function loons(scene) {
  const g = loonShape(), m = await skin("loon", { rough: 0.42, both: true, through: 0.02, tint: [1, 1, 1], relief: 0.5, tame: 0.1 }), two = [0, 1].map((i) => stand(scene, g, m, "loon", false)), at = V(0, 0, 0), then = V(0, 0, 0);
  // a long slow eight across the moon's path; the second keeps to the first
  const way = (t, i, out) => { const a = t * 0.021 + 0.7 - i * 0.055, x = 9.5 * Math.sin(a), z = 41 + 4.2 * Math.sin(2 * a + 0.6); return out.set(x - 3.6 + i * 0.5 * Math.sin(t * 0.09), 0, z + i * (1.1 + 0.5 * Math.sin(t * 0.07 + 1))); };
  return {
    update(t) {
      two.forEach((o, i) => {
        way(t, i, at); way(t + 0.5, i, then); const dx = then.x - at.x, dz = then.z - at.z, v = Math.hypot(dx, dz) / 0.5; o.position.copy(at); o.position.y = 0.012 + 0.012 * Math.sin(t * 1.35 + i * 2);
        o.rotation.set(0.03 * Math.sin(t * 1.1 + i), Math.atan2(-dz, dx), 0.02 * Math.sin(t * 1.35 + i * 2 + 1), "YXZ"); WAKES.value[i].set(at.x, at.z, dx / (v * 0.5), dz / (v * 0.5));
      });
    },
  };
}

// ---------------------------------------------------------------- the geese
/** A skein of them before the moon: far enough off to stand still in the sky as he walks. */
function geese(scene) {
  const n = 11, one = [], id = [], off = [];
  const tri = (a, b, c) => one.push(...a, ...b, ...c);
  // seen from below and from the side: a long neck, a full body, wings of two joints (x along, y up, z out)
  const c = curve([[0, 0.52, 0.02, 0.008], [0.12, 0.44, 0.03, 0.020], [0.3, 0.28, 0.012, 0.022], [0.42, 0.18, 0, 0.055], [0.62, 0.0, -0.01, 0.085], [0.84, -0.2, 0, 0.055], [1, -0.36, 0.02, 0.012]]), R = 7, Q = 7, ring = (s) => { const [, x, y, r] = c(s); return Array.from({ length: Q }, (_, i) => [x, y + r * Math.cos((i / Q) * TAU), r * Math.sin((i / Q) * TAU)]); };
  for (let j = 0; j < R * 2; j++) { const a = ring(j / R / 2), b = ring((j + 1) / R / 2); for (let i = 0; i < Q; i++) { const k = (i + 1) % Q; tri(a[i], b[i], a[k]); tri(a[k], b[i], b[k]); } }
  for (const s of [1, -1]) { const row = [[0.14, 0.05, -0.12], [0.19, 0.22, -0.10], [0.15, 0.42, -0.08], [0.05, 0.62, -0.07], [-0.10, 0.82, -0.12]]; for (let i = 0; i < 4; i++) { const [a, z, b] = row[i], [d, w, e] = row[i + 1]; tri([a, 0.03, s * z], [b, 0.02, s * z], [d, 0.03, s * w]); tri([d, 0.03, s * w], [b, 0.02, s * z], [e, 0.02, s * w]); } }
  const N = one.length / 3, P = [];
  for (let k = 0; k < n; k++) { const arm = k === 0 ? 0 : k % 2 ? 1 : -1, r = Math.ceil(k / 2) + (arm > 0 && k > 6 ? 0.2 : 0); for (let i = 0; i < N; i++) { P.push(one[i * 3], one[i * 3 + 1], one[i * 3 + 2]); id.push(k); off.push(-r * 1.45 + (h1(k) - 0.5) * 0.5, (h1(k + 0.4) - 0.5) * 0.5, arm * r * 1.3 + (h1(k + 0.8) - 0.5) * 0.4); } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("aId", new THREE.Float32BufferAttribute(id, 1)); g.setAttribute("aOff", new THREE.Float32BufferAttribute(off, 3)); g.computeVertexNormals();
  const M = V(...MOON_DIR).normalize(), side = V(0, 1, 0).cross(M).normalize(), high = M.clone().cross(side), FAR = 104, u = { uTime: { value: 0 }, uFrom: { value: V(0, 0, 0) }, uGo: { value: V(0, 0, 0) }, uGain: NIGHT.uMoonGain, uShow: { value: 0 } };
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: u, side: THREE.DoubleSide, fog: false, transparent: true, premultipliedAlpha: true, depthWrite: false,
    vertexShader: /* glsl */ `attribute float aId; attribute vec3 aOff; uniform float uTime; uniform vec3 uFrom, uGo; varying vec3 vN, vD;
void main() {
  vec3 p = position; float x = abs(p.z), b = sin(uTime * 7.4 - x * 1.7 + aId * 1.9 + 0.35 * sin(uTime * 0.7 + aId)); if (x > 0.05) { float k = x - 0.05; p.y += k * (0.10 + 0.62 * b) + max(k - 0.3, 0.0) * 0.35 * b; p.z = sign(p.z) * (0.05 + k * (1.0 - 0.22 * b * b)); } p.y -= 0.035 * b;
  vec3 X = normalize(uGo), Z = normalize(cross(X, vec3(0.0, 1.0, 0.0))), Y = cross(Z, X), q = p * 1.15 + aOff * (1.0 + 0.05 * sin(uTime * 0.31 + aId)) + vec3(0.12 * sin(uTime * 0.5 + aId * 2.3), 0.10 * sin(uTime * 0.63 + aId * 1.7), 0.0);
  vec3 w = cameraPosition + uFrom + X * q.x + Y * q.y + Z * q.z; vN = X * normal.x + Y * normal.y + Z * normal.z; vD = normalize(uFrom);
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
}`,
    fragmentShader: /* glsl */ `uniform float uGain, uShow; varying vec3 vN, vD;
void main() { vec3 n = normalize(vN); float rim = pow(1.0 - abs(dot(n, vD)), 3.0), up = 0.5 + 0.5 * n.y; vec3 c = vec3(0.0016, 0.0022, 0.0032) * (0.5 + up) + vec3(0.62, 0.74, 1.0) * uGain * 0.014 * rim; gl_FragColor = vec4(c * uShow, uShow);
  #include <colorspace_fragment>
}`,
  })); o.name = "geese"; o.frustumCulled = false; o.renderOrder = 1; o.visible = false; o.userData.passable = true; scene.add(o);
  const LAST = 34, AGAIN = 118;
  return {
    update(t) {
      if (HOLD.includes("geese")) t = Math.floor(t / 1e6) * AGAIN + 21 + LAST * 0.5;
      const k = Math.floor((t - 21) / AGAIN), s = ((t - 21) % AGAIN) / LAST, show = t > 21 && s < 1 && NIGHT.uCover.value < 0.7; o.visible = show; if (!show) return;
      // from far off on one side, close by the moon, to far off on the other
      const w = k % 2 ? -1 : 1, a = (s - 0.5) * 2, x = w * a * 88, y = 1.5 + 6 * a * a * -0.4 + 5 * (h1(k + 0.2) - 0.5) * a; u.uFrom.value.copy(M).multiplyScalar(FAR).addScaledVector(side, x).addScaledVector(high, y); u.uGo.value.copy(side).multiplyScalar(w).addScaledVector(high, w * -0.03).addScaledVector(M, 0.22 * a); u.uTime.value = t; u.uShow.value = step(0, 0.06, s) * step(1, 0.94, s);
    },
  };
}

/** All of them. A thing that cannot be fetched is left out. returns { update(time, { eye, sound, still }) } */
export async function buildLife(scene, { light = false } = {}) {
  if (HOLD.includes("none")) return { update() {} };
  scene.updateMatrixWorld(true);
  const ray = new THREE.Raycaster(), stands = []; scene.traverse((o) => { if (/^crossing (crossbuck|telegraph)/.test(o.name)) stands.push(o); });
  const top = (x, z, y, ry) => { let best = null; for (const [a, b] of [[0, 0], [0.03, 0], [-0.03, 0], [0, 0.03], [0, -0.03], [0.07, 0], [-0.07, 0], [0, 0.07], [0, -0.07]]) { ray.set(V(x + a, 14, z + b), V(0, -1, 0)); for (const o of stands) { const h = ray.intersectObject(o, false)[0]; if (h && (!best || h.point.y > best.y)) best = h.point; } } return best ? [best.x, best.y - 0.004, best.z, ry] : [x, y, z, ry]; };
  // it sits with its back to the lake, face to the house's path
  const tops = [top(-0.815, 8.004, 3.0, PI + 0.35), top(POLES[2][0], POLES[2][1], 7.9, 2.2), top(POLES[3][0], POLES[3][1], 7.9, -2.4)];
  const all = (await Promise.all([owl(scene, tops), trout(scene, light), loons(scene), geese(scene)].map((p) => Promise.resolve(p).catch((e) => (console.warn("life:", e.message), null))))).filter(Boolean), [bird, fish, pair, skein] = all;
  return { tops, update(t, { eye, sound, still }) { bird?.update(t, eye, still); fish?.update(t, sound); pair?.update(t); skein?.update(t); } };
}
