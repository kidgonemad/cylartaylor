// As pack.mjs, the phone's file lightened sheet by sheet: node shares.mjs in.glb <models/name> <sheet>=<share> ... [at:<sheet>,<x>,<z>,<within>,<share> ...] [slip=<how far a corner may move, in metres>] [most=<and at the very most, .013>] [bits=<place>,<normal>,<sheet>]
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D, MeshoptSimplifier: S } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready, S.ready]); const [, , src, out, ...rest] = process.argv, zones = rest.filter((r) => r.startsWith("at:")).map((r) => { const [, sheet, x, z, r_, share] = r.split(/[:,]/); return { sheet, x: +x, z: +z, r: +r_, share: +share }; }), want = Object.fromEntries(rest.filter((r) => !r.startsWith("at:")).map((r) => r.split("="))), slip = +(want.slip ?? 0.004), most = +(want.most ?? 0.013), bits = (want.bits ?? "16,10,14").split(",").map(Number), io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D });
for (const tag of ["", "1"]) {
  const d = await io.read(src), said = []; await d.transform(F.weld());
  for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const name = p.getMaterial().getName(), share = +(want[name] ?? 1), n = p.getIndices().getCount();
    if (tag && share < 1) {
      const P = new Float32Array(p.getAttribute("POSITION").getArray()), N = p.getAttribute("NORMAL").getArray(), U = p.getAttribute("TEXCOORD_0").getArray(), k = P.length / 3, A = new Float32Array(k * 5); for (let i = 0; i < k; i++) A.set([N[3 * i], N[3 * i + 1], N[3 * i + 2], U[2 * i], U[2 * i + 1]], i * 5);
      // (turning a normal costs little, slipping on the sheet much: the sheet carries the look; what is held in a hand has a share of its own)
      const all = p.getIndices().getArray(), W = d.getRoot().listNodes().find((q) => q.getMesh() === m).getWorldMatrix(), at = (i) => [0, 2].map((r) => W[r] * P[3 * i] + W[4 + r] * P[3 * i + 1] + W[8 + r] * P[3 * i + 2] + W[12 + r]), Z = zones.filter((z) => z.sheet === name), lots = [...Z, { share }].map((z) => ({ ...z, I: [] }));
      for (let t = 0; t < n; t += 3) { const [x, z] = at(all[t]), k = Z.findIndex((q) => Math.hypot(q.x - x, q.z - z) < q.r); lots[k < 0 ? Z.length : k].I.push(all[t], all[t + 1], all[t + 2]); }
      const out = [];
      for (const q of lots) if (q.I.length) {
        const full = q.I.length, goal = Math.round((full * q.share) / 3) * 3, fine = q.r ? 8 : 1; let I = new Uint32Array(q.I), far = slip / fine, w = 1; // (what will not get light enough may slip a little further, step by step, at last over the seams of its sheet)
        do { [I] = S.simplifyWithAttributes(I, P, 3, A, 5, [0.012 * w, 0.012 * w, 0.012 * w, 0.35 * w, 0.35 * w], null, goal, far, ["ErrorAbsolute", ...(q.r ? ["Prune"] : []), ...(far > (slip / fine) * 2.5 ? ["Permissive"] : [])]); far *= 1.35; w *= 0.7; } while (I.length > goal * 1.08 && far < most);
        for (const i of I) out.push(i); if (q.r) said.push(`(${q.x},${q.z} ${full / 3}>${I.length / 3})`);
      }
      p.getIndices().setArray(new Uint32Array(out));
    }
    said.push(name + " " + p.getIndices().getCount() / 3);
  }
  await d.transform(F.dedup({ propertyTypes: ["Accessor", "Mesh", "Texture"] }), F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: bits[0], quantizeNormal: bits[1], quantizeTexcoord: bits[2] }));
  await io.write(out + tag + ".glb", d); console.log(tag || "full", said.join(", "), fs.statSync(out + tag + ".glb").size >> 10, "KB");
}
