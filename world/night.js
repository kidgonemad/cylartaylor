// The night itself, past the clearing: the range across the lake, the cloud
// that drifts over the moon, and the mist on the water, all in one moonlight.
import * as THREE from "three";
import { WIND } from "./wind.js";
import { FINE } from "./tex.js";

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
  drift: 1, moon: 1, run: 0, aurora: 1, // (aurora: the weather's share of the northern lights)
};
const M = new THREE.Vector3(...MOON_DIR).normalize(), glv = (v) => `vec3(${[v.x, v.y, v.z].map((c) => c.toFixed(5)).join(", ")})`;
const fold = new URLSearchParams(location.search).get("cover"); // (lookdev: ?cover=0..1 holds the cloud)

/** How much cloud stands before the moon at t, 0..1, before the mood's share: a
 *  bank comes over every three minutes or so, takes half a minute to close and
 *  as long to go. The clouds themselves are made by the same curve (clouds.js),
 *  so what one sees there and what falls on the ground are one. */
export const passing = (t) => { const s = 0.5 + 0.32 * Math.sin(t * 0.0323 - 1.9) + 0.22 * Math.sin(t * 0.01332 - 0.6), k = Math.min(1, Math.max(0, (s - 0.62) / 0.3)); return k * k * (3 - 2 * k); };
passing.glsl = "float fvPassing(float t) { return smoothstep(0.62, 0.92, 0.5 + 0.32 * sin(t * 0.0323 - 1.9) + 0.22 * sin(t * 0.01332 - 0.6)); }";

/** The clock's part. */
export function setNight() {
  const t = NIGHT.run, over = NIGHT.uSkyM.value.x;
  NIGHT.uCover.value = fold !== null ? Number(fold) : Math.min(1, passing(t) * NIGHT.drift);
  const open = (1 - 0.45 * NIGHT.uCover.value) * NIGHT.moon;
  NIGHT.uMoonGain.value = open * (1 - 0.55 * over);
  NIGHT.uDirect.value = open * Math.max(0, 1 - over) ** 1.6;
}

/** In the sky's shader, over its stars' own light and its moon (md: how far
 *  off that is): the veils, the ring of colour the moon draws in what is thin,
 *  the clouds (clouds.js), lightning, and now and then a star that falls. */
export const CLOUD_GLSL = `{
    vec4 cl = fvClouds(d); float vl = fvVeil(d, log2(fp * 260.0 / (up + 0.12) + 1.0)), thin = cl.a * (1.0 - cl.a);
    // (threads of ice in the moon's light: bright round it, a breath elsewhere)
    col = col * (1.0 - 0.5 * vl) + vec3(0.70, 0.80, 1.0) * uClo.y * vl * (0.0032 + 0.018 * exp(-md / 0.36) + 0.06 * exp(-md / 0.085));
    // its corona: small drops bend red farther than blue
    { vec3 x = max(md - uMoonR * 0.55, 0.0) * 62.0 / vec3(1.24, 1.03, 0.86), y = x - 5.2, z = x - 8.6;
      col += (exp(-x * x * 0.21) * 0.10 + exp(-y * y * 0.8) * 0.013 + exp(-z * z * 0.7) * 0.004) * vec3(1.0, 0.93, 0.84) * uClo.y * min(1.0, 0.10 + 1.1 * vl + 2.2 * thin) * (1.0 - 0.7 * uSkyM.x); }
    // the clouds: silver from the moon, a little from the sky and the northern lights
    vec3 lit = mix(vec3(0.62, 0.76, 1.06), vec3(0.96, 0.97, 1.0), exp(-md * 3.2)) * uClo.y * (0.2 * cl.r / (1.0 + 0.5 * cl.r)) + (vec3(0.0046, 0.0066, 0.0112) * (0.35 + 0.65 * uClo.y) + vec3(0.0026, 0.0024, 0.0016) * uSkyM.x + uCloTint * 0.012) * cl.g;
    // (and the lit air before them, the farther the more)
    lit += mix(vec3(0.0022, 0.0040, 0.0088) * (0.3 + 0.7 * uClo.y), vec3(0.0036, 0.0043, 0.0056), uSkyM.x) * (1.0 - cl.a) * (1.0 - exp(-cl.b / (1.02 - cl.a) / 22.0));
    if (uFlash > 0.002) {
      // lightning, from inside them: bright round the strike, a breath of it all over
      float f = max(dot(d, normalize(uFlashDir)), 0.0), f2 = f * f, f8 = f2 * f2; f8 *= f8;
      lit += vec3(0.66, 0.76, 1.0) * uFlash * (0.30 * f8 * f2 + 0.07 * f8 + 0.012) * (1.0 - cl.a) * (0.12 + 1.7 * cl.g * cl.g);
    }
    col = col * cl.a + lit;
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
    // a star that falls: one in a minute or so, gone in under a second
    float n = floor(uTime / 47.0), s = uTime - n * 47.0 - 20.0;
    if (uStatic < 0.5 && s > 0.0 && s < 0.7) {
      float h1 = fract(sin(n * 12.9898) * 43758.5453), h2 = fract(sin(n * 78.233) * 43758.5453), az = (h1 - 0.5) * 1.5, el = 0.45 + 0.4 * h2;
      vec3 p0 = vec3(sin(az) * cos(el), sin(el), cos(az) * cos(el)), v = normalize(cross(p0, vec3(h2 - 0.5, 0.35, 0.5 - h1))); if (v.y > 0.0) v = -v;
      vec3 e = d - (p0 + v * s * 0.42); float al = clamp(dot(e, -v), 0.0, 0.11); float off = length(e + v * al);
      col += vec3(0.8, 0.9, 1.0) * (0.22 * sin(s / 0.7 * 3.1416) * (1.0 - al / 0.11) * smoothstep(max(fp * 1.2, 0.0011), 0.0, off)) * cl.a;
    }
  }
  `;

