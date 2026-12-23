// The thickets -> models/thicket.bin, thicket1.bin: shrubs, ferns, broad leaves
// and seed grasses, each one grown by Squall's own growth code (its hillside
// worker, used with permission) and set down here as a mesh. What it grows is a
// list of cards, sixteen numbers each: root, across, along, tint, which picture,
// its beat, how high on the plant, how big the plant.
// node thicket.mjs growth.worker.js outdir
import fs from "fs"; import vm from "vm";
const [, , src, dir] = process.argv;
let code = fs.readFileSync(src, "utf8");
const open = "self.onmessage=";
if (code.split(open).length !== 2) throw new Error("not the worker this was written for");
code = code.replace(open, "self.fv={shrub:Xs,list:ae,sprigs:Ts,twigs:js,floor:ei,height:H};self.onmessage=");
const self = { postMessage() {} }, ctx = { self, console, Math, Float32Array, Int32Array, Uint8Array, Uint16Array, Uint32Array, Int8Array, Int16Array, Uint8ClampedArray, Float64Array, ArrayBuffer, DataView, Number, isNaN, Infinity };
vm.createContext(ctx); vm.runInContext(code, ctx);
const G = self.fv, flat = (chunks) => { const a = []; for (const c of chunks) for (const v of c.instances ?? c) a.push(v); return a; };

/** Cards to corners. sheet: how a picture's number finds its cell. steps: how many times a card may bend along its length. */
function mesh(cards, [ox, oy, oz], tall, { sheet, steps, stem = null, up = 0.45, mean, droop = 0 }) {
  const P = [], N = [], U = [], C = [], F = [], I = [];
  for (let c = 0; c < cards.length; c += 16) {
    const v = cards.slice(c, c + 16), root = [v[0] - ox, v[1] - oy, v[2] - oz], A = [v[3], v[4], v[5]], L = [v[6], v[7], v[8]], kind = v[12];
    const cr = [A[1] * L[2] - A[2] * L[1], A[2] * L[0] - A[0] * L[2], A[0] * L[1] - A[1] * L[0]], cl = Math.hypot(...cr) || 1, n = cr.map((x) => x / cl);
    const wide = Math.hypot(...A), at = P.length / 3, isStem = kind < 0, s = isStem ? 1 : steps;
    let side = A;
    if (isStem) { const l = [L[2], 0, -L[0]], q = Math.hypot(...l) || 1; side = q < 1e-4 ? [v[3], 0, 0] : l.map((x) => (x / q) * v[3]); if (Math.hypot(L[0], L[2]) < 1e-4) side = [v[3], 0, 0]; }
    for (const turn of isStem ? [0, 1] : [0]) { // (a twig is two crossed slips: it has no edge-on)
      if (turn) { const m = Math.hypot(...L) || 1, d = L.map((x) => x / m); side = [d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0]]; }
      const base = P.length / 3;
      for (let j = 0; j <= s; j++) for (const e of [-0.5, 0.5]) {
        const y = j / s, curl = 0.25 - 0.034, w = isStem ? 1 + (v[4] - 1) * y : 1, b = isStem ? 0 : wide * (0.28 * curl * y - 0.145 * y * (1 - y));
        const p = [0, 1, 2].map((i) => root[i] + side[i] * e * w + L[i] * y + n[i] * b);
        // (a frond bows over under its own weight: out along the way it leans, and down)
        if (droop && !isStem) { const out = Math.hypot(L[0], L[2]) || 1e-3, len = Math.hypot(...L), q = droop * y * y * len; p[0] += (L[0] / out) * q * 0.7; p[2] += (L[2] / out) * q * 0.7; p[1] -= q * 0.75; }
        P.push(...p);
        // (lit as part of the round of the plant, not as the flat card it is)
        const o = [p[0], (p[1] - tall * 0.35) * 0.9, p[2]], ol = Math.hypot(...o) || 1, m = [0, 1, 2].map((i) => o[i] / ol + (i === 1 ? up : 0) + n[i] * 0.35 * Math.sign(n[1] || 1)), ml = Math.hypot(...m) || 1;
        N.push(...m.map((x) => x / ml));
        U.push(...(isStem ? stem : sheet(kind, e + 0.5, y)));
        const h = Math.min(1.22, Math.max(0, (p[1]) / Math.max(0.02, tall)));
        C.push(...[9, 10, 11].map((i) => Math.pow(Math.max(0, v[i] / mean), isStem ? 1.5 : 1.9)));
        F.push((v[13] / 6.2832) % 1, h, (0.5 + 0.5 * Math.min(1, h)) * (0.8 + 0.2 * y), y);
      }
      for (let j = 0; j < s; j++) { const q = base + j * 2; I.push(q, q + 1, q + 2, q + 2, q + 1, q + 3); }
    }
  }
  return { P, N, U, C, F, I };
}
const cell4 = (k, u, y) => [((k % 4) + 0.012 + 0.976 * u) / 4, (Math.floor(k / 4) + 1 - (0.004 + 0.992 * y)) / 4];
const cell8 = (k, u, y) => [((k % 4) + (k >= 16 ? 4 : 0) + 0.012 + 0.976 * u) / 8, (Math.floor((k % 16) / 4) + 1 - (0.004 + 0.992 * y)) / 4];
const STEM = [(4 + 1.5) / 8, 3.5 / 4]; // a plain grey place in the second sheet

