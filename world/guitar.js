// An acoustic guitar, made here from its own drawing: standing on its tail,
// the neck up +y, its face to +z, one metre tall. Returns [part, shape] pairs;
// whoever builds it gives each part its colour (a top, sides, a neck ...). Its
// finish is one sheet drawn to the same two outlines (bake/guitar.py).
import * as THREE from "three";
import { box, cyl, rod, V3 } from "./kit.js";

const H = Math.PI / 2, DEPTH = 0.1, BRIDGE = 0.155, HOLE = 0.335, NUT = 0.825, LEAN = -0.235;
/** Evenly spaced along a closed line, then its corners eased. */
function smooth(pts, n, passes) {
  let p = pts; const L = [0]; for (let i = 0; i < p.length; i++) { const q = p[(i + 1) % p.length]; L.push(L[i] + Math.hypot(q[0] - p[i][0], q[1] - p[i][1])); }
  const out = []; for (let k = 0, i = 0; k < n; k++) { const s = (k / n) * L[p.length]; while (L[i + 1] < s) i++; const t = (s - L[i]) / (L[i + 1] - L[i] || 1), a = p[i], b = p[(i + 1) % p.length]; out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); }
  let q = out; for (let j = 0; j < passes; j++) q = q.map((v, i) => { const a = q[(i + n - 1) % n], b = q[(i + 1) % n]; return [(a[0] + 2 * v[0] + b[0]) / 4, (a[1] + 2 * v[1] + b[1]) / 4]; });
  return q;
}
// half the body, from the tail round to the neck; the guard beside the hole
const SIDE = [[0, 0.0], [0.05, 0.003], [0.1, 0.018], [0.145, 0.048], [0.175, 0.092], [0.1905, 0.145], [0.187, 0.2], [0.168, 0.25], [0.142, 0.292], [0.125, 0.33], [0.1235, 0.362], [0.134, 0.4], [0.1425, 0.435], [0.138, 0.468], [0.115, 0.494], [0.075, 0.506], [0.03, 0.508]];
const GUARD = [[0.0545, 0.338], [0.058, 0.318], [0.055, 0.302], [0.046, 0.288], [0.036, 0.279], [0.047, 0.262], [0.066, 0.243], [0.088, 0.231], [0.107, 0.234], [0.115, 0.252], [0.112, 0.282], [0.1, 0.314], [0.083, 0.343], [0.069, 0.36], [0.061, 0.362], [0.056, 0.352]];
export const body = (n = 256) => smooth([...SIDE, ...SIDE.slice(1).reverse().map(([x, y]) => [-x, y])], n, Math.round(n * n / 2200));
export const guard = (n = 120) => smooth(GUARD, n, Math.round(n * n / 1600));

const V2 = (p) => p.map(([x, y]) => new THREE.Vector2(x, y));
/** Which way is out, at every point of a closed line. */
function outward(p) {
  let a = 0; p.forEach(([x, y], i) => { const q = p[(i + 1) % p.length]; a += x * q[1] - q[0] * y; });
  const s = Math.sign(a), n = p.length;
  return p.map((_, i) => { const u = p[(i + n - 1) % n], v = p[(i + 1) % n], l = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1; return [(s * (v[1] - u[1])) / l, (-s * (v[0] - u[0])) / l]; });
}
/** A strip round a closed line. steps: [how far in, z] from back to front; its
 *  curves come out smooth, its joints with other parts crisp. */
function strip(p, steps, flip = 1) {
  const o = outward(p), n = p.length, pos = [], nor = [], idx = [];
  steps.forEach(([d, z], j) => {
    const [d0, z0] = steps[Math.max(0, j - 1)], [d1, z1] = steps[Math.min(steps.length - 1, j + 1)], l = Math.hypot(d1 - d0, z1 - z0) || 1, r = (z1 - z0) / l, f = (d1 - d0) / l;
    for (let i = 0; i <= n; i++) { const [x, y] = p[i % n], [a, b] = o[i % n]; pos.push(x - a * d, y - b * d, z); nor.push(a * r * flip, b * r * flip, f * flip); }
  });
  let turn = 0; p.forEach(([x, y], i) => { const q = p[(i + 1) % n]; turn += x * q[1] - q[0] * y; });
  for (let j = 0; j + 1 < steps.length; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i, b = a + 1, c = a + n + 1, d = c + 1; idx.push(...((turn > 0) === (flip > 0) ? [a, b, c, b, d, c] : [a, c, b, b, c, d])); }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array((pos.length / 3) * 2), 2)); g.setIndex(idx);
  return g;
}
const inset = (p, d) => { const o = outward(p); return p.map(([x, y], i) => [x - o[i][0] * d, y - o[i][1] * d]); };
function plate(p, z, hole = null, back = false) {
  const s = new THREE.Shape(V2(p)); if (hole) s.holes.push(new THREE.Path(V2(hole)));
  const g = new THREE.ShapeGeometry(s).translate(0, 0, z);
  if (back) { const i = g.index.array; for (let k = 0; k < i.length; k += 3) [i[k + 1], i[k + 2]] = [i[k + 2], i[k + 1]]; const n = g.attributes.normal; for (let k = 0; k < n.count; k++) n.setZ(k, -1); }
  return g;
}
/** A flat piece with its front edge rounded off by b. */
const slab = (p, z0, z1, b) => [strip(p, [[0, z0], [0, z1 - b], [b * 0.13, z1 - b * 0.5], [b * 0.5, z1 - b * 0.13], [b, z1]]), plate(inset(p, b), z1)];
const ring = (r, y, n) => Array.from({ length: n }, (_, i) => [Math.cos((i / n) * 2 * Math.PI) * r, y + Math.sin((i / n) * 2 * Math.PI) * r]);

