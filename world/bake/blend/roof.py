# The roof, the porch and the chimney of the log house: hand-split shakes gone
# grey, slipped, mossed and patched with tin, on a frame that has sagged,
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
from roofskin import TS, BIG, SMALL, BOARD, DECK, SIDING, ENDS, STUB, FW, FH, TIN, MOSS, LITTER, crack, knots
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
def gutter(x0, x1, y, z, side, seed, r=.062): # (bent under the ice of many winters)
    """A half-round gutter, open to the sky, hung on straps; side: which way the eave looks (z)."""
    n = max(2, int((x1 - x0) / .34) + 1); X = np.linspace(x0, x1, n); sag_ = .009 * smoothnoise(n, seed) - .035 * np.exp(-((X - x0 - (x1 - x0) * .62) / .5) ** 2); a = np.linspace(-.05, math.pi + .05, 9); tint = tone(.05, 1.02); rs = cl(.35 + .75 * np.sin(X * 3.1 + seed) * np.sin(X * 1.3 + 1) + .35 * np.sin(X * 11.7 + seed), 0, 1); rs2 = .5 + .5 * np.sin(X * 6.3 + seed * 2) # (it has rusted from its joints)
    for rr, inn in ((r, 0), (r - .004, 1)): P = np.stack([np.stack([X, y + sag_ - rr * np.sin(q), z + side * rr * np.cos(q) * np.ones(n)], 1) for q in a], 1); strip(P, TRIM, np.broadcast_to(tint * (1 - .55 * rs[:, None, None] * A(.12, .62, .88)) * (.8 + .3 * rs2[:, None, None]), P.shape) * (.55 if inn else 1), (("to", A(0, 1, 0)) if inn else ("to", A(0, -1, 0))))
    strip(np.stack([np.stack([X, y + .002 + sag_ + .0065 * np.sin(q), z + side * (r + .003) + .0065 * np.cos(q) + 0 * X], 1) for q in np.linspace(-.7, math.pi + .7, 6)], 1), TRIM, tint, ("to", A(0, 1, side))) # its rolled bead
    for x, sg in ((x0, -1), (x1, 1)): V = np.concatenate([[[x, y, z]], np.stack([np.full(9, x), y - r * np.sin(a), z + side * r * np.cos(a)], 1)]); F = [(0, j, j + 1) for j in range(1, 9)]; q = np.cross(V[3] - V[0], V[5] - V[0])[0] * sg; STEEL.add(V, F if q > 0 else [f[::-1] for f in F], steeluv(TRIM[0] + 20 + V[:, 1] * 0 + np.arange(10), np.full(10, .6)), tint)
    g = np.random.default_rng(seed)
    for i in range(int((x1 - x0) * 2.4)): q = g.uniform(x0 + .15, x1 - .15); cushion(A(0, y + np.interp(q, X, sag_), z), A(1, 0, 0), A(0, 0, 1), q, 0, g.uniform(.06, .19), g.uniform(.036, .046), g.uniform(.015, .05), int(g.integers(1e6)), sit=-.014, what=[MOSS, LITTER, LITTER][i % 3], n=9)
    for x in np.arange(x0 + .22, x1 - .1, .78): ys = y; y = ys + np.interp(x, X, sag_); pp = [(ys + .055 + .02, z - side * (r + .05)), (y + .008, z - side * (r + .002))] + [(y - (r + .003) * math.sin(q), z - side * (r + .003) * math.cos(q)) for q in np.linspace(.2, math.pi - .1, 6)] + [(y + .012, z + side * (r + .008))]; P = np.array([[(x + w, *p) for p in pp] for w in (-.014, .014)]); strip(P.transpose(1, 0, 2), IRON, A(1, 1, 1), A(x, y, z)); y = ys

# ---- shakes -----------------------------------------------------------------
# (their faces lie on the steel's sheet: 9 across, 5 down, the last strip for old tin, moss, litter)
SILVER, BLACK, BROWN, ROT, PALE = range(0, 18), range(18, 27), range(27, 35), range(35, 41), range(41, 45)
patch = lambda r, a, b: steeluv(r[0] + 6 + np.asarray(a) * (r[2] - 12), (r[1] + 6 + np.asarray(b) * (r[3] - 12)) / 2048)
class Lite: # (the phone's: the same shakes in fewer faces, kept beside)
    b = Bucket()
