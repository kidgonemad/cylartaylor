# The skins of what stands on the porch (porch.py). A piece is a net of points;
# its skin is drawn dot by dot over scanned wood and rust (Poly Haven, CC0) and
# knows of every dot where it lies in the world, which way it faces, how sharp
# the edge is it lies on and how far it is shut in by the rest: so the paint has
# gone where hands, feet and rain get to it, and the dirt sits where they do not.
# Everything here is in the page's metres (x, y up, z toward the lake).
import os, sys, math, threading
import kit as K, bpy, bmesh
import numpy as np
from scipy import ndimage as I
from PIL import Image
from mathutils import Vector
from mathutils.bvhtree import BVHTree
Image.MAX_IMAGE_PIXELS = None
A = lambda *a: np.array(a, float); cl = np.clip
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(cl((x - a) / (b - a), 0, 1))
lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)
F32 = np.float32

_got = {}; _one = threading.Lock()
def scan(*a, **k):
    with _one: return _scan(*a, **k)
def _scan(name, size, px, res="4k", turn=False):
    """A scan as (colour, light and dark, roughness, slopes) at px dots a metre, it being size metres wide; turn: its grain made to run down the picture."""
    key = (name, round(size * px), turn)
    if key in _got: return _got[key]
    K.scan(name, res); f = lambda k: f"{K.DL}/{name}-{k}-{res}.jpg"; n = min(4096, int(round(size * px)))
    im = lambda k, m: np.asarray(Image.open(f(k)).convert(m).resize((n, n), Image.LANCZOS), F32) / 255
    c = lin(im("c", "RGB")).astype(F32); r = im("r", "L") if os.path.exists(f("r")) else np.full((n, n), .8, F32); q = im("n", "RGB") * 2 - 1; z = cl(q[..., 2], .3, 1); s = np.dstack([q[..., 0] / z, q[..., 1] / z])
    if turn: c, r, s = np.rot90(c).copy(), np.rot90(r).copy(), np.rot90(s); s = np.dstack([-s[..., 1], s[..., 0]])
    _got[key] = (c, r, s, n / size); return _got[key]

class Ctx:
    """What a skin knows. H, W dots; h, w metres; U across, T along (0..1); X, Y the same in metres; pos, nor in the world; edge, dip: on a sharp edge, in a hollow; shut: how shut in."""
    def noise(s, cy, cx, oct=3, seed=0, rough=.55):
        """Soft noise about .5, features cy (along) by cx (across) metres; runs on round a closed piece."""
        r = np.random.default_rng((s.seed * 1009 + seed) & 0x7fffffff); o = np.zeros((s.H, s.W), F32); a = 1.0; t = 0
        for i in range(oct):
            y, x = max(cy / 2 ** i * s.px, 1.0), max(cx / 2 ** i * s.px, 1.0); gy = int(s.H / y) + 4; gx = max(2, int(round(s.W / x))) if s.closed else int(s.W / x) + 4
            g = r.random((gy, gx)).astype(F32); yy = np.arange(s.H) / y + 1; xx = np.arange(s.W) / s.W * gx if s.closed else np.arange(s.W) / x + 1
            # (smooth between the points: cubic, one way after the other)
            def cub(v, n, wrap):
                k = np.floor(v).astype(int); f = (v - k).astype(F32); w = [(-.5 * f + f * f - .5 * f ** 3), (1 - 2.5 * f * f + 1.5 * f ** 3), (.5 * f + 2 * f * f - 1.5 * f ** 3), (-.5 * f * f + .5 * f ** 3)]; ix = [(k + d) % n if wrap else cl(k + d, 0, n - 1) for d in (-1, 0, 1, 2)]; return ix, w
            iy, wy = cub(yy, gy, False); ix, wx = cub(xx, gx, s.closed); q = sum(g[:, j] * w[None, :] for j, w in zip(ix, wx)); o += a * sum(q[j] * w[:, None] for j, w in zip(iy, wy)); t += a; a *= rough
        return cl(o / t, 0, 1)
    def lay(s, S, seed=0, push=0, scale=1.0, stretch=1.0):
        """A piece of a scan laid on, grain along the piece, from anywhere in it; push: metres each dot is moved across (the grain parts round a knot)."""
        c, r, q, spx = S; n = c.shape[0]; g = np.random.default_rng((s.seed * 7 + seed + 5) & 0x7fffffff); y0, x0 = g.random(2) * n; fx, fy = g.choice((-1, 1)), g.choice((-1, 1)); f = .22
        def at(off):
            y = y0 + fy * s.Y * spx * scale / stretch; x = x0 + fx * (s.X - push + off * s.w) * spx * scale; C = [np.mod(y, n), np.mod(x, n)]; g1 = lambda a: I.map_coordinates(a, C, order=1, mode="grid-wrap", output=F32)
            return np.stack([g1(c[..., i]) for i in range(3)], -1), g1(r), np.stack([g1(q[..., 0]) * fx, g1(q[..., 1]) * fy], -1)
        c1, r1, q1 = at(0)
        if s.closed: # (its two edges are one place: faded into each other)
            a = cl(s.U / f, 0, 1); c2, r2, q2 = at(1); c1 = c1 * a[..., None] + c2 * (1 - a[..., None]); r1 = r1 * a + r2 * (1 - a); q1 = q1 * a[..., None] + q2 * (1 - a[..., None])
        return c1, r1, q1
    def far(s, u0, y0): # metres across and along from a point on the skin
        d = s.X - u0 * s.w
        if s.closed: d = (d + s.w / 2) % s.w - s.w / 2
        return d, s.Y - y0

