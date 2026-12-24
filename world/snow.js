// Snow, as it comes over this lake in December: the first thin one of the
// winter. Two things go by one number (moods.js, snow): what falls, large slow
// flakes drawn on the picture after the lens as the rain is; and what lies,
// worked out in every material of the yard by which way its face looks, how
// much of the sky it sees (yardlight.js knows) and a slow noise, so that
// nothing is loaded for it and nothing drawn twice.
import * as THREE from "three";
import { DAY } from "./config.js";
import { WIND, pressure } from "./wind.js";
import { NIGHT, MOON_DIR } from "./night.js";
import { LIGHT_GLSL } from "./lights.js";
import { NOISE, LENS_GLSL, DROPS_FRAG, DROPS_VERT, VR_ADD } from "./glsl.js";
import { HM_GLSL, SM_GLSL } from "./shadows.js";

export const SNOW = {
  /** how much lies 0..1, the campfire's size, the train's nose (its snow rides with it), how strong the moon is */
  uSnow: { value: new THREE.Vector4(0, 1, 0, 1) },
  /** how much falls, 0..1 */
  fall: 0,
};
const asked = new URLSearchParams(location.search).get("snow"); // (lookdev: ?snow=0..1 holds it)
const held = asked === null ? null : Math.min(1, Math.max(0, Number(asked) || 0));

let begun = false; // (the first look finds it lying)
/** Once a frame, by the weather (moods.js). now: how much falls; goal: how much is to lie in the end. */
export function setSnow(now, goal, dt, moon, fire, fixed) {
  const u = SNOW.uSnow.value;
  if (DAY) return;
  SNOW.fall = held ?? (now < 0.004 ? 0 : now);
  // (it settles while it falls, and melts away in half a minute when it has stopped)
  const want = held ?? goal;
  u.x = fixed || held !== null || !begun ? want : u.x + (want - u.x) * (1 - Math.exp(-dt / (want > u.x ? 13 : 9)));
  begun = true; if (u.x < 0.003 && want === 0) u.x = 0;
  u.y = fire; u.w = moon;
}
export const setSnowTrain = (nose) => { SNOW.uSnow.value.z = nose; };

const M = MOON_DIR, ML = Math.hypot(...M), MOON = `vec3(${M.map((v) => (v / ML).toFixed(4)).join(", ")})`;
/** What lies on a face. */
export const SNOW_GLSL = /* glsl */ `
uniform vec4 uSnow;
float snH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float snN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(snH(i), snH(i + vec2(1.0, 0.0)), f.x), mix(snH(i + vec2(0.0, 1.0)), snH(i + 1.0), f.x), f.y); }
// (with its slope, for the lie of it)
vec3 snG(vec2 p) { vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f), d = 6.0 * f * (1.0 - f); float a = snH(i), b = snH(i + vec2(1.0, 0.0)), c = snH(i + vec2(0.0, 1.0)), e = snH(i + 1.0); return vec3(mix(mix(a, b, u.x), mix(c, e, u.x), u.y), d * (vec2(b - a, c - a) + (a - b - c + e) * u.yx)); }
// how open a place is to what falls: the sky it sees, and no roof over it (a
// little is blown in over the porch's edge and its rail)
float snOpen(vec3 p, float sky) {
  float o = smoothstep(0.1, 0.62, sky);
  float in_ = smoothstep(4.95, 4.45, abs(p.x)) * step(-9.95, p.z), front = 3.35 + (-2.2 - p.z) * -0.0;
  float under = in_ * (p.z < -2.3 ? step(p.y, 3.3) : step(p.y, 2.36 + max(0.0, -0.3 - p.z) * 0.3)) * smoothstep(0.12, -0.12, p.z);
  float blown = smoothstep(-1.15, -0.2, p.z); 
  return o * (1.0 - under * (1.0 - 0.6 * blown * blown));
}
// the fire keeps what is near it clear
float snWarm(vec3 p) { return smoothstep(1.5, 3.6 + 0.6 * uSnow.y, length((p - vec3(4.0, 0.2, 20.0)) * vec3(1.0, 1.4, 1.0))); }
`;

