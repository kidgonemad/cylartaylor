// Cylar Taylor's cabin (kidgonemad/cylartaylor): the freight's running gear
// (trucks, wheels, couplers) and its engine, modelled, worn and baked in
// Blender (bake/blend/running.py, loco.py) and set down in the train's own
// frame: x along from the nose, y up from the ground, z 0 its centre line.
import * as THREE from "three";
import { FINE } from "./tex.js";
import { built, wear } from "./built.js";

const TOP = 0.295, NEAR = 15; // the rail heads; metres along within which a truck is drawn whole
const AXLES = { truck: [-0.875, 0.875], loco: [-2.07, 0, 2.07] }, R = { truck: 0.419, loco: 0.508 };
/** The engine's own: two trucks of three axles, a coupler at each end (what running() is given besides the cars'). */
export const ENGINE = [{ x: 3.75, kind: "loco", turn: 0 }, { x: 17.95, kind: "loco", turn: Math.PI }, { x: -1.0, kind: "coupler", turn: 0, free: true }, { x: 22.95, kind: "coupler", turn: Math.PI }];

// steel ground bright by the rail is the only smooth thing on the sheet: there it is metal
const shine = (m) => { m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace("#include <metalnessmap_fragment>", "float metalnessFactor = 0.75 * smoothstep(0.44, 0.34, texture2D(map, vMapUv).a);"); }; m.customProgramCacheKey = () => "bright"; };
// a wheelset turns about its axle (z), in step with the metres run; each stands differently
const turning = (m, roll, r) => {
  const w = m.clone(), ob = m.onBeforeCompile, key = m.customProgramCacheKey();
  w.onBeforeCompile = (s, g) => {
    ob(s, g); s.uniforms.uRoll = roll;
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nuniform float uRoll; mat2 fvRoll() { float a = uRoll / " + r.toFixed(3) + " + instanceMatrix[3].x * 2.7, c = cos(a), s = sin(a); return mat2(c, s, -s, c); }")
      .replace("#include <beginnormal_vertex>", "#include <beginnormal_vertex>\nobjectNormal.xy = fvRoll() * objectNormal.xy;").replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed.xy = fvRoll() * transformed.xy;");
  };
  w.customProgramCacheKey = () => key + "-turns" + r; return w;
};

/** What the train runs on. list: [{ x, kind: "truck" | "loco" | "coupler", turn: 0 | PI, free }]: a truck by its middle, a
 *  coupler by the line where it meets its mate (turn 0: its car lies toward +x), free: nothing is coupled to it, the hose
 *  hangs. The engine's own (ENGINE) are added if the list has none. -> instanced meshes for the train's group. They look
 *  after themselves: the wheels turn with the group's place, and what is far from the eye is drawn from lighter shapes. */
export async function running(list) {
  if (!list.some((q) => q.kind === "loco")) list = [...ENGINE, ...list];
  const [S, F, M] = await Promise.all([built("running"), far("runningfar"), wear("running", { patch: shine })]), roll = { value: 0 }, out = [];
  const eye = new THREE.Vector3(), m4 = new THREE.Matrix4();
  const hash = (x) => { const s = Math.sin(x * 12.9898) * 43758.5453; return s - Math.floor(s); };
  const put = (name, at, mat, lod) => {
    if (!at.length) return;
    const N = at.length, T = at.map((q) => new THREE.Matrix4().makeRotationY(q.turn ?? 0).setPosition(q.x, q.y, 0));
    const tint = at.map((q) => { const a = hash(q.x), b = hash(q.x + 9.1), g = 0.78 + 0.5 * a; return new THREE.Color(g * (1 + 0.14 * b), g, g * (1.06 - 0.2 * b)); }); // (no two the same age)
    const make = (geo) => { const m = new THREE.InstancedMesh(geo, mat, N); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; m.userData.moves = true; m.name = name; for (let i = 0; i < N; i++) { m.setMatrixAt(i, T[i]); m.setColorAt(i, tint[i]); } out.push(m); return m; };
    const near = make(S[name].geo), away = lod && make(F[name].geo); let was = "";
    if (away) away.count = 0;
    near.onBeforeRender = (r, s, cam) => {
      roll.value = -near.matrixWorld.elements[12];
      if (!away || cam.isOrthographicCamera) return;
      eye.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(m4.copy(near.matrixWorld).invert());
      let is = ""; for (const q of at) is += Math.hypot(q.x - eye.x, eye.z, eye.y) < NEAR + (was[is.length] === "1" ? 0.5 : 0) ? "1" : "0";
      if (is === was) return;
      was = is; const n = [0, 0], two = [away, near];
      for (let i = 0; i < N; i++) { const k = +is[i]; two[k].setMatrixAt(n[k], T[i]); two[k].setColorAt(n[k]++, tint[i]); }
      two.forEach((m, k) => { m.count = n[k]; m.instanceMatrix.needsUpdate = m.instanceColor.needsUpdate = true; });
    };
  };
  const of = (k) => list.filter((q) => q.kind === k).map((q) => ({ ...q, y: TOP })), axles = (k) => of(k).flatMap((q) => AXLES[k].map((a) => ({ x: q.x + a, y: TOP + R[k] })));
  put("frame", of("truck"), M, true); put("wheels", axles("truck"), turning(M, roll, R.truck), true);
  put("coupler", of("coupler").filter((q) => !q.free), M); put("couplerfree", of("coupler").filter((q) => q.free), M);
  put("locoframe", of("loco"), M); put("locowheels", axles("loco"), turning(M, roll, R.loco));
  return out;
}
// the lighter shapes for what is far off, the same file for every machine
const far = (file) => built(file, "");
