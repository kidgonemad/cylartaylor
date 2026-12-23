# Light for the whole yard, traced beforehand: what of the sky each place sees, the moonlight and firelight that
# everything round it throws back, and what falls out of the house.
#   python3 yard.py tris.bin out.bin NX NZ [rays]     (needs numpy, embreex; tris.bin from yard-tris.cjs)
# Probes stand on eight floors that follow the lie of the land. How a probe is kept (energy on an upward face, the
# mean direction, the shape round it) is Squall's, used with permission: yardlight.js reads it with Squall's own code.
# out: four volumes of NX x NZ x 8 RGBA bytes, one after another:
#   0 rgb sqrt(E * .871), E = 1 under the open sky | a: how much of the moon it sees
#   1 the mean direction .5 + .516 m, a: .5 + .928 Qzx     2 .5 + .928 (Qxx, Qzz, Qxy, Qyz)
#   3 r: how much of the campfire's flames it sees | g: firelight thrown back, cube root, per candela | b: the house's, cube root of /16
import sys, time, numpy as np
from multiprocessing import Process, shared_memory, cpu_count
X0, X1, Z0, Z1 = -40., 40., -32., 28.
FIRE, BULB, BULB_CD = np.array([4., 0, 20.]), np.array([0, 2.2, -1.9]), 96.8
MOON = np.array([-.35, .36, 1.]); MOON /= np.linalg.norm(MOON)
RATIO = 1.3                     # moonlight on level ground against the open sky's
FLOORS = (2 ** ((np.arange(8) + .86) / 1.93) - 1) / 2.2
ALB = np.zeros((40, 3)); OPAQUE = np.ones(40); GLOW = np.zeros(40)
for k, c in {1: (.20, .13, .08), 2: (.35, .33, .28), 3: (.05, .055, .05), 4: (.24, .22, .19), 5: (.25, .24, .22), 6: (.2, .19, .17), 7: (.11, .085, .065), 8: (.2, .18, .15),
             20: (.06, .08, .045), 21: (.09, .115, .05), 30: (.1, .1, .1), 31: (.125, .1, .058), 32: (.2, .19, .175), 33: (.16, .12, .08)}.items(): ALB[k] = c
OPAQUE[20], OPAQUE[21], GLOW[30] = .42, .5, 2.6
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def hill(x, z):                 # hill.js, said again
    ax = np.abs(x); side = st(11.5, 36, ax); back = st(-11.5, -34, z)
    n = .5 + .5 * np.sin(x * .19 + 1.7 * np.sin(z * .11 + 2)) * np.sin(z * .23 + 1.3 * np.sin(x * .13)); edge = np.maximum(st(10.5, 17, ax), st(-10.5, -17, z))
    return (3.6 * side + 4.4 * back * (1 - .5 * side) + .75 * n * edge) * st(2.9, 11.5, np.abs(z - 10.2)) * (1 - st(13, 23.5, z))
def world(path):
    b = np.fromfile(path, np.uint8); n = len(b) // 37; T = np.frombuffer(b[:n * 36].tobytes(), np.float32).reshape(n, 3, 3); K = b[n * 36:].astype(np.int64)
    s = .4; xs, zs = np.arange(-56, 56, s), np.arange(-48, 26, s); X, Z = np.meshgrid(xs, zs); p = lambda dx, dz: np.stack([X + dx, hill(X + dx, Z + dz), Z + dz], -1)
    a, c, d, e = p(0, 0), p(s, 0), p(0, s), p(s, s); G = np.concatenate([np.stack([a, d, c], 2).reshape(-1, 3, 3), np.stack([c, d, e], 2).reshape(-1, 3, 3)])
    m = G.mean(1); walk = np.interp(m[:, 2], [-1, 2.6, 6.1, 9.6, 13.1, 16.6, 20.1, 23.5], [0, .35, .8, 1.25, 1.35, 1.15, 1.25, 1.6])
    gk = np.where(m[:, 2] > 23.8, 32, np.where((np.abs(m[:, 0] - walk) < .5) & (m[:, 2] > -1) | (np.hypot(m[:, 0] - 4, m[:, 2] - 20) < 2.8), 33, 31))
    W = []                      # the panes and the open door: what is behind them shines out
    def quad(a, b, c, d): W.extend([[a, b, c], [a, c, d]])
    for x0, x1, y0, y1, z in [(1.45, 3.35, .8625, 2.2875, -2.27), (-3.35, -1.45, .8625, 2.2875, -2.27), (-.65, .65, .05, 2.2875, -2.27), (1.7, 3.1, 1.1475, 2.2875, -9.33)]: quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
    for z0, z1, y0, y1, x in [(-5.2, -3.6, 1.005, 2.145, -4.33), (-4.6, -3.2, 1.29, 2.145, 4.33)]: quad((x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0))
    W = np.array(W, np.float32)
    return np.concatenate([T, G, W]).astype(np.float32), np.concatenate([K, gk, np.full(len(W), 30)])
