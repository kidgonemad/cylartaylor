// The yard: the car under its cover, the two-track road it came in on, a pole fence,
// and the spruces near the walk as whole trees rather than cards.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { cyl, rod, timber, solidLocal, runSolid, V3 } from "./kit.js";
import { WIND, WIND_GLSL } from "./wind.js";
import { leafy, cutout } from "./foliage.js";
import { photo, slopes } from "./tex.js";
import { pack, coat } from "./pack.js";
import { hillAt } from "./hill.js";

const H = Math.PI / 2;
export const TRUCK = { x: 8.3, z: 0.9, ry: -0.42 };
export const ROAD = [[7.4, 0.5], [12, -1.4], [16.5, -0.6], [22, 3.4], [31, 6.2], [52, 7]];

const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

/** What stands about outside, photo-scanned (pack.js): [what, size, x, y, z, turn, tip, light: only on a computer]. */
const YARD = [
  ["car", 1.12, TRUCK.x, 0, TRUCK.z, TRUCK.ry + H],
  ["rocker", 1.05, -2.35, 0.1, -1.5, 0.35],
  ["lantern", 0.85, 3.95, 0.858, -1.72, 0.9],
  ["crate", 0.95, 2.72, 0.1, -1.9, 0.06], ["can", 1.0, 2.62, 0.432, -1.88, 1.9],
  ["bucket", 0.9, -3.86, 0.1, -1.86, 0.5],
  ["broom", 0.95, -1.12, 0.1, -1.86, 0.1, -0.13],
  ["brasspot", 0.95, 4.86, 0.0, 19.42, 0.7],
  ["pit", 0.93, 4.0, -0.03, 20.0, 0.4],
  ["axe", 1.05, -5.2, 0.81, -2.05, -1.01, 2.0], // (bitten into the chopping block)
  ["spade", 1.05, -5.48, -0.05, -5.38, 0.1, -0.15],
  ["jerry", 1.0, 6.42, 0, -0.62, 0.5], ["tyre", 1.05, 5.16, -0.01, -3.5, H, -0.2],
];
/** The telegraph line along the track: where its poles stand. */
export const POLES = [-58, -34.5, -11.2, 18, 40, 62].map((x, i) => [x, 13.1 + (i % 2) * 0.12]);
/** The candle in the lantern on the barrel. */
export const LANTERN_FLAME = [3.945, 1.034, -1.724, 0.042, 9]; // (fire.js buildCandles)
export const GLOW_AT = V3(LANTERN_FLAME[0], LANTERN_FLAME[1] + 0.03, LANTERN_FLAME[2]);
export const carSolid = () => solidLocal(TRUCK.x, TRUCK.z, TRUCK.ry, -2.5, 2.5, -1.02, 1.02);
export const porchSolids = () => [...POLES.slice(2, 4).map(([x, z]) => solidLocal(x, z, 0, -0.18, 0.18, -0.18, 0.18)), solidLocal(6.42, -0.62, 0.5, -0.22, 0.22, -0.13, 0.13), solidLocal(5.16, -3.5, 0, -0.16, 0.16, -0.33, 0.33), solidLocal(2.72, -1.9, 0.06, -0.42, 0.42, -0.22, 0.22), solidLocal(-3.86, -1.86, 0, -0.18, 0.18, -0.18, 0.18), solidLocal(-2.35, -1.5, 0.35, -0.36, 0.36, -0.4, 0.4), solidLocal(3.95, -1.72, 0, -0.33, 0.33, -0.33, 0.33)];
export async function placeScans(scene) {
  const { head, shape } = await pack();
  await Promise.all(YARD.map(async ([f, s, x, y, z, ry, tip = 0]) => {
    const h = head[f], hold = new THREE.Group();
    // (its panes were scanned black; the candle's light falls on the lantern itself, on its frame and the wood round it)
    await Promise.all(h.parts.filter((q) => !/glass/.test(q.m)).map(async (q) => {
      const m = new THREE.Mesh(shape(h, q), await coat(q.m, f === "car" ? canvas : f === "pit" ? sooty : f === "lantern" ? (m) => glow(m, GLOW_AT) : null));
      m.castShadow = m.receiveShadow = m.userData.passable = true; hold.add(m);
    }));
    hold.position.set(x, y, z); hold.rotation.set(tip, ry, 0, "YXZ"); hold.scale.setScalar(s);
    hold.name = "scan " + f; hold.userData.passable = true;
    hold.updateMatrixWorld(true);
    scene.add(hold);
    if (f === "car") { hold.children.forEach(inward); scene.add(fallen(hold), ropes(hold)); }
  }));
  await telegraph(scene, head.pole, shape);
}
/** Its poles, and two wires that sag from one to the next. */
async function telegraph(scene, h, shape) {
  const M = POLES.map(([x, z], i) => new THREE.Matrix4().makeRotationY(H + 0.05 * Math.sin(i * 7)).premultiply(new THREE.Matrix4().makeRotationZ(0.018 * Math.sin(i * 5 + 1))).setPosition(x, -0.1, z).multiply(new THREE.Matrix4().makeScale(1.12, 1.12, 1.12)));
  for (const q of h.parts) {
    const m = new THREE.InstancedMesh(shape(h, q), await coat(q.m), M.length);
    M.forEach((k, i) => m.setMatrixAt(i, k)); m.castShadow = m.receiveShadow = m.userData.passable = true; m.frustumCulled = false; m.name = "poles"; scene.add(m);
  }
  const wire = [], N = 14, y = h.b[4] * 1.12 - 0.16;
  for (const off of [-0.52, 0.52]) for (let i = 0; i + 1 < POLES.length; i++) {
    const [x0, z0] = POLES[i], [x1, z1] = POLES[i + 1], sag = ((x1 - x0) / 24) ** 2 * 0.62 + (off > 0 ? 0.07 : 0), pts = Array.from({ length: N + 1 }, (_, k) => { const t = k / N; return V3(x0 + (x1 - x0) * t, y - sag * 4 * t * (1 - t), z0 + (z1 - z0) * t + off); });
    wire.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), N * 2, 0.0075, 4));
  }
  const w = new THREE.Mesh(mergeGeometries(wire), new THREE.MeshStandardMaterial({ color: 0x0b0c0e, roughness: 0.6, metalness: 0.4, envMapIntensity: 0.02 }));
  w.name = "wires"; w.userData.passable = true; scene.add(w);
}
/** The stones round the campfire: black where they face it, ash in the
 *  hollows. (The fire's lamp is a point a hand away and would burn them
 *  white: a flame is as wide as they are far from it.) */
