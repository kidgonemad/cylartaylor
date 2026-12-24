// Cylar Taylor's cabin (kidgonemad/cylartaylor): the insects round it. Small
// grey moths circle the porch bulb and the lantern, and some sit on the logs
// beside it; two big silk moths with eyes on their wings rest there too, and
// go up when someone comes near; dragonflies sit on the fence and the seat log
// and dart off over the grass; crickets hop out of the way by the fire; midges
// dance in the moon's light. Their skins: bake/insects.py. The fireflies are
// fire.js's. (lookdev: ?bugs=up holds all in the air, sit all at rest, none.)
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { photo, slopes, FINE } from "./tex.js";
import { leafy } from "./foliage.js";
import { NIGHT, MOON_DIR } from "./night.js";
import { LANTERN_FLAME } from "./yard.js";

const V = (x, y, z) => new THREE.Vector3(x, y, z), PI = Math.PI, TAU = PI * 2, HOLD = new URLSearchParams(globalThis.location?.search).get("bugs") ?? "";
const h1 = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
const soft = (u) => { const t = Math.max(0, Math.min(1, u)); return t * t * (3 - 2 * t); }, mix = (a, b, k) => a + (b - a) * k;
// the sheet: [left, top, right, bottom], 1024 wide, 768 high
const SHEET = { fore: [0, 0, 480, 320], hind: [480, 0, 800, 320], fore2: [800, 0, 1024, 140], hind2: [800, 140, 1024, 320], glass1: [0, 320, 768, 448], glass2: [0, 448, 768, 608], fur: [768, 320, 1024, 576], tail: [0, 608, 512, 704], shell: [512, 608, 768, 768], leg: [768, 576, 896, 704], eye: [896, 576, 1024, 704] };
const on = (name, u, v) => { const [a, b, c, d] = SHEET[name]; return [mix(a + 1.5, c - 1.5, u) / 1024, mix(b + 1.5, d - 1.5, v) / 768]; };

