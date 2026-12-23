// The yard: the car under its cover, the two-track road it came in on, a pole fence,
// and the spruces near the walk as whole trees rather than cards.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { cyl, rod, solidLocal, runSolid, V3 } from "./kit.js";
import { WIND, WIND_GLSL } from "./wind.js";
import { leafTexture, leafy } from "./foliage.js";

const H = Math.PI / 2;
export const TRUCK = { x: 8.3, z: 0.9, ry: -0.42 };
export const ROAD = [[7.4, 0.5], [12, -1.4], [16.5, -0.6], [22, 3.4], [31, 6.2], [52, 7]];

const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

/** What stands about outside, photo-scanned (public domain): [file, size, x, y, z, turn, tip]. */
const YARD = [
  ["covered_car", 1.12, TRUCK.x, 0, TRUCK.z, TRUCK.ry + H],
  ["Rockingchair_01", 1.05, -2.35, 0.1, -1.5, 0.35],
  ["wooden_lantern_01", 0.85, 3.95, 0.858, -1.72, 0.9],
];
/** The candle in the lantern on the barrel. */
export const LANTERN_FLAME = [3.945, 1.034, -1.724, 0.042, 9]; // (fire.js buildCandles)
export const GLOW_AT = V3(LANTERN_FLAME[0], LANTERN_FLAME[1] + 0.03, LANTERN_FLAME[2]);
export const carSolid = () => solidLocal(TRUCK.x, TRUCK.z, TRUCK.ry, -2.5, 2.5, -1.02, 1.02);
export const porchSolids = () => [solidLocal(-2.35, -1.5, 0.35, -0.36, 0.36, -0.4, 0.4), solidLocal(3.95, -1.72, 0, -0.33, 0.33, -0.33, 0.33)];
export async function placeScans(scene) {
  const L = new GLTFLoader();
  await Promise.all(YARD.map(async ([f, s, x, y, z, ry]) => {
    const g = (await L.loadAsync(new URL(`./models/house/${f}.glb`, import.meta.url).href)).scene;
    const b = new THREE.Box3().setFromObject(g), c = b.getCenter(V3(0, 0, 0)), hold = new THREE.Group();
    g.position.sub(V3(c.x, b.min.y, c.z)); hold.add(g); hold.position.set(x, y, z); hold.rotation.y = ry; hold.scale.setScalar(s);
    hold.name = "scan " + f; hold.userData.passable = true;
    hold.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.material.envMapIntensity = 0.025; o.userData.passable = true; if (o.material.map) o.material.map.anisotropy = 4; } });
    if (f === "wooden_lantern_01") {
      // the candle's light on itself, on the frame and on the wood round it
      hold.traverse((o) => { if (!o.isMesh) return; if (o.material.name.includes("glass")) o.visible = false; else glow(o.material, GLOW_AT); }); // (its panes were scanned black)
    }
    hold.updateMatrixWorld(true);
    scene.add(hold);
    if (f === "covered_car") { hold.traverse((o) => { if (o.isMesh) canvas(o.material); }); scene.add(fallen(hold)); }
  }));
}

// noise, and how far the cloth hangs out at a point s along the hem, y up: folds
// that start under the roof and deepen to the hem, a sharp crest and a wide lap
const CLOTH = `float cvH(vec2 p) { vec3 a = fract(vec3(p.xyx) * 0.1031); a += dot(a, a.yzx + 33.33); return fract((a.x + a.y) * a.z); }
float cvN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(cvH(i), cvH(i + vec2(1, 0)), f.x), mix(cvH(i + vec2(0, 1)), cvH(i + vec2(1, 1)), f.x), f.y); }
float cvHang(float s, float y) {
  float w = s * 2.7 + 0.9 * cvN(vec2(s * 1.1, y * 0.5)) + 0.35 * cvN(vec2(s * 4.0, y * 1.4)), f = abs(fract(w) * 2.0 - 1.0), big = cvN(vec2(floor(w + 0.5) * 7.3, 2.0));
  return pow(f, 2.2) * (0.25 + 0.75 * big) * (1.0 - smoothstep(0.3, 1.25, y));
}`;
/** The car's cover, a waxed canvas years out here: it hangs in folds to its hem,
 *  pulls in creases over the roof, is bleached on top and damp and green below. */