function sooty(m) {
  const before = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    before?.(s, r);
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vPit, vPitN;").replace("#include <project_vertex>", "#include <project_vertex>\nvPit = (modelMatrix * vec4(transformed, 1.0)).xyz; vPitN = mat3(modelMatrix) * objectNormal;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vPit, vPitN; float fvHold = 1.0;")
      .replace("#include <map_fragment>", `#include <map_fragment>
{ vec2 q = vPit.xz - vec2(4.0, 20.0); float d = length(q), l = dot(diffuseColor.rgb, vec3(0.33)), face = dot(normalize(vPitN), vec3(-q.x, 0.25, -q.y) / max(d, 0.1));
  float soot = smoothstep(-0.3, 0.5, face + (l - 0.18) * 1.6) * (1.0 - smoothstep(0.5, 0.74, d)), bed = 1.0 - smoothstep(0.3, 0.5, d);
  diffuseColor.rgb = mix(vec3(l), diffuseColor.rgb, 0.8) * vec3(1.06, 0.96, 0.82) * mix(vec3(1.0), vec3(0.15, 0.125, 0.105), soot * 0.94);
  fvHold = mix(1.0, 0.07 + 0.1 * smoothstep(0.02, 0.24, vPit.y), smoothstep(-0.25, 0.35, face) * (1.0 - smoothstep(0.56, 0.86, d))); }`)
      .replace("#include <opaque_fragment>", "outgoingLight *= fvHold;\n#include <opaque_fragment>");
  };
  m.customProgramCacheKey = () => "fv-sooty";
}

// noise, and how far the cloth hangs out at a point s along the hem, y up: folds
// that start under the roof and deepen to the hem, a sharp crest and a wide lap
const CLOTH = `float cvH(vec2 p) { vec3 a = fract(vec3(p.xyx) * 0.1031); a += dot(a, a.yzx + 33.33); return fract((a.x + a.y) * a.z); }
float cvN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(cvH(i), cvH(i + vec2(1, 0)), f.x), mix(cvH(i + vec2(0, 1)), cvH(i + vec2(1, 1)), f.x), f.y); }
float cvHang(float s, float y) {
  float w = s * 2.7 + 0.9 * cvN(vec2(s * 1.1, y * 0.5)) + 0.35 * cvN(vec2(s * 4.0, y * 1.4)), f = abs(fract(w) * 2.0 - 1.0), big = cvN(vec2(floor(w + 0.5) * 7.3, 2.0));
  return pow(f, 2.2) * (0.25 + 0.75 * big) * (1.0 - smoothstep(0.3, 1.25, y));
}`;
/** The car's cover, a waxed canvas years out here: it hangs in folds to its hem,
 *  pulls in creases over the roof, is bleached on top and damp and green below. */