SHAKE = Bucket()
wob = lambda x, sd: (np.sin(x * 1.7 + sd * 2.1) + .7 * np.sin(x * 3.9 + sd * 5.3) + .45 * np.sin(x * 8.3 + sd * 1.3)) / 1.6
def shakes(o, ax, down, x0, x1, S, expo, seed, clamp=lambda x, p: x, holes=(), first=.24, wander=.032, width=(.09, .30), mossy=.5, wet=lambda x, s: 0 * x, over=.05, stain=None, plain=False, tail=1.5):
    """Split shakes in courses on the slope through o (ax across, down the way of the water, S its length). holes: (x, s, rx, rs) where they are gone; clamp(x, p): x kept out of valleys and walls; wet(x, s): where water has run."""
    ax, down = unit(ax), unit(down); N = np.cross(ax, down); N = N if N[1] > 0 else -N; r = np.random.default_rng(seed); at = lambda X, s, h: o + ax * X[..., None] + down * s[..., None] + N * h[..., None]
    rows = [S + over + .012, S + over]; q = S + over - expo
    while q > first: rows.append(q); q -= expo * r.uniform(.93, 1.07)
    rows.append(first); clear = lambda x, s: all(((x - h[0]) / h[2]) ** 2 + ((s - h[1]) / h[3]) ** 2 > 1 for h in holes)
    def one(x, w, s1, L, h0, t, face, tint, rot=0.0, curl=0.0, cup=0.0, low=False, part=(0, 1)):
        k = r.normal(0, 1, 8); us = A(0, 0, .5, 1, 1); q = (us - .5) * w; f = A(0, .62, 1, 1); s = s1 - L * (1 - f); X = np.broadcast_to(x + q, (4, 5)) + ((s - s1) * -rot)[:, None] + A(-.012, 0, 0, 0)[:, None] * us; ed = A(k[0], k[0], k[1] * 1.2, k[2], k[2]) * .007 * (2.2 if face in ROT else 1); SS = np.broadcast_to(s[:, None], (4, 5)).copy(); SS[2:] += ed + q * rot; SS[3] -= .004; SS = np.maximum(SS, .012) # (none stands up over the ridge)
        top = np.stack([A(0, 0, 0, 0, 0) + .008, h0 * .72 + t * .62 + 0 * us, h0 + t + 0 * us]); top = top + cup * (np.abs(us - .5) * 2) ** 2 * A(.1, .6, 1)[:, None] + A(0, -.15, 1)[:, None] * curl + A(0, .4, 1)[:, None] * t * .22 * (k[3] * (us - .5) * 2 + k[4] * .5 * (us == .5)); bot = np.concatenate([top - A(.004, t * .62, t)[:, None], (top[2] - t)[None]]); H = np.concatenate([top, top[2:]]); H[:, 0], H[:, 4] = bot[:, 0], bot[:, 4]; H[3] = bot[3]
        P0 = at(X, SS, H); Xc = clamp(X, P0); 
        if (Xc[:, -1] - Xc[:, 0]).min() < .03: return
        P = at(Xc, SS, H); fx, fy = face % 9 * FW, face // 9 * FH; sp = min(1, max(.3, w / .21)) * (part[1] - part[0]); a0 = part[0] + r.uniform(0, max(0, 1 - sp)) * (part == (0, 1)); uu = A(.0, .02, .5, .98, 1.0); vis = min(1, L / .40); T = steeluv(fx + 3 + (a0 + uu * sp)[None, :] * (FW - 6) * np.ones((4, 1)), (fy + 3 + np.broadcast_to(A((1 - vis) * .92, (1 - vis) * .92 + vis * .92 * .62, .92, .995)[:, None], (4, 5)) * (FH - 6)) / 2048)
        if r.random() < .5: T = T[:, ::-1]
        C_ = np.broadcast_to(tint, P.shape).copy(); C_[1] *= .86; C_[2, :] *= 1.06; C_[3] *= .55; C_[:, 0] *= .6; C_[:, 4] *= .6
        grid(SHAKE, P, T, C_, ("to", N)); cols = [1, 3] if plain else [0, 1, 3, 4] if w < .275 else [0, 1, 2, 3, 4]; ro = [0, 2, 3]; grid(Lite.b, P[np.ix_(ro, cols)], T[np.ix_(ro, cols)], C_[np.ix_(ro, cols)], ("to", N))
    for ci, sb in enumerate(rows):
        x = x0 - r.uniform(0, .06); sd = seed * 3 + ci * .37; edge = ci < 2
        while x < x1 - .03:
            w = min(cl(r.gamma(5.5, .036) if not edge else r.uniform(.12, .26), *width), x1 + .03 - x); 
            if w < .05: break
            xc = x + w / 2; x += w + abs(r.normal(.004, .005)); s1 = sb + wander * wob(xc, sd) * (0.6 if edge else 1) * min(1, sb / .6) + r.normal(0, .010); gone = not clear(xc, s1 - .1); lone = r.random() < .018 and ci > 1; old = gone or lone
            z_ = r.random(); wt = float(np.asarray(wet(np.array(xc), np.array(s1)))); patchy = .5 + .5 * wob(xc * .55 + s1 * .8, seed + 7)
            if old: # what was under it: an older, thinner, darker layer, broken itself, the felt between
                for j in range(2):
                    if r.random() < .62: one(xc + r.normal(0, .03), w * r.uniform(.5, .8), s1 - r.uniform(.0, .10), expo * 1.1, .004, .008, int(r.choice([*BLACK, *ROT])), A(.42, .40, .38) * r.uniform(.6, 1.1), rot=r.normal(0, .06))
                if gone and r.random() < .16 or lone and r.random() < .3: one(xc, w, s1 + r.uniform(.10, .22), expo * 1.2, .035, .016, int(r.choice(BROWN)), A(.8, .76, .7), rot=r.normal(0, .35), curl=.02)
                continue
            if z_ < .022 and sb < S - .3: f, tint = int(r.choice(PALE)), A(1.05, 1.0, .9) # a new one
            elif r.random() < .75 * wt: f, tint = int(r.choice(BLACK)), A(.62, .64, .62) * r.uniform(.75, 1.15)
            elif r.random() < .11 + .5 * (ci < 4) * mossy: f, tint = int(r.choice(ROT)), A(.8, .82, .74) * r.uniform(.7, 1.1)
            elif patchy < .34 and r.random() < .7: f, tint = int(r.choice(BROWN)), A(1, .95, .88) * r.uniform(.7, 1.2)
            else: f, tint = int(r.choice(SILVER)), A(1, 1.0, 1.0) * cl(r.normal(1.02, .22), .55, 1.5)
            tint = tint * (stain(xc, s1) if stain else 1); t = cl(r.gamma(6, .0036), .010, .044); slip = r.uniform(.05, .15) if r.random() < .045 and ci > 1 else 0; rot = r.normal(0, .018) + (r.choice([-1, 1]) * r.uniform(.07, .20) if slip or r.random() < .03 else 0); curl = max(0, r.normal(0, .009)) + (r.uniform(.02, .05) if r.random() < .07 else 0); cup = r.normal(.002, .004) + (.012 if r.random() < .08 else 0); L = expo * tail * r.uniform(.95, 1.08)
            if w > .15 and r.random() < .13: # cracked through: two that have moved apart
                c = r.uniform(.32, .68); g = r.uniform(.006, .016); one(xc - w / 2 + w * c / 2, w * c - g / 2, s1 + slip, L, .022, t, f, tint, rot + r.normal(0, .02), curl, cup, part=(0, c)); one(xc + w / 2 - w * (1 - c) / 2, w * (1 - c) - g / 2, s1 + r.uniform(-.01, .05), L, .022, t, f, tint * r.uniform(.9, 1.05), rot - r.normal(0, .03), curl * .4, cup, part=(c, 1))
            else: one(xc, w, s1 + slip, L, .010 if ci == 0 else .022, t, f, tint, rot, curl, cup)