/** Lay it on a material's shader, before it is lit. leaf: thin and cut out (its
 *  openness comes from its corners, vSnO); moves: it rides on the train. */
export const snowOn = ({ leaf, moves, field, card }) => /* glsl */ `
if (uSnow.x > 0.002) {
  vec3 snP = (-vViewPosition - viewMatrix[3].xyz) * mat3(viewMatrix), snF = normalize(nonPerturbedNormal * mat3(viewMatrix)), snM = normalize(normal * mat3(viewMatrix)), snE = cameraPosition - snP;
  float snD = length(snE); snE /= snD;
  float snO = ${leaf ? "vSnO" : "snOpen(snP, fvSky_(snP, snF))"} * snWarm(snP);
  ${moves ? "snP.x -= uSnow.z; snO *= smoothstep(1.5, 1.9, snP.y);" : ""} // (under a car in motion nothing settles)
  float lie = pow(uSnow.x, 0.62) + 0.42 * smoothstep(0.62, 1.0, uSnow.x), lots = smoothstep(0.6, 0.95, uSnow.x);
  if (snO > 0.01) {
${leaf ? `
    // needles, leaves and blades: it sits on their upper side, in clots along a bough
    float up = ${field ? "abs(snF.y)" : "0.42 + 0.58 * abs(snF.y)"}, // (a drawn bough stands for many needles, whichever way its card lies)
       top = smoothstep(-0.12, 0.3, snE.y * 1.4 + 0.12);
    float n = snN(snP.xz * 2.3 + snP.y * 1.7) * 0.5 + snN(snP.xz * 11.0 + snP.y * 9.0) * 0.32 + snN(snP.xz * 43.0 + snP.y * 31.0) * 0.18;
    float a = lie * snO * smoothstep(0.12, 0.75, up) * mix(0.35, 1.0, top) * ${field ? "0.74" : "1.0"};
    float s = smoothstep(-0.1, 0.12, a - mix(0.16, 1.0, clamp((n - 0.5) * 1.7 + 0.5, 0.0, 1.0))) * ${field ? "0.62" : "0.66 * mix(0.42, 1.0, smoothstep(0.55, 1.5, snP.y))"} * (0.30 + 0.70 * smoothstep(0.42, 0.60, n)); // (a broad leaf low down carries flecks of it, not a sheet)
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.66, 0.73, 0.82), s);
    roughnessFactor = mix(roughnessFactor, 0.95, s);
