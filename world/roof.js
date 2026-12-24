// The roof, its dormer, the porch and the chimney of the log house (built and
// worn in bake/blend/roof.py): timber, steel and stone, a sheet each, and the
// light behind the dormer's curtain. One draw per material.
import * as THREE from "three";
import { built, wear } from "./built.js";

/** Put it on the house. Resolves when it stands. */
export async function buildRoof(scene) {
  const tones = (m) => { m.vertexColors = true; }, [R, timber, steel, stone] = await Promise.all([built("roof"), wear("roof-timber", { patch: tones }), wear("roof-steel", { patch: tones, metal: 0.25, env: 0.1 }), wear("roof-stone", { patch: tones })]);
  for (const m of [steel, stone]) m.color.setScalar(1.6); timber.color.setRGB(1.74, 1.6, 1.42); // (the tones are kept in bytes, 160 for one)
  const glow = new THREE.MeshBasicMaterial({ vertexColors: true, color: new THREE.Color(1.7, 1.2, 0.85) });
  for (const [k, m] of Object.entries({ timber, steel, stone, glow })) {
    const o = new THREE.Mesh(R[k].geo, m);
    o.name = "roof " + k; o.castShadow = o.receiveShadow = k !== "glow"; o.matrixAutoUpdate = false;
    scene.add(o);
  }
}
