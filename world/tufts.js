// Tufts of grass and fern over the whole floor of the clearing and the wood,
// and the soft dark each growing thing leaves on the ground it stands on.
// Which tufts, how tall and broad, how they lean and bend, their shade from
// root to tip, and the map of what stands on the ground (contact map) are
// Squall's own code (squall-hillside, by nicdunz), used with permission; the
// pictures are its flora sheet (Poly Haven scans, CC0). Here the card works
// out each tuft itself from its place's own dice, so nothing is stored.
import * as THREE from "three";
import { HILL_GLSL } from "./hill.js";
import { WIND, WIND_GLSL } from "./wind.js";
import { leafy, cutout } from "./foliage.js";
import { MEADOW, MEADOW_GLSL } from "./grass.js";
import { photo, FINE } from "./tex.js";
import { bits } from "./bits.js";

const HALF = 8, SIZE = FINE ? 384 : 256; // metres each way, and points across
export const CONTACT = { tContact: { value: null }, uPivot: { value: new THREE.Vector3(1e6, 1e6, 0.5 / HALF) } };
/** How dark the ground is under what grows there: 0 nothing, 1 the most. */
export const CONTACT_GLSL = /* glsl */ `
float fvContact(vec2 p) {
  vec2 q = (p - uPivot.xy) * uPivot.z; float k = 1.0 - smoothstep(0.328, 0.475, max(abs(q.x), abs(q.y)));
  return k <= 0.001 ? 0.0 : min(1.0, textureLod(tContact, q + 0.5, 0.0).r) * k;
}`;

// where a cell's tuft stands, how tall, how broad and which it is; tall < 0: none
const TUFT = (step) => /* glsl */ `
${MEADOW_GLSL}
float fvH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float fvN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(fvH(i), fvH(i + vec2(1.0, 0.0)), f.x), mix(fvH(i + vec2(0.0, 1.0)), fvH(i + 1.0), f.x), f.y); }
void fvTuft(vec2 c, out vec2 root, out vec2 size, out float id, out vec4 dice, out vec4 field) {
  root = (c + vec2(fvH(c + 3.1), fvH(c + 27.9))) * ${step.toFixed(3)};
  dice = vec4(fvH(c + 5.7), fvH(c + 61.3), fvH(c.yx + 17.1), fvH(c * 1.37 + 8.8)); field = fvMeadow(root);
  float wood = smoothstep(8.5, 14.0, length((root - vec2(0.0, 6.0)) * vec2(1.0, 0.85))), n1 = fvN(root * 0.34 + 74.0), n2 = fvN(root * 0.21 + 35.0), n3 = fvN(root * 0.62 + 23.0) * 0.6 + fvN(root * 1.7 + 63.0) * 0.4;
  // out in the clearing the meadow's own blades do most of it; in the wood the tufts do
  float grows = max(field.r, 0.55 * wood * field.b * step(0.05, field.r)) * mix(0.34, 0.95, wood) * smoothstep(0.12, 0.42, n3 + 0.25 * wood) * (1.0 - 0.93 * smoothstep(21.4, 22.9, root.y + (n1 - 0.5) * 1.6)); // (the beach stays open)
  // which: green, grey and gold tufts in drifts, seed heads and ferns here and there
  float d = n3 * 0.83 + dice.z * 0.33, p = dice.w; id = d < 0.38 ? 10.0 : d < 0.68 ? 8.0 : d < 0.82 ? 9.0 : 14.0;
  if (p < 0.052 + smoothstep(0.5, 0.8, n2) * 0.1) id = dice.y < 0.55 ? 11.0 : 15.0;
  else if (p > 1.0 - (0.03 + 0.16 * smoothstep(0.15, 0.6, field.b) + 0.05 * wood)) id = dice.y < 0.8 ? 12.0 : 13.0;
  bool head = id == 11.0 || id == 15.0, fern = id == 12.0 || id == 13.0;
  float h = (0.151 + 0.279 * n1 + 0.143 * n2) * (0.583 + 0.831 * dice.x) * (head ? 1.19 : fern ? 1.15 : id == 9.0 ? 1.2 : 1.05) * mix(0.8, 1.12, wood) * mix(1.0, 0.72, field.b);
  size = vec2(h * (head ? 1.154 : fern ? 1.31 : id == 8.0 ? 1.75 : id == 9.0 ? 1.26 : id == 10.0 ? 1.634 : 1.195) * (0.78 + 0.566 * dice.y), h);
  if (fvH(c + 91.7) > grows) size = vec2(0.0);
}`;