` : `
    ${field ? "float trod = fv_trod;" : "float trod = 0.0;"}
    // (a rail's head is wiped by the wheels)
    ${field || moves ? "" : "trod = step(0.284, snP.y) * step(snP.y, 0.31) * step(abs(abs(snP.z - 10.2) - 0.7525), 0.04);"}
    float up = mix(snF.y, snM.y, 0.35), close = 1.0 - smoothstep(1.6, 6.0, snD);
    vec2 q = snP.xz + snP.y * vec2(0.31, 0.17);
    vec3 n1 = snG(q * 0.62 + 3.0), n2 = snG(q * 2.1 + 9.0), n3 = snG(q * 7.3), n4 = snG(q * 27.0); float n5 = snN(q * 118.0);
    float n = n1.x * ${field ? "0.42" : "0.22"} + n2.x * ${field ? "0.27" : "0.33"} + n3.x * ${field ? "0.2" : "0.28"} + n4.x * ${field ? "0.11" : "0.17"};
    n = clamp((n - 0.5) * 1.75 + 0.5, 0.0, 1.0);
    float a = lie * snO * smoothstep(0.28, 0.8, up) * (1.0 - 0.92 * trod * (1.0 - 0.55 * lots)), h = a * 1.14 - mix(0.12, 1.0, n);
    // towards its edge it thins out into grains, and some lie beyond it
    float thin = 1.0 - smoothstep(0.02, 0.2, h), grain = ((n5 - 0.5) * 0.17 * close + (n4.x - 0.5) * 0.07) * thin;
    float s = smoothstep(-0.02, 0.055, h + grain), deep = smoothstep(0.0, 0.32, h);
    s = max(s, 0.6 * close * smoothstep(0.70, 0.86, n5 + 0.1 * n4.x) * smoothstep(-0.2, -0.02, h));
    // its edge has melted into what it lies on, which is dark with it
    float wet = smoothstep(-0.13, 0.0, h) * (1.0 - s);
    diffuseColor.rgb *= 1.0 - 0.42 * wet; roughnessFactor *= 1.0 - 0.4 * wet;
    if (s > 0.0) {
      // the lie of it: blown into low waves, sunk where the grass holds it up less, crumbling at the edge
      vec2 g = -(n1.yz * 0.10 + n2.yz * 0.17 + n3.yz * 0.2 * (0.6 + 0.4 * thin) + n4.yz * 0.11) * mix(0.55, 1.0, deep);
      g += (vec2(snH(floor(q * 420.0)), snH(floor(q * 420.0) + 31.0)) - 0.5) * 0.34 * close;
      vec3 X = dFdx(-vViewPosition), Y = dFdy(-vViewPosition), r1 = cross(Y, normal), r2 = cross(normal, X); float d = dot(X, r1), hh = (1.0 - exp(-max(h + grain, 0.0) * 14.0)) * 0.014;
      vec3 soft = normalize((viewMatrix * vec4(normalize(mix(snM, snF, 0.35 + 0.6 * deep) + vec3(g.x, 0.0, g.y)), 0.0)).xyz);
      soft = normalize(abs(d) * soft - sign(d) * (dFdx(hh) * r1 + dFdy(hh) * r2) * (1.0 - smoothstep(4.0, 9.0, snD)));
      normal = normalize(mix(normal, soft, s));
      // its hollows are bluer and darker than its backs, and it is not clean: needles, bark, dust off the trees
      float back = smoothstep(0.75, 0.2, n3.x * 0.45 + n4.x * 0.25 + n2.x * 0.3);
      vec3 white = mix(vec3(0.52, 0.60, 0.70), vec3(0.83, 0.875, 0.925), deep * (0.45 + 0.55 * back)) * (0.90 + 0.13 * n5);
      if (snD < 8.0) {
        vec2 c = floor(q / 0.13), o = (fract(q / 0.13) - 0.5) * 0.13; float r0 = snH(c + 5.0), r9 = snH(c + 71.0), w = r0 * 6.2832;
        o += (vec2(r9, snH(c + 23.0)) - 0.5) * 0.06; o = vec2(cos(w) * o.x + sin(w) * o.y, cos(w) * o.y - sin(w) * o.x); o.y += o.x * o.x * 9.0 * (r9 - 0.5);
        float px = snD * 0.0011, len = 0.006 + 0.027 * r9 * r9, wid = 0.0007 + 0.0016 * step(0.82, r9);
        float bit = step(0.3, r0) * smoothstep(len + px, len - px, abs(o.x)) * smoothstep(wid + px, max(wid - px, 0.0), abs(o.y)) * min(1.0, wid / px) * (1.0 - smoothstep(5.0, 8.0, snD));
        white = mix(white, vec3(0.055, 0.042, 0.026), 0.85 * bit);
      }
      diffuseColor.rgb = mix(diffuseColor.rgb, white, s * mix(0.72, 1.0, deep));
      roughnessFactor = mix(roughnessFactor, 0.93, s); metalnessFactor *= 1.0 - s;
      // the crystals that happen to face the moon and him: they come and go as he moves
      if (snD < 9.0) {
        float cell = snD < 3.0 ? 0.0045 : 0.011; vec2 k = floor(q / cell), o = fract(q / cell) - 0.5; float r = snH(k + 17.0);
        if (r > 0.93) { vec3 f = normalize(vec3(snH(k + 3.1) - 0.5, 0.45, snH(k + 7.7) - 0.5)), hv = normalize(snE + ${MOON}); float gl = pow(max(dot(f, hv), 0.0), 220.0) * smoothstep(0.5, 0.15, length(o)); totalEmissiveRadiance += vec3(0.75, 0.86, 1.0) * gl * s * snO * uSnow.w * 0.9 * (1.0 - smoothstep(6.0, 9.0, snD)); }
      }
    }
