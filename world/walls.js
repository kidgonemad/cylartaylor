// The house's outside walls, built in Blender (bake/blend/walls.py): peeled
// logs in saddle notches, mortar, gables, a footing of field stone, casings
// and shutters. Three draws: the logs, all the rest, and the loose shutter,
// which scene.js swings on its hinges.
import * as THREE from "three";
import { built, wear } from "./built.js";

export async function buildWalls(scene) {
  const f = await built("walls"), own = {}, out = {};
  // (a strip of the sheet runs on for as long as a log does; each corner has its own shade, laid down at 1 / 1.6)
  const patch = (m) => { m.vertexColors = true; for (const t of [m.map, m.normalMap]) t.wrapS = THREE.RepeatWrapping; };
  for (const [name, { geo, sheet }] of Object.entries(f)) {
    const u = geo.attributes.uv;
    for (let i = 0; i < u.count; i++) u.setX(i, u.getX(i) * 4);
    // (the side windows' lining stops where the room's own begins: a hair apart, one showed through the other)
    if (name === "bits") { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); if (Math.abs(x) < 4.2 && Math.abs(x) > 4 && y > 0.8 && y < 2.3 && z < -2.7 && z > -9) p.setX(i, Math.sign(x) * 4.215); } }
    const o = out[name] = new THREE.Mesh(geo, await (own[sheet] ??= wear(sheet, { gain: 1.6, patch })));
    o.name = "walls " + name; o.castShadow = o.receiveShadow = true;
    scene.add(o);
  }
  return out;
}
