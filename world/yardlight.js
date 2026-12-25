// One light over the whole yard. How much of the sky each place sees and from
// which side, the moonlight thrown back by everything that stands there, how
// much of the campfire it sees, and what falls out of the house: traced
// beforehand against the yard as it is (bake/yard.py) and looked up here for
// every leaf, blade, log and stone alike. That one answer for all of them is
// what sets them in the same place.
// The way a probe is kept and read (probeUV, localSky, facing) is Squall's own
// code (squall-hillside, by nicdunz), used with permission.
import { NEON_PORCH, NEON_U } from "./xmas.js";
import { TOUCH } from "./touch.js";
import * as THREE from "three";
import { HILL_GLSL } from "./hill.js";
import { FINE } from "./tex.js";
import { SNOW, SNOW_GLSL, snowOn } from "./snow.js";
import { NEAR_OUT, NEAR_OUT_GLSL, loadNearOut } from "./near.js";

const off = new URLSearchParams(location.search).get("yard") === "0"; // (lookdev: ?yard=0, without it)
const SHARP = FINE ? "9.0" : "7.5", SIDE = FINE ? 256 : 96;
const N = FINE ? [256, 192] : [128, 96];
export const YARD = {
  tYard: { value: null },
  uYSky: { value: new THREE.Vector3() }, // the open sky's light on level ground
  uYFire: { value: new THREE.Vector3() }, // the campfire, in candela, as it flickers
  uYHouse: { value: new THREE.Vector3() }, // the porch bulb's colour
  uShut: TOUCH.uShut, // the front door (touch.js)
  uOutside: TOUCH.uOutside, // how much of what the porch bulb and the lit room gave is still there
  ...NEON_U,
  tShine: { value: null }, uShineAt: { value: new THREE.Vector4(0, 0, 0, 0) }, // the place photographed all round, and from where (w: whether it is there yet)
};

