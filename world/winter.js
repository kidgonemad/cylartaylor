// The body of the snow: the caps on eaves, ridges, rails and posts, the
// drifts at their feet and the ice under the gutters (bake/blend/winter.py),
// over what snow.js colours. Every corner knows the way back to what it lies
// on, and goes it as the snow melts: nothing is left hanging. One draw for
// the snow, one for the ice; nothing is loaded but the shapes.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { FINE } from "./tex.js";
import { DAY } from "./config.js";
import { MOON_DIR } from "./night.js";
import { SNOW, SNOW_GLSL } from "./snow.js";

const REACH = 0.4; // (as in winter.py)
const ML = Math.hypot(...MOON_DIR), MOON = `vec3(${MOON_DIR.map((v) => (v / ML).toFixed(4)).join(", ")})`;
const swap = (src, a, b) => { if (!src.includes(a)) throw new Error("winter: no " + a); return src.replace(a, () => b); };
const uniforms = { uSnow: SNOW.uSnow, uDrip: { value: 0 } };

// it does not all come at once, nor all go: by the place
const GROW = /* glsl */ `
attribute vec4 aRoot; varying float vThick, vGrow; varying vec3 vAt;
uniform vec4 uSnow; uniform float uDrip;
float wnH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float wnN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(wnH(i), wnH(i + vec2(1.0, 0.0)), f.x), mix(wnH(i + vec2(0.0, 1.0)), wnH(i + 1.0), f.x), f.y); }
float wnGrow(vec3 root) { return smoothstep(0.0, 1.0, clamp((min(uSnow.x, 0.45) / 0.45 * 1.4 - 0.4 * wnN(root.xz * 1.6 + root.y)), 0.0, 1.0)); }
`;
const root = `vec3 wnR = (aRoot.xyz - 0.50196) * ${(2 * REACH).toFixed(3)};`;

function snowy() {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, metalness: 0 });
  m.name = "winter snow"; m.envMapIntensity = 0.02;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = swap(swap(s.vertexShader, "#include <common>", "#include <common>\n" + GROW), "#include <begin_vertex>", `#include <begin_vertex>
  ${root} vGrow = wnGrow(position + wnR); vThick = aRoot.w; vAt = position; transformed += wnR * (1.0 - vGrow);`);
    let f = swap(s.fragmentShader, "#include <common>", `#include <common>\nvarying float vThick, vGrow; varying vec3 vAt;\n${SNOW_GLSL}
float wn3(vec3 p) { return snN(p.xz + p.y * vec2(0.71, -0.53)) * 0.6 + snN(p.xy * vec2(1.0, 1.3) + p.z * 0.6) * 0.4; }`);
    f = swap(f, "#include <lights_physical_fragment>", `
  if (vGrow < 0.02) discard;
  float wnD = length(vViewPosition), wnClose = 1.0 - smoothstep(1.2, 5.5, wnD);
  vec3 wnW = normalize(normal * mat3(viewMatrix)), wnE = normalize(vViewPosition * mat3(viewMatrix));
  // grains and clots: the lie of its skin, coarser where it has broken off
  float wnSide = 1.0 - smoothstep(0.15, 0.75, wnW.y), n1 = wn3(vAt * 11.0), n2 = wn3(vAt * 38.0), n3 = wn3(vAt * 130.0), n4 = wn3(vAt * 420.0);
  float wnH_ = (n1 * 0.011 + n2 * 0.0046 * (1.0 + wnSide) + (n3 * 0.0011 + n4 * 0.0005 * wnClose) * (1.0 + 0.8 * wnSide)) * (1.0 - smoothstep(6.0, 14.0, wnD) * 0.7);
  vec3 wnX = dFdx(-vViewPosition), wnY = dFdy(-vViewPosition), wnA = cross(wnY, normal), wnB = cross(normal, wnX); float wnJ = dot(wnX, wnA);
  normal = normalize(abs(wnJ) * normal - sign(wnJ) * (dFdx(wnH_) * wnA + dFdy(wnH_) * wnB));
  float wnBack = smoothstep(0.25, 0.7, n1 * 0.45 + n2 * 0.35 + n3 * 0.2);
  // blue in its hollows and its thickness, a little of the roof's litter in it, glassy where it thaws at its rim
  diffuseColor.rgb = mix(vec3(0.42, 0.52, 0.66), vec3(0.85, 0.89, 0.935), (0.35 + 0.65 * wnBack) * mix(1.0, 0.8, wnSide)) * (0.93 + 0.1 * n4);
  float wnThin = 1.0 - smoothstep(0.0, 0.16, vThick * vGrow);
  { vec2 q = vAt.xz + vAt.y * vec2(0.4, 0.3), c = floor(q / 0.09), o = (fract(q / 0.09) - 0.5) * 0.09; float r0 = snH(c + 5.0), w = r0 * 40.0; o += (vec2(snH(c + 71.0), snH(c + 23.0)) - 0.5) * 0.05; o = vec2(cos(w) * o.x + sin(w) * o.y, cos(w) * o.y - sin(w) * o.x);
    float px = wnD * 0.0011, len = 0.004 + 0.016 * snH(c + 3.0), bit = step(0.62, r0) * smoothstep(len + px, len - px, abs(o.x)) * smoothstep(0.0009 + px, 0.0, abs(o.y)) * (1.0 - smoothstep(3.0, 6.0, wnD)) * smoothstep(0.3, 0.7, wnW.y);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.06, 0.045, 0.028), 0.75 * bit); }
  roughnessFactor = mix(0.92, 0.62, wnThin * wnSide);
  // crystals that happen to face the moon and him
  if (wnD < 8.0) { float cell = wnD < 2.5 ? 0.0042 : 0.010; vec3 k = floor(vAt / cell); float r = snH(k.xz + k.y * 7.3 + 17.0);
    if (r > 0.94) { vec3 g = normalize(wnW + 1.1 * (vec3(snH(k.xy + 3.1), snH(k.zy + 9.4), snH(k.xz + 7.7)) - 0.5)); float gl = pow(max(dot(g, normalize(wnE + ${MOON})), 0.0), 240.0); totalEmissiveRadiance += vec3(0.75, 0.86, 1.0) * gl * uSnow.w * 0.9 * (1.0 - smoothstep(5.5, 8.0, wnD)); } }
  // (a fallen twig under it: its bark)
  if (vThick > 0.97) { float g = snN(vAt.xz * 260.0 + vAt.y * 90.0); diffuseColor.rgb = vec3(0.115, 0.082, 0.056) * (0.55 + 0.9 * g); roughnessFactor = 0.9; }
#include <lights_physical_fragment>`);
    // light goes into it and comes out again a little further on: round the
    // bend of an edge, bluer the longer it was inside; and through a thin rim
    // from behind
    f = swap(f, "#include <lights_fragment_end>", `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
  { float c = dot(normal, directionalLights[0].direction), w = max(0.0, (c + 0.45) / 1.45); w = w * w - max(c, 0.0) * max(c, 0.0); w = max(w, 0.0);
    float thru = pow(max(dot(normalize(vViewPosition), -directionalLights[0].direction), 0.0), 3.0) * (1.0 - vThick * 0.8);
    reflectedLight.directDiffuse += directionalLights[0].color * diffuseColor.rgb * 0.318 * (w * vec3(0.42, 0.62, 0.95) + thru * vec3(0.30, 0.42, 0.55)) * smoothstep(-0.55, 0.3, normalize(nonPerturbedNormal * mat3(viewMatrix)).y); }
#endif`);
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => "winter-snow";
  return m;
}

