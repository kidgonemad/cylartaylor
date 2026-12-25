// A thinned shape's facings put right: where a corner was drawn together with
// one round an edge, its facing bends the whole sheet (it shone where it
// should not). Such a corner is given to each of its faces alone, with that
// face's own facing. node mend.mjs in.glb out.glb [how far one may lean, cosine]
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready]); const [, , src, out, lean = "0.8"] = process.argv, io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D });
const d = await io.read(src), say = []; await d.transform(F.dequantize());
for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  const acc = p.listSemantics().map((s) => [s, p.getAttribute(s)]), P = p.getAttribute("POSITION").getArray(), N = p.getAttribute("NORMAL").getArray(), I = new Uint32Array(p.getIndices().getArray()), n0 = P.length / 3, extra = [], seen = new Map(), keep = []; let mended = 0;
  for (let i = 0; i < I.length; i += 3) {
    const [a, b, c] = [I[i], I[i + 1], I[i + 2]].map((k) => [P[k * 3], P[k * 3 + 1], P[k * 3 + 2]]), u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]); let f = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]; const l = Math.hypot(...f); if (l < 1e-10) continue; f = f.map((v) => v / l);
    for (let j = 0; j < 3; j++) { const v = I[i + j]; if (N[v * 3] * f[0] + N[v * 3 + 1] * f[1] + N[v * 3 + 2] * f[2] < +lean) { const key = v + ":" + f.map((q) => Math.round(q * 12)); if (!seen.has(key)) { seen.set(key, n0 + extra.length); extra.push([v, f]); } I[i + j] = seen.get(key); mended++; } }
    keep.push(I[i], I[i + 1], I[i + 2]);
  }
  for (const [s, a] of acc) { const k = a.getElementSize(), was = a.getArray(), now = new Float32Array((n0 + extra.length) * k); now.set(was); extra.forEach(([v, f], i) => { for (let j = 0; j < k; j++) now[(n0 + i) * k + j] = s === "NORMAL" ? f[j] : was[v * k + j]; }); a.setArray(now).setNormalized(false); }
  p.getIndices().setArray(new Uint32Array(keep)); say.push(`${m.getName()} ${keep.length / 3} triangles, ${mended} corners mended, ${extra.length} new`);
}
await d.transform(F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14 })); await io.write(out, d); console.log(say.join("; "), fs.statSync(out).size >> 10, "KB");
