// The night itself, past the clearing: the range across the lake, the cloud
// that drifts over the moon, and the mist on the water, all in one moonlight.
import * as THREE from "three";
import { WIND } from "./wind.js";

export const MOON_DIR = [-0.35, 0.36, 1]; // from here to the moon: over the lake, a little to the visitor's right
export const NIGHT = {
  /** how much cloud stands before the moon, 0..1, and what light it leaves, 1..0.55 */
  uCover: { value: 0 },
  uMoonGain: { value: 1 },
  /** the moon's own disc: left out of the lake's mirror, where it is worked out instead (lake.js) */
  uDisc: { value: 1 },
  /** the moon's straight light alone (nothing, once the sky has shut), and that with any lightning, for the windows */
  uDirect: { value: 1 },
  uBeam: { value: 1 },
  /** the mood's share (moods.js): how shut the sky is, how much cloud drifts, how far it has gone, fireflies; mist on the lake, the meadow, among the trees; colour */
  uSkyM: { value: new THREE.Vector4(0, 1, 0, 1) },
  uMistM: { value: new THREE.Vector3(1, 0, 1) },
  uSat: { value: 1 },
  uBolt: { value: 0 },
  drift: 1, moon: 1, run: 0,
};
const M = new THREE.Vector3(...MOON_DIR).normalize(), glv = (v) => `vec3(${[v.x, v.y, v.z].map((c) => c.toFixed(5)).join(", ")})`;
const fold = new URLSearchParams(location.search).get("cover"); // (lookdev: ?cover=0..1 holds the cloud)

/** The clock's part: a bank of cloud comes over the moon every minute and a
 *  half or so, takes ten seconds to close and as long to go. */
export function setNight() {
  const t = NIGHT.run, over = NIGHT.uSkyM.value.x;
  const s = 0.5 + 0.32 * Math.sin(t * 0.071 - 1.9) + 0.22 * Math.sin(t * 0.0293 - 0.6), k = Math.min(1, Math.max(0, (s - 0.62) / 0.3));
  NIGHT.uCover.value = fold !== null ? Number(fold) : Math.min(1, k * k * (3 - 2 * k) * NIGHT.drift);
  const open = (1 - 0.45 * NIGHT.uCover.value) * NIGHT.moon;
  NIGHT.uMoonGain.value = open * (1 - 0.55 * over);
  NIGHT.uDirect.value = open * Math.max(0, 1 - over) ** 1.6;
}

/** In the sky's shader, after its photograph and before its moon: two thin
 *  sheets of cloud going over at their own speeds, lit where they pass near
 *  the moon; stars that tremble low down; now and then one that falls. */
