# The roof, the porch and the chimney of the log house: standing-seam steel
# over boards and logs, a dormer, a porch on peeled posts with its own small
# gable over the door, a chimney of field stones. Three materials, three
# sheets (roofskin.py); what each piece keeps to itself (its tone, damp, soot,
# how shut in it lies) is kept at its corners as a colour.
#   python roofskin.py; python roof.py [look] -> models/roof.glb, roof1.glb, textures/built/roof-*.ktx2
# Everything here is in the page's metres (x, y up, z toward the lake) and
# turned for Blender at the end.
import sys, os, math
import kit as K, bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from roofskin import TS, BIG, SMALL, BOARD, DECK, SIDING, ENDS, STUB, crack, knots
R = np.random.default_rng(11); A = lambda *a: np.array(a, float); U = R.uniform; cl = np.clip
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

class Bucket:
    def __init__(s): s.V, s.F, s.T, s.C, s.n, s.t = [], [], [], [], 0, 0
    def add(s, P, F, T, c): s.V.append(np.reshape(P, (-1, 3))); s.F.append(np.reshape(F, (-1, 3)) + s.n); s.T.append(np.reshape(T, (-1, 2))); c = np.asarray(c, float); s.C.append(np.broadcast_to(c, s.V[-1].shape).copy() if c.ndim < 2 else np.reshape(c, (-1, 3))); s.n += len(s.V[-1]); s.t += len(np.reshape(F, (-1, 3)))
WOOD, STEEL, STONE, GLOW = (Bucket() for _ in range(4))

def grid(b, P, T, c, out):
    """A net of points (m, n, 3), its places on the sheet and tones; out: a point it looks away from (3,) or, as ('to', v), the way it faces."""
    P = np.asarray(P, float); m, n = P.shape[:2]; i = np.arange(m * n).reshape(m, n); a, bb, cc, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); F = np.concatenate([np.stack([a, bb, cc], 1), np.stack([a, cc, d], 1)]); Q = P.reshape(-1, 3)[F]; N = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); ar = np.linalg.norm(N, axis=1); F, N, Q = F[ar > 1e-9], N[ar > 1e-9], Q[ar > 1e-9]
    if not len(F): return
    w = np.asarray(out[1], float) if isinstance(out[0], str) else Q.mean(1) - (out if np.ndim(out) == 1 else out)
    if (N * w).sum() < 0: F = F[:, ::-1]
    b.add(P, F, T, c)
timberuv = lambda r, a, t: np.stack([(r[0] + a * r[2]) / TS, 1 - (r[1] + t * r[3]) / TS], -1)
def tone(k=.14, base=1.0, warm=.06): w = R.normal(0, warm * .6); return base * (1 + R.normal(0, k * .7)) * A(1 + w, 1, 1 - w)

ends = [0]
def disc(P, mid, ax, tint, turn=0.0):
    """The sawn end of a log: P its last ring, ax the way it looks."""
    e = ENDS[ends[0] % len(ENDS)]; ends[0] += 1; n = len(P); a = np.arange(n) / n * 2 * math.pi + turn; rad = np.linalg.norm(P - mid, axis=1).max(); V, T = [], []
    for f, h in ((1, 0), (.93, .006), (.5, .0065), (0, .0065)): V.append(mid + (P - mid) * f + ax * h); d = f * .47 * (np.linalg.norm(P - mid, axis=1) / rad); T.append(np.stack([(e[0] + (.5 + d * np.cos(a)) * e[2]) / TS, 1 - (e[1] + (.5 + d * np.sin(a)) * e[3]) / TS], 1))
    V, T = np.array(V), np.array(T); grid(WOOD, np.concatenate([V, V[:, :1]], 1), np.concatenate([T, T[:, :1]], 1), tint, ("to", ax))
def smoothnoise(n, sd, k=3): r = np.random.default_rng(sd); x = np.linspace(0, 1, n); return sum(r.normal(0, 1) / (j + 1) * np.sin(x * math.pi * 2 * (j * .7 + .5) + r.uniform(0, 6)) for j in range(k))
nlog = [0]
def log(a, b, r0, r1=None, sides=14, step=.13, bow=None, wob=.012, tint=None, butt=0.0, face=(1, 1), grade=None, strip=None, spin=None, cut=None):
    """A peeled log from a to b: bent, tapering, knotted, cracked in drying. butt: how much its foot flares; bow: (vector) the middle pushed out so far."""
    a, b = A(*a), A(*b); r1 = r1 or r0 * U(.9, .97); L = np.linalg.norm(b - a); k = nlog[0]; nlog[0] += 1; big = r0 > .062
    if strip is None: strip = (STUB if L < .95 else BIG)[k % (8 if L < .95 else 5)] if big else SMALL[k % 5]
    sk = strip in STUB and 20 + STUB.index(strip) or (BIG.index(strip) if strip in BIG else 10 + SMALL.index(strip)); n = max(3, int(L / step) + 1); s = np.linspace(0, 1, n)
    if butt: s = np.sort(np.concatenate([s, [.012, .03, .055]])); n = len(s)
    span = min(1, L / strip[3]) * (1 if L < strip[3] else 1); t0 = U(0, 1 - span) if span < 1 else 0; t = t0 + s * span; way = 1 if butt or U() < .5 else -1; tt = t if way > 0 else t[::-1]
    d = unit(b - a); x = unit(np.cross(d, A(0, 1, 0) if abs(d[1]) < .9 else A(1, 0, 0))); y = np.cross(d, x); mid = a + (b - a) * s[:, None] + x * (wob * smoothnoise(n, k) * np.sin(s * math.pi))[:, None] + y * (wob * smoothnoise(n, k + 99) * np.sin(s * math.pi))[:, None]
    if bow is not None: mid = mid + A(*bow) * (4 * s * (1 - s))[:, None]
    dd = unit(np.gradient(mid, axis=0)); X = unit(np.cross(dd, np.cross(x, d) * -1 + 0)); X = unit(x - dd * (dd @ x)[:, None]); Y = np.cross(dd, X)
    n0 = .5 if (big or sk in range(20, 28)) else .5; c, w, dp = crack(sk, {True: 1.0, False: .5}[big] if sk < 20 else .9)(tt); spin = U(0, 1) if spin is None else spin
    base = np.linspace(0, 1, sides - 2, endpoint=False) + .5 / (sides - 2); circ = strip[2]; g = np.maximum(w, .0016) / circ
    if sides >= 12: u = np.concatenate([(c - g)[:, None], c[:, None], (c + g)[:, None], c[:, None] + g[:, None] + (1 - 2 * g[:, None]) * base[None, :]], 1); u = np.concatenate([u, (c - g)[:, None] + 1], 1); dip = np.zeros_like(u); dip[:, 1] = np.minimum(dp, r0 * .3)
    else: u = np.broadcast_to(np.linspace(0, 1, sides + 1), (n, sides + 1)).copy(); dip = np.zeros_like(u)
    ang = (u + spin) * 2 * math.pi; rad = (r0 + (r1 - r0) * s)[:, None] * (1 + .028 * np.sin(ang * 2 + k) + .016 * np.sin(ang * 3 + k * 2 + s[:, None] * 4) + .02 * smoothnoise(n, k + 7)[:, None])
    if butt: rad = rad * (1 + butt * np.exp(-s * L / .16)[:, None] * (1 + .35 * np.sin(ang * 5 + k)))
    for ku, kt, kr in knots(sk, big): du = ((u - ku + .5) % 1 - .5) * circ; rad = rad + min(1, r0 / .1) * .012 * np.exp(-(du ** 2 + ((tt[:, None] - kt) * strip[3]) ** 2) / (2.6 * kr ** 2))
    rad = rad - dip; P = mid[:, None] + rad[..., None] * (np.cos(ang)[..., None] * X[:, None] + np.sin(ang)[..., None] * Y[:, None])
    if cut is not None: P = cut(P)
    T = np.stack([(strip[0] + 0 * u + cl(u - np.floor(u.mean() - .5 if 0 else 0), None, None) * strip[2]) / TS, np.broadcast_to(1 - (strip[1] + tt[:, None] * strip[3]) / TS, u.shape)], -1); col = np.broadcast_to(tint if tint is not None else tone(), P.shape).copy()
    # (round its strip once and a bit: past the end it starts again, split there)
    over = u > 1; split = over.any()
    if grade: col = col * grade(P)
    if split:
        # cut at u = 1: two nets, one up to it, one from it
        for part in (0, 1):
            uu = np.minimum(u, 1) if part == 0 else np.maximum(u, 1) - 1; PP = P.copy()
            for i in range(n): # points at the cut itself
                ii = np.searchsorted(u[i], 1.0); f = (1 - u[i, ii - 1]) / (u[i, ii] - u[i, ii - 1]); q = P[i, ii - 1] * (1 - f) + P[i, ii] * f; PP[i, u[i] > 1 if part == 0 else u[i] < 1] = q
            grid(WOOD, PP, np.stack([(strip[0] + uu * strip[2]) / TS, T[..., 1]], -1), col, d * 0 + mid[:, None].repeat(P.shape[1], 1).mean((0, 1)) if bow is None and L < .3 else ("to", None) if 0 else mid.mean(0))
    else: grid(WOOD, P, T, col, mid.mean(0))
    et = (tint if tint is not None else A(1, 1, 1)) * U(.85, 1.1)
    if face[0]: disc(P[0, :-1], mid[0], -dd[0], et)
    if face[1]: disc(P[-1, :-1], mid[-1], dd[-1], et)
    return mid
