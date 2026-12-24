// How far it is from any point near things to the nearest of them, for the
// shade where they stand close (../near.js): slices 4 cm apart, in one picture.
//   node near.mjs in|out room.bin|tris.bin out.webp      (needs three, three-mesh-bvh, sharp)
// in: the room (room.bin: the page's ?dump); out: porch and house front, the
// fireside, the woodpile (tris.bin: yard-tris.cjs; the ground lies at 0).
import { Worker, isMainThread, workerData } from "node:worker_threads";
import { readFileSync } from "node:fs";
import * as THREE from "three";
import { MeshBVH } from "three-mesh-bvh";
import { P, FAR, SETS } from "../near-boxes.js";
if (isMainThread) {
  const [, , which, src, out] = process.argv, { n: N, row: ROW, boxes } = SETS[which], buf = readFileSync(src), t0 = Date.now(); let from = 0, tris;
  if (which === "in") { const n = buf.readUInt32LE(0); from = 4 + n; tris = JSON.parse(buf.subarray(4, 4 + n).toString().trim()).tris; } else tris = Math.floor(buf.length / 37);
  const T = new Float32Array(buf.buffer.slice(buf.byteOffset + from, buf.byteOffset + from + tris * 36)), keep = [];
  // (only what stands in reach of a box)
  for (let i = 0; i < tris; i++) { const lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; for (let k = 0; k < 9; k++) { const v = T[i * 9 + k], a = k % 3; if (v < lo[a]) lo[a] = v; if (v > hi[a]) hi[a] = v; }
    if (boxes.some(({ at, n }) => [0, 1, 2].every((a) => hi[a] > at[a] - FAR && lo[a] < at[a] + n[a] * P + FAR))) for (let k = 0; k < 9; k++) keep.push(T[i * 9 + k]); }
  const data = new SharedArrayBuffer(keep.length * 4), px = new SharedArrayBuffer(N[0] * N[1] * N[2]), next = new SharedArrayBuffer(4); new Float32Array(data).set(keep); new Uint8Array(px).fill(255);
  await Promise.all(Array.from({ length: Number(process.env.CORES) || 4 }, () => new Promise((ok, no) => new Worker(new URL(import.meta.url), { workerData: { which, data, px, next } }).on("error", no).on("exit", ok))));
  const W = N[0] * ROW, H = N[1] * Math.ceil(N[2] / ROW), img = Buffer.alloc(W * H, 255), v = new Uint8Array(px);
  for (let z = 0; z < N[2]; z++) for (let y = 0; y < N[1]; y++) for (let x = 0; x < N[0]; x++) img[(Math.floor(z / ROW) * N[1] + y) * W + (z % ROW) * N[0] + x] = v[(z * N[1] + y) * N[0] + x];
  const { default: sharp } = await import("sharp"); await sharp(img, { raw: { width: W, height: H, channels: 1 } }).webp({ quality: 82, effort: 6 }).toFile(out);
  console.log(keep.length / 9, "of", tris, "triangles", W, H, ((Date.now() - t0) / 1e3).toFixed(0), "s", readFileSync(out).length >> 10, "KB");
} else {
  const { which, data, px, next } = workerData, { n: N, boxes } = SETS[which], g = new THREE.BufferGeometry(), turn = new Int32Array(next), v = new Uint8Array(px), p = new THREE.Vector3(), hit = { point: new THREE.Vector3(), distance: 0, faceIndex: 0 };
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(new Float32Array(data)), 3)); const bvh = new MeshBVH(g, { indirect: true }), todo = boxes.flatMap((b) => Array.from({ length: b.n[2] }, (_, z) => [b, z]));
  for (let i; (i = Atomics.add(turn, 0, 1)) < todo.length; ) { const [b, z] = todo[i];
    for (let y = 0; y < b.n[1]; y++) for (let x = 0; x < b.n[0]; x++) {
      p.set(b.at[0] + x * P, b.at[1] + y * P, b.at[2] + z * P); const h = bvh.closestPointToPoint(p, hit, 0, FAR); let d = h ? h.distance : FAR; if (which === "out") d = Math.min(d, Math.abs(p.y));
      v[((z + b.to[2]) * N[1] + y + b.to[1]) * N[0] + x + b.to[0]] = Math.round(255 * Math.sqrt(Math.min(1, d / FAR)));
    }
  }
}
