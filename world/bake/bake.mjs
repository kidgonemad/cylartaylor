// Bounced light for the log house, worked out beforehand.
//   node bake.mjs room.bin out-folder            (needs three, three-mesh-bvh)
// Paths are traced from probes 20 cm apart through the room's own geometry;
// each probe keeps six cosine lobes, laid side by side in one volume, for
// three lights: the lamps, the fire, and the last sun with its sky.
// Adapted from tokyo-platform's scripts/bake.ts (MIT, LICENSE beside this
// file) to run on the processor instead of a graphics card.
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { readFileSync, writeFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import * as THREE from "three";
import { MeshBVH } from "three-mesh-bvh";

const RAYS = Number(process.env.RAYS) || 1024, BOUNCES = 6;
if (isMainThread) {
  const [, , room, out] = process.argv, buf = readFileSync(room), n = buf.readUInt32LE(0), meta = JSON.parse(buf.subarray(4, 4 + n).toString().trim());
  const data = new SharedArrayBuffer(buf.length - 4 - n); new Uint8Array(data).set(buf.subarray(4 + n));
  const [nx, ny, nz] = meta.probes.n, count = nx * ny * nz, cores = Number(process.env.CORES) || 4, sums = new SharedArrayBuffer(count * 6 * 9 * 4), next = new SharedArrayBuffer(4);
  const t0 = Date.now();
  await Promise.all(Array.from({ length: cores }, () => new Promise((ok, no) => new Worker(new URL(import.meta.url), { workerData: { meta, data, sums, next } }).on("error", no).on("exit", ok))));
  const all = new Float32Array(sums);
  ["lamps", "fire", "sunset"].forEach((name, s) => {
    const px = new Uint16Array(count * 24); let top = 0, mean = 0;
    for (let i = 0; i < count; i++) for (let l = 0; l < 6; l++) {
      const x = i % nx, o = ((i - x) * 6 + nx * l + x) * 4;
      for (let c = 0; c < 3; c++) { const v = all[(i * 6 + l) * 9 + s * 3 + c]; top = Math.max(top, v); mean += v; px[o + c] = THREE.DataUtils.toHalfFloat(v); }
      px[o + 3] = 0x3c00;
    }
    writeFileSync(`${out}/${name}.bin`, new Uint8Array(px.buffer));
    console.log(name, "mean", (mean / count / 18).toFixed(4), "top", top.toFixed(3), "gz", (gzipSync(new Uint8Array(px.buffer)).length / 1e3) | 0, "kB");
  });
  console.log(count, "probes", ((Date.now() - t0) / 1e3).toFixed(0), "s");
} else {
  const { meta, data, sums, next } = workerData, { probes, lamps, hearth, sun, rects, tris } = meta, out = new Float32Array(sums), turn = new Int32Array(next);
  const pos = new Float32Array(data, 0, tris * 9), alb = new Float32Array(data, tris * 36, tris * 3);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(pos), 3));
  const index = new Uint32Array(tris * 3).map((_, i) => i); g.setIndex(new THREE.BufferAttribute(index, 1));
  const bvh = new MeshBVH(g, { indirect: true }), ray = new THREE.Ray(), [nx, ny, nz] = probes.n, count = nx * ny * nz;
  let s = 1; const R = () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296);
  const V = () => new THREE.Vector3(), sd = V().fromArray(sun.dir);
  /** Whether a line out of the room leaves by a pane or the open door. */
  const opens = (o, d) => {
    for (const w of rects) {
      const a = w.axis === "z" ? "z" : "x", u = a === "z" ? "x" : "z"; if (Math.abs(d[a]) < 1e-5) continue;
      const t = (w.at - o[a]) / d[a]; if (t < 0) continue; const y = o.y + d.y * t, k = o[u] + d[u] * t;
      if (k > w.r[0] && k < w.r[1] && y > w.r[2] && y < w.r[3]) return w;
    }
    return null;
  };
  const clear = (p, d, far) => { ray.origin.copy(p); ray.direction.copy(d); const h = bvh.raycastFirst(ray, THREE.DoubleSide, 0, far); return !h; };
  const sky = (d) => { const c = Math.max(0, d.dot(sd)); return d.y > 0 ? sun.sky.map((v, i) => v * (0.55 + 0.6 * Math.exp(-d.y * 3)) + sun.e[i] * 0.3 * 0.02 * c ** 6) : sun.ground; };
  const p = V(), d = V(), q = V(), n = V(), l = V();
  const rad = new Float64Array(9), acc = new Float64Array(6 * 10);
  while (true) {
    const i = Atomics.add(turn, 0, 1); if (i >= count) break;
    s = (i * 7919 + 17) >>> 0; const at = [i % nx, Math.floor(i / nx) % ny, Math.floor(i / (nx * ny))].map((v, a) => probes.at[a] + v * probes.pitch);
    acc.fill(0); const spin = R() * 6.283;
    for (let r = 0; r < RAYS; r++) {
      const y = 1 - ((r + 0.5) * 2) / RAYS, w = Math.sqrt(1 - y * y), a0 = r * 2.39996323 + spin, dx = Math.cos(a0) * w, dz = Math.sin(a0) * w;
      p.fromArray(at); d.set(dx, y, dz); rad.fill(0); let tr = 1, tg = 1, tb = 1, bad = false;
      for (let b = 0; b < BOUNCES; b++) {
        ray.origin.copy(p); ray.direction.copy(d); const h = bvh.raycastFirst(ray, THREE.DoubleSide);
        const w0 = opens(p, d);
        if (!h || (w0 && h.distance > Math.abs((w0.at - p[w0.axis]) / d[w0.axis]))) { if (w0) { const c = sky(d); rad[6] += tr * c[0]; rad[7] += tg * c[1]; rad[8] += tb * c[2]; } break; }
        const f = h.faceIndex; n.copy(h.face.normal); if (n.dot(d) > 0) { if (b === 0 && h.distance < 0.14 && meta.closed) { bad = true; break; } n.negate(); }
        p.addScaledVector(d, h.distance).addScaledVector(n, 0.004);
        tr *= Math.min(0.85, alb[f * 3]); tg *= Math.min(0.85, alb[f * 3 + 1]); tb *= Math.min(0.85, alb[f * 3 + 2]);
        // the lamps, one by one (as house.js's own direct light has them)
        for (let k = 0; k <= lamps.length; k++) {
          const L = k < lamps.length ? lamps[k] : hearth; l.set(L.p[0] + (R() - 0.5) * L.r, L.p[1] + (R() - 0.5) * L.r, L.p[2] + (R() - 0.5) * L.r).sub(p);
          const m = l.length(), c = l.dot(n) / m; if (c <= 0) continue; l.divideScalar(m); if (!clear(p, l, m - (L.clear ?? L.r * 1.6) - 0.03)) continue;
          const e0 = (a, b) => { const t = Math.min(1, Math.max(0, (b - a + 0.07) / 0.14)); return t * t * (3 - 2 * t); }, thr = L.throw ? L.throw[2] + (1 - L.throw[2]) * Math.min(1, e0(L.throw[0], l.y) + e0(L.throw[1], -l.y)) : 1; // (a shade lets less out at its side: roomlight.js)
          const e = ((c * L.k * thr) / (m * m + 0.08)) * 0.36, o = k < lamps.length ? 0 : 3, t = L.c; rad[o] += tr * e * t[0]; rad[o + 1] += tg * e * t[1]; rad[o + 2] += tb * e * t[2];
        }
        const cs = sd.dot(n); if (cs > 0) { const w1 = opens(p, sd), yp = p.y + (sd.y * (-0.52 - p.z)) / sd.z; if (w1 && yp < 2.4 && clear(p, sd, Math.abs((w1.at - p[w1.axis]) / sd[w1.axis]) - 0.02)) { const e = cs * 0.36 * (yp < 0.9 && Math.abs(p.x + (sd.x * (-0.52 - p.z)) / sd.z) > 1.25 ? 0.6 : 0.93); rad[6] += tr * e * sun.e[0]; rad[7] += tg * e * sun.e[1]; rad[8] += tb * e * sun.e[2]; } }
        const y1 = R() * 2 - 1, a1 = R() * 6.2831853, w1 = Math.sqrt(1 - y1 * y1); d.set(n.x + Math.cos(a1) * w1, n.y + y1, n.z + Math.sin(a1) * w1).normalize();
      }
      if (bad) continue;
      for (const [a, v] of [[0, dx], [1, y], [2, dz]]) { const k = (a * 2 + (v < 0 ? 1 : 0)) * 10, m = Math.abs(v); for (let c = 0; c < 9; c++) acc[k + c] += m * rad[c]; acc[k + 9] += m; }
    }
    for (let k = 0; k < 6; k++) { const m = acc[k * 10 + 9]; for (let c = 0; c < 9; c++) out[(i * 6 + k) * 9 + c] = m > 1 ? acc[k * 10 + c] / m : 0; }
  }
  parentPort.close();
}