function icy() {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.07, metalness: 0 });
  m.name = "winter ice"; m.envMapIntensity = 0.02;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    // (in the thick fall they are long, in the usual night short)
    s.vertexShader = swap(swap(s.vertexShader, "#include <common>", "#include <common>\n" + GROW), "#include <begin_vertex>", `#include <begin_vertex>
  ${root} vGrow = wnGrow(position + wnR); vGrow *= mix(0.72, 1.0, smoothstep(0.45, 0.8, uSnow.x)); vThick = aRoot.w; vAt = position; transformed += wnR * (1.0 - vGrow);
  if (aRoot.w > 0.955) { // a drop: it swells at the tip, lets go, and is gone at the ground (its turn is kept in its thickness)
    vec3 c = position + wnR; float n = fract(floor(aRoot.w * 255.0 + 0.5) * 0.618), t = fract(uDrip / (3.5 + 5.0 * n) + n * 9.0) * (3.5 + 5.0 * n), fall = max(0.0, t - 2.2);
    transformed = mix(c, position, smoothstep(0.0, 2.0, t) * vGrow) - vec3(0.0, 4.9 * fall * fall, 0.0); if (transformed.y < 0.05 || vGrow < 0.6) transformed = c; vThick = 0.3; }`);
    let f = swap(s.fragmentShader, "#include <common>", `#include <common>\nvarying float vThick, vGrow; varying vec3 vAt;\n${SNOW_GLSL}`);
    f = swap(f, "#include <lights_physical_fragment>", `
  if (vGrow < 0.02) discard;
  // ribs, bubbles in strings along its heart, a milky foot
  float wnD = length(vViewPosition), wnR1 = snN(vec2(vAt.x * 260.0 + vAt.z * 190.0, vAt.y * 70.0)), wnR2 = snN(vec2(vAt.x * 900.0, vAt.y * 260.0));
  vec3 wnE = normalize(vViewPosition), wnX = dFdx(-vViewPosition), wnY = dFdy(-vViewPosition), wnA = cross(wnY, normal), wnB = cross(normal, wnX); float wnJ = dot(wnX, wnA), wnH_ = (wnR1 * 0.0012 + wnR2 * 0.0003) * (1.0 - smoothstep(2.0, 7.0, wnD));
  normal = normalize(abs(wnJ) * normal - sign(wnJ) * (dFdx(wnH_) * wnA + dFdy(wnH_) * wnB));
  float wnF = clamp(dot(normal, wnE), 0.0, 1.0), wnMilk = smoothstep(0.62, 0.95, snN(vec2(vAt.x * 120.0 + vAt.z * 90.0, vAt.y * 24.0)) * 0.6 + 0.5 * smoothstep(0.35, 0.95, wnF) * snN(vAt.xy * vec2(500.0, 160.0)));
  diffuseColor.rgb = vec3(0.62, 0.72, 0.80) * mix(0.03, 0.42, wnMilk);
#include <lights_physical_fragment>`);
    f = swap(f, "#include <lights_fragment_end>", `#include <lights_fragment_end>
  { // what is behind it, turned over and drawn thin as through a glass rod: the place (yardlight.js has it photographed), the moon, the bulb on the porch and the lit windows
    vec3 eye = normalize(-vViewPosition * mat3(viewMatrix)), n = normalize(normal * mat3(viewMatrix)), d = normalize(refract(eye, n, 0.763) - n * 0.42 * wnF), at = vAt;
    vec3 seen = uYSky * mix(0.06, 0.34, smoothstep(-0.2, 0.5, d.y));
    if (uShineAt.w > 0.5) seen = mix(seen, min(textureLod(tShine, d, 1.0).rgb, vec3(3.0)), 0.75);
    seen += vec3(0.62, 0.76, 1.0) * uSnow.w * (0.9 * pow(max(dot(d, ${MOON}), 0.0), 26.0) + 0.05);
    vec3 lamp = vec3(0.0, 2.2, -1.9) - at, w1 = vec3(clamp(at.x, -3.2, 3.2), 1.5, -2.2) - at; float l2 = dot(lamp, lamp), l3 = dot(w1, w1);
    if (at.z > -2.3) seen += uYHouse * (0.85 * pow(max(dot(d, lamp / sqrt(l2)), 0.0), 14.0) / (0.6 + 0.35 * l2) + 0.30 * pow(max(dot(d, w1 / sqrt(l3)), 0.0), 4.0) / (0.8 + 0.5 * l3));
    float fr = 0.02 + 0.98 * pow(1.0 - wnF, 5.0), rim = smoothstep(0.05, 0.42, wnF);
    totalEmissiveRadiance += seen * vec3(0.86, 0.95, 0.98) * (1.0 - fr) * mix(0.12, 1.25, rim) * (1.0 - 0.6 * wnMilk);
  }`);
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => "winter-ice";
  return m;
}