function canvas(m) {
  m.roughness = 1; m.metalness = 0;
  const AT = `${TRUCK.x.toFixed(2)}, 0.0, ${TRUCK.z.toFixed(2)}`, LOCAL = `float ca = cos(${TRUCK.ry.toFixed(3)}), sa = sin(${TRUCK.ry.toFixed(3)}); vec2 l = vec2(ca * q.x - sa * q.z, sa * q.x + ca * q.z), ln = vec2(ca * n.x - sa * n.z, sa * n.x + ca * n.z);`; // (l: along the car, across it)
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vCar, vCarN;\n" + CLOTH).replace("#include <project_vertex>", `vCar = (modelMatrix * vec4(transformed, 1.0)).xyz; vCarN = mat3(modelMatrix) * objectNormal;
{ vec3 q = vCar - vec3(${AT}), n = normalize(vCarN); ${LOCAL} float s = atan(l.y * 2.6, l.x) * 2.3; vec2 o = normalize(vec2(l.x * 0.15, l.y));
  // (by place alone, so the panels stay sewn together)
  transformed += inverse(mat3(modelMatrix)) * vec3(ca * o.x + sa * o.y, 0.0, ca * o.y - sa * o.x) * cvHang(s, q.y) * 0.055 * smoothstep(0.27, 0.36, q.y); }
#include <project_vertex>`);
    s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>
varying vec3 vCar, vCarN;
${CLOTH}
float cvCloth = 0.0, cvHgt = 0.0;`)
      .replace("#include <map_fragment>", `#include <map_fragment>
{ vec3 q = vCar - vec3(${AT}), n = normalize(vCarN);
  ${LOCAL}
  // (the cover alone: the wheels and what shows under the hem keep the scan)
  cvCloth = smoothstep(0.27, 0.36, q.y);
  float side = 1.0 - smoothstep(0.35, 0.8, abs(n.y)), low = 1.0 - smoothstep(0.35, 1.15, q.y), s = atan(l.y * 2.6, l.x) * 2.3;
  float hang = cvHang(s, q.y);
  float r1 = 1.0 - abs(2.0 * cvN(vec2(l.x * 2.1 + l.y * 1.2, l.y * 0.8 - l.x * 0.5 + q.y) * 1.6) - 1.0), r2 = 1.0 - abs(2.0 * cvN(vec2(l.x * 1.1 - l.y * 2.0, l.y + l.x * 0.7 + q.y * 1.5) * 2.7 + 5.0) - 1.0);
  cvHgt = cvCloth * (hang * side * 0.075 + pow(r1, 4.0) * 0.016 + pow(r2, 5.0) * 0.008 + 0.0011 * cvN(l * 62.0 + q.y * 62.0));
  vec2 a = abs(n.y) > 0.6 ? l : vec2(s, q.y);
  float px = max(length(dFdx(a)), length(dFdy(a))), weave = mix(1.0, 0.82 + 0.36 * mix(cvN(a * vec2(900.0, 120.0)), cvN(a.yx * vec2(900.0, 120.0) + 9.0), step(0.5, fract(a.x * 260.0 + floor(a.y * 520.0) * 0.5))), 1.0 - smoothstep(0.0012, 0.005, px));
  float run = smoothstep(0.52, 0.8, cvN(vec2(s * 7.0, q.y * 0.6 + 3.0))) * side, blot = cvN(l * 1.3 + q.y) * 0.6 + cvN(l * 4.1 - q.y * 3.0) * 0.4;
  vec3 c = diffuseColor.rgb * weave * mix(0.72, 1.22, blot) * (1.0 - 0.4 * run) * (0.5 + 0.5 * mix(1.0, min(1.0, 0.25 + 1.6 * hang), side * low)); // (the folds' own shade)
  c = mix(c, c * vec3(0.4, 0.5, 0.36), (1.0 - smoothstep(0.32, 0.8, q.y + 0.25 * (blot - 0.5))) * 0.85); // damp, and the green that comes with it
  c = mix(c, vec3(0.05, 0.062, 0.03), 0.5 * smoothstep(0.62, 0.86, cvN(l * 9.0 + 3.0) * 0.6 + cvN(l * 27.0) * 0.4) * smoothstep(0.3, 0.9, n.y));
  diffuseColor.rgb = mix(diffuseColor.rgb, c, cvCloth); }`)
      .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
{ vec3 X = dFdx(-vViewPosition), Y = dFdy(-vViewPosition), r1 = cross(Y, normal), r2 = cross(normal, X); float d = dot(X, r1), hx = dFdx(cvHgt), hy = dFdy(cvHgt), far = 1.0 - smoothstep(0.02, 0.06, length(X));
  normal = normalize(abs(d) * normal - sign(d) * (hx * r1 + hy * r2) * far); }`);
  };
  m.customProgramCacheKey = () => "fv-canvas";
}
/** What came down on it since: aspen leaves and spruce needles, where they'd lie. */
function fallen(car) {
  const ray = new THREE.Raycaster(), down = V3(0, -1, 0), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), up = V3(0, 1, 0), C = new THREE.Color(), list = [];
  for (let k = 0; list.length < 170 && k < 420; k++) {
    const a = (hash(k) - 0.5) * 4.6, b = (hash(k + 0.4) - 0.5) * 1.7, ca = Math.cos(TRUCK.ry), sa = Math.sin(TRUCK.ry);
    ray.set(V3(TRUCK.x + ca * a + sa * b, 4, TRUCK.z - sa * a + ca * b), down);
    const h = ray.intersectObject(car, true)[0];
    if (!h || h.point.y < 0.7) continue;
    const n = h.face.normal.clone().transformDirection(h.object.matrixWorld); if (n.y < 0) n.negate();
    if (n.y < 0.72 + 0.2 * hash(k + 0.7)) continue; // (off a slope they slide)
    list.push([h.point, n, k]);
  }
  // an aspen's leaf: round, drawn to a point, on a long thin stalk
  const o = new THREE.Shape(); o.moveTo(0.02, -0.42); o.bezierCurveTo(0.42, -0.5, 0.62, -0.05, 0.36, 0.2); o.quadraticCurveTo(0.16, 0.4, 0, 0.62); o.quadraticCurveTo(-0.16, 0.4, -0.36, 0.2); o.bezierCurveTo(-0.62, -0.05, -0.42, -0.5, -0.02, -0.42); o.lineTo(-0.05, -1.0); o.lineTo(-0.01, -1.0);
  const g = new THREE.ShapeGeometry(o, 5).rotateX(-H), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, 0.35 * Math.abs(p.getX(i)) + 0.2 * p.getZ(i) ** 2);
  g.computeVertexNormals();
  const m = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ roughness: 0.85, side: THREE.DoubleSide, envMapIntensity: 0.025 }), list.length);
  list.forEach(([at, n, k], i) => {
    const needle = k % 5 > 1, s = needle ? 1 : 0.03 + 0.02 * hash(k + 3);
    Q.setFromUnitVectors(up, n).multiply(new THREE.Quaternion().setFromAxisAngle(up, hash(k + 5) * 6.28));
    m.setMatrixAt(i, M.compose(at.clone().addScaledVector(n, 0.003), Q, needle ? V3(0.003, 0.003, 0.01 + 0.012 * hash(k + 4)) : V3(s, s, s * 1.15)));
    m.setColorAt(i, needle ? C.setRGB(0.07, 0.05, 0.028) : C.setHex([0xa08a35, 0x7a5a30, 0x8f7a2c, 0x5c4030][k % 4]));
  });
  m.name = "car leaves"; m.receiveShadow = true; m.userData.passable = true;
  return m;
}