const TINTS = "id == 10.0 ? vec3(0.98, 0.84, 0.56) : id == 8.0 ? vec3(0.78, 0.8, 0.55) : id == 9.0 ? vec3(0.72, 0.72, 0.56) : id == 14.0 ? vec3(0.6, 0.62, 0.44) : id == 11.0 || id == 15.0 ? vec3(1.02, 0.9, 0.66) : vec3(0.66, 0.68, 0.46)";

function ring(map, { n, step, near, far, cards }) {
  const pos = [], idx = [], cell = [];
  for (let k = 0; k < cards; k++) { const at = pos.length / 3; for (const y of [0, 0.5, 1]) pos.push(-0.5, y, k, 0.5, y, k); idx.push(at, at + 1, at + 2, at + 1, at + 3, at + 2, at + 2, at + 3, at + 4, at + 3, at + 5, at + 4); }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) cell.push(i - n / 2, j - n / 2);
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array((pos.length / 3) * 2), 2));
  g.setIndex(idx); g.setAttribute("aCell", new THREE.InstancedBufferAttribute(new Float32Array(cell), 2)); g.instanceCount = n * n;
  const uAt = { value: new THREE.Vector2() }, m = new THREE.MeshStandardMaterial({ map, roughness: 0.7, metalness: 0, side: THREE.DoubleSide, alphaTest: 0.36, alphaToCoverage: FINE });
  m.envMapIntensity = 0.025;
  leafy(m, {
    key: `tufts${n}-${step}`, through: 0.55, tame: 0.05, sheen: 0.25, silver: 0.2, uniforms: { uAt, uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash, ...MEADOW },
    vertex: [["#include <common>", `#include <common>\n${WIND_GLSL}\nattribute vec2 aCell; uniform vec2 uAt; uniform sampler2D tMeadow; uniform vec4 uTread[14]; varying vec3 vTuft;\n${HILL_GLSL}\n${TUFT(step)}`],
    ["#include <uv_vertex>", `vec2 fc = floor(uAt / ${step.toFixed(3)} + 0.5) + aCell, root, size; float id; vec4 dice, field; fvTuft(fc, root, size, id, dice, field);
  float dist = distance(root, cameraPosition.xz), up = position.y;
  float seen = step(0.01, size.y) * (1.0 - smoothstep(${(far * 0.68).toFixed(2)}, ${far.toFixed(2)}, dist + 2.0 * dice.x)) * ${near ? `smoothstep(${(near * 0.8).toFixed(2)}, ${near.toFixed(2)}, dist + 2.0 * dice.y)` : "smoothstep(0.55, 1.5, dist)"};
  bool head = id > 10.5 && id != 14.0;
  // (a flat card close by gives way to the blades that stand round it)
  float tread = 0.0; for (int i = 0; i < 14; i++) tread = max(tread, uTread[i].z * (1.0 - smoothstep(0.1, 0.42, distance(root, uTread[i].xy))));
  float lift = mix(head ? 1.0 : 0.62, 1.0, smoothstep(2.2, 6.4, dist)) * (1.0 - 0.632 * tread) * seen;
  vMapUv = (vec2(mod(id, 4.0), floor(id / 4.0)) + vec2(0.012 + 0.976 * (position.x + 0.5), 1.0 - (0.004 + 0.992 * up))) / 4.0;`],
    ["#include <beginnormal_vertex>", `float an = dice.z * 6.2832 + position.z * (1.52 + 0.5 - dice.x), k2 = fvH(fc + position.z * 7.3 + 2.0); vec2 dir = vec2(cos(an), sin(an)), side = vec2(-dir.y, dir.x);
  vec3 across = vec3(side.x * size.x, size.y * (k2 - 0.5) * 0.231, side.y * size.x), axis = vec3(dir.x * size.y * (0.061 + 0.312 * k2), size.y * (0.78 + 0.348 * dice.x), dir.y * size.y * (0.061 + 0.312 * k2));
  float f = up * lift, k = f * (0.491 + 0.509 * f), gu = fvGust(root) - fvWash(root) * 0.4, ph = dice.w * 6.2832 + dot(root, vec2(3.1, 5.7));
  vec3 fvPos = vec3(root.x, fvHill(root) - 0.019, root.y) + across * position.x * mix(0.8, 1.0, seen) + axis * f;
  float sway = gu * (0.62 + 0.3 * sin(uWTime * (2.1 + dice.x) + ph)) + 0.03 * sin(uWTime * 1.3 + ph);
  fvPos += vec3(uWindG.x * sway, -0.35 * sway * sway, uWindG.y * sway) * k * size.y * 0.9; fvPos.y -= 0.25 * tread * k * size.y;
  if (seen < 0.01) fvPos = vec3(0.0, -50.0, 0.0);
  vec3 objectNormal = normalize(vec3(dir.x * 0.5 + side.x * position.x * 0.9, 0.85, dir.y * 0.5 + side.y * position.x * 0.9));
  vec3 fvEye = cameraPosition - fvPos; if (dot(objectNormal.xz, fvEye.xz) < 0.0) objectNormal.xz *= -1.0;
  float cool = fvN(root * 0.3 + 37.0), dry = fvN(root * 0.19 + 51.0);
  vTuft = (${TINTS}) * vec3(1.06 - 0.1 * cool, 1.0, 0.9 + 0.2 * cool) * mix(vec3(1.0), vec3(1.1, 0.88, 0.62), 0.5 * smoothstep(0.45, 0.8, dry)) * (0.75 + 0.5 * k2) * (0.43 + 0.718 * min(1.0, f + (1.0 - lift) * up * 0.3)) * mix(1.0, 0.7, field.b) * mix(vec3(0.86, 0.82, 0.76), vec3(0.66, 0.53, 0.37), smoothstep(8.5, 14.0, length((root - vec2(0.0, 6.0)) * vec2(1.0, 0.85))));`],
    ["#include <begin_vertex>", "vec3 transformed = fvPos;"]],
    fragment: [["#include <common>", "#include <common>\nvarying vec3 vTuft;"], ["#include <color_fragment>", "diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), diffuseColor.rgb, 0.76) * vTuft;"]],
  });
  cutout(m, map.image.width, 0.34);
  // (a double-sided leaf is lit by the way it faces, whichever side he sees)
  const before = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { before(sh, r); sh.fragmentShader = sh.fragmentShader.replace("#include <normal_fragment_begin>", "vec3 normal = normalize(vNormal), nonPerturbedNormal = normal; float faceDirection = 1.0;"); };
  const mesh = new THREE.Mesh(g, m);
  Object.assign(mesh, { name: "tufts", frustumCulled: false, receiveShadow: true }); mesh.userData.passable = true;
  return { mesh, uAt, reach: (n / 2) * step, far, step };
}

