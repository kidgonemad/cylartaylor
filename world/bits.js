// What lies loose on the ground round him, piece by piece: dead twigs, flakes
// of bark, cones and pebbles, thickest where the ground meets something (at
// the foot of the walls, round trunks, stones and logs, where the baked map
// says little sky gets in) and thinning out into the open. That rule is how
// Quarantine and Afterlight lay their rubble, used with permission. The card
// works out each piece from its place's own dice, so nothing is stored.
import * as THREE from "three";
import { HILL_GLSL } from "./hill.js";
import { MEADOW, MEADOW_GLSL } from "./grass.js";
import { FINE } from "./tex.js";

export function bits({ light }) {
  const n = light ? 40 : 76, step = light ? 0.25 : 0.155, reach = (n / 2) * step, pos = [], idx = [], cell = [];
  // three pieces a cell: each a closed spindle, bent and pressed to its shape below
  for (let k = 0; k < 3; k++) {
    const S = k ? 4 : 6, at = pos.length / 3; // t along it, angle round it, which
    pos.push(0, 0, k); for (const t of [0.22, 0.78]) for (let i = 0; i < S; i++) pos.push(t, i / S, k); pos.push(1, 0, k);
    const end = at + 1 + 2 * S;
    for (let i = 0; i < S; i++) { const j = (i + 1) % S, a = at + 1 + i, b = at + 1 + j; idx.push(at, b, a, a, b, a + S, b, b + S, a + S, a + S, b + S, end); }
  }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) cell.push(i - n / 2, j - n / 2);
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setIndex(idx); g.setAttribute("aCell", new THREE.InstancedBufferAttribute(new Float32Array(cell), 2)); g.instanceCount = n * n;
  const uAt = { value: new THREE.Vector2() }, m = new THREE.MeshStandardMaterial({ roughness: 0.86, metalness: 0 });
  m.envMapIntensity = 0.025;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uAt, ...MEADOW });
    sh.vertexShader = sh.vertexShader.replace("#include <common>", `#include <common>
attribute vec2 aCell; uniform vec2 uAt; uniform sampler2D tMeadow; varying vec3 vBit, vAtBit;
${HILL_GLSL}
${MEADOW_GLSL}
float fvH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float fvN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(fvH(i), fvH(i + vec2(1.0, 0.0)), f.x), mix(fvH(i + vec2(0.0, 1.0)), fvH(i + 1.0), f.x), f.y); }`)
      .replace("#include <beginnormal_vertex>", `
  vec2 fc = (floor(uAt / ${step.toFixed(3)} + 0.5) + aCell) * 3.0 + vec2(position.z, position.z * 2.0) + 0.37;
  vec4 d1 = vec4(fvH(fc + 3.1), fvH(fc + 27.9), fvH(fc.yx + 11.3), fvH(fc * 1.31 + 5.3)), d2 = vec4(fvH(fc + 71.7), fvH(fc.yx + 41.9), fvH(fc * 1.7 + 9.1), fvH(fc + 17.7));
  vec2 root = (floor(uAt / ${step.toFixed(3)} + 0.5) + aCell + d1.xy) * ${step.toFixed(3)};
  vec4 field = fvMeadow(root); float wood = smoothstep(8.5, 14.0, length((root - vec2(0.0, 6.0)) * vec2(1.0, 0.85))), bare = 1.0 - smoothstep(0.02, 0.2, field.r);
  // how much lies here: where little sky gets in, under the trees, in drifts
  float thick = (0.1 + 1.15 * (1.0 - field.a) + 0.4 * field.b + 0.22 * wood + 0.1 * bare) * (0.35 + 1.3 * smoothstep(0.25, 0.75, fvN(root * 1.3 + 9.0)));
  bool none = d1.z > thick || abs(root.y - 10.2) < 1.8 || root.y > 24.2 || abs(root.x) < 4.45 && root.y > -9.45 && root.y < 0.05 || length(root - vec2(4.0, 20.0)) < 0.62;
  float needles = max(field.b, 0.7 * wood), u = d1.w, s = position.z > 0.5 ? 0.62 : 1.0, len, wid, high, bend = 0.0; vec3 tone; vec2 shape;
  if (u < mix(0.3, 0.46, needles)) { len = mix(0.05, 0.24, d2.x * d2.x); wid = high = mix(0.0016, 0.0046, d2.y); bend = (d2.z - 0.5) * 0.5; tone = mix(vec3(0.1, 0.078, 0.06), vec3(0.19, 0.165, 0.14), d2.w); shape = vec2(0.8, 0.62); }
  else if (u < mix(0.48, 0.78, needles)) { len = mix(0.02, 0.068, d2.x * d2.y); wid = len * mix(0.18, 0.4, d2.z); high = mix(0.0016, 0.0042, d2.w); bend = 0.25 * (d2.y - 0.3); tone = mix(vec3(0.15, 0.085, 0.055), vec3(0.11, 0.095, 0.08), d2.w); shape = vec2(0.95, 0.8); }
  else if (u > mix(0.96, 0.86, needles)) { len = mix(0.042, 0.08, d2.x); wid = high = mix(0.0085, 0.014, d2.y); tone = mix(vec3(0.17, 0.092, 0.045), vec3(0.12, 0.09, 0.065), d2.z); shape = vec2(1.0, 0.72); }
  else { len = mix(0.008, 0.034, d2.x * d2.x); wid = len * mix(0.32, 0.46, d2.y); high = len * mix(0.18, 0.34, d2.z); tone = mix(vec3(0.2, 0.19, 0.18), vec3(0.14, 0.12, 0.1), d2.w) * (d2.y > 0.8 ? 1.5 : 1.0); shape = vec2(1.0, 0.9); }
  float far = 1.0 - smoothstep(${(reach * 0.62).toFixed(2)}, ${(reach * 1.5).toFixed(2)}, distance(root, cameraPosition.xz) + d1.z * 0.8); if (none || far < 0.05) len = -1.0;
  len *= s; wid *= s; high *= s;
  float t = position.x, ang = position.y * 6.2832, r = t < 0.01 || t > 0.99 ? 0.0 : (t < 0.5 ? shape.x : shape.y) * (0.72 + 0.56 * fvH(fc + ang + t * 3.0)), turn = d1.z * 91.0 + d2.x * 6.2832, tip = (d2.w - 0.5) * 0.3;
  vec2 way = vec2(cos(turn), sin(turn)), over = vec2(-way.y, way.x);
  float along = (t - 0.5) * len, across = sin(ang) * r * wid + bend * len * (0.25 - (t - 0.5) * (t - 0.5)), up = cos(ang) * r * high;
  vec3 fvPos = len < 0.0 ? vec3(0.0, -50.0, 0.0) : vec3(root.x, fvHill(root) + high * 0.55 + 0.002, root.y) + vec3(way.x, 0.0, way.y) * along + vec3(over.x, 0.0, over.y) * across + vec3(0.0, up + abs(along) * tip * 0.3, 0.0);
  vec3 objectNormal = normalize(vec3(over.x, 0.0, over.y) * sin(ang) / max(wid, 1e-4) + vec3(0.0, 1.0, 0.0) * cos(ang) / max(high, 1e-4) + vec3(way.x, 0.0, way.y) * (t - 0.5) * 1.6 / max(abs(len), 1e-4));
  vBit = tone * (0.7 + 0.6 * d1.y) * mix(0.55, 1.0, field.a); vAtBit = vec3(along, across, up) * 90.0 + d2.xyz * 40.0;`)
      .replace("#include <begin_vertex>", "vec3 transformed = fvPos;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", `#include <common>
varying vec3 vBit, vAtBit;
float fvG(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(dot(i, vec3(127.1, 311.7, 74.7)) + vec4(0.0, 127.1, 311.7, 438.8)) * 43758.5453), k = fract(sin(dot(i, vec3(127.1, 311.7, 74.7)) + 74.7 + vec4(0.0, 127.1, 311.7, 438.8)) * 43758.5453); vec4 m = mix(h, k, f.z); vec2 a = mix(m.xz, m.yw, f.x); return mix(a.x, a.y, f.y); }`)
      .replace("#include <color_fragment>", "diffuseColor.rgb = vBit * (0.55 + 0.9 * fvG(vAtBit * vec3(0.5, 3.0, 3.0)));");
  };
  m.customProgramCacheKey = () => "bits" + n;
  const mesh = new THREE.Mesh(g, m);
  Object.assign(mesh, { name: "bits", frustumCulled: false, receiveShadow: true }); mesh.userData.passable = true;
  return { mesh, uAt, reach, far: reach, step };
}