def cushion(o, ax, down, x, s, rx, rs, h, seed, tint=None, sit=.026, what=MOSS, n=17):
    """Moss as it grows on a joint: a low lumpy cushion with a soft torn rim (or, in the litter's skin, a drift of needles)."""
    if n > 7: # (the phone's in fewer faces, and only what shows)
        if max(rx, rs) > (.105 if what is MOSS else .10): cushion(o, ax, down, x, s, rx, rs, h, seed, tint, sit, what, 7)
    ax, down = unit(ax), unit(down); N = np.cross(ax, down); N = N if N[1] > 0 else -N; r = np.random.default_rng(seed); a = np.linspace(0, 2 * math.pi, n + 1); k = 1 + .22 * np.sin(a * 2 + seed) + .16 * np.sin(a * 3 + seed * 2.3) + .10 * np.sin(a * 5 + seed) + (.09 * np.sin(a * 8 + seed * 1.7) if n > 11 else 0); P, T, C_ = [], [], []; tint = A(1, 1, 1) * r.uniform(.8, 1.25) if tint is None else tint; c0 = r.uniform(.36, .64, 2); sc = min(1, max(rx, rs) / .22) * .32
    for f, z in ((1.0, -.024), (.93, .22), (.78, .66), (.46, .98), (0, .92)) if n > 9 else ((1.0, -.022), (.90, .45), (.55, .92), (0, 1.0)) if n > 7 else ((1.0, -.022), (.72, .75), (0, 1.0)): e = k * f * (1 + (r.normal(0, .05, n + 1) if f == 1 else 0)); e[-1] = e[0]; hh = z * h if z > 0 else z; j = r.normal(0, .13 * h, n + 1) * (0 < f < 1); j[-1] = j[0]; P.append(o + ax * (x + rx * e * np.cos(a))[:, None] + down * (s + rs * e * np.sin(a))[:, None] + N * (sit + hh + j)[:, None]); T.append(patch(what, c0[0] + sc * f * np.cos(a), c0[1] + sc * f * np.sin(a))); C_.append(np.broadcast_to(tint * (.55 if z < 0 else .8 + .25 * z), (n + 1, 3)))
    grid(SHAKE if n > 7 else Lite.b, np.array(P), np.array(T), np.array(C_), ("to", N))
def growth(o, ax, down, rows, seed, clamp=lambda x, p: x, big=1.0):
    """Cushions in a place: rows of (x0, x1, s, spread, how many, size)."""
    r = np.random.default_rng(seed); o = A(*o) if isinstance(o, tuple) else o
    for x0, x1, s, spread, n, size in rows:
        for i in range(n):
            x = r.uniform(x0, x1); q = s + r.normal(0, spread); p = o + unit(ax) * x + unit(down) * q
            if abs(float(clamp(np.full((4, 5), x), np.broadcast_to(p, (4, 5, 3)))[0, 0]) - x) > .01: continue
            z = size * big * r.lognormal(0, .45); cushion(o, ax, down, x, q, z * r.uniform(.9, 1.7), z * r.uniform(.5, .85), min(.09, z * r.uniform(.36, .55)), int(r.integers(1e6)), A(1, 1, 1) * r.uniform(.75, 1.3) * A(r.uniform(.85, 1.25), 1, .9))
def tin(o, ax, down, x, s, w, l, seed, rot=0.0, waves=9, amp=.009, lift=.05, tint=None, sit=.072):
    """A sheet of old corrugated tin nailed over a leak: rusted through at a corner, one edge up."""
    ax, down = unit(ax), unit(down); N = np.cross(ax, down); N = N if N[1] > 0 else -N; r = np.random.default_rng(seed); m, n = 9, waves * 4 + 1; a = np.linspace(-.5, .5, n); b = np.linspace(-.5, .5, m); B, A_ = np.meshgrid(b, a, indexing="ij"); X, Y = A_ * w + r.normal(0, .003, (m, n)) * (np.abs(A_) == .5), B * l + (np.abs(B) == .5) * (.006 * np.sin(A_ * 19 + seed) + r.normal(0, .003, (m, n))); X = np.where(A_ == .5, X - .05 * w * cl((B - .30) / .2, 0, 1) * r.uniform(.5, 1.5), X)
    H = sit + amp * np.sin((A_ + .5) * waves * 2 * math.pi) + .010 * np.sin(B * 5 + seed) * np.cos(A_ * 4) + lift * cl(B - .18, 0, 1) ** 2 * 9.8 * cl(A_ * 1.0 + .25, 0, 1); C, S_ = math.cos(rot), math.sin(rot); P = o + ax * (x + X * C - Y * S_)[..., None] + down * (s + X * S_ + Y * C)[..., None] + N * H[..., None]; t = tone(.05) if tint is None else tint; T = patch(TIN, A_ + .5, B + .5)
    for q, sg, k in ((P, 1, 1), (P - N * .0025, -1, .45)): grid(SHAKE, q, T, t * k, ("to", N * sg))
    grid(Lite.b, P[::2, ::2], T[::2, ::2], t, ("to", N))
    for u, v in [(u, v) for u in (.08, .36, .64, .92) for v in (.05, .5, .94)]:
        if r.random() < .84: i, j = int(round(v * (m - 1))), int(round(((round(u * waves) + .25) / waves) * (n - 1))) % n; screw(P[i, j] + N * .001, N, .009)
def twig(p, d, l, r0, seed, side=2):
    r = np.random.default_rng(seed); d = unit(A(*d)); q = [A(*p)]
    for i in range(3): d = unit(d + r.normal(0, .16, 3) * A(1, .25, 1)); q.append(q[-1] + d * l / 3)
    for a, b, k in zip(q, q[1:], (1, .8, .55)): pipe([a, b], r0 * k, IRON, sides=5, tint=A(1.6, 1.35, 1.1))
    for i in range(side): e = unit(d + r.normal(0, .7, 3) * A(1, .15, 1)); pipe([q[1 + i % 2], q[1 + i % 2] + e * l * .3], r0 * .5, IRON, sides=4, tint=A(1.5, 1.25, 1))