/** A candle's light on one thing beside it: too small for a lamp of its own. */
function glow(m, at) {
  const before = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    before?.(s, r);
    s.uniforms.uWTime = WIND.uWTime;
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vGlow;").replace("#include <project_vertex>", "#include <project_vertex>\nvGlow = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vGlow; uniform float uWTime;").replace("#include <opaque_fragment>", `{ vec3 to = vec3(${at.toArray().map((v) => v.toFixed(3))}) - vGlow, gn = normalize(cross(dFdx(vGlow), dFdy(vGlow))); if (dot(gn, cameraPosition - vGlow) < 0.0) gn = -gn;
  float d2 = dot(to, to) + 0.009; outgoingLight += diffuseColor.rgb * vec3(1.0, 0.52, 0.2) * (0.011 * (0.25 + 0.75 * max(dot(gn, to) / sqrt(d2), 0.0)) / d2 * (0.9 + 0.1 * sin(uWTime * 9.0) * sin(uWTime * 5.3))); }
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => "fv-glow";
}

/** A pole fence along the meadow's railway side, open where the path goes through. */
export function buildFence(P) {
  const out = [], z = 7.7;
  for (const [a, b] of [[-19, -1.1], [2.9, 20]]) {
    const n = Math.round((b - a) / 2.5), at_ = (i) => [a + ((b - a) * i) / n, z + Math.sin(i * 2.1 + a) * 0.12];
    for (let i = 0; i <= n; i++) {
      const [x, zz] = at_(i), top = 1.12 + hash(i + a) * 0.12;
      P.add("logs" + (i % 4), rod(V3(x, -0.1, zz), V3(x + (hash(i) - 0.5) * 0.06, top, zz + (hash(i + 5) - 0.5) * 0.08), 0.065, 8, 0.055));
      if (i === n) break;
      const [x2, z2] = at_(i + 1);
      for (const [k, y] of [0.42, 0.72, 1.0].entries()) {
        const d = (hash(i * 3 + k) - 0.5) * 0.09, e = (hash(i * 3 + k + 50) - 0.5) * 0.09;
        P.add("logs" + ((i + k) % 4), rod(V3(x - 0.16, y + d, zz + 0.075), V3(x2 + 0.16, y + e, z2 + 0.075), 0.042, 7, 0.034));
      }
    }
    out.push(runSolid([a, z + 0.03], [b, z + 0.03], 0.13));
  }
  return out;
}