export const CLOUD_GLSL = `float fvCloud = 0.0, fvOver = 0.0;
  {
    vec3 mn = ${glv(M)}; float md = acos(clamp(dot(d, mn), -1.0, 1.0));
    vec2 q = d.xz / (up + 0.14), dr = vec2(${WIND.uWindG.value.x.toFixed(3)}, ${WIND.uWindG.value.y.toFixed(3)}) * (uSkyM.z * (1.0 - uStatic));
    float a = fv_fbm(q * vec2(0.55, 0.8) + 3.0 - dr * 0.0045), b = fv_fbm(q * vec2(1.5, 3.1) + a * 1.7 - dr * 0.011);
    float c = smoothstep(0.4 - 0.34 * uCover * exp(-md * md * 7.0), 0.86, a * 0.72 + b * 0.42) * smoothstep(0.015, 0.16, d.y) * uSkyM.y;
    vec3 lit = vec3(0.62, 0.74, 1.0) * (0.0062 + 0.026 * exp(-md / 0.32) + 0.1 * exp(-md / 0.07)) * (0.7 + 0.6 * b);
    col = mix(col, lit, c * 0.8);
    fvCloud = c;
    // the storm's deck: it shuts from the lake's side, and the stars go out under it
    fvOver = smoothstep(0.0, 1.0, uSkyM.x * 2.0 - (0.5 - 0.5 * d.z));
    if (fvOver > 0.0) {
      float c1 = fv_fbm(q * 0.5 - dr * 0.006 + 11.0), c2 = fv_fbm(q * vec2(1.3, 1.9) + c1 * 2.2 - dr * 0.012);
      vec3 dk = vec3(0.62, 0.74, 1.0) * (0.0021 + 0.0066 * smoothstep(0.25, 0.8, c1 * 0.6 + c2 * 0.5) + 0.004 * exp(-md / 0.4) * c2) * (0.7 + 0.8 * exp(-up * 4.0));
      if (uFlash > 0.002) {
        // lightning, from inside the cloud: bright round the strike, a breath of it all over
        float f = max(dot(d, normalize(uFlashDir)), 0.0), f2 = f * f, f8 = f2 * f2; f8 *= f8;
        dk += vec3(0.66, 0.76, 1.0) * uFlash * (0.34 * f8 * f2 + 0.07 * f8 + 0.012) * (0.25 + 1.5 * smoothstep(0.2, 0.75, c2));
      }
      col = mix(col, dk, fvOver);
      if (uFlash > 0.03 && uBolt > 0.5 && d.y > 0.0) {
        // and now and then the stroke itself, down to the far shore
        float e = d.y / max(uFlashDir.y, 0.2), k = uBolt * 7.13, y = d.y * 34.0;
        float jag = (fv_noise(vec2(y * 0.35, k)) - 0.5) * 0.16 + (fv_noise(vec2(y, k + 3.0)) - 0.5) * 0.06 + (fv_noise(vec2(y * 3.1, k + 9.0)) - 0.5) * 0.022;
        float x = atan(d.x, d.z) - atan(uFlashDir.x, uFlashDir.z) - jag * min(1.0, 3.0 * abs(1.05 - e)), w = max(fp * 0.9, 0.0011);
        float b = exp(-abs(x) / w) * step(e, 1.05) * min(1.0, 0.0016 / w + 0.4);
        // a branch that leaves it and dies in the air
        float e0 = 0.55 + 0.25 * fract(k), bx = x - (e0 - e) * (fract(k * 3.7) > 0.5 ? 0.3 : -0.3) - (fv_noise(vec2(y * 1.7, k + 21.0)) - 0.5) * 0.05;
        b += 0.4 * exp(-abs(bx) / w) * step(e, e0) * smoothstep(e0 - 0.4, e0 - 0.05, e);
        col += vec3(0.8, 0.87, 1.0) * uFlash * (2.6 * b + 0.05 * exp(-abs(x) / 0.02) * step(e, 1.05));
      }
    }
    // a star that falls: one in a minute or so, gone in under a second
    float n = floor(uTime / 47.0), s = uTime - n * 47.0 - 20.0;
    if (uStatic < 0.5 && s > 0.0 && s < 0.7) {
      float h1 = fract(sin(n * 12.9898) * 43758.5453), h2 = fract(sin(n * 78.233) * 43758.5453), az = (h1 - 0.5) * 1.5, el = 0.45 + 0.4 * h2;
      vec3 p0 = vec3(sin(az) * cos(el), sin(el), cos(az) * cos(el)), v = normalize(cross(p0, vec3(h2 - 0.5, 0.35, 0.5 - h1))); if (v.y > 0.0) v = -v;
      vec3 e = d - (p0 + v * s * 0.42); float al = clamp(dot(e, -v), 0.0, 0.11); float off = length(e + v * al);
      col += vec3(0.8, 0.9, 1.0) * (0.22 * sin(s / 0.7 * 3.1416) * (1.0 - al / 0.11) * smoothstep(max(fp * 1.2, 0.0011), 0.0, off)) * (1.0 - c);
    }
  }
  `;

/** After the air's own march (post.js): what the moon lights between here and
 *  the far shore. Thin air everywhere; a layer lying on the lake, knee high
 *  at this shore and head high far out, sliding with the wind and reaching
 *  over the shingle in tongues; three sheets hung among the trees behind the
 *  house. */
