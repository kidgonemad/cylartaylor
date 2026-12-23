// Two stumps and two felled logs from Rainy Worlds' campsite (used with
// permission; the files name only the tool that made them) -> set into
// models/flora.bin and flora1.bin, in the same form as the scans there: shared
// corners, a full index and a light one for afar.
// node deadwood.mjs folder-with-camper-stumps-and-camper-logs models-dir
import fs from "fs";
const { MeshoptSimplifier: S } = await import(process.env.MESHOPT ?? "meshoptimizer");
await S.ready; S.useExperimentalFeatures = true;
const [, , src, dir] = process.argv;
// name: file, how long or high in metres, along which axis, triangles near and far on a computer, on a phone
const LIST = [["stump", "camper-stumps/cut", 0.58, 1, 5140, 700, 1100, 300], ["stumpB", "camper-stumps/broken", 1.15, 1, 5248, 900, 1300, 340], ["logA", "camper-logs/long", 3.1, 2, 5735, 900, 1300, 320], ["logB", "camper-logs/short", 1.9, 0, 5512, 800, 1200, 300]];
for (const [tag, a, b] of [["", 4, 5], ["1", 6, 7]]) {
  const f = `${dir}/flora${tag}.bin`, raw = fs.readFileSync(f), hl = raw.readUInt32LE(0), old = JSON.parse(raw.subarray(4, 4 + hl).toString()), base = 4 + hl, buf = [];
  let off = 0;
  const put = (A) => { const c = Buffer.from(A.buffer, A.byteOffset, A.byteLength), o = off, pad = (4 - (c.length % 4)) % 4; buf.push(c, Buffer.alloc(pad)); off += c.length + pad; return o; };
  const head = {};
  for (const [name, L] of Object.entries(old)) if (!LIST.some((l) => l[0] === name)) head[name] = L.map((h) => { const t = (o, n) => put(raw.subarray(base + o, base + o + n)); return { ...h, p: t(h.p, h.n * 8), q: t(h.q, h.n * 4), u: t(h.u, h.n * 4), i0: t(h.i0, h.m0 * 2), i1: t(h.i1, h.m1 * 2) }; });
  for (const l of LIST) {
    const g = fs.readFileSync(`${src}/${l[1]}.glb`), n0 = g.readUInt32LE(12), j = JSON.parse(g.subarray(20, 20 + n0).toString()), at = 20 + n0 + 8;
    const acc = (i) => { const c = j.accessors[i], v = j.bufferViews[c.bufferView], T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5122: Int16Array, 5120: Int8Array }[c.componentType], k = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[c.type], w = T.BYTES_PER_ELEMENT, st = v.byteStride || k * w, o = at + (v.byteOffset || 0) + (c.byteOffset || 0), out = new (T === Uint32Array || (T === Uint16Array && k === 1) ? T : Float32Array)(c.count * k), dv = new DataView(g.buffer, g.byteOffset);
      const get = { 5126: "getFloat32", 5125: "getUint32", 5123: "getUint16", 5122: "getInt16", 5120: "getInt8" }[c.componentType], div = c.normalized ? { 5123: 65535, 5122: 32767, 5120: 127 }[c.componentType] : 1;
      for (let i = 0; i < c.count; i++) for (let q = 0; q < k; q++) out[i * k + q] = dv[get](o + i * st + q * w, true) / div; return out; };
    const pr = j.meshes[0].primitives[0], P = acc(pr.attributes.POSITION), N = acc(pr.attributes.NORMAL), U = acc(pr.attributes.TEXCOORD_0), I = Uint32Array.from(acc(pr.indices)), n = P.length / 3;
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; P.forEach((v, i) => { lo[i % 3] = Math.min(lo[i % 3], v); hi[i % 3] = Math.max(hi[i % 3], v); });
    const k = l[2] / (hi[l[3]] - lo[l[3]]), c = [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2], A = new Float32Array(n * 5);
    for (let i = 0; i < n; i++) A.set([N[i * 3], N[i * 3 + 1], N[i * 3 + 2], U[i * 2], U[i * 2 + 1]], i * 5);
    const down = (X, t) => { if (X.length / 3 <= t) return X; const r = S.simplifyWithAttributes(X, P, 3, A, 5, [0.25, 0.25, 0.25, 1, 1], null, t * 3, 1, [])[0]; return r.length / 3 < t * 1.4 ? r : S.simplify(r, P, 3, t * 3, 0.06, ["Prune"])[0]; };
    const I0 = down(I, l[a]), I1 = down(I0, l[b]), map = new Map(), ord = [], re = (X) => Uint16Array.from(X, (i) => { if (!map.has(i)) { map.set(i, ord.length); ord.push(i); } return map.get(i); }), J1 = re(I1), J0 = re(I0);
    const m = Math.max(...[0, 1, 2].map((q) => (hi[q] - c[q]) * k)), p = new Int16Array(ord.length * 4), q = new Int8Array(ord.length * 4), u = new Uint16Array(ord.length * 2);
    ord.forEach((i, e) => { p.set([0, 1, 2].map((d) => (((P[i * 3 + d] - c[d]) * k) / m) * 32767), e * 4); q.set([0, 1, 2].map((d) => N[i * 3 + d] * 127), e * 4); u.set([0, 1].map((d) => Math.min(1, Math.max(0, U[i * 2 + d])) * 65535), e * 2); });
    head[l[0]] = [{ s: +m.toFixed(5), lo: 0, h: +((hi[1] - lo[1]) * k).toFixed(4), n: ord.length, p: put(p), q: put(q), u: put(u), i0: put(J0), m0: J0.length, i1: put(J1), m1: J1.length }];
    console.log(tag || "0", l[0], ord.length, J0.length / 3, J1.length / 3, "uv", Math.min(...U).toFixed(3), Math.max(...U).toFixed(3), "size", [0, 1, 2].map((d) => ((hi[d] - lo[d]) * k).toFixed(2)).join(" x "));
  }
  let h = Buffer.from(JSON.stringify(head)); h = Buffer.concat([h, Buffer.alloc((4 - (h.length % 4)) % 4, 32)]);
  const e = Buffer.alloc(4); e.writeUInt32LE(h.length); fs.writeFileSync(f, Buffer.concat([e, h, ...buf])); console.log("bytes", raw.length, "->", 4 + h.length + off);
}
