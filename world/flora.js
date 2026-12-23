// What grows and lies on the ground: scanned plants, roots, stones, stumps and
// fallen trunks (Poly Haven, CC0) at close to their full detail. Every place
// is decided once; what is near him is drawn whole, what is far off drawn
// light, and what is behind him not at all.
import * as THREE from "three";
import { WIND, WIND_GLSL } from "./wind.js";
import { leafy, cutout } from "./foliage.js";
import { photo, slopes } from "./tex.js";
import { hillAt } from "./hill.js";

const hash = (a, b = 0) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
const noise = (x, z) => {
  const X = Math.floor(x), Z = Math.floor(z), f = x - X, g = z - Z, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return (hash(X, Z) * (1 - u) + hash(X + 1, Z) * u) * (1 - v) + (hash(X, Z + 1) * (1 - u) + hash(X + 1, Z + 1) * u) * v;
};
const TILE = 5;

/** All of it. place: { trees, pathAt(x, z) metres from the walk, wornAt,
 *  clearAt, field(x, z) how thick the meadow stands, x0..z1, view(x, z) true
 *  where nothing tall may stand }. Gives { update(camera, inside), solids }. */
export async function buildFlora(scene, { light, place }) {
  const at = (f) => new URL(f, import.meta.url).href, tag = light ? "1" : "";
  const raw = await fetch(at(`./models/flora${tag}.bin`)).then((r) => r.arrayBuffer());
  const hl = new Uint32Array(raw, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, hl))), base = 4 + hl;
  const wind = { uWindG: WIND.uWindG, uWTime: WIND.uWTime, uWash: WIND.uWash };
  /** The stuff of one scan. leaf: thin, cut out, light through it, in the
   *  wind; far: where it has drawn in to nothing. */
  const stuff = async (n, { leaf = false, far = 40, rough = 0.9, relief = 1, normal = n, tint = [1, 1, 1], through = 0.5, limp = 1 } = {}) => {
    const [map, normalMap] = await Promise.all([photo("flora/" + n + tag), photo("flora/" + normal + tag + "-n")]);
    const m = new THREE.MeshStandardMaterial({ map, normalMap, normalScale: new THREE.Vector2(relief, -relief), roughness: rough, metalness: 0, side: leaf ? THREE.DoubleSide : THREE.FrontSide });
    m.envMapIntensity = 0.025;
    m.color.setRGB(...tint);
    if (leaf) m.alphaTest = 0.4, m.alphaToCoverage = !light;
    const uFar = { value: new THREE.Vector2(far * 0.8, far) };
    leafy(m, {
      key: `flora-${leaf ? "leaf" : "solid"}-${limp}`, through: leaf ? through : 0, tame: 0.35, sheen: leaf ? 0.35 : 1, uniforms: { ...wind, uFar },
      vertex: [["#include <common>", `#include <common>\n${WIND_GLSL}\nuniform vec2 uFar;`], ["#include <project_vertex>", `vec4 mvPosition;
  { vec3 o = instanceMatrix[3].xyz; transformed *= 1.0 - smoothstep(uFar.x, uFar.y, distance(o.xz, cameraPosition.xz));
  vec3 q = (instanceMatrix * vec4(transformed, 1.0)).xyz; ${leaf ? `float up = max(q.y - o.y, 0.0), gu = fvGust(o.xz) - fvWash(o.xz) * 0.6, ph = dot(o.xz, vec2(3.1, 5.7));
  q.xz += uWindG.xy * up * up * gu * (${(1.6 * limp).toFixed(2)} + ${(0.8 * limp).toFixed(2)} * sin(uWTime * 2.3 + ph)) + up * gu * ${(0.05 * limp).toFixed(3)} * vec2(sin(uWTime * 7.0 + q.y * 9.0 + ph), cos(uWTime * 6.1 + q.x * 7.0));` : ""}
  mvPosition = viewMatrix * vec4(q, 1.0); gl_Position = projectionMatrix * mvPosition; }`]],
    });
    slopes(m);
    // (one grade over every scan of grass, so none stands out of the field in a colour of its own)
    if (leaf) { const b = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { b(sh, r); sh.fragmentShader = sh.fragmentShader.replace("#include <map_fragment>", "#include <map_fragment>\ndiffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), diffuseColor.rgb, 0.58);"); }; cutout(m, map.image.width); }
    return m;
  };
  const kinds = []; // every piece that is drawn: near and far geometry, stuff, where the copies stand
  const pieces = (name, mat, opt = {}, only = () => true) => head[name].filter((_, i) => only(i)).map((h) => {
    const geo = (i, m) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int16Array(raw, base + h.p, h.n * 4), 4), 3, 0, true));
      g.setAttribute("normal", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int8Array(raw, base + h.q, h.n * 4), 4), 3, 0, true));
      g.setAttribute("uv", new THREE.BufferAttribute(new Uint16Array(raw, base + h.u, h.n * 2), 2, true));
      g.setIndex(new THREE.BufferAttribute(new Uint16Array(raw, base + i, m), 1));
      return g;
    };
    const k = { name, g0: geo(h.i0, h.m0), g1: geo(h.i1, h.m1), mat: Array.isArray(mat) ? mat[h.t ?? 0] : mat, size: h.s, h: h.h, lo: h.lo, spots: [], near: 8, far: 40, shadow: false, ...opt };
    kinds.push(k);
    return k;
  });
  /** What grew on Squall's hillside (bake/thicket.mjs): shrubs, ferns, broad
   *  leaves, seed grasses. Near by a shrub is every leaf and twig of its own. */
  const thicket = async () => {
    const raw = await fetch(at(`./models/thicket${tag}.bin`)).then((r) => r.arrayBuffer()), hl = new Uint32Array(raw, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, hl))), base = 4 + hl;
    const made = async (n, near) => {
      const map = await photo("flora/" + n + tag, { anisotropy: light ? 2 : 8 }), m = new THREE.MeshStandardMaterial({ map, roughness: 0.62, metalness: 0, side: THREE.DoubleSide, vertexColors: true, alphaTest: 0.4, alphaToCoverage: !light });
      m.envMapIntensity = 0.025; near ? m.color.setRGB(0.98, 0.94, 0.72) : m.color.setRGB(1.3, 1.2, 0.95);
      const uFar = { value: new THREE.Vector2(1, 2) };
      leafy(m, {
        key: "thicket" + (near ? 1 : 0), through: 0.75, tame: 0.35, sheen: 0.3, silver: 0.12, uniforms: { ...wind, uFar },
        vertex: [["#include <common>", `#include <common>\n${WIND_GLSL}\nattribute vec4 aFlex; uniform vec2 uFar;`],
        ["#include <color_vertex>", "#include <color_vertex>\n  vColor.rgb *= aFlex.z * 1.25;"],
        ["#include <project_vertex>", `vec4 mvPosition;
  { vec3 o = instanceMatrix[3].xyz; transformed *= 1.0 - smoothstep(uFar.x, uFar.y, distance(o.xz, cameraPosition.xz));
  vec3 q = (instanceMatrix * vec4(transformed, 1.0)).xyz; float f = aFlex.y * 1.25, tall = max(0.25, (q.y - o.y) / max(f, 0.08)), k = f * (0.231 + 0.769 * f), g = fvGust(o.xz) - fvWash(o.xz) * 0.5;
  q += fvBough(q, aFlex.x * 7.854 + dot(o.xz, vec2(3.1, 5.7)), min(tall, 2.2), k, g); q += fvPart(q, cameraPosition, min(tall, 2.2), k);
  mvPosition = viewMatrix * vec4(q, 1.0); gl_Position = projectionMatrix * mvPosition; }`]],
      });
      cutout(m, map.image.width);
      m.userData.uFar = uFar;
      return m;
    };
    const [spray, leaf] = await Promise.all([made("spray"), made("leaf", true)]);
    const geo = (h) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int16Array(raw, base + h.p, h.n * 4), 4), 3, 0, true));
      g.setAttribute("normal", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int8Array(raw, base + h.q, h.n * 4), 4), 3, 0, true));
      g.setAttribute("uv", new THREE.BufferAttribute(new Uint16Array(raw, base + h.u, h.n * 2), 2, true));
      g.setAttribute("color", new THREE.BufferAttribute(new Uint8Array(raw, base + h.c, h.n * 4), 4, true));
      g.setAttribute("aFlex", new THREE.BufferAttribute(new Uint8Array(raw, base + h.f, h.n * 4), 4, true));
      g.setIndex(new THREE.BufferAttribute(new Uint16Array(raw, base + h.i, h.m), 1));
      return g;
    };
    const T = {};
    for (const h of head) {
      const far = (h.name === "shrub" ? 60 : h.low ? 22 : 30) * (light ? 0.8 : 1), a = h.sets[0], b = h.sets[1];
      const cl = (m) => { const c = m.clone(); c.onBeforeCompile = (sh, r) => { m.onBeforeCompile(sh, r); sh.uniforms.uFar = { value: new THREE.Vector2(far * 0.8, far) }; }; c.customProgramCacheKey = m.customProgramCacheKey; return c; };
      const k = { name: "thicket " + h.name, g0: geo(b ?? a), g1: geo(a), mat: cl(h.low ? leaf : spray), size: a.s, h: h.h, spots: [], near: b ? 4.2 : 0, far, reach: far, shadow: h.name === "shrub", kind: h.kind };
      if (b) { // (its own size: brought to that of the light one, which the copies are stood by)
        k.matNear = cl(leaf); const q = k.g0.attributes.position, v = new Float32Array(q.count * 3), s = b.s / a.s;
        for (let i = 0; i < q.count; i++) v[i * 3] = q.getX(i) * s, v[i * 3 + 1] = q.getY(i) * s, v[i * 3 + 2] = q.getZ(i) * s;
        k.g0.setAttribute("position", new THREE.BufferAttribute(v, 3));
      }
      kinds.push(k); (T[h.name] ??= []).push(k);
    }
    return T;
  };
  /** The broadleaf trees (bake/broadleaf.mjs): each its own limbs, sprays of
   *  leaves on them, and near by every leaf singly. All of a tree sways as
   *  one, from the same place in the same wind; its leaves flutter besides. */
  const broadleaves = async () => {
    const raw = await fetch(at(`./models/broadleaf${tag}.bin`)).then((r) => r.arrayBuffer()), hl = new Uint32Array(raw, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, hl))), base = 4 + hl;
    const sway = (leaf) => ({
      uniforms: wind,
      vertex: [["#include <common>", `#include <common>\n${WIND_GLSL}\nattribute vec4 aFlex;`], ["#include <color_vertex>", "#include <color_vertex>\n  vColor.rgb *= aFlex.z * 1.25;"],
        ["#include <project_vertex>", `vec4 mvPosition;
  { vec3 o = instanceMatrix[3].xyz, q = (instanceMatrix * vec4(transformed, 1.0)).xyz; float f = aFlex.y * 1.25, g = fvGust(o.xz) - fvWash(o.xz) * 0.5, beat = dot(o.xz, vec2(3.1, 5.7));
  q += fvBough(q, beat, 1.5, f * (0.231 + 0.769 * f), g) * 0.55;
  ${leaf ? "float ph = aFlex.x * 7.854 + beat, fl = uWTime * (5.0 + 3.0 * aFlex.x) + ph; q += vec3(sin(fl), 0.7 * sin(fl * 1.31 + 1.0), cos(fl * 0.83)) * aFlex.w * 1.25 * (0.006 + 0.022 * g);" : ""}
  mvPosition = viewMatrix * vec4(q, 1.0); gl_Position = projectionMatrix * mvPosition; }`]],
    });
    const leaves = async (n, tint, key) => {
      const map = await photo("flora/" + n + tag, { anisotropy: light ? 2 : 8 }), m = new THREE.MeshStandardMaterial({ map, roughness: 0.62, metalness: 0, side: THREE.DoubleSide, vertexColors: true, alphaTest: 0.4, alphaToCoverage: !light });
      m.envMapIntensity = 0.025; m.color.setRGB(...tint);
      leafy(m, { key: "crown" + key, through: 0.7, tame: 0.35, sheen: 0.3, silver: 0.05, ...sway(true) });
      cutout(m, map.image.width);
      return m;
    };
    const barkOf = async () => {
      const turn = (t) => { const c = t.clone(); c.wrapS = c.wrapT = THREE.RepeatWrapping; c.repeat.set(16, 16); return c; }, [map, normalMap] = (await Promise.all([photo("pbr/bark-c" + tag), photo("pbr/bark-n" + tag)])).map(turn);
      const m = new THREE.MeshStandardMaterial({ map, normalMap, normalScale: new THREE.Vector2(1.3, -1.3), roughness: 0.95, metalness: 0, vertexColors: true });
      m.envMapIntensity = 0.025; m.color.setRGB(0.5, 0.52, 0.54);
      leafy(m, { key: "crown wood", through: 0, tame: 0.35, sheen: 1, ...sway(false) });
      slopes(m);
      return m;
    };
    const mats = Object.fromEntries(await Promise.all([leaves("spray", [1.05, 1, 0.8], 0).then((m) => ["spray", m]), barkOf().then((m) => ["wood", m]), ...(light ? [] : [leaves("leaf", [0.85, 0.82, 0.66], 1).then((m) => ["tips", m])])]));
    const geo = (h) => {
      const g = new THREE.BufferGeometry(), inter = (T, o) => new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new T(raw, base + o, h.n * 4), 4), 3, 0, true);
      g.setAttribute("position", inter(Int16Array, h.p)); g.setAttribute("normal", inter(Int8Array, h.q));
      g.setAttribute("uv", new THREE.BufferAttribute(new Uint16Array(raw, base + h.u, h.n * 2), 2, true));
      g.setAttribute("color", new THREE.BufferAttribute(new Uint8Array(raw, base + h.c, h.n * 4), 4, true));
      g.setAttribute("aFlex", new THREE.BufferAttribute(new Uint8Array(raw, base + h.f, h.n * 4), 4, true));
      g.setIndex(new THREE.BufferAttribute(new Uint16Array(raw, base + h.i, h.m), 1));
      return g;
    };
    return head.map((e) => Object.entries(e.parts).map(([part, L]) => {
      const g = L.map(geo), far = part === "tips" ? 17 : light ? 70 : 130, k = { name: "thicket tree " + part, part, g0: g[0], g1: g[1] ?? g[0], mat: mats[part], size: e.size, h: e.h, spots: [], near: g[1] ? 17 : 0, far, reach: far, shadow: part !== "tips" };
      kinds.push(k); return k;
    }));
  };
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, "YXZ"), S = new THREE.Vector3(), T = new THREE.Vector3(), C = new THREE.Color();
  let dice = 1;
  const R = () => hash(dice++, 3.7), pick = (a) => a[Math.floor(R() * a.length)];
  /** One more of kind k at (x, z): scale, sunk that share of its height in the
   *  ground, tilted by lean, its shade and hue moved by tone. */
  const stand = (k, x, z, s, { sink = 0, lean = 0.06, ry = R() * 6.283, tone = 0.15, col = null, y = 0 } = {}) => {
    E.set((R() - 0.5) * 2 * lean, ry, (R() - 0.5) * 2 * lean);
    const m = k.size * s, v = 1 + (R() - 0.5) * 2 * tone;
    M.compose(T.set(x, y + hillAt(x, z) - sink * k.h * s, z), Q.setFromEuler(E), S.set(m, m, m));
    k.spots.push({ x, z, m: M.toArray(), c: col ? [col[0] * v, col[1] * v, col[2] * v] : [v, v, v * (0.96 + R() * 0.08)] });
  };
  const F = light ? 0.6 : 1; // how far things are drawn
  const need = ["turf", "blade", "fern", "dock", "nettle", "willow", "rockA", "rockB", "trunk", "stump", "stumpB", "logA", "logB", "branch", "bark", "rootball"];
  const [turf, green, blade, fern, dock, nettle, willow, rockA, rockB, trunk, stump, stumpB, logA, logB, branch, bark, ball, rA, rB, cA, cB] = await Promise.all([
    stuff("turf", { leaf: true, far: 17 * F, tint: [0.56, 0.56, 0.52] }), stuff(light ? "turf" : "turfg", { leaf: true, normal: "turf", far: 22 * F, tint: [0.5, 0.56, 0.42] }), stuff("blade", { leaf: true, far: 17 * F, tint: [0.5, 0.52, 0.47] }),
    stuff("fern", { leaf: true, far: 42 * F, tint: [0.62, 0.68, 0.5], limp: 0.6 }), light ? null : stuff("dock", { leaf: true, far: 15 * F, tint: [0.62, 0.62, 0.5], limp: 0.4 }), light ? null : stuff("nettle", { leaf: true, far: 20 * F, tint: [0.42, 0.46, 0.34] }), stuff("willow", { leaf: true, far: 48 * F, tint: [0.62, 0.66, 0.56], limp: 0.35 }),
    stuff("rockA", { far: 60 * F, tint: [0.5, 0.63, 0.82] }), stuff("rockB", { far: 50 * F, tint: [0.58, 0.68, 0.82] }), stuff("trunk", { far: 60 * F, tint: [0.42, 0.52, 0.6] }), stuff("stump", { far: 50 * F, tint: [0.62, 0.64, 0.62] }), stuff("stumpB", { far: 50 * F, tint: [0.8, 0.82, 0.8] }), stuff("logA", { far: 60 * F }), stuff("logB", { far: 60 * F, tint: [0.75, 0.78, 0.76] }), stuff("branch", { far: 26 * F }), stuff("bark", { far: 13 * F }), stuff("rootball", { far: 60 * F, tint: [0.42, 0.48, 0.52] }),
    stuff("roots-0", { far: 34 * F }), stuff("roots-1", { far: 34 * F }), stuff("cliffA", { far: 90, tint: [0.42, 0.5, 0.62] }), light ? null : stuff("cliffB", { far: 90, tint: [0.4, 0.48, 0.62] }),
  ]);
  const [G, BROAD] = await Promise.all([thicket(), broadleaves()]);
  const K = {
    tall: pieces("tall", turf, { near: 5 }), mid: pieces("mid", turf, { near: 4.5 }), sod: pieces("turf", turf, { near: 4 }, light ? (i) => i === 0 : undefined), blade: pieces("blade", blade, { near: 4.5 }, light ? (i) => i > 1 : undefined),
    gtall: pieces("tall", green, { near: 5 }, light ? (i) => i === 0 : undefined), gmid: pieces("mid", green, { near: 4.5 }, light ? (i) => i === 0 : undefined),
    fern: pieces("fern", fern, { near: 9 }), dock: light ? G.dock : pieces("dock", dock, { near: 5 }), nettle: light ? G.nettle : pieces("nettle", nettle, { near: 6 }) /* (a phone has the grown ones only) */, willow: pieces("willow", willow, { near: 10 }, light ? (i) => i < 2 : undefined),
    rockA: pieces("rockA", rockA, { near: 12, shadow: true }), rockB: pieces("rockB", rockB, { near: 9, shadow: true }, light ? (i) => i < 4 : undefined),
    trunk: pieces("trunk", trunk, { near: 16, shadow: true }), stump: pieces("stump", stump, { near: 14, shadow: true }), stumpB: pieces("stumpB", stumpB, { near: 14, shadow: true }), logs: [...pieces("logA", logA, { near: 14, shadow: true }), ...pieces("logB", logB, { near: 14, shadow: true })], branch: pieces("branch", branch, { near: 7 }), bark: pieces("bark", bark, { near: 5 }), ball: pieces("rootball", ball, { near: 18, shadow: true }),
    roots: pieces("roots", [rA, rB], { near: 9 }), cliff: [...pieces("cliffA", cA, { near: 26, shadow: true }), ...(light ? [] : pieces("cliffB", cB, { near: 22, shadow: true }))],
  };
  const { trees, x0, x1, z0, z1, clearAt, pathAt, field, view, big } = place;
  const underAt = (x, z) => { let u = 0; for (const [tx, tz, r] of trees) u = Math.max(u, 1 - Math.max(0, Math.hypot(x - tx, z - tz) - r * 0.5) / (r * 0.9)); return Math.max(0, u); };
  // the meadow: tussocks of three grasses, thick in drifts, cured to straw in
  // the open, greener toward the trees and wherever the ground lies wet
  const step = light ? 0.62 : 0.36;
  for (let z = -6; z < z1 - 1; z += step) for (let x = -21; x < 21; x += step) {
    const px = x + (R() - 0.5) * step, pz = z + (R() - 0.5) * step, d = pathAt(px, pz);
    if (d > (light ? 7 : 13) || !clearAt(px, pz)) continue;
    const u = underAt(px, pz), f = field(px, pz), wet = noise(px * 0.21 + 40, pz * 0.21), drift = noise(px * 0.55 + 7, pz * 0.55 + 2);
    if (R() > f * (0.25 + 0.75 * drift) * (1 - 0.8 * u) * (d < 1 ? 0.75 : 1) * (d > 9 ? 0.6 : 1)) continue;
    const g = wet > 0.6 || u > 0.15, r = R(), edge = d < 0.95;
    const k = edge ? pick(g ? K.gmid : R() < 0.6 ? K.mid : K.sod) : g ? pick(r < 0.55 ? K.gtall : K.gmid) : r < 0.42 ? pick(K.tall) : r < 0.62 ? pick(K.mid) : r < 0.74 ? pick(K.sod) : pick(K.blade);
    stand(k, px, pz, (edge ? 0.6 : 0.95) + R() * 0.7, { lean: 0.12, tone: 0.28, col: g ? [0.95, 1, 0.9] : [1.05, 0.98, 0.9] });
  }
  // leaves lying broad in it, along the trodden edge most of all
  for (let i = 0; i < (light ? 90 : 260); i++) {
    const x = -14 + R() * 28, z = -2 + R() * (z1 - 1), d = pathAt(x, z);
    if (!clearAt(x, z) || d > 6 || R() > 1.1 - d / 6) continue;
    stand(pick(K.dock), x, z, (0.8 + R() * 0.9) * (light ? 0.34 : 1), { lean: 0.05, tone: 0.25 });
    if (R() < 0.3) stand(pick(K.nettle), x + R() * 0.6 - 0.3, z + R() * 0.6 - 0.3, (0.9 + R() * 0.8) * (light ? 1.6 : 1), { tone: 0.25 });
  }
  // the woods' floor: ferns in beds, not one by one
  for (let i = 0; i < (light ? 1300 : 3400); i++) {
    const x = x0 + R() * (x1 - x0), z = z0 + R() * (z1 - z0), u = underAt(x, z), d = pathAt(x, z), wood = Math.max(u, Math.min(1, Math.max(0, (Math.hypot(x, z - 6) - 15) / 7)));
    if (!clearAt(x, z) || d < 1.15) continue;
    const bed = noise(x * 0.3 + 11, z * 0.3 + 5);
    if (R() > wood * Math.min(1, Math.max(0, (bed - 0.42) / 0.2))) continue;
    stand(pick(K.fern), x, z, 0.75 + R() * 0.85, { tone: 0.25, lean: 0.08, col: R() < 0.14 ? [1.12, 0.96, 0.7] : [1, 1, 1] });
    if (R() < 0.35) stand(pick(K.gtall), x + R() - 0.5, z + R() - 0.5, 1 + R() * 0.7, { tone: 0.3 });
  }
  // willow scrub at the wood's edge, in twos and threes
  for (let i = 0, n = 0; i < 900 && n < (light ? 16 : 46); i++) {
    const x = x0 + R() * (x1 - x0), z = z0 + R() * (z1 - z0), c = Math.hypot(x, z - 6);
    if (!clearAt(x, z) || view(x, z) || c < 11 || c > 36 || pathAt(x, z) < 3.4 || noise(x * 0.16 + 3, z * 0.16) < 0.45) continue;
    for (let j = 0; j < 1 + R() * 2; j++) stand(pick(K.willow), x + (R() - 0.5) * 2.4 * j, z + (R() - 0.5) * 2.4 * j, 0.7 + R() * 0.9, { tone: 0.2, sink: 0.03 });
    n++;
  }
  // every trunk's roots, bark shed round it, dead branches under it
  trees.forEach(([tx, tz], i) => {
    const a0 = hash(i, 5) * 6.283, s = 1.05 + hash(i, 6) * 0.35;
    for (let j = 0; j < 2; j++) { const a = a0 + j * 3.1 + (R() - 0.5) * 0.5; if (clearAt(tx + Math.cos(a) * 0.75, tz + Math.sin(a) * 0.75, 0.2)) stand(K.roots[(i + j) % K.roots.length], tx + Math.cos(a) * 0.72, tz + Math.sin(a) * 0.72, s, { ry: -a, lean: 0.01, tone: 0.1, sink: 0.25 }); }
    for (let j = 0; j < (light ? 3 : 9); j++) { const a = R() * 6.283, d = 0.35 + R() * R() * 2.2, x = tx + Math.cos(a) * d, z = tz + Math.sin(a) * d; if (clearAt(x, z)) stand(pick(K.bark), x, z, 0.5 + R() * 0.5, { lean: 0.15, sink: 0.2 }); }
    for (let j = 0; j < (light ? 4 : 8); j++) { const a = R() * 6.283, d = 0.8 + R() * 3.6, x = tx + Math.cos(a) * d, z = tz + Math.sin(a) * d; if (clearAt(x, z)) stand(pick(K.branch), x, z, 0.8 + R() * 0.9, { lean: 0.05, sink: 0.1 }); }
  });
  // stones: a big one half sunk with its smaller ones round it
  const solids = [], hold = (x, z, r, h) => solids.push({ x, z, r, h });
  for (const [x, z, s, i, ry] of big.rocks) {
    const k = K.rockA[i % K.rockA.length];
    stand(k, x, z, s, { sink: 0.34, lean: 0.08, ry, tone: 0.08 }); hold(x, z, k.size * s * 0.62, k.h * s);
    for (let j = 0; j < 4; j++) { const a = R() * 6.283, d = k.size * s * (0.75 + R() * 0.7), X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d; if (clearAt(X, Z)) stand(pick(K.rockB), X, Z, 0.16 + R() * 0.28, { sink: 0.3, lean: 0.4 }); }
  }
  for (let i = 0; i < (light ? 40 : 120); i++) {
    const x = x0 * 0.7 + R() * (x1 - x0) * 0.7, z = z0 * 0.6 + R() * (z1 - z0 * 0.6), d = pathAt(x, z);
    if (clearAt(x, z) && d > 0.9) stand(pick(K.rockB), x, z, (d < 3 ? 0.08 : 0.13) + R() * R() * 0.34, { sink: 0.28 + R() * 0.15, lean: 0.4, tone: 0.2 });
  }
  // the broadleaf trees: every part of one stands on the same spot, turned the same way
  for (const [x, z, s, i, ry, col] of big.broad) {
    for (const k of BROAD[i % BROAD.length]) stand(k, x, z, s, { ry, lean: 0, tone: 0, sink: 0.004, col: k.part === "wood" ? [1, 1, 1] : col });
    hold(x, z, 0.26 * s, 3);
  }
  // the hill's own rock, breaking out of the slope: the face to the yard, its
  // back in the hill, small stones come off it lying at its foot
  for (const [x, z, s, i, ry, sink] of big.cliffs) {
    const k = K.cliff[i % K.cliff.length], fx = Math.sin(ry), fz = Math.cos(ry);
    stand(k, x, z, s, { ry, sink, lean: 0.02, tone: 0.04 });
    for (let j = -1; j < 2; j++) hold(x + fz * j * 1.4 * s - fx * 0.6, z - fx * j * 1.4 * s - fz * 0.6, 1.1 * s, 2);
    for (let j = 0; j < (light ? 5 : 14); j++) { const a = (R() - 0.5) * 5.2 * s, d = 0.4 + R() * R() * 2.6, X = x + fz * a + fx * d, Z = z - fx * a + fz * d; if (clearAt(X, Z)) stand(pick(K.rockB), X, Z, 0.12 + R() * R() * 0.5, { sink: 0.25, lean: 0.4, tone: 0.15 }); }
  }
  for (const [x, z, s, ry] of big.trunks) stand(K.trunk[0], x, z, s, { ry, sink: 0.1, lean: 0.015, tone: 0.05 }), hold(x, z, 0.5 * s, 0.7);
  for (const [x, z, s, i] of big.stumps) stand((i ? K.stumpB : K.stump)[0], x, z, s, { sink: 0.08, lean: 0.03, tone: 0.05 }), hold(x, z, 0.42 * s, 0.4);
  for (const [x, z, s, i, ry] of big.logs) { stand(K.logs[i], x, z, s, { ry, sink: 0.12, lean: 0.02, tone: 0.05 }); for (let j = -1; j < 2; j++) hold(x + (i ? Math.cos(ry) : Math.sin(ry)) * j * (i ? 0.6 : 1) * s, z + (i ? -Math.sin(ry) : Math.cos(ry)) * j * (i ? 0.6 : 1) * s, 0.42 * s, 0.5); }
  for (const [x, z, s, ry] of big.balls) stand(K.ball[0], x, z, s, { ry, sink: 0.05, lean: 0, tone: 0.05 }), hold(x, z, 1.2 * s, 1.4);

  // thickets: shrubs grown together where the woods begin and in the lee of
  // every big thing that lies about, small ones at the skirts of tall ones,
  // ferns and broad leaves in their shade. The way to walk stays open, and so
  // does what he is meant to see
  const skirt = (x, z, r, n) => { for (let j = 0; j < n; j++) { const a = R() * 6.283, d = r * (0.55 + R() * 0.75), X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d; if (!clearAt(X, Z) || pathAt(X, Z) < 0.95) continue; const q = R(); stand(pick(q < 0.34 ? G.fern : q < 0.54 ? G.jag : q < 0.72 ? G.dock : q < 0.86 ? G.nettle : G.tuft), X, Z, (q < 0.34 ? 0.45 : 0.75) + R() * 0.45, { tone: 0.24, lean: 0.1, col: R() < 0.3 ? [1.08, 0.94, 0.7] : [1, 1, 1] }); } };
  const bush = (x, z, most, n = 1) => {
    for (let j = 0; j < n; j++) {
      const a = R() * 6.283, d = j ? 0.5 + R() * 0.9 : 0, X = x + Math.cos(a) * d, Z = z + Math.sin(a) * d;
      const fits = G.shrub.filter((k) => k.h * 1.1 < most * (j ? 0.75 : 1)); if (!fits.length || !clearAt(X, Z, 0.25) || pathAt(X, Z) < 1.1 + most * 0.35) continue;
      const k = pick(fits), s = 0.82 + R() * 0.38;
      stand(k, X, Z, s, { tone: 0.16, lean: 0.07, col: [0.94 + R() * 0.12, 1, 0.9 + R() * 0.16] });
      skirt(X, Z, k.h * s * 0.75, light ? 1 : 3);
    }
  };
  for (const [x, z, s] of big.rocks) for (let j = 0; j < 3; j++) { const a = R() * 6.283; bush(x + Math.cos(a) * 1.15 * s, z + Math.sin(a) * 1.15 * s, view(x, z) ? 0.85 : 1.6, 1); skirt(x, z, 1.05 * s, light ? 2 : 5); }
  for (const [x, z, s, , ry] of big.cliffs) for (let j = 0; j < (light ? 4 : 9); j++) { const a = (R() - 0.5) * 5.6 * s, d = 0.6 + R() * 1.2, X = x + Math.cos(ry) * a + Math.sin(ry) * d, Z = z - Math.sin(ry) * a + Math.cos(ry) * d; if (R() < 0.45) bush(X, Z, 1.3, 1); else skirt(X, Z, 0.4, 2); }
  for (const [x, z, s] of [...big.stumps, ...big.balls]) { bush(x + 0.7 * s, z - 0.5 * s, 1.2, 1); skirt(x, z, 0.9 * s, light ? 3 : 7); }
  for (const [x, z, s, ry] of big.trunks) for (let j = -2; j < 3; j++) { const X = x + Math.cos(ry) * j * 0.8 * s, Z = z - Math.sin(ry) * j * 0.8 * s; skirt(X, Z, 0.7, light ? 1 : 4); if (R() < 0.4) bush(X + (R() - 0.5) * 1.6, Z + (R() - 0.5) * 1.6, 1.3, 1); }
  for (let i = 0, n = 0; i < 2600 && n < (light ? 170 : 230); i++) {
    const x = x0 * 0.95 + R() * (x1 - x0) * 0.95, z = z0 * 0.95 + R() * (z1 - z0 * 0.95), c = Math.hypot(x, z - 7), low = view(x, z), edge = Math.min(1, Math.max(0, (c - 8.5) / 5)) * (1 - 0.55 * Math.min(1, Math.max(0, (c - 20) / 12)));
    if (!clearAt(x, z, 0.3) || pathAt(x, z) < 1.9) continue;
    const grove = noise(x * 0.17 + 21, z * 0.17 + 9), gap = noise(x * 0.5 + 4, z * 0.5 + 31);
    if (R() > (low ? 0.018 : edge) * Math.min(1, Math.max(0, (grove - 0.36) / 0.22)) * (0.45 + 0.55 * gap)) continue;
    bush(x, z, low ? 0.72 : c < 12 ? 1.1 : 0.8 + 1.3 * Math.min(1, R() + 0.35), low ? 1 : 1 + Math.floor(R() * 2.4)); n++;
  }
  // seed grass standing over the rest in drifts
  for (let i = 0; i < (light ? 1500 : 2600); i++) {
    const x = -20 + R() * 40, z = -5 + R() * (z1 + 3), d = pathAt(x, z);
    if (!clearAt(x, z) || d < 0.7 || d > (light ? 8 : 15)) continue;
    const drift = noise(x * 0.33 + 60, z * 0.33 + 14);
    if (R() > field(x, z) * Math.min(1, Math.max(0, (drift - 0.42) / 0.25))) continue;
    stand(pick(G.tuft), x, z, 0.7 + R() * 0.55, { tone: 0.24, lean: 0.12, col: R() < 0.55 ? [1.12, 1, 0.78] : [0.92, 1, 0.86] });
  }

  // drawn: two meshes to a kind, near and far, filled again as he moves
  for (const k of kinds) {
    if (!k.spots.length) continue;
    const n = k.spots.length, mesh = (g, mat = k.mat) => {
      const m = new THREE.InstancedMesh(g, mat, n);
      m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
      Object.assign(m, { name: "flora " + k.name, frustumCulled: false, receiveShadow: true, castShadow: k.shadow, count: 0 });
      m.userData.passable = true; scene.add(m);
      return m;
    };
    k.reach = k.mat.userData.far ?? k.far;
    k.a = mesh(k.g0, k.matNear); k.b = mesh(k.g1);
    k.tiles = new Map();
    for (const s of k.spots) { const key = Math.floor(s.x / TILE) * 1000 + Math.floor(s.z / TILE); let t = k.tiles.get(key); if (!t) k.tiles.set(key, (t = { x: (Math.floor(s.x / TILE) + 0.5) * TILE, z: (Math.floor(s.z / TILE) + 0.5) * TILE, list: [] })); t.list.push(s); }
  }
  const put = (mesh, i, s) => { mesh.instanceMatrix.array.set(s.m, i * 16); mesh.instanceColor.array.set(s.c, i * 3); };
  const done = (mesh, n) => { mesh.count = n; mesh.visible = n > 0; if (!n) return; for (const [a, w] of [[mesh.instanceMatrix, 16], [mesh.instanceColor, 3]]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * w); a.needsUpdate = true; } };
  // (to begin with every one of them stands, light: that is what the moon's
  //  shadow, drawn once, is drawn from)
  for (const k of kinds) if (k.b) { k.spots.forEach((s, i) => put(k.b, i, s)); done(k.b, k.spots.length); done(k.a, 0); }
  const last = new THREE.Vector4(1e9), fwd = new THREE.Vector3();
  let warm = 4;
  const reach = new Map(kinds.map((k) => [k, ({ turf: 17, tall: k.mat === green ? 22 : 17, mid: k.mat === green ? 22 : 17, blade: 17, fern: 42, dock: 15, nettle: 20, willow: 48, branch: 26, bark: 13, roots: 34 }[k.name] ?? (k.name.startsWith("thicket") ? k.far / F : 60)) * F]));
  // how dark each kind makes the ground it stands on (tufts.js)
  const DARK = (k) => (/^(rock|cliff|trunk|stump|log|rootball)/.test(k.name) ? [0.62, 0.95] : k.name === "thicket shrub" ? [0.5, 0.8] : k.name === "willow" ? [0.42, 0.7] : /fern/.test(k.name) ? [0.5, 0.6] : /^thicket tree/.test(k.name) ? (k.part === "wood" ? [0.13, 1] : null) : [0.45, 0.5]);
  return {
    solids,
    /** Calls put(x, z, reach, how dark) for each thing within r of (x, z). */
    each(x, z, r, put) {
      for (const k of kinds) { const d = k.spots.length ? DARK(k) : null; if (d) for (const t of k.tiles.values()) if (Math.hypot(t.x - x, t.z - z) < r + TILE * 0.71) for (const s of t.list) if (Math.hypot(s.x - x, s.z - z) < r) put(s.x, s.z, Math.min(2.2, Math.max(0.12, k.h * Math.hypot(s.m[0], s.m[1], s.m[2]) / k.size * d[0])), d[1]); }
    },
    update(camera, inside) {
      if (warm > 0) return void warm--;
      camera.getWorldDirection(fwd);
      const l = Math.hypot(fwd.x, fwd.z), dx = fwd.x / (l || 1), dz = fwd.z / (l || 1), px = camera.position.x, pz = camera.position.z;
      if (Math.hypot(px - last.x, pz - last.y) < 0.5 && dx * last.z + dz * last.w > 0.985) return;
      last.set(px, pz, dx, dz);
      // (looking steeply down, all round him is seen)
      const wide = l < 0.55 ? -1 : Math.cos(Math.min(1.5, Math.atan(Math.tan((camera.fov * Math.PI) / 360) * camera.aspect) + 0.3));
      for (const k of kinds) {
        if (!k.a) continue;
        let a = 0, b = 0;
        const R = reach.get(k), near = inside ? 0 : k.near * (light ? 0.6 : 1);
        for (const t of k.tiles.values()) {
          const x = t.x - px, z = t.z - pz, d = Math.hypot(x, z);
          if (d > R + TILE * 0.71) continue;
          if (d > TILE * 1.2 && (x * dx + z * dz) / d < wide - (TILE * 0.75) / d) continue;
          for (const s of t.list) { const e = (s.x - px) ** 2 + (s.z - pz) ** 2; if (e > R * R) continue; if (e < near * near) put(k.a, a++, s); else put(k.b, b++, s); }
        }
        done(k.a, a); done(k.b, b);
      }
    },
  };
}