mixc = lambda c, col, m: c * (1 - m[..., None]) + np.asarray(col, F32) * m[..., None]
def tone(c, t, k):
    """A scan's light and dark kept, its colour drawn to t."""
    return c * (1 - k) + (c.mean(2, keepdims=True) / max(float(c.mean()), 1e-4)) * np.array(t, F32) * k

def wood(s, S, tint=(.2, .15, .1), k=.6, knots=(), checks=2, hairs=14, fibre=1.0, scale=1.0, seed=0, relief=.8, gain=1.0):
    """Wood as it grew and dried: grain that parts round the knots, long checks, hair cracks. -> colour, roughness, height, slopes"""
    push = np.zeros((s.H, s.W), F32); D = []
    for ku, ky, kr in knots:
        dx, dy = s.far(ku, ky); push += kr * 1.25 * np.sign(dx) * np.exp(-np.abs(dx) / (2.2 * kr)) * np.exp(-(dy / (3.4 * kr)) ** 2) * cl(np.abs(dx) / (.4 * kr), 0, 1); D.append((np.hypot(dx, dy * .74) / kr, dx, dy, kr))
    c, r, q = s.lay(S, seed, push, scale); c = tone(c, tint, k); fib = s.noise(.22, .0016, 3, seed + 11); mid = s.noise(.06, .012, 3, seed + 12)
    c = c * (1 + fibre * ((fib - .5) * .75 + (mid - .5) * .5))[..., None] * gain; ht = (.00022 * fibre * fib + .0004 * mid).astype(F32); g = np.random.default_rng((s.seed * 31 + seed) & 0x7fffffff)
    for d, dx, dy, kr in D:
        ring = .5 + .5 * np.cos(d * 17 + 5 * mid); inn = sm(d, 1.08, .86); halo = sm(d, 2.7, .9); c = c * (1 - .34 * halo)[..., None]; c = mixc(c, (.085, .042, .02), inn * .85) * (1 + inn * (ring - .5) * .5)[..., None]; rim = np.exp(-((d - 1.0) / .10) ** 2); c = c * (1 - .6 * rim)[..., None]; ht += (.0012 * halo + .0004 * ring * inn - .0006 * rim).astype(F32)
        a = np.arctan2(dy, dx); 
        for _ in range(3): a0 = g.uniform(-3.1, 3.1); e = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi) * d; cr = sm(e, .09, .03) * sm(d, .95, .6); c = c * (1 - .8 * cr)[..., None]; ht -= (.0008 * cr).astype(F32)
    def split(u0, y0, l, wd, wander, sd):
        gg = np.random.default_rng(sd); y = s.Y[:, 0]; t = cl(1 - np.abs((y - y0) / l), 0, 1); ww = wd * t ** .55 * (.75 + .25 * np.sin(y * 31 + sd)); ph = gg.uniform(0, 6, 4); line = u0 * s.w + wander * (np.sin(y * 3.1 + ph[0]) + .35 * np.sin(y * 13 + ph[1]) + .10 * np.sin(y * 57 + ph[2]) + .04 * np.sin(y * 171 + ph[3])); d = s.X - line[:, None] - push * .8
        if s.closed: d = (d + s.w / 2) % s.w - s.w / 2
        e = np.abs(d) / np.maximum(ww, 1e-6)[:, None]; on = np.minimum(ww[:, None] / (.55 / s.px), 1); return sm(e, 1.35, .5) * on, sm(np.abs(d), ww[:, None] * 2 + .004, 0) * on, ww[:, None]
    for i in range(checks): u0, y0, l, wd = g.uniform(0, 1), g.uniform(.1, .9) * s.h, g.uniform(.25, .75) * s.h, g.uniform(.0009, .0024); a, b, ww = split(u0, y0, l, wd, g.uniform(.002, .007), int(g.integers(1e6))); c = c * (1 - .2 * b)[..., None] * (1 - .88 * a)[..., None]; ht -= (np.minimum(ww * 1.8, .004) * a).astype(F32)
    for i in range(int(hairs * s.h * s.w / .1)): a, b, ww = split(g.uniform(0, 1), g.uniform(0, 1) * s.h, g.uniform(.03, .16), g.uniform(.0002, .0007), .0012, int(g.integers(1e6))); c = c * (1 - .7 * a)[..., None]; ht -= (.0005 * a).astype(F32)
    return c, cl(.55 + .4 * r, 0, 1), ht, q * relief