/** After the air's own march (post.js): what the moon lights between here and
 *  the far shore. Thin air everywhere; a layer lying on the lake, knee high
 *  at this shore and head high far out, sliding with the wind and reaching
 *  over the shingle in tongues; three sheets hung among the trees behind the
 *  house. */
const AIR = 0.8 * (+(new URLSearchParams(location.search).get("bal")?.split(",")[2] ?? 1)); // (how thick that air stands; lookdev: ?bal=)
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
  // wet air standing in the woods: it thickens faster than the way through it
  // grows, lies deepest in the low ground and thins toward the tops, so one
  // row of trees stands clear of the next (Squall's hillside air, used with
  // permission)
  {
    float d = min(tMax, 95.0); vec3 p = ro + rd * d; float y = max(p.y, 0.0);
    float tau = pow(max(0.0, (d - 4.0) * 0.0318), 1.54) * (0.34 + 0.86 * exp(-y / 3.4)) * exp(-max(y - 5.0, 0.0) / 11.0) * (0.55 + 0.9 * fvBank(p.xz * 0.8, 9.0));
    tau *= (1.0 - smoothstep(9.0, 21.0, p.z)) * smoothstep(-0.2, 0.25, 0.35 - rd.z) * ${AIR.toFixed(3)} * uMistM.z;
    float a = 1.0 - exp(-tau); sum += trans * mix(L * 2.5, vec3(0.005, 0.0072, 0.0123) * (1.0 + 1.8 * exp(-3.5 * max(rd.y, 0.0))) * (0.4 + 0.6 * uMoonGain), 0.72) * a; trans *= 1.0 - a;
  }
  // the air
  float a = 1.0 - exp(-0.0011 * max(tMax - 6.0, 0.0));
  sum += trans * L * a; trans *= 1.0 - a;
}
`;

/** The mountains over the far shore: the real ones round Lake McDonald in
 *  Montana, off the public survey of the land, worked out and coloured
 *  beforehand (bake/pano.py), and one lit window under them. */
export async function buildRange(scene) {
  // (one long picture out of the survey's heights and photographs, bake/pano.py:
  // 208 degrees round, from a little under the water to over the highest top)
  const FAR = 620, E0 = -0.9, E1 = 13.73, NX = 160, NY = 20, map = await new THREE.TextureLoader().loadAsync(new URL(`./textures/range${FINE ? "" : "1"}.webp`, import.meta.url).href);
  const P = [], UV = [], ix = [];
  for (let j = 0; j <= NY; j++) for (let i = 0; i <= NX; i++) {
    const u = i / NX, v = j / NY, a = ((-104 + 208 * u) * Math.PI) / 180;
    P.push(-Math.sin(a) * FAR, Math.tan(((E0 + (E1 - E0) * v) * Math.PI) / 180) * FAR, Math.cos(a) * FAR); UV.push(u, v);
    if (i && j) { const k = j * (NX + 1) + i; ix.push(k, k - 1, k - NX - 1, k - 1, k - NX - 2, k - NX - 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(UV, 2)); g.setIndex(ix);
  const stuff = new THREE.MeshBasicMaterial({ map, side: THREE.DoubleSide, fog: false, transparent: true, alphaTest: 0.02 });
  stuff.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace("#include <map_fragment>", "vec4 land = texture2D(map, vMapUv); float l = land.g * land.g; l *= l * 0.272; diffuseColor *= vec4(l * mix(vec3(0.7, 1.005, 1.46), vec3(0.84, 0.985, 1.32), smoothstep(0.015, 0.1, l)), land.a); // (fourth-root coded, brightness alone)");
  };
  const mesh = new THREE.Mesh(g, stuff);
  mesh.name = "range"; mesh.renderOrder = -5;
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
