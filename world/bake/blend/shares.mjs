// As pack.mjs, the phone's file lightened sheet by sheet: node shares.mjs in.glb <models/name> <sheet>=<share> ... [slip=<how far a corner may move, in metres>]
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D, MeshoptSimplifier: S } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready, S.ready]); const [, , src, out, ...rest] = process.argv, want = Object.fromEntries(rest.map((r) => r.split("="))), slip = +(want.slip ?? 0.004), io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D });
for (const tag of ["", "1"]) {
  const d = await io.read(src), said = []; await d.transform(F.weld());
  for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const name = p.getMaterial().getName(), share = +(want[name] ?? 1), n = p.getIndices().getCount();
    if (tag && share < 1) {
      const P = new Float32Array(p.getAttribute("POSITION").getArray()), N = p.getAttribute("NORMAL").getArray(), U = p.getAttribute("TEXCOORD_0").getArray(), k = P.length / 3, A = new Float32Array(k * 5); for (let i = 0; i < k; i++) A.set([N[3 * i], N[3 * i + 1], N[3 * i + 2], U[2 * i], U[2 * i + 1]], i * 5);
      // (turning a normal costs little, slipping on the sheet much: the sheet carries the look)
      const [I] = S.simplifyWithAttributes(new Uint32Array(p.getIndices().getArray()), P, 3, A, 5, [0.012, 0.012, 0.012, 0.35, 0.35], null, Math.round((n * share) / 3) * 3, slip, ["ErrorAbsolute"]); p.getIndices().setArray(new Uint32Array(I));
    }
    said.push(name + " " + p.getIndices().getCount() / 3);
  }
  await d.transform(F.dedup({ propertyTypes: ["Accessor", "Mesh", "Texture"] }), F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14 }));
  await io.write(out + tag + ".glb", d); console.log(tag || "full", said.join(", "), fs.statSync(out + tag + ".glb").size >> 10, "KB");
}
