// Cylar Taylor's cabin (kidgonemad/cylartaylor): the freight's running gear
// (trucks, wheels, couplers) and its engine, modelled, worn and baked in
// Blender (bake/blend/running.py, loco.py) and set down in the train's own
// frame: x along from the nose, y up from the ground, z 0 its centre line.
import * as THREE from "three";
import { built, wear } from "./built.js";
import { scan, scansReady } from "./surface.js";
import { YARD } from "./yardlight.js";
import { SNOW } from "./snow.js";
import { NIGHT } from "./night.js";

const CABLIGHT = 2.4; // the lamp over the engineer's desk
const BOARD = 1.8; // and those behind its numbers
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
    .replace("#include <map_fragment>", `#include <map_fragment>\n  vec2 gUv = vMapUv * ${(across / size).toFixed(2)}; { float g = dot(texture2D(tGc, gUv).rgb, vec3(0.33)) / max(dot(textureLod(tGc, vec2(0.5), 12.0).rgb, vec3(0.33)), 1e-3); float rs = smoothstep(0.012, 0.07, diffuseColor.r - 1.3 * diffuseColor.g) * smoothstep(0.24, 0.15, diffuseColor.r); diffuseColor.rgb *= mix(1.0, clamp(g, 0.25, 1.9), max(${col.toFixed(2)}, 0.62 * rs) * smoothstep(0.3, 0.5, texture2D(map, vMapUv).a)); }`)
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

/** The light that finds the engine's shaded side, for a material that yardlight.js lights: more of the cold sky the
 *  steeper a face looks up, the snow's pale breath from below, the lit windows and the porch bulb as a warm sheen that
 *  slides over its bulges as it goes by, the red of the signal down the line. And the moon's own glint held in, so that a
 *  rail or a flange in it is still iron and rust and never a white line. */
