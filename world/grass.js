// The meadow: every blade its own, round wherever he stands. One field of
// tufts follows the camera on a fixed grid (a tuft is drawn from its place's
// own dice, so nothing moves as he walks); a map of the clearing says where it
// grows, how tall, and how much of the sky reaches the ground there.
import { HILL_GLSL } from "./hill.js";
import * as THREE from "three";
import { WIND, WIND_GLSL } from "./wind.js";
import { leafy } from "./foliage.js";
import { CONTACT, CONTACT_GLSL } from "./tufts.js";

export const AREA = { x: -40, z: -34, w: 80, d: 61, n: [320, 244] }; // metres, and cells of a quarter metre
const TREADS = 14;
export const MEADOW = { tMeadow: { value: null }, uTread: { value: Array.from({ length: TREADS }, () => new THREE.Vector4(0, 0, 0, 0)) } };
export const MEADOW_GLSL = `vec4 fvMeadow(vec2 p) { return texture2D(tMeadow, (p - vec2(${AREA.x.toFixed(1)}, ${AREA.z.toFixed(1)})) / vec2(${AREA.w.toFixed(1)}, ${AREA.d.toFixed(1)})); }`;

const noise = (x, z) => {
  const h = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); }, X = Math.floor(x), Z = Math.floor(z), f = x - X, g = z - Z, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return (h(X, Z) * (1 - u) + h(X + 1, Z) * u) * (1 - v) + (h(X, Z + 1) * (1 - u) + h(X + 1, Z + 1) * u) * v;
};

/** The map. worn(x, z): 1 where nothing grows. trees: [x, z, spread]. things:
 *  what stands on the ground and keeps the sky off it, as { x0, z0, x1, z1,
 *  h } or { x, z, r, h }. r how thick, g how tall, b needles under a tree, a
 *  the sky's share. */
export function meadowMap({ worn, trees, things }) {
  const [W, H] = AREA.n, raw = new Float32Array(W * H), px = new Uint8Array(W * H * 4);
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) raw[j * W + i] = worn(AREA.x + ((i + 0.5) / W) * AREA.w, AREA.z + ((j + 0.5) / H) * AREA.d);
  const soft = (i, j) => { let s = 0; for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) s += raw[Math.min(H - 1, Math.max(0, j + b)) * W + Math.min(W - 1, Math.max(0, i + a))]; return s / 9; };
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const x = AREA.x + ((i + 0.5) / W) * AREA.w, z = AREA.z + ((j + 0.5) / H) * AREA.d, bare = soft(i, j);
    let shade = 0, sky = 1;
    for (const [tx, tz, r] of trees) {
      const d = Math.hypot(x - tx, z - tz);
      shade = Math.max(shade, 1 - Math.max(0, d - r * 0.55) / (r * 0.6 + 0.8));
      sky *= 1 - 0.6 * Math.exp(-Math.max(0, d - 0.2) / 0.45) - 0.28 * Math.max(0, 1 - d / (r * 1.3));
    }
    for (const t of things) {
      const d = t.r ? Math.max(0, Math.hypot(x - t.x, z - t.z) - t.r) : Math.hypot(Math.max(t.x0 - x, 0, x - t.x1), Math.max(t.z0 - z, 0, z - t.z1));
      sky *= 1 - (t.k ?? 0.62) * Math.exp(-d / (0.12 + 0.35 * Math.min(1.6, t.h)));
    }
    const drift = 0.62 * noise(x * 0.42 + 3, z * 0.42) + 0.38 * noise(x * 1.3, z * 1.3 + 9);
    const thick = Math.min(1, Math.max(0, 1.25 - bare * 1.45)) * (1 - 0.85 * Math.max(0, shade)) * (0.42 + 0.75 * Math.min(1, Math.max(0, (drift - 0.18) / 0.45)));
    const tall = (0.28 + 0.72 * Math.min(1, Math.max(0, (drift - 0.25) / 0.45))) * (1 - 0.55 * bare) * (1 - 0.5 * Math.max(0, shade));
    px.set([Math.min(255, thick * 255), Math.min(255, tall * 255), Math.max(0, shade) * 255, Math.max(0.12, sky) * 255], (j * W + i) * 4);
  }
  const t = new THREE.DataTexture(px, W, H, THREE.RGBAFormat);
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  return (MEADOW.tMeadow.value = t);
}

/** One ring of it: n by n tufts, step metres apart, seen from near to far
 *  metres off, blades a tuft, each `wide` across and cut in `cuts`. */
