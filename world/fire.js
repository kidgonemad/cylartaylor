// What burns and what lives round it: the campfire's wood and coals, the
// smoke off it and out of the chimney, fireflies along the trees, and the
// moths at the porch bulb. (The flames themselves are lights.js buildFlames,
// the sparks rain.js, their light a lamp.)
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { NOISE, VR_VERT, VR_VERT_END, VR_FRAG, VR_SURFACE, VR_ADD } from "./glsl.js";
import { WIND, WIND_GLSL } from "./wind.js";
import { NIGHT, MOON_DIR } from "./night.js";

const M = new THREE.Vector3(...MOON_DIR).normalize(), num = (v) => v.toFixed(4), glv = (x, y, z) => `vec3(${num(x)}, ${num(y)}, ${num(z)})`;
const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
const air = (u) => ({ uTime: u.uTime, tFvAir: u.tFvAir, uFvProjInv: u.uFvProjInv });
const add = (scene, geo, mat, name, order = 0) => {
  const m = new THREE.Mesh(geo, mat);
  m.name = name; m.renderOrder = order; m.userData.passable = true;
  scene.add(m);
  return m;
};

/** Candle flames: small, steady, each a tear drawn out off a black wick, blue
 *  at its foot, with a little light in the air round it.
 *  at: [x, y (the wick's foot), z, its height, how bright]. */
export function buildCandles({ scene, uniforms, at }) {
  const g = new THREE.BufferGeometry(), p = [], c = [], ix = [];
  at.forEach(([x, y, z, h, b], i) => { for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) p.push(x, y, z), c.push(u, v, h, b); ix.push(...[0, 1, 2, 0, 2, 3].map((q) => q + i * 4)); });
  g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("aC", new THREE.Float32BufferAttribute(c, 4)); g.setIndex(ix);
  const mat = new THREE.ShaderMaterial({
    uniforms: air(uniforms),
    vertexShader: /* glsl */ `
${VR_VERT}
attribute vec4 aC; varying vec3 vC; varying float vS;
void main() {
  vec3 to = cameraPosition - position, s = normalize(vec3(to.z, 0.0, -to.x)); vec2 q = vec2(aC.x * 2.2, aC.y * 2.2 + 0.5);
  vC = vec3(q, aC.w); vS = position.x * 31.0 + position.z * 17.0;
  gl_Position = projectionMatrix * viewMatrix * vec4(position + (s * q.x + vec3(0.0, q.y, 0.0)) * aC.z, 1.0); ${VR_VERT_END}
}`,
    fragmentShader: /* glsl */ `
${VR_FRAG}
${NOISE}
uniform float uTime; varying vec3 vC; varying float vS;
void main() {
  float b = fv_noise(vec2(uTime * 2.3 + vS, vS)), f = fv_noise(vec2(uTime * 9.0 + vS, 3.0 + vS)), hgt = 0.86 + 0.2 * b + 0.05 * f;
  vec2 q = vC.xy; float y = q.y / hgt; q.x -= (0.16 * (fv_noise(vec2(uTime * 1.7 + vS, 9.0)) - 0.5) + 0.05 * (f - 0.5)) * y * y;
  float yy = clamp(y, 0.0, 1.0), w = 0.36 * pow(yy + 0.03, 0.5) * pow(1.0 - yy, 0.72) + 1e-3, e = abs(q.x) / w, px = fwidth(q.x) / w;
  float in_ = (1.0 - smoothstep(0.72 - px, 1.0 + px, e)) * smoothstep(-0.03, 0.03, y) * step(y, 1.0) / (1.0 + 0.7 * min(px, 6.0)); // (smaller than a pixel: no brighter for it)
  // round the wick it is clear and dim; above, the soot glows; its foot burns blue
  float core = smoothstep(0.08, 0.42, y) * (1.0 - 0.35 * smoothstep(0.7, 1.0, y));
  vec3 c = mix(vec3(1.0, 0.42, 0.08), vec3(1.0, 0.76, 0.36), 1.0 - e * e * 0.8) * (0.1 + 0.95 * core) * in_;
  c += vec3(0.05, 0.11, 0.4) * in_ * smoothstep(0.2, 0.9, e) * (1.0 - smoothstep(0.05, 0.34, y));
  c *= 1.0 - 0.9 * (1.0 - smoothstep(0.03, 0.05 + px * 0.05, abs(q.x))) * (1.0 - smoothstep(0.17, 0.21, y)); // the wick
  float d = length(q - vec2(0.0, 0.5)); c += vec3(1.0, 0.5, 0.18) * 0.02 * (0.9 + 0.2 * b) * pow(max(1.0 - d / 2.1, 0.0), 2.0) / (0.3 + d * d);
  gl_FragColor = vec4(c * vC.z, 1.0);
  ${VR_ADD}
  #include <colorspace_fragment>
}`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
  });
  return add(scene, g, mat, "candles", 4);
}