const GLOW = "9.0"; // (the porch's string of neon, xmas.js, in this light's measure)
const GLSL = /* glsl */ `
${NEON_PORCH}
uniform highp sampler3D tYard; uniform vec3 uYSky, uYFire, uYHouse; uniform float uShut; uniform vec2 uOutside; uniform samplerCube tShine; uniform vec4 uShineAt;
${HILL_GLSL.replaceAll("fvHill", "fvYHill")}
// one of the four volumes, which lie one above the other in a single texture
vec4 fvProbe(vec3 q, float which) { return textureLod(tYard, vec3(q.xy, (which * 8.0 + q.z + 0.5) / 32.0), 0.0); }
// (and of the sky's dull shine: Squall's sheen, which finds what a
// rough or wet face gives back at the eye from the same probe)
vec3 fvYard(vec3 p, vec3 n, float T, vec3 eye, float rough, vec3 f0, out vec3 shine) {
  // the floors stand 0.16 to 7.2 m over the ground, closer together the lower
  float h = max(0.0, p.y - (p.z > 25.3 ? 0.0 : fvYHill(p.xz)));
  // (a solid thing is asked for the light a little way off its face, further off
  // where the floors lie further apart: right at a roof the next one down is the loft)
  float off = T > 0.0 ? 0.16 : 0.16 + 0.5 * clamp(h - 1.9, 0.0, 3.2);
  vec3 a = p + n * off; h = max(0.0, h + (T > 0.0 ? 0.0 : n.y * off));
  vec3 uv = vec3((a.x + 40.0) / 80.0, (a.z + 32.0) / 60.0, clamp(1.93 * log2(1.0 + 2.2 * h) - 0.86, 0.0, 7.0));
  vec4 v = fvProbe(uv, 0.0), d = fvProbe(uv, 1.0) - 0.5, s = (fvProbe(uv, 2.0) - 0.5) / 0.928, f = fvProbe(uv, 3.0);
  vec3 E = mix(v.rgb * v.rgb / 0.871, vec3(1.0), smoothstep(6.5, 15.0, h));
  // the first three bands of the light round here, for a face turned to n; a
  // thin leaf lets a share T of it through from behind
  vec3 m = d.rgb / 0.516, q = vec3(s.x, -s.x - s.y, s.y), r = vec3(s.z, s.w, d.a / 0.928);
  float l1 = 2.0 * dot(m, n), l2 = dot(q, n * n) + 2.0 * dot(r, n * n.yzx);
  float even = 1.0 / max(0.36, 1.0 + 2.0 * m.y + 1.875 * q.y), face = clamp((1.0 + l1 * (1.0 - 2.0 * T) + 1.875 * l2) * even, 0.032, 1.72);
  vec3 nf = T > 0.0 && dot(eye, n) < 0.0 ? -n : n, back = reflect(-eye, nf); float along = dot(eye, nf), nov = clamp(along, 0.0, 1.0), slant = 1.0 - nov, a2 = rough * rough;
  float open = clamp((1.0 + 2.0 * dot(m, back) + 1.875 * (dot(q, back * back) + 2.0 * dot(r, back * back.yzx))) * even, 0.035, 1.37);
  float pale = max(0.0, dot(back, vec3(-0.319, 0.328, 0.89))); pale *= pale; // (the sky is brighter round the moon)
  shine = uYSky * 0.318 * E * open * mix(0.16, 1.0, smoothstep(-0.05 - 0.45 * rough, 0.14 + 0.32 * rough, back.y)) * (1.0 + 2.2 * pale * pale);
  // what is wet or polished shows the place itself: photographed all round from
  // close by (photographYard), found where the line off the face meets a ring
  // of trees and house ten metres off (the way Tokyo's and Afterlight's do it)
  if (uShineAt.w > 0.5 && T < 0.01 && rough < 0.6) {
    vec3 o = p - uShineAt.xyz; float b = dot(o, back), s2 = b * b - dot(o, o) + 100.0; vec3 to = s2 > 0.0 && dot(o, o) < 100.0 ? o + back * (sqrt(s2) - b) : back;
    vec3 seen = min(textureLod(tShine, to, rough * ${SHARP}).rgb, vec3(6.0));
    shine = mix(seen * clamp(1.6 * open * E.g, 0.12, 1.0), shine, smoothstep(0.3, 0.6, rough));
  }
  shine *= 1.0
    * (f0 + max(vec3(0.98 - 0.735 * rough) - f0, vec3(0.0)) * slant * slant * slant * slant * slant) * clamp((nov + 0.031) / (0.031 + nov * (1.0 - a2) + a2), 0.0, 1.0) * smoothstep(0.0, 0.122, along);
  vec3 sum = uYSky * E * face;
  // the campfire past the reach of its own lamp, which only shines down on the
  // ground close by; and what the ground round it throws back
  vec3 L = vec3(4.0, 0.42, 20.0) - p; float r2 = max(dot(L, L), 0.2), rl = sqrt(r2); L /= rl;
  float cone = smoothstep(0.0707, 0.9888, (0.55 - p.y) / rl), nl = dot(n, L), take = mix(max(nl, 0.0), 0.62 * max(nl, 0.0) + 0.38 * max(-nl, 0.0), step(0.01, T));
  sum += uYFire * ((1.0 - cone) * f.r * take / r2 + f.g * f.g * f.g * 0.25 * max(0.0, 1.0 + 0.9 * dot(normalize(L + vec3(0.0, -0.7, 0.0)), n)));
  // and right by the fire, what the lit ground close round it throws at the
  // sides of things that face away from the flames (too near for the probes)
  sum += uYFire * vec3(1.0, 0.82, 0.6) * 0.045 * smoothstep(3.4, 0.6, rl) * exp(-1.6 * h) * (1.0 - 0.45 * n.y) * clamp(0.75 - 0.6 * dot(n, L), 0.0, 1.0);
  // the house: its lit windows, the open door, the bulb on the porch
  vec3 W = normalize(vec3(clamp(p.x, -2.6, 2.6) * 0.8, 1.35, p.z < -9.0 ? -9.0 : p.z < -2.6 ? clamp(p.z, -5.0, -3.4) : -1.9) - p);
  // (what comes out of the doorway in its fan, gone when the door is shut)
  float fan = p.z > -2.3 ? 0.72 * (1.0 - smoothstep(0.55, 1.35, abs(p.x) / (1.0 + 0.5 * max(p.z + 2.2, 0.0)))) * (1.0 - smoothstep(6.0, 16.0, p.z)) : 0.0;
  float bulb = 0.62 * smoothstep(-2.9, -2.1, p.z) * smoothstep(7.0, 2.5, abs(p.x)) * (1.0 - smoothstep(4.0, 14.0, p.z)); // (the porch's own share of it)
  sum += uYHouse * mix(uOutside.y, uOutside.x, bulb) * f.b * f.b * f.b * 16.0 * 0.18 * (1.0 - uShut * fan) * max(0.05, 1.0 + 1.35 * dot(W, n) * (1.0 - T));
  if (p.z > -2.4 && p.z < 5.0) sum += fvNeon(p, n) * ${GLOW};
  return sum;
}
`;

