// What shows of a surface when one stands right before it: fibres of wood, the
// grit of stone and rust, the pores of leather (textures/grain.webp, made by
// bake/grain.py), laid over what was built in Blender. A baked sheet has some
// seven hundred dots to the metre, a phone held a step away shows more. It
// lies the way each part's grain runs, and fades to nothing with distance.
import * as THREE from "three";
import { FINE } from "./tex.js";

const TILE = 0.25; // metres
/** Which way the grain runs on a sheet, region by region, the last that holds a
 *  corner counts: x0, y0, x1, y1 (of the sheet, from its top left corner), and
 *  "u" along it, "v" across it, a number of degrees, "g" grit, "l" leather, "-" none. */
const RUNS = {
  "room-board": [[0, 0, 9, 1, "u"]],
  "room-log": [[0, 0, 9, 0.86, "u"], [0, 0.86, 9, 1, "g"]],
  "walls-log": [[0, 0, 9, 0.87, "u"], [0, 0.87, 9, 1, "g"]],
  "walls-bits": [[0, 0, 9, 0.33, "u"], [0, 0.33, 9, 1, "g"]],
  "roof-timber": [[0, 0, 1, 1, "v"], [0, 0.8, 1, 0.86, "g"]],
  "roof-stone": [[0, 0, 1, 1, "g"]],
  "hearth-wood": [[0, 0, 1, 1, "g"], [0, 0, 0.46, 1, "v"], [0.46, 0.5, 0.69, 1, "v"]],
  "hearth-stone": [[0, 0, 1, 1, "g"]],
  "desk-wood": [[0, 0, 0.955, 1, "v"]],
  kitchenwood: [[0, 0, 1, 1, "v"], [0, 0, 0.63, 0.46, "u"]],
  "furn-sofa": [[0.03, 0.35, 0.76, 0.66, "l"]],
  "fire-stones": [[0, 0, 1, 1, "g"]],
  "fire-logs": [[0, 0, 0.86, 0.48, "u"], [0.5, 0.45, 1, 1, "v"], [0.86, 0, 1, 1, "v"]],
  "cross-wood": [[0, 0, 0.878, 1, "u"], [0.881, 0, 1, 0.83, "v"], [0.704, 0.88, 0.999, 1, "g"], [0.881, 0.83, 1, 1, "g"]],
  "cross-sign": [[0.004, 0.53, 0.838, 1, "u"], [0.667, 0.004, 0.994, 0.522, "g"]],
  "porch-chair": [[0, 0, 1, 1, "v"], [0, 0, 0.195, 0.308, "-"], [0.195, 0, 0.448, 0.026, "-"]],
  yard: [[0, 0, 1, 1, "v"], [0.354, 0, 1, 0.31, "g"], [0.354, 0, 0.417, 1, "g"], [0.79, 0.52, 1, 1, "g"], [0.417, 0.31, 1, 0.52, "u"]],
};
const KIND = { g: 1, l: 2 };
export const GRAIN = { tGrain: { value: null } };
const ready = new THREE.TextureLoader().loadAsync(new URL("./textures/grain.webp", import.meta.url).href).then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = FINE ? 8 : 4; GRAIN.tGrain.value = t; });
ready.catch(() => console.error("grain"));
export const grains = (sheet) => sheet in RUNS;

/** Gives a shape its place on the grain: aGr, along and across in tiles, and which of the three. */
export async function grained(geo, sheet) {
  const runs = RUNS[sheet]; if (!runs) return geo;
  await ready;
  const p = geo.attributes.position, u = geo.attributes.uv, ix = geo.index, n = ix ? ix.count : p.count, at = (i) => (ix ? ix.getX(i) : i), e1 = new THREE.Vector3(), e2 = new THREE.Vector3(), a = new THREE.Vector3(), t = new THREE.Vector3(), U = [], V = [];
  // (metres to a sheet's width and height, as this shape wears it: the middle of a few hundred of its faces)
  for (let k = 0, step = Math.max(3, Math.floor(n / 900) * 3); k + 2 < n; k += step) {
    const i = at(k), j = at(k + 1), l = at(k + 2), du1 = u.getX(j) - u.getX(i), dv1 = u.getY(j) - u.getY(i), du2 = u.getX(l) - u.getX(i), dv2 = u.getY(l) - u.getY(i), d = du1 * dv2 - du2 * dv1;
    if (Math.abs(d) < 1e-10) continue;
    a.fromBufferAttribute(p, i); e1.fromBufferAttribute(p, j).sub(a); e2.fromBufferAttribute(p, l).sub(a);
    U.push(t.copy(e1).multiplyScalar(dv2).addScaledVector(e2, -dv1).length() / Math.abs(d)); V.push(t.copy(e2).multiplyScalar(du1).addScaledVector(e1, -du2).length() / Math.abs(d));
  }
  const mid = (q) => q.sort((x, y) => x - y)[q.length >> 1] || 1, mu = mid(U) / TILE, mv = mid(V) / TILE, A = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const x = u.getX(i), y = u.getY(i); let w = null;
    for (const [x0, y0, x1, y1, r] of runs) if (x >= x0 && x <= x1 && y >= y0 && y <= y1) w = r;
    const X = x * mu, Y = y * mv;
    A.set(w === null || w === "-" ? [0, 0, -1] : w === "v" ? [Y, X, 0] : [X, Y, KIND[w] ?? 0], i * 3);
  }
  geo.setAttribute("aGr", new THREE.BufferAttribute(A, 3));
  return geo;
}

/** alb, ro and n as they are at a point -> as they are close up. */
export const GRAIN_GLSL = `
uniform sampler2D tGrain; varying vec3 vGr;
void fvGrain(vec3 w, inout vec3 alb, inout float ro, inout vec3 n) {
  if (vGr.z < -.5) return;
  vec3 g = texture2D(tGrain, vGr.xy).rgb - .5; float d = vGr.z < .5 ? g.r : vGr.z < 1.5 ? g.g : g.b;
  alb *= clamp(1. + d*(vGr.z < 1.5 ? 1.5 : 1.0), .3, 1.8); ro = clamp(ro - d*.25, .08, 1.);
  vec3 px = dFdx(w), py = dFdy(w); float h = d*(vGr.z < .5 ? .0011 : vGr.z < 1.5 ? .0012 : .0007); vec2 s = vec2(dFdx(h), dFdy(h));
  vec3 a = cross(py, n), b = cross(n, px); float det = dot(px, a); vec3 m = abs(det)*n - sign(det)*(s.x*a + s.y*b); float l = dot(m, m); if (l > 1e-20) n = m*inversesqrt(l);
}`;

/** The same for one of three's own materials (built.js, wear). */
export function grainy(m) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => {
    before?.(s, r);
    Object.assign(s.uniforms, GRAIN);
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nattribute vec3 aGr; varying vec3 vGr;").replace("#include <uv_vertex>", "#include <uv_vertex>\nvGr = aGr;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\n" + GRAIN_GLSL).replace("#include <lights_physical_fragment>", "fvGrain(-vViewPosition, diffuseColor.rgb, roughnessFactor, normal);\n#include <lights_physical_fragment>");
  };
  m.customProgramCacheKey = () => key + "-grain";
  return m;
}