export const MIST_GLSL = /* glsl */ `
uniform float uMoonGain; uniform vec4 uWindG; uniform vec3 uMistM;
float fvBank(vec2 p, float k) {
  vec2 dr = uWindG.xy * uWindG.w * 0.09;
  return fv_vnoise(vec3((p - dr) * 0.05, k + uTime * 0.012)) * 0.62 + fv_vnoise(vec3((p - dr * 1.8) * 0.16 + 7.0, k - uTime * 0.02)) * 0.38;
}
void fv_after(vec3 ro, vec3 rd, float tMax, float jitter, inout vec3 sum, inout float trans) {
  float c = dot(rd, ${glv(M)});
  vec3 L = vec3(0.62, 0.74, 1.0) * uMoonGain * (0.0052 + 0.026 * fv_hg(c, 0.55) + 0.02 * fv_hg(c, 0.2));
  // the sheets behind the house, the nearest first
  if (rd.z < -0.02) for (int i = 0; i < 3; i++) {
    float z = i == 0 ? -12.5 : i == 1 ? -24.0 : -42.0, t = (z - ro.z) / rd.z;
    if (t <= 0.0 || t > tMax) continue;
    vec3 p = ro + rd * t;
    float a = min(0.75, (0.2 + 0.09 * float(i)) * uMistM.z) * smoothstep(0.34, 0.72, fvBank(p.xz * vec2(1.6, 1.0), 3.0 + float(i))) * exp(-max(p.y, 0.0) / (1.7 + float(i))) * smoothstep(0.0, 2.5, tMax - t);
    sum += trans * L * 3.6 * a; trans *= 1.0 - a;
  }
  // mist lying over the meadow, up to the porch and round it (one song's)
  if (uMistM.y > 0.01) {
    float a1 = min(tMax, 42.0), last = 0.0; if (rd.y > 1e-4) a1 = min(a1, max(0.0, (3.2 - ro.y) / rd.y));
    int n = uSteps > 14.0 ? 9 : 6;
    for (int s = 0; s < 9; s++) {
      if (s >= n) break;
      float f = (float(s) + jitter) / float(n), t = a1 * f * f, dt = t - last; last = t;
      vec3 p = ro + rd * t; float b = fvBank(p.xz * 1.9, 5.0), h = 0.3 + 1.1 * b;
      float roofed = step(abs(p.x), 4.5) * step(-9.6, p.z) * step(p.z, -0.35);
      float dens = 0.3 * uMistM.y * (1.0 - roofed) * (0.22 + smoothstep(0.24, 0.66, b)) * exp(-max(p.y, 0.0) / h) * smoothstep(0.6, 4.0, t) * (1.0 - smoothstep(20.0, 25.0, p.z)), a = 1.0 - exp(-dens * dt);
      sum += trans * (L * 3.0 + fv_airLight(p, rd, 0.5, 1.5) * 0.55) * a; trans *= 1.0 - a;
    }
  }
  // the lake's
  float t0 = 0.0, t1 = tMax;
  if (rd.y > 1e-4) t1 = min(t1, (3.4 - ro.y) / rd.y);
  if (rd.z > 1e-4) t0 = max(t0, (20.5 - ro.z) / rd.z); else if (ro.z < 20.5) t1 = -1.0; else t1 = min(t1, (20.5 - ro.z) / min(rd.z, -1e-4));
  if (t1 > t0) {
    int n = uSteps > 14.0 ? 12 : 8; float last = t0;
    for (int s = 0; s < 12; s++) {
      if (s >= n) break;
      float f = (float(s) + jitter) / float(n), t = t0 + (t1 - t0) * f * f, dt = t - last; last = t;
      vec3 p = ro + rd * t; float out_ = p.z - 25.5, b = fvBank(p.xz, 0.0);
      float far = smoothstep(2.0, 62.0, out_), h = mix(0.28, 1.05, far) * (0.5 + 1.0 * b);
      float w = smoothstep(-1.0, 5.0, out_) * mix(0.3, 1.0, far) * smoothstep(0.26, 0.7, b), tongue = smoothstep(-5.0, -1.0, out_) * (1.0 - smoothstep(-1.0, 6.0, out_)) * smoothstep(0.5, 0.72, b);
      float dens = (0.1 * w + 0.09 * tongue) * uMistM.x * exp(-max(p.y, 0.0) / h), a = 1.0 - exp(-dens * dt);
      sum += trans * (L * 2.6 + fv_airLight(p, rd, 0.5, 1.5) * 0.6) * a; trans *= 1.0 - a;
    }
  }
  // the air
  float a = 1.0 - exp(-0.0011 * max(tMax - 6.0, 0.0));
  sum += trans * L * a; trans *= 1.0 - a;
}
`;