/** The spruces by the walk: a trunk each, whorls of boughs reaching out and
 *  down, and on every bough a dozen life-size sprays of needles to either side,
 *  photographed (public domain). [x, z, spread, height] each. */
export async function plantNear(scene, P, pines, { light = false } = {}) {
  const base = new URL("./textures/trees/", import.meta.url).href;
  const [map, normalMap] = await Promise.all([leafTexture(base + "twigs.webp", { tiles: 2, cut: 0.3 }), new THREE.TextureLoader().loadAsync(base + "twigs-n.webp")]);
  normalMap.flipY = false; normalMap.needsUpdate = true;
  // a spray: a square card folded a little down its stem, the stem coming in at x 0
  const g = new THREE.PlaneGeometry(1, 1, 1, 2).rotateX(-H).translate(0.5, 0, 0), q = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < q.count; i++) { q.setY(i, -Math.abs(q.getZ(i)) * 0.3); uv.setXY(i, q.getX(i), q.getZ(i) + 0.5); }
  const n = g.attributes.normal;
  for (let i = 0; i < n.count; i++) { const v = V3(0.35, 0.9, q.getZ(i) * 1.1).normalize(); n.setXYZ(i, v.x, v.y, v.z); }
  // a bough's wood, in lengths of the bough: it sags as it goes out
  const w = new THREE.CylinderGeometry(0.0032, 0.0125, 1, 4, 2, true).rotateZ(-H).translate(0.5, 0, 0), wq = w.attributes.position;
  for (let i = 0; i < wq.count; i++) { const f = wq.getX(i); wq.setXYZ(i, f * 0.86, wq.getY(i) - 0.16 * f * f, wq.getZ(i)); }
  const sprays = [], boughs = [];
  pines.forEach(([x, z, r, h], k) => {
    const base = 1.1 + hash(k) * 0.9, step = light ? 0.52 : 0.4;
    P.add("bark" + (k % 4), cyl(0.13 + r * 0.055, 0.03, h, x, 0, z, 14));
    // dead twigs on the trunk under the lowest boughs, and among them
    for (let i = 0; i < 16; i++) {
      const y = 0.5 + hash(k * 61 + i) * 3.2, a = hash(k * 67 + i) * 6.283, l = 0.25 + hash(k * 71 + i) * 0.7;
      P.add("twig" + (i % 4), rod(V3(x, y, z), V3(x + Math.cos(a) * l, y - 0.1 - hash(i + k) * 0.2, z + Math.sin(a) * l), 0.011, 3, 0.003));
    }
    let az = hash(k + 3) * 6.28, i = 0;
    for (let y = base; y < h - 0.15; y += step * (0.8 + hash(k * 31 + i) * 0.4), i++) {
      const t = (y - base) / (h - base), reach = (r * 1.25 * Math.pow(1 - t, 0.8) + 0.35) * (t < 0.08 ? 0.75 : 1), m = t > 0.85 ? 5 : light ? 6 : 7;
      const broken = hash(k * 43 + i) < 0.09; // a whorl the snow took
      az += 0.9;
      for (let j = 0; j < m; j++) {
        const s = k * 991 + i * 17 + j;
        if (hash(s + 11) < (broken ? 0.6 : 0.07)) continue;
        const L = reach * (0.5 + hash(s) * 0.72), A = az + (j / m) * 6.283 + (hash(s + 2) - 0.5) * 0.6, dr = 0.28 - t * 0.75 + (hash(s + 4) - 0.5) * 0.42, y0 = y + (hash(s + 1) - 0.5) * 0.25;
        const ux = Math.cos(A) * Math.cos(dr), uz = -Math.sin(A) * Math.cos(dr), c = Math.max(1, Math.round(L / (light ? 0.44 : 0.29)));
        boughs.push([x, y0, z, A, L, dr, k]);
        for (let e = 0; e <= c; e++) {
          const f = 0.12 + (0.88 * e) / c, d = f * L * 0.86, side = e === c ? 0 : (e % 2 ? 1 : -1) * (0.75 + hash(s + e) * 0.45);
          sprays.push([x + ux * d, y0 - Math.sin(dr) * d - 0.16 * f * f * L, z + uz * d, A + side, (0.62 + hash(s + e + 9) * 0.36) * (1.12 - 0.3 * f) * (light ? 1.3 : 1), dr + 0.12 + (hash(s + e + 3) - 0.5) * 0.5, k, f, hash(s * 1.7 + e)]);
        }
      }
    }
    for (let j = 0; j < 5; j++) sprays.push([x, h - 0.5 + j * 0.03, z, j * 1.26, 0.8, -1.25, k, 0.2, 0]); // the leader
  });
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, "YZX"), S = V3(1, 1, 1), T = V3(0, 0, 0), C = new THREE.Color();
  const stand = (geo, mat, list, name) => {
    const mesh = new THREE.InstancedMesh(geo, mat, list.length), sway = new Float32Array(list.length * 4), leaf = new Float32Array(list.length * 2);
    list.forEach(([x, y, z, az, L, droop, k, f = 0.5, keep = 0], i) => {
      Q.setFromEuler(E.set(0, az, -droop));
      mesh.setMatrixAt(i, M.compose(T.set(x, y, z), Q, S.set(L, L, geo === g ? L * (light ? 0.58 : 0.82) : L))); // (a spray is longer than wide: square ones, few pixels across, read as leaves)
      sway.set([pines[k][0], pines[k][1], hash(k + 90) * 6.283, f], i * 4);
      leaf.set([Math.floor(hash(i + 5) * 4), keep], i * 2);
      if (geo === g) { const v = (0.75 + hash(i) * 0.45) * (0.32 + 0.68 * f); mesh.setColorAt(i, C.setRGB(v, v * (0.96 + hash(i + 7) * 0.08), v * 0.98)); }
    });
    geo.setAttribute("aSway", new THREE.InstancedBufferAttribute(sway, 4));
    geo.setAttribute("aLeaf", new THREE.InstancedBufferAttribute(leaf, 2));
    Object.assign(mesh, { name, castShadow: true, receiveShadow: true });
    mesh.userData.passable = true;
    mesh.computeBoundingSphere();
    scene.add(mesh);
    return mesh;
  };
  // where a point of it is in the wind; far off, half the sprays draw in and
  // the rest grow to cover for them
  const pars = ["#include <common>", `#include <common>\n${WIND_GLSL}\nattribute vec4 aSway; attribute vec2 aLeaf;`];
  const place = (leaves) => ["#include <project_vertex>", `vec4 mvPosition;
  { ${leaves ? "float far = smoothstep(11.0, 30.0, distance(cameraPosition.xz, aSway.xy)); transformed *= mix(1.0 + 0.38 * far, 0.0, smoothstep(0.0, 0.12, far * 0.55 - (1.0 - aLeaf.y)));" : ""}
  vec3 fvP = (instanceMatrix * vec4(transformed, 1.0)).xyz;
  fvP = fvTree(fvP, ${leaves ? "aSway" : "vec4(aSway.xyz, clamp(position.x, 0.0, 1.0))"}, ${leaves ? "position.x" : "0.0"});
  mvPosition = viewMatrix * modelMatrix * vec4(fvP, 1.0); gl_Position = projectionMatrix * mvPosition; }`];
  const tile = ["#include <uv_vertex>", `#include <uv_vertex>
  vec2 fvUv = (vec2(mod(aLeaf.x, 2.0), floor(aLeaf.x * 0.5)) + uv) * 0.5;
#ifdef USE_MAP
  vMapUv = fvUv;
#endif
#ifdef USE_NORMALMAP
  vNormalMapUv = fvUv;
#endif`];
  const m = new THREE.MeshStandardMaterial({ map, normalMap, normalScale: new THREE.Vector2(0.8, -0.8), alphaTest: 0.3, side: THREE.DoubleSide, roughness: 0.8, metalness: 0 });
  m.alphaToCoverage = !light;
  m.envMapIntensity = 0.025;
  m.color.setRGB(0.62, 0.74, 0.7); // (a spruce is bluer and duller than the sapling in the photograph)
  leafy(m, { key: "spruce", uniforms: { uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash }, through: 0.55, tame: 0.9, vertex: [pars, tile, place(true)] });
  const shade = leafy(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.3, side: THREE.DoubleSide }), { key: "spruce-shade", uniforms: { uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash }, vertex: [pars, tile, place(true)] });
  stand(g, m, sprays, "near spruces").customDepthMaterial = shade;
  const wood = leafy(new THREE.MeshStandardMaterial({ color: 0x241d19, roughness: 0.95, metalness: 0 }), { key: "spruce-wood", through: 0.01, tame: 0.9, uniforms: { uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash }, vertex: [pars, place(false)] });
  wood.envMapIntensity = 0.025;
  const limbs = stand(w, wood, boughs, "spruce boughs");
  limbs.castShadow = false;
}