const TIES = [-1.42, -0.12, 1.3]; // where the ropes go over it, along the car
const CINCH = `float cvCinch(float x){ float k = 0.0; ${TIES.map((x) => `k += exp(-pow((x - (${x.toFixed(2)})) / 0.13, 2.0));`).join(" ")} return min(1.0, k); }`;
function canvas(m) {
  m.roughness = 1; m.metalness = 0;
  const AT = `${TRUCK.x.toFixed(2)}, 0.0, ${TRUCK.z.toFixed(2)}`, LOCAL = `float ca = cos(${TRUCK.ry.toFixed(3)}), sa = sin(${TRUCK.ry.toFixed(3)}); vec2 l = vec2(ca * q.x - sa * q.z, sa * q.x + ca * q.z), ln = vec2(ca * n.x - sa * n.z, sa * n.x + ca * n.z);`; // (l: along the car, across it)
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vCar, vCarN;\n" + CLOTH + CINCH).replace("#include <project_vertex>", `vCar = (modelMatrix * vec4(transformed, 1.0)).xyz; vCarN = mat3(modelMatrix) * objectNormal;
{ vec3 q = vCar - vec3(${AT}), n = normalize(vCarN); ${LOCAL} float s = atan(l.y * 2.6, l.x) * 2.3; vec2 o = normalize(vec2(l.x * 0.15, l.y));
  // (by place alone, so the panels stay sewn together)
  transformed += inverse(mat3(modelMatrix)) * vec3(ca * o.x + sa * o.y, 0.0, ca * o.y - sa * o.x) * cvHang(s, q.y) * 0.075 * (1.0 - 0.94 * cvCinch(l.x)) * smoothstep(0.27, 0.36, q.y); }
#include <project_vertex>`);
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
varying vec3 vCar, vCarN;
${CLOTH}
${CINCH}
float cvCloth = 0.0, cvHgt = 0.0;`)
      .replace("#include <map_fragment>", `#include <map_fragment>
{ vec3 q = vCar - vec3(${AT}), n = normalize(vCarN);
  ${LOCAL}
  // (the cover alone: the wheels and what shows under the hem keep the scan)
  cvCloth = smoothstep(0.27, 0.36, q.y);
  float side = max(1.0 - smoothstep(0.35, 0.8, abs(n.y)), 1.0 - smoothstep(0.55, 0.7, q.y)), low = 1.0 - smoothstep(0.35, 1.15, q.y), s = atan(l.y * 2.6, l.x) * 2.3;
  float tie = cvCinch(l.x), hang = cvHang(s, q.y) * (1.0 - 0.8 * tie);
  float r1 = 1.0 - abs(2.0 * cvN(vec2(l.x * 2.1 + l.y * 1.2, l.y * 0.8 - l.x * 0.5 + q.y) * 1.6) - 1.0), r2 = 1.0 - abs(2.0 * cvN(vec2(l.x * 1.1 - l.y * 2.0, l.y + l.x * 0.7 + q.y * 1.5) * 2.7 + 5.0) - 1.0);
  cvHgt = cvCloth * (hang * side * 0.075 + pow(r1, 4.0) * 0.016 + pow(r2, 5.0) * 0.008 + 0.0011 * cvN(l * 62.0 + q.y * 62.0));
  vec2 a = abs(n.y) > 0.6 ? l : vec2(s, q.y);
  float px = max(length(dFdx(a)), length(dFdy(a))), weave = mix(1.0, 0.82 + 0.36 * mix(cvN(a * vec2(900.0, 120.0)), cvN(a.yx * vec2(900.0, 120.0) + 9.0), step(0.5, fract(a.x * 260.0 + floor(a.y * 520.0) * 0.5))), 1.0 - smoothstep(0.0012, 0.005, px));
  float run = smoothstep(0.52, 0.8, cvN(vec2(s * 7.0, q.y * 0.6 + 3.0))) * side, blot = cvN(l * 1.3 + q.y) * 0.6 + cvN(l * 4.1 - q.y * 3.0) * 0.4;
  // (waxed canvas, tan once: the scan's cloth is a blue one)
  vec3 c = vec3(1.5, 1.2, 0.8) * (0.02 + dot(diffuseColor.rgb, vec3(0.3, 0.5, 0.2))) * weave * mix(0.72, 1.22, blot) * (1.0 - 0.4 * run) * (0.5 + 0.5 * mix(1.0, min(1.0, 0.3 + 1.4 * hang), side * (0.45 + 0.55 * low))) * (1.0 - 0.35 * tie * (1.0 - smoothstep(0.0, 0.06, abs(hang)))); // (the folds' own shade)
  c = mix(c, c * vec3(0.4, 0.5, 0.36), (1.0 - smoothstep(0.32, 0.8, q.y + 0.25 * (blot - 0.5))) * 0.85); // damp, and the green that comes with it
  c = mix(c, vec3(0.05, 0.062, 0.03), 0.5 * smoothstep(0.62, 0.86, cvN(l * 9.0 + 3.0) * 0.6 + cvN(l * 27.0) * 0.4) * smoothstep(0.3, 0.9, n.y));
  diffuseColor.rgb = mix(diffuseColor.rgb * 0.5, c, cvCloth); }`)
      .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
if (vCar.y < 0.66 && abs(vCarN.y) > 0.4 * length(vCarN)) { vec3 w = inverseTransformDirection(normal, viewMatrix); w.y *= 0.2; normal = normalize((viewMatrix * vec4(w, 0.0)).xyz); } // (a tuck in the hem the scan left facing up)
{ vec3 X = dFdx(-vViewPosition), Y = dFdy(-vViewPosition), r1 = cross(Y, normal), r2 = cross(normal, X); float d = dot(X, r1), hx = dFdx(cvHgt), hy = dFdy(cvHgt), far = 1.0 - smoothstep(0.02, 0.06, length(X));
  normal = normalize(abs(d) * normal - sign(d) * (hx * r1 + hy * r2) * far); }`);
  };
  m.customProgramCacheKey = () => "fv-canvas";
}
/** The scan has long flat panels close behind the cloth: drawn in towards the
 *  car's middle, so that no fold lets one through. */
