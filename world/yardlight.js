// One light over the whole yard. How much of the sky each place sees and from
// which side, the moonlight thrown back by everything that stands there, how
// much of the campfire it sees, and what falls out of the house: traced
// beforehand against the yard as it is (bake/yard.py) and looked up here for
// every leaf, blade, log and stone alike. That one answer for all of them is
// what sets them in the same place.
// The way a probe is kept and read (probeUV, localSky, facing) is Squall's own
// code (squall-hillside, by nicdunz), used with permission.
import * as THREE from "three";
import { HILL_GLSL } from "./hill.js";
import { FINE } from "./tex.js";

const off = new URLSearchParams(location.search).get("yard") === "0"; // (lookdev: ?yard=0, without it)
const N = FINE ? [256, 192] : [128, 96];
export const YARD = {
  tYard: { value: null },
  uYSky: { value: new THREE.Vector3() }, // the open sky's light on level ground
  uYFire: { value: new THREE.Vector3() }, // the campfire, in candela, as it flickers
  uYHouse: { value: new THREE.Vector3() }, // the porch bulb's colour
};

const GLSL = /* glsl */ `
uniform highp sampler3D tYard; uniform vec3 uYSky, uYFire, uYHouse;
${HILL_GLSL.replaceAll("fvHill", "fvYHill")}
// one of the four volumes, which lie one above the other in a single texture
vec4 fvProbe(vec3 q, float which) { return textureLod(tYard, vec3(q.xy, (which * 8.0 + q.z + 0.5) / 32.0), 0.0); }
vec3 fvYard(vec3 p, vec3 n, float T) {
  // the floors stand 0.16 to 7.2 m over the ground, closer together the lower
  float h = max(0.0, p.y - (p.z > 25.3 ? 0.0 : fvYHill(p.xz)));
  vec3 a = p + n * 0.16, uv = vec3((a.x + 40.0) / 80.0, (a.z + 32.0) / 60.0, clamp(1.93 * log2(1.0 + 2.2 * h) - 0.86, 0.0, 7.0));
  vec4 v = fvProbe(uv, 0.0), d = fvProbe(uv, 1.0) - 0.5, s = (fvProbe(uv, 2.0) - 0.5) / 0.928, f = fvProbe(uv, 3.0);
  vec3 E = mix(v.rgb * v.rgb / 0.871, vec3(1.0), smoothstep(6.5, 15.0, h));
  // the first three bands of the light round here, for a face turned to n; a
  // thin leaf lets a share T of it through from behind
  vec3 m = d.rgb / 0.516, q = vec3(s.x, -s.x - s.y, s.y), r = vec3(s.z, s.w, d.a / 0.928);
  float l1 = 2.0 * dot(m, n), l2 = dot(q, n * n) + 2.0 * dot(r, n * n.yzx);
  float face = clamp((1.0 + l1 * (1.0 - 2.0 * T) + 1.875 * l2) / max(0.36, 1.0 + 2.0 * m.y + 1.875 * q.y), 0.032, 1.72);
  vec3 sum = uYSky * E * face;
  // the campfire past the reach of its own lamp, which only shines down on the
  // ground close by; and what the ground round it throws back
  vec3 L = vec3(4.0, 0.42, 20.0) - p; float r2 = max(dot(L, L), 0.2), rl = sqrt(r2); L /= rl;
  float cone = smoothstep(0.0707, 0.9888, (0.55 - p.y) / rl), nl = dot(n, L), take = mix(max(nl, 0.0), 0.62 * max(nl, 0.0) + 0.38 * max(-nl, 0.0), step(0.01, T));
  sum += uYFire * ((1.0 - cone) * f.r * take / r2 + f.g * f.g * f.g * 0.25 * max(0.0, 1.0 + 0.9 * dot(normalize(L + vec3(0.0, -0.7, 0.0)), n)));
  // the house: its lit windows, the open door, the bulb on the porch
  vec3 W = normalize(vec3(clamp(p.x, -2.6, 2.6) * 0.8, 1.35, p.z < -9.0 ? -9.0 : p.z < -2.6 ? clamp(p.z, -5.0, -3.4) : -1.9) - p);
  sum += uYHouse * f.b * f.b * f.b * 16.0 * 0.18 * max(0.05, 1.0 + 1.35 * dot(W, n) * (1.0 - T));
  return sum;
}
`;

/** Fetch what was traced. */
export async function loadYard() {
  if (off) return;
  const r = await fetch(new URL(`./light/yard${FINE ? "" : "1"}.bin`, import.meta.url)), b = r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  if (b?.length !== N[0] * N[1] * 128) return console.warn("yard light", r.status, b?.length);
  const t = new THREE.Data3DTexture(b, N[0], N[1], 32);
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 4; t.needsUpdate = true;
  YARD.tYard.value = t;
}

const OWN = /irradiance \*= fvSky( \* fvSky \* fvSky)?;/; // (what shadows.js gives the ground and the painted things)
const swap = (src, a, b) => { if (!src.includes(a)) throw new Error("yardlight: no " + a); return src.replace(a, () => b); };
/** Light a material by it. Leaves are lit at their corners, solid things at
 *  every point, by their relief. */
function lit(m, leaf) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = function (sh, r) {
    before?.call(this, sh, r);
    Object.assign(sh.uniforms, YARD);
    if (leaf) {
      sh.vertexShader = swap(sh.vertexShader, "#include <common>", `#include <common>\n${GLSL}\nvarying vec3 vYard;`);
      const at = sh.vertexShader.lastIndexOf("}");
      sh.vertexShader = `${sh.vertexShader.slice(0, at)}
  vYard = fvYard((mvPosition.xyz - viewMatrix[3].xyz) * mat3(viewMatrix), normalize(vNormal * mat3(viewMatrix)), 0.318);
}`;
    }
    let f = swap(sh.fragmentShader, "#include <common>", `#include <common>\n${leaf ? "varying vec3 vYard;" : GLSL}`);
    const mine = leaf ? "irradiance = vYard;" : "irradiance = fvYard(((vec4(geometryPosition, 1.0) - viewMatrix[3]) * viewMatrix).xyz, normalize((vec4(geometryNormal, 0.0) * viewMatrix).xyz), 0.0);";
    f = OWN.test(f) ? f.replace(OWN, () => mine) : swap(f, "#include <lights_fragment_begin>", `#include <lights_fragment_begin>\n#if defined( RE_IndirectDiffuse )\n${mine}\n#endif`);
    sh.fragmentShader = f;
  };
  m.customProgramCacheKey = () => key + "|yard" + (leaf ? 1 : 0);
  m.needsUpdate = true;
}

/** Everything that stands in the scene now and is not lit so yet. */
export function lightYard(scene) {
  if (!YARD.tYard.value) return;
  scene.traverse((o) => {
    if (!o.isMesh || /^(far|back|range)/.test(o.name)) return;
    for (const m of [].concat(o.material)) {
      if (!m?.isMeshStandardMaterial || m.userData.yard) continue;
      m.userData.yard = true;
      lit(m, m.side === THREE.DoubleSide && (m.alphaTest > 0 || o.name === "meadow"));
    }
  });
}