/** The wood and the bed: burnt logs leaned together, checked into scales and
 *  lit in the cracks, over coals that breathe with the wind. */
export function buildEmbers({ scene, uniforms, at: { x, y = 0, z }, k: S = 1, gain = 1 }) {
  const parts = [], V = (a, b, c) => new THREE.Vector3(a, b, c);
  const put = (g, id, kind) => {
    const n = g.attributes.position.count, a = new Float32Array(n * 4), uv = g.attributes.uv;
    for (let i = 0; i < n; i++) a.set([uv ? uv.getX(i) : 0, uv ? uv.getY(i) : 0, id, kind], i * 4);
    g.setAttribute("aLog", new THREE.BufferAttribute(a, 4)); g.deleteAttribute("uv");
    parts.push(g);
  };
  // [from, to, thickness]: three leaning, two lying with their ends in it
  const logs = [[V(-0.4, 0.05, 0.12), V(0.08, 0.4, -0.04), 0.055], [V(0.34, 0.05, 0.24), V(-0.06, 0.43, -0.03), 0.048], [V(0.1, 0.05, -0.4), V(-0.03, 0.38, 0.08), 0.052], [V(0.44, 0.09, -0.16), V(-0.12, 0.08, 0.06), 0.06], [V(-0.36, 0.08, -0.26), V(0.12, 0.13, 0.13), 0.046]];
  logs.forEach(([a, b, r], k) => {
    const d = b.clone().sub(a), l = d.length(), g = new THREE.CylinderGeometry(r * 0.72, r, l, 22, 16), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) {
      const t = q.getY(i) / l + 0.5, an = Math.atan2(q.getZ(i), q.getX(i)), u = ((Math.round(((an + Math.PI) / 6.28319) * 22) % 22) + 22) % 22, s = 1 - 0.13 * hash(u + Math.round(t * 16) * 23 + k * 71) - 0.1 * Math.sin(an * 3 + t * 9 + k) - 0.05 * Math.sin(an * 5 - t * 21 + k);
      q.setXYZ(i, q.getX(i) * s, q.getY(i), q.getZ(i) * s);
    }
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize())).translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
    g.computeVertexNormals();
    put(g, k + 1, 0);
  });
  { const g = new THREE.CylinderGeometry(0.25, 0.375, 0.05, 36, 3).translate(0, 0.02, 0), p = g.attributes.position; // (the ash, run out unevenly)
    for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), s = 1 + 0.13 * Math.sin(a * 3 + 1) + 0.08 * Math.sin(a * 7 + 2) + 0.05 * Math.sin(a * 13); p.setX(i, p.getX(i) * s); p.setZ(i, p.getZ(i) * s); }
    g.computeVertexNormals(); put(g, 50, 2); }
  for (let k = 0; k < 110; k++) {
    const a = hash(k) * 6.283, d = Math.sqrt(hash(k + 200)) * 0.42, s = (0.02 + 0.024 * hash(k + 300)) * (1.15 - d), g = new THREE.IcosahedronGeometry(s, 1), q = g.attributes.position;
    for (let i = 0; i < q.count; i++) { const h = 0.78 + 0.4 * hash(Math.round((q.getX(i) * 7 + q.getY(i) * 13 + q.getZ(i) * 29) / s * 8) + k * 37); q.setXYZ(i, q.getX(i) * h, q.getY(i) * h, q.getZ(i) * h); }
    g.computeVertexNormals(); g.scale(1 + hash(k + 1), 0.8, 1).rotateY(a * 3).rotateX(hash(k + 5) * 3).translate(Math.cos(a) * d, 0.045 + (0.42 - d) * 0.09, Math.sin(a) * d);
    put(g, 100 + k, 1);
  }
  const geo = mergeGeometries(parts.map((g) => (g.index ? g.toNonIndexed() : g))).scale(S, S, S).translate(x, y, z);
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...air(uniforms), uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, uFlare: WIND.uFlare, uMoonGain: NIGHT.uMoonGain },
    vertexShader: /* glsl */ `
${VR_VERT}
attribute vec4 aLog; varying vec4 vL; varying vec3 vP, vN;
void main() { vL = aLog; vP = position; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); ${VR_VERT_END} }`,
    fragmentShader: /* glsl */ `
${NOISE}
${VR_FRAG}
${WIND_GLSL}
uniform float uTime, uFlare, uMoonGain; varying vec4 vL; varying vec3 vP, vN;
void main() {
  vec3 q = (vP - ${glv(x, y, z)}) / ${num(S)}, n = normalize(vN); float d = length(q - vec3(0.0, 0.1, 0.0)), heat = 1.0 - smoothstep(0.1, 0.46, d);
  float draught = 0.75 + 0.9 * fvGust(vP.xz) + 0.5 * uFlare, beat = fv_noise(vec2(uTime * 0.55, vL.z * 3.7)) * draught;
  // the flames' light on it, from the middle of the bed upward
  vec3 to = vec3(0.0, 0.24, 0.0) - q; float lit = (0.25 + 0.75 * max(dot(n, normalize(to)), 0.0)) / (1.0 + 7.0 * dot(to, to));
  vec3 alb = vec3(0.016, 0.014, 0.013), em = vec3(0.0);
  if (vL.w < 0.5) {
    // charred wood: plates of char, no two alike, drawn apart by the heat; the
    // glow is down between them, white hot where the draught gets in and
    // nothing at all where it does not; grey ash lies on the plates' backs
    vec2 g = vec2(vL.x * 14.0, vL.y * 17.0 + vL.z * 5.0); g.y += 0.5 * fv_noise(g * 0.7);
    vec2 c0 = floor(g); float f1 = 9.0, f2 = 9.0, id = 0.0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 c = c0 + vec2(i, j), h = vec2(mod(c.x, 14.0), c.y); float r = hashOf(h.x * 7.1 + h.y * 31.7 + vL.z), s = hashOf(h.x * 17.3 + h.y * 3.9 + vL.z * 2.0); vec2 e = c + 0.5 + 0.42 * (vec2(r, s) * 2.0 - 1.0) - g; float m = max(abs(e.x), abs(e.y)) * 0.55 + length(e) * 0.45; if (m < f1) { f2 = f1; f1 = m; id = r; } else f2 = min(f2, m); }
    float gap = f2 - f1, wide = 0.04 + 0.17 * pow(fv_noise(g * 0.45 + 11.0), 1.6), fine = fv_noise(g * vec2(7.0, 3.0)), crack = 1.0 - smoothstep(wide * 0.35, wide, gap + 0.07 * (fine - 0.5));
    float open = smoothstep(0.42, 0.78, fv_noise(g * 0.33 + vec2(uTime * 0.03, vL.z * 5.0)) * 0.75 + 0.5 * heat - 0.22 * n.y), hot = heat * open * (0.45 + 0.75 * beat);
    float ashy = smoothstep(0.42, 0.72, fv_noise(g * 1.7 + 7.0) * 0.6 + 0.4 * fine) * smoothstep(-0.1, 0.8, n.y) * (0.35 + 0.75 * heat) * (1.0 - crack);
    alb = mix(vec3(0.021, 0.018, 0.0165) * (0.55 + 0.9 * id) * (0.6 + 0.8 * fine) * (1.0 - 0.85 * crack), vec3(0.17, 0.158, 0.145), ashy * 0.8);
    n = normalize(n + 0.5 * (vec3(hashOf(id * 91.0), hashOf(id * 57.0), hashOf(id * 23.0)) - 0.5));
    lit = (0.25 + 0.75 * max(dot(n, normalize(to)), 0.0)) / (1.0 + 7.0 * dot(to, to));
    float deep = crack * hot; em = mix(vec3(0.7, 0.035, 0.002), vec3(1.0, 0.36, 0.06), smoothstep(0.25, 0.9, deep)) * (9.0 * deep * deep + 1.1 * hot * exp(-gap * 9.0)) + vec3(0.8, 0.07, 0.006) * 0.3 * heat * heat * beat * (0.4 + fine);
  } else {
    // coals: black where they are cold, a skin of ash on their backs, red under
    // it; what lies between them is ash, darker toward the edge, lit from below
    float bed = step(1.5, vL.w), own = mix(hashOf(vL.z), 0.55 * smoothstep(0.45, 0.7, fv_noise(vP.xz * 34.0 / ${num(S)} + uTime * 0.02)), bed);
    float rim = smoothstep(0.2, 0.46, length(q.xz)), ash = smoothstep(0.5, 0.85, fv_noise(vP.xz * 70.0 + vL.z * 3.1) * 0.75 + 0.45 * n.y - 0.35 * own);
    alb = mix(vec3(0.02, 0.0175, 0.0165), vec3(0.12, 0.112, 0.105), ash * mix(0.75, 0.5, bed)) * (1.0 - 0.65 * rim);
    em = mix(vec3(0.85, 0.06, 0.005), vec3(1.0, 0.27, 0.036), beat * own) * (7.5 * smoothstep(0.2, 0.95, own) * (0.3 + beat) * heat * (1.0 - 0.8 * ash) + 0.3 * heat * heat);
  }
  vec3 col = alb * (vec3(1.0, 0.45, 0.14) * (vL.w < 0.5 ? 26.0 : 12.0) * lit * (0.8 + 0.5 * uFlare) + vec3(0.62, 0.74, 1.0) * 0.12 * uMoonGain * max(n.y, 0.1)) + em;
  gl_FragColor = vec4(col * ${num(gain)}, 1.0);
  ${VR_SURFACE}
  #include <colorspace_fragment>
}`.replace("void main() {\n  vec3 q", "float hashOf(float n) { return fract(sin(n * 12.9898) * 43758.5453); }\nvoid main() {\n  vec3 q"),
    fog: false,
  });
  return add(scene, geo, mat, "embers");
}