export const trainLight = (m) => {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => {
    before?.call(m, s, r);
    Object.assign(s.uniforms, { uTrSky: YARD.uYSky, uTrHouse: YARD.uYHouse, uTrOut: YARD.uOutside, uTrShut: YARD.uShut, uTrSnow: SNOW.uSnow });
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
varying vec3 vTrO; uniform vec3 uTrSky, uTrHouse; uniform vec2 uTrOut; uniform float uTrShut; uniform vec4 uTrSnow;
// a lamp with a size, at c: what it gives a face, and its image in the paint
void trLamp(vec3 c, vec3 I, float size, vec3 P, vec3 N, vec3 R, float ro, inout vec3 E, inout vec3 S) {
  vec3 L = c - P; float d2 = dot(L, L), d = sqrt(d2); E += I * max(dot(N, L) / d, 0.0) / d2;
  vec3 to = R * dot(L, R) - L; vec3 l = L + to * clamp(size / max(length(to), 1e-3), 0.0, 1.0); float a = max(ro * ro, 0.02), b = clamp(a + size / (2.0 * d), 0.0, 1.0), h = max(dot(normalize(l), R), 0.0);
  float a2 = a * a, q = 0.5 + 0.5 * h, k = q * (a2 - 1.0) + 1.0; S += I / d2 * a2 / (3.1416 * k * k) * (a / b) * (a / b) * step(0.0, dot(N, L));
}`).replace("#include <lights_fragment_end>", `{
  vec3 tP = (((vec4(geometryPosition, 1.0) - viewMatrix[3]) * viewMatrix)).xyz, tN = normalize(normal * mat3(viewMatrix)), tV = normalize(cameraPosition - tP), tR = reflect(-tV, tN), tE = vec3(0.0), tS = vec3(0.0);
  float up = 0.5 + 0.5 * tN.y, ro = material.roughness, low = exp(-0.5 * max(tP.y - 0.2, 0.0)), f = 0.045 + 0.5 * pow(1.0 - max(dot(tV, tN), 0.0), 5.0) * (1.0 - 0.6 * ro);
  tE += uTrSky * vec3(0.92, 1.0, 1.16) * 1.3 * (0.35 + 1.5 * up * up + (1.0 - up) * mix(0.35, 1.0, low) * (0.2 + 1.5 * uTrSnow.x));
  tS += uTrSky * vec3(0.86, 1.0, 1.16) * 0.55 * mix(0.25 + uTrSnow.x, 1.0, smoothstep(-0.25, 0.35, tR.y)) * (1.0 - 0.5 * ro);
  // (what hangs under the engine sees little of the sky)
  { float under = mix(0.3, 1.0, smoothstep(1.2, 1.85, tP.y)); tE *= 0.35 + 0.65 * under; tS *= under * under; }
  vec3 warm = uTrHouse * HOUSE;
  trLamp(vec3(-2.9, 1.75, -2.2), warm * uTrOut.y, 0.6, tP, tN, tR, ro, tE, tS); trLamp(vec3(2.9, 1.75, -2.2), warm * uTrOut.y, 0.6, tP, tN, tR, ro, tE, tS);
  // (the sheet's dents and the paint's edges in a raking light, from ahead and above: in an even one they are lost)
  tE *= clamp(1.0 + 2.6 * dot(tN - normalize(nonPerturbedNormal * mat3(viewMatrix)), vec3(-0.45, 0.85, -0.25)), 0.35, 2.2);
  trLamp(vec3(0.0, 1.9, -2.3), warm * (1.5 - uTrShut), 0.7, tP, tN, tR, ro, tE, tS);
  trLamp(vec3(40.5, 4.8, 7.85), vec3(1.0, 0.03, 0.015) * RED, 0.11, tP, tN, tR, ro, tE, tS);
  // (its own lamps, thrown back at its brow by the snow in the air and on the line before it)
  if (vTrO.x < 2.4) { vec3 b = vec3(-3.2, 0.3, 0.0) - vTrO; float d2 = dot(b, b); tE += vec3(1.0, 0.86, 0.66) * OWN * max(-tN.x * 0.75 - tN.y * 0.25 + 0.3, 0.0) * (0.6 + 0.8 * uTrSnow.x) / (1.0 + 0.35 * d2); }
  reflectedLight.indirectDiffuse += tE * BRDF_Lambert(material.diffuseColor); reflectedLight.indirectSpecular += tS * f;
  // (silver, not white)
  vec3 g = reflectedLight.directSpecular; float gl = max(g.r, max(g.g, g.b)); reflectedLight.directSpecular = g / (1.0 + gl * 7.0) * mix(vec3(1.0), clamp(diffuseColor.rgb * 5.0, 0.25, 1.0), 0.7);
}
#include <lights_fragment_end>`.replace("HOUSE", HOUSE.toFixed(1)).replace("RED", RED.toFixed(1)).replace("OWN", OWN.toFixed(2)));
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vTrO;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvTrO = (WHERE vec4(position, 1.0)).xyz;".replace("WHERE", "\n#ifdef USE_INSTANCING\ninstanceMatrix *\n#endif\n"));
  };
  m.customProgramCacheKey = () => key + "-trainlight";
  return m;
};
const HOUSE = 28, RED = 30, OWN = 1.6; // (candela: a lit window, the signal)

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
  const E = await wear("running", { patch: (m) => { shine(metres(S.frame.geo))(m); trainLight(m); }, gain: 0.6 }); // (the engine's own, in the engine's light)
  put("locoframe", of("loco"), E); put("locowheels", axles("loco"), turning(E, roll, R.loco));
  return out;
}

/** The engine without its trucks, x 0 (the nose) to 22.5, its platform and pilot reaching to -0.55. lamp: the material for the
 *  lamps' faces (the headlight pair at x -0.1, rail top + 3.07; two low on the deck). -> meshes "loco", "glass", "lamps". */