const STAMP = /* glsl */ `varying vec2 vU; varying float vC;
void main() { vec2 c = vU; float a = dot(vU, vU), s = max(0.0, 1.0 - 3.69 * dot(c, c)), l = max(0.0, 1.0 - a); gl_FragColor = vec4((0.489 * s * s + 0.511 * l * l) * vC, 0.0, 0.0, 1.0); }`;

export async function buildTufts(scene, renderer, { light }) {
  const map = await photo("flora/spray" + (FINE ? "" : "1")), rings = light ? [ring(map, { n: 60, step: 0.38, near: 0, far: 17, cards: 2 })]
    : [ring(map, { n: 104, step: 0.3, near: 0, far: 24, cards: 2 }), ring(map, { n: 96, step: 0.62, near: 20, far: 46, cards: 1 })];
  if (!new URLSearchParams(location.search).has("nobits")) rings.push(bits({ light }));
  for (const r of rings) scene.add(r.mesh);
  // the map of what stands on the ground round him, drawn again as he moves
  const buffer = new THREE.WebGLRenderTarget(SIZE, SIZE, { format: THREE.RedFormat, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false });
  CONTACT.tContact.value = buffer.texture;
  const quad = () => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0], 3)); g.setIndex([0, 1, 2, 1, 3, 2]); return g; };
  const stuff = (vertexShader, uniforms) => new THREE.ShaderMaterial({ vertexShader, fragmentShader: STAMP, uniforms: { ...uniforms, uPivot: CONTACT.uPivot }, transparent: true, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
  const under = new THREE.Scene(), eye = new THREE.Camera(), s0 = rings[0].step, uC = { value: new THREE.Vector2() }, N = Math.ceil((2 * HALF) / s0) + 1;
  { const g = quad(), c = []; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) c.push(i - (N >> 1), j - (N >> 1)); g.setAttribute("aCell", new THREE.InstancedBufferAttribute(new Float32Array(c), 2)); g.instanceCount = N * N;
    const mesh = new THREE.Mesh(g, stuff(`attribute vec2 aCell; uniform vec2 uC; uniform vec3 uPivot; uniform sampler2D tMeadow; varying vec2 vU; varying float vC;\n${TUFT(s0)}
void main() { vec2 root, size; float id; vec4 dice, field; fvTuft(floor(uC / ${s0.toFixed(3)} + 0.5) + aCell, root, size, id, dice, field); vU = position.xy; vC = size.y > 0.01 ? 0.3 + 0.7 * size.y : 0.0;
  gl_Position = vec4((root - uPivot.xy + position.xy * (0.098 + 0.55 * size.x)) * uPivot.z * 2.0, 0.5, 1.0); }`, { uC, tMeadow: MEADOW.tMeadow })); mesh.frustumCulled = false; under.add(mesh); }
  const MAX = 1500, spots = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4), sg = quad(); spots.setUsage(THREE.DynamicDrawUsage); sg.setAttribute("aStamp", spots); sg.instanceCount = 0;
  { const mesh = new THREE.Mesh(sg, stuff("attribute vec4 aStamp; uniform vec3 uPivot; varying vec2 vU; varying float vC; void main() { vU = position.xy; vC = aStamp.w; gl_Position = vec4((aStamp.xy - uPivot.xy + position.xy * aStamp.z) * uPivot.z * 2.0, 0.5, 1.0); }", {})); mesh.frustumCulled = false; under.add(mesh); }
  const fwd = new THREE.Vector3(), at = new THREE.Vector2(1e6, 0), f = SIZE / (2 * HALF);
  return {
    rings,
    /** each(x, z, r, put): calls put(x, z, reach, how dark) for what grows within r of there. */
    update(camera, indoors, each) {
      camera.getWorldDirection(fwd); const l = Math.hypot(fwd.x, fwd.z) || 1, { x, z } = camera.position;
      for (const r of rings) { r.uAt.value.set(x + (fwd.x / l) * r.reach * 0.72, z + (fwd.z / l) * r.reach * 0.72); r.mesh.visible = !indoors || r.far > 20; }
      const cx = x + (fwd.x / l) * 3.2, cz = z + (fwd.z / l) * 3.2; if (indoors || Math.hypot(cx - at.x, cz - at.y) < 0.7) return;
      at.set(cx, cz); CONTACT.uPivot.value.set(Math.floor(cx * f) / f, Math.floor(cz * f) / f, 0.5 / HALF); uC.value.set(cx, cz);
      let i = 0; each?.(cx, cz, HALF + 1, (a, b, r, k) => { if (i < MAX) spots.array.set([a, b, r, k], i++ * 4); }); sg.instanceCount = i; spots.clearUpdateRanges(); spots.addUpdateRange(0, i * 4); spots.needsUpdate = true;
      const was = renderer.getRenderTarget(), auto = renderer.autoClear; renderer.autoClear = true; renderer.setRenderTarget(buffer); const c = renderer.getClearColor(new THREE.Color()), a = renderer.getClearAlpha(); renderer.setClearColor(0, 1); renderer.clear(); renderer.render(under, eye); renderer.setClearColor(c, a); renderer.setRenderTarget(was); renderer.autoClear = auto;
    },
  };
}