function inward(o) {
  const g = o.geometry, I = g.index, at = [0, 1, 2].map(() => V3(0, 0, 0)), c = V3(TRUCK.x, 0.6, TRUCK.z), back = o.matrixWorld.clone().invert(), long = [];
  for (let f = 0; f < I.count; f += 3) {
    at.forEach((v, k) => v.fromBufferAttribute(g.attributes.position, I.getX(f + k)).applyMatrix4(o.matrixWorld));
    if (Math.max(at[0].distanceTo(at[1]), at[1].distanceTo(at[2]), at[2].distanceTo(at[0])) > 1.4 && Math.min(at[0].y, at[1].y, at[2].y) < 0.6) long.push(f, f + 1, f + 2);
  }
  if (!long.length) return;
  const n = g.attributes.position.count, ix = Array.from(I.array);
  for (const [name, a] of Object.entries(g.attributes)) {
    const s = a.itemSize, out = new Float32Array((n + long.length) * s);
    for (let i = 0; i < n * s; i++) out[i] = a.getComponent(Math.floor(i / s), i % s);
    long.forEach((f, j) => {
      const v = V3(0, 0, 0).fromBufferAttribute(a, I.getX(f));
      if (name === "position") v.applyMatrix4(o.matrixWorld).sub(c).multiply(V3(0.84, 0.94, 0.84)).add(c).applyMatrix4(back);
      for (let k = 0; k < s; k++) out[(n + j) * s + k] = v.getComponent(k);
    });
    g.setAttribute(name, new THREE.BufferAttribute(out, s));
  }
  long.forEach((f, j) => (ix[f] = n + j));
  g.setIndex(ix);
}
/** Three ropes over the cover, tied off under the sills: each lies taut on what
 *  it goes over, from one hem to the other. */
function ropes(car) {
  const ray = new THREE.Raycaster(), ca = Math.cos(TRUCK.ry), sa = Math.sin(TRUCK.ry), parts = [];
  const at = (a, b, y) => V3(TRUCK.x + ca * a + sa * b, y, TRUCK.z - sa * a + ca * b);
  for (const a of TIES) {
    const pts = [];
    for (let k = 0; k <= 60; k++) {
      const th = -1.95 + (3.9 * k) / 60, o = [Math.sin(th), Math.cos(th)], from = at(a, o[0] * 3, 0.75 + o[1] * 3);
      ray.set(from, at(a, 0, 0.75).sub(from).normalize());
      const h = ray.intersectObject(car, true)[0];
      if (h) { const d = 3 - h.distance + 0.012; pts.push([o[0] * d, 0.75 + o[1] * d]); }
    }
    // (taut: only the points a stretched line would touch)
    const hull = []; for (const p of pts) { while (hull.length > 1) { const [q, r] = [hull[hull.length - 2], hull[hull.length - 1]]; if ((r[0] - q[0]) * (p[1] - q[1]) - (r[1] - q[1]) * (p[0] - q[0]) >= 0) hull.pop(); else break; } hull.push(p); }
    if (hull.length < 4) continue;
    const e0 = hull[0], e1 = hull[hull.length - 1], line = [[e0[0] * 0.86, 0.2], ...hull, [e1[0] * 0.86, 0.2]].map(([b, y]) => at(a, b, y));
    const path = new THREE.CurvePath(); for (let i = 1; i < line.length; i++) path.add(new THREE.LineCurve3(line[i - 1], line[i]));
    parts.push(new THREE.TubeGeometry(path, 90, 0.011, 6));
  }
  const m = new THREE.Mesh(mergeGeometries(parts), new THREE.MeshStandardMaterial({ color: 0x8d7a58, roughness: 1 }));
  m.material.envMapIntensity = 0.025; m.material.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec2 vLay;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvLay = uv;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec2 vLay;").replace("#include <map_fragment>", "#include <map_fragment>\n{ float w = fract(vLay.x * 190.0 + vLay.y * 3.0), f = max(fwidth(vLay.x) * 190.0, 1e-4); diffuseColor.rgb *= mix(0.35 + 0.95 * smoothstep(0.0, 0.3, w) * smoothstep(1.0, 0.7, w), 0.85, smoothstep(0.25, 0.6, f)); }");
  }; m.material.customProgramCacheKey = () => "fv-rope";
  m.name = "car ropes"; m.castShadow = m.receiveShadow = true; m.userData.passable = true;
  return m;
}
/** What came down on it since: aspen leaves and spruce needles, where they'd lie. */
function fallen(car) {
  const ray = new THREE.Raycaster(), down = V3(0, -1, 0), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), up = V3(0, 1, 0), C = new THREE.Color(), list = [];
  for (let k = 0; list.length < 170 && k < 420; k++) {
    const a = (hash(k) - 0.5) * 4.6, b = (hash(k + 0.4) - 0.5) * 1.7, ca = Math.cos(TRUCK.ry), sa = Math.sin(TRUCK.ry);
    ray.set(V3(TRUCK.x + ca * a + sa * b, 4, TRUCK.z - sa * a + ca * b), down);
    const h = ray.intersectObject(car, true)[0];
    if (!h || h.point.y < 0.7) continue;
    const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (n.y < 0) n.negate();
    if (n.y < 0.72 + 0.2 * hash(k + 0.7)) continue; // (off a slope they slide)
    list.push([h.point, n, k]);
  }
  // an aspen's leaf: round, drawn to a point, on a long thin stalk
  const o = new THREE.Shape(); o.moveTo(0.02, -0.42); o.bezierCurveTo(0.42, -0.5, 0.62, -0.05, 0.36, 0.2); o.quadraticCurveTo(0.16, 0.4, 0, 0.62); o.quadraticCurveTo(-0.16, 0.4, -0.36, 0.2); o.bezierCurveTo(-0.62, -0.05, -0.42, -0.5, -0.02, -0.42); o.lineTo(-0.05, -1.0); o.lineTo(-0.01, -1.0);
  const g = new THREE.ShapeGeometry(o, 5).rotateX(-H), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, 0.35 * Math.abs(p.getX(i)) + 0.2 * p.getZ(i) ** 2);
  g.computeVertexNormals();
  const m = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ roughness: 0.85, side: THREE.DoubleSide, envMapIntensity: 0.025 }), list.length);
  list.forEach(([at, n, k], i) => {
    const needle = k % 5 > 1, s = needle ? 1 : 0.03 + 0.02 * hash(k + 3);
    Q.setFromUnitVectors(up, n).multiply(new THREE.Quaternion().setFromAxisAngle(up, hash(k + 5) * 6.28));
    m.setMatrixAt(i, M.compose(at.clone().addScaledVector(n, 0.003), Q, needle ? V3(0.003, 0.003, 0.01 + 0.012 * hash(k + 4)) : V3(s, s, s * 1.15)));
    m.setColorAt(i, needle ? C.setRGB(0.07, 0.05, 0.028) : C.setHex([0xa08a35, 0x7a5a30, 0x8f7a2c, 0x5c4030][k % 4]));
  });
  m.name = "car leaves"; m.receiveShadow = true; m.userData.passable = true;
  return m;
}

