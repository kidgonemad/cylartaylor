// The freight's cars (built and worn in bake/blend/cars.py): one shape for
// the hoppers, one for the box cars, each drawn once for all of its kind.
// What a car keeps to itself (its coat, how far that has gone, its rust, its
// dirt, its number) comes with the instance and is worked out here in the
// car's own metres, over what the bake says of each spot: how open it lies,
// how near a worn edge, how tight a corner, and what it is made of.
// How paint grows old follows Tokyo Platforms' ageing (MIT, (c) 2026 norio):
// broad, middling and fine wear added up with runs drawn long by the rain,
// and past a threshold the coat has let go.
import * as THREE from "three";
import { built } from "./built.js";
import { photo, FINE } from "./tex.js";
import { surface } from "./surface.js";
import { paintMaterial, KIND } from "./materials.js";

const COATS = { grey: [0.3, 0.285, 0.25], pale: [0.4, 0.385, 0.34], oxide: [0.17, 0.052, 0.032], tan: [0.33, 0.235, 0.13], green: [0.085, 0.125, 0.085], ochre: [0.34, 0.2, 0.055], slate: [0.095, 0.125, 0.145], brown: [0.13, 0.065, 0.042] };
// the string, from the engine back: kind, coat, how worn (-.1 .. .1), how dirty (0 .. 1), turned about
const LIST = [
  ["hopper", "grey", 0.0, 0.55, 0], ["hopper", "oxide", 0.045, 0.7, 1], ["boxcar", "ochre", 0.02, 0.5, 0], ["hopper", "tan", -0.02, 0.45, 0], ["hopper", "slate", 0.03, 0.8, 1],
  ["boxcar", "brown", 0.05, 0.75, 1], ["hopper", "pale", -0.045, 0.6, 0], ["boxcar", "green", 0.0, 0.6, 0], ["hopper", "green", 0.02, 0.5, 1],
];
export const LONG = 16.9;

/** What is stencilled on them (white where there is paint): a cell a car, twice as high as wide. */
function stencils() {
  const k = FINE ? 384 : 192, c = document.createElement("canvas"), g = ((c.width = 5 * k), (c.height = 4 * k), c.getContext("2d")), u = k / 100;
  g.fillStyle = "#000"; g.fillRect(0, 0, c.width, c.height); g.fillStyle = "#fff"; g.textBaseline = "alphabetic";
  const put = (s, x, y, h, w) => { g.font = `700 ${h}px "Arial Narrow", "Liberation Sans Narrow", "Roboto Condensed", Arial, sans-serif`; g.save(); g.translate(x, y); g.scale(w / g.measureText(s).width, 1); g.fillText(s, 0, 0); g.restore(); };
  LIST.forEach(([kind], i) => {
    const x = (i % 5) * k, y = Math.floor(i / 5) * 2 * k, r = (a, m) => a + ((i * 7919 + 1301) % m), box = kind === "boxcar", at = (s, a, b, h, w) => put(s, x + a * u, y + b * u, h * u, w * u);
    at(box ? "QRNW" : "QVLX", 5, 30, 33, box ? 84 : 78); at(String(box ? r(161200, 700) + i : r(44100, 879) + i), 5, 66, 33, box ? 90 : 84);
    const lt = r(60, 5) * 1000 + 100 * (3 + i);
    [["CAPY", String(box ? r(154, 9) * 1000 : r(200, 5) * 1000)], ["LD LMT", String((box ? 220000 : 263000) - lt)], ["LT WT", String(lt)], [box ? "CU FT" : "CU FT", box ? "5277" : "4750"]].forEach(([a, b], n) => { at(a, 5, 96 + n * 13, 10.5, a.length * 4.7); at(b, 40, 96 + n * 13, 10.5, b.length * 5.8); });
    // the small print: when it was weighed, when built, a frame for what was tested
    at(`NEW ${3 + (i * 5) % 9}-${78 + i}`, 5, 150, 6.5, 30); at(`BLT ${1 + (i * 7) % 11}-${78 + i}`, 40, 150, 6.5, 30);
    g.strokeStyle = "#fff"; g.lineWidth = 1.1 * u; g.strokeRect(x + 6 * u, y + 160 * u, 62 * u, 32 * u); g.beginPath(); g.moveTo(x + 6 * u, y + 170 * u); g.lineTo(x + 68 * u, y + 170 * u); g.moveTo(x + 37 * u, y + 160 * u); g.lineTo(x + 37 * u, y + 192 * u); g.stroke();
    at("AB TEST", 9, 167.5, 5.5, 22); at("LUBE", 43, 167.5, 5.5, 14); at(`${4 + (i % 6)}-${91 + (i % 7)}`, 10, 179, 6, 18); at("QS 114", 10, 188.5, 6, 20); at(`${2 + (i % 8)}-${92 + (i % 6)}`, 42, 179, 6, 18);
  });
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}