// how much of the sky a place sees, alone (for the snow)
const SKY_GLSL = /* glsl */ `
float fvSky_(vec3 p, vec3 n) {
  vec3 a = p + n * 0.2 + vec3(0.0, 0.12, 0.0); float h = max(0.0, a.y - (p.z > 25.3 ? 0.0 : fvYHill(p.xz)));
  float g = fvProbe(vec3((a.x + 40.0) / 80.0, (a.z + 32.0) / 60.0, clamp(1.93 * log2(1.0 + 2.2 * h) - 0.86, 0.0, 7.0)), 0.0).g;
  return mix(g * g / 0.871, 1.0, smoothstep(6.5, 15.0, h));
}`;

/** Fetch what was traced. */
export async function loadYard() {
  if (off) return;
  const near = loadNearOut();
  const r = await fetch(new URL(`./light/yard${FINE ? "" : "1"}.bin`, import.meta.url)), b = r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  if (b?.length !== N[0] * N[1] * 128) return console.warn("yard light", r.status, b?.length);
  const t = new THREE.Data3DTexture(b, N[0], N[1], 32);
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 4; t.needsUpdate = true;
  YARD.tYard.value = t; await near;
}

const OWN = /irradiance \*= fvSky( \* fvSky \* fvSky)?;/; // (what shadows.js gives the ground and the painted things)
const SHINE = (Number(new URLSearchParams(location.search).get("shine") ?? 1)).toFixed(2); // (lookdev: ?shine=0)
const swap = (src, a, b) => { if (!src.includes(a)) throw new Error("yardlight: no " + a); return src.replace(a, () => b); };
/** Light a material by it. Leaves are lit at their corners, solid things at
 *  every point, by their relief. */
function lit(m, leaf, shut, snow) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = function (sh, r) {
    before?.call(this, sh, r);
    Object.assign(sh.uniforms, YARD, shut ? NEAR_OUT : {}, { uSnow: SNOW.uSnow });
    if (leaf) {
      sh.vertexShader = swap(sh.vertexShader, "#include <common>", `#include <common>\n${GLSL}\nvarying vec3 vYard, vYardS;${snow ? `\nvarying float vSnO;\n${SKY_GLSL}\n${SNOW_GLSL}` : ""}`);
      const at = sh.vertexShader.lastIndexOf("}");
      sh.vertexShader = `${sh.vertexShader.slice(0, at)}
  vec3 fvW = (mvPosition.xyz - viewMatrix[3].xyz) * mat3(viewMatrix), fvE = normalize(cameraPosition - fvW), fvN_ = normalize(vNormal * mat3(viewMatrix));
  vYard = fvYard(fvW, fvN_, 0.318, fvE, 0.62, vec3(0.03), vYardS);${snow ? "\n  vSnO = snOpen(fvW, fvSky_(fvW, vec3(0.0, 1.0, 0.0)));" : ""}
}`;
    }
    let f = swap(sh.fragmentShader, "#include <common>", `#include <common>\n${leaf ? "varying vec3 vYard, vYardS;" : GLSL + (shut ? NEAR_OUT_GLSL : "")}${snow ? `\n${leaf ? "varying float vSnO;" : SKY_GLSL}\n${SNOW_GLSL}` : ""}`);
    if (snow) f = swap(f, "#include <lights_physical_fragment>", snowOn({ ...snow, leaf, field: snow.field || f.includes("float fv_trod") }) + "#include <lights_physical_fragment>");
    const mine = leaf ? `irradiance = vYard; reflectedLight.directSpecular = min(reflectedLight.directSpecular, vec3(0.25) * diffuseColor.rgb + 0.015); reflectedLight.indirectSpecular += vYardS * ${SHINE};` : `{ vec3 fvS; irradiance = fvYard(((vec4(geometryPosition, 1.0) - viewMatrix[3]) * viewMatrix).xyz, normalize((vec4(geometryNormal, 0.0) * viewMatrix).xyz), 0.0, normalize((vec4(geometryViewDir, 0.0) * viewMatrix).xyz), material.roughness, material.specularColorBlended, fvS); ${shut ? "{ float fvO = fvShutO(((vec4(geometryPosition, 1.0) - viewMatrix[3]) * viewMatrix).xyz, normalize((vec4(nonPerturbedNormal, 0.0) * viewMatrix).xyz)); irradiance *= mix(0.12, 1.0, fvO); fvS *= mix(0.05, 1.0, fvO); }" : ""} reflectedLight.indirectSpecular += fvS * ${SHINE}; }`;
    f = OWN.test(f) ? f.replace(OWN, () => mine) : swap(f, "#include <lights_fragment_begin>", `#include <lights_fragment_begin>\n#if defined( RE_IndirectDiffuse )\n${mine}\n#endif`);
    sh.fragmentShader = swap(f, "#include <opaque_fragment>", "outgoingLight = outgoingLight.r + outgoingLight.g + outgoingLight.b < 1e6 ? max(outgoingLight, vec3(0.0)) : vec3(0.0);\n#include <opaque_fragment>"); // (a point that is no number would spread through the mirror images)
  };
  m.customProgramCacheKey = () => key + "|yard" + (leaf ? 1 : 0) + (shut ? "n" : "") + (snow ? "s" + JSON.stringify(snow) : "") + SHINE;
  m.needsUpdate = true;
}

