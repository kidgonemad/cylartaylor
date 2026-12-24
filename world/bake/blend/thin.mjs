// A file from Blender for the phone, each shape thinned by its own share: node thin.mjs in.glb out.glb '{"shape": 0.3}' (not named: as it is)
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D, MeshoptSimplifier: S } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready, S.ready]); const [, , src, out, shares] = process.argv, share = JSON.parse(shares), io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D }), d = await io.read(src);
await d.transform(F.weld()); let t = 0;
for (const n of d.getRoot().listNodes()) for (const p of n.getMesh()?.listPrimitives() ?? []) { const k = share[n.getName().split(".")[0]]; if (k) F.simplifyPrimitive(p, { simplifier: S, ratio: k, error: 0.002 }); const c = p.getIndices().getCount() / 3; t += c; console.log(n.getName(), c); }
await d.transform(F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14 }));
await io.write(out, d); console.log(t, "triangles", fs.statSync(out).size >> 10, "KB");
