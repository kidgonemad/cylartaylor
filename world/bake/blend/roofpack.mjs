// roof.py's file made small for the page: node roofpack.mjs in.glb <models/name>
// -> name.glb and name1.glb, the phone's with the chimney (which nobody stands
// close to) in fewer faces and the rest thinned only where it is flat.
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D, MeshoptSimplifier: S } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready, S.ready]); const [, , src, out] = process.argv, io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D });
for (const tag of ["", "1"]) {
  const d = await io.read(src), say = []; await d.transform(F.weld(), F.dedup());
  for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    if (tag) F.simplifyPrimitive(p, { simplifier: S, ...({ stone: { ratio: 0.45, error: 0.0016 }, glow: { ratio: 0.5, error: 0.002 }, steel: { ratio: 0.8, error: 0.00006 } }[m.getName()] ?? { ratio: 0.75, error: 0.0004 }), lockBorder: false });
    say.push(m.getName() + " " + p.getIndices().getCount() / 3);
  }
  await d.transform(F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: 14, quantizeNormal: 8, quantizeTexcoord: 13 }));
  await io.write(out + tag + ".glb", d); console.log(tag || "full", say.join(", "), fs.statSync(out + tag + ".glb").size >> 10, "KB");
}
