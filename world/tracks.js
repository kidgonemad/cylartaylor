// Cylar Taylor's cabin (kidgonemad/cylartaylor): the track. Hewn sleepers,
// tie plates, cut spikes, rail in lengths with its joint bars, broken stone
// and the planks of the crossing, all modelled, worn and baked in Blender
// (bake/blend/tracks.py) and laid here, each with its own sink, turn and tone.
// The loose stones were let down one on the other (models/stones.bin); the
// bed under them wears a picture of the same stones heaped the same way.
import * as THREE from "three";
import { FINE, photo } from "./tex.js";
import { built, wear } from "./built.js";

const Z = 10.2, HALF = 0.7535, PITCH = 0.62, FIRST = -59.7, FOOT = 0.158; // (rail head 0.137 above its foot: 0.295)
const rnd = (i) => { const s = Math.sin(i * 78.233 + 4.1) * 43758.5453; return s - Math.floor(s); };
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3(1, 1, 1);
const pose = (x, y, z, ry = 0, rx = 0, rz = 0, sx = 1) => new THREE.Matrix4().compose(P.set(x, y, z), Q.setFromEuler(E.set(rx, ry, rz, "YXZ")), S.set(sx, 1, 1));

/** Many copies as one mesh: list of [geometry, matrix, tone r, g, b (1: as it is)]. */
function laid(name, list, material, shadow) {
  let v = 0, t = 0;
  for (const [g] of list) (v += g.attributes.position.count), (t += g.index.count);
  const p = new Float32Array(v * 3), n = new Int8Array(v * 4), u = new Uint16Array(v * 2), c = new Uint8Array(v * 4), ix = new Uint32Array(t);
  v = t = 0;
  for (const [g, m, r = 1, gr = r, b = r] of list) {
    const e = m.elements, a = g.attributes.position.array, w = g.attributes.normal.array, q = g.attributes.uv.array, k = g.index.array, N = a.length / 3, back = m.determinant() < 0;
    for (let i = 0; i < N; i++) {
      const o = v + i, x = a[i * 3], y = a[i * 3 + 1], z = a[i * 3 + 2], f = w[i * 3], h = w[i * 3 + 1], l = w[i * 3 + 2];
      for (let d = 0; d < 3; d++) p[o * 3 + d] = e[d] * x + e[4 + d] * y + e[8 + d] * z + e[12 + d];
      const X = e[0] * f + e[4] * h + e[8] * l, Y = e[1] * f + e[5] * h + e[9] * l, T = e[2] * f + e[6] * h + e[10] * l, s = 127 / Math.hypot(X, Y, T);
      n[o * 4] = X * s; n[o * 4 + 1] = Y * s; n[o * 4 + 2] = T * s;
      u[o * 2] = q[i * 2] * 65535; u[o * 2 + 1] = q[i * 2 + 1] * 65535;
      c[o * 4] = Math.min(255, r * 160); c[o * 4 + 1] = Math.min(255, gr * 160); c[o * 4 + 2] = Math.min(255, b * 160); c[o * 4 + 3] = 255;
    }
    for (let i = 0; i < k.length; i += 3) { ix[t++] = v + k[i]; ix[t++] = v + k[i + (back ? 2 : 1)]; ix[t++] = v + k[i + (back ? 1 : 2)]; }
    v += N;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(p, 3)); g.setAttribute("normal", new THREE.BufferAttribute(n, 4, true)); g.setAttribute("uv", new THREE.BufferAttribute(u, 2, true)); g.setAttribute("color", new THREE.BufferAttribute(c, 4, true)); g.setIndex(new THREE.BufferAttribute(ix, 1));
  const o = new THREE.Mesh(g, material);
  o.name = name; o.castShadow = shadow; o.receiveShadow = true;
  return o;
}