`}
  }
}
`;

// ---------------------------------------------------------------- what falls
// Three depths of it. A flake is a clump of crystals, some millimetres across,
// that sinks at a pace of its own, sways and turns over; near the lens it is
// out of focus, a wide faint disc. All of it stands in the world: a box of it
// goes with him, and what leaves on one side comes in on the other.
function layer({ scene, uniforms, lightU, seed, count, box, near, far, size, lamps }) {
  const base = new THREE.PlaneGeometry(1, 1), geo = new THREE.InstancedBufferGeometry(), rnd = new Float32Array(count * 4);
  let s = seed; for (let i = 0; i < rnd.length; i++) rnd[i] = ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  geo.index = base.index; geo.setAttribute("position", base.getAttribute("position")); geo.setAttribute("aRnd", new THREE.InstancedBufferAttribute(rnd, 4)); geo.instanceCount = count;
  const u = uniforms, mat = new THREE.ShaderMaterial({
    uniforms: {
      ...lightU, uTime: u.uTime, uCam: { value: new THREE.Vector3() }, uBox: { value: box }, uGone: { value: new THREE.Vector4() }, uFall: { value: 0 }, uThick: { value: 0 }, uMoonS: { value: new THREE.Vector3() }, uHot: u.uHot ?? { value: new THREE.Vector3(0, -99, 0) },
      uLensK: u.uLensK, uLensA: u.uLensA, uOut: u.uOut, uJit: u.uJit, uFogJit: u.uFogJit, tSceneDepth: u.tSceneDepth, tFog: u.tFog, uFvEye: u.uFvEye, uFvNear: u.uFvNear,
      ...(lamps ? { tCeil0: u.tCeil0, tCeil1: u.tCeil1, tCeil2: u.tCeil2 } : {}), tHM: u.tHM,
    },
    vertexShader: /* glsl */ `
${LIGHT_GLSL}
${NOISE}
${lamps ? SM_GLSL : ""}
${HM_GLSL}
${LENS_GLSL}
${DROPS_VERT}
attribute vec4 aRnd;
uniform float uTime, uFall, uThick, uFvNear; uniform vec3 uCam, uBox, uMoonS, uHot; uniform vec4 uGone; uniform vec2 uOut;
varying vec3 vC; varying vec2 vQ; varying float vZ, vSoft, vTurn;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vC = vec3(0.0); vQ = position.xy * 2.0; vZ = vSoft = vTurn = 0.0;
  if (aRnd.w * 0.97 > uFall) return; // (a light fall has fewer, not fainter ones)
  float r = fract(aRnd.w * 47.13 + aRnd.x * 7.0), ph = aRnd.x * 37.0 + aRnd.z * 11.0, big = 0.45 + 0.9 * r * r + 0.25 * aRnd.y;
  // (uGone: how far the air has carried them by now, and how far they have sunk)
  vec3 p = aRnd.xyz * uBox + vec3(uGone.x, 0.0, uGone.z) * (0.82 + 0.36 * r) - vec3(0.0, uGone.y * (0.72 + 0.5 * fract(ph)), 0.0);
  float w = 0.7 + 0.9 * fract(ph * 1.7); p += vec3(sin(uTime * w + ph), 0.3 * sin(uTime * w * 2.1 + ph), cos(uTime * w * 0.83 + ph * 1.3)) * (0.07 + 0.16 * fract(ph * 3.1));
  p = mod(p - uCam + uBox * 0.5, uBox) - uBox * 0.5 + uCam;
  float d = distance(p, cameraPosition);
  if (d < ${near.toFixed(2)} || d > ${far.toFixed(1)} || p.y < 0.0 || p.y < fv_hmH(p.xz)) return;
  // none in the house, nor under its roofs
  if (abs(p.x) < 5.02 && p.z < 0.05 && p.z > -9.95 && p.y < (p.z > -2.3 ? 2.5 - 0.42 * p.z : 3.4 + 2.95 * (1.0 - abs(p.z + 5.8) / 4.2))) return;
  vec4 c = viewMatrix * vec4(p, 1.0); if (c.z > -0.05) return; c = projectionMatrix * c; if (abs(c.x) > c.w * 1.25 || abs(c.y) > c.w * 1.25) return; // (out of the picture: nothing to work out)
  vec3 at = fv_undistort(c.xy / c.w * 0.5 + 0.5);
  float edge = smoothstep(${near.toFixed(2)}, ${(near * 1.6).toFixed(2)}, d) * (1.0 - smoothstep(${(far * 0.72).toFixed(1)}, ${far.toFixed(1)}, d));
  // over the fire it is gone before it lands
  edge *= mix(1.0, smoothstep(0.4, 2.0, distance(p.xz, uHot.xz)), 1.0 - smoothstep(1.6, 3.6, p.y - uHot.y));
  if (edge <= 0.0) return;
  vec3 view = (p - cameraPosition) / d;
  // the moon behind it makes it shine, the sky and the lit ground the rest
  float mo = dot(view, ${MOON});
  vec3 lit = uMoonS * (0.55 + 1.5 * pow(max(mo, 0.0), 6.0)) + vec3(0.014, 0.018, 0.026);
${lamps ? `  vec4 cA, cB, cC; fv_ceilings(p.xz, cA, cB, cC);
  for (int i = 0; i < FV_MAXL; i++) { if (i >= uLCount) break; vec3 toL, e = fv_lightAt(i, p, toL); e *= fv_lit(i, cA, cB, cC, p.y, 0.4); lit += min(e * (0.075 + 0.5 * fv_hg(dot(view, toL), 0.6)), vec3(2.2)); }` : ""}
  // it turns as it sinks: broad, then nearly on its edge, and a glint between
  float tr = uTime * (0.8 + 2.2 * fract(ph * 5.3)) + ph, face = 0.55 + 0.45 * abs(cos(tr)), glint = pow(max(sin(tr * 1.7), 0.0), 24.0);
  float px = ${size.toFixed(4)} * (1.0 + 0.5 * uThick) * big / max(c.w, 0.1) * uOut.y * projectionMatrix[1][1] * 0.5 * at.z;
  // (a lens set for the middle distance: what is within an arm's length spreads)
  float blur = max(0.0, 1.0 / max(d, 0.2) - 0.45) * 0.0105 * uOut.y * uFvNear, w1 = max(px + blur, ${lamps ? "1.7" : "1.45"} * uOut.y / 1080.0);
  float cover = clamp(px * px / (w1 * w1), 0.0, 1.0);
  vC = lit * edge * (0.8 + 1.6 * glint) * (1.0 + (${lamps ? "2.4" : "3.6"} - 2.0 * (1.0 - smoothstep(0.5, 1.5, d))) * uThick) * mix(cover, sqrt(cover), 0.35) * smoothstep(0.0, 0.12, uFall - aRnd.w * 0.97 + 0.02);
  vSoft = clamp(blur / max(px, 0.5), 0.0, 1.0); vSoft = max(vSoft, 1.0 - smoothstep(2.0, 7.0, w1)); vTurn = ph;
  float ca = cos(tr * 0.6), sa = sin(tr * 0.6); vec2 k = position.xy * vec2(mix(face, 1.0, vSoft), 1.0); k = vec2(ca * k.x - sa * k.y, sa * k.x + ca * k.y);
  vZ = c.z / c.w;
  gl_Position = fv_dropAt((at.xy + k * w1 * 1.35 / uOut) * 2.0 - 1.0, vZ);
}`,
    fragmentShader: /* glsl */ `
${DROPS_FRAG}
varying vec3 vC; varying vec2 vQ; varying float vSoft, vTurn;
void main() {
  // a clump: ragged round its edge, thin in places; far or near ones only a soft disc
  float r = length(vQ), a = atan(vQ.y, vQ.x), rag = 0.68 + 0.13 * sin(a * 3.0 + vTurn) + 0.1 * sin(a * 7.0 + vTurn * 2.3) + 0.06 * sin(a * 13.0 - vTurn);
  float clump = smoothstep(rag, rag - 0.3, r) * (0.72 + 0.28 * sin(vQ.x * 9.0 + vTurn) * sin(vQ.y * 8.0 - vTurn)), disc = smoothstep(1.0, 0.45, r);
  gl_FragColor = vec4(vC * mix(clump, disc, vSoft) * fv_dropShows(), 1.0);
  ${VR_ADD}
  #include <colorspace_fragment>
}`,
    transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
  });
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.renderOrder = 5; mesh.name = "snowfall"; scene.add(mesh);
  return mesh;
}