def ridge(a, b, d1, d2, seed, w=.20, n=4):
    """Two boards along the ridge, in lengths that no longer meet, one lapped over the other."""
    a, b = A(*a), A(*b); L = np.linalg.norm(b - a); ax = unit(b - a); r = np.random.default_rng(seed); up = A(0, 1, 0)
    for d, lap in ((d1, 0), (d2, 1)):
        d = unit(A(*d)); nn = unit(up - d * d[1]); cuts = [0, *(np.arange(1, n) / n + r.uniform(-.09, .09, n - 1)), 1]
        for i, (p, q) in enumerate(zip(cuts, cuts[1:])): g = .02 * r.uniform(.3, 1.6); ww = w * r.uniform(.88, 1.08); tw = r.normal(0, .012, 2); s0 = a + ax * (p * L + g); l = ax * ((q - p) * L - g * 1.5) + d * tw[0] + nn * abs(tw[1]) * .7; board(s0 + d * (ww * .5 - (.012 if lap else -.012)) + nn * ((.062 if n > 2 else .046) + .012 * lap + r.uniform(0, .008)), l, d * ww, nn * .026, SIDING[int(r.integers(11))], A(1.25, 1.22, 1.2) * r.uniform(.7, 1.15), rows=max(4, int((q - p) * L / .45)), warp=.009, rag=.012, t=(lambda k, m: (k, k + m))(*(lambda m: (r.uniform(0, 1 - m), m))(min(1, (q - p) * L / 1.86))), round_=.006)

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
PV = lambda z: (GP - np.where(z > -1.63, lean(z), main(z))) / GT # (where the porch's gable meets the slopes behind it: |x|)
def sag(P):
    """How the frame has moved in ninety years: up at the gables, down between them, every eave a wave. Nothing under the eaves moves, and nothing comes down onto the ceiling."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; e = np.abs(x) / 4.95; ss = lambda t: (lambda t: t * t * (3 - 2 * t))(cl(t, 0, 1)); k = ss(1 - np.abs(z - CZ) / 3.7); mid = .30 + .70 * ss((np.abs(x) - 1.0) / .9)
    r = -.052 + .235 * e ** 2.1 + .014 * np.sin(x * 2.1 + .8) * (1 - e); v = .045 * e ** 3 - .006 + mid * (.024 * np.sin(x * 2.2 + 1.0) + .012 * np.sin(x * 5.3 + z)); f = ss((z + 1.65) / 1.3)
    q = cl((np.abs(x) - 1.25) / 3.0, 0, 1); p = -np.where(x > 0, .058, .072) * np.sin(q * math.pi) ** 1.2 - .05 * ss((np.abs(x) - 4.25) / .5) + .010 * np.sin(x * 7) * mid
    return (r * k + v * (1 - k)) * (1 - f) + p * f, ss((y - 2.0) / .33)
def settle(mark):
    """Everything put down since mark goes with the frame."""
    for b, n in zip((WOOD, STEEL, STONE, GLOW, SHAKE, Lite.b), mark):
        for i in range(n, len(b.V)): d, h = sag(b.V[i]); b.V[i] = b.V[i].copy(); b.V[i][:, 1] += d * h
mark = lambda: [len(b.V) for b in (WOOD, STEEL, STONE, GLOW, SHAKE, Lite.b)]
def off_main(x, p):
    """The front slope's shakes keep out of the dormer and the porch gable's valley."""
    z, a = p[..., 2], np.abs(x); lo = np.where(z < -4.216, cl((z + 4.984) / .96 + .05, 0, 9), np.where(z < -3.19, .665, 0)); lo = np.where(z < -4.98, 0, lo); lo = np.where(PV(z) + .06 > .06, np.maximum(lo, PV(z) + .06), lo); return np.sign(x.mean() or 1) * np.maximum(a, lo) if (a < lo).any() else x
def off_stack(x, p): z, a = p[..., 2], np.abs(x); lo = np.where((z > -9.27) & (z < -8.53), .61, 0); return np.sign(x.mean() or 1) * np.maximum(a, lo) if (a < lo).any() else x
def off_lean(x, p): lo = PV(p[..., 2]) + .06; return np.sign(x.mean() or 1) * np.maximum(np.abs(x), lo)

def roof():
    s_of = lambda z: abs(z - CZ) / COS
    # front slope: open where the porch's gable runs up into it
    def ft(x): return LEN if abs(x) > .943 else abs(CZ - (CZ + (HH + .13 - GP + GT * abs(x)) / TAN)) / COS + .02
    O, AX, F_, B_ = A(0, HH + .13, CZ), A(1, 0, 0), A(0, -TAN, 1), A(0, -TAN, -1); run = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
    wetf = lambda x, s: cl(run(np.abs(x), .86, .16) * (s > 2.2) + .9 * run(x, -2.2, .13) * (s > 1.2) + .8 * run(x, 3.75, .15) * (s > 2.0) + .6 * run(x, 1.75, .10) * (s > .8), 0, 1)
    shakes(O, AX, F_, -W2 - .035, W2 + .035, LEN, .245, 1, off_main, holes=[(2.05, 1.95, .34, .30), (2.42, 2.35, .22, .2), (-2.95, 3.55, .40, .26), (-1.7, 1.1, .24, .22), (4.15, 4.1, .24, .25)], wet=wetf)
    shakes(O, AX, B_, -W2 - .035, W2 + .035, LEN, .29, 2, off_stack, holes=[(-2.6, 2.4, .5, .3), (2.9, 3.6, .35, .3)], width=(.12, .36), mossy=.8, wet=lambda x, s: cl(run(np.abs(x), .72, .16) * (s > 3.6), 0, 1), stain=lambda x, s: 1 + (.55 * math.exp(-(x / .42) ** 2) if s > 4.2 else -.35 * math.exp(-(x / .8) ** 2) if s < 3.3 else 0), plain=True)
    ridge((-W2 - .03, HH + .13, CZ), (W2 + .03, HH + .13, CZ), (0, -TAN, 1), (0, -TAN, -1), 3)
    growth(O, AX, F_, [(-4.9, -1.0, 5.25, .10, 42, .085), (1.0, 4.9, 5.25, .09, 30, .08), (-4.8, -2.4, 4.3, .5, 30, .085), (-1.5, -.75, 3.0, .7, 16, .08), (.7, 1.2, 3.4, .6, 12, .07), (-4.7, -3.2, 1.6, .7, 16, .08), (2.8, 4.8, 3.2, .7, 16, .075), (-4.8, 4.8, .42, .10, 16, .06), (-1.9, -1.2, 1.5, .35, 9, .07)], 5, off_main, 1.25)
    growth(O, AX, B_, [(-4.9, 4.9, 5.2, .12, 50, .10), (-4.8, 4.8, 3.6, .8, 46, .10), (-.6, .6, 3.4, .12, 8, .10)], 6, off_stack)
    tin(O, AX, F_, 3.05, 3.75, 1.15, 1.45, 8, rot=.055); tin(O, AX, F_, 3.72, 3.05, .74, .95, 12, rot=-.05, lift=.02, sit=.082); tin(O, AX, F_, -3.6, 2.45, 1.0, 1.2, 9, rot=-.07, lift=.04); tin(O, AX, B_, 3.0, 2.1, .9, 1.3, 10, rot=.04)
    for i, x in enumerate((-3.9, -3.75, -.9, .35, 2.7, 2.78, 4.3)): d, n_ = ((F_, 1), (B_, -1))[i % 3 == 1]; cushion(O, AX, d, x, .09 + .02 * (i % 3), .012 + .004 * (i % 2), .022 + .008 * (i % 4), .003, 700 + i, A(1.6, 1.6, 1.6), sit=.092, what=(850, 1380, 140, 240), n=9) # (where the birds sit)
    # what has blown up here: needles in the joints and behind the chimney, twigs, a branch
    g = np.random.default_rng(77); NF, NB = unit(A(0, 1, TAN)), unit(A(0, 1, -TAN))
    for i in range(34): x, s = g.uniform(-4.7, 4.7), g.uniform(.5, 5.2); cushion(O, AX, F_, x, s, g.uniform(.05, .16), g.uniform(.025, .05), .012, 900 + i, A(1, 1, 1) * g.uniform(.7, 1.2), sit=.034, what=LITTER, n=9) if abs(x) > 1.75 else None
    for i in range(9): cushion(O, AX, B_, g.uniform(-.55, .55), 3.42 + g.normal(0, .05), g.uniform(.12, .22), g.uniform(.05, .09), .03, 950 + i, sit=.04, what=LITTER)
    for i in range(16):
        x, s = g.uniform(-4.6, 4.6), g.uniform(.6, 5.0)
        if abs(x) > 1.7: twig(O + unit(F_) * s + AX * x + NF * .062, AX * g.normal(0, 1) + unit(F_) * g.normal(0, .6), g.uniform(.10, .32), .0045, 300 + i, side=1)
    twig(O + unit(F_) * 2.75 + AX * 1.55 + NF * .085, AX * 1.0 + unit(F_) * .34, 1.25, .017, 401, side=5); twig(O + unit(B_) * 3.25 + AX * -.8 + NB * .09, AX, 1.3, .014, 402, side=4)
    for s in (1, -1): # what it lies on (nothing seen of it but at the edges): keeps moon and rain out
        q = lambda z, d: main(z) - d; n = 13; z = np.linspace(CZ, CZ + s * (RUN - .02), n); X = np.linspace(-W2 + .02, W2 - .02, 25)
        P = np.array([[(x, main(zz) - .034, zz) for x in X] for zz in z]); 
        if s > 0: P = P[:12]
        grid(WOOD, P, timberuv(BOARD[0], np.broadcast_to(.5 + .4 * np.sin(X * 3), P.shape[:2]), np.broadcast_to(np.linspace(0, .5, len(P))[:, None], P.shape[:2])), A(.2, .19, .18), ("to", A(0, -1, 0)))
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
            board(A(sx * 4.425, main(CZ), CZ) + D * .02 - N * .21, D * (LEN - .25), N * .34, A(sx * .024, 0, 0), SIDING[6 + s], tone(.08, .8) * brown, rows=9) # (closes the gable's logs against a roof that has risen there)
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
        shakes(o, A(0, 0, 1), A(s, -DT, 0), -4.98, -2.97, L, .20, 40 + s, clamp=lambda z, p: np.maximum(z, np.abs(p[..., 0]) * .96 - 4.95), first=.20, wander=.012, width=(.08, .22), over=.03); growth(o, A(0, 0, 1), A(s, -DT, 0), [(-4.1, -3.1, L - .06, .05, 6, .055), (-3.9, -3.1, .5, .2, 3, .05)], 41 + s); D = unit(A(s, -DT, 0)); N = unit(A(s * DT, 1, 0))
        for i in range(5): b = L / 5; board(A(0, DP, -4.7 + (.35 * i)) + D * b * (i + .5) - N * .034, A(0, 0, 1.66 - .35 * i), D * (b - .005), N * .024, BOARD[(i * 2 + s) % 6], tone(.12) * brown, rows=2, t=(.1, .55), thin=True)
        board(A(0, DP, -3.005) + D * .0 - N * .075, D * (L + .01), N * .12, A(0, 0, .026), SIDING[4 + s], tone(.08, 1.1), rows=3, t=(0, .5))
        # cheeks: lapped boards let into the slope; where they meet the steel, lead
        for j in range(9):
            y = 4.24 + j * .108; zb = CZ + (HH + .13 - y) / TAN - .12
            if zb < zf - .06: board(A(s * (hw - .004), y + .052, zf - .02), A(0, 0, zb - zf + .02), A(0, .122, 0) + A(s * -.014, 0, 0), A(s * .022, .003, 0), SIDING[(j * 3 + s) % 11], tone(.12), rows=3, t=(lambda a: (a, a + .5))(U(0, .4)), thin=True)
        z = np.linspace(-4.31, zf + .05, 6); strip(np.array([[(s * (hw + .15), main(q) + .012, q), (s * (hw + .03), main(q) + .020, q), (s * (hw + .015), main(q) + .034, q), (s * (hw + .014), main(q) + .11, q)] for q in z]), LEAD, tone(.06, .9), ("to", A(s, 1, 0)))
        board(A(s * (hw - .045), 4.19, zf + .005), A(0, 1.02, 0), A(.11, 0, 0), A(0, 0, .10), SIDING[6 + s], tone(.08), rows=4, t=(0, .55))
    for s in (-1, 1): z = np.linspace(-4.97, -3.03, 9); xb = cl(np.array([(q + 4.984) / .96 if q < -4.216 else .79 for q in z]), .01, .79); grid(WOOD, np.array([[(0, DP - .015, q), (s * x, dorm(x) - .015, q)] for q, x in zip(z, xb)]), timberuv(BOARD[0], np.array([[.1, .9]] * 9), np.array([[.1, .1]] * 9)), brown * .6, ("to", A(0, -1, 0))); xs = np.linspace(0, .80, 6); strip(np.array([[(s * max(0, x - .06), dorm(max(0, x - .06)) + .007, back(x)), (s * x, dorm(x) + .010, back(x) - .01), (s * (x + .02), main(back(x) - .10) + .010, back(x) - .11)] for x in xs]), LEAD, tone(.05, .95), ("to", A(0, 1, 0)))
    ridge((0, DP, -4.98), (0, DP, -2.96), (1, -DT, 0), (-1, -DT, 0), 44, w=.13, n=2); X = np.linspace(-hw - .13, hw + .13, 5); strip(np.array([[(x, main(-3.0) + .058 + .006 * math.sin(x * 9), -3.0), (x, main(-3.12) + .056, -3.12), (x, main(-3.19) + .06, -3.192), (x, main(-3.19) + .16, -3.195)] for x in X]), LEAD, tone(.05, .9), ("to", A(0, 1, 1)))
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
    k0, X_, F_ = mark(), A(1, 0, 0), A(0, -LT, 1); shakes(o, X_, F_, -4.69, 4.69, S, .215, 60, off_lean, holes=[(3.35, .95, .20, .17), (-2.2, .60, .24, .15)], wet=lambda x, s: cl(np.exp(-((np.abs(x) - 1.75) / .25) ** 2) + .8 * np.exp(-((x + 3.6) / .2) ** 2), 0, 1), first=.22, wander=.026, over=.035, tail=1.4)
    growth(o, X_, F_, [(-4.6, -1.7, S - .03, .05, 34, .065), (1.7, 4.6, S - .03, .05, 26, .06), (-4.6, -1.3, .16, .06, 26, .075), (1.3, 4.6, .16, .06, 22, .07), (-4.6, -2.6, .85, .22, 12, .06), (2.4, 4.6, .8, .25, 8, .05)], 61, off_lean, 1.2); tin(o, X_, F_, -3.05, .88, .92, .95, 62, rot=.06, lift=.035, sit=.066)
    g = np.random.default_rng(63); N = unit(A(0, 1, LT))
    for i in range(18): x, s = g.choice([-1, 1]) * g.uniform(1.9, 4.5), g.uniform(.12, 1.4); cushion(o, X_, F_, x, s, g.uniform(.05, .17), g.uniform(.025, .05), .012, 970 + i, A(1, 1, 1) * g.uniform(.7, 1.2), sit=.034, what=LITTER, n=9)
    for i in range(7): twig(o + unit(F_) * g.uniform(.2, 1.3) + X_ * g.choice([-1, 1]) * g.uniform(2, 4.4) + N * .06, X_ * g.normal() + unit(F_) * g.normal(0, .5), g.uniform(.1, .28), .004, 330 + i, side=1)
    leak = lambda P: 1 - cl(.62 * np.exp(-((P[..., 0:1] + 3.05) / .30) ** 2 - ((P[..., 2:3] + .9) / .75) ** 2) + .55 * np.exp(-((P[..., 0:1] - 3.35) / .22) ** 2 - ((P[..., 2:3] + .5) / .6) ** 2) + .3 * np.exp(-((P[..., 0:1] + 2.2) / .2) ** 2), 0, .7) * A(.8, .92, 1.0)
    N = unit(A(0, 1, LT)); D = unit(A(0, -LT, 1))
    walked = lambda P: 1 - .0 * P[..., :1]
    for i in range(51):
        x = -4.6 + i * .184; z1 = -.66 if abs(x) < 1.40 else -.165 + U(-.006, .006); board(A(x, lean(-2.24) - .036 / LC, -2.24), A(0, -LT, 1) * (z1 + 2.24), A(.180, 0, 0), N * .022, BOARD[int(R.integers(6))], tone(.17, 1.05) * brown, rows=4, t=(lambda a: (a, a + .58))(U(0, .4)), thin=True, grade=leak)
    grid(WOOD, np.array([[(x, lean(z) - .026, z) for z in (-2.24, -1.9, -1.55, -1.1, -.67)] for x in np.linspace(-4.66, 4.66, 25)]), timberuv(BOARD[1], np.broadcast_to(np.linspace(.1, .9, 5), (25, 5)), np.broadcast_to(np.linspace(0, 1, 25)[:, None], (25, 5))), A(.22, .21, .2), ("to", A(0, -1, 0)))
    for sx in (-1, 1):
        for x in (1.62, 2.28, 2.95, 3.6, 4.18): log((sx * (x + U(-.02, .02)), lean(-2.22) - .098, -2.22), (sx * (x + U(-.02, .02)), lean(-.24) - .098, -.24 + U(-.02, .02)), .047, .043, sides=12, step=.2, wob=.008, face=(0, 1), tint=tone(.12) * brown)
        log((sx * 1.22, 2.355, zp), (sx * 4.52, 2.345, zp), .118, .108, sides=18, step=.12, wob=.012, face=(0, 1))
        board(A(sx * 4.66, lean(-2.2) - .085, -2.2), A(0, -LT, 1) * 2.055, N * .13, A(.028, 0, 0), BOARD[2 + sx], tone(.1, 1.05), rows=5, t=(.1, .7))
        board(A(sx * 1.64, lean(-.15) - .075, -.158), A(sx * 3.02, 0, 0), A(0, .10, 0), A(0, 0, .024), BOARD[4], tone(.1), rows=6)
        # its gutter and the pipe: into the barrel on one side, into the ground on the other
        y = lean(-.15) - .075; gutter(*sorted((sx * 1.72, sx * 4.66)), y, -.078, 1, 60 + sx)
    settle(k0)
    pipe([(4.60, y - .05 - .05, -.078), (4.60, y - .16, -.078), (4.60, y - .30, -.60), (4.60, y - .42, -1.72), (4.60, 1.32, -1.72), (4.16, 1.10, -1.72), (4.10, .96, -1.72)], .036); pipe([(4.60, 2.12, -.60), (4.33, 2.10, -.54)], .007, IRON, sides=5)
    for h in ((4.60, y - .30, -.60), (4.60, 1.6, -1.72)): pipe([A(*h) - A(0, .018, 0), A(*h) + A(0, .018, 0)], .0425, IRON, tint=A(1.2, 1.2, 1.2))
    pipe([(4.60, 1.6, -1.72), (4.42, 1.6, -2.22)], .007, IRON, sides=5)
    pipe([(-4.60, y - .05 - .05, -.078), (-4.60, y - .16, -.078), (-4.46, y - .42, -.50), (-4.46, .22, -.50), (-4.50, .10, -.40), (-4.54, .05, -.22)], .036)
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
    L = 1.60 / GC; k0 = mark(); zin = lambda X: np.where(X < .918, -5.8 + (HH + .13 - GP + GT * X) / TAN, -.15 - (GP - 2.525 - GT * X) / LT)
    for s in (-1, 1):
        D = unit(A(s, -GT, 0)); N = unit(A(s * GT, 1, 0))
        o = A(0, GP, 0); shakes(o, A(0, 0, 1), A(s, -GT, 0), -2.44, .035, L, .20, 80 + s, clamp=lambda z, p: np.maximum(z, zin(np.abs(p[..., 0]) + .06)), first=.20, wander=.022, width=(.08, .25), over=.03, holes=[(-.55, 1.15, .14, .12)] if s > 0 else [(-1.2, .75, .12, .12)]); growth(o, A(0, 0, 1), A(s, -GT, 0), [(-.95, -.02, L - .05, .05, 13, .06), (-.8, -.02, 1.1, .25, 7, .055), (-1.6, -.05, .55, .2, 7, .05)], 82 + s, clamp=lambda z, p: np.maximum(z, zin(np.abs(p[..., 0]) + .08)))
        for i in range(5): cushion(o, A(0, 0, 1), A(s, -GT, 0), U(-.9, -.05), U(.4, 1.7), U(.05, .12), U(.025, .045), .012, 990 + i * 2 + s, sit=.034, what=LITTER, n=9)
        nb = 11
        for i in range(nb): b = (L - .02) / nb; board(A(0, GP, -.74) + D * b * (i + .5) - N * .036, A(0, 0, .735), D * (b - .005), N * .024, BOARD[(i * 5 + s) % 6], tone(.15, 1.05) * brown, rows=2, t=(lambda a: (a, a + .21))(U(0, .75)), thin=True)
        board(A(0, GP, .014) - N * .10, D * (L + .02), N * .165, A(0, 0, .03), SIDING[5 + s], tone(.06, 1.02) * A(.92, .94, .97), rows=6, warp=.006)
        zz = np.array([-2.42, -2.1, -1.8, -1.63, -1.3, -.95, -.6, -.3, -.15]); xx = np.array([(GP - (lean(z) if z > -1.63 else main(z))) / GT for z in zz]); xx = np.maximum(xx, .0); low = lambda x, z: max(lean(z), main(z) if z <= -1.60 else -9)
        strip(np.array([[(s * max(0, x - .10), gab(x - .10) + .014, z), (s * x, gab(x) + .016, z), (s * (x + .10), low(x + .1, z) + .016, z)] for x, z in zip(xx, zz)]), LEAD, tone(.05, .95), ("to", A(0, 1, 0)))
    for s in (-1, 1): z = np.array([-2.43, -2.1, -1.8, -1.63, -1.3, -1.0, -.66, -.5, -.3, -.155, -.02]); vx = [min(1.585, max(.01, (GP - (main(q) if q <= -1.63 else lean(q)) - .03) / GT)) if q < -.15 else 1.585 for q in z]; grid(WOOD, np.array([[(0, GP - .018, q), (s * x, gab(x) - .018, q)] for q, x in zip(z, vx)]), timberuv(BOARD[0], np.array([[.1, .9]] * 11), np.array([[.1, .1]] * 11)), brown * .6, ("to", A(0, -1, 0)))
    ridge((0, GP, -2.44), (0, GP, .045), (1, -GT, 0), (-1, -GT, 0), 90, w=.14, n=2); settle(k0)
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
    k0 = mark(); br = np.random.default_rng(9).normal(0, .009, (2, 9))
    for z, d in ((-9.25, -1), (-8.55, 1)): X = np.linspace(-.72, .72, 9); strip(np.array([[(x, main(z + d * .24) + .064 + br[0, i], z + d * (.24 + br[1, i])), (x, main(z + d * .05) + .070, z + d * .05), (x, main(z + d * .045) + .10, z + d * .045), (x, main(z) + .20, z + d * .04)] for i, x in enumerate(X)]), LEAD, tone(.05, .85), ("to", A(0, 1, d)))
    for s in (-1, 1):
        for i in range(6): z = -9.29 + i * .135; y = main(z); board_ = [[(s * (.55 + .17), main(q) + .056, q), (s * .612, main(q) + .060, q), (s * .604, main(q) + .075, q), (s * .598, main(z + .135) + .10, q)] for q in np.linspace(z, z + .15, 3)]; strip(np.array(board_), LEAD, tone(.1, .9), ("to", A(s, 1, 0)))
    for i in range(26): t = U(0, 1); w_ = i % 4; x, z = [(U(-.62, .62), -8.50), (.63, -9.25 + .7 * t), (-.63, -9.25 + .7 * t), (U(-.62, .62), -9.30)][w_]; cushion(A(0, main(z), z), A(1, 0, 0), A(0, -TAN, -1), x, 0, U(.03, .10), U(.025, .06), .012, 800 + i, A(.16, .15, .15), sit=.075, what=MOSS, n=8) # (tar, smeared on it by hand)
    settle(k0)
    # the stack down the back wall, wider, to the ground
    masonry(-.80, .80, -9.86, -9.30, -.1, 2.92, .30, 8, damp, hide=lambda p: p[2] > -9.36)
    lump((0, 2.95, -9.62), (.82, .07, .28), 113, n=8, power=7, rough=.02, q=2)

def finish(b, name, occ):
    """A bucket as an object, its tones darkened where it lies shut in."""
    V = np.concatenate(b.V); F = np.concatenate(b.F); T = np.concatenate(b.T); C = np.concatenate(b.C); B = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1); m = bpy.data.meshes.new(name); m.from_pydata(B.tolist(), [], F.tolist()); m.update(); o = bpy.data.objects.new(name, m); K.C.scene.collection.objects.link(o)
    li = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", li); uv = m.uv_layers.new(name="uv"); uv.data.foreach_set("uv", T[li].astype(np.float32).ravel()); a = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    # one skin where nets meet (their places on the sheet are kept at the faces' corners)
    bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bm.to_mesh(m); bm.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians({"stone": 62}.get(name, 34 if "steel" in name else 48))); m.update()
    if occ:
        n = len(m.vertices); P = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", P); P = P.reshape(-1, 3); N = np.empty(n * 3, np.float32); m.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); rr = np.random.default_rng(1); D = unit(rr.normal(0, 1, (18, 3))); s = np.zeros(n); cast = occ.ray_cast; far = .75
        for i in range(n):
            nn = N[i]; p = Vector(P[i] + nn * .006); h = 0
            for d in D: v = d if d @ nn > 0 else -d; q = cast(p, Vector(v), far); h += (1 - q[3] / far) * (v @ nn) if q[3] is not None else 0
            s[i] = h / 9.0
        a = m.color_attributes["Col"]; c = np.empty(n * 4, np.float32); a.data.foreach_get("color", c); c = c.reshape(-1, 4); k = {"stone": .5}.get(name, .62); c[:, :3] *= (1 - k * cl(s, 0, 1) ** .8)[:, None]; a.data.foreach_set("color", c.ravel())
    m.materials.append(bpy.data.materials.new({"glow": "roof-glow"}.get(name, "roof-" + name.replace("-lite", "")))); print(name, len(F), "triangles", len(m.vertices), "points", flush=True); return o

if __name__ == "__main__":
    import time; t = time.time(); K.start(6); k0 = mark(); roof(); dormer(); settle(k0); porch(); chimney(); print("built", round(time.time() - t), "s", flush=True)
    # what shuts the light in: all of it, and the walls it stands on
    V, F, n = [], [], 0
    def both(a, b): c = Bucket(); c.V, c.T, c.C, c.F = a.V + b.V, a.T + b.T, a.C + b.C, a.F + [f + a.n for f in b.F]; c.n, c.t = a.n + b.n, a.t + b.t; return c
    for b in (WOOD, STEEL, STONE, SHAKE): V.append(np.concatenate(b.V)); F.append(np.concatenate(b.F) + n); n += len(V[-1])
    V.append(A((-4.4, 0, -2.2), (4.4, 0, -2.2), (4.4, 3.3, -2.2), (-4.4, 3.3, -2.2), (-4.4, 0, -9.4), (4.4, 0, -9.4), (4.4, 3.3, -9.4), (-4.4, 3.3, -9.4), (-4.4, 6.3, -5.8), (4.4, 6.3, -5.8), (-20, -.02, -20), (20, -.02, -20), (20, -.02, 20), (-20, -.02, 20))); q = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7), (0, 3, 7), (0, 7, 4), (1, 2, 6), (1, 6, 5), (3, 8, 7), (2, 9, 6), (10, 11, 12), (10, 12, 13)]; F.append(np.array(q) + n); V = np.concatenate(V); F = np.concatenate(F); occ = BVHTree.FromPolygons(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), F.tolist())
    O = [finish(b, k, occ if k != "glow" else None) for b, k in ((WOOD, "timber"), (both(STEEL, SHAKE), "steel"), (both(STEEL, Lite.b), "steel-lite"), (STONE, "stone"), (GLOW, "glow"))]; print("shade", round(time.time() - t), "s", flush=True)
    # (tones are kept in bytes, 160 for one)
    for o in O: a = o.data.color_attributes["Col"]; c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get("color", c); c = c.reshape(-1, 4); c[:, :3] = cl(c[:, :3] * (.6275 if o.name != "glow" else 1), 0, 1); a.data.foreach_set("color", c.ravel()); o.data.color_attributes.active_color = a
    by = {o.name: o for o in O}; full, lite = by["steel"], by.pop("steel-lite"); name = lambda o, n: (setattr(o, "name", n), setattr(o.data, "name", n)); name(full, "steel-full"); name(lite, "steel")
    K.savetoned("roof", [lite, by["timber"], by["stone"], by["glow"]], "roofpack.mjs"); f = K.WORLD + "/models/roof1.glb"; os.replace(f, f + "~"); name(lite, "steel-lite"); name(full, "steel") # (the phone's: from the lighter shakes)
    K.savetoned("roof", [full, by["timber"], by["stone"], by["glow"]], "roofpack.mjs"); os.replace(f + "~", f)
    if "keep" in sys.argv: lite.hide_render = True; bpy.ops.wm.save_as_mainfile(filepath=K.OUT + "/roof.blend")