/** part: 0 the body, 1 a fore wing, 2 a hind wing; side: which way it lies; root: where it is hinged. */
function made(P, U, X, part = 0, side = 0, root = [0, 0, 0], tone = 1) {
  const g = new THREE.BufferGeometry(), n = P.length / 3, w = new Float32Array(n * 2), r = new Float32Array(n * 3), c = new Float32Array(n * 3).fill(tone);
  for (let i = 0; i < n; i++) { w[i * 2] = part; w[i * 2 + 1] = side; r.set(root, i * 3); }
  g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2)); g.setAttribute("color", new THREE.BufferAttribute(c, 3)); g.setAttribute("aWing", new THREE.BufferAttribute(w, 2)); g.setAttribute("aRoot", new THREE.BufferAttribute(r, 3)); g.setIndex(X); g.computeVertexNormals(); return g;
}
/** A round thing along a line: rows [x, y, z, half width, half height]. */
function round(rows, segs, skin, { tone = 1, flip = false } = {}) {
  const P = [], U = [], X = [], n = rows.length;
  rows.forEach(([x, y, z, a, b], j) => { const p = rows[Math.max(0, j - 1)], q = rows[Math.min(n - 1, j + 1)], d = V(q[0] - p[0], q[1] - p[1], q[2] - p[2]).normalize(), s = V(0, 1, 0.001).cross(d).normalize(), u = d.clone().cross(s); for (let i = 0; i <= segs; i++) { const t = (i / segs) * TAU - PI / 2, c = Math.cos(t) * a, e = Math.sin(t) * b; P.push(x + s.x * c + u.x * e, y + s.y * c + u.y * e, z + s.z * c + u.z * e); U.push(...on(skin, flip ? 1 - j / (n - 1) : j / (n - 1), i / segs)); } });
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < segs; i++) { const o = j * (segs + 1) + i; X.push(o, o + segs + 1, o + 1, o + 1, o + segs + 1, o + segs + 2); }
  return made(P, U, X, 0, 0, [0, 0, 0], tone);
}
/** One wing: its box laid out from the root sideways (long) and from the leading edge back (deep); root: where its root stands; lean: how far it is swept. */
function wing(skin, part, side, root, long, deep, at, lean, arch, high = 0) {
  const n = 7, m = 4, P = [], U = [], X = [], c = Math.cos(lean), s = Math.sin(lean);
  for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const u = i / n, v = j / m, x = u * long, z = (at - v) * deep; P.push(root[0] * side + (x * c - z * s) * side, root[1] + high + arch * long * Math.sin(u * 2.6) * (1 - 0.6 * v) - 0.02 * long * Math.cos(v * 9) * u, root[2] + x * s + z * c); U.push(...on(skin, u, v)); }
  for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const o = j * (n + 1) + i; side > 0 ? X.push(o, o + n + 1, o + 1, o + 1, o + n + 1, o + n + 2) : X.push(o, o + 1, o + n + 1, o + 1, o + n + 2, o + n + 1); }
  return made(P, U, X, part, side, [root[0] * side, root[1], root[2]]);
}
const line = (pts, r, skin = "leg", tone = 1) => round(pts.map(([x, y, z], i) => [x, y, z, r * (1 - 0.5 * i / pts.length), r * (1 - 0.5 * i / pts.length)]), 4, skin, { tone });
const both = (f) => [1, -1].flatMap(f);
/** A moth of wing length L, head to +z, belly at y 0. */
function moth(L, big) {
  const k = L / 0.066, b = (rows) => rows.map((r) => r.map((x) => x * k)), P = [round(b([[0, 0.006, 0.0215, 0.0006, 0.0006], [0, 0.0064, 0.0205, 0.0030, 0.0030], [0, 0.0066, 0.0180, 0.0036, 0.0034], [0, 0.0070, 0.0160, 0.0034, 0.0032], [0, 0.0080, 0.0125, 0.0062, 0.0056], [0, 0.0084, 0.006, 0.0074, 0.0066], [0, 0.0080, -0.001, 0.0062, 0.0058], [0, 0.0074, -0.006, 0.0062, 0.0056], [0, 0.0068, -0.014, 0.0058, 0.0050], [0, 0.0058, -0.022, 0.0040, 0.0036], [0, 0.0050, -0.0275, 0.0008, 0.0008]]), 12, "fur", { tone: big ? 1 : 0.62 })];
  for (const s of [1, -1]) {
    P.push(round(b([[s * 0.0031, 0.0066, 0.0212, 0.0002, 0.0002], [s * 0.0032, 0.0066, 0.0204, 0.0013, 0.0013], [s * 0.0033, 0.0066, 0.0190, 0.0015, 0.0015], [s * 0.0032, 0.0066, 0.0176, 0.0003, 0.0003]]), 7, "eye"));
    // the feelers: combs on the big one, threads on the small
    const F = b([[s * 0.0016, 0.0092, 0.0200], [s * 0.0046, 0.0104, 0.0244], [s * 0.0086, 0.0104, 0.0280], [s * 0.0128, 0.0094, 0.0298]]); P.push(line(F, 0.00035 * k, "fur", 0.7));
    if (big) for (let i = 0; i < 9; i++) { const t = (i + 0.6) / 9.5 * 3, j = Math.min(2, Math.floor(t)), f = t - j, q = F[j].map((x, c) => mix(x, F[j + 1][c], f)), l = 0.0040 * k * Math.sin((i + 1.2) / 10.6 * PI); for (const w of [1, -1]) P.push(line([q, [q[0] + s * l * (w > 0 ? 0.25 : 0.85), q[1] - 0.12 * l, q[2] + l * (w > 0 ? 0.95 : -0.5)]], 0.00022 * k, "fur", 0.75)); }
    for (const [z, x, e] of [[0.013, 0.016, 0.024], [0.008, 0.019, 0.008], [0.003, 0.016, -0.010]]) P.push(line(b([[s * 0.004, 0.005, z], [s * x * 0.6, 0.0072, mix(z, e, 0.55)], [s * x, 0.0002, e]]), 0.0006 * k, "fur", 0.5));
    P.push(wing(big ? "hind" : "hind2", 2, s, b([[0.0035, 0.0082, 0.004]])[0], L * 0.72, L * 0.72, 0.10, big ? -0.34 : -0.5, 0.045), wing(big ? "fore" : "fore2", 1, s, b([[0.0035, 0.0098, 0.0105]])[0], L, L * 0.66, 0.66, big ? 0.06 : -0.18, 0.05, 0.0006 * k));
  }
  return mergeGeometries(P);
}
function dragonfly(L, glass) {
  const W = both((s) => [wing("glass1", 1, s, [0.0022, 0.0122, 0.0105], L, L * 0.19, 0.42, 0.05, 0.015), wing("glass2", 2, s, [0.0022, 0.0116, 0.0035], L * 0.96, L * 0.235, 0.36, -0.10, 0.012)]);
  if (glass) return mergeGeometries(W);
  const P = [round([[0, 0.0094, 0.0245, 0.0008, 0.0008], [0, 0.0096, 0.0236, 0.0030, 0.0026], [0, 0.0100, 0.0205, 0.0036, 0.0032], [0, 0.0104, 0.0186, 0.0012, 0.0012], [0, 0.0102, 0.0165, 0.0030, 0.0036], [0, 0.0094, 0.0105, 0.0043, 0.0055], [0, 0.0094, 0.0030, 0.0038, 0.0050], [0, 0.0100, -0.0025, 0.0024, 0.0026]], 10, "shell", { tone: 0.7 }),
    round([[0, 0.0100, -0.002, 0.0022, 0.0024], [0, 0.0102, -0.0065, 0.0028, 0.0028], [0, 0.0102, -0.012, 0.0018, 0.0018], [0, 0.0098, -0.024, 0.0019, 0.0018], [0, 0.0092, -0.036, 0.0022, 0.0019], [0, 0.0086, -0.044, 0.0021, 0.0017], [0, 0.0083, -0.0495, 0.0013, 0.0011], [0, 0.0082, -0.0530, 0.0007, 0.0005]], 10, "tail")];
  for (const s of [1, -1]) { P.push(round([[s * 0.0020, 0.0106, 0.0246, 0.0004, 0.0004], [s * 0.0022, 0.0108, 0.0236, 0.0024, 0.0025], [s * 0.0024, 0.0110, 0.0215, 0.0029, 0.0030], [s * 0.0022, 0.0110, 0.0196, 0.0018, 0.0019], [s * 0.0020, 0.0108, 0.0188, 0.0003, 0.0003]], 9, "eye")); for (const [z, x, e] of [[0.0145, 0.0085, 0.0205], [0.0115, 0.0105, 0.0130], [0.0080, 0.0100, 0.0030]]) P.push(line([[s * 0.002, 0.0050, z], [s * x * 0.7, 0.0062, mix(z, e, 0.6)], [s * x, 0.0002, e]], 0.00042)); }
  return mergeGeometries(P);
}
function cricket() {
  const P = [round([[0, 0.0052, 0.0125, 0.0008, 0.001], [0, 0.0056, 0.0115, 0.0030, 0.0034], [0, 0.0060, 0.0092, 0.0036, 0.0040], [0, 0.0060, 0.0078, 0.0034, 0.0037], [0, 0.0060, 0.0040, 0.0040, 0.0041], [0, 0.0056, -0.002, 0.0041, 0.0040], [0, 0.0050, -0.008, 0.0036, 0.0035], [0, 0.0042, -0.0125, 0.0014, 0.0014]], 10, "shell")];
  for (const s of [1, -1]) { P.push(line([[s * 0.0014, 0.0078, 0.0118], [s * 0.006, 0.0125, 0.021], [s * 0.0125, 0.0120, 0.030], [s * 0.0185, 0.0085, 0.036]], 0.00016), line([[s * 0.0014, 0.0045, -0.0115], [s * 0.0042, 0.0046, -0.0195]], 0.0003));
    P.push(round([[s * 0.0042, 0.0045, -0.0005, 0.0011, 0.0013], [s * 0.0058, 0.0075, -0.0045, 0.0014, 0.0019], [s * 0.0066, 0.0112, -0.0098, 0.0008, 0.0009]], 6, "shell"), line([[s * 0.0066, 0.0114, -0.0100], [s * 0.0076, 0.0050, -0.0130], [s * 0.0084, 0.0004, -0.0160], [s * 0.0092, 0.0002, -0.0190]], 0.0005)); for (const [z, x, e] of [[0.0075, 0.0095, 0.0135], [0.0040, 0.0105, 0.0030]]) P.push(line([[s * 0.0025, 0.0035, z], [s * x * 0.65, 0.0060, mix(z, e, 0.5)], [s * x, 0.0002, e]], 0.00042)); }
  return mergeGeometries(P);
}