/** A candle's light on one thing beside it: too small for a lamp of its own. */
function glow(m, at) {
  const before = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    before?.(s, r);
    s.uniforms.uWTime = WIND.uWTime;
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vGlow;").replace("#include <project_vertex>", "#include <project_vertex>\nvGlow = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vGlow; uniform float uWTime;").replace("#include <opaque_fragment>", `{ vec3 to = vec3(${at.toArray().map((v) => v.toFixed(3))}) - vGlow, gn = normalize(cross(dFdx(vGlow), dFdy(vGlow))); if (dot(gn, cameraPosition - vGlow) < 0.0) gn = -gn;
  float d2 = dot(to, to) + 0.009; outgoingLight += diffuseColor.rgb * vec3(1.0, 0.52, 0.2) * (0.011 * (0.25 + 0.75 * max(dot(gn, to) / sqrt(d2), 0.0)) / d2 * (0.9 + 0.1 * sin(uWTime * 9.0) * sin(uWTime * 5.3))); }
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => "fv-glow";
}

/** A pole fence along the meadow's railway side, open where the path goes through. */
export function buildFence(P, cap, fine) {
  const out = [], z = 7.7, cut = fine ? { around: 14, step: 0.09, wild: 1.6 } : { around: 8, step: 0.4, wild: 1.4 };
  for (const [a, b] of [[-19, -1.1], [2.9, 20]]) {
    const n = Math.round((b - a) / 2.5), at_ = (i) => [a + ((b - a) * i) / n, z + Math.sin(i * 2.1 + a) * 0.12];
    for (let i = 0; i <= n; i++) {
      const [x, zz] = at_(i), top = 1.1 + hash(i + a) * 0.16, X = x + (hash(i) - 0.5) * 0.12, Z = zz + (hash(i + 5) - 0.5) * 0.12, r = 0.062 + 0.018 * hash(i * 7 + a);
      P.add("fence", timber(V3(x, -0.1, zz), V3(X, top, Z), r, { ...cut, r1: r * 0.92 }));
      P.add("sawn", cap(r * 0.93, 1, i * 3.3 + a, 16).rotateZ(H).translate(X, top + 0.002, Z));
      if (i === n) break;
      const [x2, z2] = at_(i + 1);
      for (const [k, y] of [0.42, 0.72, 1.0].entries()) {
        // (one in seven has come down at one end)
        const d = (hash(i * 3 + k) - 0.5) * 0.12, down = hash(i * 5.7 + k * 1.9 + a) < 0.14 ? 0.3 + 0.08 * k : 0, e = (hash(i * 3 + k + 50) - 0.5) * 0.12 - down, q = 0.034 + 0.018 * hash(i * 11 + k), over = 0.1 + 0.2 * hash(i * 13 + k), flip = hash(i * 17 + k) < 0.5;
        const p0 = V3(x - over, y + d, zz + 0.09 + 0.02 * k), p1 = V3(x2 + 0.1 + 0.2 * hash(i * 19 + k), y + e, z2 + 0.09 + 0.02 * k);
        P.add("fence", timber(p0, p1, flip ? q : q * 0.72, { ...cut, r1: flip ? q * 0.72 : q }));
        for (const [w, s] of [[p0, -1], [p1, 1]]) P.add("sawn", cap((s < 0) === flip ? q : q * 0.72, s, i * 7.1 + k + s, 12).translate(w.x + s * 0.002, w.y, w.z));
      }
    }
    out.push(runSolid([a, z + 0.03], [b, z + 0.03], 0.13));
  }
  return out;
}

/** The spruces near the walk, grown from the twigs of a real tree (Poly Haven's scanned fir, CC0),
 *  set in whorls as a spruce sets them. Its needled twigs are photographed, laid together
 *  to whole boughs of some forty shoots (bake/bough.py: four of them), and every one of the
 *  three thousand boughs is a bent card of its own, in the wind with the limb
 *  it is on. [x, z, spread, height] each; bark: the material of the wood. */
