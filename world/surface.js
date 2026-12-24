// Powered by https://skillbay.dev
// SPDX-License-Identifier: AGPL-3.0-only
// What made things are made of, up close: full sets of photographs (Poly
// Haven, CC0) laid on in the world from the three sides, each with its own
// colour, relief, roughness and, on a computer, depth. The relief of the
// three sides is joined as slopes in the surface's own plane, and near by the
// eye's line is followed down into the cracks (both after Squall's rock and
// bark, used with permission).
import * as THREE from "three";
import { FINISH } from "./materials.js";
import { photo, FINE } from "./tex.js";

export { FINE };
// what a visitor stands right in front of: the full size on a phone as well, whose screen shows as much of it as a computer's
const NEAR = new Set(["log", "floor", "stone"]);

const cache = {}, coming = [];
/** When every photograph asked for so far is here (or is not coming). */
export const scansReady = () => Promise.all(coming);
/** One photograph of a set, as a uniform that holds it once it is here: part
 *  "c" colour and roughness, "n" relief, "h" height. */
export function scan(name, part) {
  const f = `${name}-${part}${part === "h" || FINE || NEAR.has(name) ? "" : "1"}`;
  return (cache[f] ??= (() => {
    const u = { value: null };
    coming.push(photo("pbr/" + f, { wrap: true, anisotropy: FINE ? 16 : 4 }).then((t) => (u.value = t), (e) => console.warn(f, e?.message ?? e)));
    return u;
  })());
}

export const SCAN_GLSL = /* glsl */ `
struct FvScan { vec3 col; vec3 n; float rough; float deep; };
// p: the place on the photograph, in its own widths; n: the facing; g: the
// world axis the grain follows; eye: the way to the eye; deep: how far down
// the cracks go, in widths; sl: how strongly the relief is felt
FvScan fvScan(sampler2D tc, sampler2D tn, sampler2D th, vec3 p, vec3 n, int g, vec3 eye, float deep, float sl) {
  vec3 w = pow(abs(n), vec3(6.0)); w /= dot(w, vec3(1.0));
  vec3 dx = dFdx(p), dy = dFdy(p);
  // (the grain along v in each side it lies in)
  #define FV_X(q) (g == 2 ? (q).yz : (q).zy)
  #define FV_Y(q) (g == 0 ? (q).zx : (q).xz)
  #define FV_Z(q) (g == 0 ? (q).yx : (q).xy)
  float low = 0.0;
  ${FINE ? `if (deep > 0.0) {
    float nv = max(dot(eye, n), 0.0);
    vec3 run = -(eye - n * nv) / max(nv, 0.34) * deep;
    bool X = w.x > w.y && w.x > w.z, Y = !X && w.y > w.z;
    vec2 u = X ? FV_X(p) : Y ? FV_Y(p) + 0.37 : FV_Z(p) + 0.71, r = X ? FV_X(run) : Y ? FV_Y(run) : FV_Z(run), ux = X ? FV_X(dx) : Y ? FV_Y(dx) : FV_Z(dx), uy = X ? FV_X(dy) : Y ? FV_Y(dy) : FV_Z(dy);
    float t = 0.0, before = 0.0, gap = 0.0, tb = 0.0;
    for (int i = 0; i <= 9; i++) {
      t = float(i) / 9.0; gap = t - (1.0 - textureGrad(th, u + r * t, ux, uy).r);
      if (gap >= 0.0) { t = mix(tb, t, before / min(before - gap, -1e-4)); break; }
      before = gap; tb = t;
    }
    low = t; p += run * t;
  }` : ""}
  vec2 a = FV_X(p), b = FV_Y(p) + 0.37, c = FV_Z(p) + 0.71, ax = FV_X(dx), ay = FV_X(dy), bx = FV_Y(dx), by = FV_Y(dy), cx = FV_Z(dx), cy = FV_Z(dy);
  FvScan s;
  s.col = vec3(0.0); vec3 d = vec3(0.0); s.rough = 0.0; s.deep = low;
  if (w.x > 0.02) { vec4 m = textureGrad(tc, a, ax, ay); s.col += m.rgb * w.x; vec2 e = textureGrad(tn, a, ax, ay).ra - 0.502; d += w.x * (g == 2 ? vec3(0.0, e) : vec3(0.0, e.yx)); s.rough += m.a * w.x; }
  if (w.y > 0.02) { vec4 m = textureGrad(tc, b, bx, by); s.col += m.rgb * w.y; vec2 e = textureGrad(tn, b, bx, by).ra - 0.502; d += w.y * (g == 0 ? vec3(e.y, 0.0, e.x) : vec3(e.x, 0.0, e.y)); s.rough += m.a * w.y; }
  if (w.z > 0.02) { vec4 m = textureGrad(tc, c, cx, cy); s.col += m.rgb * w.z; vec2 e = textureGrad(tn, c, cx, cy).ra - 0.502; d += w.z * (g == 0 ? vec3(e.yx, 0.0) : vec3(e, 0.0)); s.rough += m.a * w.z; }
  s.n = normalize(n + 2.0 * sl * (d - n * dot(n, d)));
  return s;
}`;