const FLAP = /* glsl */ `attribute vec2 aWing; attribute vec3 aRoot; attribute vec4 aPose;
// (a wing about its root: x how far up it stands, y and z how far the fore and the hind one are drawn back)
vec3 fvBug(vec3 p) { if (aWing.x < 0.5) return p; float up = aPose.x * (aWing.x > 1.5 ? 0.92 : 1.0), b = (aWing.x > 1.5 ? aPose.z : aPose.y), s = aWing.y; p.x *= s; float c = cos(b), d = sin(b); p = vec3(p.x * c + p.z * d, p.y, p.z * c - p.x * d); c = cos(up); d = sin(up); p = vec3(p.x * c - p.y * d, p.x * d + p.y * c, p.z); p.x *= s; return p; }`;
/** A kind of them, all drawn at once. */
async function kind(scene, name, geo, n, { glass = false, rough = 0.8, through = 0.12, cast = 0xffffff, bright = 1 } = {}) {
  const small = FINE ? "" : "1", [map, normalMap] = await Promise.all([photo("life/insects" + small), photo(`life/insects${small}-n`)]);
  const m = new THREE.MeshStandardMaterial({ map, normalMap, roughness: rough, metalness: 0, vertexColors: true, side: THREE.DoubleSide, alphaTest: glass ? 0.02 : 0.5, transparent: glass, depthWrite: !glass, alphaToCoverage: !glass && FINE });
  m.color.set(cast).multiplyScalar(bright); m.normalScale.set(1, -1); m.envMapIntensity = 0.03;
  slopes(leafy(m, { key: "bug" + (glass ? "g" : ""), through, tint: [1.1, 1, 0.8], tame: 0.35, sheen: glass ? 1 : 0.6, silver: glass ? 1 : 0.5, vertex: [["#include <common>", "#include <common>\n" + FLAP], ["#include <beginnormal_vertex>", "#include <beginnormal_vertex>\nobjectNormal = fvBug(objectNormal);"], ["#include <begin_vertex>", "vec3 transformed = fvBug(position - aRoot) + aRoot;"]] }));
  const o = new THREE.InstancedMesh(geo, m, n), pose = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); pose.setUsage(THREE.DynamicDrawUsage); geo.setAttribute("aPose", pose); o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  Object.assign(o, { name: "insect " + name, frustumCulled: false, receiveShadow: !glass, castShadow: false }); o.userData.moves = o.userData.passable = true; if (glass) o.renderOrder = 3; scene.add(o);
  return { put(i, m4, a, b, c) { o.setMatrixAt(i, m4); pose.setXYZW(i, a, b, c, 0); }, done() { o.instanceMatrix.needsUpdate = pose.needsUpdate = true; } };
}

