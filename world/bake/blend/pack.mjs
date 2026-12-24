// A file from Blender made small for the page: node pack.mjs in.glb <models/name> <phone's share of the triangles> [how far a corner may slip, of the shape's own size]
// -> name.glb, name1.glb (quantised, meshopt; read by built.js). npm i --prefix <dir> @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer, NODE_DIR=<dir>
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D, MeshoptSimplifier: S } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready, S.ready]); const [, , src, out, share = "0.45", slip = "0.0012"] = process.argv, io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D });
for (const [tag, k] of [["", 1], ["1", +share]]) {
  const d = await io.read(src); await d.transform(F.weld(), F.dedup({ propertyTypes: ["Accessor", "Mesh", "Texture"] }), ...(k < 1 ? [F.simplify({ simplifier: S, ratio: k, error: +slip, lockBorder: false })] : []), F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14 }));
  await io.write(out + tag + ".glb", d); let t = 0; for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) t += p.getIndices().getCount() / 3; console.log(tag || "full", t, "triangles", fs.statSync(out + tag + ".glb").size >> 10, "KB");
}
