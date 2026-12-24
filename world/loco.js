// Cylar Taylor's cabin (kidgonemad/cylartaylor): the freight's running gear
// (trucks, wheels, couplers) and its engine, modelled, worn and baked in
// Blender (bake/blend/running.py, loco.py) and set down in the train's own
// frame: x along from the nose, y up from the ground, z 0 its centre line.
import * as THREE from "three";
import { built, wear } from "./built.js";
import { scan, scansReady } from "./surface.js";

const CABLIGHT = 0.3; // the lamp over the engineer's desk
const TOP = 0.295, NEAR = 15; // the rail heads; metres along within which a truck is drawn whole
const AXLES = { truck: [-0.875, 0.875], loco: [-2.07, 0, 2.07] }, R = { truck: 0.419, loco: 0.508 };
/** The engine's own: two trucks of three axles, a coupler at each end (what running() is given besides the cars'). */
export const ENGINE = [{ x: 3.75, kind: "loco", turn: 0 }, { x: 17.95, kind: "loco", turn: Math.PI }, { x: -1.0, kind: "coupler", turn: 0, free: true }, { x: 22.95, kind: "coupler", turn: Math.PI }];

// up close a scan of rust (surface.js) lies over the baked sheet as its finest grain, a tile of it `size` metres; from afar it is only its own mean
const grit = () => (scan("rust", "c"), scan("rust", "n"), scansReady());
const metres = (g) => { // (how many metres the whole sheet is across)
  const p = g.attributes.position.array, u = g.attributes.uv.array, I = g.index.array, a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(); let A = 0, U = 0;
  for (let i = 0; i < I.length; i += 3) { const [x, y, z] = [I[i], I[i + 1], I[i + 2]]; a.fromArray(p, x * 3); b.fromArray(p, y * 3).sub(a); c.fromArray(p, z * 3).sub(a); A += b.cross(c).length(); U += Math.abs((u[y * 2] - u[x * 2]) * (u[z * 2 + 1] - u[x * 2 + 1]) - (u[z * 2] - u[x * 2]) * (u[y * 2 + 1] - u[x * 2 + 1])); }
  return Math.sqrt(A / U);
};
const grain = (s, across, size, col, rel) => {
  s.uniforms.tGc = scan("rust", "c"); s.uniforms.tGn = scan("rust", "n");
  s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nuniform sampler2D tGc, tGn;")
    .replace("#include <map_fragment>", `#include <map_fragment>\n  vec2 gUv = vMapUv * ${(across / size).toFixed(2)}; { float g = dot(texture2D(tGc, gUv).rgb, vec3(0.33)) / max(dot(textureLod(tGc, vec2(0.5), 12.0).rgb, vec3(0.33)), 1e-3); diffuseColor.rgb *= mix(1.0, clamp(g, 0.3, 1.7), ${col.toFixed(2)} * smoothstep(0.3, 0.5, texture2D(map, vMapUv).a)); }`)
    .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>\n  normal = normalize(normal + tbn * vec3((texture2D(tGn, gUv).ra * 2.0 - 1.0) * ${rel.toFixed(2)} * smoothstep(0.3, 0.5, texture2D(map, vMapUv).a), 0.0));`);
};

// steel ground bright by the rail is the only smooth thing on the sheet: there it is metal
const shine = (across) => (m) => { m.onBeforeCompile = (s) => { grain(s, across, 0.32, 0.42, 0.6); s.fragmentShader = s.fragmentShader.replace("#include <metalnessmap_fragment>", "float metalnessFactor = 0.75 * smoothstep(0.44, 0.34, texture2D(map, vMapUv).a);"); }; m.customProgramCacheKey = () => "bright"; };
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
  const [S, F] = await Promise.all([built("running"), built("runningfar", ""), grit()]), M = await wear("running", { patch: shine(metres(S.frame.geo)), gain: 0.85 }), roll = { value: 0 }, out = [];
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

/** The engine without its trucks, x 0 (the nose) to 22.5, its platform and pilot reaching to -0.55. lamp: the material for the
 *  lamps' faces (the headlight pair at x -0.1, rail top + 3.07; two low on the deck). -> meshes "loco", "glass", "lamps". */
export async function loco({ lamp } = {}) {
  const [S, F] = await Promise.all([built("loco"), built("locofar", ""), grit()]), put = (name, mat) => { const m = new THREE.Mesh(S[name].geo, mat); m.position.y = TOP; m.name = name; m.castShadow = name === "loco"; m.receiveShadow = true; m.userData.moves = true; return m; };
  // a small lamp is on over the desk: what is in the cab stands in its light, and no farther than its walls
  const cab = (m) => {
    m.onBeforeCompile = (s) => {
      grain(s, metres(S.loco.geo), 0.4, 0.15, 0.22);
      s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vIn, vInN;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvIn = position; vInN = normal;");
      s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vIn, vInN;").replace("#include <emissivemap_fragment>", `
  if (vIn.x > 1.945 && vIn.x < 4.915 && vIn.y > 2.5 && vIn.y < 4.41 && abs(vIn.z) < 1.445) { diffuseColor.rgb *= 0.5; vec3 d = vec3(2.7, 4.15, 0.55) - vIn; float q = dot(d, d); totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.56, 0.24) * CABLIGHT * (0.12 + max(dot(normalize(vInN), d / sqrt(q)), 0.0)) / (0.15 + q); }`.replace("CABLIGHT", CABLIGHT.toFixed(3)));
    };
    m.customProgramCacheKey = () => "cab";
  };
  const glass = new THREE.MeshStandardMaterial({ color: 0x0c0e10, roughness: 0.08, metalness: 0, transparent: true, opacity: 0.38, side: THREE.DoubleSide, depthWrite: false }); glass.envMapIntensity = 0.5;
  const body = put("loco", await wear("loco", { patch: cab, gain: 0.88 })), eye = new THREE.Vector3(); let is = true;
  body.onBeforeRender = (r, s, cam) => { // (the lighter shape from where its hinges are less than a dot)
    if (cam.isOrthographicCamera) return;
    eye.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(new THREE.Matrix4().copy(body.matrixWorld).invert());
    const by = Math.hypot(Math.max(0, Math.abs(eye.x - 11) - 11.5), eye.z) < (is ? 24 : 23); if (by !== is) body.userData.next = (is = by) ? S.loco.geo : F.loco.geo;
  };
  body.onAfterRender = () => { if (body.userData.next) { body.geometry = body.userData.next; body.userData.next = null; } };
  return [body, put("glass", glass), put("lamps", lamp ?? new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.86, 0.66) }))];
}