const WORN = /* glsl */ `
uniform sampler2D tCar, tCarN, tStencil; varying vec2 vCuv; varying vec3 vCoat; varying vec4 vCar; varying float vWay; float fvAged = 0.6;
void fvCar(inout vec3 col) {
  vec4 m = texture2D(tCar, vCuv); m.rgb = pow(m.rgb, vec3(0.4545));
  float open = m.r, edge = m.g, tight = m.b, seed = vCar.x, worn = vCar.y, grimy = vCar.z, y = vWp2.y, x = vWp2.x - seed * 19.0;
  vec3 n0 = normalize(vNw), an = abs(n0);
  // the bake's own relief, in the sheet's slopes
  vec3 px = dFdx(vWp2), py = dFdy(vWp2); vec2 ux = dFdx(vCuv), uy = dFdy(vCuv);
  vec3 r1 = cross(py, n0), r2 = cross(n0, px), T = r1 * ux.x + r2 * uy.x, B = r1 * ux.y + r2 * uy.y; float big_ = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
  vec2 sl = texture2D(tCarN, vCuv).ra * 2.0 - 1.0; float det = dot(px, r1);
  vec3 Nb = normalize(T * big_ * sl.x * sign(det) + B * big_ * sl.y * sign(det) + n0 * sqrt(max(0.05, 1.0 - dot(sl, sl))));
  vec2 u = an.y > 0.68 ? vWp2.xz : an.x > 0.7 ? vec2(vWp2.z + seed * 3.0, y) : vec2(vWp2.x + (n0.z > 0.0 ? 0.0 : 7.3), y);
  float big = fv_fbm(u * 0.85 + seed * 7.3), mid = fv_fbm(u * 4.3 + seed * 3.1), fine = fv_noise(u * 41.0), run = an.y > 0.68 ? mid : fv_fbm(vec2(u.x * 7.0 + seed * 5.0, u.y * 0.42)), grain = dot(fvSc, vec3(0.333)) - 1.0;
  float isBody = step(0.83, m.a), isZinc = step(0.5, m.a) - isBody, isUnder = 1.0 - step(0.16, m.a), isIron = 1.0 - isBody - isZinc - isUnder;
  vec3 iron = mix(vec3(0.058, 0.027, 0.017), vec3(0.145, 0.064, 0.031), clamp(mid * 1.1 + fine * 0.4 - 0.25, 0.0, 1.0)) * mix(vec3(1.0), fvSc, 0.85);
  // paint: chalked by the sun, washed in runs; a square of it renewed here and there, and not quite the same
  vec3 coat = vCoat; float grey = dot(coat, vec3(0.26, 0.6, 0.14)), side = step(0.8, an.z);
  coat = mix(coat, vec3(grey * 1.15 + 0.008), 0.12 + 0.34 * big) * (0.76 + 0.3 * mid + 0.26 * run);
  vec2 cell = floor(vec2(u.x / 1.9 + seed, y / 0.83)), in_ = fract(vec2(u.x / 1.9 + seed, y / 0.83)); float lot = fv_hash12(cell + seed * 17.0), ragged = 0.03 * (fine + mid);
  float anew = side * step(lot, 0.075) * smoothstep(0.03, 0.05, in_.x - ragged) * smoothstep(0.97, 0.95, in_.x + ragged * 0.5) * smoothstep(0.05, 0.08, in_.y - ragged) * smoothstep(0.95, 0.9, in_.y + ragged);
  coat = mix(coat, lot < 0.03 ? vec3(grey * 0.9 + 0.02) : lot < 0.05 ? vec3(0.115, 0.055, 0.042) : vCoat * 0.72, anew * 0.7);
  // its number and its weights, on the sheet between two posts, the same to read from both sides
  float kind = vCar.w, from = n0.z > 0.0 ? x : ${LONG.toFixed(1)} - x;
  vec2 q = kind < 0.5 ? vec2((from - 3.575) / 1.0, (y - 1.86) / 2.0) : vec2((from - 2.545) / 0.86, (y - 1.72) / 1.9);
  if (side > 0.5 && abs(abs(vWp2.z) - 1.465) < 0.05 && q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) {
    float c = floor(seed + 0.5); vec2 a = vec2((mod(c, 5.0) + q.x) / 5.0, 1.0 - (floor(c / 5.0) + 1.0 - q.y) / 2.0), k = vec2(kind < 0.5 ? 0.2 : 0.2326, kind < 0.5 ? 0.25 : 0.263), w = vec2(from, y);
    float ink = textureGrad(tStencil, a, dFdx(w) * k, dFdy(w) * k).r * (0.62 + 0.4 * smoothstep(0.75, 0.45, mid + grain * 0.3)); coat = mix(coat, grey > 0.17 ? vec3(0.035, 0.034, 0.033) : vec3(0.47, 0.455, 0.41), ink * 0.9);
  }
  // where it has let go: at the edges, under what holds water, in patches of its own
  float v = big * 0.5 + mid * 0.42 + run * 0.32 + fine * 0.07 + grain * 0.1 + 0.3 * edge + 0.1 * tight + worn, bare = smoothstep(0.93, 0.965, v), by_ = smoothstep(0.74, 0.95, v);
  coat = mix(coat, coat * vec3(0.8, 0.56, 0.4), by_ * 0.75);
  float weep = an.y > 0.68 ? 0.0 : smoothstep(0.5, 0.74, run + 0.12 * tight) * (0.3 + 0.7 * smoothstep(0.4, 0.62, big + worn)); coat = mix(coat, vec3(0.13, 0.054, 0.024), weep * 0.6);
  coat = mix(coat, iron * mix(0.62, 1.0, smoothstep(0.95, 1.05, v)), bare);
  vec3 zinc = vec3(0.27, 0.28, 0.285) * (0.7 + 0.5 * mid) * mix(vec3(1.0), fvSc, 0.25); zinc = mix(zinc, iron, smoothstep(0.62, 0.8, mid + 0.35 * tight + 0.3 * worn + 0.15 * run));
  vec3 rod_ = mix(iron * 1.15, vCoat * 0.8, 0.55 * smoothstep(0.52, 0.42, mid)), under = mix(vec3(0.075, 0.06, 0.05) * mix(vec3(1.0), fvSc, 0.5), iron, 0.6 * smoothstep(0.4, 0.65, mid));
  col = coat * isBody + zinc * isZinc + rod_ * isIron + under * isUnder;
  // the road's dirt: thrown up from below in a ragged edge, held in the corners, lying on what is flat
  float low = smoothstep(1.05, -0.05, y - 0.9 - 1.7 * (mid - 0.46) - 1.4 * (run - 0.45)) * (0.35 + 0.5 * grimy), held = smoothstep(0.25, 0.8, tight + 0.5 * (mid - 0.5)) * (0.3 + 0.45 * grimy), lie = smoothstep(0.7, 0.95, n0.y) * 0.35 * smoothstep(0.3, 0.7, big + 0.2 * mid);
  float dirt = clamp(max(low, held) + lie, 0.0, 0.9) * (0.75 + 0.25 * fine);
  col = mix(col, vec3(0.078, 0.064, 0.048) * (0.8 + 0.5 * mid), dirt);
  col *= mix(0.5, 1.0, smoothstep(0.05, 0.85, open)) * (1.0 - 0.35 * smoothstep(0.35, 0.9, tight));
  fvAged = mix(mix(0.46 + 0.2 * mid + 0.1 * grain, 0.92, dirt), 0.88, bare * isBody); if (isBody < 0.5) fvAged = mix(isZinc > 0.5 ? 0.55 : 0.78, 0.92, dirt);
  // relief: the film's edge and its blisters, and what the scan says of bare iron
  float h = 0.0014 * (1.0 - bare) + 0.0022 * mid * by_;
  vec3 scan = normalize(fvSn) - n0, G = (dFdx(h) * r1 + dFdy(h) * r2) * sign(det) / max(abs(det), 1e-9);
  G *= min(1.0, 0.6 / max(length(G), 1e-5)) * (1.0 - smoothstep(0.003, 0.01, max(length(px), length(py)))) * isBody;
  fvSn = normalize(Nb + scan * mix(0.16, 0.9, max(bare, 1.0 - isBody)) - G); fvSn.xz *= vWay;
}`;