export function buildSnowfall({ scene, uniforms, lightU, quality }) {
  const low = quality === "low", V = (x, y, z) => new THREE.Vector3(x, y, z), o = { scene, uniforms, lightU };
  const meshes = [
    layer({ ...o, seed: 4711, count: low ? 8000 : 14000, box: V(8, 6, 8), near: 0.35, far: 4, size: 0.0085, lamps: true }),
    layer({ ...o, seed: 9127, count: low ? 22000 : 48000, box: V(20, 12, 20), near: 2.6, far: 10, size: 0.0105, lamps: true }),
    layer({ ...o, seed: 3301, count: low ? 20000 : 44000, box: V(70, 24, 70), near: 7.5, far: 35, size: 0.017, lamps: false }),
  ];
  // (drawn, with nothing falling, for its first frames: so its programs are built behind the loading card)
  const MANY = new Map(meshes.map((m) => [m, m.geometry.instanceCount]));
  let warm = 4, last = null; const gone = new THREE.Vector4(), way = WIND.uWindG.value;
  return {
    meshes,
    update(camPos, t, fixed) {
      const on = SNOW.fall > 0, dt = last === null ? 0 : Math.min(0.1, Math.max(0, t - last)); last = t;
      const g = 0.16 + 1.5 * pressure(t);
      if (fixed) gone.set(way.x * t * 0.6, t * 0.85, way.y * t * 0.6, 0);
      else { gone.x += way.x * g * dt; gone.z += way.y * g * dt; gone.y += (0.85 - 0.12 * SNOW.fall) * dt; }
      // (a light fall is a sixth of a heavy one)
      const share = (few) => SNOW.fall * (SNOW.fall < 0.5 ? few : few + (1 - few) * ((SNOW.fall - 0.5) / 0.5) ** 1.4), thick = Math.min(1, SNOW.fall * 3) * Math.min(1, 0.4 + Math.max(0, SNOW.fall - 0.42));
      for (const m of meshes) {
        m.visible = on || warm > 0; if (!m.visible) continue;
        const u = m.material.uniforms; u.uCam.value.copy(camPos); u.uGone.value.copy(gone); u.uFall.value = share([0.6, 0.42, 0.5][meshes.indexOf(m)]); u.uThick.value = thick; m.geometry.instanceCount = on ? MANY.get(m) : 1;
        u.uMoonS.value.set(0.62, 0.76, 1).multiplyScalar(0.11 * NIGHT.uDirect.value + 0.028 * NIGHT.uMoonGain.value);
      }
      if (warm > 0) warm--;
    },
  };
}