// what the scan says in place of the painted finish: broad unevenness, the
// photograph's own roughness, and the wet
const SCAN_FINISH = /* glsl */ `
{
  vec3 an = abs(vNw);
  vec2 p = an.y > 0.6 ? vWp2.xz : (an.x > an.z ? vWp2.zy : vWp2.xy);
  diffuseColor.rgb *= mix(0.84, 1.1, fv_fbm3(p * 0.7));
  fv_r = fvSr;
  float fvUnder = fv_hmUnder(vWp2.xz), fvWet = uWet * (1.0 - step(0.05, fvUnder) * step(vWp2.y, fvUnder - 0.02));
  fv_r = mix(fv_r, fv_r * 0.55, fvWet);
  diffuseColor.rgb *= mix(1.0, 0.8, fvWet);
}`;

/** Lay a set on a paint material (materials.js).
 *  size: the photograph's width in metres; k: how much of its light and dark
 *  is kept; axis: the way its grain runs (0 x, 1 y, 2 z, -1 along each
 *  piece); deep: how far its cracks go down, metres; sl: strength of the
 *  relief; rough: [from, to] what its roughness is spread over; code: more
 *  GLSL on diffuseColor once the scan is on it. */
export function surface(m, set, { size = 1, k = 1, axis = -1, deep = 0, sl = 1, rough = null, code = "", key = "" } = {}) {
  const u = { tSc: scan(set, "c"), tSn: scan(set, "n"), uSc: { value: new THREE.Vector4(1 / size, k, axis, deep / size) }, uSr: { value: new THREE.Vector3(sl, ...(rough ?? [0, 1])) } };
  const deeply = FINE && deep > 0; // (a flat one keeps no picture of its depth: a surface may hold sixteen at most)
  if (deeply) u.tSh = scan(set, "h");
  const ob = m.onBeforeCompile;
  m.onBeforeCompile = (sh, r) => {
    ob(sh, r);
    Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec4 aPiece; varying vec4 vPiece;").replace("#include <worldpos_vertex>", "#include <worldpos_vertex>\nvPiece = aPiece;");
    sh.fragmentShader = sh.fragmentShader
      .replace("uniform float uWet;", `uniform sampler2D tSc, tSn${deeply ? ", tSh" : ""}; uniform vec4 uSc; uniform vec3 uSr; varying vec4 vPiece; vec3 fvSn, fvSc = vec3(1.0); float fvSr;\n${SCAN_GLSL}\nuniform float uWet;`)
      .replace(FINISH, SCAN_FINISH)
      .replace(
        "fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));",
        `{ vec3 n = normalize(vNw), eye = cameraPosition - vWp2; float far = length(eye); eye /= far; int g = int(uSc.z); if (g < 0) g = int(vPiece.x * 255.0 + 0.5);
  FvScan s = fvScan(tSc, tSn, ${deeply ? "tSh" : "tSn"}, vWp2 * uSc.x + vPiece.yzw * 5.0, n, g, eye, uSc.w * (1.0 - smoothstep(2.2, 4.5, far)), uSr.x);
  vec3 mean = max(textureLod(tSc, vec2(0.5), 12.0).rgb, vec3(0.02));
  diffuseColor.rgb *= mix(vec3(1.0), s.col / mean, uSc.y) * (1.0 - 0.45 * s.deep); fvSc = s.col / mean; fvSn = s.n; fvSr = mix(uSr.y, uSr.z, s.rough); }
${code}
fv_fp = max(length(dFdx(vWp2)), length(dFdy(vWp2)));`,
      )
      .replace("#include <lights_physical_fragment>", "normal = normalize((viewMatrix * vec4(fvSn, 0.0)).xyz);\n#include <lights_physical_fragment>");
  };
  m.customProgramCacheKey = () => "fv-scan-" + (deeply ? "deep-" : "") + key;
  m.needsUpdate = true;
}
