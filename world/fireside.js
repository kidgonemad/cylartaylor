// The fireside, built in Blender (bake/blend/fireside.py): the pile of logs he
// sits on and the second log, the ring of field stones, the guitar with its
// strap, leaning on the second log where bark meets it, and what one leaves at
// a fire (firethings.py): coffee pot, mug, iron pot, blanket, hatchet, matches,
// split wood. Four draws. (The burning wood is fire.js's.)
import * as THREE from "three";
import { FINE } from "./tex.js";
import { built, wear } from "./built.js";

const AT = [4, 0, 19.2]; // where the file's own origin lies
const PLACE = (s) => { s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vFs, vFsN;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvFs = position; vFsN = normal;"); s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vFs, vFsN;"); };
// The fire's lamp is a point, and burns what lies near it white; a real fire is
// a yard of flame. What looks at it is held down by nearness (c, in square
// metres), evenly, so that bark and stone keep their grain.
const HOLD = (c) => (s) => { PLACE(s); s.fragmentShader = s.fragmentShader.replace("#include <opaque_fragment>", `{ vec3 q = vec3(0.0, 0.4, 0.8) - vFs; float d = length(q); outgoingLight *= mix(1.0, 1.0 / (1.0 + ${c} / (d * d)), smoothstep(-0.75, 0.05, dot(normalize(vFsN), q / max(d, 0.1)))); }
#include <opaque_fragment>`); };
const PATCH = {
  logs: (m) => { m.onBeforeCompile = HOLD("7.0"); m.customProgramCacheKey = () => "seat"; },
  stones: (m) => { m.onBeforeCompile = HOLD("13.0"); m.customProgramCacheKey = () => "ring"; },
  things: (m) => { m.onBeforeCompile = HOLD("7.0"); m.customProgramCacheKey = () => "seat"; },
  // (its lacquer also mirrors the lamp: that image is held down apart)
  guitar: (m) => { m.onBeforeCompile = (s) => { HOLD("7.0")(s); s.fragmentShader = s.fragmentShader.replace("#include <lights_fragment_end>", "#include <lights_fragment_end>\nreflectedLight.directSpecular /= 1.0 + 2.5 * max(reflectedLight.directSpecular.r, reflectedLight.directSpecular.b);"); }; m.customProgramCacheKey = () => "lacquer"; },
};
export async function buildFireside(scene) {
  await Promise.all(["logs", "stones", "guitar", "things"].map(async (name) => {
    const [f, m] = await Promise.all([built("fire-" + name), wear("fire-" + name, { patch: PATCH[name], env: name === "guitar" ? 0.12 : name === "things" ? 0.06 : 0.025 })]), o = new THREE.Mesh(Object.values(f)[0].geo, m);
    if (name === "guitar") { m.color.setScalar(0.72); for (const t of [m.map, m.normalMap]) t.anisotropy = FINE ? 16 : 8; } // (strings and grain, seen aslant)
    o.name = "fireside " + name; o.castShadow = o.receiveShadow = true; o.position.set(...AT); o.updateMatrixWorld(); o.matrixAutoUpdate = false;
    scene.add(o);
  }));
}