const GLSL = /* glsl */ `
varying vec3 vTrack;
float tkH(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float tkN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(tkH(i), tkH(i + vec2(1.0, 0.0)), f.x), mix(tkH(i + vec2(0.0, 1.0)), tkH(i + 1.0), f.x), f.y); }
// what the trains have dropped: rust off the rails and the brakes, oil down the middle, the feet's earth at the crossing
vec3 tkStain(vec3 c, vec3 p) {
  float z = p.z - ${Z.toFixed(2)}, d = abs(abs(z) - ${HALF}), n = tkN(p.xz * vec2(1.7, 4.0)), l = dot(c, vec3(0.3, 0.55, 0.15));
  c = mix(c, l * vec3(1.18, 0.72, 0.48), (0.35 + 0.55 * n) * exp(-d * d / 0.035));
  c *= 1.0 - (0.28 + 0.3 * n) * exp(-z * z / 0.12);
  float walk = smoothstep(-0.3, 0.2, p.x) * smoothstep(2.9, 2.4, p.x) * smoothstep(1.2, 1.4, abs(z));
  // (fines and earth washed in between, in broad patches, everywhere a little)
  float broad = tkN(p.xz * vec2(0.55, 1.3) + 7.0), low = 1.0 - smoothstep(0.02, 0.13, l);
  c *= 0.72 + 0.56 * broad;
  return mix(c, vec3(0.05, 0.041, 0.031) * (0.6 + 0.8 * tkN(p.xz * 40.0)), max(walk * (0.45 + 0.5 * low), 0.7 * low * smoothstep(0.55, 0.8, tkN(p.xz * 1.1 + 3.0))));
}`;
const placed = (m, key, run) => { // (every one of them knows where in the world it is)
  const before = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    before?.(sh, r);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vTrack;").replace("#include <project_vertex>", "#include <project_vertex>\nvTrack = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + GLSL);
    run(sh);
  };
  m.customProgramCacheKey = () => "track-" + key;
};
const tones = (m) => { m.vertexColors = true; };

// a rail's head: brown at its sides, a band worn bright and scored by the wheels
const HEAD = (sh) => {
  sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nfloat tkWorn = 0.0;")
    .replace("#include <color_fragment>", `#include <color_fragment>
{ float dz = (abs(vTrack.z - ${Z.toFixed(2)}) - ${HALF}), at = dz + 0.004 + 0.007 * (tkN(vec2(vTrack.x * 1.3, sign(vTrack.z - ${Z.toFixed(2)}) * 7.0)) - 0.5), fp = fwidth(vTrack.z);
  float top = smoothstep(0.286, 0.2915, vTrack.y) * step(abs(dz), 0.036);
  tkWorn = top * (1.0 - smoothstep(0.018, 0.0265, abs(at) + 0.007 * (tkN(vec2(vTrack.x * 34.0, vTrack.z * 220.0)) - 0.5)));
  float score = mix(0.5, tkN(vec2(vTrack.x * 1.6, vTrack.z * 1100.0)), 1.0 - smoothstep(0.0008, 0.003, fp)), pit = tkN(vec2(vTrack.x * 60.0, vTrack.z * 260.0));
  diffuseColor.rgb = mix(diffuseColor.rgb * (1.0 + 0.5 * top), vec3(0.37, 0.355, 0.335) * (0.62 + 0.55 * score) * (0.75 + 0.45 * tkN(vec2(vTrack.x * 0.9, vTrack.z * 90.0))) * (1.0 - 0.35 * smoothstep(0.72, 0.85, pit)), tkWorn); }`)
    .replace("#include <metalnessmap_fragment>", "#include <metalnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.4 + 0.16 * tkN(vec2(vTrack.x * 5.0, vTrack.z * 300.0)), tkWorn); metalnessFactor = mix(metalnessFactor, 0.8, tkWorn);");
};