def sky(d):
    y = d[:, 1]; wood = np.where(d[:, 2] > .25, .1, .27); L = np.where(y > 0, (1 + 2 * y) / 3 + .9 * np.maximum(d @ MOON, 0) ** 8, 0)
    return L * (.1 + .9 * st(wood * .7, wood * 1.15, y))
def worker(path, name, NX, NZ, RAYS, w, W, EO):
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    T, K = world(path); sc = rtcs.EmbreeScene(); TriangleMesh(sc, T); R = np.random.default_rng(w + 5); shm = shared_memory.SharedMemory(name=name); out = np.ndarray((8 * NZ * NX, 20), np.float32, buffer=shm.buf)
    def trace(o, d, far=None):  # the first thing met; a ray goes on through the gaps between leaves
        N = len(o); prim = np.full(N, -1); t = np.full(N, 1e9); Ng = np.zeros((N, 3)); go = np.arange(N); off = np.zeros(N); far = np.full(N, 1e9) if far is None else far
        for _ in range(9):
            if not len(go): break
            r = sc.run((o[go] + d[go] * off[go, None]).astype(np.float32), d[go].astype(np.float32), dists=np.maximum(far[go] - off[go], 1e-4).astype(np.float32), query="INTERSECT", output=True)
            h = r["primID"] >= 0; k = K[np.maximum(r["primID"], 0)]; stop = h & (R.random(len(go)) < OPAQUE[k]); i = go[stop]
            prim[i] = r["primID"][stop]; t[i] = off[i] + r["tfar"][stop]; Ng[i] = r["Ng"][stop]; on = h & ~stop; off[go[on]] += r["tfar"][on] + 2e-3; go = go[on]
        return prim, t, Ng
    seen = lambda o, d, far: trace(o, d, far)[0] < 0
    def lit(p, n):              # straight light on a face at p: moon, a candela of campfire, the porch bulb
        N = len(p); q = p + n * .01; m, f, b = np.zeros(N), np.zeros(N), np.zeros(N)
        c = n @ MOON; i = np.flatnonzero(c > 0); m[i] = c[i] * RATIO * EO / MOON[1] * seen(q[i], MOON + R.normal(size=(len(i), 3)) * .012, np.full(len(i), 1e9))
        for at, amp, far, o in ((FIRE + np.stack([R.normal(size=N) * .12, .12 + .6 * R.random(N), R.normal(size=N) * .12], 1), 1., 24., f), (BULB + R.normal(size=(N, 3)) * .03, BULB_CD, 20., b)):
            l = at - q; r = np.linalg.norm(l, axis=1); l /= r[:, None]; c = (l * n).sum(1); i = np.flatnonzero((c > 0) & (r < far)); o[i] = amp * c[i] / np.maximum(r[i] ** 2, .06) * seen(q[i], l[i], r[i] - .06)
        return m, f, b
    i = np.arange(RAYS) + .5; y = 1 - 2 * i / RAYS; a = i * 2.39996323; s = np.sqrt(1 - y * y); BLOCK = 2048; NP = 8 * NZ * NX
    for start in range(w * BLOCK, NP, W * BLOCK):
        ids = np.arange(start, min(NP, start + BLOCK)); n = len(ids); fl, rest = np.divmod(ids, NZ * NX); iz, ix = np.divmod(rest, NX)
        x = X0 + (ix + .5) * (X1 - X0) / NX; z = Z0 + (iz + .5) * (Z1 - Z0) / NZ; P = np.stack([x, hill(x, z) + FLOORS[fl], z], 1)
        P[:, 1] = np.maximum(P[:, 1], np.where(z > 25.3, FLOORS[fl], -9))
        sp = R.random(n) * 6.283; A = a[None] + sp[:, None]; D = np.stack([np.cos(A) * s, np.broadcast_to(y, A.shape), np.sin(A) * s], -1).reshape(-1, 3); O = np.repeat(P, RAYS, 0)
        S = np.zeros((len(O), 3)); F = np.zeros(len(O)); H = np.zeros(len(O)); thr = np.ones((len(O), 3)); go = np.arange(len(O)); o, d = O, D; back = np.zeros(len(O))
        for bounce in range(3):
            prim, t, Ng = trace(o, d); miss = prim < 0; g = go[miss]; dm = d[miss]
            down = dm[:, 1] <= 0; up = dm.copy(); up[:, 1] = np.abs(up[:, 1]); wet = down & ((o[miss][:, 2] + dm[:, 2] * 8) > 25)
            S[g] += thr[g] * np.where(down, np.where(wet, .02 + sky(up) * (.03 + .9 * (1 - up[:, 1]) ** 5), .05), sky(dm))[:, None]
            hit = ~miss; go = go[hit]
            if not len(go): break
            p = o[hit] + d[hit] * t[hit][:, None]; k = K[prim[hit]]; N = -Ng[hit]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; dd = d[hit]; flip = (N * dd).sum(1) > 0
            if bounce == 0: back[go] = flip & (k < 20) & (t[hit] < .6)
            N[flip] *= -1; leaf = (k == 20) | (k == 21); turn = leaf & (R.random(len(k)) < .35); N[turn] *= -1; al = ALB[k]
            H[go] += thr[go].mean(1) * GLOW[k]; m, f, b = lit(p, N); T3 = thr[go] * al / np.pi; S[go] += T3 * m[:, None]; F[go] += T3.mean(1) * f; H[go] += T3.mean(1) * b
            if bounce == 2: break
            thr[go] *= al; v = R.normal(size=(len(go), 3)); v /= np.linalg.norm(v, axis=1)[:, None]; d = N + v * .999; d /= np.linalg.norm(d, axis=1)[:, None]; o = p + N * .01
        S, D3 = S.reshape(n, RAYS, 3), D.reshape(n, RAYS, 3); Y = S @ [.2126, .7152, .0722]; tot = Y.sum(1) + 1e-9
        out[ids, 0:3] = 4 * np.pi / RAYS * (np.maximum(D3[..., 1], 0)[..., None] * S).sum(1) / EO; out[ids, 3:6] = (D3 * Y[..., None]).sum(1) / tot[:, None]
        Q = np.einsum("nri,nrj,nr->nij", D3, D3, Y) / tot[:, None, None] - np.eye(3) / 3; out[ids, 6:11] = np.stack([Q[:, 0, 0], Q[:, 2, 2], Q[:, 0, 1], Q[:, 1, 2], Q[:, 2, 0]], 1)
        out[ids, 11] = 4 * np.pi * F.reshape(n, RAYS).mean(1); house = 4 * np.pi * H.reshape(n, RAYS).mean(1)
        J = 14; PJ = np.repeat(P, J, 0); mv = seen(PJ, MOON + R.normal(size=(n * J, 3)) * .02, np.full(n * J, 1e9)).reshape(n, J).mean(1)
        def to(at, pad):
            l = at - PJ; r = np.linalg.norm(l, axis=1); return seen(PJ, l / r[:, None], np.maximum(r - pad, .01)).reshape(n, J).mean(1)
        fv = to(FIRE + np.stack([R.normal(size=n * J) * .12, .12 + .65 * R.random(n * J), R.normal(size=n * J) * .12], 1), .1); bv = to(BULB + R.normal(size=(n * J, 3)) * .03, .08)
        # the bulb's own light, where the page's lamp (a cone straight down) does not send any
        l = P - BULB; r = np.linalg.norm(l, axis=1); aim = np.array([0, -2.2, 2.5]); aim /= np.linalg.norm(aim); c = l @ aim / r; att = st(np.cos(1.5), np.cos(1.5 * .3), c)
        out[ids, 12] = house + (1 - att) * bv * BULB_CD / np.maximum(r * r, .1); out[ids, 13] = fv; out[ids, 14] = mv; out[ids, 15] = back.reshape(n, RAYS).mean(1)
