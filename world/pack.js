// The scanned things that are not plants, in one file (Poly Haven, CC0; packed
// by bake/room.mjs): each a few parts by finish, standing on its own middle.
import * as THREE from "three";
import { FINE, photo, slopes } from "./tex.js";

let file;
/** The pack: what it holds, and one part's shape in metres. */
export const pack = () => (file ??= (async () => {
  const raw = await (await fetch(new URL(`./models/room${FINE ? "" : "1"}.bin`, import.meta.url))).arrayBuffer(), hl = new Uint32Array(raw, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, hl))), base = 4 + hl;
  const shape = (h, q) => {
    const n = q.n, P = new Int16Array(raw, base + q.p, n * 4), Q = new Int8Array(raw, base + q.q, n * 4), U = q.w ? new Float32Array(raw, base + q.u, n * 2) : new Uint16Array(raw, base + q.u, n * 2), k = h.s / 32767, u = q.w ? 1 : 1 / 65535, p = new Float32Array(n * 3), nn = new Float32Array(n * 3), uv = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < 3; j++) { p[i * 3 + j] = P[i * 4 + j] * k; nn[i * 3 + j] = Q[i * 4 + j] / 127; }
      uv[i * 2] = U[i * 2] * u; uv[i * 2 + 1] = U[i * 2 + 1] * u;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(p, 3)); geo.setAttribute("normal", new THREE.BufferAttribute(nn, 3)); geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    geo.setIndex(new THREE.BufferAttribute(new Uint16Array(raw, base + q.i, q.c), 1));
    return geo;
  };
  return { head, shape };
})());

const METAL = new Set(["sofa_03", "wooden_stool_01", "mantel_clock_01", "wooden_lantern_01", "vintage_suitcase_01", "vintage_suitcase_02", "wooden_axe", "throw_pillows_01", "book_encyclopedia_set_01_paper", "vintage_oil_lamp", "wooden_bucket_01", "vintage_binocular", "wine_barrel_01", "wooden_crate_01", "brass_pot_01", "wooden_broom", "watering_can_metal_01", "tea_set_01", "covered_car", "rusted_spade_01", "metal_jerrycan_green", "food_apple_01", "brass_pan_01", "modular_electricity_poles_pieces"]), SOFT = /fringe|bristles/, FLAT = new Set(["wooden_broom_bristles"]); // (with bare metal on them; with holes; without a relief)
const flat = new THREE.DataTexture(new Uint8Array([128, 128, 128, 128]), 1, 1); flat.needsUpdate = true;
/** Its photographs: colour (with roughness, or for a fringe its cut-out), relief, and where it is bare metal. */
export async function finish(m) {
  const f = "room/" + m + (FINE ? "" : "1"), o = { wrap: true, anisotropy: 4 };
  const [c, n, k] = await Promise.all([photo(f, o), FLAT.has(m) ? flat : photo(f + "-n", o), METAL.has(m) ? photo(f + "-m", o) : null]);
  return { c, n, k, soft: SOFT.test(m) };
}
/** The same as a material for out of doors. patch: what else is done to it first. */
export async function coat(name, patch) {
  const { c, n, k, soft } = await finish(name), m = new THREE.MeshStandardMaterial({ map: c, normalMap: n, normalScale: new THREE.Vector2(1, -1), metalnessMap: k, metalness: k ? 1 : 0, roughness: soft ? 0.9 : 1, side: soft ? THREE.DoubleSide : THREE.FrontSide, alphaTest: soft ? 0.4 : 0 });
  m.name = name; m.envMapIntensity = 0.025;
  patch?.(m);
  slopes(m);
  if (!soft) {
    const before = m.onBeforeCompile, key = m.customProgramCacheKey();
    m.onBeforeCompile = (s, r) => {
      before(s, r);
      s.fragmentShader = s.fragmentShader.replace("#include <roughnessmap_fragment>", "float roughnessFactor = clamp(roughness * texture2D(map, vMapUv).a, 0.08, 1.0);")
        .replace("#include <metalnessmap_fragment>", "float metalnessFactor = metalness;\n#ifdef USE_METALNESSMAP\n\tmetalnessFactor *= texture2D(metalnessMap, vMetalnessMapUv).r;\n#endif");
    };
    m.customProgramCacheKey = () => key + "-coat";
  }
  return m;
}