export async function loco({ lamp } = {}) {
  const [S, F, P] = await Promise.all([built("loco"), built("locofar", ""), built("locosnow"), grit()]), put = (name, mat) => { const m = new THREE.Mesh(S[name].geo, mat); m.position.y = TOP; m.name = name; m.castShadow = name === "loco"; m.receiveShadow = true; m.userData.moves = true; return m; };
  // a small lamp is on over the desk: what is in the cab stands in its light, and no farther than its walls
  const cab = (m) => {
    m.onBeforeCompile = (s) => {
      grain(s, metres(S.loco.geo), 0.4, 0.15, 0.22);
      s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vIn, vInN;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvIn = position; vInN = normal;");
      s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vIn, vInN;").replace("#include <emissivemap_fragment>", `
  if (vIn.x > 1.945 && vIn.x < 4.915 && vIn.y > 2.5 && vIn.y < 4.41 && abs(vIn.z) < 1.445) { diffuseColor.rgb *= 0.5; vec3 d = vec3(2.95, 4.28, -0.55) - vIn; float q = dot(d, d); totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.56, 0.24) * CABLIGHT * (0.12 + max(dot(normalize(vInN), d / sqrt(q)), 0.0)) / (0.15 + q);
    // (the dials have a light of their own)
    if (vIn.x < 2.84 && vIn.x > 2.6 && vIn.z < -0.2 && vIn.z > -0.56 && vIn.y > 3.32 && vIn.y < 3.62) totalEmissiveRadiance += vec3(0.9, 0.75, 0.42) * 0.5 * smoothstep(0.3, 0.5, diffuseColor.g * 2.0); }`.replace("CABLIGHT", CABLIGHT.toFixed(3)) + `
  // the number boards: milky glass, two bulbs behind each
  if (vIn.x < 1.8 && vIn.x > 1.7 && vIn.y > 4.378 && vIn.y < 4.582 && abs(vIn.z) > 0.6) { float a = abs(vIn.z) - 0.93; totalEmissiveRadiance += diffuseColor.rgb * vec3(1.0, 0.78, 0.5) * ${BOARD.toFixed(2)} * (0.45 + exp(-pow((abs(a) - 0.14) * 9.0, 2.0) - pow((vIn.y - 4.47) * 9.0, 2.0))); }`);
    };
    m.customProgramCacheKey = () => "cab"; trainLight(m);
  };
  const glass = new THREE.MeshStandardMaterial({ color: 0x0c0e10, roughness: 0.08, metalness: 0, transparent: true, opacity: 0.2, side: THREE.DoubleSide, depthWrite: false }); glass.envMapIntensity = 0.5;
  const body = put("loco", await wear("loco", { patch: cab, gain: 0.88 })), eye = new THREE.Vector3(); let is = true, snowy = { visible: true };
  body.onBeforeRender = (r, s, cam) => {
    snowy.visible = SNOW.uSnow.value.x > 0.004; // (the lighter shape from where its hinges are less than a dot)
    if (cam.isOrthographicCamera) return;
    eye.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(new THREE.Matrix4().copy(body.matrixWorld).invert());
    const by = Math.hypot(Math.max(0, Math.abs(eye.x - 11) - 11.5), eye.z) < (is ? 24 : 23); if (by !== is) body.userData.next = (is = by) ? S.loco.geo : F.loco.geo;
  };
  body.onAfterRender = () => { if (body.userData.next) { body.geometry = body.userData.next; body.userData.next = null; } };
  const snow = new THREE.MeshStandardMaterial({ color: 0xc9d3de, roughness: 0.93 }); snow.envMapIntensity = 0.02; snow.side = THREE.DoubleSide; snow.name = "packed snow";
  // (it goes as the snow goes: it sinks into what it lies on)
  snow.onBeforeCompile = (s) => { s.uniforms.uLies = SNOW.uSnow; s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nuniform vec4 uLies; varying float vThick; varying vec3 vPk;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvThick = uv.x; vPk = position;\ntransformed -= normal * 0.11 * (1.0 - smoothstep(0.0, 0.42, uLies.x));");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
varying float vThick; varying vec3 vPk; uniform vec4 uLies;
float pkH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float pkN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(pkH(i), pkH(i + vec2(1.0, 0.0)), f.x), mix(pkH(i + vec2(0.0, 1.0)), pkH(i + 1.0), f.x), f.y); }`)
      .replace("#include <map_fragment>", `#include <map_fragment>
  vec2 pq = vPk.zy + vPk.x * vec2(0.6, 0.35); float pn = pkN(pq * 26.0) * 0.5 + pkN(pq * 71.0) * 0.3 + pkN(pq * 190.0) * 0.2, th = vThick - 0.25 - 0.5 * (1.0 - smoothstep(0.0, 0.3, uLies.x)) + (pn - 0.5) * 0.24;
  if (th < 0.0) discard; // (crumbled at its edge)
  diffuseColor.rgb *= mix(vec3(0.42, 0.44, 0.47), vec3(1.0), smoothstep(0.0, 0.09, th)) * (0.72 + 0.5 * pn); // (thin it is grey with what lies under it, and the line's dirt is in it)`)
      .replace("#include <normal_fragment_maps>", "#include <normal_fragment_maps>\n  { vec3 a = dFdx(-vViewPosition), b = dFdy(-vViewPosition), r1 = cross(b, normal), r2 = cross(normal, a); float hh = pn * 0.012, dt = dot(a, r1); normal = normalize(abs(dt) * normal - sign(dt) * (dFdx(hh) * r1 + dFdy(hh) * r2)); }"); };
  snow.customProgramCacheKey = () => "packed"; trainLight(snow);
  S.packed = P.packed; const packed = put("packed", snow); snowy = packed;
  return [body, packed, exhaust(), put("glass", glass), put("lamps", lamp ?? new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.86, 0.66) }))];
}

