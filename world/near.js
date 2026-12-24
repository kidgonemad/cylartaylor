// Shade where things stand close together: how near the next thing is, 3 to
// 42 cm out from a surface (light/near.webp for the room, near-out.webp for the
// porch, the fireside and the woodpile: bake/near.mjs, a slice every 4 cm, from
// the shapes themselves). Under the sofa, behind the books, round the foot of
// every leg, between the logs.
import * as THREE from "three";
import { P, FAR, SETS } from "./near-boxes.js";

const vol = (data, n) => { const t = new THREE.Data3DTexture(data, ...n); t.format = THREE.RedFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t; };
const open = vol(new Uint8Array([255]), [1, 1, 1]);
export const NEAR = { tNear: { value: open } }, NEAR_OUT = { tNearO: { value: open } }; // (until the picture is there, and if it never comes: nothing near)
async function load(file, { n: N, row }, to) {
  const r = await fetch(new URL(`./light/${file}.webp`, import.meta.url)); if (!r.ok) throw new Error(file + " " + r.status);
  const b = await createImageBitmap(await r.blob(), { colorSpaceConversion: "none" }), c = document.createElement("canvas"), out = new Uint8Array(N[0] * N[1] * N[2]); c.width = b.width; c.height = N[1];
  const x = c.getContext("2d", { willReadFrequently: true });
  for (let s = 0; s * row < N[2]; s++) { // (a row of slices at a time: some phones hold no larger canvas)
    x.drawImage(b, 0, -s * N[1]); const q = x.getImageData(0, 0, b.width, N[1]).data;
    for (let k = 0; k < row && s * row + k < N[2]; k++) for (let y = 0; y < N[1]; y++) { let from = (y * b.width + k * N[0]) * 4; const at = ((s * row + k) * N[1] + y) * N[0]; for (let i = 0; i < N[0]; i++, from += 4) out[at + i] = q[from]; }
  }
  b.close(); to.value = vol(out, N);
}
const quiet = (p) => p.catch((e) => console.warn("near", e.message));
export const loadNear = () => quiet(load("near", SETS.in, NEAR.tNear)), loadNearOut = () => quiet(load("near-out", SETS.out, NEAR_OUT.tNearO));
const v = (a) => `vec3(${a.map((n) => n.toFixed(5)).join(",")})`;
const SUM = (f, a) => `vec4 h = vec4(.032, .085, .19, .42), d = vec4(${f}(p + n*h.x${a}), ${f}(p + n*h.y${a}), ${f}(p + n*h.z${a}), ${f}(p + n*h.w${a}));
  float o = dot(clamp(1. - d/(h*vec4(.8, .88, .94, 1.)), 0., 1.), vec4(.30, .30, .25, .22)); o = clamp(1. - 1.25*o, 0., 1.);`;
const [R] = SETS.in.boxes;
export const NEAR_GLSL = `uniform highp sampler3D tNear;
float fvTo(vec3 p) { float d = texture(tNear, (p - ${v(R.at)})/${v(SETS.in.n.map((n) => n * P))} + ${v(SETS.in.n.map((n) => 0.5 / n))}).r; return d*d*${FAR}; }
/** 1 in the open, towards 0 where it is shut in. */
float fvShut(vec3 p, vec3 n) {
  ${SUM("fvTo", "")}
  return mix(o, 1., max(smoothstep(2.9, 3.15, p.y), smoothstep(-2.30, -2.20, p.z))); // (its volume ends in the front windows' outer sills)
}`;
// (the same outside: whichever box the place lies in; its picture runs out softly at the edges)
export const NEAR_OUT_GLSL = `uniform highp sampler3D tNearO;
float fvToO(vec3 p, vec3 at, vec3 n, vec3 to) { vec3 q = clamp((p - at)/${P}, vec3(0.), n - 1.) + to + .5; float d = texture(tNearO, q/${v(SETS.out.n)}).r; return d*d*${FAR}; }
float fvShutO(vec3 p, vec3 n) {
  vec3 at, m, to;
  ${SETS.out.boxes.map((b, i) => { const hi = b.at.map((a, k) => a + (b.n[k] - 1) * P); return `${i ? "else " : ""}if (all(greaterThan(p, ${v(b.at)})) && all(lessThan(p, ${v(hi)}))) { at = ${v(b.at)}; m = ${v(b.n)}; to = ${v(b.to)}; }`; }).join("\n  ")}
  else return 1.;
  ${SUM("fvToO", ", at, m, to")}
  vec3 e = min(p - at, at + (m - 1.)*${P} - p); return mix(1., o, smoothstep(0., .2, min(min(e.x, e.z), at.y + (m.y - 1.)*${P} - p.y)));
}`;
