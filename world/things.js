// What stands about the house outside and at the railway crossing, built in
// Blender: the woodpile under its lean-to (bake/blend/yard.py); the chopping
// block with the axe in it, the barrel, the saw, the nest box, the spade, the
// fuel can, the pail and the tyre (bake/blend/yardnear.py), the candle on the barrel
// shining on what is near it; and the crossbuck, the milepost, the pole fence,
// the boards between the rails, the telegraph poles and the signals' iron
// (bake/blend/crossing.py) on three painted ones. One draw for each shape.
import * as THREE from "three";
import { built, wear } from "./built.js";
import { glow, GLOW_AT } from "./yard.js";
import { SIGNALS } from "./signal.js";
import { solidLocal } from "./kit.js";

export async function buildThings(scene) {
  const toned = (m) => { m.vertexColors = true; }, lit = (m) => glow(m, GLOW_AT), coats = {}, coat = (s) => (coats[s] ??= wear(s, s === "yardnear" ? { patch: lit } : { gain: 1.6, patch: s === "yard" ? (m) => { toned(m); lit(m); } : toned }));
  const [yard, near, crossing] = await Promise.all([built("yard"), built("yardnear"), built("crossing")]);
  await Promise.all([["yard", yard], ["yard", near], ["crossing", crossing]].flatMap(([from, f]) => Object.entries(f).map(async ([name, { geo, sheet }]) => {
    name = name.replace(/\W?\d+$/, "");
    const o = new THREE.Mesh(geo, await coat(sheet));
    o.name = from + " " + name; o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false;
    if (/^(wire|telegraph)/.test(name)) o.userData.passable = true;
    scene.add(o);
  })));
}
/** What stops a walker there besides the fence and the sign: the milepost, the signals and the boxes beside them. */
export const crossingSolids = () => [...SIGNALS.flatMap(({ x, z, to }) => [solidLocal(x, z, 0, -0.32, 0.32, -0.32, 0.32), solidLocal(x - 0.1 * to, z + 1.25 * to, 0, -0.36, 0.36, -0.48, 0.48)]), solidLocal(4.55, 8.52, 0.5, -0.09, 0.09, -0.09, 0.09)];