def coat(s, c, r, ht, col, gone, thick=.00022, flake=.03, brush=1.0, chalk=0.0, seed=0, rough=.5):
    """A coat of paint over what is there, let go where gone (0..1) is high: in flakes along the grain, their edges standing up, hair cracks before they fall."""
    fl = s.noise(.055, .010, 4, seed + 1, .62); fi = s.noise(.03, .0022, 3, seed + 2); big = s.noise(.25, .09, 3, seed + 3); br = s.noise(.35, .0011, 2, seed + 4)
    v = gone + .42 * (big - .5) + .62 * (fl - .5) + .34 * (fi - .5) - .10 * cl(ht / .0008, -1, 1); bare = sm(v, .5, .5 + flake); near = sm(v, .30, .5) * (1 - bare)
    lift = np.exp(-((v - .492) / .016) ** 2); crz = s.noise(.028, .0035, 2, seed + 5); hair = np.exp(-(np.abs(crz - .5) / .012) ** 2) * near
    p = np.array(col, F32) * (1 + brush * ((br - .5) * .30 + (big - .5) * .32))[..., None]; ch = np.broadcast_to(np.asarray(chalk, F32), br.shape)[..., None]; g = p.mean(2, keepdims=True); p = p * (1 - .35 * ch) + (g * 1.35 + .02) * .35 * ch * np.array((1, 1.0, .97), F32)
    p = p * (1 - .16 * near)[..., None] * (1 - .62 * hair)[..., None]; k = (1 - bare)[..., None]; edge = np.exp(-((v - .515) / .014) ** 2) * bare
    out = (c * (1 - .45 * edge)[..., None]) * (1 - k) + p * (1 + .22 * lift)[..., None] * k; pr = rough + .22 * chalk + .16 * (br - .5) + .1 * big
    return out, r * bare + cl(pr, .12, 1) * (1 - bare), ht + (thick * (1 - bare) + .00030 * lift * (1 - bare) + thick * .25 * brush * (br - .5) * (1 - bare)).astype(F32), bare

