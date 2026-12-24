// Cylar Taylor's cabin (kidgonemad/cylartaylor): what was built in Blender
// (bake/blend/*.py) brought into the place. A file (models/<file>.glb) holds
// shapes by name; each wears one baked sheet (textures/built/<sheet>.ktx2:
// colour, roughness in the fourth channel; -n its relief), named by its
// material. Close up a scan (surface.js) can lie over it as a fine grain.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { FINE, photo, slopes } from "./tex.js";
import { grained, grains, grainy } from "./grain.js";

const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), files = {};
/** models/<file>.glb -> { name: { geo, sheet } }, in metres and in the place it was built at. */
export const built = (file, tag = FINE ? "" : "1") => (files[file] ??= L.loadAsync(new URL(`./models/${file}${tag}.glb`, import.meta.url).href).then(async ({ scene }) => {
  const out = {}, wait = [];
  scene.updateMatrixWorld(true);
  scene.traverse((o) => {
    if (!o.isMesh) return;
    // (packed as whole numbers with a scale on the node: plain metres again, so things can be merged and moved)
    const g = o.geometry, p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv, v = new THREE.Vector3(), N = new THREE.Matrix3().getNormalMatrix(o.matrixWorld), P = new Float32Array(p.count * 3), Q = new Float32Array(p.count * 3), U = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).toArray(P, i * 3); v.fromBufferAttribute(n, i).applyMatrix3(N).normalize().toArray(Q, i * 3);
      if (u) { U[i * 2] = u.getX(i); U[i * 2 + 1] = u.getY(i); }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(P, 3)); geo.setAttribute("normal", new THREE.BufferAttribute(Q, 3)); geo.setAttribute("uv", new THREE.BufferAttribute(U, 2)); geo.setIndex(g.index);
    if (g.attributes.color) { const c = g.attributes.color, w = file === "room" || file === "player" ? 4 : 3, q = new Uint8Array(p.count * w); for (let i = 0; i < p.count; i++) for (let j = 0; j < w; j++) q[i * w + j] = Math.min(255, c.getComponent(i, j) * 255 + 0.5); geo.setAttribute("color", new THREE.BufferAttribute(q, w, true)); } // (tones of its own at its corners; the room's shell also how dull, the record player how it glows and whether it is metal)
    let k = o.name || o.parent?.name; while (out[k]) k += "_"; // (a shape with two sheets comes as two)
    out[k] = { geo, sheet: o.material.name }; wait.push(grained(geo, o.material.name));
  });
  await Promise.all(wait);
  return out;
}));

/** The material that wears a baked sheet. metal: 0..1 for all of it, patch(m): what else is done to it first (surface.js, onBeforeCompile). */
export async function wear(sheet, { metal = 0, env = 0.03, gain = 1, patch } = {}) {
  const o = { wrap: false, anisotropy: FINE ? 8 : 4 }, tag = FINE ? "" : "1", [c, n] = await Promise.all([photo("built/" + sheet + tag, o), photo("built/" + sheet + "-n" + tag, o)]);
  const m = new THREE.MeshStandardMaterial({ map: c, normalMap: n, normalScale: new THREE.Vector2(1, -1), metalness: metal, roughness: 1, color: new THREE.Color(gain, gain, gain) });
  m.name = sheet; m.envMapIntensity = env;
  patch?.(m);
  slopes(m);
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => {
    before(s, r);
    s.fragmentShader = s.fragmentShader.replace("#include <roughnessmap_fragment>", "float roughnessFactor = clamp(roughness * texture2D(map, vMapUv).a, 0.08, 1.0);");
  };
  m.customProgramCacheKey = () => key + "-built";
  return grains(sheet) ? grainy(m) : m;
}