const meanOf = (a) => { let s = 0; for (let i = 0; i < a.length; i += 16) s += (a[i + 9] + a[i + 10] + a[i + 11]) / 3; return s / (a.length / 16); };
const plants = [];
// shrubs: three kinds, four sizes, some turning gold
const SHRUBS = [[4, 1.55, 0.2, 11], [4, 1.05, 0.85, 12], [4, 0.72, 0.6, 13], [5, 1.8, 0, 21], [5, 1.15, 0, 22], [5, 0.7, 0, 23], [6, 1.45, 0, 31], [6, 0.95, 0, 32], [6, 0.6, 0, 33]];
for (const [kind, h, gold, k] of SHRUBS) {
  const x = -31 + k * 1.7, z = 17 + k * 0.9, y = G.height(x, z) - 0.03, L = new G.list(); G.shrub(L, { x, z, h, kind, gold, seed: 7919 * k + 13 }, []);
  const cards = [...L.data], mean = meanOf(cards), near = [...flat(G.sprigs(cards))], twig = [...G.twigs(cards)];
  plants.push({ name: "shrub", kind, h, o: [x, y, z], far: cards, near: near.concat(twig), mean });
}
// what grows low: gathered off a few squares of its hillside floor, plant by plant
const low = new Map();
for (let tx = -30; tx < 30; tx += 2) for (let tz = -30; tz < 30; tz += 4) { let r; try { r = G.floor(tx, tz); } catch { continue; } const a = flat(r.fronds); for (let i = 0; i < a.length; i += 16) { const key = a[i].toFixed(3) + a[i + 2].toFixed(3); (low.get(key) ?? low.set(key, []).get(key)).push(...a.slice(i, i + 16)); } }
const kindOf = (a) => { const k = a[12]; return k < 8 ? "strap" : k < 12 ? "fern" : k < 16 ? "straw" : k < 20 ? "jag" : k < 24 ? "dock" : "nettle"; };
const by = {}; for (const a of low.values()) (by[kindOf(a)] ??= []).push(a);
console.log("low plants", Object.fromEntries(Object.entries(by).map(([k, v]) => [k, v.length])));
for (const [k, want, least] of [["fern", 4, 7], ["jag", 3, 5], ["dock", 3, 5], ["nettle", 3, 5], ["strap", 2, 6]]) {
  const L = (by[k] ?? []).filter((a) => a.length / 16 >= least).sort((a, b) => b[15] - a[15]); // (big ones first)
  for (let i = 0; i < want && L.length; i++) { const a = L[Math.floor((i / want) * Math.min(L.length, want * 6))], h = Math.max(...Array.from({ length: a.length / 16 }, (_, j) => a[j * 16 + 7])); plants.push({ name: k, kind: a[12], h, o: [a[0], a[1], a[2]], far: a, near: a, mean: meanOf(a), low: true }); }
}
// tussocks with their seed heads: the hillside's own way with them, two crossed pictures and one more
for (const [k, h, w] of [[8, 0.62, 0.7], [9, 0.6, 0.66], [10, 0.58, 0.7], [11, 0.78, 0.74], [15, 0.82, 0.74], [14, 0.6, 0.64]]) {
  const a = [], R = ((s) => () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646)(k * 977 + 5);
  for (let i = 0; i < 3; i++) { const t = i * 1.05 + R() * 0.4, lean = (R() - 0.5) * 0.25 * h; a.push(Math.sin(t) * 0.05, -0.02, Math.cos(t) * 0.05, Math.cos(t) * w, 0, Math.sin(t) * w, -Math.sin(t) * lean, h * (0.86 + 0.28 * R()), Math.cos(t) * lean, 1, 1, 0.97, k, R() * 6.28, 0, h); }
  plants.push({ name: "tuft", kind: k, h, o: [0, 0, 0], far: a, near: a, mean: 1 });
}
for (const [tag, fine] of [["", 1], ["1", 0]]) {
  const head = [], buf = []; let off = 0, tris = [0, 0];
  const put = (A) => { const b = Buffer.from(A.buffer, A.byteOffset, A.byteLength), o = off, pad = (4 - (b.length % 4)) % 4; buf.push(b, Buffer.alloc(pad)); off += b.length + pad; return o; };
  for (const p of plants) {
    const sheet = p.low ? cell8 : cell4, sets = [];
    for (const [cards, s, sh] of [[p.far, p.low ? (fine ? 5 : 2) : p.name === "tuft" ? 2 : fine ? 2 : 1, sheet], ...(fine && p.name === "shrub" ? [[p.near, 2, cell8]] : [])]) {
      const g = mesh(cards, p.o, p.h, { sheet: sh, steps: s, stem: STEM, mean: p.mean, droop: { fern: 0.75, strap: 0.55, dock: 0.35, jag: 0.35, nettle: 0.1 }[p.name] ?? 0 }), n = g.P.length / 3, size = Math.max(...g.P.map(Math.abs));
      const P = Int16Array.from(Array.from({ length: n * 4 }, (_, i) => (i % 4 === 3 ? 0 : (g.P[Math.floor(i / 4) * 3 + (i % 4)] / size) * 32767)));
      const N = Int8Array.from(Array.from({ length: n * 4 }, (_, i) => (i % 4 === 3 ? 0 : g.N[Math.floor(i / 4) * 3 + (i % 4)] * 127)));
      const C = Uint8Array.from(Array.from({ length: n * 4 }, (_, i) => (i % 4 === 3 ? 255 : Math.min(255, g.C[Math.floor(i / 4) * 3 + (i % 4)] * 100))));
      const F = Uint8Array.from(g.F, (v) => Math.max(0, Math.min(255, (v / 1.25) * 255)));
      if (n > 65535) throw new Error("too many corners");
      sets.push({ n, m: g.I.length, s: +size.toFixed(4), p: put(P), q: put(N), u: put(Uint16Array.from(g.U, (v) => Math.max(0, Math.min(1, v)) * 65535)), c: put(C), f: put(F), i: put(Uint16Array.from(g.I)) });
    }
    head.push({ name: p.name, kind: p.kind, h: +p.h.toFixed(3), low: p.low ? 1 : 0, sets });
    if (fine) console.log(p.name, p.kind, p.h.toFixed(2), sets.map((s) => s.m / 3 + " tri").join(" near "));
  }
  let h = Buffer.from(JSON.stringify(head)); h = Buffer.concat([h, Buffer.alloc((4 - (h.length % 4)) % 4, 32)]);
  const e = Buffer.alloc(4); e.writeUInt32LE(h.length); const all = Buffer.concat([e, h, ...buf]);
  fs.writeFileSync(`${dir}/thicket${tag}.bin`, all); console.log("thicket" + tag, (all.length / 1e6).toFixed(2), "MB", head.length, "plants");
}
