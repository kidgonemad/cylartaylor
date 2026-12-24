# What the snow makes of the place, built over what stands there: caps with
# rounded, overhanging edges along the eaves, ridges, rails, posts and arms,
# broken where it slid off; drifts against walls and posts; heaps on stones and
# logs; icicles under the gutters. Every corner also carries the way back to
# what it lies on, so that the page (winter.js) can let it grow and melt.
#   node bots/shot.cjs with a dump of the scene (all its triangles, and names.json: what each lot is) -> DUMP
#   python winter.py            (Python 3.13 with bpy, numpy; pack.mjs needs /tmp/blend-node, see kit.py)
# In the page's own coordinates: x along, y up, z towards the lake.
import sys; sys.dont_write_bytecode = True
import os, re, json, struct, subprocess, math
import numpy as np, bpy
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); WORLD = os.path.join(HERE, "../.."); DUMP = os.environ.get("DUMP", "/tmp/w"); OUT = os.environ.get("BLEND_OUT", "/tmp/blend-out"); os.makedirs(OUT, exist_ok=True)
A = lambda *v: np.array(v, float)
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ---- what stands there -------------------------------------------------------
NOT = re.compile(r"near firs|flora (?!rock|stump|log|trunk|rootball)|dryleaf|stalk|yarrow|thatch|rosette|clover|twig|cone|pebble|charcoal|^bark|split|fir wood|smoke|flame|embers|firef|candle|burning|glass|wire|made|house|bowl|curtain|snow|roof felt|insect|midges|laptop|winter")
def load():
    raw = np.fromfile(f"{DUMP}/scene.bin", np.float32).reshape(-1, 3, 3); T, tag, L, i = [], [], [], 0
    for n, c in json.load(open(f"{DUMP}/names.json")):
        c = int(c)
        if not NOT.search(n): T.append(raw[i:i + c]); tag.append(np.full(c, len(L))); L.append(n)
        i += c
    return np.concatenate(T), np.concatenate(tag), L
TRI, TAG, LOTS = load()
def tree(only=None, box=None):
    m = np.ones(len(TRI), bool)
    if only: m &= np.isin(TAG, [k for k, n in enumerate(LOTS) if re.search(only, n)])
    if box is not None: m &= (TRI.max(1) >= box[0]).all(1) & (TRI.min(1) <= box[1]).all(1)
    V = TRI[m].reshape(-1, 3); return BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist())
ALL = tree(); ROOF = tree("^roof (steel|timber)")
def down(x, z, y=9.0, far=20.0, bv=ALL, miss=np.nan):
    h = bv.ray_cast((x, y, z), (0, -1, 0), far)[0]; return h.y if h else miss
def up(x, z, y, far=3.0, bv=ALL, miss=np.nan):
    h = bv.ray_cast((x, y, z), (0, 1, 0), far)[0]; return h.y if h else miss

# ---- noise -------------------------------------------------------------------
def _h(i, seed): n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 1274126177 + seed * 974711) & 0x7fffffff; n = ((n ^ (n >> 13)) * 1103515245) & 0x7fffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.0
def noise(p, size, seed=0):
    """Even noise 0..1 at points (…,3)."""
    q = np.asarray(p, float) / size; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); v = 0
    for c in range(8): o = A(c & 1, c >> 1 & 1, c >> 2 & 1).astype(np.int64); v = v + np.prod(np.where(o, f, 1 - f), -1) * _h(i + o, seed)
    return v
def wave(s, size, seed): s = np.asarray(s, float); return noise(np.stack([s, 0 * s + seed * 3.7, 0 * s], -1), size, seed)

# ---- the heap ----------------------------------------------------------------
class Heap:
    """Faces with, at each corner, the place it grows from (root) and how thick it is there."""
    def __init__(s): s.P, s.R, s.K, s.F, s.n = [], [], [], [], 0
    def grid(s, P, R, K, keep=None, close=False):
        """A net of points (a, b, 3). keep (a-1, b-1): which of its meshes there are."""
        a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b); c = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); c = c[keep] if keep is not None else c.reshape(-1, 4)
        f = np.concatenate([c[:, [0, 1, 2]], c[:, [0, 2, 3]]]); s.add(P.reshape(-1, 3), R.reshape(-1, 3), np.broadcast_to(K, (a, b)).reshape(-1), f)
    def add(s, P, R, K, F):
        q = P[F]; w = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); ok = np.isfinite(w).all(1); w = w[ok]; u = w[:, 1].sum() / max(np.abs(w).sum(), 1e-12); m = np.nanmean(P[np.unique(F)], 0); v = np.einsum("ij,ij->i", q[ok][:, 0] - m, np.cross(q[ok][:, 1] - m, q[ok][:, 2] - m)).sum()
        if (v < 0 if s is ICE or abs(u) <= .02 else u < 0): F = F[:, ::-1] # (outwards, however it was laid)
        used = np.unique(F); m = np.full(len(P), -1); m[used] = np.arange(len(used)); s.P.append(P[used]); s.R.append(R[used]); s.K.append(np.broadcast_to(K, len(P))[used]); s.F.append(m[F] + s.n); s.n += len(used)
    def done(s):
        P, R, K, F = np.concatenate(s.P), np.concatenate(s.R), np.concatenate(s.K), np.concatenate(s.F); ok = np.isfinite(P).all(1) & np.isfinite(R).all(1); F = F[ok[F].all(1)]; q = P[F]; w = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); F = F[np.linalg.norm(w, axis=1) > 1e-9]; i, F = np.unique(F, return_inverse=True); return P[i], R[i], K[i], F.reshape(-1, 3)
FINE = os.environ.get("TIER", "1") == ""; SNOW, ICE = Heap(), Heap(); Q = 1.0 if FINE else 1.75
R_ = lambda seed: np.random.default_rng(seed)