def board(o, l, w, h, strip, tint=None, rows=None, warp=.004, rag=.004, t=(0, 1), round_=.005, grade=None, clip=None, thin=False):
    """A sawn board: o the middle of its near end, l its length, w across, h through (vectors). Its edges broken, no two ends alike."""
    o, l, w, h = map(lambda v: np.asarray(v, float), (o, l, w, h)); L, W, H = map(np.linalg.norm, (l, w, h)); w, h, ld = w / W, h / H, l / L; n = rows or max(2, int(L / .35) + 1); s = np.linspace(0, 1, n); e = min(round_, H * .4); k = int(R.integers(1e6)); tint = tone() if tint is None else tint; flip = U() < .5; t0, t1 = t if U() < .5 else t[::-1]
    prof = [(-W / 2, -H / 2 + e, 0.015), (-W / 2, H / 2 - e, .0), (-W / 2 + e, H / 2, .03), (0, H / 2, .5), (W / 2 - e, H / 2, .97), (W / 2, H / 2 - e, 1), (W / 2, -H / 2 + e, .985), (W / 2 - e, -H / 2, .97), (0, -H / 2, .5), (-W / 2 + e, -H / 2, .03), (-W / 2, -H / 2 + e, .015)]
    if thin: prof = [prof[i] for i in (0, 1, 2, 4, 5, 6, 7, 9, 10)]
    pw, ph, pu = map(np.array, zip(*prof)); bend = warp * smoothnoise(n, k); tw = warp * smoothnoise(n, k + 1); m = o + l * s[:, None] + h * bend[:, None]; ed = 1 + .02 * smoothnoise(n, k + 2)
    P = m[:, None] + w * (pw * ed[:, None])[..., None] + h * (ph + tw[:, None] * pw / W)[..., None]; r2 = np.random.default_rng(k); P[0] -= ld * (r2.uniform(-1, 1) * rag + pw / W * r2.normal(0, rag))[:, None]; P[-1] += ld * (r2.uniform(-1, 1) * rag + pw / W * r2.normal(0, rag))[:, None]
    if clip: P = clip(P)
    T = timberuv(strip, np.broadcast_to(1 - pu if flip else pu, (n, len(pu))), np.broadcast_to((t0 + (t1 - t0) * s)[:, None], (n, len(pu)))); col = np.broadcast_to(tint, P.shape) * (grade(P) if grade else 1); grid(WOOD, P, T, col, P.reshape(-1, 3).mean(0))
    q = ENDS[k % 18]
    for i, sg in ((0, -1), (-1, 1)): # its ends: a slice of a saw cut
        a = pw / .36; b = ph / .36; c0, c1 = .5 + .2 * math.sin(k), .5 + .1 * math.cos(k); c0 = cl(c0, W / .72 + .02, .98 - W / .72); E = P[i][:-1]; T = np.stack([(q[0] + (c0 + a) * q[2]) / TS, 1 - (q[1] + (c1 + b) * q[3]) / TS], 1)[:-1]; nn = len(E); WOOD.add(E, [((0, j, j + 1) if sg * np.dot(np.cross(E[1] - E[0], E[-2] - E[1]), ld) > 0 else (0, j + 1, j)) for j in range(1, nn - 1)], T, tint * .9)

# ---- steel ------------------------------------------------------------------
steeluv = lambda u, v: np.stack([u / 2048, 1 - np.asarray(v, float)], -1)
TRIM, LEAD, CAP, IRON = (1522, 150), (1690, 110), (1816, 110), (1940, 100)
def strip(P, kind, tint, out, v0=None, along=0):
    """Folded sheet: a net of points on one of the trims (long way = first way of the net)."""
    P = np.asarray(P, float); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1))]); c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P.mean(0), axis=0), axis=1))]); v0 = U(0, .3) if v0 is None else v0; v = v0 + l / 5.45; v = np.abs((v + 1) % 2 - 1); w = c / max(c[-1], .29); grid(STEEL, P, steeluv(np.broadcast_to(kind[0] + w * kind[1], P.shape[:2]), np.broadcast_to(v[:, None], P.shape[:2])), tint, out)
def screw(p, n, r=.0075):
    p = np.ravel(p); n = unit(n); x = unit(np.cross(n, A(.3, .1, 1))); y = np.cross(n, x); a = np.arange(6) / 6 * 2 * math.pi + U(0, 1); ring = lambda q, h: p + n * h + q * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y); V = np.concatenate([ring(r * 1.5, .0), ring(r * 1.35, .003), ring(r * .72, .0035), ring(r * .66, .0085), [p + n * .0092]]); F = []
    for k in range(3): F += [f for i in range(6) for f in ((k * 6 + i, k * 6 + (i + 1) % 6, k * 6 + 6 + (i + 1) % 6), (k * 6 + i, k * 6 + 6 + (i + 1) % 6, k * 6 + 6 + i))]
    F += [(18 + i, 18 + (i + 1) % 6, 24) for i in range(6)]; STEEL.add(V, F, steeluv(np.full(25, IRON[0] + 40) + V[:, 0] % .05 * 500, .3 + .02 * np.arange(25) / 25 + U(0, .5)), A(1.7, 1.75, 1.7) * U(.6, 1.1))
def roofing(o, ax, down, x0, x1, top, foot, S, seed, pitch=.42, start=None, drip=True, cells=4, rowlen=.5, screws=True, skip=lambda x: False):
    """Standing-seam sheets on the slope through o: ax across, down the way the water runs; top(x), foot(x): from where to where along it (S: its whole length)."""
    ax, down = unit(ax), unit(down); N = np.cross(ax, down); N = N if N[1] > 0 else -N; r = np.random.default_rng(seed); x = x0 if start is None else start; edges = [x0]
    while x < x1 - .06: 
        if x > x0 + .06: edges.append(x)
        x += pitch
    edges.append(x1); at = lambda X, s, h: o + ax * X[..., None] + down * s[..., None] + N * h[..., None]
    for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
        if skip((a + b) / 2): continue
        k = int(r.integers(6)); lap = [.42, .61, .5, .36, .57, .46][k] * 5.45; X = np.linspace(a, b, cells + 1); s0, s1 = np.array([top(q) for q in X]), np.array([foot(q) for q in X])
        if (s1 - s0).max() < .02: continue
        s1 = np.maximum(s1, s0); m = max(2, int((s1 - s0).max() / rowlen) + 1); f = np.linspace(0, 1, m); s = s0 + (s1 - s0) * f[:, None]; XX = np.broadcast_to(X, s.shape); q = (XX - a) / (b - a); ph = r.uniform(0, 6, 4); bow = np.sin(q * math.pi)
        can = bow * (.0045 * np.sin(s * r.uniform(3.2, 5) + ph[0]) + .0035 * np.sin(s * 9 + ph[1] + q * 3)) + r.normal(0, .0012); 
        if r.random() < .3: ds, dq = r.uniform(.4, max(.5, S - .3)), r.uniform(.3, .7); can = can - .011 * np.exp(-(((s - ds) / .11) ** 2 + ((q - dq) * (b - a) / .09) ** 2)) # a dent
        can = can * (s < S - .1); v = cl(s / 5.45 if S > 3 else 1 - (S - s) / 5.45, 0, .999); u0 = k * 252 + 4; uv = steeluv(u0 + q * 244 * min(1, (b - a) / pitch) , v); tint = tone(.09, 1.0, .035)
        grid(STEEL, at(XX, s, can), uv, tint, ("to", N))
        if screws:
            for sc in ([S - .06, S - .06] if s1.max() > S - .02 else []) + ([lap + .02] * 3 if S > 3 and s0.min() < lap - .1 and s1.max() > lap + .1 else []): screw(at(A(a + (b - a) * r.uniform(.12, .88)), A(sc), A(.0015)), N)
        if i: # the seam over the joint: folded twice, not quite straight
            sx, e0, e1 = a, top(a), foot(a)
            if e1 - e0 > .05: m = max(2, int((e1 - e0) / .6) + 1); s = np.linspace(e0, e1, m); w = .0025 * smoothnoise(m, i + seed); hh = .029 + .0025 * smoothnoise(m, i + seed + 50); prof = [(-.011, 0), (-.0075, .55), (-.0085, .94), (0, 1.0), (.0055, .92), (.0045, .3), (.010, 0)]; P = np.stack([at(sx + w + p, s, hh * h_ + .001) for p, h_ in prof], 1); grid(STEEL, P, steeluv(np.broadcast_to(u0 + np.linspace(-2, 9, 7), (m, 7)), np.broadcast_to(cl(s / 5.45 if S > 3 else 1 - (S - s) / 5.45, 0, 1)[:, None], (m, 7))), tint * A(1.12, 1.12, 1.1), ("to", N)); E = P[-1]; STEEL.add(E, [(0, j + 1, j) for j in range(1, 6)] if np.dot(np.cross(E[2] - E[0], E[1] - E[0]), down) > 0 else [(0, j, j + 1) for j in range(1, 6)], np.broadcast_to(steeluv(A(u0), A(.98)), (7, 2)), tint * .7)
    if drip: # the folded edge at the foot
        X = np.arange(x0, x1 + .01, .4); X[-1] = x1; q = [(-.05, .003), (.0, .004), (.016, -.002), (.02, -.010), (.014, -.045), (.022, -.056), (.012, -.056)]
        X = np.array([p for p in X]); keep = [foot(p) > S - .02 and not skip(p) for p in X]; run = []
        for p, kk in list(zip(X, keep)) + [(0, False)]:
            if kk: run.append(p)
            else:
                if len(run) > 1: Z = np.array(run); P = np.stack([at(Z, np.full(len(Z), S + d), np.full(len(Z), h) + .002 * smoothnoise(len(Z), seed + 5)) for d, h in q], 1); strip(P, CAP, tone(.05, .95), ("to", down + N * .3))
                run = []