function ring({ n, step, near, far, blades, wide, cuts, tall }, uTarget) {
  const pos = [], idx = [], cell = new Float32Array(n * n * 2);
  for (let b = 0; b < blades; b++) {
    const at = pos.length / 3;
    for (let k = 0; k < cuts; k++) pos.push(-1, k / cuts, b, 1, k / cuts, b);
    pos.push(0, 1, b);
    for (let k = 0; k < cuts - 1; k++) idx.push(at + k * 2, at + k * 2 + 1, at + k * 2 + 2, at + k * 2 + 1, at + k * 2 + 3, at + k * 2 + 2);
    idx.push(at + cuts * 2 - 2, at + cuts * 2 - 1, at + cuts * 2);
  }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) cell.set([i - n / 2, j - n / 2], (j * n + i) * 2);
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setIndex(idx);
  // (in no order, so a share of them is the whole field, thinner)
  for (let i = n * n - 1, s = 7; i > 0; i--) { s = (s * 16807) % 2147483647; const j = s % (i + 1); for (let c = 0; c < 2; c++) { const v = cell[i * 2 + c]; cell[i * 2 + c] = cell[j * 2 + c]; cell[j * 2 + c] = v; } }
  g.setAttribute("aCell", new THREE.InstancedBufferAttribute(cell, 2));
  g.instanceCount = n * n;
  const uAt = { value: new THREE.Vector2() }, m = new THREE.MeshStandardMaterial({ roughness: 0.75, metalness: 0, side: THREE.DoubleSide });
  m.envMapIntensity = 0.025;
  leafy(m, {
    key: `grass${n}-${step}-${far}`, through: 0.45, tame: 0.02, sheen: 0.22, silver: 0.4, tint: [1.2, 1.1, 0.7], uniforms: { uAt, uTarget, uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, ...MEADOW, ...CONTACT },
    vertex: [["#include <common>", `#include <common>
${WIND_GLSL}
attribute vec2 aCell; uniform vec2 uAt, uTarget; uniform sampler2D tMeadow, tContact; uniform vec3 uPivot; uniform vec4 uTread[${TREADS}]; varying vec3 vBlade;
${MEADOW_GLSL}
${CONTACT_GLSL}
${HILL_GLSL}
float fvH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }`],
    ["#include <beginnormal_vertex>", `vec2 fc = floor(uAt / ${step.toFixed(3)} + 0.5) + aCell; float fb = position.z;
  vec2 fw = (fc + vec2(fvH(fc), fvH(fc + 17.3))) * ${step.toFixed(3)};
  vec4 fm = fvMeadow(fw); float r0 = fvH(fc + 5.7), r1 = fvH(fc + fb * 3.17 + 1.1), r2 = fvH(fc * 1.31 + fb * 7.7), r3 = fvH(fc.yx + fb * 5.3 + 2.9), dist = distance(fw, cameraPosition.xz);
  float grow = step(r0, fm.r) * ${near ? `smoothstep(${(near * 0.75).toFixed(2)}, ${near.toFixed(2)}, dist) * ` : ""}(1.0 - smoothstep(${(far * 0.72).toFixed(2)}, ${far.toFixed(2)}, dist));
  float kind = fvH(fc + 41.0), hh = (0.07 + ${tall.toFixed(2)} * fm.g * (kind > 0.9 ? 1.35 : 1.0)) * (0.55 + 0.6 * r1) * grow;
  float an = r2 * 6.2832; vec2 dir = vec2(cos(an), sin(an)), root = fw + (vec2(r3, r1) - 0.5) * ${(step * 0.95).toFixed(3)};
  float wa = fvWash(root), gu = fvGust(root) - wa; vec2 off = dir * (0.18 + 0.55 * r3) + uWindG.xy * gu * (0.5 + 0.3 * sin(uWTime * (2.0 + r1) - dot(root, uWindG.xy) * 1.9 + r2 * 2.0));
  off += vec2(-1.0, 0.4 * sign(root.y - uWash.z)) * wa * (0.75 + 0.35 * sin(uWTime * (7.0 + 3.0 * r1) + r2 * 6.0));
  float flat_ = 0.0;
  for (int i = 0; i < ${TREADS}; i++) { vec2 e = root - uTread[i].xy; float k = uTread[i].z * (1.0 - smoothstep(0.1, 0.36, length(e))); if (k > flat_) { flat_ = k; off = mix(off, normalize(e + 1e-3) * 1.1, k); } }
  hh *= mix(1.0, 0.8, step(0.9, r3)); float up = position.y, bend = up * up; vec2 sd = vec2(-dir.y, dir.x);
  // never thinner than the picture can draw it whole: narrower than a pixel, a
  // blade broke up into dots that crawled as he walked. What is drawn wider
  // than it grew takes on the colour of the field round it
  float wide = ${wide.toFixed(4)} * (0.7 + 0.6 * r3), least = dist * max(0.0011, 1.15 / (projectionMatrix[1][1] * uTarget.y)), over = 1.0 - min(1.0, wide / least);
  float wd = max(wide, least) * (1.0 - up * up * mix(0.75, 0.4, over)) * step(0.001, hh);
  vec3 fvPos = vec3(root.x + off.x * hh * bend, fvHill(root) + hh * up * (1.0 - 0.3 * min(1.0, dot(off, off))) * (1.0 - 0.82 * flat_), root.y + off.y * hh * bend);
  fvPos.xz += sd * position.x * wd;
  vec3 objectNormal = normalize(vec3(dir.x * 0.45 + sd.x * position.x * 0.5, 0.9, dir.y * 0.45 + sd.y * position.x * 0.5));
  // cured straw, olive, a little still green, dead grey; dark at the root, bleached at the tip
  vec3 tone = kind < 0.42 ? vec3(0.21, 0.155, 0.078) : kind < 0.72 ? vec3(0.105, 0.098, 0.042) : kind < 0.88 ? vec3(0.055, 0.078, 0.032) : vec3(0.15, 0.135, 0.105);
  // in drifts, as a hillside grows it: green and thick where the wet lies,
  // rust and dead grey on the dry swells, straw between (after Squall's field)
  vec2 dq = root * 0.19; float wetD = 0.5 + 0.5 * sin(dq.x * 1.7 + 1.9 * sin(dq.y * 1.3 + 0.7)) * sin(dq.y * 2.1 + 1.6 * sin(dq.x * 0.9 + 2.0)), rustD = 0.5 + 0.5 * sin(dq.x * 3.1 - dq.y * 1.4 + 2.3 * sin(dq.y * 1.9)); wetD = smoothstep(0.52, 0.86, wetD + 0.25 * (r2 - 0.5)); rustD = smoothstep(0.6, 0.95, rustD + 0.3 * (r1 - 0.5)) * (1.0 - wetD);
  vec3 mean_ = vec3(0.142, 0.119, 0.058); vec3 shift = mix(mix(vec3(1.0), vec3(0.5, 0.78, 0.52), wetD), vec3(1.02, 0.74, 0.6), 0.75 * rustD); tone *= shift; mean_ *= shift;
  tone = mix(tone, mean_, 0.7 * over);
  vBlade = tone * mix(0.7 + 0.6 * r1, 0.95, 0.5 * over) * mix(mix(0.16, 1.15, smoothstep(0.0, 0.85, up)), 0.68, 0.35 * over) * mix(0.45, 1.0, fm.a) * (1.0 - 0.33 * (1.0 - up) * fvContact(root));`],
    ["#include <begin_vertex>", "vec3 transformed = fvPos;"]],
    fragment: [["#include <common>", "#include <common>\nvarying vec3 vBlade;"], ["#include <color_fragment>", "diffuseColor.rgb = vBlade;"]],
  });
  const mesh = new THREE.Mesh(g, m);
  Object.assign(mesh, { name: "meadow", frustumCulled: false, receiveShadow: true });
  mesh.userData.passable = true;
  return { mesh, uAt, n, reach: (n / 2) * step, far };
}