/** The finished place photographed all round from a few spots, a side at a
 *  time as the visitor nears it, for what is wet or polished. Returns what to
 *  call each frame: true when it drew one. */
const SPOTS = [[0.4, 1.2, 4.6], [2.0, 1.2, 16.2], [6.2, 1.2, 2.6]];
export function photographYard(renderer, scene) {
  if (!YARD.tYard.value || new URLSearchParams(location.search).get("cube") === "0") return () => false;
  const spots = SPOTS.slice(0, FINE ? 3 : 2).map((at) => ({ at, side: 0, rt: null })), rig = new THREE.CubeCamera(0.1, 220, new THREE.WebGLCubeRenderTarget(1));
  if (rig.coordinateSystem !== renderer.coordinateSystem) { rig.coordinateSystem = renderer.coordinateSystem; rig.updateCoordinateSystem(); }
  let taken = null, last = null;
  return (camera, sky = 0) => {
    // (another sky, once it has settled: all of it again, a side a frame)
    if (taken === null || (Math.abs(sky - taken) > 0.12 && Math.abs(sky - last) < 1e-3)) { taken = sky; for (const s of spots) s.side = 0; }
    last = sky;
    const p = camera.position, near = spots.reduce((a, b) => (Math.hypot(b.at[0] - p.x, b.at[2] - p.z) + (YARD.tShine.value === b.rt?.texture ? -1.5 : 0) < Math.hypot(a.at[0] - p.x, a.at[2] - p.z) + (YARD.tShine.value === a.rt?.texture ? -1.5 : 0) ? b : a));
    if (near.side === 6) { if (YARD.tShine.value !== near.rt.texture) { YARD.tShine.value = near.rt.texture; YARD.uShineAt.value.set(...near.at, 1); } return false; }
    near.rt ??= new THREE.WebGLCubeRenderTarget(SIDE, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const was = [renderer.getRenderTarget(), renderer.autoClear, renderer.toneMapping, YARD.uShineAt.value.w, YARD.tShine.value], tex = near.rt.texture;
    YARD.uShineAt.value.w = 0; if (YARD.tShine.value === tex) YARD.tShine.value = null;
    rig.position.set(...near.at); rig.updateMatrixWorld(true);
    tex.generateMipmaps = near.side === 5; renderer.autoClear = true; renderer.toneMapping = THREE.NoToneMapping;
    const off = scene.children.filter((o) => o.userData.moves && o.visible); for (const o of off) o.visible = false; // (a train going by would stay in the picture)
    renderer.setRenderTarget(near.rt, near.side); renderer.render(scene, rig.children[near.side]); near.side++;
    for (const o of off) o.visible = true;
    renderer.setRenderTarget(was[0]); renderer.autoClear = was[1]; renderer.toneMapping = was[2]; YARD.uShineAt.value.w = was[3]; YARD.tShine.value = was[4];
    return true;
  };
}

const STANDS = /^(walls|roof|yard|fireside|scan|porch|planks)/; // (what stands close to something else, and is asked how close: near.js)
const BARE = /^(insect|winter|scan car|car |wires|fireside guitar|glass|prints|bulb|flame)/; // (what no snow lies on: snow.js)
/** Everything that stands in the scene now and is not lit so yet. */
export function lightYard(scene) {
  if (!YARD.tYard.value) return;
  scene.traverse((o) => {
    if (!o.isMesh || /^(far|back|range)/.test(o.name)) return;
    for (const m of [].concat(o.material)) {
      if (!m?.isMeshStandardMaterial || m.userData.yard) continue;
      m.userData.yard = true;
      if (m.envMapIntensity < 0.2) m.envMap = null; // (hardly there; and the fewer pictures in a shader the better)
      const leaf = m.side === THREE.DoubleSide && (m.alphaTest > 0 || o.name === "meadow"); lit(m, leaf, !leaf && STANDS.test(o.name || o.parent?.name || ""), BARE.test(o.name || o.parent?.name || "") ? null : { moves: !!o.userData.moves, field: o.name === "meadow" });
    }
  });
}
