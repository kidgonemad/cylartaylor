// The Christmas lights: strings of small neon bulbs, along the porch's eave
// and, indoors, on the mantel and high on the two long walls. Up in December
// and on New Year's Day (guide.js XMAS), on every tier: each string is one
// thin wire, and all the bulbs of all of them are one draw.
import * as THREE from "three";
import { XMAS } from "./season.js";

const NEON = [[1, 0.03, 0.05], [0.04, 1, 0.22], [1, 0.42, 0.03], [0.05, 0.3, 1], [1, 0.06, 0.55]];
// from, to, hooks this far apart, how far it hangs between them, a bulb every so often
const STRINGS = [
  { from: [-4.45, 2.5, 0.14], to: [4.45, 2.5, 0.14], hook: 0.89, sag: 0.13, step: 0.178 },
  { from: [-1.08, 1.5, -8.2], to: [1.08, 1.5, -8.2], hook: 0.54, sag: 0.08, step: 0.135 },
  { from: [-3.85, 2.62, -8.92], to: [-1.25, 2.62, -8.92], hook: 0.65, sag: 0.1, step: 0.163 },
  { from: [1.25, 2.62, -8.92], to: [3.85, 2.62, -8.92], hook: 0.65, sag: 0.1, step: 0.163 },
  { from: [-3.85, 2.62, -2.62], to: [3.85, 2.62, -2.62], hook: 0.77, sag: 0.11, step: 0.171 },
];

const uT = { value: 0 };
/** What the shaders of the room and the yard need of them. */
export const NEON_U = { uNeonT: uT };
const f3 = (v) => v.toFixed(3), hung = STRINGS.map((s, i) => { const L = s.to[0] - s.from[0], n = Math.floor(L / s.step - 0.5) + 1; return { ...s, i, n, y: s.from[1] - 0.66 * s.sag - 0.022 }; });
{ let first = 0; for (const s of hung) { s.first = first; first += s.n; } }
/** GLSL. fvNeon(p, n): their light on a face, each bulb its own pool of colour
 *  close by, washes of it farther off. fvNeonShine(p, r, rough): the string in
 *  whatever is polished. Both nothing at all out of season. */
const glsl = (list) => !XMAS ? "vec3 fvNeon(vec3 p, vec3 n) { return vec3(0.0); } vec3 fvNeonShine(vec3 p, vec3 r, float rough) { return vec3(0.0); }" : /* glsl */ `
uniform float uNeonT;
const vec3 NEON_C[5] = vec3[5](${NEON.map((c) => `vec3(${c.map(f3)})`)});
const vec4 NEON_A[${list.length}] = vec4[${list.length}](${list.map((s) => `vec4(${[s.from[0], s.y, s.from[2], s.step].map(f3)})`)}); // where its first end is; a bulb every w
const vec2 NEON_N[${list.length}] = vec2[${list.length}](${list.map((s) => `vec2(${s.n}.0, ${s.first}.0)`)});
vec3 fvNeonBulb(float k) { return NEON_C[int(mod(k, 5.0))] * (0.86 + 0.14 * sin(uNeonT * 1.7 + k * 2.4)); }
vec3 fvNeonWash(float x) { return 0.5 + 0.5 * cos(6.2832 * (x / 2.7 + vec3(0.0, 0.36, 0.68))); }
vec3 fvNeon(vec3 p, vec3 n) {
  vec3 sum = vec3(0.0);
  for (int i = 0; i < ${list.length}; i++) {
    vec4 a = NEON_A[i]; vec2 m = NEON_N[i]; float end = a.x + m.x * a.w;
    vec3 to = vec3(clamp(p.x, a.x, end), a.yz) - p; float d2 = dot(to, to); if (d2 > 12.0) continue;
    float d = sqrt(d2), k = clamp(floor((p.x - a.x) / a.w), 0.0, m.x - 1.0);
    sum += fvNeonWash(p.x + float(i)) * 0.16 * max(dot(n, to) / d + 0.12, 0.0) / (d + 0.12) * exp(-0.75 * d);
    if (d2 < 0.5) for (float j = -1.0; j < 1.5; j++) { float q = k + j; if (q < 0.0 || q >= m.x) continue;
      vec3 b = vec3(a.x + (q + 0.5) * a.w, a.yz) - p; float b2 = dot(b, b); sum += fvNeonBulb(q + m.y) * 0.0145 * max(dot(n, b) / sqrt(b2) + 0.1, 0.0) / (b2 + 0.006); }
  }
  return sum;
}
vec3 fvNeonShine(vec3 p, vec3 r, float rough) {
  vec3 sum = vec3(0.0); if (abs(r.z) < 0.02) return sum;
  for (int i = 0; i < ${list.length}; i++) {
    vec4 a = NEON_A[i]; float t = (a.z - p.z) / r.z; if (t < 0.02 || t > 9.0) continue;
    vec3 h = p + r * t; float w = 0.03 + 0.5 * rough * t, off = (h.y - a.y) / w, in_ = smoothstep(a.x - w, a.x + w, h.x) * (1.0 - smoothstep(a.x + NEON_N[i].x * a.w - w, a.x + NEON_N[i].x * a.w + w, h.x));
    float q = clamp((h.x - a.x) / a.w, 0.0, NEON_N[i].x - 1.0); sum += mix(fvNeonBulb(floor(q) + NEON_N[i].y) * smoothstep(0.5, 0.1, abs(fract(q) - 0.5)), fvNeonWash(h.x + float(i)) * 0.7, smoothstep(0.03, 0.12, w)) * exp(-off * off) * in_ * 0.11 / w;
  }
  return sum;
}`;
export const NEON_ROOM = glsl(hung.slice(1)), NEON_PORCH = glsl(hung.slice(0, 1));

