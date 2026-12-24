// The roof, its dormer, the porch and the chimney of the log house (built and
// worn in bake/blend/roof.py): timber, stone, and split shakes with their metal, a sheet each, and the
// light behind the dormer's curtain. One draw per material.
import * as THREE from "three";
import { built, wear } from "./built.js";
import { TOUCH, LIGHTS } from "./touch.js";

/** Put it on the house. Resolves when it stands. */
export async function buildRoof(scene) {
  // felt under the shakes: what is lit in the room shows through no seam
  { const g = new THREE.BufferGeometry(), q = [], X = 4.3; for (const [z0, y0, z1, y1] of [[-9.3, 3.40, -5.8, 6.32], [-2.3, 3.40, -5.8, 6.32]]) q.push(-X, y0, z0, X, y0, z0, X, y1, z1, -X, y0, z0, X, y1, z1, -X, y1, z1);
    g.setAttribute("position", new THREE.Float32BufferAttribute(q, 3)); const o = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x050505, side: THREE.DoubleSide })); o.name = "roof felt"; scene.add(o); }
  // (the split shakes lie on the metal's sheet: only its trims, and the old tin at the foot of it, answer as metal)
  const tones = (m) => { m.vertexColors = true; }, sheet = (m) => {
    tones(m); const was = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.fragmentShader = s.fragmentShader.replace("#include <metalnessmap_fragment>", "float metalnessFactor = metalness * max(step(0.738, vMapUv.x), step(vMapUv.y, 0.166) * step(vMapUv.x, 0.34));"); };
    m.customProgramCacheKey = () => "roof-shakes";
  }, [R, timber, steel, stone] = await Promise.all([built("roof"), wear("roof-timber", { patch: tones }), wear("roof-steel", { patch: sheet, metal: 0.25, env: 0.1 }), wear("roof-stone", { patch: tones })]);
  for (const m of [steel, stone]) m.color.setScalar(1.6); timber.color.setRGB(1.74, 1.6, 1.42); // (the tones are kept in bytes, 160 for one)
  const glow = new THREE.MeshBasicMaterial({ vertexColors: true, color: new THREE.Color(1.7, 1.2, 0.85) });
  for (const [k, m] of Object.entries({ timber, steel, stone, glow })) {
    const o = new THREE.Mesh(R[k].geo, m);
    o.name = "roof " + k; o.castShadow = o.receiveShadow = k !== "glow"; o.matrixAutoUpdate = false;
    scene.add(o);
    // (the light up there can be put out: touch.js. A curtain with none behind it is a grey thing by the moon)
    if (k === "glow") { o.geometry.computeBoundingBox(); const c = o.geometry.boundingBox.getCenter(new THREE.Vector3()); LIGHTS[7].at = [c.x, c.y, c.z]; o.onBeforeRender = () => { const v = TOUCH.uAttic.value; m.color.setRGB(0.012 + 1.688 * v, 0.016 + 1.184 * v, 0.024 + 0.826 * v); }; }
  }
}