const X = V(0, 0, 0), Y = V(0, 0, 0), Z = V(0, 0, 0), M = new THREE.Matrix4(), Q = V(0, 0, 0), R = V(0, 0, 0);
/** Standing at p, back to n, head to f. */
const stand = (p, n, f, k = 1) => { Y.copy(n).normalize(); Z.copy(f).addScaledVector(Y, -f.dot(Y)); if (Z.lengthSq() < 1e-8) Z.set(0.01, 0, 1).addScaledVector(Y, -Y.z); Z.normalize(); X.crossVectors(Y, Z); return M.makeBasis(X, Y, Z).scale(Q.setScalar(k)).setPosition(p); };

/** One that sits somewhere, goes up when he comes near or when it likes, and comes down at the next place.
 *  way(u, from, to, out, seed): where it is, u of the way. */
function sitter({ spots, near, stay, last, way, seed = 0 }) {
  let at = Math.floor(h1(seed) * spots.length) % spots.length, to = at, t0 = 0, up = false, next = null; const p = V(0, 0, 0), q = V(0, 0, 0), n = V(0, 1, 0), f = V(0, 0, 1);
  return (t, eye) => {
    next ??= t + stay * (0.3 + h1(seed + 1));
    const s = spots[at]; if (HOLD === "up") { up = true; to = (at + 1) % spots.length; t0 = t - last * (0.42 + 0.1 * h1(seed)); }
    if (!up && HOLD !== "sit" && (t > next || s.p.distanceTo(eye) < near)) { let best = -1; spots.forEach((c, i) => { if (i === at) return; const v = Math.min(3, c.p.distanceTo(eye)) + 0.8 * h1(seed + i + Math.floor(t)); if (v > best) { best = v; to = i; } }); up = true; t0 = t; }
    if (!up) return { p: s.p, n: s.n, f: s.f, fly: 0 };
    const u = (t - t0) / last; if (u >= 1 || u < 0) { up = false; at = to; next = t + stay * (0.5 + h1(t)); const e = spots[at]; return { p: e.p, n: e.n, f: e.f, fly: 0 }; }
    const e = spots[to]; way(u, s, e, p, t, seed); way(Math.min(1, u + 0.02), s, e, q, t + 0.02 * last, seed); const lift = soft(u * 7) * soft((1 - u) * 7);
    f.copy(q).sub(p); if (f.lengthSq() < 1e-9) f.copy(e.f); f.normalize(); n.copy(u < 0.5 ? s.n : e.n).multiplyScalar(1 - lift).add(R.set(0, lift, 0)); f.lerp(u < 0.5 ? s.f : e.f, 1 - lift); return { p, n, f, fly: lift };
  };
}

