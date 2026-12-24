// What stands about the house outside, built in Blender (bake/blend/yard.py)
// out of one sheet of scanned wood, bark, paint and rust: the pole fence with
// the crossing sign, and the barrel, the woodpile and the chopping block.
// Two draws, one material; the candle on the barrel shines on what is near it.
import * as THREE from "three";
import { built, wear } from "./built.js";
import { glow, GLOW_AT } from "./yard.js";

export async function buildThings(scene) {
  const [f, m] = await Promise.all([built("yard"), wear("yard", { gain: 1.6, patch: (m) => { m.vertexColors = true; glow(m, GLOW_AT); } })]);
  for (const [name, { geo }] of Object.entries(f)) {
    const o = new THREE.Mesh(geo, m);
    o.name = "yard " + name.replace(/\W?\d+$/, ""); o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false;
    scene.add(o);
  }
}