def grime(s, c, r, ht, dirt=1.0, dust=0.0, low=None, col=(.040, .031, .022)):
    """Dirt in the hollows and where the rest shuts it in, dust on what faces up."""
    n1 = s.noise(.05, .03, 4, 901); n2 = s.noise(.008, .008, 3, 902); q = cl(s.dip * .8 + sm(s.shut + .35 * (n1 - .5), .30, .85), 0, 1) * dirt
    if low is not None: q = np.maximum(q, sm(s.pos[..., 1] + .06 * (n1 - .5), low[1], low[0]) * low[2])
    q = cl(q * (.65 + .7 * n2), 0, .92); c = mixc(c, col, q); r = r + (.93 - r) * q * .8
    if np.ndim(dust) or dust: d = cl(sm(s.nor[..., 1], .35, .95) * (.35 + .9 * n1) * dust * (.6 + .8 * n2), 0, .8); c = mixc(c, (.26, .225, .175), d); r = r + (.95 - r) * d
    return c, r
def nail(s, c, r, ht, u, y, R=.0042, rust=1.0, proud=.0006, along=1.0, shine=0.0):
    """A nail's head driven in, its hammer mark, and the rust it has bled along the grain."""
    dx, dy = s.far(u, y); d = np.hypot(dx, dy); n = s.noise(.012, .003, 3, int(y * 997 + u * 31)); st = np.exp(-(dx / (.004 + .006 * n)) ** 2 - np.where(dy > 0, dy / .055, -dy / .022) ** 2 * along) * rust; st = np.maximum(st, np.exp(-(d / .011) ** 2)) ; c = c * (1 - cl(st * (.4 + .7 * n), 0, .85)[..., None] * np.array([.55, .76, .86], F32))
    hd = sm(d, R + .0005, R - .0003); c = mixc(c, np.array((.085, .042, .022)) * (1 - shine) + np.array((.23, .2, .17)) * shine, hd) * (1 + hd * (n - .5) * .9)[..., None]; rim = np.exp(-((d - R - .0004) / .0007) ** 2); c = c * (1 - .75 * rim)[..., None]
    return c, r * (1 - hd) + (.75 - .4 * shine) * hd, ht + (proud * hd * (1 - .4 * (d / R) ** 2 * hd) - .0009 * rim - .0004 * sm(d, .014, .004) * (1 - hd)).astype(F32)