/** Smoke: a tall soft card to each source, always turned to the eye, bent
 *  over by the wind. sources: [x, y, z, width at the foot, at the top, height,
 *  how thick, how much firelight from below]. */
export function buildSmoke({ scene, uniforms, sources }) {
  const parts = sources.map(([x, y, z, w0, w1, h, thick, glow], i) => {
    const g = new THREE.PlaneGeometry(2, 1, 1, 18), n = g.attributes.position.count, a = new Float32Array(n * 4), b = new Float32Array(n * 4);
    for (let k = 0; k < n; k++) { a.set([x, y, z, i * 7.3], k * 4); b.set([w0, w1, h, glow], k * 4); }
    g.setAttribute("aAt", new THREE.BufferAttribute(a, 4)); g.setAttribute("aSize", new THREE.BufferAttribute(b, 4));
    g.setAttribute("aThick", new THREE.BufferAttribute(new Float32Array(n).fill(thick), 1));
    return g;
  });
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...air(uniforms), uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, uFlare: WIND.uFlare, uMoonGain: NIGHT.uMoonGain },
    vertexShader: /* glsl */ `
${VR_VERT}
${WIND_GLSL}
attribute vec4 aAt, aSize; attribute float aThick; varying vec3 vS, vP; varying vec4 vI;
vec3 spine(float t) { float s = t * aSize.z, g = 0.16 + 1.15 * fvGust(aAt.xz); return aAt.xyz + vec3(uWindG.x * g * pow(s, 1.45), s, uWindG.y * g * pow(s, 1.45)) + 0.1 * s * vec3(sin(uWTime * 0.5 - s * 0.9 + aAt.w), 0.0, cos(uWTime * 0.43 - s * 0.7)); }
void main() {
  float t = position.y + 0.5; vec3 c = spine(t), up = normalize(spine(t + 0.02) - c), side = normalize(cross(up, cameraPosition - c));
  float w = mix(aSize.x, aSize.y, pow(t, 0.75));
  vP = c + side * position.x * w; vS = vec3(position.x, t, w); vI = vec4(aThick, aSize.z, aSize.w, aAt.w);
  gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.0); ${VR_VERT_END}
}`,
    fragmentShader: /* glsl */ `
${NOISE}
${VR_FRAG}
uniform float uTime, uFlare, uMoonGain; varying vec3 vS, vP; varying vec4 vI;
void main() {
  float t = vS.y, s = t * vI.y, rise = uTime * 0.85;
  // it rolls as it goes up, coarser the further it has come
  vec2 q = vec2(vS.x * vS.z * 1.5, (s - rise) * 0.62) + vI.w;
  vec2 k = vec2(fv_fbm(q * 1.1 + uTime * 0.06), fv_fbm(q * 1.1 + 19.0)) - 0.48;
  float n = fv_fbm(q * 2.1 + k * 1.5);
  float body = 1.0 - smoothstep(0.0, 1.0, abs(vS.x + k.x * 0.7) + (0.48 - n) * 0.8); body *= body;
  float a = vI.x * body * (0.35 + 0.9 * smoothstep(0.25, 0.75, n)) * smoothstep(0.0, 0.07, t) * (1.0 - smoothstep(0.45, 1.0, t)) * (1.0 + 0.6 * uFlare * vI.z);
  a *= smoothstep(0.5, 2.0, distance(cameraPosition, vP));
  vec3 v = normalize(vP - cameraPosition); float c = dot(v, ${glv(M.x, M.y, M.z)});
  vec3 col = vec3(0.62, 0.74, 1.0) * uMoonGain * (0.026 + 0.075 * pow(0.5 + 0.5 * c, 5.0)) * (0.65 + 0.8 * n);
  col += vec3(1.0, 0.4, 0.12) * vI.z * exp(-s / 0.75) * (1.0 + uFlare);
  gl_FragColor = vec4(col * a, a);
  ${VR_SURFACE}
  #include <colorspace_fragment>
}`,
    transparent: true, premultipliedAlpha: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
  });
  const m = add(scene, mergeGeometries(parts), mat, "smoke", 2);
  m.frustumCulled = false;
  return m;
}