def cap(a, b, d1, d2, seed, w=.13):
    """The ridge's cap: folded over both slopes (d1, d2 the ways down), its hem turned under."""
    a, b = A(*a), A(*b); n = max(2, int(np.linalg.norm(b - a) / .5) + 1); s = np.linspace(0, 1, n); c = a + (b - a) * s[:, None] + A(0, 1, 0) * (.004 * smoothnoise(n, seed))[:, None]; up = A(0, 1, 0); L = []
    for d, sg in ((d1, -1), (d2, 1)): d = unit(A(*d)); nn = unit(up - d * d[1]); L.append([(d * w, nn * .031), (d * w + d * .003, nn * .040), (d * (w - .012), nn * .044), (d * .03, nn * .046)])
    Q = [p + q for p, q in L[0]] + [up * .060] + [p + q for p, q in L[1]][::-1]; P = np.stack([c + q for q in Q], 1); strip(P, CAP, tone(.05), ("to", up)); ax = unit(b - a)
    for d, sg in ((d1, 0), (d2, 1)): # the closures under it, between the seams, and screws
        d = unit(A(*d)); nn = unit(up - d * d[1]); strip(np.stack([c + d * (w - .012) + nn * h for h in (.002, .042)], 1), IRON, A(.7, .7, .7), ("to", d))
        for t in np.arange(.21, np.linalg.norm(b - a), .42): screw(a + ax * t + d * (w - .035) + nn * .043, nn)
    for e, sg in ((P[0], -1), (P[-1], 1)): STEEL.add(e, [(0, j, j + 1) if np.dot(np.cross(e[4] - e[0], e[-1] - e[0]), ax * sg) > 0 else (0, j + 1, j) for j in range(1, 8)], np.broadcast_to(steeluv(A(CAP[0] + 30), A(.5)), (9, 2)), A(.7, .7, .7))
def pipe(pts, r, kind=TRIM, sides=None, tint=None, rnd=None):
    big = r > .03; sides = sides or (18 if big else 9); rnd = rnd or (.115 if big else .07); pts = [A(*p) for p in pts]; Q = [pts[0]]
    for p, q, s in zip(pts[:-2], pts[1:-1], pts[2:]): d1, d2 = unit(p - q), unit(s - q); k = min(rnd, np.linalg.norm(p - q) / 2, np.linalg.norm(s - q) / 2); Q += [(1 - t) ** 2 * (q + d1 * k) + 2 * t * (1 - t) * q + t * t * (q + d2 * k) for t in (np.linspace(0, 1, 7) if big else (0, .5, 1))]
    Q = Q + [pts[-1]]; Q = np.array([Q[0]] + [p + (q - p) * k / n for p, q in zip(Q, Q[1:]) for n in [max(1, int(np.linalg.norm(q - p) / .14)) if big else 1] for k in range(1, n + 1)]); T = unit(np.gradient(Q, axis=0)); x = unit(np.cross(T[0], A(.31, .2, .93))); a = np.linspace(0, 2 * math.pi, sides + 1); P = []
    for q, t in zip(Q, T): x = unit(x - t * (t @ x)); y = np.cross(t, x); P.append(q + r * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
    P = np.array(P); tint = tone(.05) if tint is None else tint
    if big: # (years of drips: rust and grey-green run down from its joints)
        g = np.random.default_rng(int(abs(pts[0][0]) * 1000)); L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); h = .5 + .5 * np.sin(L_ * 7.3 + 1) * np.sin(L_ * 2.9 + .4); w = np.convolve(np.pad(g.uniform(0, 1, sides), 1, 'wrap'), (.25, .5, .25), 'valid'); w = np.append(w, w[0]); C_ = tint * (.52 + .55 * w[None, :, None] + .18 * h[:, None, None]) * (1 + (h[:, None, None] * w[None, :, None] > .42) * A(.10, -.08, -.22)[None, None])
    for i in range(len(P) - 1): strip(P[i:i + 2], kind, C_[i:i + 2] if big else tint, Q[i:i + 2].mean(0), v0=.1 + L_[i] / 5.45 if big else .1 + .13 * i)
    for i, sg in ((0, -1), (-1, 1)): STEEL.add(P[i][:-1], [(0, j, j + 1) if sg * np.dot(np.cross(P[i][1] - P[i][0], P[i][2] - P[i][0]), T[i]) > 0 else (0, j + 1, j) for j in range(1, sides - 1)], np.broadcast_to(steeluv(A(IRON[0] + 50), A(.4)), (sides, 2)), A(.25, .25, .25))
def gutter(x0, x1, y, z, side, seed, r=.062):
    """A half-round gutter, open to the sky, hung on straps; side: which way the eave looks (z)."""
    n = max(2, int((x1 - x0) / .5) + 1); X = np.linspace(x0, x1, n); sag = .004 * smoothnoise(n, seed); a = np.linspace(-.05, math.pi + .05, 9); tint = tone(.05, 1.02)
    for rr, inn in ((r, 0), (r - .004, 1)): P = np.stack([np.stack([X, y + sag - rr * np.sin(q), z + side * rr * np.cos(q) * np.ones(n)], 1) for q in a], 1); strip(P, TRIM, tint * (.55 if inn else 1), (("to", A(0, 1, 0)) if inn else ("to", A(0, -1, 0))))
    pipe([(x0, y + .002, z + side * (r + .003)), (x1, y + .002, z + side * (r + .003))], .0065, sides=6, tint=tint) # its rolled bead
    for x, sg in ((x0, -1), (x1, 1)): V = np.concatenate([[[x, y, z]], np.stack([np.full(9, x), y - r * np.sin(a), z + side * r * np.cos(a)], 1)]); F = [(0, j, j + 1) for j in range(1, 9)]; q = np.cross(V[3] - V[0], V[5] - V[0])[0] * sg; STEEL.add(V, F if q > 0 else [f[::-1] for f in F], steeluv(TRIM[0] + 20 + V[:, 1] * 0 + np.arange(10), np.full(10, .6)), tint)
    for x in np.arange(x0 + .22, x1 - .1, .78): pp = [(y + .055 + .02, z - side * (r + .05)), (y + .008, z - side * (r + .002))] + [(y - (r + .003) * math.sin(q), z - side * (r + .003) * math.cos(q)) for q in np.linspace(.2, math.pi - .1, 6)] + [(y + .012, z + side * (r + .008))]; P = np.array([[(x + w, *p) for p in pp] for w in (-.014, .014)]); strip(P.transpose(1, 0, 2), IRON, A(1, 1, 1), A(x, y, z))