/** The bed: the heaped stones' picture laid flat in two turned cuts, whichever stands higher on top, so that no tile shows. */
async function bedMaterial() {
  const tag = FINE ? "" : "1", o = { wrap: true, anisotropy: FINE ? 16 : 6 }, [c, n] = await Promise.all([photo("built/track-bed" + tag, o), photo("built/track-bed-n" + tag, o)]);
  const m = new THREE.MeshStandardMaterial({ roughness: 0.95 });
  m.name = "track-bed"; m.envMapIntensity = 0.02;
  placed(m, "bed", (sh) => {
    Object.assign(sh.uniforms, { tBed: { value: c }, tBedN: { value: n } });
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform sampler2D tBed, tBedN; vec2 tkB = vec2(0.0);")
      .replace("#include <color_fragment>", `#include <color_fragment>
{ const mat2 T = mat2(0.8, 0.6, -0.6, 0.8);
  vec2 p = vTrack.xz / 1.24, q = T * p + 0.31;
  vec3 a = texture2D(tBed, p).rgb, b = texture2D(tBed, q).rgb;
  float w = smoothstep(-0.05, 0.05, (tkN(p * 3.1) - 0.5) * 0.4 + dot(a - b, vec3(0.5)));
  vec2 na = texture2D(tBedN, p).ra * 2.0 - 1.0, nb = texture2D(tBedN, q).ra * 2.0 - 1.0;
  tkB = mix(vec2(nb.x, -nb.y) * T, vec2(na.x, -na.y), w);
  vec3 k = mix(b, a, w); float z = abs(vTrack.z - ${Z.toFixed(2)}), l = dot(k, vec3(0.3, 0.55, 0.15));
  float edge = smoothstep(1.75, 2.65, z + 0.5 * (tkN(vTrack.xz * 0.9) - 0.5) + 0.25 * (tkN(vTrack.xz * 3.1) - 0.5));
  if (edge > 0.02 && l * 3.2 + 0.4 * (tkN(vTrack.xz * 6.0) - 0.5) < edge * 1.05) discard; // (fewer and fewer on the bare earth)
  float pile = abs(fract((vTrack.x + 59.7) / 0.62 + 0.5) - 0.5) * 0.62;
  k *= 1.0 - 0.6 * smoothstep(0.165, 0.11, pile) * smoothstep(1.4, 1.28, z);
  diffuseColor.rgb = tkStain(k, vTrack); }`)
      .replace("#include <normal_fragment_maps>", "#include <normal_fragment_maps>\nnormal = normalize(normal + (viewMatrix * vec4(tkB.x, 0.0, tkB.y, 0.0)).xyz * 1.2);");
  });
  return m;
}

