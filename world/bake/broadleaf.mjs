// The broadleaf trees at the wood's edge and along the shore -> models/broadleaf.bin,
// broadleaf1.bin (a phone's). Grown limb by limb by Squall's own tree code (used
// with permission), which is cut out of its bundle here, not kept in this place.
// node broadleaf.mjs squall/index.js outdir acorn.mjs three.module.js meshopt_simplifier.module.js
import fs from "fs"; import os from "os"; import path from "path"; import { pathToFileURL as url } from "url";
const [, , src, dir, acornAt, threeAt, meshoptAt] = process.argv;
const { parse } = await import(url(acornAt)), { MeshoptSimplifier: S } = await import(url(meshoptAt));
await S.ready; S.useExperimentalFeatures = true;

// ---- its tree maker, and all that leans on
const t = fs.readFileSync(src, "utf8"), D = new Map(), imp = new Map(), used = new Set(), got = new Map(), want = ["Ha"];
for (const n of parse(t, { ecmaVersion: "latest", sourceType: "module" }).body) {
  if (n.type === "ImportDeclaration") for (const s of n.specifiers) imp.set(s.local.name, 1);
  else if (n.type === "FunctionDeclaration" || n.type === "ClassDeclaration") D.set(n.id.name, { t: t.slice(n.start, n.end), n });
  else if (n.type === "VariableDeclaration") for (const d of n.declarations) if (d.id.type === "Identifier") D.set(d.id.name, { t: `var ${t.slice(d.start, d.end)};`, n: d });
}
const names = (n, s = new Set()) => { if (!n || typeof n !== "object") return s; if (n.type === "Identifier") s.add(n.name); for (const k in n) if (k !== "type" && typeof n[k] === "object") names(n[k], s); return s; };
while (want.length) { const w = want.pop(); if (got.has(w)) continue; if (imp.has(w)) { used.add(w); continue; } const d = D.get(w); if (!d) continue; got.set(w, d); want.push(...names(d.n)); }
const THREES = { mt: "InstancedBufferGeometry", vs: "Uint32BufferAttribute", ge: "Float32BufferAttribute", Jt: "FloatType", It: "RGBAFormat", Tt: "DataTexture", Se: "Vector3", gs: "CatmullRomCurve3", Co: "Sphere", et: "Box3", ds: "InterleavedBufferAttribute", fs: "InstancedInterleavedBuffer", Ve: "BufferGeometry" };
for (const u of used) if (!THREES[u]) throw new Error("not the bundle this was written for: " + u);
const cut = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "bl-")), "trees.mjs");
fs.writeFileSync(cut, `import { ${Object.entries(THREES).map(([k, v]) => `${v} as ${k}`).join(", ")} } from ${JSON.stringify(url(threeAt).href)};\n` + [...got.values()].sort((a, b) => a.n.start - b.n.start).map((x) => x.t).join("\n") + "\nexport { Ha };\n");
const { Ha: grow } = await import(url(cut));