# ---- stone ------------------------------------------------------------------
stoneuv = lambda q, a, b: np.stack([(q % 2 + cl(a, .004, .996)) / 2, 1 - (q // 2 + cl(b, .004, .996)) / 2], -1)
def lump(c, half, seed, n=5, power=5, rough=.05, q=0, tint=None, ry=0.0, flat=None, grade=None):
    """A stone by itself: a block with its corners rubbed off, lumpy."""
    r = np.random.default_rng(seed); K_, ph = r.normal(0, 1, (6, 3)) * A(1, 1.6, 2.3, 3.4, 5, 7)[:, None], r.uniform(0, 6, 6); tint = tone(.12) if tint is None else tint; g = np.linspace(-1, 1, n); g = np.sign(g) * np.abs(g) ** .8; a, b = np.meshgrid(g, g, indexing="ij"); half = A(*half); size = max(half.max() * 2, .5) * 1.12
    for ax in range(3):
        for sg in (-1, 1):
            p = np.zeros((n, n, 3)); p[..., ax] = sg; p[..., (ax + 1) % 3] = a; p[..., (ax + 2) % 3] = b; l = (np.abs(p) ** power).sum(-1, keepdims=True) ** (1 / power); d = p / l; nz = sum(np.sin(d @ k + f) / (1 + i * .55) for i, (k, f) in enumerate(zip(K_, ph)))[..., None]; P = d * half * (1 + rough * nz * A(1, .8, 1)); 
            if flat is not None: P[..., 1] = np.minimum(P[..., 1], flat + .004 * nz[..., 0])
            i, j = [(2, 1), (0, 2), (0, 1)][ax]; T = stoneuv(q, .5 + P[..., i] / size, .5 - P[..., j] / size); C = math.cos(ry), math.sin(ry); Q = np.stack([P[..., 0] * C[0] + P[..., 2] * C[1], P[..., 1], -P[..., 0] * C[1] + P[..., 2] * C[0]], -1) + A(*c); grid(STONE, Q, T, np.broadcast_to(tint, Q.shape) * (grade(Q) if grade else 1), A(*c))
def slab(c, hx, hz, bottom, top, seed, n=26, q=0, tint=None, power=7, rag=.03, grade=None, scale=.68, ry=0.0):
    """A flat stone as it was split: a ragged outline, its rim broken away in steps, its face not quite even. One skin, so no seam shows."""
    r = np.random.default_rng(seed); a = np.linspace(0, 2 * math.pi, n, endpoint=False) + r.uniform(-.06, .06, n); k = (np.abs(np.cos(a)) ** power + np.abs(np.sin(a)) ** power) ** (-1 / power); k = k * (1 + rag * smoothnoise(n, seed) * .6) - np.abs(r.normal(0, rag, n)); chip = np.abs(r.normal(0, .012, n)) + .006; O = np.stack([np.cos(a) * k * hx, np.sin(a) * k * hz], 1); H = top - bottom; L, T = [], []
    tint = tone(.08) if tint is None else tint; nrm = unit(O / A(hx, hz)); uv0 = r.uniform(.42, .58, 2); wave = lambda p: .0035 * np.sin(p[:, 0] * 9 + seed) * np.sin(p[:, 1] * 13 + 1) + .002 * np.sin(p[:, 0] * 31 + p[:, 1] * 17)
    for f, out, y, down in ((1, -.02, bottom, H + .03), (1, .006, bottom + H * .3, H * .7 + .03), (1, -.002, bottom + H * .62, H * .38 + .03), (1, None, top - .012, .03), (1, -2, top, .012), (.72, 0, top, 0), (.42, 0, top, 0), (.12, 0, top, 0), (0, 0, top, 0)):
        d = -chip * .45 if out is None else -chip * 1.7 if out == -2 else np.full(n, out) + (r.normal(0, .005, n) if f == 1 else 0); p = O * f + nrm * d[:, None]; e = p + nrm * down; yy = y + (wave(p) if y >= top - .013 else r.normal(0, .004, n)); L.append(np.stack([p[:, 0], yy, p[:, 1]], 1)); T.append(stoneuv(q, uv0[0] + e[:, 0] * scale, uv0[1] + e[:, 1] * scale))
    P, T = np.array(L), np.array(T); P = np.concatenate([P, P[:, :1]], 1); T = np.concatenate([T, T[:, :1]], 1); C_, S_ = math.cos(ry), math.sin(ry); P = np.stack([c[0] + P[..., 0] * C_ + P[..., 2] * S_, P[..., 1], c[1] - P[..., 0] * S_ + P[..., 2] * C_], -1); mid = A(c[0], (top + bottom) / 2, c[1]); grid(STONE, P, T, np.broadcast_to(tint, P.shape) * (grade(P) if grade else 1), mid)
def masonry(x0, x1, z0, z1, y0, y1, size, seed, grade, hide=lambda p: False, bulge=.035):
    """Field stones laid round a stack: cells of a loose pattern on its unrolled face, so the corner stones go round the corner."""
    r = np.random.default_rng(seed); W, D, H = x1 - x0, z1 - z0, y1 - y0; per = 2 * (W + D); S, tries = [], 0
    while tries < 5000: # seeds, each with its own room
        tries += 1; p = r.uniform(0, per), r.uniform(-.05, H + .05), size * r.choice([.62, .8, 1.0, 1.3, 1.55], p=[.24, .26, .24, .16, .10])
        if all((min(abs(p[0] - q[0]), per - abs(p[0] - q[0])) / 1.28) ** 2 + (p[1] - q[1]) ** 2 > (.47 * (p[2] + q[2])) ** 2 for q in S): S.append(p)
    S = np.array(S); corners = [0, W, W + D, 2 * W + D, per]
    def place(u, h, d): # unrolled -> in the world, d out from the face
        u = np.asarray(u) % per; rd = .035; o = np.zeros(u.shape + (3,)); nn = np.zeros_like(o); seg = [(A(x0, 0, z1), A(1, 0, 0), A(0, 0, 1)), (A(x1, 0, z1), A(0, 0, -1), A(1, 0, 0)), (A(x1, 0, z0), A(-1, 0, 0), A(0, 0, -1)), (A(x0, 0, z0), A(0, 0, 1), A(-1, 0, 0))]
        for i, (p, t, n) in enumerate(seg):
            m = (u >= corners[i]) & (u <= corners[i + 1]); k = u[m] - corners[i]; l = corners[i + 1] - corners[i]; pn, nx = seg[i - 1][2], seg[(i + 1) % 4][2]; a = cl(1 - k / rd, 0, 1)[:, None] * .5; b = cl(1 - (l - k) / rd, 0, 1)[:, None] * .5; nn[m] = unit(n * (1 - a - b) + pn * a + nx * b); o[m] = p + t * k[:, None] - n * ((a + b) ** 2 * rd * 1.2)
        o = o + nn * np.asarray(d)[..., None]; o[..., 1] = y0 + h; return o
    for i, (u, h, sz) in enumerate(S):
        poly = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]; near = []
        for j, (a, b, z2) in enumerate(S):
            if j == i: continue
            du = (a - u + per / 2) % per - per / 2; dv = b - h
            if abs(du) < 1 and abs(dv) < 1: near.append((du, dv, z2))
        for du, dv, z2 in near: # halfway to each neighbour, the bigger taking more
            f = .5 + .28 * (sz - z2) / (sz + z2) * 1.6; l2 = du * du + dv * dv; out = []
            for k in range(len(poly)):
                p, q = poly[k], poly[(k + 1) % len(poly)]; a, b = (p[0] * du + p[1] * dv) / l2 - f, (q[0] * du + q[1] * dv) / l2 - f
                if a <= 0: out.append(p)
                if a * b < 0: t = a / (a - b); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            poly = out
            if len(poly) < 3: break
        if len(poly) < 3: continue
        p = np.array(poly); p[:, 1] = cl(p[:, 1], -h, H - h); mid = p.mean(0); 
        if hide(place(A(u + mid[0]), A(h + mid[1]), A(0.0))[0]): continue
        ar = .5 * abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])); 
        if ar < .0012: continue
        rr = math.sqrt(ar); p = mid + (p - mid) * (1 - .024 / rr)
        for _ in range(2): p = np.stack([p * .8 + np.roll(p, -1, 0) * .2, p * .2 + np.roll(p, -1, 0) * .8], 1).reshape(-1, 2)
        l = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1); cum = np.concatenate([[0], np.cumsum(l)]); n = int(cl(cum[-1] / .062, 7, 15)); t = np.linspace(0, cum[-1], n, endpoint=False); pp = np.vstack([p, p[:1]]); ring = np.stack([np.interp(t, cum, pp[:, 0]), np.interp(t, cum, pp[:, 1])], 1); ring = mid + (ring - mid) * (1 + r.normal(0, .035, n))[:, None]
        q = int(r.choice([0, 0, 1, 2, 2])); th = r.uniform(0, 6.28); half = .5 * max(np.ptp(ring[:, 0]), np.ptp(ring[:, 1])) + .02; c0 = r.uniform(half * .72, 1 - half * .72, 2) if half < .69 else A(.5, .5); dome = bulge * r.uniform(.6, 1.35) * min(1.2, rr / .15); lean = r.normal(0, .06, 2); Pl, Tl, Cl = [], [], []; tint = tone(.2, 1.0, .10)
        for f, d in ((1.0, -.022), (1.0, .30), (.9, .72), (.55, 1.0), (0, 1.03)):
            g = mid + (ring - mid) * f; dd = np.where(d < 0, d, d * dome + (g - mid) @ lean * (d > .1) + (r.normal(0, .0045, n) if f else 0) * (d > .1)); Pl.append(place(u + g[:, 0], h + g[:, 1], dd)); e = (g - mid) * .72; Tl.append(stoneuv(q, c0[0] + e[:, 0] * math.cos(th) - e[:, 1] * math.sin(th), c0[1] + e[:, 0] * math.sin(th) + e[:, 1] * math.cos(th))); Cl.append(np.broadcast_to(tint * (.62 if d < 0 else 1), (n, 3)))
        P, T, C_ = (np.array(a) for a in (Pl, Tl, Cl)); w = lambda a: np.concatenate([a, a[:, :1]], 1); P = w(P); grid(STONE, P, w(T), w(C_) * grade(P), ("to", place(A(u + mid[0]), A(h + mid[1]), A(1.0)) - place(A(u + mid[0]), A(h + mid[1]), A(0.0))))
    # the mortar between them, struck back, uneven
    nu, nv = int(per / .085), int(H / .1); cut = .5
    for a in np.arange(0, per - .01, per / 8):
        uu, vv = np.meshgrid(np.linspace(a, a + per / 8, nu // 8 + 1), np.linspace(0, H, nv + 1), indexing="ij"); P = place(uu, vv, -.002 + .005 * np.sin(uu * 37 + 2 * np.sin(vv * 23)) * np.sin(vv * 31 + uu * 9)); f = lambda x, l: np.abs((x / l + 1) % 2 - 1); grid(STONE, P, stoneuv(3, .02 + .95 * f(uu - a, .7), .02 + .95 * f(vv, .95)), A(1.0, .97, .9) * grade(P), ("to", P.mean((0, 1)) - A((x0 + x1) / 2, P[..., 1].mean(), (z0 + z1) / 2)))

# ==== the house =============================================================
X0, X1, Z0, Z1, HH, EAVE, OV = -4.4, 4.4, -9.4, -2.2, 6.3, 3.3, .55; CZ = -5.8; TAN = (HH - EAVE) / 3.6; COS = math.cos(math.atan(TAN)); W2 = 4.95; RUN = 4.15; LEN = RUN / COS
main = lambda z: HH + .13 - abs(z - CZ) * TAN; lean = lambda z: 2.525 + .2927 * (-.15 - z); LT = .2927; LC = math.cos(math.atan(LT)); GP, GT = 3.6, .7; GC = math.cos(math.atan(GT)); gab = lambda x: GP - GT * abs(x); DP, DT = 5.76, .8; dorm = lambda x: DP - DT * abs(x)
damp = lambda P: 1 - .5 * np.exp(-cl(P[..., 1:2], 0, 9) / .10) * A(.8, .72, 1.0) # green-black near the ground
brown = A(.88, .80, .72)
def under(o, along, across, n, w, t, k0, **k): pass

def roof():
    s_of = lambda z: abs(z - CZ) / COS
    # front slope: open where the porch's gable runs up into it
    def ft(x): return LEN if abs(x) > .943 else abs(CZ - (CZ + (HH + .13 - GP + GT * abs(x)) / TAN)) / COS + .02
    roofing(A(0, HH + .13, CZ), A(1, 0, 0), A(0, -TAN, 1), -W2, W2, lambda x: .03, ft, LEN, 1); roofing(A(0, HH + .13, CZ), A(1, 0, 0), A(0, -TAN, -1), -W2, W2, lambda x: .03, lambda x: LEN, LEN, 2)
    cap((-W2 - .01, HH + .13, CZ), (W2 + .01, HH + .13, CZ), (0, -TAN, 1), (0, -TAN, -1), 3)
    for s in (1, -1): # what it lies on (nothing seen of it but at the edges): keeps moon and rain out
        q = lambda z, d: main(z) - d; n = 9; z = np.linspace(CZ, CZ + s * (RUN - .02), n); X = np.linspace(-W2 + .02, W2 - .02, 3)
        P = np.array([[(x, main(zz) - .02, zz) for x in X] for zz in z]); 
        if s > 0: P = P[:8]
        grid(WOOD, P, timberuv(BOARD[0], np.broadcast_to(A(.1, .5, .9), P.shape[:2]), np.broadcast_to(np.linspace(0, .5, len(P))[:, None], P.shape[:2])), brown * .6, ("to", A(0, -1, 0)))
        N = unit(A(0, 1, s * TAN)); D = unit(A(0, -TAN, s)); nb = 30
        for sx in (-1, 1): # boards under the gables' overhang, across the purlins
            for i in range(nb): b = LEN / nb; board(A(sx * 4.27, main(CZ), CZ) + D * b * (i + .5) - N * .035, A(sx * .655, 0, 0), D * (b - .006), N * .022, BOARD[(i + 2) % 6], tone(.16) * brown, rows=2, t=(lambda a: (a, a + .19))(U(0, .8)), thin=True)
        if s < 0:
            for i in range(4): # and under the eaves at the back
                for j in range(3): board(A(-4.93 + j * 3.29, main(CZ - 3.55), CZ - 3.55) + D * (.17 * i + .1) - N * .035, A(3.285, 0, 0), D * .165, N * .022, BOARD[(i + j) % 6], tone(.16) * brown, rows=4, thin=True)
            for x in np.arange(-4.7, 4.71, .672): log((x + U(-.02, .02), main(-9.2) - .14, -9.2), (x + U(-.02, .02), main(-9.90 + U(-.02, .03)) - .14, -9.90 + U(-.02, .03)), .055, .05, sides=9, step=.25, wob=.004, face=(0, 1), tint=tone(.12) * brown)
        else:
            for sx in (-1, 1): board(A(sx * 4.62, main(-1.66) - .10, -1.665), A(sx * .33, 0, 0), A(0, .13, 0), A(0, 0, .03), SIDING[3], rows=2, t=(.1, .3))
        for sx in (-1, 1): # barge boards, a second one lapped over the first, and the steel folded over them
            a, m, b = 0.0, 2.6 + .3 * sx * s, LEN + .02
            for (p, q, st, o) in ((m - .12, b, BIG, .036), (a, m, BIG, 0)): board(A(sx * (W2 + .018 + o * .75), main(CZ), CZ) + D * p - N * .115, D * (q - p), N * .19 * U(.96, 1.03), A(sx * .032, 0, 0), SIDING[int(U(0, 11))], tone(.08, 1.0) * A(.92, .94, .97), rows=8, warp=.007)
            n = 12; k = np.linspace(-.02, LEN + .015, n); wv = .003 * smoothnoise(n, 31 + sx + s); c = A(0, main(CZ), CZ) + D * k[:, None]; prof = [(W2 - .12, .003), (W2 - .115, .014), (W2 + .03, .016), (W2 + .072, .014), (W2 + .078, .006), (W2 + .078, -.06), (W2 + .086, -.07), (W2 + .078, -.071)]; strip(np.stack([c + A(sx, 0, 0) * (p + (wv[:, None] if p > W2 else 0)) + N * h for p, h in prof], 1), CAP, tone(.06), ("to", A(sx, .6, 0)))
            for i in np.arange(.3, LEN, .55): screw(A(sx * (W2 + .0785), main(CZ), CZ) + D * i - N * .03, A(sx, 0, 0))
            for z in ([CZ] if s > 0 else []) + [CZ + s * 1.75, CZ + s * 3.42]: # purlin ends out under them, axed to a point below
                r = .135 if z != CZ + s * 1.75 else .115; y = main(z) - (.05 + r) / COS + (.0 if z != CZ else .01); e = 4.80 + U(-.02, .05); log((sx * 4.12, y, z), (sx * e, y - .004, z), r, r * .96, sides=16, step=.12, wob=.003, face=(0, 1))
    # gutter along the back, a pipe down either end
    y = main(CZ - RUN) - .075; gutter(-W2 + .02, W2 - .02, y, CZ - RUN - .068, -1, 21)
    for sx in (-1, 1):
        x = sx * 4.12; pipe([(x, y - .05, CZ - RUN - .068), (x, y - .17, CZ - RUN - .068), (x, y - .62, -9.475), (x, .2, -9.475), (x + sx * .02, .06, -9.62), (x + sx * .02, .02, -9.78)], .038)
        for h in (.5, 1.35, 2.1): pipe([(x, h, -9.475), (x, h + .035, -9.475)], .0425, IRON, tint=A(1.2, 1.2, 1.2)); pipe([(x, h + .017, -9.45), (x, h + .017, -9.36)], .006, IRON, sides=5)

def dormer():
    zf, hw = -3.25, .62; back = lambda x: CZ + (HH + .13 - dorm(x)) / TAN
    for s in (-1, 1): # its two slopes: x is now the way down
        o = A(0, DP, 0); L = .80 / math.cos(math.atan(DT)); C_ = math.cos(math.atan(DT)); lim = lambda z: L if z > back(.8) else max(0, (DP - (HH + .13 - (z - CZ) * TAN)) / DT) / C_ + .01
        roofing(o, A(0, 0, 1), A(s, -DT, 0), -4.98, -3.02, lambda z: .02, lim, L, 40 + s, pitch=.33, start=-3.02 - .33 * 6 + .0, rowlen=.3); D = unit(A(s, -DT, 0)); N = unit(A(s * DT, 1, 0))
        for i in range(5): b = L / 5; board(A(0, DP, -4.7 + (.35 * i)) + D * b * (i + .5) - N * .034, A(0, 0, 1.66 - .35 * i), D * (b - .005), N * .024, BOARD[(i * 2 + s) % 6], tone(.12) * brown, rows=2, t=(.1, .55), thin=True)
        board(A(0, DP, -3.005) + D * .0 - N * .075, D * (L + .01), N * .12, A(0, 0, .026), SIDING[4 + s], tone(.08, 1.1), rows=3, t=(0, .5)); k = np.linspace(-.01, L + .01, 4); c = A(0, DP, 0) + D * k[:, None]; strip(np.stack([c + A(0, 0, z) + N * h for z, h in ((-3.10, .003), (-3.09, .013), (-2.995, .014), (-2.985, .006), (-2.985, -.045))], 1), CAP, tone(.06), ("to", A(0, .6, 1)))
        # cheeks: lapped boards let into the slope; where they meet the steel, lead
        for j in range(9):
            y = 4.24 + j * .108; zb = CZ + (HH + .13 - y) / TAN - .12
            if zb < zf - .06: board(A(s * (hw - .004), y + .052, zf - .02), A(0, 0, zb - zf + .02), A(0, .122, 0) + A(s * -.014, 0, 0), A(s * .022, .003, 0), SIDING[(j * 3 + s) % 11], tone(.12), rows=3, t=(lambda a: (a, a + .5))(U(0, .4)), thin=True)
        z = np.linspace(-4.31, zf + .05, 6); strip(np.array([[(s * (hw + .13), main(q) + .005, q), (s * (hw + .03), main(q) + .010, q), (s * (hw + .015), main(q) + .022, q), (s * (hw + .014), main(q) + .11, q)] for q in z]), LEAD, tone(.06, .9), ("to", A(s, 1, 0)))
        board(A(s * (hw - .045), 4.19, zf + .005), A(0, 1.02, 0), A(.11, 0, 0), A(0, 0, .10), SIDING[6 + s], tone(.08), rows=4, t=(0, .55))
    for s in (-1, 1): z = np.linspace(-4.97, -3.03, 9); xb = cl(np.array([(q + 4.984) / .96 if q < -4.216 else .79 for q in z]), .01, .79); grid(WOOD, np.array([[(0, DP - .015, q), (s * x, dorm(x) - .015, q)] for q, x in zip(z, xb)]), timberuv(BOARD[0], np.array([[.1, .9]] * 9), np.array([[.1, .1]] * 9)), brown * .6, ("to", A(0, -1, 0))); xs = np.linspace(0, .80, 6); strip(np.array([[(s * max(0, x - .06), dorm(max(0, x - .06)) + .007, back(x)), (s * x, dorm(x) + .010, back(x) - .01), (s * (x + .02), main(back(x) - .10) + .010, back(x) - .11)] for x in xs]), LEAD, tone(.05, .95), ("to", A(0, 1, 0)))
    cap((0, DP, -5.02), (0, DP, -3.0), (1, -DT, 0), (-1, -DT, 0), 44, w=.10); X = np.linspace(-hw - .13, hw + .13, 5); strip(np.array([[(x, main(-3.02) + .006, -3.02), (x, main(-3.17) + .010, -3.17), (x, main(-3.19) + .03, -3.192), (x, main(-3.19) + .16, -3.195)] for x in X]), LEAD, tone(.05, .9), ("to", A(0, 1, 1)))
    # front: boards round the window, a gable of upright ones over it
    for y, h in ((4.29, .13),): board(A(-.57, y + .02, zf), A(1.14, 0, 0), A(0, h, 0), A(0, 0, .028), SIDING[1], rows=3, t=(0, .6))
    for s in (-1, 1): board(A(s * .455, 4.33, zf), A(0, .72, 0), A(.17, 0, 0), A(0, 0, .026), SIDING[8 + s], rows=3, t=(.1, .5))
    for i in range(9): x = -.56 + i * .14; top = dorm(max(0, abs(x) - .0)) - .07; board(A(x, 4.99, zf + .004), A(0, max(.05, top - 4.99), 0), A(.134, 0, 0), A(0, 0, .024), SIDING[i], tone(.12), rows=2, t=(lambda a: (a, a + .35))(U(0, .6)), thin=True)
    x0, x1, y0, y1 = -.37, .37, 4.38, 5.0; zz = zf + .03
    for a, l, w in ((A(x0 - .02, y0 - .03, zz), A(0, y1 - y0 + .08, 0), A(.075, 0, 0)), (A(x1 + .02, y0 - .03, zz), A(0, y1 - y0 + .08, 0), A(.075, 0, 0)), (A(x0 - .08, y1 + .03, zz + .006), A(x1 - x0 + .16, 0, 0), A(0, .085, 0))): board(a, l, w, A(0, 0, .034), SIDING[int(U(0, 11))], tone(.05, 1.12), rows=3, t=(.1, .5))
    board(A(x0 - .09, y0 - .035, zz + .012), A(x1 - x0 + .18, 0, 0), A(0, -.012, .10), A(0, .034, 0), SIDING[2], tone(.05, 1.1), rows=3, t=(.2, .7)); zs = zf - .02
    for a, l, w in ((A(x0 + .035, y0, zs), A(0, .62, 0), A(.042, 0, 0)), (A(x1 - .035, y0, zs), A(0, .62, 0), A(.042, 0, 0)), (A(x0, y0 + .02, zs), A(.74, 0, 0), A(0, .045, 0)), (A(x0, y1 - .02, zs), A(.74, 0, 0), A(0, .042, 0)), (A(0, y0, zs - .003), A(0, .62, 0), A(.022, 0, 0)), (A(x0, 4.69, zs - .003), A(.74, 0, 0), A(0, .022, 0))): board(a, l, w, A(0, 0, .03), SIDING[int(U(0, 11))], tone(.05, .95), rows=2, t=(.1, .5), round_=.004)
    # an old curtain drawn over it, the lamp somewhere behind (its light is in its colour)
    n, m = 57, 9; u = np.linspace(-.40, .40, n); v = np.linspace(4.36, 5.02, m); UU, VV = np.meshgrid(u, v, indexing="ij"); fold = np.sin(UU * 58 + 1.4 * np.sin(UU * 13)) * (.55 + .45 * (5.02 - VV) / .66); gap = np.exp(-((UU - .035) / .013) ** 2); P = np.stack([UU, VV, zf - .085 + .016 * fold], -1); lamp = np.exp(-(((UU + .10) / .30) ** 2 + ((VV - 4.62) / .27) ** 2)); e = (.16 + .84 * lamp) * (.66 + .34 * fold) + gap * .5 * lamp; e *= 1 - .45 * np.exp(-(VV - 4.36) / .05); grid(GLOW, P, np.stack([UU * 0 + .5, VV * 0 + .5], -1), e[..., None] * A(1, .56, .235), ("to", A(0, 0, 1)))

def porch():
    zp = -.52; posts = (-4.25, -1.25, 1.25, 4.25); g = damp
    # lean-to: steel, boards under it, log rafters on a plate
    zv = lambda x: -.15 - (GP - GT * abs(x) - 2.525) / LT; o = A(0, lean(-1.63), -1.63); S = 1.48 / LC
    def ft(x): return S if abs(x) > 1.54 else max(0, (zv(x) + 1.63) / LC)
    roofing(o, A(1, 0, 0), A(0, -LT, 1), -4.65, 4.65, lambda x: 0, ft, S, 60, start=-4.65 + .21, skip=lambda x: abs(x) < .9, rowlen=.36); N = unit(A(0, 1, LT)); D = unit(A(0, -LT, 1))
    walked = lambda P: 1 - .0 * P[..., :1]
    for i in range(51):
        x = -4.6 + i * .184; z1 = -.66 if abs(x) < 1.40 else -.165 + U(-.006, .006); board(A(x, lean(-2.24) - .036 / LC, -2.24), A(0, -LT, 1) * (z1 + 2.24), A(.180, 0, 0), N * .022, BOARD[int(R.integers(6))], tone(.17, 1.05) * brown, rows=3, t=(lambda a: (a, a + .58))(U(0, .4)), thin=True)
    grid(WOOD, np.array([[(x, lean(z) - .02, z) for z in (-2.24, -.67)] for x in (-4.66, 4.66)]), timberuv(BOARD[1], np.array([[.1, .9]] * 2), np.array([[0, 0], [1, 1.]])), brown, ("to", A(0, -1, 0)))
    for sx in (-1, 1):
        for x in (1.62, 2.28, 2.95, 3.6, 4.18): log((sx * (x + U(-.02, .02)), lean(-2.22) - .098, -2.22), (sx * (x + U(-.02, .02)), lean(-.24) - .098, -.24 + U(-.02, .02)), .047, .043, sides=12, step=.2, wob=.008, face=(0, 1), tint=tone(.12) * brown)
        log((sx * 1.22, 2.355, zp), (sx * 4.52, 2.345, zp), .118, .108, sides=18, step=.12, wob=.012, face=(0, 1))
        board(A(sx * 4.66, lean(-2.2) - .085, -2.2), A(0, -LT, 1) * 2.055, N * .13, A(.028, 0, 0), BOARD[2 + sx], tone(.1, 1.05), rows=5, t=(.1, .7)); k = np.linspace(-1.62, -.145, 5); strip(np.array([[(sx * (4.56 + p), lean(z) + h, z) for p, h in ((0, .003), (.005, .012), (.11, .013), (.117, .004), (.117, -.045))] for z in k]), CAP, tone(.05), ("to", A(sx, .6, 0)))
        board(A(sx * 1.64, lean(-.15) - .075, -.158), A(sx * 3.02, 0, 0), A(0, .10, 0), A(0, 0, .024), BOARD[4], tone(.1), rows=6)
        # its gutter and the pipe: into the barrel on one side, into the ground on the other
        y = lean(-.15) - .075; gutter(*sorted((sx * 1.72, sx * 4.66)), y, -.078, 1, 60 + sx)
    pipe([(4.60, y - .05, -.078), (4.60, y - .16, -.078), (4.60, y - .30, -.60), (4.60, y - .42, -1.72), (4.60, 1.32, -1.72), (4.16, 1.10, -1.72), (4.10, .96, -1.72)], .036); pipe([(4.60, 2.12, -.60), (4.33, 2.10, -.54)], .007, IRON, sides=5)
    for h in ((4.60, y - .30, -.60), (4.60, 1.6, -1.72)): pipe([A(*h) - A(0, .018, 0), A(*h) + A(0, .018, 0)], .0425, IRON, tint=A(1.2, 1.2, 1.2))
    pipe([(4.60, 1.6, -1.72), (4.42, 1.6, -2.22)], .007, IRON, sides=5)
    pipe([(-4.60, y - .05, -.078), (-4.60, y - .16, -.078), (-4.46, y - .42, -.50), (-4.46, .22, -.50), (-4.50, .10, -.40), (-4.54, .05, -.22)], .036)
    for h in (.6, 1.7): pipe([(-4.46, h, -.50), (-4.46, h + .035, -.50)], .040, IRON, tint=A(1.2, 1.2, 1.2)); pipe([(-4.43, h + .017, -.505), (-4.33, h + .017, -.515)], .007, IRON, sides=5)
    # posts on stones; the middle ones carry the truss
    for i, x in enumerate(posts):
        mid = abs(x) < 2; r = .108 if mid else .104; log((x, .115, zp), (x + U(-.01, .01), 2.385 if mid else 2.265, zp), r, r * .90, sides=20, step=.10, wob=.010, butt=.42, face=(0, 1), grade=lambda P: 1 - .45 * np.exp(-cl(P[..., 1:2] - .1, 0, 9) / .13) * A(.8, .72, 1)); slab((x, zp), .215 + U(-.015, .02), .205 + U(-.015, .02), -.08, .125, 70 + i, n=18, q=[0, 2, 0, 1][i], ry=U(-.5, .5), power=3.6, rag=.035, grade=damp)
        for s in (-1, 1): # braces, grown crooked, let into post and plate
            if abs(x + s * .5) < 4.4: log((x + s * .05, 1.74, zp), (x + s * .53, 2.40 if mid and x * s < 0 else 2.31, zp), .056, .050, sides=12, step=.1, bow=(s * .022, -.026, 0), wob=.004, face=(0, 0)); 
            if abs(x + s * .5) < 4.4:
                for (px, py, d) in ((x + s * .135, 1.835, 1), (x + s * .47, 2.262, 1)): # the pegs' heads
                    a = np.linspace(0, 6.283, 7)[:-1]; c = A(px, py, zp + .054); V = np.concatenate([c + .011 * np.stack([np.cos(a), np.sin(a), 0 * a - 1.4], 1), c + .010 * np.stack([np.cos(a), np.sin(a), 0 * a + .3], 1), [c + A(0, 0, .006)]]); F = [f for j in range(6) for f in ((j, (j + 1) % 6, 6 + (j + 1) % 6), (j, 6 + (j + 1) % 6, 6 + j), (6 + j, 6 + (j + 1) % 6, 12))]; e = ENDS[3]; WOOD.add(V, F, np.stack([(e[0] + .17 + (V[:, 0] - px) * 5) / TS, 1 - (e[1] + .17 + (V[:, 1] - py) * 5) / TS], 1), A(.75, .72, .7))
    # rails and spindles, no two alike
    for s in (-1, 1):
        log((s * 1.20, .235, zp), (s * 4.30, .225, zp), .046, .041, sides=12, step=.16, wob=.010, face=(0, 0)); log((s * 1.20, .900, zp), (s * 4.30, .89, zp), .050, .045, sides=14, step=.13, wob=.013, face=(0, 0), tint=tone(.05, 1.12)); x = 1.46
        while x < 4.12: q = R.normal(0, .012); log((s * x, .235, zp + U(-.008, .008)), (s * (x + q), .89, zp + U(-.008, .008)), U(.017, .024), U(.015, .021), sides=8, step=.11, wob=.011, face=(0, 0)); x += U(.145, .185)
    # the truss over the door: a tie on the posts, two rafters notched in, a king post, struts; its foot 2.3 m over the deck
    log((-1.53, 2.468, zp), (1.53, 2.468, zp), .112, .106, sides=20, step=.10, wob=.004)
    ry = lambda x: gab(x) - .055 / GC - .078 / GC
    for s in (-1, 1): log((s * 1.40, ry(1.40) + .015, zp), (s * -.04, ry(-.04) + (.0 if s > 0 else -.0), zp + s * .001), .078, .072, sides=16, step=.11, wob=.006, face=(1, 0)); log((s * .07, 2.68, zp), (s * .62, ry(.62) + .02, zp), .046, .042, sides=12, step=.12, bow=(0, -.02, 0), wob=.004, face=(0, 0))
    log((0, 2.50, zp + .004), (0, GP - .19, zp + .004), .082, .074, sides=16, step=.1, wob=.004, face=(0, 0))
    log((0, GP - .055 / GC - .083, -.70), (0, GP - .055 / GC - .083, -.055), .074, .070, sides=14, step=.12, wob=.003, face=(0, 1))
    for i in range(20): x = -1.375 + i * .1447; t = gab(abs(x) + .07) - .075; board(A(x, 2.50, -.655), A(0, max(.02, t - 2.50), 0), A(.139, 0, 0), A(0, 0, .024), SIDING[int(R.integers(11))], tone(.15, .95) * A(.95, .9, .86), rows=3, t=(lambda a: (a, a + .5))(U(0, .45)), thin=True)
    for sg in (-1, 1): grid(WOOD, np.array([[(x, 2.51, -.672 + .002 * sg), (x, gab(x) - .03, -.672 + .002 * sg)] for x in (-1.45, 0, 1.45)]), timberuv(SIDING[0], np.array([[.1, .1], [.5, .5], [.9, .9]]), np.array([[.1, .5]] * 3)), brown * .5, ("to", A(0, 0, sg)))
    # its little roof
    L = 1.60 / GC
    for s in (-1, 1):
        D = unit(A(s, -GT, 0)); N = unit(A(s * GT, 1, 0))
        def ft(z): x = 1.60 if z > -.15 else (GP - lean(z)) / GT if z > -1.63 else (GP - main(z)) / GT; return cl(x, 0, 1.6) / GC + .006
        roofing(A(0, GP, 0), A(0, 0, 1), A(s, -GT, 0), -2.44, .0, lambda z: .02, ft, L, 80 + s, start=-2.44 + .14, rowlen=.33); nb = 11
        for i in range(nb): b = (L - .02) / nb; board(A(0, GP, -.74) + D * b * (i + .5) - N * .036, A(0, 0, .735), D * (b - .005), N * .024, BOARD[(i * 5 + s) % 6], tone(.15, 1.05) * brown, rows=2, t=(lambda a: (a, a + .21))(U(0, .75)), thin=True)
        board(A(0, GP, .014) - N * .10, D * (L + .02), N * .165, A(0, 0, .03), SIDING[5 + s], tone(.06, 1.02) * A(.92, .94, .97), rows=6, warp=.006); k = np.linspace(-.02, L + .012, 6); c = A(0, GP, 0) + D * k[:, None]; strip(np.stack([c + A(0, 0, z) + N * h for z, h in ((-.10, .003), (-.095, .013), (.03, .015), (.04, .006), (.04, -.055), (.048, -.063))], 1), CAP, tone(.06), ("to", A(0, .6, 1)))
        for i in np.arange(.25, L, .45): screw(c[0] + D * i + A(0, 0, .0405) - N * .025, A(0, 0, 1))
        zz = np.array([-2.42, -2.1, -1.8, -1.63, -1.3, -.95, -.6, -.3, -.15]); xx = np.array([(GP - (lean(z) if z > -1.63 else main(z))) / GT for z in zz]); xx = np.maximum(xx, .0); low = lambda x, z: max(lean(z), main(z) if z <= -1.60 else -9)
        strip(np.array([[(s * max(0, x - .10), gab(x - .10) + .008, z), (s * x, gab(x) + .009, z), (s * (x + .10), low(x + .1, z) + .009, z)] for x, z in zip(xx, zz)]), LEAD, tone(.05, .95), ("to", A(0, 1, 0)))
    for s in (-1, 1): z = np.array([-2.43, -2.1, -1.8, -1.63, -1.3, -1.0, -.66, -.5, -.3, -.155, -.02]); vx = [min(1.585, max(.01, (GP - (main(q) if q <= -1.63 else lean(q)) - .03) / GT)) if q < -.15 else 1.585 for q in z]; grid(WOOD, np.array([[(0, GP - .018, q), (s * x, gab(x) - .018, q)] for q, x in zip(z, vx)]), timberuv(BOARD[0], np.array([[.1, .9]] * 11), np.array([[.1, .1]] * 11)), brown * .6, ("to", A(0, -1, 0)))
    cap((0, GP, -2.46), (0, GP, .035), (1, -GT, 0), (-1, -GT, 0), 90, w=.105)
    # the deck: worn planks, darker and polished on the way to the door, on a sill and joists
    path = lambda P: np.where(True, 1 - .34 * np.exp(-(P[..., 0:1] / .52) ** 4) - .10 * np.exp(-((P[..., 2:3] + .42) / .1) ** 2), 1) * A(.98, .98, 1.0)
    x, i = -4.4, 0
    while x < 4.38:
        w = min(U(.132, .156), 4.4 - x); hollow = .004 * math.exp(-((x + w / 2) / .4) ** 4); board(A(x + w / 2, .030 + U(-.002, .0015) - hollow, -2.215), A(0, 0, 1.83 + U(-.012, .008)), A(w - U(.005, .010), 0, 0), A(0, .038, 0), DECK[(i * 7) % 26], tone(.13, 1.0, .05), rows=7, warp=.0028, rag=.006, t=(0, 1), round_=.006, grade=path); x += w; i += 1
    board(A(-4.4, -.045, -.43), A(8.8, 0, 0), A(0, .13, 0), A(0, 0, .05), BOARD[5], A(.62, .6, .55), rows=12); 
    # the flat stone at the door
    slab((0, .045), .70, .265, -.16, .047, 99, n=34, q=0, tint=A(.95, .95, .93), grade=lambda P: 1 - .4 * np.exp(-cl(P[..., 1:2], 0, 1) / .02) * A(.8, .7, 1))

def chimney():
    soot = lambda P: 1 - .74 * cl((P[..., 1:2] - 7.25 + .25 * np.sin(P[..., 0:1] * 9 + P[..., 2:3] * 7)) / 1.0, 0, 1) ** 1.5 * A(1, 1.03, 1.06)
    masonry(-.55, .55, -9.25, -8.55, 3.3, 8.40, .235, 5, soot, hide=lambda p: p[1] < main(p[2]) - .22)
    slab((-.33, -8.9), .37, .50, 8.355, 8.535, 110, n=22, q=2, tint=A(.62, .60, .57), power=9, rag=.012); slab((.385, -8.895), .345, .505, 8.35, 8.528, 111, n=22, q=2, tint=A(.55, .54, .52), power=9, rag=.012, ry=.012) # (one slab, cracked through)
    lump((0, 8.555, -8.9), (.47, .05, .27), 112, n=9, power=4, rough=.03, q=3, tint=A(.5, .48, .45)) # the mortar the pots stand in
    for x, h, rr in ((-.24, .40, .125), (.245, .33, .118)): # two pots, turned, thumbed, sooted
        prof = [(1.02, 0), (1.0, .06), (.92, .1), (.9, h - .10), (1.0, h - .075), (1.06, h - .05), (1.06, h - .015), (1.0, h), (.86, h), (.82, h - .03), (.8, h - .2)]; a = np.linspace(0, 2 * math.pi, 19); T, P = [], []; l = 0
        for j, (q, y) in enumerate(prof): l += .04 if j else 0; P.append(np.stack([x + rr * q * np.cos(a) * (1 + .01 * np.sin(3 * a)), np.full(19, 8.575 + y) + .003 * np.sin(2 * a), -8.9 + rr * q * np.sin(a)], 1)); T.append(stoneuv(2, .05 + a / 7.2, np.full(19, .1 + y * 1.0 if j < 8 else .5)))
        P, T = np.array(P), np.array(T); c = A(1.12, .56, .36) * (1 - .75 * cl((P[..., 1:2] - 8.7) / .28, 0, 1)); c[8:] = A(.10, .095, .09); cen = A(x, 8.7, -8.9); grid(STONE, P[:9], T[:9], c[:9], cen); grid(STONE, P[8:], T[8:], c[8:], ("to", A(0, 1, 0)))
        a = a[:-1]; V = np.stack([x + rr * .81 * np.cos(a), np.full(18, 8.575 + h - .19), -8.9 + rr * .81 * np.sin(a)], 1); STONE.add(V, [(0, j + 1, j) for j in range(1, 17)], np.broadcast_to(stoneuv(3, A(.5), A(.5)), (18, 2)), A(.03, .03, .03))
    # lead where it goes through the roof: an apron below, a gutter above, steps up the sides let into the joints
    for z, d in ((-9.25, -1), (-8.55, 1)): X = np.linspace(-.70, .70, 6); strip(np.array([[(x, main(z + d * .20) + .012, z + d * .20), (x, main(z + d * .05) + .022, z + d * .05), (x, main(z + d * .045) + .06, z + d * .045), (x, main(z) + .20, z + d * .04)] for x in X]), LEAD, tone(.05, .85), ("to", A(0, 1, d)))
    for s in (-1, 1):
        for i in range(6): z = -9.29 + i * .135; y = main(z); board_ = [[(s * (.55 + .19), main(q) + .012, q), (s * .606, main(q) + .016, q), (s * .600, main(q) + .035, q), (s * .598, main(z + .135) + .10, q)] for q in np.linspace(z, z + .15, 3)]; strip(np.array(board_), LEAD, tone(.1, .9), ("to", A(s, 1, 0)))
    # the stack down the back wall, wider, to the ground
    masonry(-.80, .80, -9.86, -9.30, -.1, 2.92, .30, 8, damp, hide=lambda p: p[2] > -9.36)
    lump((0, 2.95, -9.62), (.82, .07, .28), 113, n=8, power=7, rough=.02, q=2)

def finish(b, name, occ):
    """A bucket as an object, its tones darkened where it lies shut in."""
    V = np.concatenate(b.V); F = np.concatenate(b.F); T = np.concatenate(b.T); C = np.concatenate(b.C); B = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1); m = bpy.data.meshes.new(name); m.from_pydata(B.tolist(), [], F.tolist()); m.update(); o = bpy.data.objects.new(name, m); K.C.scene.collection.objects.link(o)
    li = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", li); uv = m.uv_layers.new(name="uv"); uv.data.foreach_set("uv", T[li].astype(np.float32).ravel()); a = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    # one skin where nets meet (their places on the sheet are kept at the faces' corners)
    bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bm.to_mesh(m); bm.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians({"steel": 32, "stone": 62}.get(name, 48))); m.update()
    if occ:
        n = len(m.vertices); P = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", P); P = P.reshape(-1, 3); N = np.empty(n * 3, np.float32); m.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); rr = np.random.default_rng(1); D = unit(rr.normal(0, 1, (18, 3))); s = np.zeros(n); cast = occ.ray_cast; far = .75
        for i in range(n):
            nn = N[i]; p = Vector(P[i] + nn * .006); h = 0
            for d in D: v = d if d @ nn > 0 else -d; q = cast(p, Vector(v), far); h += (1 - q[3] / far) * (v @ nn) if q[3] is not None else 0
            s[i] = h / 9.0
        a = m.color_attributes["Col"]; c = np.empty(n * 4, np.float32); a.data.foreach_get("color", c); c = c.reshape(-1, 4); k = {"stone": .5}.get(name, .62); c[:, :3] *= (1 - k * cl(s, 0, 1) ** .8)[:, None]; a.data.foreach_set("color", c.ravel())
    m.materials.append(bpy.data.materials.new({"glow": "roof-glow"}.get(name, "roof-" + name))); print(name, len(F), "triangles", len(m.vertices), "points", flush=True); return o

