# Bounced light for the log house, worked out beforehand: bake.mjs said again for Embree, five times as fast.
#   python3 room.py room.bin out-folder [rays] [bounces]      (needs numpy, embreex; room.bin: the page's ?dump)
# Paths are traced from probes through the room's own geometry; each probe keeps six cosine lobes, laid side by side
# in one volume, for three lights: the lamps, the fire, and the last sun with its sky. After tokyo-platform's
# scripts/bake.ts (MIT, LICENSE beside this file).
import sys, json, time, struct, numpy as np
from multiprocessing import Process, Value, shared_memory, cpu_count
SRC, OUT = sys.argv[1:3]; RAYS = int(sys.argv[3]) if len(sys.argv) > 3 else 1024; BOUNCES = int(sys.argv[4]) if len(sys.argv) > 4 else 6; EACH = 48
def load():
    b = open(SRC, "rb").read(); n = struct.unpack("<I", b[:4])[0]; m = json.loads(b[4:4 + n].decode().strip()); t = m["tris"]
    return m, np.frombuffer(b, np.float32, t * 9, 4 + n).reshape(t, 3, 3), np.minimum(.85, np.frombuffer(b, np.float32, t * 3, 4 + n + t * 36).reshape(t, 3))
def worker(w, name, turn, count):
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    M, T, ALB = load(); sc = rtcs.EmbreeScene(); TriangleMesh(sc, T.copy()); shm = shared_memory.SharedMemory(name=name); out = np.ndarray((count, 6, 9), np.float32, buffer=shm.buf); pr = M["probes"]; nx, ny, nz = pr["n"]; SD = np.array(M["sun"]["dir"]); SE = np.array(M["sun"]["e"]); f32 = np.float32
    unit = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)
    def opens(o, d):            # whether a line out of the room leaves by a pane or the open door, and how far off
        far = np.full(len(o), np.inf)
        for r in M["rects"]:
            a = 2 if r["axis"] == "z" else 0; u = 2 - a; q = np.where(np.abs(d[:, a]) < 1e-5, 1e-5, d[:, a]); t = (r["at"] - o[:, a]) / q; y = o[:, 1] + d[:, 1] * t; k = o[:, u] + d[:, u] * t
            far = np.where(np.isinf(far) & (np.abs(d[:, a]) >= 1e-5) & (t >= 0) & (k > r["r"][0]) & (k < r["r"][1]) & (y > r["r"][2]) & (y < r["r"][3]), t, far)
        return far
    def clear(o, d, far): return sc.run(o.astype(f32), d.astype(f32), dists=np.maximum(far, 1e-4).astype(f32), query="INTERSECT") < 0
    def sky(d): c = np.maximum(0, d @ SD) ** 6; return np.where(d[:, 1:2] > 0, np.array(M["sun"]["sky"]) * (.55 + .6 * np.exp(-d[:, 1:2] * 3)) + SE * .006 * c[:, None], np.array(M["sun"]["ground"]))
    st = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((b - a + .07) / .14, 0, 1))
    i = np.arange(RAYS); y0 = 1 - (i + .5) * 2 / RAYS; w0 = np.sqrt(1 - y0 * y0)
    while True:
        with turn.get_lock(): first = turn.value; turn.value += EACH
        if first >= count: break
        ids = np.arange(first, min(first + EACH, count)); R = np.random.default_rng(first * 7919 + 17); at = np.array(pr["at"]) + np.stack([ids % nx, ids // nx % ny, ids // (nx * ny)], 1) * pr["pitch"]
        a0 = i[None] * 2.39996323 + R.random((len(ids), 1)) * 6.2831853; D = np.stack([np.cos(a0) * w0, np.broadcast_to(y0, a0.shape), np.sin(a0) * w0], 2).reshape(-1, 3); N = len(D); rad = np.zeros((N, 9)); bad = np.zeros(N, bool)
        go = np.arange(N); p = np.repeat(at, RAYS, 0); d = D.copy(); tr = np.ones((N, 3))
        for b in range(BOUNCES):
            if not len(go): break
            h = sc.run(p.astype(f32), d.astype(f32), query="INTERSECT", output=True); f = h["primID"]; t = h["tfar"].astype(float); win = opens(p, d); no = f < 0; t[no] = np.inf; through = win < t
            if through.any(): rad[go[through], 6:9] += tr[through] * sky(d[through])
            ok = ~no & ~through; ng = np.where(ok[:, None], h["Ng"], 1.0); n = -unit(ng); back = (n * d).sum(1) > 0; n = n if True else n # (embree's normals look the other way)
            if b == 0 and M.get("closed"): e1 = T[np.maximum(f, 0)]; g = np.cross(e1[:, 1] - e1[:, 0], e1[:, 2] - e1[:, 0]); wrong = ok & (t < .14) & ((g * d).sum(1) > 0); bad[go[wrong]] = True; ok &= ~wrong
            n = np.where(back[:, None], -n, n); go, p, d, n, f, t, tr = go[ok], p[ok], d[ok], n[ok], f[ok], t[ok], tr[ok]
            if not len(go): break
            p = p + d * t[:, None] + n * .004; tr = tr * ALB[f]
            for k, L in enumerate(M["lamps"] + [M["hearth"]]):
                l = np.array(L["p"]) + (R.random((len(p), 3)) - .5) * L["r"] - p; m = np.linalg.norm(l, axis=1); l /= m[:, None]; c = (l * n).sum(1); j = np.flatnonzero(c > 0); j = j[clear(p[j], l[j], m[j] - (L["clear"] if L.get("clear") is not None else L["r"] * 1.6) - .03)] if len(j) else j
                if not len(j): continue
                q = l[j, 1]; th = L["throw"][2] + (1 - L["throw"][2]) * np.minimum(1, st(L["throw"][0], q) + st(L["throw"][1], -q)) if L.get("throw") else 1.0; e = c[j] * L["k"] * th / (m[j] ** 2 + .08) * .36; o = 0 if k < len(M["lamps"]) else 3
                rad[go[j], o:o + 3] += tr[j] * e[:, None] * np.array(L["c"])
            cs = n @ SD; j = np.flatnonzero(cs > 0)
            if len(j):
                w1 = opens(p[j], np.broadcast_to(SD, (len(j), 3))); yp = p[j, 1] + SD[1] * (-.52 - p[j, 2]) / SD[2]; s = np.isfinite(w1) & (yp < 2.4); j, w1, yp = j[s], w1[s], yp[s]
                if len(j):
                    s = clear(p[j], np.broadcast_to(SD, (len(j), 3)), w1 - .02); j, yp = j[s], yp[s]; e = cs[j] * .36 * np.where((yp < .9) & (np.abs(p[j, 0] + SD[0] * (-.52 - p[j, 2]) / SD[2]) > 1.25), .6, .93); rad[go[j], 6:9] += tr[j] * e[:, None] * SE
            v = R.normal(size=(len(p), 3)); d = unit(n + unit(v) * .9999)
        good = (~bad).reshape(len(ids), RAYS); rad = rad.reshape(len(ids), RAYS, 9); D = D.reshape(len(ids), RAYS, 3)
        for a in range(3):
            for s in (0, 1): m = np.where((D[..., a] < 0) == bool(s), np.abs(D[..., a]), 0) * good; W = m.sum(1); out[ids, a * 2 + s] = np.where(W[:, None] > 1, np.einsum("ij,ijk->ik", m, rad) / np.maximum(W, 1e-9)[:, None], 0)
        if w == 0: print(f"{first / count * 100:.1f}% {time.time() - T0:.0f} s", flush=True)
if __name__ == "__main__":
    T0 = time.time(); M = load()[0]; nx, ny, nz = M["probes"]["n"]; count = nx * ny * nz; shm = shared_memory.SharedMemory(create=True, size=count * 54 * 4); turn = Value("l", 0)
    P = [Process(target=worker, args=(w, shm.name, turn, count)) for w in range(int(__import__("os").environ.get("CORES", cpu_count())))]; [p.start() for p in P]; [p.join() for p in P]
    assert all(p.exitcode == 0 for p in P); a = np.ndarray((count, 6, 9), np.float32, buffer=shm.buf)
    for s, name in enumerate(("lamps", "fire", "sunset")):
        v = np.concatenate([a[..., s * 3:s * 3 + 3], np.ones((count, 6, 1), np.float32)], 2).reshape(nz * ny, nx, 6, 4).transpose(0, 2, 1, 3).astype(np.float16); v.tofile(f"{OUT}/{name}.bin"); print(name, "mean %.4f top %.3f" % (a[..., s * 3:s * 3 + 3].mean(), a[..., s * 3:s * 3 + 3].max()), flush=True)
    print(count, "probes", round(time.time() - T0), "s"); shm.close(); shm.unlink()