/** Fireflies: each over its own yard of grass, dark for most of the time,
 *  then one slow swell of light as it lifts. at: [[x, y, z], ...]. */
export function buildFireflies({ scene, uniforms, at }) {
  const b = new THREE.PlaneGeometry(2, 2), g = new THREE.InstancedBufferGeometry();
  g.index = b.index; g.setAttribute("position", b.attributes.position);
  g.setAttribute("aAt", new THREE.InstancedBufferAttribute(new Float32Array(at.flat()), 3)); g.instanceCount = at.length;
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...air(uniforms), uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, uSkyM: NIGHT.uSkyM, uFvNear: uniforms.uFvNear ?? { value: 0 } },
    vertexShader: /* glsl */ `
${VR_VERT}
${WIND_GLSL}
attribute vec3 aAt; varying vec3 vQ; uniform vec4 uSkyM;
float h1(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
void main() {
  float id = aAt.x * 3.1 + aAt.z * 7.7, T = 4.5 + 4.0 * h1(id), k = uWTime / T + h1(id + 1.0), f = fract(k), n = floor(k), t = uWTime;
  float on = smoothstep(0.0, 0.05, f) * (1.0 - smoothstep(0.09, 0.26, f)) * step(fvGust(aAt.xz), 0.42) * step(h1(id + 2.0), uSkyM.w - 0.02);
  vec3 p = aAt + vec3(sin(t * 0.31 + id) + 0.4 * sin(t * 0.83 + id * 2.0), 0.0, cos(t * 0.27 + id * 1.7) + 0.4 * cos(t * 0.71 + id)) * 0.55;
  p.xz += (vec2(h1(id + n), h1(id + n + 0.5)) - 0.5) * 1.4; p.y += 0.12 * sin(t * 0.9 + id) + 0.5 * f; // (a flash is a hook, down and up)
  float d = distance(cameraPosition, p), R = 0.26; vec4 c = viewMatrix * vec4(p, 1.0);
  c.xy += position.xy * R; vQ = vec3(position.xy, on); vQ.z *= smoothstep(1.0, 2.5, d);
  gl_Position = on > 0.0 ? projectionMatrix * c : vec4(2.0, 2.0, 2.0, 1.0); ${VR_VERT_END}
}`,
    fragmentShader: /* glsl */ `
${VR_FRAG}
varying vec3 vQ;
void main() {
  float r = length(vQ.xy), px = max(fwidth(vQ.x), 1e-4), core = max(0.03, px * 0.75);
  float l = exp(-r * r / (core * core)) * min(1.0, 0.0022 / (core * core)) * 3.2 + 0.05 * pow(max(1.0 - r, 0.0), 3.0);
  gl_FragColor = vec4(vec3(0.72, 1.0, 0.16) * l * vQ.z, 0.0);
  ${VR_ADD}
  #include <colorspace_fragment>
}`,
    transparent: true, premultipliedAlpha: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
  });
  const m = add(scene, g, mat, "fireflies", 2);
  m.frustumCulled = false;
  return m;
}