export async function buildInsects(scene, { light = false } = {}) {
  if (HOLD === "none") return { update() {} };
  scene.updateMatrixWorld(true);
  const ray = new THREE.Raycaster(), logs = [], rails = [], front = []; scene.traverse((o) => { if (/^walls (logs|bits)/.test(o.name)) front.push(o); if (/^fireside logs/.test(o.name)) logs.push(o); if (/^crossing fence/.test(o.name)) rails.push(o); });
  const top = (L, x, z, from = 3) => { let best = null; ray.set(V(x, from, z), V(0, -1, 0)); for (const o of L) { const h = ray.intersectObject(o, false)[0]; if (h && (!best || h.point.y > best.point.y)) best = h; } return best?.face && best.face.normal.y > 0.6 && best.point.y > 0.18 ? { p: best.point, n: best.face.normal.clone() } : null; };
  const UP = V(0, 1, 0), wall = (x, y, turn = 0) => { // (on the house's front, where a log stands out most)
    let best = null; for (const d of [0, -0.05, 0.05, -0.09, 0.09]) { ray.set(V(x, y + d, -1), V(0, 0, -1)); for (const o of front) { const h = ray.intersectObject(o, false)[0]; if (h && h.point.z < -2 && (!best || h.point.z > best.point.z + 0.004)) best = h; } }
    return best ? { p: best.point, n: best.face.normal.clone().transformDirection(best.object.matrixWorld).lerp(V(0, 0, 1), 0.6).normalize(), f: V(Math.sin(turn), Math.cos(turn), 0) } : null;
  };
  const seats = []; for (let i = 0; i < 260 && seats.length < 9; i++) { const s = top(logs, 1.2 + 6 * h1(i * 3.1), 16.8 + 6.4 * h1(i * 5.7 + 2), 1.6); if (s && !seats.some((o) => o.p.distanceTo(s.p) < 0.22)) seats.push({ ...s, f: V(Math.sin(i * 2.4), 0, Math.cos(i * 2.4)) }); }
  const posts = []; for (let i = 0; i < 120 && posts.length < 5; i++) if (rails.length) { const s = top(rails, 3.0 + 6.5 * h1(i * 2.3 + 1), 7.73 + 0.09 * (h1(i * 7.7) - 0.5), 2.4); if (s && s.p.y > 0.6 && !posts.some((o) => o.p.distanceTo(s.p) < 0.7)) posts.push({ ...s, f: V(Math.sin(i), 0, Math.cos(i)) }); }

  // the silk moths: on the logs beside the door, in the bulb's light
  const BULB = V(0, 2.2, -1.9), LAMP = V(...LANTERN_FLAME);
  const flutter = (u, s, e, out, t, seed) => { // up, round the bulb, down at the other place
    const k = soft(u), a = mix(Math.atan2(s.p.x - BULB.x, s.p.z - BULB.z), Math.atan2(e.p.x - BULB.x, e.p.z - BULB.z) + TAU, k), r = 0.42 + 0.16 * Math.sin(u * 9 + seed), w = soft(u * 4) * soft((1 - u) * 4);
    out.lerpVectors(s.p, e.p, k).lerp(R.set(BULB.x + Math.sin(a) * r, BULB.y - 0.12 + 0.22 * Math.sin(u * 13 + seed), BULB.z + 0.10 + Math.abs(Math.cos(a)) * r), w); out.x += 0.05 * w * Math.sin(t * 7.3 + seed); out.y += 0.06 * w * Math.sin(t * 9.1); out.z += 0.05 * w * Math.sin(t * 6.1 + 2); return out;
  };
  const places = [wall(1.06, 1.68, 0.25), wall(-1.05, 1.92, -0.3), wall(1.14, 2.0, -0.15), wall(-1.08, 1.45, 0.4)];
  const silk = [[places[0], places[2]], [places[1], places[3]]].filter((l) => l[0] && l[1]).map((spots, i) => sitter({ spots, near: 0.95, stay: 55, last: 6.5, way: flutter, seed: 3 + i * 5 }));
  // the grey ones: round the light, in and out, never still; three of them asleep on the logs
  const GREY = light ? 6 : 9, SLEEP = [wall(0.80, 2.02, 2.2), wall(-1.16, 1.72, 1.1), wall(1.22, 1.42, -0.8)].filter(Boolean);
  const round_ = (i, t, out) => { const by = i % 3 === 2 ? LAMP : BULB, w = 1.5 + 0.5 * h1(i), a = t * w * (i % 2 ? 1 : -1) + i * 2.1, r = (by === LAMP ? 0.17 : 0.24) + 0.10 * Math.sin(t * 0.9 + i * 1.7) + 0.07 * Math.sin(t * 2.7 + i), y = 0.13 * Math.sin(t * 1.7 + i * 2.3) + 0.06 * Math.sin(t * 4.9 + i); return out.set(by.x + Math.cos(a) * r + 0.03 * Math.sin(t * 6.1 + i), by.y + (by === LAMP ? 0.13 : -0.03) + y, by.z + Math.sin(a) * r * (by === LAMP ? 1 : 0.85) + (by === LAMP ? 0 : 0.06)); };
  // the dragonflies: straight, a stop in the air, straight again
  const dart = (u, s, e, out, t, seed) => { const N = 5, x = u * N, i = Math.min(N - 1, Math.floor(x)), f = soft(Math.min(1, (x - i) * 1.9)), P = (k, o) => (k <= 0 ? o.copy(s.p) : k >= N ? o.copy(e.p) : o.lerpVectors(s.p, e.p, k / N).add(R.set((h1(seed + k) - 0.5) * 2.6, 0.45 + 0.5 * h1(seed + k * 3), (h1(seed + k * 7) - 0.4) * 2.4))); P(i, out); const q = P(i + 1, DART); out.lerp(q, f); out.y += 0.012 * Math.sin(t * 5) * soft(u * 9) * soft((1 - u) * 9); return out; }, DART = V(0, 0, 0);
  const stay = [posts, seats.slice(0, 3), posts.slice().reverse()].filter((l) => l.length > 1).slice(0, light ? 2 : 3), flies = stay.map((spots, i) => sitter({ spots, near: 1.15, stay: 38, last: 5.5, way: dart, seed: 11 + i * 4 }));
  const hop = (u, s, e, out) => out.lerpVectors(s.p, e.p, u).setY(mix(s.p.y, e.p.y, u) + 4 * u * (1 - u) * (0.12 + 0.3 * s.p.distanceTo(e.p))), jump = [0, 1, 2].map((i) => seats.filter((_, k) => k % 3 === i)).filter((l) => l.length > 1).map((spots, i) => sitter({ spots, near: 0.7, stay: 26, last: 0.55, way: hop, seed: 23 + i * 3 }));
  const [big, grey, body, glass, chirp] = await Promise.all([silk.length && kind(scene, "silk", moth(0.074, true), silk.length, { cast: 0xffe9cf, bright: 1.45 }), kind(scene, "grey", moth(0.021, false), GREY + SLEEP.length), flies.length && kind(scene, "dragonfly", dragonfly(0.052, false), flies.length, { rough: 0.35, through: 0.02 }), flies.length && kind(scene, "dragonfly wings", dragonfly(0.052, true), flies.length, { glass: true, rough: 0.16, through: 0.5 }), jump.length && kind(scene, "cricket", cricket(), jump.length, { rough: 0.45, through: 0.02 })]);

  // ---- the midges: two loose pillars of them, each a speck that dances up and drops
  const n = light ? 90 : 170, id = new Float32Array(n * 4), at = new Float32Array(n * 12); for (let i = 0; i < n; i++) { id.set([i, i, i, i], i * 4); at.set([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], i * 12); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(at, 3)); g.setAttribute("aId", new THREE.BufferAttribute(id, 1)); g.setIndex(Array.from({ length: n }, (_, i) => [0, 1, 2, 0, 2, 3].map((k) => i * 4 + k)).flat());
  const U = { uTime: { value: 0 }, uMoonGain: NIGHT.uMoonGain, uShow: { value: 1 } }, sw = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, fog: false, premultipliedAlpha: true, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `attribute float aId; uniform float uTime; varying vec2 vQ; varying float vL;
float h(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
void main() { float a = h(aId + 0.3), b = h(aId + 7.7), c = h(aId + 3.1), t = uTime, s = step(0.5, fract(aId * 0.5)); vec3 o = s > 0.0 ? vec3(-2.4, 1.75, 11.2) : vec3(1.0, 1.6, 23.4);
  o += vec3(0.16 * sin(t * 0.23 + s), 0.1 * sin(t * 0.31), 0.14 * cos(t * 0.19 + s)); float r = 0.34 * sqrt(b), w = a * 6.283 + 0.6 * sin(t * (0.5 + c)); float f = fract(t * (0.55 + 0.4 * c) + a), y = f < 0.72 ? f / 0.72 : (1.0 - f) / 0.28;
  vec3 p = o + vec3(cos(w) * r + 0.03 * sin(t * 9.0 + aId), (c - 0.5) * 1.1 + 0.26 * y, sin(w) * r + 0.03 * cos(t * 8.0 + aId)), e = p - cameraPosition; float d = length(e), k = max(0.0021, d * 0.00085);
  vL = min(1.0, pow(0.0021 / k, 2.0)) * (0.10 + 1.6 * pow(max(dot(e / d, normalize(vec3(${MOON_DIR.map((v) => v.toFixed(3)).join(", ")}))), 0.0), 9.0)) * smoothstep(0.3, 0.8, d); vQ = position.xy; vec4 m = viewMatrix * vec4(p, 1.0); m.xy += position.xy * k * 1.6; gl_Position = projectionMatrix * m; }`,
    fragmentShader: /* glsl */ `uniform float uMoonGain, uShow; varying vec2 vQ; varying float vL; void main() { float r = length(vQ); gl_FragColor = vec4(vec3(0.62, 0.74, 1.0) * uMoonGain * 0.55 * vL * smoothstep(1.0, 0.3, r) * uShow, 0.0);
  #include <colorspace_fragment>
}` })); Object.assign(sw, { name: "midges", frustumCulled: false, renderOrder: 2 }); sw.userData.passable = true; scene.add(sw);

  const p = V(0, 0, 0), q = V(0, 0, 0), f = V(0, 0, 0), nn = V(0, 1, 0);
  return {
    seats, posts,
    /** Once a frame. fly: the mood's share of them (moods.js). */
    update(t, eye, fly = 1, bulb = 1) {
      silk.forEach((s, i) => { const b = s(t, eye), beat = b.fly * (0.35 + 1.0 * Math.sin(t * 34 + i)), rest = (1 - b.fly) * (0.05 + 0.03 * Math.sin(t * 0.7 + i) + 0.12 * Math.max(0, Math.sin(t * 0.17 + i * 2) - 0.86) * Math.sin(t * 40)); big.put(i, stand(b.p, b.n, b.f), beat + rest, -0.10 * (1 - b.fly) + 0.1 * b.fly, 0.05 * b.fly); });
      for (let i = 0; i < GREY; i++) { round_(i, t, p); round_(i, t + 0.03, q); f.copy(q).sub(p).normalize(); nn.set(-f.z * 0.5 * (i % 2 ? -1 : 1), 1, f.x * 0.5 * (i % 2 ? -1 : 1)); grey.put(i, stand(p, nn, f, (fly > 0.02 || i < 3) && (i % 3 === 2 || bulb > 0.2) ? 0.85 + 0.4 * h1(i + 0.5) : 0), 0.25 + 1.05 * Math.sin(t * 47 + i * 1.9), 0.1, 0.05); }
      SLEEP.forEach((s, i) => grey.put(GREY + i, stand(s.p, s.n, s.f, 1.1), 0.14 + 0.3 * Math.max(0, Math.sin(t * 0.21 + i * 2.6) - 0.93) * Math.sin(t * 52), 0.62, 0.75));
      flies.forEach((s, i) => { const b = s(t, eye), a = b.fly * 0.55 * Math.sin(t * 61 + i) + (1 - b.fly) * (-0.10 + 0.05 * soft(Math.sin(t * 0.5 + i) * 4)); stand(b.p, b.n, b.f, 1.15); body.put(i, M, a, 0, 0); glass.put(i, M, a, 0, 0); });
      jump.forEach((s, i) => { const b = s(t, eye); chirp.put(i, stand(b.p, b.n, b.f, 1.2), 0, 0, 0); });
      for (const k of [big, grey, body, glass, chirp]) if (k) k.done();
      U.uTime.value = t; U.uShow.value = fly; sw.visible = fly > 0.02;
    },
  };
}