export async function plantNear(scene, P, pines, { light = false, bark, young = [], mid = [], dense = light ? 1 : 1.15 } = {}) {
  const at = (f) => new URL(f, import.meta.url).href, tag = light ? "1" : "";
  const [map, normalMap] = await Promise.all([photo("trees/fir" + tag), photo("trees/fir" + tag + "-n")]);
  // a bough: a metre by 0.625, hanging a little toward its tip and to either side
  const frames = [0, 1, 2, 3].map((k) => ({ R: [[1, 0, 0], [0, 1, 0], [0, 0, 1]], w: [1, 0.625], m: [0, 0], net: [0, 1, 2, 3, 4].map((b) => [0, 1, 2, 3, 4].map((a) => 0.05 - 0.007 * a * a - (0.018 + 0.006 * (k % 2)) * (b - 2) ** 2 + 0.012 * Math.sin(a * 2.1 + b * 1.7 + k * 2))) }));
  // one bent card to a shape: a net over its flat side, sagging as the twig does
  const card = (N) => ({ R, w, m, net }, s) => {
    const pos = [], uv = [], idx = [], out = (x, y, z) => [R[0][0] * x + R[1][0] * y + R[2][0] * z, R[0][1] * x + R[1][1] * y + R[2][1] * z, R[0][2] * x + R[1][2] * y + R[2][2] * z];
    for (let b = 0; b <= N; b++) for (let a = 0; a <= N; a++) {
      pos.push(...out(m[0] + w[0] * (a / N - 0.5), m[1] + w[1] * (b / N - 0.5), net[(b * 4) / N][(a * 4) / N]));
      uv.push(((s % 2) + a / N) / 2, (Math.floor(s / 2) + 1 - b / N) / 2);
      if (a < N && b < N) { const p = b * (N + 1) + a; idx.push(p, p + 1, p + N + 2, p, p + N + 2, p + N + 1); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    return g;
  };
  // (the young ones further off: a net of four to a card)
  const cards = [...frames.map(card(light ? 2 : 4)), ...frames.map(card(2))], lists = cards.map(() => []), wood = [], up = V3(0, 1, 0), M = new THREE.Matrix4(), T = new THREE.Matrix4(), Q = new THREE.Quaternion();
  // each is grown: the scanned twigs set in whorls, a long
  // bough of several, a short one of one, each spring's ring a little over the last
  {
    const X = V3(0, 0, 0), Y = V3(0, 0, 0), Z = V3(0, 0, 0), B = new THREE.Matrix4(), F = frames.map(({ R: r }) => new THREE.Matrix4().set(r[0][0], r[0][1], r[0][2], 0, r[1][0], r[1][1], r[1][2], 0, r[2][0], r[2][1], r[2][2], 0, 0, 0, 0, 1));
    const stick = (a, b, r0, r1, sway, n = 4) => { const g = rod(a, b, r0, n, r1); g.deleteAttribute("uv"); const p = g.attributes.position.count, s = new Float32Array(p * 4); for (let i = 0; i < p; i++) s.set(sway, i * 4); g.setAttribute("aSway", new THREE.BufferAttribute(s, 4)); wood.push(g); };
    // [x, z, height, near the walk, how wide for its height, old: bare below, its boughs hanging]
    [...young, ...pines.map(([x, z, , h], i) => [x, z, h, true, 0.15 + 0.035 * hash(i + 31), 0.13 + 0.09 * hash(i + 77)]), ...mid.map(([x, z, h], i) => [x, z, h, false, 0.145 + 0.05 * hash(i + 131), h < 11 ? 0.03 : 0.05 + 0.1 * hash(i + 177), light ? 2 : 1.75])].forEach(([x, z, h, close, slim = 0.31, old = 0, big = 1], k) => {
      // (big: one that is only seen from far off: fewer twigs, each so much larger)
      const beat = hash(k + 190) * 6.283, D = (i) => hash(k * 331.7 + i * 1.913), many = old ? Math.round((dense * h * (1 - old)) / (light ? 0.52 : 0.36) / big ** 0.8) : Math.round((light ? 9 : 13) + h * (light ? 1.6 : 2.6)), lean = old ? [(D(1) - 0.5) * 0.03, (D(2) - 0.5) * 0.03] : [(D(1) - 0.5) * 0.06, (D(2) - 0.5) * 0.06];
      let c = 5;
      const twig = (px, py, pz, az, dr, s, roll, f) => {
        s *= big;
        const kind = Math.floor(D(c++) * 3.999);
        X.set(Math.cos(az) * Math.cos(dr), Math.sin(dr), Math.sin(az) * Math.cos(dr)); Y.set(-Math.sin(az), roll, Math.cos(az)).normalize(); Z.crossVectors(X, Y).normalize(); if (Z.y < 0) { Y.negate(); Z.negate(); } Y.crossVectors(Z, X);
        const L = frames[kind].w[0] * 0.47 * s;
        B.makeBasis(X, Y, Z).multiply(F[kind]).scale(V3(s, s, s)).setPosition(px + X.x * L, py + X.y * L, pz + X.z * L);
        const d = Math.hypot(B.elements[12] - x, B.elements[14] - z), v = (0.5 + 0.5 * f) * (0.85 + 0.3 * D(c++));
        lists[kind + (close && B.elements[13] < 5 ? 0 : 4)].push([B.clone(), [x, z, beat, Math.min(1, d / 2.4)], big > 1 ? 0.3 * D(c++) : D(c++), v]);
        return L * 2;
      };
      for (let i = 0; i < many; i++) {
        const t = Math.pow(i / many, 0.92), y = old ? h * (old + (0.965 - old) * t) : h * (0.035 + 0.93 * t), reach = (slim * h * Math.pow(1 - t, 0.85) * (old ? Math.min(1, 0.55 + t * 4) : 1) + 0.07) * (old ? 0.72 + 0.5 * D(c++) : 0.8 + 0.4 * D(c++)), m = t > 0.86 ? 4 : light || big > 1 ? 5 : 6, a0 = i * 2.4 + D(c++);
        for (let j = 0; j < m; j++) {
          const az = a0 + ((j + (D(c++) - 0.5) * 0.5) / m) * 6.283, L = reach * (0.7 + 0.5 * D(c++)), dr = (old ? 0.95 * t - 0.42 : 0.62 * t - 0.16) + (D(c++) - 0.5) * 0.24, ox = x + lean[0] * y, oz = z + lean[1] * y;
          // out along the bough, a twig to either side in turn, the last one its tip
          const s0 = Math.min(1.15, Math.max(0.22, L / 0.98)), n = L > 1.15 ? Math.ceil((L - 0.75) / 0.42 / big ** 1.4) : 0;
          for (let e = 0; e < n; e++) { const q = 0.12 + (e / n) * (1 - 0.7 / L), d = L * q; twig(ox + Math.cos(az) * Math.cos(dr) * d, y + Math.sin(dr) * d - 0.05 * d * d, oz + Math.sin(az) * Math.cos(dr) * d, az + (e % 2 ? 0.7 : -0.7), dr - 0.08, 0.72 + 0.25 * D(c++), (D(c++) - 0.5) * 0.5, 0.3 + q * 0.6); }
          const d = Math.max(0, L - 0.94 * s0); twig(ox + Math.cos(az) * Math.cos(dr) * d, y + Math.sin(dr) * d - 0.05 * d * d, oz + Math.sin(az) * Math.cos(dr) * d, az, dr, s0, (D(c++) - 0.5) * 0.6, 1);
          if (old && !light && big === 1 && L > 0.7) stick(V3(ox, y, oz), V3(ox + Math.cos(az) * Math.cos(dr) * L * 0.86, y + Math.sin(dr) * L * 0.86 - 0.037 * L * L, oz + Math.sin(az) * Math.cos(dr) * L * 0.86), 0.007 + 0.009 * L, 0.004, [x, z, beat, 0.25]);
          // what hangs from it: an old bough is a curtain, a young one a comb
          const hang = Math.round(((light ? 0.6 : 1.1) / big ** 2) * L * Math.min(1.6, 0.5 + h * 0.09) + D(c++) * 0.8);
          for (let e = 0; e < hang; e++) { const q = 0.2 + 0.72 * D(c++), k2 = L * q; twig(ox + Math.cos(az) * Math.cos(dr) * k2, y + Math.sin(dr) * k2 - 0.05 * k2 * k2, oz + Math.sin(az) * Math.cos(dr) * k2, az + (D(c++) - 0.5) * 1.5, dr - 0.55 - 0.5 * D(c++), 0.42 + 0.34 * D(c++), (D(c++) < 0.5 ? -1 : 1) * (0.8 + D(c++)), 0.25 + q * 0.5); }
        }
      }
      for (let j = 0; j < 3; j++) twig(x + lean[0] * h, h * 0.93, z + lean[1] * h, j * 2.1, 1.25, Math.min(0.8, 0.12 * h + 0.12), 0, 1);
      // the stem: an old one spreads into its roots, and keeps the dead stubs of the boughs it has lost
      const r0 = old ? 0.03 + h * 0.0098 : 0.012 + h * 0.0085, N = old ? (big > 1 ? 7 : light ? 10 : 18) : light ? 5 : 7;
      const g = new THREE.CylinderGeometry(0.006, r0, h, N, old ? (big > 1 ? 7 : light ? 14 : 30) : 3, true).translate(0, h / 2, 0), p = g.attributes.position, sway = new Float32Array(p.count * 4);
      for (let i = 0; i < p.count; i++) {
        const f = Math.max(0, p.getY(i) / h), y = old ? h * Math.pow(f, 1.7) : p.getY(i), a = Math.atan2(p.getZ(i), p.getX(i));
        let q = Math.hypot(p.getX(i), p.getZ(i)); if (old) q = (0.006 + (r0 - 0.006) * Math.pow(Math.max(0, 1 - y / h), 0.85)) * (1 + Math.exp(-y / 0.3) * (0.55 + 0.4 * Math.sin(a * 4 + beat) + 0.25 * Math.sin(a * 7 + beat * 3)) + 0.035 * Math.sin(a * 3 + y * 1.3) + 0.03 * Math.sin(y * 5 + a * 2 + beat));
        p.setXYZ(i, Math.cos(a) * q + x + lean[0] * y, y - (old ? 0.08 : 0), Math.sin(a) * q + z + lean[1] * y); sway.set([x, z, beat, 0], i * 4);
      }
      if (old) g.computeVertexNormals();
      if (old) for (let i = 0, n = light || big > 1 ? 7 : 20; i < n; i++) { const y = 0.9 + (h * old * 1.5 - 0.4) * D(c++), az = D(c++) * 6.283, L = 0.18 + 0.75 * D(c++) ** 2, ox = x + lean[0] * y, oz = z + lean[1] * y, dr = -0.1 - 0.35 * D(c++); stick(V3(ox, y, oz), V3(ox + Math.cos(az) * (L + r0), y + Math.sin(dr) * L, oz + Math.sin(az) * (L + r0)), 0.011, 0.004, [x, z, beat, 0.1]); }
      g.deleteAttribute("uv"); g.setAttribute("aSway", new THREE.BufferAttribute(sway, 4)); wood.push(g);
    });
  }
  // far off, half the twigs draw in and the rest grow to cover for them
  const pars = ["#include <common>", `#include <common>\n${WIND_GLSL}\nattribute vec4 aSway; attribute float aKeep;`], wind = { uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash };
  const place = ["#include <project_vertex>", `vec4 mvPosition;
  { float far = smoothstep(14.0, 34.0, distance(cameraPosition.xz, aSway.xy)); transformed *= mix(1.0 + 0.4 * far, 0.0, smoothstep(0.0, 0.12, far * 0.55 - (1.0 - aKeep)));
  vec3 fvP = fvTree((instanceMatrix * vec4(transformed, 1.0)).xyz, aSway, min(1.0, length(position) * 1.4));
  mvPosition = viewMatrix * modelMatrix * vec4(fvP, 1.0); gl_Position = projectionMatrix * mvPosition; }`];
  const m = new THREE.MeshStandardMaterial({ map, normalMap, normalScale: new THREE.Vector2(0.9, -0.9), alphaTest: 0.35, side: THREE.DoubleSide, roughness: 0.62, metalness: 0 });
  m.alphaToCoverage = !light;
  m.envMapIntensity = 0.025;
  m.color.setRGB(0.5, 0.55, 0.62); // (needles by moonlight: hardly green, and dark)
  leafy(m, { key: "fir", uniforms: wind, through: 0.6, tame: 0.9, sheen: 0.6, silver: 0.1, vertex: [pars, place] }); // (needles before the moon came out as white straw)
  slopes(m);
  cutout(m, map.image.width, light ? 0.06 : 0.1); // (more than this and the needles of a twig run together into a leaf)
  // (and looked at in a size finer than the screen asks for, for the same reason)
  { const b = m.onBeforeCompile, c = THREE.ShaderChunk.map_fragment, fine = c.replace("texture2D( map, vMapUv )", "texture2D( map, vMapUv, -0.8 )"); if (fine === c) console.warn("yard.js: three's picture chunk has changed"); m.onBeforeCompile = (sh, r) => { b(sh, r); sh.fragmentShader = sh.fragmentShader.replace("#include <map_fragment>", fine); }; }
  const shade = leafy(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.35, side: THREE.DoubleSide }), { key: "fir-shade", uniforms: wind, vertex: [pars, place] });
  const C = new THREE.Color();
  // (grown on the level, then stood on the ground as it lies)
  for (const list of lists) for (const [e, w] of list) e.elements[13] += hillAt(w[0], w[1]);
  for (const g of wood) { const s = g.attributes.aSway; g.translate(0, hillAt(s.getX(0), s.getY(0)), 0); }
  lists.forEach((list, s) => {
    if (!list.length) return;
    const mesh = new THREE.InstancedMesh(cards[s], m, list.length), sway = new Float32Array(list.length * 4), keep = new Float32Array(list.length);
    list.forEach(([e, w, k, v], i) => { mesh.setMatrixAt(i, e); sway.set(w, i * 4); keep[i] = k; mesh.setColorAt(i, C.setRGB(v * 0.92, v, v * 0.96)); });
    cards[s].setAttribute("aSway", new THREE.InstancedBufferAttribute(sway, 4)); cards[s].setAttribute("aKeep", new THREE.InstancedBufferAttribute(keep, 1));
    Object.assign(mesh, { name: "near firs " + s, castShadow: true, receiveShadow: true, customDepthMaterial: shade });
    mesh.userData.passable = true; mesh.computeBoundingSphere(); scene.add(mesh);
  });
  const wm = bark(), ob = wm.onBeforeCompile, key = wm.customProgramCacheKey();
  wm.onBeforeCompile = (sh, r) => { ob(sh, r); Object.assign(sh.uniforms, wind); sh.vertexShader = sh.vertexShader.replace("#include <common>", `#include <common>\n${WIND_GLSL}\nattribute vec4 aSway;`).replace("#include <begin_vertex>", "vec3 transformed = fvTree(position, aSway, 0.0);");
    sh.fragmentShader = sh.fragmentShader.replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\nreflectedLight.directSpecular *= 0.3; // (low moonlight along a branch: it stood there as if snowed on)"); };
  wm.customProgramCacheKey = () => key + "-tree";
  const trunk = new THREE.Mesh(mergeGeometries(wood), wm);
  Object.assign(trunk, { name: "fir wood", castShadow: true, receiveShadow: true }); trunk.userData.passable = true; scene.add(trunk);
}