def cap(path, out, wo, wi, T, seed, base=None, lip=None, gaps=(), step=.028, tail=None, bothsides=False, curl=55, ragged=1.0, ends=.09, y0=9.0, droop=.35, bv=ALL, crown=0.0, smooth=2, grip=.62, no=None):
    """Snow along an edge. path: [(x, z)] along it; out: the side it hangs over (unit x, z); wo, wi: how far it reaches out of the edge and back from it (numbers, or f(s)); T: how thick (number or f(s)).
    lip(x, z along the edge): the height the overhanging part rests at, beyond the edge. gaps: (from, to) along it, where it has slid off. bothsides: hangs over at the back too (a rail)."""
    path = np.array(path, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; L = d[-1]; n = max(4, int(L / (step * Q)) + 1); S = np.linspace(0, L, n); X = np.stack([np.interp(S, d, path[:, k]) for k in (0, 1)], 1); out = A(*out); out = out / np.linalg.norm(out); f = lambda v: v(S) if callable(v) else np.full(n, float(v))
    big, mid = wave(S, .55, seed), wave(S, .13, seed + 1); wo, wi, T = f(wo) * (.72 + .55 * mid), f(wi) * (.55 + .9 * big), f(T) * (.62 + .5 * big + .28 * mid)
    no = no or (5 if not FINE else 9); ni = (no - 1) if bothsides else (5 if not FINE else 9); ph = np.radians(np.linspace(-curl, 90, no)); prof = [("o", q) for q in ph] + ([("i", q) for q in np.radians(np.linspace(90, 180 + curl, no))[1:]] if bothsides else [("t", q) for q in np.linspace(0, 1, ni + 1)[1:]]); m = len(prof)
    P, R, K = np.zeros((n, m, 3)), np.zeros((n, m, 3)), np.zeros((n, m)); g0 = np.ones((n, m)); jit = R_(seed).uniform(-1, 1, (n, m)) * .012 * ragged
    for a, b in ((-1, 0), (L, L + 1), *gaps): # broken off square, a little ragged
        z = S[:, None] + jit + .03 * (wave(np.arange(m) * .3 + a * 3, .5, seed + 7) - .5); w = ends if a < 0 or b > L else .035; g0 = np.minimum(g0, np.where(z < (a + b) / 2, 1 - st(a - w, a, z), st(b, b + w, z)))
    g = np.sqrt(np.clip(g0, 0, 1)); bare = np.zeros(n, bool); bb = np.zeros((n, m)); aa = np.zeros((n, m))
    for j, (k, q) in enumerate(prof):
        c, s_ = math.cos(q), math.sin(q)
        if k == "o": aa[:, j] = crown + (wo - crown) * np.sign(c) * abs(c) ** .8
        elif k == "i": aa[:, j] = crown - (wi + crown) * abs(c) ** .8
        else: aa[:, j] = crown - (wi + crown) * q
    lo, hi = (-grip * wi, grip * wo) if bothsides else (-1e3 * np.ones(n), np.zeros(n))
    for i in range(n):
        for j in range(m):
            a = float(np.clip(aa[i, j], lo[i], hi[i])); x, z = X[i] + out * a; v = down(x, z, y0, bv=bv); bb[i, j] = v
            R[i, j] = x, v, z
    if bothsides and bv is not ROOF and lip is None: # (it reaches no further out than what holds it, but for a finger's breadth)
        mid_ = no - 1
        for i in range(n):
            for way in (range(mid_, -1, -1), range(mid_, m)):
                y = bb[i, mid_]; at = aa[i, mid_]
                for j in way:
                    if np.isfinite(bb[i, j]) and bb[i, j] > y - .10: y, at = bb[i, j], np.clip(aa[i, j], lo[i], hi[i]) if j != mid_ else aa[i, j]
                    elif np.isfinite(y): bb[i, j] = y; aa[i, j] = at + np.clip(aa[i, j] - at, -.012, .012); R[i, j, [0, 2]] = X[i] + out * at
    for j in range(m): # (what missed what it should lie on takes its neighbours' height)
        v = bb[:, j]; ok = np.isfinite(v)
        if bothsides and lip is None and bv is not ROOF: miss = ~ok; miss[1:] |= ~ok[:-1]; miss[:-1] |= ~ok[1:]; g[miss] *= (0 if abs(j - no + 1) < no / 2 else 1); bare |= miss & (abs(j - no + 1) <= 1)
        if ok.any(): med = np.array([np.median(v[ok][np.argsort(abs(S[ok] - s))[:7]]) for s in S]); v = np.where(ok & (abs(v - med) < .12), v, med)
        bb[:, j] = v
    if bare.any() and not bare.all(): # (where nothing is under it, it ends at the last place that held it)
        good = np.flatnonzero(~bare); X = X.copy()
        for i in np.flatnonzero(bare): k = good[np.abs(good - i).argmin()]; e = X[i] - X[k]; X[i] = X[k] + e * min(1, .006 / max(np.linalg.norm(e), 1e-6)); bb[i] = bb[k]; R[i] = R[k]; aa[i] = aa[k]
    g[bare] = 0; R[..., 1] = bb; so = bb.copy() # (nothing under it, nothing on it)
    for _ in range(int(smooth * (2 if FINE else 1))): so[1:-1] = np.maximum(so[1:-1], (so[:-2] + 2 * so[1:-1] + so[2:]) / 4) * .5 + (so[:-2] + 2 * so[1:-1] + so[2:]) / 8 # it bridges what is uneven under it
    for j, (k, q) in enumerate(prof):
        s_ = math.sin(q); at = aa[:, j]
        if k == "t": h = T * (1 - q ** 1.6) ** .8 * (1 - .12 * math.sin(q * 9)) - .012 * q
        else: h = np.where(s_ > 0, T * abs(s_) ** .85, -(droop * T + .008) * abs(s_))
        over = np.maximum(at - hi, 0) + (np.maximum(lo - at, 0) if bothsides else 0); rest = so[:, j]
        if lip is not None: ly = np.array([lip(*x) for x in X]); t = st(0, 1, over / np.maximum(wo, .01)); rest = rest * (1 - t) + ly * t
        else: rest = rest - over * droop * 1.1
        bump = (noise(np.stack([X[:, 0] + at, X[:, 1] * 1.0, 0 * at + j * .02], -1), .10, seed + 3) - .5) * .42 * T + (noise(np.stack([X[:, 0] + at * .8, X[:, 1], 0 * at + j * .015], -1), .036, seed + 4) - .5) * .13 * T
        G = g[:, j]; g2 = np.clip(G * 2.2, 0, 1); xz = X + out * (at - np.where(at > 0, at * (1 - g2), 0) + (bump * .8 if k != "t" else 0) * G)[:, None]; P[:, j, 0], P[:, j, 2] = xz.T; P[:, j, 1] = np.where(G > 0, (rest + h + bump * max(s_ if k != "t" else 1 - q, .25)) * G + (bb[:, j] - .02) * (1 - G), bb[:, j] - .02); K[:, j] = np.clip((T * G) * (abs(s_) * .8 + .2 if k != "t" else 1 - q), 0, .108) / .12
    if not bothsides: P[:, -1, 1] = bb[:, -1] - .012
    R[..., 1] -= .014; ok = (g[:-1] + g[1:])[:, :-1] + (g[:-1] + g[1:])[:, 1:] > .02; flip = np.cross(A(X[-1][0] - X[0][0], 0, X[-1][1] - X[0][1]), A(out[0], 0, out[1]))[1] > 0
    if flip: P, R, K, ok = P[:, ::-1], R[:, ::-1], K[:, ::-1], ok[:, ::-1]
    SNOW.grid(P, R, K, ok)

def heap(c, r, T, seed, turn=0.0, y0=9.0, rim=.30, bv=ALL, n=None, shape=2.2, limit=.10, hang=.0):
    """A rounded heap on whatever lies there: c (x, z), r (across, along) before it is turned."""
    n = n or max(9, int((18 if FINE else 11) * (max(r) / .12) ** .4)); rings = [0, .32, .6, .82, .95, 1.0, 1.0] if not FINE else [0, .2, .4, .58, .74, .87, .95, 1.0, 1.0]; w = np.linspace(0, 2 * math.pi, n + 1); ca, sa = math.cos(turn), math.sin(turn); m = len(rings); P, R, K = np.zeros((n + 1, m, 3)), np.zeros((n + 1, m, 3)), np.zeros((n + 1, m)); top = down(*c, y0, bv=bv)
    e = 1 + .32 * (noise(np.stack([np.cos(w) * .9, np.sin(w) * .9, 0 * w + seed], -1), .6, seed) - .5) + .16 * (noise(np.stack([np.cos(w), np.sin(w), 0 * w + seed], -1), .22, seed + 1) - .5)
    for i in range(n + 1):
        last = top; held = A(*c)
        for j, q in enumerate(rings):
            u, v = math.cos(w[i]) * r[0] * q * e[i], math.sin(w[i]) * r[1] * q * e[i]; x, z = c[0] + ca * u - sa * v, c[1] + sa * u + ca * v; y = down(x, z, y0, bv=bv)
            if not y >= last - limit: # over the edge of what holds it: a finger's breadth, no more
                o = A(x, z) - held; f = min(1, .018 / max(np.linalg.norm(o), 1e-6)); x, z = held + o * f; y = last - .004
            else: held = A(x, z)
            last = y; h = T * (1 - q ** shape) ** .55; bump = (noise(A(x, y, z), .09, seed + 5) - .5) * .4 * T; end = j == m - 1; k = rim * T if j == m - 2 else 0
            P[i, j] = x, y + h + bump * (1 - q * .8) + k - (.02 if end else 0), z; R[i, j] = x, y - .014, z; K[i, j] = min(.9, (h + k) / .12)
    SNOW.grid(P[:, ::-1], R[:, ::-1], K[:, ::-1])

def drift(path, out, w, H, seed, gaps=(), step=.05, y0=.9, ends=.35, bv=ALL, wall=.0):
    """Snow blown against a foot: highest at the wall, run out over the ground."""
    path = np.array(path, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; L = d[-1]; n = max(5, int(L / (step * Q)) + 1); S = np.linspace(0, L, n); X = np.stack([np.interp(S, d, path[:, k]) for k in (0, 1)], 1); out = A(*out); out = out / np.linalg.norm(out); qs = [0, .07, .16, .28, .42, .58, .74, .88, 1] if not FINE else [0, .06, .13, .22, .33, .46, .6, .74, .88, 1]; m = len(qs)
    big, mid = wave(S, .8, seed), wave(S, .2, seed + 1); W = w * (.6 + .6 * big + .25 * mid); G = np.ones(n)
    for a, b in ((-1, 0), (L, L + 1), *gaps): G = np.minimum(G, np.where(S < (a + b) / 2, 1 - st(a - ends, a, S), st(b, b + ends, S)))
    h = H * (.45 + .75 * big + .3 * mid) * G; W = W * (.35 + .65 * G); P, R, K = np.zeros((n, m, 3)), np.zeros((n, m, 3)), np.zeros((n, m))
    for i in range(n):
        for j, q in enumerate(qs):
            x, z = X[i] + out * (W[i] * q - wall); y = down(x, z, y0, bv=bv, miss=0.0); y = min(y, .35); t = (1 - q) ** 1.55 * (1 + .35 * q) * h[i]; b = (noise(A(x, 0, z), .16, seed + 2) - .5) * .5 * t
            P[i, j] = x, y + t + b + (.006 if q < 1 else -.015), z; R[i, j] = x, y - .015, z; K[i, j] = min(.9, t / .12)
    if np.cross(A(X[-1][0] - X[0][0], 0, X[-1][1] - X[0][1]), A(out[0], 0, out[1]))[1] < 0: P, R, K = P[:, ::-1], R[:, ::-1], K[:, ::-1]
    SNOW.grid(P[:, ::-1], R[:, ::-1], K[:, ::-1], (G[:-1] + G[1:] > .02)[:, None] & np.ones((n - 1, m - 1), bool))

# ---- icicles -----------------------------------------------------------------
TIP = np.zeros(3)
def icicle(x, y, z, L, r, seed, tip=True):
    """Hung from (x, y, z): ribbed where it froze in waves, bent a little, its foot spread on what it hangs from. Its corners grow from its foot."""
    g = R_(seed); s = 10 if FINE else 6; hs = np.r_[-.02, 0, .05, .13, .24, .37, .51, .65, .78, .89, .96, 1] if FINE else np.r_[-.02, 0, .08, .24, .45, .68, .88, 1]; hs = hs[:len(hs) if tip else -2]; m = len(hs); w = np.linspace(0, 2 * math.pi, s + 1); lean = g.normal(0, .035, 2); ov = g.uniform(.75, 1.2); tw = g.uniform(0, 6); P, R = np.zeros((s + 1, m, 3)), np.zeros((s + 1, m, 3))
    for j, h in enumerate(hs):
        t = max(h, 0); rr = r * ((1 - t) ** .72 * .86 + .10 * (t < 1)) * (1 + (.55 * math.exp(-t * L / .018))) * (1 + .10 * math.sin(t * L / .011 + tw) * (0 < t < .95)) + (.0012 if 0 < t < 1 else 0)
        if h == 1: rr = .0011
        px, pz = x + lean[0] * L * t ** 1.4 + .012 * L * math.sin(t * 5 + tw) * t, z + lean[1] * L * t ** 1.4 + .012 * L * math.cos(t * 4 + tw) * t; k = 1 + .10 * np.sin(w * 3 + tw + t * 2)
        P[:, j] = np.stack([px + rr * k * np.cos(w) * ov, np.full(s + 1, y - h * L), pz + rr * k * np.sin(w) / ov], 1); R[:, j] = x, y + .004, z
    ICE.grid(P, R, min(.8, r * 20), None); TIP[:] = P[:-1, -1].mean(0)
    if not tip: c = P[:-1, -1].mean(0); V = np.r_[P[:-1, -1], [c + A(0, .004, 0)]]; ICE.add(V, np.broadcast_to(A(x, y, z), V.shape), r * 20, np.array([(i, s, (i + 1) % s) for i in range(s)])[:, ::-1])
def icicles(path, y, seed, many, long, wo=0.0):
    """Uneven groups along an edge: close and long at the middle of a group, bare between. y(x, z): the underside they hang from."""
    path = np.array(path, float); g = R_(seed); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; L = d[-1]; mids = np.sort(g.uniform(0, L, max(1, int(L / .62)))); wide = g.uniform(.06, .30, len(mids)); tall = g.uniform(.35, 1, len(mids)) ** 1.3; spots = []
    for _ in range(many * 6):
        i = g.integers(len(mids)); s = mids[i] + g.normal(0, wide[i])
        if not .02 < s < L - .02 or any(abs(s - q) < .017 for q, *_ in spots): continue
        spots.append((s, tall[i] * math.exp(-((s - mids[i]) / wide[i]) ** 2 * .7) * g.uniform(.35, 1.1)))
        if len(spots) == many: break
    for k, (s, t) in enumerate(spots):
        x, z = [np.interp(s, d, path[:, q]) for q in (0, 1)]; h = y(x, z)
        if not np.isfinite(h): continue
        l = max(.018, long * t); icicle(x, h, z + g.normal(0, .003), l * (.55 if k % 9 == 4 else 1), min(.017, .0045 + .034 * l) * g.uniform(.8, 1.2), seed * 1000 + k, tip=k % 9 != 4)
        if k % (5 if FINE else 7) == 2 and l > .05: # and one that drips: the drop waits at the tip
            q = np.linspace(0, 2 * math.pi, 7)[:-1]; e = .0036; c = A(*TIP); V_ = np.r_[[c + A(0, e * 1.5, 0)], [c + A(e * math.cos(a), 0, e * math.sin(a)) for a in q], [c - A(0, e, 0)]]; ICE.add(V_, np.broadcast_to(c, V_.shape), (246 + k // 7 % 10) / 255, np.array([f for i in range(6) for f in ((0, 1 + (i + 1) % 6, 1 + i), (7, 1 + i, 1 + (i + 1) % 6))]))

def shards(): # what has broken off and lies in the snow below
    g = R_(830)
    for k in range(16):
        x, z, w, L = g.choice([-1, 1]) * g.uniform(1.8, 4.5), g.uniform(-.06, .22), g.uniform(0, 6.3), g.uniform(.04, .13); r = .004 + .05 * L; d, o = A(math.cos(w), 0, math.sin(w)), A(-math.sin(w), 0, math.cos(w)); y = down(x, z, .5, bv=GROUND, miss=0) + .042 + r * .5; s = 6 if not FINE else 9; q = np.linspace(0, 2 * math.pi, s + 1); T = A(0, 0, .1, .4, .75, 1); rr = r * A(.01, .92, 1, .82, .55, .3) if k % 3 else r * A(.01, 1, 1, .95, .8, .02)
        P = np.array([[A(x, y, z) + d * L * t + (o * math.cos(a) + A(0, 1, 0) * math.sin(a)) * v + A(0, .012 * L * math.sin(k + t * 3), 0) for t, v in zip(T, rr)] for a in q]); R = P.copy(); R[..., 1] -= .07; ICE.grid(P[::-1] if np.cross(o, A(0, 1, 0)) @ d < 0 else P, R[::-1] if np.cross(o, A(0, 1, 0)) @ d < 0 else R, .3, None)

# ---- the roofs ---------------------------------------------------------------
def roofs():
    lip = lambda x, z: up(x, -.013, 1.7, bv=ROOF, miss=2.42) + .012
    for sx, gaps in ((-1, [(.62, .98), (2.05, 2.16)]), (1, [(1.18, 1.75), (2.42, 2.50)])):
        x0, x1 = 1.66, 4.70; p = [(sx * x0, -.150), (sx * x1, -.150)]
        cap(p, (0, 1), .172, .36, .088, 10 + sx, lip=lip, gaps=gaps, y0=4, bv=ROOF, curl=60, step=.0125, no=7 if not FINE else 11, ragged=.8)
        icicles([(sx * 1.74, -.012), (sx * 4.64, -.012)], lambda x, z: up(x, -.013, 1.7, bv=ROOF), 20 + sx, 66 if not FINE else 84, .27)
    # the porch's gable: down both its edges, over its ridge, and the valleys at its sides
    for sx, gaps in ((-1, [(.75, .98)]), (1, [(1.12, 1.22)])):
        cap([(sx * .10, .004), (sx * 1.60, .004)], (0, 1), .052, .20, .055, 30 + sx, gaps=gaps, y0=5, bv=ROOF)
        cap([(sx * 1.585, -.04), (sx * 1.585, -.62)], (sx, 0), .05, .16, .05, 33 + sx, y0=5, bv=ROOF, ends=.05)
        icicles([(sx * .5, .006), (sx * 1.60, .006)], lambda x, z: up(x, z, 1.7, bv=ROOF), 24 + sx, 9 if not FINE else 12, .10)
        # valley: from where the ridge runs into the slope, down to the lean-to
        q = [(sx * u, None) for u in np.linspace(.10, 1.50, 12)]; pts = []
        for x, _ in q: # the lowest place across it at this x
            zz = np.linspace(-3.2, -.3, 117); v = np.array([down(x, z, 5.5, bv=ROOF) for z in zz]); dv = np.convolve(np.pad(v, 2, "edge"), np.ones(5) / 5, "valid"); lvl = np.median(v[-30:]); i = int(np.argmax(dv < lvl + .035) if (dv < lvl + .035).any() else 0); pts.append((x, zz[i]))
        cap(pts, (0, 1), .15, .20, .07, 36 + sx, y0=6, bv=ROOF, bothsides=True, curl=10, droop=0, ends=.2, grip=1)
    cap([(0, .02), (0, -2.45)], (1, 0), .085, .10, .050, 40, y0=5, bv=ROOF, bothsides=True, curl=35, gaps=[(.95, 1.35), (2.1, 2.2)], droop=.5, grip=1)
    # the main ridge, the dormer's
    cap([(-4.92, -5.8), (4.92, -5.8)], (0, 1), .125, .125, .062, 41, y0=8, bv=ROOF, bothsides=True, curl=38, gaps=[(1.7, 2.3), (4.55, 4.75), (6.9, 7.9)], droop=.6, step=.04, grip=1)
    cap([(0, -2.98), (0, -4.9)], (1, 0), .08, .09, .05, 42, y0=7, bv=ROOF, bothsides=True, curl=35, gaps=[(.7, .95)], droop=.5, grip=1)
    for sx in (-1, 1): cap([(sx * .06, -2.99), (sx * .765, -2.99)], (0, 1), .045, .16, .045, 44 + sx, y0=7, bv=ROOF)
    # the rakes, and what still lies out on the slopes: slabs, broken at their lower edge
    for sx in (-1, 1): cap([(sx * 4.955, -5.7), (sx * 4.955, -1.75)], (sx, 0), .05, .20, .048, 50 + sx, y0=8, bv=ROOF, gaps=[(1.1, 1.5), (2.7, 2.95)], step=.045)
    for k, (x0, x1, z, wi, t) in enumerate([(-4.6, -2.9, -4.75, .55, .05), (1.3, 2.6, -4.55, .6, .055), (2.5, 4.5, -3.05, .50, .05), (-3.6, -1.6, -2.75, .55, .055), (-4.4, -3.2, -1.62, .34, .06), (2.0, 4.1, -1.62, .34, .06), (2.2, 3.1, -.85, .30, .045), (-4.2, -3.1, -.78, .30, .045)]):
        X = np.linspace(x0, x1, 9); Z = z + .10 * np.sin(X * 4 + k); cap(np.stack([X, Z], 1), (0, 1), .03, wi, t, 60 + k, y0=8, bv=ROOF, curl=20, ends=.22, step=.045, droop=.2)
    # the back eave
    cap([(-4.9, -9.99), (4.9, -9.99)], (0, -1), .15, .3, .062, 80, y0=5, bv=ROOF, gaps=[(1.4, 2.0), (5.1, 5.5), (8.0, 8.2)], step=.07)

# ---- what is thin and lies free: rails, arms, boards, by the shape itself ------
def parts(only):
    """The separate pieces of a lot: their triangles."""
    m = np.isin(TAG, [k for k, n in enumerate(LOTS) if re.search(only, n)]); t = TRI[m]; u, i = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True); F = i.reshape(-1, 3); p = np.arange(len(u))
    while True:
        lo = p[F].min(1); q = p.copy()
        for k in range(3): np.minimum.at(q, F[:, k], lo)
        q = q[q]
        if (q == p).all(): break
        p = q
    c = p[F[:, 0]]; return [t[c == k] for k in np.unique(c)]
own = lambda t: BVHTree.FromPolygons(t.reshape(-1, 3).tolist(), np.arange(len(t) * 3).reshape(-1, 3).tolist())
def member(t, T, seed, gaps=None, wide=.92, trim=.03, **k):
    """Snow along the top of one rail, arm or log (t: its triangles)."""
    V = t.reshape(-1, 3); c = V.mean(0); w, e = np.linalg.eigh(np.cov((V - c)[:, [0, 2]].T)); d = e[:, 1]; o = A(-d[1], d[0]); s = (V - c)[:, [0, 2]] @ d; bv = own(t); path, half = [], []; top = V[:, 1].max() + .2; across = np.linspace(-.12, .12, 49)
    for q in np.linspace(s.min() + trim, s.max() - trim, max(4, int((s.max() - s.min()) / .14))):
        h = np.array([down(*(c[[0, 2]] + d * q + o * a), top, bv=bv) for a in across]); ok = np.isfinite(h) & (h > np.nanmax(h) - .07) if np.isfinite(h).any() else np.zeros(49, bool)
        if ok.sum() > 1: a = across[ok]; path.append(c[[0, 2]] + d * q + o * a.mean()); half.append(max(.008, np.ptp(a) / 2))
    if len(path) < 3: return
    path = np.array(path); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; H = np.array(half); r = R_(seed)
    if gaps is None: gaps = [(a, a + r.uniform(.07, .34)) for a in np.arange(r.uniform(.2, .9), L[-1] - .3, 1.0) + r.uniform(-.2, .2)]
    cap(path, o, lambda S: np.interp(S, L, H) * wide * 1.18, lambda S: np.interp(S, L, H) * wide * 1.18, T, seed, gaps=gaps, y0=top, bothsides=True, bv=bv, **{**dict(curl=28, droop=.3, step=.045, no=4 if not FINE else 7, ends=.07), **k})
def topped(t, T, seed, r=None, **k):
    """A cap on a post, a stump, a stone: over its highest place."""
    V = t.reshape(-1, 3); y = V[:, 1].max(); a = V[V[:, 1] > y - .05][:, [0, 2]]; lo, hi = a.min(0), a.max(0); c = (lo + hi) / 2; q = np.maximum((hi - lo) / 2, .03) * 1.06 if r is None else A(r, r); heap(c, q, T, seed, bv=own(t), y0=y + .3, **k)

def rails():
    for sx in (-1, 1):
        for y0, T, k in ((1.6, .042, 0), (.75, .024, 1)): # the porch's rail, and the bar under it where it blows in
            X = np.linspace(1.40, 4.12, 24); Z = []
            for x in X: q = np.linspace(-.64, -.40, 49); h = np.array([down(sx * x, z, y0, bv=ROOF) for z in q]); ok = h > (.80 if k == 0 else .44); Z.append((q[ok].mean(), np.ptp(q[ok]) / 2) if ok.sum() > 2 else (np.nan, np.nan))
            Z = np.array(Z); ok = np.isfinite(Z[:, 0]); H = lambda S, x=X[ok], h=Z[ok, 1]: np.clip(np.interp(S + 1.4, x, h), .02, .06) * 1.12
            cap(np.stack([sx * X[ok], Z[ok, 0]], 1), (0, 1), H, H, T, 100 + sx + 5 * k, y0=y0, bv=ROOF, bothsides=True, curl=30, droop=.35, gaps=[(.52, .80), (1.9, 1.98)] if sx > 0 else [(1.15, 1.62), (2.3, 2.36)], step=.024, ends=.05)
    # the beam over the way in
    cap([(-1.05, -.52), (1.05, -.52)], (0, 1), .07, .06, .038, 110, y0=2.60, bv=ROOF, bothsides=True, curl=20, gaps=[(.62, .9)], step=.045)
    # the step: its edge towards the yard, and its two ends
    cap([(-.635, .245), (-.16, .262)], (0, 1), .03, .11, .030, 111, y0=.5, curl=40, step=.022, ends=.05); cap([(.30, .268), (.625, .245)], (0, 1), .03, .12, .032, 112, y0=.5, curl=40, step=.022, ends=.05); cap([(-.645, -.16), (-.645, .235)], (-1, 0), .03, .07, .028, 113, y0=.5, curl=40, step=.022, ends=.05)
def fence():
    for i, t in enumerate(parts("crossing fence")):
        V = t.reshape(-1, 3); lo, hi = V.min(0), V.max(0); d = hi - lo; x = (lo[0] + hi[0]) / 2; near = abs(x) < 7
        if d[1] > .9: topped(t, .055, 200 + i, n=10 if not FINE else None); post(x, (lo[2] + hi[2]) / 2, 200 + i)
        elif max(d[0], d[2]) > .7 and (near or hi[1] > .8) and abs(x) < 13 and d[1] < .30: member(t, .036 if hi[1] > .9 else .026, 260 + i, step=.05 if near else .09)
def post(x, z, seed, r=.21, T=.075): # what the wind left round its foot
    g = R_(seed); heap((x + g.uniform(-.04, .04), z + .03 + g.uniform(-.03, .03)), (r * g.uniform(.8, 1.35), r * g.uniform(.75, 1.05)), T * g.uniform(.7, 1.2), seed, turn=g.uniform(-.4, .4), bv=GROUND, y0=.6, shape=1.25, rim=0, n=10 if not FINE else None)
GROUND = tree(r"^\?$|track bed", (A(-16, -.4, -14), A(16, .35, 25)))
def bead(C, h, w, seed, gaps=()):
    """A ridge of snow along a thin edge (its places in space)."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); side = np.cross(T, A(0, 1, 0)); side /= np.linalg.norm(side, axis=1, keepdims=True); up_ = np.cross(side, T); up_ = up_ * np.sign(up_[:, 1:2]) * .55 + A(0, .45, 0); g = np.minimum(d + .004, d[-1] - d + .004) / .02
    for a, b in gaps: g = np.minimum(g, np.maximum(a - d, d - b) / .012)
    g = np.sqrt(np.clip(g, 0, 1)); n = wave(d, .045, seed); hh = h * (.45 + 1.0 * n) * g; ww = w * (.7 + .6 * wave(d, .06, seed + 1)) * g; q = np.linspace(-.8, math.pi + .8, 7 if not FINE else 11); P = C[:, None] + side[:, None] * (np.cos(q)[None, :] * ww[:, None])[..., None] + up_[:, None] * (np.where(np.sin(q) > 0, np.abs(np.sin(q)) ** .8, -np.abs(np.sin(q)) * .45)[None, :] * hh[:, None])[..., None]; SNOW.grid(P, np.repeat(C[:, None], len(q), 1), np.clip(hh / .12, 0, .9)[:, None])
def sign():
    cb = own(np.concatenate([t[t[..., 1].min(1) > 1.6] for t in parts("crossbuck")]))
    for a, b, y0, h, sd in ((-1.315, -.945, 4, .024, 1), (-.755, -.325, 4, .026, 2), (-1.30, -1.11, 2.42, .017, 3), (-.52, -.33, 2.42, .017, 4)): # (the blades are sheets a few millimetres thick, leaning: a ridge along their upper edges)
        X = np.arange(a, b, .011 * Q); Z = np.arange(7.835, 7.90, .0015); P = []
        for x in X: v = np.array([down(x, z, y0, bv=cb, miss=-9) for z in Z]); k = v.argmax(); P.append((x, v[k], Z[v > v[k] - .012].mean()))
        P = np.array(P); ok = P[:, 1] > 1.9; P = P[ok]; P = P[np.abs(P[:, 1] - np.array([np.median(P[max(0, i - 2):i + 3, 1]) for i in range(len(P))])) < .03]; P[1:-1, 2] = (P[:-2, 2] + P[1:-1, 2] + P[2:, 2]) / 3; bead(P, h, h * .62, sd + 300, gaps=[(.16, .185)] if y0 > 3 else [])
    pt = max(parts("crossbuck"), key=lambda t: np.ptp(t[..., 1])); V = pt.reshape(-1, 3); y = V[:, 1].max(); q = V[V[:, 1] > y - .12]; c = (q.min(0) + q.max(0)) / 2; heap((c[0], c[2]), np.maximum((q.max(0) - q.min(0))[[0, 2]] * .44, .03), .042, 310, bv=own(pt), y0=y + .2, limit=.05); post(-.85, 7.97, 311, .26, .09); post(4.53, 8.52, 312, .22, .08)
    for i, t in enumerate(parts("milepost")):
        if np.ptp(t[..., 1]) > .7: topped(t, .05, 320 + i)
    for i, t in enumerate(parts("telegraph")): # its arms, its head
        d = np.ptp(t.reshape(-1, 3), axis=0)
        if d[2] > 1.4: member(t, .05, 330 + i, step=.05)
        elif d[1] > 5: topped(t, .06, 340 + i)
def ground_things():
    fire = A(4, 20); n = 0
    for i, t in enumerate(parts("flora (rock|stump|log|trunk|rootball)")): # stones, stumps, fallen trunks in the meadow
        V = t.reshape(-1, 3); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; d = hi - lo
        if hi[1] < .14 or max(d[0], d[2]) < .22 or abs(c[0]) > 10.5 or c[2] < -4 or np.hypot(*(c[[0, 2]] - fire)) < 3.4: continue
        w = np.linalg.eigvalsh(np.cov(V[:, [0, 2]].T)); far = np.sqrt(12 * w) # (its length and width, however it lies)
        if far[1] > 1.0 and far[1] / far[0] > 2.2: member(t, .05, 400 + i, step=.06, wide=.75)
        else: topped(t, min(.085, .035 + .10 * max(d[0], d[2])), 400 + i, r=None if hi[1] - lo[1] < .3 else np.clip(.34 * min(d[0], d[2]), .07, .34), n=None if FINE else 12); 
        n += 1
    print("stones and stumps", n)
    for i, t in enumerate(parts("fireside logs")): # the seats: only their ends away from the fire
        V = t.reshape(-1, 3)
        for x, z in ((V[:, 0].min() + .10, None), (V[:, 0].max() - .1, None)):
            q = V[abs(V[:, 0] - x) < .2]
            if not len(q): continue
            z = q[q[:, 1].argmax(), 2]
            if V[:, 1].max() > .35 and np.hypot(x - 4, z - 20) > 1.95 and z < 18.7: heap((x, z), (.13, .10), .035, 500 + i, bv=own(t), y0=.8)
    # the woodpile's roof: its edges
    W_ = tree("yard things"); cap([(-6.80, -9.85), (-6.80, -5.35)], (-1, 0), .05, .45, .06, 520, y0=2.4, bv=W_, gaps=[(1.2, 1.5), (3.2, 3.3)], step=.05); cap([(-6.72, -5.22), (-5.05, -5.22)], (0, 1), .05, .42, .06, 521, y0=2.4, bv=W_, gaps=[(.7, .85)], step=.045)
def drifts():
    drift([(-4.62, -.33), (-1.62, -.33)], (0, 1), .50, .075, 600, gaps=[(1.2, 1.4)], step=.026); drift([(1.62, -.33), (4.62, -.33)], (0, 1), .55, .085, 601, gaps=[(1.9, 2.0)], step=.026)
    for sx in (-1, 1): drift([(sx * 4.80, -9.7), (sx * 4.80, -.5)], (sx, 0), .60, .16, 602 + sx, step=.09); 
    drift([(-4.7, -9.86), (4.7, -9.86)], (0, -1), .60, .16, 606, step=.12); drift([(-5.18, -5.35), (-5.18, -9.7)], (1, 0), .3, .07, 607, step=.12)
    for x in (-1.25, 1.25): post(x + .02, -.30, 610 + int(x), .20, .05)
    g = R_(620)
    for i, t in enumerate(parts("track ties")): # against the sleepers' ends
        V = t.reshape(-1, 3); d = np.ptp(V, axis=0); x = V[:, 0].mean()
        if d[2] < 2 or abs(x) > 11 or 0 < x < 2.7: continue
        for z, s in ((V[:, 2].min(), -1), (V[:, 2].max(), 1)):
            if g.uniform() < .62: heap((x + g.uniform(-.08, .08), z + s * .02), (g.uniform(.12, .24), g.uniform(.10, .17)), g.uniform(.03, .06), 630 + i * 2 + (s > 0), y0=.5, shape=1.5, n=9 if not FINE else 14)
def twigs():
    """Fallen twigs, some snow on each; the wood's corners are told by their thickness of one."""
    g = R_(700); spots = [(2.0, 1.5), (-1.5, 3.4), (2.4, 4.4), (-.9, 5.6), (3.1, 6.2), (-2.4, 2.1), (-3.2, 5.0), (2.0, 7.0), (4.2, 3.4), (2.5, 13.2), (-.4, 14.6), (2.9, 15.2), (.1, 17.8), (-1.9, 6.7)]
    for i, (x, z) in enumerate(spots):
        w = g.uniform(0, 6.28); L = g.uniform(.35, .8); d = A(math.cos(w), 0, math.sin(w)); o = A(-d[2], 0, d[0]); b0 = g.uniform(-.10, .10); y = lambda p: down(p[0], p[2], .6, bv=GROUND, miss=0)
        def rod(a, dr, L, r, bend, snow):
            n = 7 if FINE else 5; T = np.linspace(0, 1, n); C = np.array([a + dr * L * t + np.cross(dr, A(0, 1, 0)) * bend * L * math.sin(t * 2.6) for t in T]); C[:, 1] = [y(c) + r * 1.1 + .035 * L * math.sin(t * 5 + i) ** 2 for c, t in zip(C, T)]; side = np.cross(dr, A(0, 1, 0)); s = 6 if FINE else 5; q = np.linspace(0, 2 * math.pi, s + 1); rr = r * (1 - .72 * T)
            P = C[:, None] + rr[:, None, None] * (np.cos(q)[None, :, None] * side + np.sin(q)[None, :, None] * A(0, 1, 0)); R = P.copy(); R[..., 1] -= .05; SNOW.grid(P, R, 1.0)
            if snow: # a ridge of it along its back
                q = np.linspace(-.35, math.pi + .35, 6); m = 9 if not FINE else 17; t = np.linspace(.04, .86, m); c = np.stack([np.interp(t, T, C[:, k]) for k in range(3)], 1); h = .017 * (.35 + noise(c, .07, i)) * np.sqrt(np.clip(np.minimum(t - .03, .87 - t) * 9, 0, 1)); w_ = np.interp(t, T, rr) * 1.1 + h * .45
                P = c[:, None] + np.cos(q)[None, :, None] * side * w_[:, None, None] + np.where(np.sin(q) > 0, np.sin(q), np.sin(q) * .3)[None, :, None] * A(0, 1, 0) * (h + rr[0] * .8)[:, None, None]; R = np.repeat(c[:, None], 6, 1); R = R - A(0, .05, 0); SNOW.grid(P, R, np.clip(h / .12, 0, .8)[:, None])
        p = A(x, 0, z); rod(p, d, L, .0075, b0, True)
        for k in range(2 + i % 2): f = .3 + .22 * k; v = d + o * (1 if k % 2 else -1) * g.uniform(.7, 1.1); rod(p + d * L * f, v / np.linalg.norm(v), L * g.uniform(.25, .42), .0045, g.uniform(-.1, .1), k == 0)

# ---- what is pressed into it, and the frost on the panes ----------------------
class Marks(Heap):
    """Flat pieces laid on the ground or a pane; at each corner its place on the mark (uv) and what mark it is (kind / 8, a number of its own, how fresh)."""
    def __init__(s): super().__init__(); s.U, s.N = [], []
    def lay(s, P, U, N, kind, own, fresh=1.0):
        a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b) + s.n; c = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); f = np.concatenate([c[:, [0, 1, 2]], c[:, [0, 2, 3]]]); q = P.reshape(-1, 3)[f[0] - s.n]; f = f if np.cross(q[1] - q[0], q[2] - q[0]) @ N > 0 else f[:, ::-1]; s.F.append(f); s.n += a * b; s.P.append(P.reshape(-1, 3)); s.U.append(U.reshape(-1, 2)); s.N.append(np.broadcast_to(N, P.shape).reshape(-1, 3)); s.K.append(np.broadcast_to(A(kind / 8, own, fresh, 1), (a * b, 4)))
MARKS = Marks(); BOOT, HARE, FOX, FROST = 1, 2, 3, 4; SIZE = {BOOT: (.20, .42), HARE: (.24, .62), FOX: (.12, .13)} # (as in winter.js)
def mark(x, z, way, kind, own, flip=False, fresh=1.0):
    w, l = SIZE[kind]; d = A(math.sin(way), math.cos(way)); o = A(d[1], -d[0]); na, nb = (3, 5) if kind != FOX else (2, 2); P, U = np.zeros((na, nb, 3)), np.zeros((na, nb, 2))
    for i, u in enumerate(np.linspace(0, 1, na)):
        for j, v in enumerate(np.linspace(0, 1, nb)): q = A(x, z) + o * (u - .5) * w + d * (v - .5) * l; P[i, j] = q[0], down(*q, .6, bv=GROUND, miss=0) + .007, q[1]; U[i, j] = (1 - u if flip else u), v
    e = P[-1, 0] - P[0, 0], P[0, -1] - P[0, 0]; n = np.cross(e[1], e[0]); n /= np.linalg.norm(n); MARKS.lay(P if n[1] > 0 else P[::-1], U if n[1] > 0 else U[::-1], n if n[1] > 0 else -n, kind, own, fresh)
def trails():
    path = A((0.0, .55), (.35, 2.6), (.8, 6.1), (1.2, 8.75)); g = R_(800); px = lambda z: np.interp(z, path[:, 1], path[:, 0])
    # somebody went over to the crossing beside the trodden path, and came back on its other side
    for side, z, dz, seed in ((-.62, .75, 1, 1), (.70, 7.9, -1, 2)):
        k = 0
        while .6 < z < 8.0:
            off = side * (1 + .28 * math.sin(z * .9 + seed)) * float(st(.2, 1.6, z)) + side * .25; s_ = 1 if k % 2 else -1; way = (0 if dz > 0 else math.pi) + .10 + g.normal(0, .05); mark(px(z) + off + s_ * .095, z, way + s_ * (.13 if dz > 0 else .13), BOOT, g.uniform(), flip=s_ > 0, fresh=g.uniform(.75, 1)); z += dz * g.uniform(.60, .72); k += 1
    # a hare over the meadow before the house, in bounds; a fox along the fence and on to the shore
    def run(P, kind, gap, sway):
        P = np.array(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda s: A(*[np.interp(s, d, P[:, k]) + sway * math.sin(s * (1.1 + k * .4)) for k in (0, 1)]); s, k = .2, 0
        while s < d[-1] - .3:
            a, b = at(s), at(s + .15); w = math.atan2(*(b - a)); o = A(math.cos(w), -math.sin(w)) * (.022 * (1 if k % 2 else -1) if kind == FOX else 0); mark(*(a + o), w + g.normal(0, .06), kind, g.uniform(), flip=bool(k % 2), fresh=g.uniform(.7, 1)); s += gap * g.uniform(.85, 1.18); k += 1
    run([(7.6, 1.6), (5.2, 2.6), (3.4, 3.5), (1.6, 4.1), (-.4, 4.4), (-2.4, 5.6), (-4.6, 5.9), (-6.6, 5.2)], HARE, .95, .16)
    run([(-6.4, 7.05), (-4.2, 6.9), (-2.4, 6.75), (-1.75, 7.0)], FOX, .33, .05); run([(3.3, 13.0), (2.6, 14.6), (2.5, 16.2), (.2, 18.4), (-.8, 20.6), (-1.0, 22.6)], FOX, .33, .10); run([(2.9, 6.9), (4.6, 6.6), (6.6, 7.0), (8.2, 6.8)], FOX, .33, .06)
def frost():
    g = R_(820)
    for wall, a0, a1, y0, y1, at, sg in (("z", 1.45, 3.35, .8625, 2.2875, -2.346, 1), ("z", -3.35, -1.45, .8625, 2.2875, -2.346, 1), ("z", 1.7, 3.1, 1.1475, 2.2875, -9.254, -1), ("x", -5.2, -3.6, 1.005, 2.145, -4.254, -1), ("x", -4.6, -3.2, 1.29, 2.145, 4.254, 1)): # (the panes as house.js GLASS has them)
        nu = max(2, round((a1 - a0) / .62)); pw = (a1 - a0) / nu; hz = (y1 - y0) * .66
        for i in range(nu):
            for up_ in (0, 1):
                l = a0 + i * pw + (.071 if i == 0 else .014); r = a0 + (i + 1) * pw - (.071 if i == nu - 1 else .014); b = y0 + (hz + .014 if up_ else .108); t = y1 - .097 if up_ else y0 + hz - .014
                for cx in (0, 1):
                    for cy in (0, 1):
                        w = min((r - l) * .80, g.uniform(.24, .46)) * (1 if cy == 0 else .62); h = min((t - b) * .85, g.uniform(.26, .50) * (.85 if cy == 0 else .5)); u0, u1 = (l, l + w) if cx == 0 else (r, r - w); v0, v1 = (b, b + h) if cy == 0 else (t, t - h); q = [[(u0, v0), (u0, v1)], [(u1, v0), (u1, v1)]]
                        P = np.array([[(u, v, at) if wall == "z" else (at, v, u) for u, v in c] for c in q], float); U = A(0, 0, 0, 1, 1, 0, 1, 1).reshape(2, 2, 2); n = A(0, 0, sg) if wall == "z" else A(sg, 0, 0)
                        if np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ n < 0: P, U = P[::-1], U[::-1]
                        MARKS.lay(P, U, n, FROST, g.integers(4) / 4 + .1, (.95 if cy == 0 else .7) * g.uniform(.8, 1))
def ferns(size=1024):
    """textures/built/winter-frost: four corners full of frost ferns, each growing out of its lower left."""
    from PIL import Image, ImageDraw, ImageFilter
    S = size * 2; h = S // 2; im = np.zeros((S, S), np.float32)
    for t in range(4):
        g = R_(840 + t); a = Image.new("F", (h, h), 0); acc = np.zeros((h, h), np.float32)
        def leaf(d, x, y, w, L, lvl, bend): # a spine, its barbs at sixty degrees, theirs again
            n = max(3, int(L / (.012 if lvl == 0 else .0065))); step = L / n; tone = (1.0, .72, .5)[lvl]
            for k in range(n):
                f = k / n; x1, y1 = x + math.cos(w) * step, y + math.sin(w) * step; d.line([(x * h, (1 - y) * h), (x1 * h, (1 - y1) * h)], fill=tone * (1 - .55 * f), width=max(1, round(((7, 4, 2)[lvl]) * (1 - .8 * f)) )); x, y = x1, y1; w += bend * step + g.normal(0, .03)
                if lvl < 2 and k > 0:
                    for s in (-1, 1):
                        if g.uniform() < .93: leaf(d, x, y, w + s * math.radians(58 + g.normal(0, 4)), L * (.34 if lvl == 0 else .26) * (1 - f) ** .8 * math.sin(min(1, f * 5 + .25) * 1.57) * g.uniform(.7, 1.15), lvl + 1, -s * 1.4)
        for k in range(24): # thickest and longest out of the corner, bending as they grow
            i = Image.new("F", (h, h), 0); d = ImageDraw.Draw(i); q = g.uniform(0, 1) ** 1.5 * .74; edge = k % 2; x, y = (q, 0) if edge else (0, q); fan = g.uniform(.25, 1.15); w = fan + (.35 if edge else -.35) * min(1, q * 3); leaf(d, x, y, w, g.uniform(.22, .80) * (1.05 - q) * (1.15 if k < 5 else .8), 0, g.uniform(-2.4, 2.4)); acc = np.maximum(acc, np.asarray(i) * g.uniform(.65, 1.05))
        soft = np.asarray(Image.fromarray((np.clip(acc, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)), np.float32) / 255; acc = np.maximum(acc, np.minimum(1, soft * 1.25) * .62)
        yy, xx = np.mgrid[0:h, 0:h] / h; yy = 1 - yy; r = np.hypot(xx, yy); film = np.exp(-np.minimum(xx, yy) * 16) * (1 - st(.45, .95, r)) + .55 * (1 - st(.05, .42, r)); gr = sum(noise(np.stack([xx * 0 + t, yy + xx * .31, xx - yy * .27], -1), z, 9) * w_ for z, w_ in ((.004, .3), (.013, .35), (.06, .35)))
        out = np.maximum(acc * (.55 + .5 * gr), film * (.10 + .62 * gr)) * (1 - st(.78, .98, np.maximum(xx, yy))); im[(t // 2) * h:(t // 2 + 1) * h, (t % 2) * h:(t % 2 + 1) * h] = out
    f = f"{OUT}/winter-frost.png"; Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).resize((size, size), Image.LANCZOS).convert("RGB").save(f)
    B = os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu"; os.chmod(B, 0o755); o = f"{WORLD}/textures/built/winter-frost.ktx2"; print(subprocess.run([B, "-ktx2", "-mipmap", "-linear", "-comp_level", "2", "-q", "150", "-output_file", o, "-file", f], capture_output=True, text=True).returncode, os.path.getsize(o) >> 10, "KB frost")

# ---- the file ----------------------------------------------------------------
REACH = .40 # (how far a corner may lie from its root, kept in a byte a side)
def write(tag, objs):
    bins, views, acc, meshes, nodes = [], [], [], [], []; off = 0
    def put(a, comp, kind, target, norm=False, mm=False):
        nonlocal off; b = a.tobytes(); b += b"\0" * (-len(b) % 4); views.append(dict(buffer=0, byteOffset=off, byteLength=len(b), target=target)); off += len(b); bins.append(b); q = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=kind); q.update({"normalized": True} if norm else {})
        if mm: q.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        acc.append(q); return len(acc) - 1
    for name, h in objs.items():
        P, R, K, F = h.done(); q = P[F]; w = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); _, same = np.unique(np.round(P, 4), axis=0, return_inverse=True); same = same.ravel(); N = np.zeros_like(P)
        for i in range(3): np.add.at(N, same[F[:, i]], w)
        N = N[same]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); D = R - P; far = np.abs(D).max()
        c = np.concatenate([np.clip(D / (2 * REACH) + .5, 0, 1), np.clip(np.where(K >= .96, K, np.minimum(K, .9)), 0, 1)[:, None]], 1)
        a = dict(POSITION=put(P.astype("<f4"), 5126, "VEC3", 34962, mm=True), NORMAL=put(N.astype("<f4"), 5126, "VEC3", 34962), COLOR_0=put((c * 255 + .5).astype("u1"), 5121, "VEC4", 34962, True)); meshes.append(dict(name=name, primitives=[dict(attributes=a, indices=put(F.ravel().astype("<u4"), 5125, "SCALAR", 34963))])); nodes.append(dict(mesh=len(meshes) - 1, name=name)); print(tag or "full", name, len(F), "triangles", len(P), "points, farthest root", round(far, 3))
    if MARKS.n: # flat ones: their place on the mark as uv, and no way back
        P, N, U, K, F = (np.concatenate(v) for v in (MARKS.P, MARKS.N, MARKS.U, MARKS.K, MARKS.F))
        a = dict(POSITION=put(P.astype("<f4"), 5126, "VEC3", 34962, mm=True), NORMAL=put(N.astype("<f4"), 5126, "VEC3", 34962), TEXCOORD_0=put(U.astype("<f4"), 5126, "VEC2", 34962), COLOR_0=put((K * 255 + .5).astype("u1"), 5121, "VEC4", 34962, True)); meshes.append(dict(name="marks", primitives=[dict(attributes=a, indices=put(F.ravel().astype("<u4"), 5125, "SCALAR", 34963))])); nodes.append(dict(mesh=len(meshes) - 1, name="marks")); print("marks", len(F), "triangles")
    j = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, accessors=acc, bufferViews=views, buffers=[dict(byteLength=off)])).encode(); j += b" " * (-len(j) % 4); b = b"".join(bins); f = f"{OUT}/winter{tag}-raw.glb"
    open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(b), b"BIN\0") + b)
    r = subprocess.run(["node", f"{HERE}/pack.mjs", f, f"{OUT}/winter{tag}-", "1"], capture_output=True, text=True); print(r.stdout, r.stderr[-600:]); os.replace(f"{OUT}/winter{tag}-.glb", f"{WORLD}/models/winter{tag}.glb")

if __name__ == "__main__":
    for f in (roofs, rails, fence, sign, ground_things, drifts, twigs): a = SNOW.n; f(); print(f.__name__, SNOW.n - a, "points")
    shards(); trails(); frost()
    if FINE: ferns()
    write("" if FINE else "1", {"snow": SNOW, "ice": ICE})