/** What leaves the stack: over the hatch the air shivers with heat, behind it a thin smoke is laid back along the roofs by
 *  the engine's own wind, paler and wider the farther, lit by the sky and, from below, by nothing. Thirty-odd soft
 *  discs in one draw, each a place on the plume that the time runs through. */
function exhaust() {
  const N = 34, one = new THREE.PlaneGeometry(1, 1), geo = new THREE.InstancedBufferGeometry(), k = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) { k[i * 2] = (N - 1 - i) / N; const s = Math.sin(i * 78.233 + 1.7) * 43758.5; k[i * 2 + 1] = s - Math.floor(s); }
  geo.index = one.index; geo.setAttribute("position", one.attributes.position); geo.setAttribute("aK", new THREE.InstancedBufferAttribute(k, 2)); geo.instanceCount = N;
  const roll = { value: 0 }, mat = new THREE.ShaderMaterial({
    uniforms: { uX: roll, uSky: YARD.uYSky, uMoon: NIGHT.uDirect }, transparent: true, depthWrite: false, fog: false,
    vertexShader: `attribute vec2 aK; uniform float uX; varying vec2 vQ; varying float vA, vS;
void main() {
  // (the time is read off the way it has gone: it stands when the picture stands)
  float t = fract(aK.x + uX * 0.022), s = aK.y * 6.2832, back = 17.0 * pow(t, 1.25), r = 0.16 + 1.15 * pow(t, 0.7);
  vec3 p = vec3(8.7 + back, 4.9 + 1.25 * (1.0 - exp(-t * 9.0)) + 0.9 * t, 0.0) + vec3(0.25, 0.22, 0.3) * r * sin(vec3(1.0, 1.7, 2.3) * s + uX * 0.05);
  vec4 c = modelViewMatrix * vec4(p, 1.0); float a = s + t * 3.0; vec2 q = position.xy * 2.0;
  c.xy += mat2(cos(a), sin(a), -sin(a), cos(a)) * q * r; gl_Position = projectionMatrix * c;
  vQ = q; vS = s; vA = smoothstep(0.0, 0.03, t) * pow(1.0 - t, 1.6) * 0.5 / (1.0 + 1.6 * t) * smoothstep(0.6, 3.0, -c.z);
}`,
    fragmentShader: `varying vec2 vQ; varying float vA, vS; uniform vec3 uSky; uniform float uMoon;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.0), f.x), f.y); }
void main() {
  float d = length(vQ), w = n(vQ * 2.3 + vS * 7.0) * 0.6 + n(vQ * 5.7 + vS * 3.0) * 0.4, a = vA * smoothstep(1.0, 0.1, d + 0.55 * (w - 0.35)) * (0.35 + 1.1 * w);
  gl_FragColor = vec4((uSky * 0.16 + vec3(0.62, 0.76, 1.0) * 0.042 * uMoon) * (0.6 + 0.8 * w), a);
}`,
  });
  const m = new THREE.Mesh(geo, mat); m.name = "exhaust"; m.frustumCulled = false; m.castShadow = m.receiveShadow = false; m.renderOrder = 3; m.userData.moves = true;
  m.onBeforeRender = () => { roll.value = -m.matrixWorld.elements[12] + 400; };
  return m;
}