/** The mountains over the far shore: the real ones round Lake McDonald in
 *  Montana, off the public survey of the land, worked out and coloured
 *  beforehand (bake/range.py), and one lit window under them. */
export async function buildRange(scene) {
  const b = await (await fetch(new URL("./textures/range.bin", import.meta.url).href)).arrayBuffer(), [n, m] = new Uint32Array(b, 0, 2);
  const at = 8 + n * 6, g = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), col = new Float32Array(n * 3), p = new Int16Array(b, 8, n * 3), c = new Uint8Array(b, at + m * 2, n * 3);
  for (let i = 0; i < n * 3; i++) { pos[i] = p[i] / 20; col[i] = (c[i] / 255) ** 2 * 0.16 * 1.7; }
  // (the survey's faces stop where a nearer one hid them; to either side of
  // the lake nothing does: their foot is brought down to the water)
  const foot = new Map();
  for (let i = 0; i < n; i++) {
    const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2], k = Math.round((Math.atan2(x, z) * 57.29578) / 0.32), t = y / Math.hypot(x, z), f = foot.get(k);
    if (!f || t < f[0]) foot.set(k, [t, i]);
  }
  const ks = [...foot.keys()].sort((p, q) => p - q), P = Array.from(pos), C = Array.from(col), ix = Array.from(new Uint16Array(b, at, m));
  ks.forEach((k, j) => {
    const i = foot.get(k)[1];
    P.push(pos[i * 3], -6, pos[i * 3 + 2]); C.push(col[i * 3] * 0.8, col[i * 3 + 1] * 0.8, col[i * 3 + 2] * 0.8);
    if (j && k - ks[j - 1] < 4) { const h = foot.get(ks[j - 1])[1]; ix.push(h, i, n + j - 1, i, n + j, n + j - 1); }
  });
  g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(C, 3));
  g.setIndex(new THREE.Uint32BufferAttribute(ix, 1));
  const stuff = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, fog: false });
  // (finer than the survey: gullies and bare rock through the snow, the
  // stands and clearings of the forest below it; fixed to the land)
  stuff.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vLand;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvLand = position;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
varying vec3 vLand;
float lh(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float ln(vec2 p) { vec2 i = floor(p), f = fract(p); f *= f * (3. - 2. * f); return mix(mix(lh(i), lh(i + vec2(1, 0)), f.x), mix(lh(i + vec2(0, 1)), lh(i + 1.), f.x), f.y); }
float lr(vec2 p) { return 1. - abs(2. * ln(p) - 1.); }`).replace("#include <color_fragment>", `#include <color_fragment>
{
  float r = length(vLand.xz); vec2 q = vec2(atan(vLand.x, vLand.z), vLand.y / r) * 57.3; // degrees
  float px = fwidth(q.x) + fwidth(q.y), snow = smoothstep(.018, .07, diffuseColor.b), k = 1. + step(600., r);
  vec2 w = q + (vec2(ln(q * 1.1), ln(q * 1.1 + 9.)) - .5) * .9;
  float gully = lr(vec2(w.x * 1.5 + w.y * .55, w.y * .5)) * .55 + lr(vec2(w.x * 3.4 - w.y * 1.1, w.y * 1.2 + 4.)) * .3 + ln(w * vec2(7., 4.)) * .25 * smoothstep(.5, .15, px);
  float stand = ln(w * vec2(1.6, 3.) * k) * .6 + ln(w * vec2(5., 8.)) * .4;
  diffuseColor.rgb *= mix(.62 + .76 * stand, mix(.2, 1.25, smoothstep(.42, .74, gully)), snow);
}`);
  };
  const mesh = new THREE.Mesh(g, stuff);
  mesh.name = "range";
  // (a brighter moon finds the snow on them)
  mesh.onBeforeRender = () => mesh.material.color.setScalar(NIGHT.moon ** 1.8 * (1 - 0.8 * NIGHT.uSkyM.value.x));
  mesh.userData.passable = true;
  scene.add(mesh);
  const lamp = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.65), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 1.25, 0.4), side: THREE.DoubleSide, fog: false }));
  lamp.position.set(34, 2.6, 207);
  lamp.name = "far window";
  lamp.userData.passable = true;
  scene.add(lamp);
  return mesh;
}