export function buildMeadow(scene, { light, uTarget }) {
  const rings = light
    ? [ring({ n: 64, step: 0.16, near: 0, far: 6.5, blades: 6, wide: 0.0055, cuts: 2, tall: 0.36 }, uTarget), ring({ n: 80, step: 0.37, near: 5.4, far: 23, blades: 5, wide: 0.011, cuts: 1, tall: 0.36 }, uTarget)]
    : [ring({ n: 116, step: 0.125, near: 0, far: 8.5, blades: 6, wide: 0.0045, cuts: 3, tall: 0.36 }, uTarget), ring({ n: 128, step: 0.32, near: 7, far: 34, blades: 5, wide: 0.009, cuts: 1, tall: 0.36 }, uTarget)];
  for (const r of rings) scene.add(r.mesh);
  const fwd = new THREE.Vector3(), last = new THREE.Vector2(1e9, 0), marks = [];
  let k = 0;
  return {
    rings,
    /** A thinner field, for a machine that cannot keep up: k 0..2. */
    lean(k) { rings.forEach((r, i) => (r.mesh.geometry.instanceCount = Math.round(r.n * r.n * (i ? [1, 0.7, 0.45] : [1, 0.9, 0.75])[k]))); },
    update(t, camera, indoors) {
      // the field stands ahead of him, a little of it behind
      camera.getWorldDirection(fwd);
      const l = Math.hypot(fwd.x, fwd.z) || 1;
      for (const r of rings) r.uAt.value.set(camera.position.x + (fwd.x / l) * (r.reach * 0.72), camera.position.z + (fwd.z / l) * (r.reach * 0.72)), (r.mesh.visible = !indoors || r.far > 12);
      // where he has walked the grass lies down, and gets up again in nine seconds
      const x = camera.position.x, z = camera.position.z;
      if (Math.hypot(x - last.x, z - last.y) > 0.3) { last.set(x, z); marks[k] = t; MEADOW.uTread.value[k].set(x, z, 1, 0); k = (k + 1) % TREADS; }
      for (let i = 0; i < TREADS; i++) { const a = (t - (marks[i] ?? -99)) / 9; MEADOW.uTread.value[i].z = a < 1 && a >= 0 ? 1 - a * a : 0; }
    },
  };
}