/** Lay the track. cross: { x0, x1 }, the planks. */
export async function buildTracks(scene, { x0, x1 }) {
  const stone = fetch(new URL("./models/stones.bin", import.meta.url)).then((r) => r.arrayBuffer());
  const [T, iron, timber, rock, bed, raw] = await Promise.all([
    built("tracks"), wear("track-iron", { patch: (m) => { tones(m); placed(m, "iron", HEAD); } }), wear("track-timber", { patch: tones }),
    wear("track-stone", { patch: (m) => { tones(m); placed(m, "stone", (sh) => { sh.fragmentShader = sh.fragmentShader.replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb = tkStain(diffuseColor.rgb, vTrack);"); }); } }), bedMaterial(), stone]);
  for (const m of [iron, timber, rock]) m.color.setScalar(1.6); // (the tones are kept in bytes, 160 for one)
  const wood = [], metal = [], cx = (x0 + x1) / 2;
  const near = (x) => x > (FINE ? -13 : -8) && x < (FINE ? 16 : 11);
  const spike = (k, x, y, z, turn) => metal.push([T.spike.geo, pose(x, y, z, turn + (rnd(k) - 0.5) * 0.35, (rnd(k + 0.1) - 0.5) * 0.12, (rnd(k + 0.2) - 0.5) * 0.12), 0.8 + 0.6 * rnd(k + 0.3)]);
  for (let k = 0, x = FIRST; x < 60; x += PITCH, k++) {
    const t = 0.78 + 0.5 * rnd(k + 0.8), warm = 1 + 0.12 * (rnd(k + 0.31) - 0.4), w = (k * 5 + Math.floor(rnd(k) * 3)) % 6;
    wood.push([T[(near(x) ? "sleeper" : "far") + w].geo, pose(x, 0.151 - 0.003 * rnd(k + 0.4), Z + (rnd(k + 0.6) - 0.5) * 0.09, (rnd(k + 0.5) - 0.5) * 0.045 + (rnd(k + 0.9) < 0.5 ? Math.PI : 0), (rnd(k + 0.7) - 0.5) * 0.003, (rnd(k + 0.2) - 0.5) * 0.03, 0.94 + 0.12 * rnd(k + 0.15)), t * warm, t, t / warm]);
    if (!near(x) || (x > x0 - 0.05 && x < x1 + 0.05)) continue;
    for (const s of [-1, 1]) {
      const z = Z + s * HALF, i = k * 7 + s;
      metal.push([T.plate.geo, pose(x, 0.146, z, (rnd(i) < 0.5 ? Math.PI : 0) + (rnd(i + 0.5) - 0.5) * 0.02), 0.75 + 0.55 * rnd(i + 0.2)]);
      // two at the rail, cornerwise, and one or none out on the plate; here and there one has worked up
      const c = rnd(i + 0.7) < 0.5 ? 1 : -1;
      for (const e of [-1, 1]) if (rnd(i + e * 0.37) > 0.06) spike(i + e * 0.21, x + c * e * 0.05, FOOT + 0.0085 + 0.016 * rnd(i + e * 0.13) ** 5, z + e * 0.0785, e > 0 ? Math.PI : 0);
      if (rnd(i + 0.9) < 0.85) { const e = rnd(i + 0.3) < 0.5 ? 1 : -1; spike(i + 0.77, x - c * e * 0.05, 0.158 + 0.02 * rnd(i + 0.11) ** 3, z + e * 0.134, e > 0 ? Math.PI : 0); }
      if ((k + (s > 0 ? 1 : 0)) % 3 === 0) for (const e of [-1, 1]) metal.push([T.anchor.geo, pose(x + e * (0.134 + 0.01 * rnd(i + e)), FOOT, z, rnd(i + e * 0.4) < 0.5 ? Math.PI : 0), 0.8 + 0.5 * rnd(i + 0.6)]);
    }
  }
  // lengths of rail, each two halves alike as a thing and its mirror image, a finger's gap between lengths, the two sides' joints not abreast
  const HALFLEN = PITCH * 9.5, LEN = HALFLEN * 2, flip = new THREE.Matrix4().makeScale(-1, 1, 1);
  for (const s of [-1, 1]) for (let i = -6; i < 6; i++) {
    const x = 5.09 + i * LEN - (s > 0 ? PITCH * 10 : 0), z = Z + s * HALF, t = 0.9 + 0.25 * rnd(i * 3 + s), turn = rnd(i + s * 0.3) < 0.5 ? Math.PI : 0;
    if (x > 60 || x + LEN < -60) continue;
    const a = pose(turn ? x + LEN - 0.003 : x + 0.003, FOOT, z, turn), b = pose(turn ? x + 0.003 : x + LEN - 0.003, FOOT, z, turn).multiply(flip);
    metal.push([T.rail.geo, a, t], [T.rail.geo, b, t]);
    if (near(x)) metal.push([T.joint.geo, pose(x, FOOT, z), 0.95]);
  }
  // the crossing: heavy planks along the track, flush with the rail heads, a gap for the flanges inside each rail
  [0, -0.262, 0.26, -0.523, 0.522, -0.932, 0.934, -1.193, 1.196].forEach((dz, k) => {
    const t = 0.68 + 0.62 * rnd(k + 0.6), y = 0.291 - 0.004 * rnd(k + 0.2);
    wood.push([T["plank" + ((k * 5 + (k >> 2)) % 6)].geo, pose(cx + (rnd(k + 0.1) - 0.5) * 0.05, y, Z + dz, Math.PI / 2 + (k & 1 ? Math.PI : 0) + (rnd(k + 0.3) - 0.5) * 0.004), t * 1.03, t, t * 0.96]);
    for (const x of [0.44, 1.06, 1.68, 2.3]) for (const e of rnd(k * 9 + x) < 0.35 ? [-1, 1] : [rnd(k + x) < 0.5 ? -1 : 1]) spike(k * 5 + x + e, x + (rnd(k + x * 3) - 0.5) * 0.06, y - 0.009, Z + dz + e * 0.065, rnd(k * 3 + x) * 6.28);
  });
  const n = new DataView(raw).getUint32(0, true), I = new Int16Array(raw, 4, n * 7), B = new Uint8Array(raw, 4 + n * 14, n * 4), rocks = [[], [], []];
  for (let i = 0, N = Math.round(n * (FINE ? 1 : 0.45)); i < N; i++) {
    const [x, y, z, a, b, c, d] = I.subarray(i * 7, i * 7 + 7), [k, s, t] = B.subarray(i * 4, i * 4 + 4), X = x / 1900, l = 0.42 + 1.1 * (t / 255), w = 1 + 0.16 * (rnd(i) - 0.45);
    rocks[X < -2 ? 0 : X < 5 ? 1 : 2].push([T["stone" + k].geo, new THREE.Matrix4().compose(P.set(X, y / 1e4, Z + z / 1e4), Q.set(a, b, c, d).normalize(), S.setScalar(s / 150)), l * w, l, l / w]);
  }
  const under = laid("track bed", [[T.bed.geo, new THREE.Matrix4().makeTranslation(0, 0, Z)]], bed, false);
  for (const o of [under, laid("track ties", wood, timber, true), laid("track iron", metal, iron, true), ...rocks.map((l, i) => laid("track stones " + i, l, rock, false))]) scene.add(o);
}