# ---- pieces, their sheet, and the shape the page gets ------------------------
class Piece:
    def __init__(s, P, skin, closed=True, sheet="wood", group="still", caps=None, like=None, px=1.0, seed=0, zone=0, tint=(1, 1, 1), turn=False, mirror=False, out=None):
        s.P = np.asarray(P, float); s.skin, s.closed, s.sheet, s.group, s.caps, s.like, s.pxk, s.seed, s.zone, s.tint, s.turn, s.mirror = skin, closed, sheet, group, caps, like, px, seed, zone, np.asarray(tint, float), turn, mirror
        if closed: s.P = np.concatenate([s.P, s.P[:, :1]], 1)
        n, m = s.P.shape[:2]; a = np.linalg.norm(np.diff(s.P, axis=0), axis=2).mean(1); b = np.linalg.norm(np.diff(s.P, axis=1), axis=2); b = np.percentile(b, 85, axis=0)
        s.y = np.concatenate([[0], np.cumsum(np.maximum(a, 1e-5))]); s.x = np.concatenate([[0], np.cumsum(np.maximum(b, 1e-5))]); s.h, s.w = s.y[-1], s.x[-1]; s.rect = None
        # which way it looks
        gy = np.gradient(s.P, axis=0); gx = np.gradient(s.P, axis=1) if not closed else (np.roll(np.pad(s.P[:, :-1], ((0, 0), (1, 1), (0, 0)), mode="wrap"), 0, 1)[:, 2:] - np.pad(s.P[:, :-1], ((0, 0), (1, 1), (0, 0)), mode="wrap")[:, :-2])
        if closed: gx = np.concatenate([gx, gx[:, :1]], 1)
        N = unit(np.cross(gx, gy)); w = np.asarray(out, float) if out is not None else s.P - s.P[:, :-1 if closed else None].mean(1, keepdims=True) if closed else A(0, 1, 0)
        s.flip = float((N * w).sum()) < 0; s.N = -N if s.flip else N
        # how it bends, both ways (1 / radius, metres)
        def bend(P, N, ax):
            f = np.moveaxis(P, ax, 0); M = np.moveaxis(N, ax, 0); o = np.zeros(f.shape[:2]); wrap = closed and ax == 1
            if wrap: f = np.concatenate([f[-2:-1], f, f[1:2]]); M = np.concatenate([M[-2:-1], M, M[1:2]])
            a, b = f[1:-1] - f[:-2], f[2:] - f[1:-1]; la, lb = np.linalg.norm(a, axis=2) + 1e-9, np.linalg.norm(b, axis=2) + 1e-9; t = unit(b) - unit(a); k = -(t * M[1:-1]).sum(2) * 2 / (la + lb); k = cl(k, -2000, 2000)
            if wrap: o = k
            else: o[1:-1] = k
            return np.moveaxis(o, 0, ax)
        s.ku, s.kt = bend(s.P, s.N, 1), bend(s.P, s.N, 0); s.shut = np.zeros((n, m))
    def tris(s): return (s.P.shape[0] - 1) * (s.P.shape[1] - 1) * 2

def shade(pieces, extra, rays=16, far=.30, tone_far=.6):
    """How shut in every point of every piece is, by all of them together."""
    V, F, n = [], [], 0
    for p in pieces:
        a, b = p.P.shape[:2]; i = np.arange(a * b).reshape(a, b); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); V.append(p.P.reshape(-1, 3)); F.append(q + n); n += a * b
        for c in p.caps or []:
            if c: e = p.P[c["end"]][:-1]; V.append(e); F.append(np.array([[n, n + j, n + j + 1, n + j + 1] for j in range(1, len(e) - 1)])); n += len(e)
    for v, f in extra: V.append(np.asarray(v, float)); F.append(np.asarray(f) + n); n += len(v)
    T = BVHTree.FromPolygons(np.concatenate(V).tolist(), [t[:3] if t[2] == t[3] else t for t in np.concatenate(F).tolist()]); g = np.random.default_rng(3); D = unit(g.normal(0, 1, (rays, 3))); cast = T.ray_cast
    for p in pieces:
        a, b = p.P.shape[:2]; o = np.zeros((a, b)); lost = np.zeros((a, b)); bb = b - 1 if p.closed else b
        for i in range(a):
            for j in range(bb):
                N = p.N[i, j]; q = Vector(p.P[i, j] + N * .0025); h = t = 0.0
                for d, k in zip(D, D @ N):
                    e = cast(q, Vector(d if k > 0 else -d), tone_far); k = abs(k)
                    if e[3] is not None: h += max(0, 1 - e[3] / far) * k; t += (1 - e[3] / tone_far) * k
                o[i, j], lost[i, j] = h, t
        if p.closed: o[:, -1], lost[:, -1] = o[:, 0], lost[:, 0]
        p.shut = cl(o / (rays * .5), 0, 1); p.lost = cl(lost / (rays * .5), 0, 1)