export function guitarParts(fine = true) {
  const out = [], add = (name, ...g) => g.flat().forEach((x) => out.push([name, x]));
  const zf = DEPTH / 2, B = body(fine ? 256 : 112), n = fine ? 64 : 32, hole = ring(0.0508, HOLE, n);
  // the box: its sides, a back, a top with its hole, and the dark inside
  add("back", strip(B, [[0.0004, -zf + 0.0035], [0.0004, zf - 0.0035]]), plate(inset(B, 0.0025), -zf, null, true));
  add("top", plate(inset(B, 0.0028), zf, hole), strip(hole, [[0, zf - 0.003], [0, zf]], -1));
  for (const s of [-1, 1]) { const e = strip(B, [[0, zf - 0.0036], [0, zf - 0.0012], [0.0004, zf - 0.0004], [0.0012, zf], [0.003, zf]]); add("binding", s > 0 ? e : e.applyMatrix4(new THREE.Matrix4().makeScale(-1, 1, -1))); }
  add("back", strip(ring(0.056, HOLE, n / 2), [[0, -zf + 0.012], [0, zf - 0.003]], -1), plate(ring(0.056, HOLE, n / 2), -zf + 0.012));
  add("top", slab(guard(fine ? 120 : 48), zf, zf + 0.0013, 0.0007));
  // the bridge, its belly toward the tail; the saddle a hair aslant; six pins
  const belly = smooth([[-0.079, 0.146], [-0.05, 0.1405], [0, 0.1355], [0.05, 0.1405], [0.079, 0.146], [0.081, 0.156], [0.078, 0.1665], [0.03, 0.17], [-0.03, 0.17], [-0.078, 0.1665], [-0.081, 0.156]], fine ? 96 : 40, fine ? 8 : 2);
  add("board", slab(belly, zf, zf + 0.0085, 0.0022));
  add("binding", box(0.074, 0.0028, 0.005, 0, 0, 0).rotateZ(-0.03).translate(0, BRIDGE + 0.005, zf + 0.0105));
  const tie = BRIDGE - 0.0085;
  for (let k = 0; k < 6; k++) { const x = (k - 2.5) * 0.0108; add("binding", new THREE.SphereGeometry(0.0033, fine ? 14 : 8, fine ? 8 : 5).scale(1, 1, 0.75).translate(x, tie, zf + 0.0092)); add("dark", cyl(0.0011, 0.0011, 0.0005, 0, 0, 0, 8).rotateX(H).translate(x, tie, zf + 0.0117)); }
  // the neck: round behind, thicker into its heel; drawn as rings from the body up to the nut
  {
    const N = fine ? 24 : 12, M = fine ? 22 : 10, pos = [], idx = [];
    for (let j = 0; j <= M; j++) {
      const t = j / M, y = 0.4995 + (NUT + 0.004 - 0.4995) * Math.pow(t, 1.5), w = 0.0275 - 0.006 * ((y - 0.5) / (NUT - 0.5)), heel = Math.exp(-(((y - 0.4995) / 0.034) ** 2)), d = 0.0165 + 0.0035 * (1 - t) + 0.062 * heel;
      for (let i = 0; i <= N; i++) { const a = (i / N) * Math.PI, c = Math.cos(a), s = Math.sin(a); pos.push(Math.sign(c) * Math.pow(Math.abs(c), 0.85) * w * (1 - 0.35 * heel * s), y, zf + 0.004 - Math.pow(s, 0.8) * d); }
    }
    for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) { const a = j * (N + 1) + i, b = a + 1, c = a + N + 1; idx.push(a, b, c, b, c + 1, c); }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array((pos.length / 3) * 2), 2)); g.setIndex(idx); g.computeVertexNormals();
    add("neck", g);
  }
  // fingerboard, its frets and dots, the nut
  const y0 = 0.392, wide = (y) => 0.0282 - (0.0067 * (y - y0)) / (NUT - y0);
  add("board", slab([[-wide(y0), y0], [wide(y0), y0], [wide(NUT), NUT], [-wide(NUT), NUT]].flatMap(([x, y], i, a) => { const [u, v] = a[(i + 1) % 4]; return [0, 0.02, 0.5, 0.98].map((t) => [x + (u - x) * t, y + (v - y) * t]); }), zf, zf + 0.0072, 0.0009));
  const scale = NUT - BRIDGE - 0.005;
  for (let k = 1; k <= 20; k++) {
    const y = NUT - scale * (1 - Math.pow(2, -k / 12)), w = wide(y) - 0.0004;
    if (y < y0 + 0.004) break;
    add("fret", new THREE.CylinderGeometry(0.00115, 0.00115, w * 2, fine ? 8 : 5, 1).rotateZ(H).translate(0, y, zf + 0.0072));
    const by = y + 0.5 * scale * (Math.pow(2, -(k - 1) / 12) - Math.pow(2, -k / 12));
    if ([3, 5, 7, 9, 15].includes(k)) add("binding", cyl(0.003, 0.003, 0.0005, 0, 0, 0, 14).rotateX(H).translate(0, by, zf + 0.0072));
    if (k === 12) for (const s of [-1, 1]) add("binding", cyl(0.003, 0.003, 0.0005, 0, 0, 0, 14).rotateX(H).translate(s * 0.0115, by, zf + 0.0072));
  }
  add("binding", box(0.0432, 0.0048, 0.0095, 0, NUT + 0.0024, zf + 0.0048));
  // the head, laid back from the nut: dark wood over the neck's own, three pegs to a side
  const head = (name, ...g) => add(name, ...g.flat().map((q) => q.applyMatrix4(new THREE.Matrix4().makeTranslation(0, NUT + 0.004, zf).multiply(new THREE.Matrix4().makeRotationX(LEAN)))));
  const crest = smooth([[-0.0215, 0], [0.0215, 0], [0.026, 0.012], [0.034, 0.03], [0.0355, 0.06], [0.0365, 0.1], [0.0375, 0.14], [0.036, 0.163], [0.02, 0.1665], [0, 0.171], [-0.02, 0.1665], [-0.036, 0.163], [-0.0375, 0.14], [-0.0365, 0.1], [-0.0355, 0.06], [-0.034, 0.03], [-0.026, 0.012]], fine ? 120 : 48, fine ? 6 : 1);
  head("neck", strip(crest, [[0.001, -0.0125], [0, -0.0115], [0, 0.0002]]), plate(inset(crest, 0.001), -0.0125, null, true));
  head("board", slab(crest, 0.0002, 0.0024, 0.0006));
  const post = [];
  for (const s of [-1, 1]) for (let k = 0; k < 3; k++) {
    const y = 0.036 + k * 0.047, x = s * 0.0215, m = fine ? 18 : 9; post[s < 0 ? 2 - (2 - k) : 3 + k] = [x, y];
    head("fret", cyl(0.0056, 0.0062, 0.0016, 0, 0, 0, m).rotateX(H).translate(x, y, 0.0032), cyl(0.003, 0.003, 0.0125, 0, 0, 0, m).rotateX(H).translate(x, y, 0.0088), box(0.012, 0.0165, 0.0085, x + s * 0.001, y, -0.0168), rod(V3(x, y, -0.0168), V3(s * 0.0475, y, -0.0168), 0.0021, 8), cyl(0.0034, 0.0026, 0.003, 0, 0, 0, 10).rotateZ(H).translate(s * 0.0465, y, -0.0168));
    head("binding", new THREE.SphereGeometry(1, fine ? 18 : 9, fine ? 12 : 6).scale(0.0088, 0.0098, 0.0037).translate(s * 0.0555, y, -0.0168));
  }
  // the strings, thick to thin: pin, saddle, nut, post, and a turn or two round it
  const M = new THREE.Matrix4().makeTranslation(0, NUT + 0.004, zf).multiply(new THREE.Matrix4().makeRotationX(LEAN));
  for (let k = 0; k < 6; k++) {
    const u = (k - 2.5) / 2.5, r = [0.00068, 0.00056, 0.00046, 0.00038, 0.00033, 0.0003][k], [px, py] = k < 3 ? post[k] : post[3 + (5 - k)], q = fine ? 6 : 4;
    const a = V3((k - 2.5) * 0.0108, tie + 0.001, zf + 0.0095), b = V3(u * 0.027, BRIDGE + 0.005, zf + 0.0133), c = V3(u * 0.0178, NUT + 0.002, zf + 0.0099), d = V3(px - Math.sign(px) * 0.0032, py, 0.0098).applyMatrix4(M);
    add("string", rod(a, b, r, q), rod(b, c, r, q), rod(c, d, r, q));
    if (fine) for (let w = 0; w < 3; w++) head("string", new THREE.TorusGeometry(0.0034, r * 0.9, 5, 14).translate(px, py, 0.0092 - w * r * 2.1));
  }
  return out;
}
