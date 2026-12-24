// What stands on the porch within arm's reach (built and worn in
// bake/blend/porch.py): the rocking chair with a blanket over its back, the
// only one in the place, which gives a little in the wind. A sheet for each
// lot, one draw per moving part.
import * as THREE from "three";
import { built, wear } from "./built.js";
import { gustAt } from "./wind.js";

/** The chair: where it stands, how it is turned, how round its runners are. */
export const CHAIR = { x: -2.35, y: 0.049, z: -1.5, ry: 0.35, r: 1.02 };

/** Put it all there. Resolves to what is called each frame. */
export async function buildPorch(scene) {
  const f = await built("porch"), own = {}, out = {};
  const patch = (m) => { m.vertexColors = true; };
  await Promise.all(Object.entries(f).map(async ([name, { geo, sheet }]) => {
    const o = out[name.replace(/\W?\d+$/, "")] = new THREE.Mesh(geo, await (own[sheet] ??= wear(sheet, { gain: 1.6, patch })));
    o.name = "porch " + name; o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false; scene.add(o);
  }));
  // it rolls on its runners: turned about the middle they were struck from, which goes along with it
  const at = new THREE.Matrix4().makeRotationY(CHAIR.ry).setPosition(CHAIR.x, CHAIR.y, CHAIR.z), back = at.clone().invert(), roll = new THREE.Matrix4(), down = new THREE.Matrix4().makeTranslation(0, -CHAIR.r, 0);
  let a = 0, w = 0, last = null;
  return (time, steady) => {
    const o = out.chair; if (!o) return;
    const dt = Math.min(0.05, Math.max(0, time - (last ?? time))); last = time;
    // (a slow, heavy swing, set going by the gusts and lost again in the wood: a hand's breadth at its head)
    if (steady) a = w = 0; else { const g = gustAt(CHAIR.x, CHAIR.z); w += (-9.2 * a - 0.42 * w + 0.52 * g * g * Math.max(0, Math.sin(time * 0.61))) * dt; a = Math.max(-0.045, Math.min(0.045, a + w * dt)); }
    o.matrix.copy(at).multiply(roll.makeRotationX(a).setPosition(0, CHAIR.r, CHAIR.r * a)).multiply(down).multiply(back); o.matrixWorldNeedsUpdate = true;
  };
}