def place(pieces, name, N, px, pad=5):
    """Gives every skin of a sheet its place on it."""
    L = [p for p in pieces if p.like is None]; todo = sorted(L, key=lambda p: (p.zone, -p.h * p.pxk)); sky = np.zeros(N // 8, int); floor = 0; zone = None; area = 0; lines = []
    for p in todo:
        k = px * p.pxk; H, W = max(6, int(round(p.h * k))), max(6, int(round(p.w * k))); bw = -(-(W + 2 * pad) // 8); best = None
        for x in range(0, len(sky) - bw + 1):
            y = sky[x:x + bw].max()
            if best is None or y < best[0]: best = (y, x)
        if best is None or best[0] + H + 2 * pad > N: raise SystemExit(f"{name}: no room for {p.seed} {H}x{W}; sheet {area / N / N:.2f} full")
        y, x = best; sky[x:x + bw] = y + H + 2 * pad; p.rect = (y + pad, x * 8 + pad, H, W); area += H * W
    for p in todo:
        if p.zone < 0: print("  not wood:", [round(v / N, 3) for v in (p.rect[1] - pad, p.rect[0] - pad, p.rect[1] + p.rect[3] + pad, p.rect[0] + p.rect[2] + pad)])
    print(name, "pieces", len(L), "full", round(area / N / N, 2), "down to", int(sky.max()), flush=True); return todo
def paint(pieces, name, N, px, pad=5):
    """Draws the skins of one sheet: OUT/name.png, name-n.png."""
    todo = place(pieces, name, N, px, pad)
    C = np.zeros((N, N, 3), F32) + .1; R = np.full((N, N), .85, F32); S = np.zeros((N, N, 2), F32)
    from concurrent.futures import ThreadPoolExecutor
    def one(p):
        y, x, H, W = p.rect; s = Ctx(); s.px = px * p.pxk; s.H, s.W, s.h, s.w, s.closed, s.seed = H, W, p.h, p.w, p.closed, p.seed; s.U, s.T = np.meshgrid((np.arange(W, dtype=F32) + .5) / W, (np.arange(H, dtype=F32) + .5) / H); s.X, s.Y = s.U * s.w, s.T * s.h
        iy = np.interp((np.arange(H) + .5) / H * p.h, p.y, np.arange(len(p.y))); ix = np.interp((np.arange(W) + .5) / W * p.w, p.x, np.arange(len(p.x)))
        def up(a): a = np.asarray(a, F32); y0 = np.minimum(iy.astype(int), a.shape[0] - 2); fy = (iy - y0).astype(F32); x0 = np.minimum(ix.astype(int), a.shape[1] - 2); fx = (ix - x0).astype(F32); e = (1,) * (a.ndim - 2); b = a[y0] * (1 - fy).reshape(-1, 1, *e) + a[y0 + 1] * fy.reshape(-1, 1, *e); return b[:, x0] * (1 - fx).reshape(1, -1, *e) + b[:, x0 + 1] * fx.reshape(1, -1, *e)
        s.pos, s.nor, s.shut = up(p.P), unit(up(p.N)).astype(F32), up(p.shut); ku, kt = up(p.ku), up(p.kt); s.edge = np.maximum(sm(ku, 70, 260), sm(kt, 50, 220)); s.dip = np.maximum(sm(-ku, 30, 160), sm(-kt, 25, 140)); s.kt = kt; s.piece = p
        c, r, h, q = p.skin(s); gy, gx = np.gradient(h); q = q + np.dstack([-gx * s.px, gy * s.px]) if q is not None else np.dstack([-gx * s.px, gy * s.px]); q = cl(q, -2.5, 2.5)
        P_ = lambda a: np.pad(a, ((pad, pad), (pad, pad)) + ((0, 0),) * (a.ndim - 2), mode="edge"); Px = (lambda a: P_(a)) if not p.closed else (lambda a: np.pad(np.pad(a, ((0, 0), (pad, pad)) + ((0, 0),) * (a.ndim - 2), mode="wrap"), ((pad, pad), (0, 0)) + ((0, 0),) * (a.ndim - 2), mode="edge"))
        z = (slice(y - pad, y + H + pad), slice(x - pad, x + W + pad)); C[z], R[z], S[z] = Px(np.asarray(c, F32)), Px(np.asarray(np.broadcast_to(r, (H, W)), F32)), Px(q)
    with ThreadPoolExecutor(3) as T: list(T.map(one, todo))
    u8 = lambda a: (cl(a, 0, 1) * 255 + .5).astype(np.uint8); n = np.dstack([S, np.ones((N, N), F32)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(u8(np.dstack([srgb(cl(C, .0035, .9)), cl(R, .06, 1)]))).save(f"{K.OUT}/{name}.png", compress_level=1); Image.fromarray(u8(n * .5 + .5)).save(f"{K.OUT}/{name}-n.png", compress_level=1)

def solid(pieces, name, sheet, N, sharp=42, dark=.62):
    """The pieces as one object, in the sheet's places, each corner with its own shade (160 for one: built.js reads it at 1.6)."""
    V, F, T, Cc, n = [], [], [], [], 0
    for p in pieces:
        r = (p.like or p).rect; q = p.like or p; y, x, H, W = r; a, b = p.P.shape[:2]; i = np.arange(a * b).reshape(a, b); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        if not p.flip: f = f[:, ::-1]
        # (gx x gy looks out when not flipped: the net runs across, then along)
        v = p.y / p.h; u = p.x / p.w
        if p.turn: v = 1 - v
        if p.mirror: u = 1 - u
        UV = np.stack(np.broadcast_arrays((x + u[None, :] * W) / N, 1 - (y + v[:, None] * H) / N), -1); V.append(p.P.reshape(-1, 3)); F += (f + n).tolist(); T.append(UV.reshape(-1, 2)); tn = p.tint * np.ones((a, b, 1)) * (1 - dark * p.lost[..., None] ** .85); Cc.append(tn.reshape(-1, 3)); n += a * b
        for c in p.caps or []:
            if not c: continue
            E = p.P[c["end"]][:-1]; m = E.mean(0); q = c["skin"].rect; ax = unit(p.P[c["end"]] - p.P[1 if c["end"] == 0 else -2])[:-1].mean(0); ax = unit(ax); e1 = unit(np.cross(ax, A(.31, .2, .93) if abs(ax[1]) > .9 else A(0, 1, 0))); e2 = np.cross(ax, e1); d = E - m; R_ = c.get("size", c["skin"].w) / 2; k = np.stack([d @ e1, d @ e2], 1) / R_ * .5 + .5; k = cl(k, .01, .99)
            uv = np.stack([(q[1] + k[:, 0] * q[3]) / N, 1 - (q[0] + k[:, 1] * q[2]) / N], 1); mid = m + ax * c.get("dome", 0); V += [E, mid[None]]; T += [uv, np.array([[(q[1] + .5 * q[3]) / N, 1 - (q[0] + .5 * q[2]) / N]])]; w = c.get("light") or float(1 - dark * p.lost[c["end"]].mean() ** .85); Cc.append(np.ones((len(E) + 1, 3)) * w * p.tint)
            nn = len(E)
            for j in range(nn):
                a_, b_ = j, (j + 1) % nn; ok = np.dot(np.cross(E[a_] - mid, E[b_] - mid), ax) > 0; F.append([n + nn, n + a_, n + b_] if ok else [n + nn, n + b_, n + a_])
            n += nn + 1
    V, T, Cc = np.concatenate(V), np.concatenate(T), np.concatenate(Cc); B = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1); m = bpy.data.meshes.new(name); m.from_pydata(B.tolist(), [], F); m.update(); o = bpy.data.objects.new(name, m); K.C.scene.collection.objects.link(o)
    li = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", li); uv = m.uv_layers.new(name="uv"); uv.data.foreach_set("uv", T[li].astype(F32).ravel()); a = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([cl(Cc * .6275, 0, 1), np.ones((len(Cc), 1))], 1).astype(F32).ravel())
    bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1.5e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bm.to_mesh(m); bm.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(sharp)); m.update(); m.color_attributes.active_color = m.color_attributes["Col"]
    m.materials.append(bpy.data.materials.get(sheet) or bpy.data.materials.new(sheet)); print(name, K.tris(o), "triangles", flush=True); return o