if __name__ == "__main__":
    import time; t = time.time(); K.start(6); roof(); dormer(); porch(); chimney(); print("built", round(time.time() - t), "s", flush=True)
    # what shuts the light in: all of it, and the walls it stands on
    V, F, n = [], [], 0
    for b in (WOOD, STEEL, STONE): V.append(np.concatenate(b.V)); F.append(np.concatenate(b.F) + n); n += len(V[-1])
    V.append(A((-4.4, 0, -2.2), (4.4, 0, -2.2), (4.4, 3.3, -2.2), (-4.4, 3.3, -2.2), (-4.4, 0, -9.4), (4.4, 0, -9.4), (4.4, 3.3, -9.4), (-4.4, 3.3, -9.4), (-4.4, 6.3, -5.8), (4.4, 6.3, -5.8), (-20, -.02, -20), (20, -.02, -20), (20, -.02, 20), (-20, -.02, 20))); q = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7), (0, 3, 7), (0, 7, 4), (1, 2, 6), (1, 6, 5), (3, 8, 7), (2, 9, 6), (10, 11, 12), (10, 12, 13)]; F.append(np.array(q) + n); V = np.concatenate(V); F = np.concatenate(F); occ = BVHTree.FromPolygons(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), F.tolist())
    O = [finish(b, k, occ if k != "glow" else None) for b, k in ((WOOD, "timber"), (STEEL, "steel"), (STONE, "stone"), (GLOW, "glow"))]; print("shade", round(time.time() - t), "s", flush=True)
    # (tones are kept in bytes, 160 for one)
    for o in O: a = o.data.color_attributes["Col"]; c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] = cl(c[:, :3] * (.6275 if o.name != "glow" else 1), 0, 1); a.data.foreach_set("color", c.ravel()); o.data.color_attributes.active_color = a
    K.savetoned("roof", O, "roofpack.mjs")