/** His own prints in the earth: two dozen, the oldest fading, left and right
 *  in turn as he walks, only where the ground is soft enough to take one. */
export function buildPrints(scene, soft) {
  const N = 24, g = new THREE.PlaneGeometry(0.115, 0.3).rotateX(-Math.PI / 2), age = new Float32Array(N).fill(-99);
  g.setAttribute("aAge", new THREE.InstancedBufferAttribute(age, 1));
  const uT = { value: 0 }, m = new THREE.ShaderMaterial({
    uniforms: { uT }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    vertexShader: "attribute float aAge; uniform float uT; varying vec2 vU; varying float vK; void main(){ vU = uv; float a = uT - aAge; vK = smoothstep(0.0, 0.25, a)*(1.0 - smoothstep(35.0, 70.0, a)); gl_Position = projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position, 1.0); }",
    // a boot: the sole, the waist, the heel, and its cleats, pressed darker, ragged at the rim
    fragmentShader: `varying vec2 vU; varying float vK;
void main(){ vec2 p = (vU - 0.5)*vec2(0.115, 0.3); float r = sin(p.x*410.0 + sin(p.y*230.0)*2.0)*0.0016 + sin(p.y*350.0 + p.x*190.0)*0.0014;
  float sole = length((p - vec2(0.0, 0.055))/vec2(0.045, 0.082)), heel = length((p - vec2(0.0, -0.098))/vec2(0.034, 0.042));
  float d = min(sole, heel) + r*14.0, k = 1.0 - smoothstep(0.86, 1.0, d);
  float cleat = 0.65 + 0.35*smoothstep(-0.2, 0.4, sin(p.y*330.0 + abs(p.x)*90.0));
  float rim = smoothstep(0.98, 1.06, d)*(1.0 - smoothstep(1.06, 1.3, d));
  float a = k*cleat*0.62*vK; if (a + rim < 0.01) discard; gl_FragColor = vec4(vec3(0.0), a); }`,
  });
  const mesh = new THREE.InstancedMesh(g, m, N), M = new THREE.Matrix4(), last = new THREE.Vector2(1e9, 0);
  Object.assign(mesh, { name: "prints", frustumCulled: false, count: 0 });
  mesh.userData.passable = true;
  scene.add(mesh);
  let i = 0, side = 1;
  return (t, camera) => {
    uT.value = t;
    const x = camera.position.x, z = camera.position.z, dx = x - last.x, dz = z - last.y, d = Math.hypot(dx, dz);
    if (d < 0.68) return;
    last.set(x, z);
    if (d > 3 || !soft(x, z)) return;
    side = -side;
    const a = Math.atan2(-dx, -dz), px = x + Math.cos(a) * 0.1 * side, pz = z - Math.sin(a) * 0.1 * side;
    mesh.setMatrixAt(i, M.makeRotationY(a + side * -0.09).setPosition(px, 0.008, pz));
    age[i] = t; i = (i + 1) % N; mesh.count = Math.min(N, Math.max(mesh.count, i || N));
    mesh.instanceMatrix.needsUpdate = g.attributes.aAge.needsUpdate = true;
  };
}