/** Lay it over the place. Resolves to what is called each frame. */
export async function buildWinter(scene) {
  if (DAY) return () => {};
  const { scene: file } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(new URL(`./models/winter${FINE ? "" : "1"}.glb`, import.meta.url).href), out = [];
  file.updateMatrixWorld(true);
  const mats = { snow: snowy, ice: icy };
  file.traverse((o) => {
    if (!o.isMesh) return;
    // (packed as whole numbers with a scale on the node: plain metres again)
    const q = o.geometry, g = new THREE.BufferGeometry(), n = q.attributes.position.count, v = new THREE.Vector3(), N = new THREE.Matrix3().getNormalMatrix(o.matrixWorld), P = new Float32Array(n * 3), Q = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { v.fromBufferAttribute(q.attributes.position, i).applyMatrix4(o.matrixWorld).toArray(P, i * 3); v.fromBufferAttribute(q.attributes.normal, i).applyMatrix3(N).normalize().toArray(Q, i * 3); }
    g.setAttribute("position", new THREE.BufferAttribute(P, 3)); g.setAttribute("normal", new THREE.BufferAttribute(Q, 3)); g.setAttribute("aRoot", q.attributes.color); g.setIndex(q.index); out.push([o.name || o.parent.name, g]);
  });
  const parts = out.map(([name, g]) => {
    const o = new THREE.Mesh(g, mats[name]()); o.name = "winter " + name; o.receiveShadow = true; o.castShadow = false; o.matrixAutoUpdate = false; o.userData.passable = true; scene.add(o); return o;
  });
  // (drawn, though nothing lies, for its first frames: so its programs are built behind the loading card)
  let warm = 4;
  return (time) => { uniforms.uDrip.value = time; const on = SNOW.uSnow.value.x > 0.001 || warm > 0; if (warm > 0) warm--; for (const o of parts) o.visible = on; };
}