if __name__ == "__main__":
    path, dst, NX, NZ = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); RAYS = int(sys.argv[5]) if len(sys.argv) > 5 else 128; t0 = time.time()
    i = np.arange(20000) + .5; y = 1 - 2 * i / 20000; a = i * 2.39996323; s = np.sqrt(1 - y * y); d = np.stack([np.cos(a) * s, y, np.sin(a) * s], 1); EO = 4 * np.pi / 20000 * (np.maximum(y, 0) * sky(d)).sum()
    NP = 8 * NZ * NX; shm = shared_memory.SharedMemory(create=True, size=NP * 80); out = np.ndarray((NP, 20), np.float32, buffer=shm.buf); out[:] = 0; W = min(3, cpu_count())
    ps = [Process(target=worker, args=(path, shm.name, NX, NZ, RAYS, w, W, EO)) for w in range(W)]; [p.start() for p in ps]; [p.join() for p in ps]
    if any(p.exitcode for p in ps): shm.unlink(); sys.exit("a worker failed")
    V = out.copy().reshape(8, NZ, NX, 20); shm.close(); shm.unlink(); print("open sky", round(float(EO), 3), "traced in", round(time.time() - t0), "s")
    # a probe that stands inside a log, a stone or the house knows nothing: its neighbours speak for it
    x = X0 + (np.arange(NX) + .5) * (X1 - X0) / NX; z = Z0 + (np.arange(NZ) + .5) * (Z1 - Z0) / NZ; X, Z = np.meshgrid(x, z); H = hill(X, Z)[None] + FLOORS[:, None, None]
    ok = (V[..., 15] < .3) & ~((np.abs(X) < 4.5)[None] & ((Z > -9.5) & (Z < -2.3))[None] & (H < 3.2))
    C = V[..., :15]; w = ok.astype(np.float32); C = C * w[..., None]; print("inside things", round(float(1 - w.mean()), 4))
    def spread(A, axis, k): 
        B = A.copy(); s0 = [slice(None)] * A.ndim; s1 = list(s0); s0[axis] = slice(1, None); s1[axis] = slice(None, -1); B[tuple(s0)] += k * A[tuple(s1)]; B[tuple(s1)] += k * A[tuple(s0)]; return B
    CW = np.concatenate([C, w[..., None]], -1)
    for _ in range(14):
        hole = CW[..., -1] < 1e-3
        if not hole.any(): break
        B = CW
        for ax in (1, 2): B = spread(B, ax, .5)
        n = B[..., -1:]; f = np.where(n > 1e-6, B / np.maximum(n, 1e-6), 0); CW[hole] = f[hole]
    # (a little smoothing takes the grain of the rays off; seen lights keep their edges)
    B = CW.copy()
    for ax in (1, 2): B = spread(B, ax, .22)
    B /= np.maximum(B[..., -1:], 1e-6); CW[..., :13] = B[..., :13]; V = CW
    E, m, q = V[..., 0:3], V[..., 3:6], V[..., 6:11]; u8 = lambda v: np.round(np.clip(v, 0, 1) * 255).astype(np.uint8)
    vols = [np.concatenate([np.sqrt(np.clip(E * .871, 0, 1)), V[..., 14:15]], -1), np.concatenate([.5 + .516 * m, .5 + .928 * q[..., 4:5]], -1), .5 + .928 * q[..., :4],
            np.stack([V[..., 13], np.cbrt(np.clip(V[..., 11], 0, 1)), np.cbrt(np.clip(V[..., 12] / 16, 0, 1)), np.ones(V.shape[:3])], -1)]
    b = b"".join(u8(v).tobytes() for v in vols); open(dst, "wb").write(b); import gzip; print(dst, len(b) / 1e6, "MB, gz", round(len(gzip.compress(b, 6)) / 1e6, 2))
    def say(n, x, z, k): iz = int((z - Z0) / (Z1 - Z0) * NZ); ix = int((x - X0) / (X1 - X0) * NX); v = V[k, iz, ix]; print(f"{n:18s} h {FLOORS[k]:.2f} E {v[0]:.2f} {v[1]:.2f} {v[2]:.2f} m {v[3]:.2f} {v[4]:.2f} {v[5]:.2f} fire seen {v[13]:.2f} back {v[11]:.4f} house {v[12]:.3f} moon {v[14]:.2f}")
    for a in (("meadow", -3, 5, 0), ("shore", 0, 24, 1), ("porch", 1.2, -1.2, 2), ("by the fire", 5.4, 19, 1), ("log's far side", 4, 17.6, 0), ("under firs", -14, -6, 1), ("woods behind", 6, -16, 2), ("car", 8.3, 3.2, 1), ("rails", 6, 10.2, 1), ("wood's edge", 9, 16, 3)): say(*a)
