// Lighter copies of a file from Blender, for the phone and for what is far
// off: where pack.mjs stops at every seam of the sheet this one goes across
// them. node lighter.mjs in.glb out.glb <share of the triangles, or name=share,...,share> [largest error, of the shape's size] [far: loose small parts may go too]
import { createRequire } from "module"; import { pathToFileURL } from "url"; import fs from "fs";
const R = createRequire((process.env.NODE_DIR ?? "/tmp/blend-node") + "/x.js"), get = async (n) => import(pathToFileURL(R.resolve(n)).href);
const { NodeIO } = await get("@gltf-transform/core"), { ALL_EXTENSIONS } = await get("@gltf-transform/extensions"), F = await get("@gltf-transform/functions"), { MeshoptEncoder: E, MeshoptDecoder: D, MeshoptSimplifier: S } = await get("meshoptimizer");
await Promise.all([E.ready, D.ready, S.ready]); S.useExperimentalFeatures = true; const [, , src, out, share, err = "0.01", far] = process.argv, io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": E, "meshopt.decoder": D });
const d = await io.read(src); await d.transform(F.weld(), F.dedup({ propertyTypes: ["Accessor", "Mesh", "Texture"] })); const say = [], parts = share.split(","), of = (n) => +(parts.find((q) => q.startsWith(n + "="))?.split("=")[1] ?? parts.at(-1));
for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  const P = p.getAttribute("POSITION").getArray(), N = p.getAttribute("NORMAL").getArray(), U = p.getAttribute("TEXCOORD_0")?.getArray() ?? [], I = new Uint32Array(p.getIndices().getArray()), n = P.length / 3, A = new Float32Array(n * 5);
  for (let i = 0; i < n; i++) A.set([N[i * 3], N[i * 3 + 1], N[i * 3 + 2], U[i * 2] ?? 0, U[i * 2 + 1] ?? 0], i * 5);
  const [J] = S.simplifyWithAttributes(I, new Float32Array(P), 3, A, 5, far ? [0.05, 0.05, 0.05, 0.4, 0.4] : [0.5, 0.5, 0.5, 1, 1], null, Math.floor((I.length * of(m.getName())) / 3) * 3, +err, far ? ["Permissive", "Prune"] : ["Permissive"]); p.getIndices().setArray(J); say.push(m.getName() + " " + I.length / 3 + ">" + J.length / 3);
}
await d.transform(F.prune({ keepLeaves: true, keepAttributes: true }), F.meshopt({ encoder: E, level: "high", quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14 })); await io.write(out, d); console.log(say.join(", "), fs.statSync(out).size >> 10, "KB");