/** Hangs them. Returns update(time), or null out of season. */
export function hangLights(scene) {
  if (!XMAS) return null;
  const at = [], tint = [], still = matchMedia("(prefers-reduced-motion: reduce)").matches, dark = new THREE.MeshBasicMaterial({ color: 0x020302 });
  let n = 0;
  for (const s of STRINGS) {
    const a = new THREE.Vector3(...s.from), d = new THREE.Vector3(...s.to).sub(a), L = d.length();
    const point = (m) => { const u = (m / s.hook) % 1, p = a.clone().addScaledVector(d, m / L); p.y -= 4 * u * (1 - u) * s.sag; return p; };
    const line = []; for (let m = 0; m < L; m += s.hook / 6) line.push(point(m)); line.push(point(L - 1e-4));
    const wire = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(line), line.length * 2, 0.004, 3), dark);
    wire.name = "neon wire"; wire.castShadow = wire.receiveShadow = false; wire.userData.passable = true; scene.add(wire);
    for (let m = s.step / 2; m < L; m += s.step, n++) { const p = point(m); at.push(p.x, p.y - 0.022, p.z + (s.from[2] < -2 && s.from[2] > -3 ? -0.012 : 0.012), n); tint.push(...NEON[n % NEON.length]); }
  }
  const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1);
  g.index = q.index; g.setAttribute("position", q.getAttribute("position")); g.instanceCount = n;
  g.setAttribute("aAt", new THREE.InstancedBufferAttribute(new Float32Array(at), 4)); g.setAttribute("aTint", new THREE.InstancedBufferAttribute(new Float32Array(tint), 3));
  // a bulb and the glow round it, turned to the eye; brought a little nearer, so the wall behind does not cut it
  const bulbs = new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: { uT },
    vertexShader: `attribute vec4 aAt; attribute vec3 aTint; uniform float uT; varying vec2 vQ; varying vec3 vC;
void main() { vQ = position.xy * 2.0; vC = aTint * (0.86 + 0.14 * sin(uT * 1.7 + aAt.w * 2.4)); vec4 p = modelViewMatrix * vec4(aAt.xyz, 1.0);
  gl_Position = projectionMatrix * vec4(p.xy + position.xy * 0.34, p.z, 1.0); vec4 near = projectionMatrix * vec4(p.xyz * (1.0 - min(0.5, 0.09 / max(-p.z, 0.01))), 1.0); gl_Position.z = near.z / near.w * gl_Position.w; }`,
    fragmentShader: `varying vec2 vQ; varying vec3 vC;
void main() { float r = length(vQ), core = smoothstep(0.105, 0.07, length(vQ * vec2(1.0, 0.72))); if (r > 1.0) discard;
  gl_FragColor = vec4((vC * (0.34 * exp(-r * 4.2) + 0.016 / (r * r + 0.02) + 9.0 * core) + 1.2 * smoothstep(0.06, 0.0, r)) * pow(1.0 - r, 1.5), 1.0); }`,
    blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false,
  }));
  bulbs.name = "neon lights"; bulbs.frustumCulled = false; bulbs.castShadow = bulbs.receiveShadow = false; bulbs.userData.passable = true; bulbs.raycast = () => {}; scene.add(bulbs);
  return (time) => { if (!still) uT.value = time; };
}