const NEAR = 17;
/** The cars' meshes, two or three draws in all, in the train's frame; first: the first car's front, step: from one to the next, top: the rails. */
export async function cars({ env, uniforms, first, step, top }) {
  const [shapes, light, ...pics] = await Promise.all([built("cars"), built("carsfar", ""), ...["hopper", "hopper-n", "boxcar", "boxcar-n"].map((f) => photo("built/" + f + (FINE ? "" : "1"), { anisotropy: FINE ? 12 : 4 }))]), tStencil = { value: stencils() }, out = [];
  for (const [n, kind] of ["hopper", "boxcar"].entries()) {
    const mine = LIST.map((l, i) => [l, i]).filter(([l]) => l[0] === kind), N = mine.length;
    const each = mine.map(([[, c, worn, dirt, turned], i]) => ({ at: first + (i + 0.5) * step, coat: COATS[c], car: [i, worn, dirt, n], way: turned ? -1 : 1, set: new THREE.Matrix4().makeRotationY(turned ? Math.PI : 0).setPosition(first + i * step + (turned ? LONG : 0), top, 0) }));
    const own = (g) => { const geo = g.clone(); for (const [k, w] of [["aCoat", 3], ["aCar", 4], ["aWay", 1]]) geo.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(N * w), w)); return geo; };
    const fill = (mesh, list) => { list.forEach((q, k) => { mesh.setMatrixAt(k, q.set); mesh.geometry.attributes.aCoat.array.set(q.coat, k * 3); mesh.geometry.attributes.aCar.array.set(q.car, k * 4); mesh.geometry.attributes.aWay.array[k] = q.way; }); for (const k of ["aCoat", "aCar", "aWay"]) mesh.geometry.attributes[k].needsUpdate = true; mesh.instanceMatrix.needsUpdate = true; mesh.count = list.length; };
    const m = paintMaterial({ env, uniforms, color: 0xffffff, rough: 0.6, metal: 0, rust: 0, kind: KIND.paint }), ob = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => {
      ob(s, r);
      Object.assign(s.uniforms, { uTrainT: uniforms.uTime, tCar: { value: pics[n * 2] }, tCarN: { value: pics[n * 2 + 1] }, tStencil });
      s.vertexShader = s.vertexShader
        .replace("#include <common>", "#include <common>\nuniform float uTrainT; attribute vec3 aCoat; attribute vec4 aCar; attribute float aWay; varying vec2 vCuv; varying vec3 vCoat; varying vec4 vCar; varying float vWay;")
        // (each car rocks on its springs, a beat of its own)
        .replace("#include <begin_vertex>", `#include <begin_vertex>
  vCuv = uv; vCoat = aCoat; vCar = aCar; vWay = aWay;
  { float up = max(position.y - 0.7, 0.0); transformed.z += up * (0.0045 * sin(uTrainT * 4.1 + aCar.x * 2.3) + 0.0025 * sin(uTrainT * 9.7 + aCar.x * 5.1)); transformed.y += 0.006 * sin(uTrainT * 6.3 + aCar.x * 1.7); }`)
        .replace(/vWp2 = \(modelMatrix \* vec4\((?:position|transformed), 1\.0\)\)\.xyz; vNw = normalize\([^;]*;/, "vWp2 = position + vec3(aCar.x * 19.0, 0.0, 0.0); vNw = normal;");
      if (!s.vertexShader.includes("vNw = normal;")) console.warn("cars.js: materials.js has changed");
    };
    m.customProgramCacheKey = () => "fv-cars";
    surface(m, "rust", { size: 0.9, k: 0, axis: 0, sl: 1.2, code: "fvCar(diffuseColor.rgb);", key: "cars" });
    const o2 = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => { o2(s, r); s.fragmentShader = s.fragmentShader.replace("fv_r = fvSr;", "fv_r = fvAged;").replace("void main() {", `${WORN}\nvoid main() {`); };
    m.envMapIntensity = 0.03;
    // whole where one stands by it, a lighter shape from NEAR metres on
    const [near, away] = [shapes, light].map((from) => { const o = new THREE.InstancedMesh(own(from[kind].geo), m, N); o.name = kind; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.userData.moves = true; out.push(o); return o; });
    const eye = new THREE.Vector3(), back = new THREE.Matrix4(); let was = "";
    fill(near, each); fill(away, []);
    near.onBeforeRender = (r, sc, cam) => {
      if (cam.isOrthographicCamera) return;
      eye.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(back.copy(near.matrixWorld).invert());
      const is = each.map((q, k) => (Math.hypot(Math.max(0, Math.abs(q.at - eye.x) - step / 2), eye.z) < NEAR + (was[k] === "1" ? 1 : 0) ? "1" : "0")).join("");
      if (is === was) return;
      was = is; fill(near, each.filter((q, k) => is[k] === "1")); fill(away, each.filter((q, k) => is[k] !== "1"));
    };
  }
  return out;
}