/** Moths round a bulb at (x, y, z): pale flickers that never settle. */
export function buildMoths({ scene, uniforms, at: [x, y, z], n = 4 }) {
  const g = new THREE.BufferGeometry(), p = [], id = [];
  for (let k = 0; k < n; k++) for (const s of [-1, 1]) for (const v of [[0, -0.5], [s, -0.7], [s * 0.8, 0.6], [0, -0.5], [s * 0.8, 0.6], [0, 0.5]]) { p.push(v[0], 0, v[1]); id.push(k); }
  g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3)); g.setAttribute("aId", new THREE.Float32BufferAttribute(id, 1));
  const mat = new THREE.ShaderMaterial({
    uniforms: air(uniforms),
    vertexShader: /* glsl */ `
${VR_VERT}
attribute float aId; uniform float uTime; varying float vB; varying vec2 vU;
void main() {
  float t = uTime * (1.0 + 0.13 * aId) + aId * 11.0;
  vec3 o = vec3(sin(t * 3.1) * 0.2 + sin(t * 7.7 + aId) * 0.09, sin(t * 4.3 + aId * 2.0) * 0.13 + sin(t * 9.1) * 0.05, cos(t * 2.7 + aId) * 0.17 + cos(t * 8.3) * 0.08);
  o += normalize(o + 1e-3) * (0.07 + 0.1 * (0.5 + 0.5 * sin(t * 0.37 + aId * 4.0)));
  float a = 1.1 * sin(uTime * 71.0 + aId * 2.0) + 0.35, yaw = t * 2.9 + aId; vec3 q = vec3(position.x * cos(a), abs(position.x) * sin(a), position.z) * 0.025;
  q.xz = mat2(cos(yaw), sin(yaw), -sin(yaw), cos(yaw)) * q.xz;
  vB = 1.0 / (0.012 + dot(o, o)); vU = position.xz;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(${glv(x, y, z)} + o + q, 1.0); ${VR_VERT_END}
}`,
    fragmentShader: /* glsl */ `
${VR_FRAG}
varying float vB; varying vec2 vU;
void main() {
  gl_FragColor = vec4(vec3(0.95, 0.8, 0.6) * min(vB, 40.0) * 0.34 * (0.6 + 0.4 * step(0.18, abs(fract(abs(vU.x) * 2.3) - 0.5))), 1.0);
  ${VR_SURFACE}
  #include <colorspace_fragment>
}`,
    side: THREE.DoubleSide, fog: false,
  });
  const m = add(scene, g, mat, "moths");
  m.frustumCulled = false;
  return m;
}