// ---- four of them: how tall, how wide, how far it leans, which way of growing
const TREES = [["a", 0, 8.4, 4.3, -0.35, 11], ["c", 2, 7.8, 3.7, -0.25, 47], ["east", 0, 6.4, 4.0, 0.15, 83], ["d", 1, 4.6, 2.5, 0.2, 131]];
const cell4 = (k, u, y) => [((k % 4) + 0.012 + 0.976 * u) / 4, (Math.floor(k / 4) + 1 - (0.004 + 0.992 * y)) / 4];
const cell8 = (k, u, y) => [((k % 4) + 0.012 + 0.976 * u) / 8, (Math.floor((k % 16) / 4) + 1 - (0.004 + 0.992 * y)) / 4];
function cards(a, h, mid, R, { sheet, steps, every = 1, big = 1 }) {
  const P = [], N = [], U = [], C = [], F = [], I = []; let mean = 0;
  for (let i = 0; i < a.length; i += 16) mean += (a[i + 9] + a[i + 10] + a[i + 11]) / 3; mean /= a.length / 16;
  for (let c = 0; c < a.length; c += 16 * every) {
    const v = a.subarray(c, c + 16), A = [v[3], v[4], v[5]].map((x) => x * big), L = [v[6], v[7], v[8]].map((x) => x * big), cr = [A[1] * L[2] - A[2] * L[1], A[2] * L[0] - A[0] * L[2], A[0] * L[1] - A[1] * L[0]], cl = Math.hypot(...cr) || 1, n = cr.map((x) => x / cl), wide = Math.hypot(...A), base = P.length / 3;
    for (let j = 0; j <= steps; j++) for (const e of [-0.5, 0.5]) {
      const y = j / steps, b = wide * (0.06 * y - 0.145 * y * (1 - y)), p = [0, 1, 2].map((i) => v[i] + A[i] * e + L[i] * y + n[i] * b);
      P.push(...p);
      // (lit as part of the round of the crown; the deeper in it, the darker)
      const o = p.map((x, i) => (x - mid[i]) / R[i]), ol = Math.hypot(...o) || 1, m = [0, 1, 2].map((i) => o[i] / ol + (i === 1 ? 0.35 : 0) + n[i] * 0.4 * Math.sign(n[1] || 1)), ml = Math.hypot(...m) || 1;
      N.push(...m.map((x) => x / ml)); U.push(...sheet(v[12], e + 0.5, y));
      C.push(...[9, 10, 11].map((i) => Math.pow(Math.max(0, v[i] / mean), 1.9)));
      const deep = Math.min(1, Math.max(0, (ol - 0.25) / 0.7));
      F.push((v[13] / 6.2832) % 1, Math.max(0, p[1] / h), (0.3 + 0.7 * deep * deep * (3 - 2 * deep)) * (0.72 + 0.28 * Math.min(1, Math.max(0, (o[1] + 1) / 1.6))), y);
    }
    for (let j = 0; j < steps; j++) { const q = base + j * 2; I.push(q, q + 1, q + 2, q + 2, q + 1, q + 3); }
  }
  return { P, N, U, C, F, I };
}
/** The wood, thinned to so many triangles; its picture runs 16 times over the sheet. */
function wood(g, h, most, off = 0.05) {
  const P = g.attributes.position.array, N = g.attributes.normal.array, U = g.attributes.uv.array, T = g.attributes.aTint.array, n = P.length / 3, at = new Float32Array(n * 5);
  for (let i = 0; i < n; i++) at.set([N[i * 3], N[i * 3 + 1], N[i * 3 + 2], U[i * 2] * 0.5, U[i * 2 + 1] * 0.5], i * 5);
  let I = Uint32Array.from(g.index.array); if (I.length / 3 > most) I = S.simplifyWithAttributes(I, Float32Array.from(P), 3, at, 5, [0.15, 0.15, 0.15, 0.3, 0.3], null, most * 3, off, [])[0];
  const map = new Map(), o = { P: [], N: [], U: [], C: [], F: [], I: [] }; let mu = Infinity, mv = Infinity;
  for (const i of I) mu = Math.min(mu, U[i * 2]), mv = Math.min(mv, U[i * 2 + 1]); mu = Math.floor(mu); mv = Math.floor(mv);
  for (const i of I) {
    if (!map.has(i)) { map.set(i, map.size); o.P.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); o.N.push(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]); o.U.push((U[i * 2] - mu) / 16, (U[i * 2 + 1] - mv) / 16); o.C.push(T[i * 3], T[i * 3 + 1], T[i * 3 + 2]); const y = P[i * 3 + 1] / h; o.F.push(0, Math.max(0, y), 1, 0); }
    o.I.push(map.get(i));
  }
  return o;
}
const trees = TREES.map(([id, species, h, w, lean, seed]) => {
  const g = grow({ id, x: 0, z: 0, h, w, lean, seed, species }), sp = g.leaves.attributes.aRoot.data.array, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (let i = 0; i < sp.length; i += 16) for (let k = 0; k < 3; k++) lo[k] = Math.min(lo[k], sp[i + k]), hi[k] = Math.max(hi[k], sp[i + k]);
  return { h, sp, tips: g.tips.attributes.aRoot.data.array, rings: g.rings, mid: lo.map((x, k) => (x + hi[k]) / 2), R: lo.map((x, k) => (hi[k] - x) / 2) };
});
for (const [tag, fine] of [["", 1], ["1", 0]]) {
  const head = [], buf = []; let off = 0;
  const put = (A) => { const b = Buffer.from(A.buffer, A.byteOffset, A.byteLength), o = off, pad = (4 - (b.length % 4)) % 4; buf.push(b, Buffer.alloc(pad)); off += b.length + pad; return o; };
  for (const [i, k] of trees.entries()) {
    if (!fine && (i === 1 || i === 2)) continue;
    const S4 = { sheet: cell4, steps: 1 }, parts = fine
      ? { spray: [cards(k.sp, k.h, k.mid, k.R, { ...S4, steps: 2 }), cards(k.sp, k.h, k.mid, k.R, S4)], tips: [cards(k.tips, k.h, k.mid, k.R, { sheet: cell8, steps: 1 })], wood: [wood(k.rings[1], k.h, 10000), wood(k.rings[2], k.h, 2200)] }
      : { spray: [cards(k.sp, k.h, k.mid, k.R, S4), cards(k.sp, k.h, k.mid, k.R, { ...S4, every: 2, big: 1.35 })], wood: [wood(k.rings[2], k.h, 2200), wood(k.rings[2], k.h, 800, 1)] };
    const e = { h: k.h, size: 0, parts: {} };
    for (const L of Object.values(parts)) for (const g of L) for (const x of g.P) e.size = Math.max(e.size, Math.abs(x)); // (one size for all of a tree's parts, so they stay together)
    for (const [name, L] of Object.entries(parts)) e.parts[name] = L.map((g) => {
      const n = g.P.length / 3; if (n > 65535) throw new Error("too many corners");
      const four = (T, a, by, w, most) => T.from({ length: n * 4 }, (_, j) => (j % 4 === 3 ? w : Math.min(most, a[Math.floor(j / 4) * 3 + (j % 4)] * by)));
      return { n, m: g.I.length, p: put(four(Int16Array, g.P, 32767 / e.size, 0, 32767)), q: put(four(Int8Array, g.N, 127, 0, 127)), u: put(Uint16Array.from(g.U, (v) => Math.max(0, Math.min(1, v)) * 65535)), c: put(four(Uint8Array, g.C, 100, 255, 255)), f: put(Uint8Array.from(g.F, (v) => Math.max(0, Math.min(255, (v / 1.25) * 255)))), i: put(Uint16Array.from(g.I)) };
    });
    e.size = +e.size.toFixed(4); head.push(e);
    console.log(tag || "0", TREES[i][0], "h", k.h, "wide", (k.R[0] * 2).toFixed(1), Object.entries(e.parts).map(([a, L]) => a + " " + L.map((s) => s.m / 3).join("/")).join("  "));
  }
  let h = Buffer.from(JSON.stringify(head)); h = Buffer.concat([h, Buffer.alloc((4 - (h.length % 4)) % 4, 32)]);
  const l = Buffer.alloc(4); l.writeUInt32LE(h.length); const all = Buffer.concat([l, h, ...buf]);
  fs.writeFileSync(`${dir}/broadleaf${tag}.bin`, all); console.log("broadleaf" + tag, (all.length / 1e6).toFixed(2), "MB");
}
