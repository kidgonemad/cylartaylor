# The old leather sofa: rolled arms, a buttoned back, three loose seats that
# have taken the shape of those who sat there, brass nails, turned feet. Cut as
# an upholsterer cuts it: every panel lies flat on its sheet in true metres and
# is painted there (cloth.py's way): cracked where it bends, rubbed pale where
# one sits, dark and smooth where hands lie, two rows of stitches by a seam,
# one tear sewn up again. Leather: Poly Haven, CC0.
#   python sofa.py [size] [look]  -> OUT/furn-sofa*.png, sofa.blend (furniture.py takes it in), sofa.json (cloth.py lays things on it)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cloth as T, kit as K, bpy, math, json, random, numpy as np
from mathutils import Vector, Matrix, noise
from kit import D, C
from cloth import st, mix, nz, shade, stitch, samp, spline, TAU
SIZE, LOOK = T.SIZE, T.LOOK; rnd = random.Random(41); rr = rnd.uniform; 
S = T.Planned("furn-sofa")
H = math.pi / 2; PLACE = Matrix.Translation((3.42, 6.75, .06)) @ Matrix.Rotation(-H, 4, "Z") # (made facing -y; it faces the table)
N = lambda *p: noise.noise(Vector(p)); bump = lambda x, w: math.exp(-(x / w) ** 2)
def lay(name, P, size, paint, flip=False, uv=None, scale=1.0, inner=None, **k):
    w, h = size[0] * scale, size[1] * scale; at = S.lay(w, h, paint, by=scale, **k); o = T.cut(name, P, S, at, (w, h), flip, uv); S.L.append(o)
    if inner and sum((p.center - Vector(inner(p.center))).dot(p.normal) * p.area for p in o.data.polygons) < 0: o.data.flip_normals() # (every panel looks outward: things are laid on it)
    return o
def along(P): # (how far along a line of points each one lies, 0..1, and how long it is)
    l = [0]
    for a, b in zip(P, P[1:]): l.append(l[-1] + (Vector(b) - Vector(a)).length)
    return [q / l[-1] for q in l], l[-1]
def small():
    global CORD, METAL; CORD = S.lay(.03, .3, cordy); METAL = S.lay(.05, .05, nailhead)
def piping(pts, r=.0042, sides=6): S.L.append(T.rope(S, CORD, pts, r, sides, "piping"))
def nail(p, n):
    """A domed brass nail; no two sit quite alike."""
    n = Vector(n).normalized(); n = (n + Vector((rr(-.12, .12), rr(-.12, .12), rr(-.12, .12)))).normalized(); a = n.orthogonal().normalized(); b = n.cross(a); r = .0056 * rr(.94, 1.05); p = Vector(p); k = 8; g = rr(0, 6); u0, v0 = rr(.008, .042), rr(.008, .042)
    P = [[p + (a * math.cos(TAU * i / k + g) + b * math.sin(TAU * i / k + g)) * r * q + n * h for i in range(k + 1)] for q, h in ((1.02, -.0008), (.92, .0014), (.55, .0032), (0, .0040))]
    o = T.cut("nail", P, S, (0, 0), (1, 1), False, lambda i, j: (u0 + METAL[0] + .006 * (1 - j / 3) * math.cos(TAU * i / k), v0 + METAL[1] + .006 * (1 - j / 3) * math.sin(TAU * i / k))); S.L.append(T.merge(o))

# ---- its lines ---------------------------------------------------------------
W, IN, F, B, BASE = 1.0, .912, -.42, .42, .125
ARM = [(.912, .25), (.913, .34), (.910, .42), (.903, .49), (.897, .545), (.907, .592), (.940, .628), (.985, .645), (1.035, .643), (1.085, .622), (1.119, .585), (1.129, .545), (1.115, .505), (1.088, .475), (1.071, .445), (1.066, .40), (1.068, .30), (1.074, .20), (1.078, BASE)]
BACK = [(.165, .29), (.182, .38), (.198, .46), (.216, .55), (.236, .64), (.256, .72), (.276, .785), (.306, .832), (.350, .852), (.392, .838), (.417, .795), (.424, .74), (.426, .66)]
def arms():
    nu, nv = 40, 58
    for s in (-1, 1):
        Q = [spline(ARM, j / nv) for j in range(nv + 1)]; t, l = along([(a, b, 0) for a, b in Q]); f = lambda y: (y - F) / (B - F)
        def at(j, i):
            y = F + (B - F) * i / nu; x, z = Q[j]; e = min(1, (y - F) / .03); top = max(0, min(1, (z - .47) / .12)); a = f(y); nx, nz_ = (Q[min(j + 1, nv)][1] - Q[max(j - 1, 0)][1], -(Q[min(j + 1, nv)][0] - Q[max(j - 1, 0)][0])); q = math.hypot(nx, nz_); nx, nz_ = -nx / q, -nz_ / q
            d = -.010 * bump(a - .42, .26) * top * (1 + .3 * s) + .0035 * N(y * 7, t[j] * 6, s * 3) + .0022 * top * math.sin(y * 58 + 5 * N(y * 4, t[j] * 3, s) + s) * bump(a - .5, .3) * (.4 + .6 * abs(N(t[j] * 9, y * 5, 7)))
            d -= .007 * (1 - e) ** 2 + .004 * bump(z - .455, .02) * (x > 1.0) # (drawn in by the facing's seam, and under the roll)
            return Vector((s * (x + nx * d), y, z + nz_ * d + .012 * a * top))
        P = [[at(j, i) for i in range(nu + 1)] for j in range(nv + 1)]; lay("arm", P, (B - F, l), hide, s > 0, lambda i, j: (i / nu, t[j]), kind="arm", side=s, inner=lambda p: (s * .99, p.y, min(p.z, .56)))
        edge = [at(j, 0) for j in range(nv + 1)]; piping([p + Vector((0, -.0015, 0)) for p in edge[4:]])
        # the facing in front, stuffed a little, nailed round
        zs = [BASE + (.6449 - BASE) * (1 - (1 - k / 34) ** 1.7) for k in range(35)]; inn = [p for p in Q if p[0] <= 1.0 or p[1] > .64]; top = max(range(nv + 1), key=lambda j: Q[j][1])
        def xat(z, side):
            L = Q[:top + 1] if side < 0 else Q[top:][::-1]
            for a, b in zip(L, L[1:]):
                if a[1] <= z <= b[1]: return a[0] + (b[0] - a[0]) * (z - a[1]) / max(1e-9, b[1] - a[1])
            return L[0][0] if z < L[0][1] else L[-1][0]
        P = []; m = 12
        for z in zs:
            a, b = xat(z, -1), xat(z, 1); row = []
            for i in range(m + 1):
                u = i / m; w = b - a; x = a + w * u; r = min(u * w, (1 - u) * w, (.645 - z) * 1.2 + .004); bulge = .016 * (1 - math.exp(-r / .022)); row.append((s * x, F - .001 - bulge + .003 * N(x * 9, z * 9, s), z))
            P.append(row)
        lay("facing", P, (.232, .52), hide, s < 0, lambda i, j: ((abs(P[j][i][0]) - .897) / .232, (zs[j] - BASE) / .52), kind="facing", side=s, inner=lambda p: (p.x, 0, p.z))
        ln = [(p[0], p[2]) for p in ([(abs(P[j][0][0]), 0, zs[j]) for j in range(1, 35)] + [(abs(P[j][m][0]), 0, zs[j]) for j in range(33, 0, -1)])]; c = K.inset(ln, .012); c = [(max(min(x, 1.12), .905), z) for x, z in c]; go = 0; step = .0235
        for a, b in zip(c, c[1:]):
            q = math.hypot(b[0] - a[0], b[1] - a[1]); u = 0
            while go + (q - u) >= step: u += step - go; go = 0; k = u / q; x, z = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k; rnd.random() > .035 and nail((s * x, F - .0072, z), (0, -1, 0))
            go += q - u
TU, ROWS = 1.80 / 6, [.70, .555]
BUT = [(-.90 + TU * (i + .5), ROWS[0]) for i in range(6)] + [(-.90 + TU * i, ROWS[1]) for i in range(1, 6)]
def folds(x, z):
    """How near the nearest fold (x along the back, z up it) and the nearest button."""
    E = []
    for i in range(6):
        c = -.90 + TU * (i + .5); E.append((c, ROWS[0], c + .012 * (-1) ** i, .90)) # up over the roll
        for q in (-1, 1): E.append((c, ROWS[0], c + q * TU / 2, ROWS[1]))
        if i: E.append((c - TU / 2, ROWS[1], c - TU / 2, .28)) # down behind the seats
    d = 9 * np.ones_like(x)
    for a, b, c_, e in E: vx, vz = c_ - a, e - b; t = np.clip(((x - a) * vx + (z - b) * vz) / (vx * vx + vz * vz), 0, 1); d = np.minimum(d, np.hypot(x - a - vx * t, z - b - vz * t))
    r = 9 * np.ones_like(x)
    for a, b in BUT: r = np.minimum(r, np.hypot(x - a, z - b))
    return d, r
def back():
    nu, nv = 150, 50; Q = [spline(BACK, j / nv) for j in range(nv + 1)]; t, l = along([(a, b, 0) for a, b in Q]); X = np.linspace(-W, W, nu + 1); Z = np.array([.29 + l * k for k in t]); gx, gz = np.meshgrid(X, Z); d, r = folds(gx, gz); on = st(1.0, .93, np.abs(gx)) * st(.95, .80, gz - .0)
    puff = .030 * (1 - np.exp(-d / .034)) * on - .010 * np.exp(-(r / .020) ** 2) * on; P = []
    for j in range(nv + 1):
        y, z = Q[j]; a, b = Q[max(j - 1, 0)], Q[min(j + 1, nv)]; ny, nz_ = -(b[1] - a[1]), (b[0] - a[0]); q = math.hypot(ny, nz_); ny, nz_ = ny / q, nz_ / q; row = []
        for i in range(nu + 1): x = X[i]; e = max(0, (abs(x) - .97) / .03); h = puff[j, i] - .012 * e ** 2 + .0035 * N(x * 5, z * 6, 4) - .010 * bump(x + .30, .3) * bump(z - .80, .1); row.append(Vector((x, y + ny * h, z + nz_ * h)))
        P.append(row)
    lay("back", P, (2 * W, l), hide, False, lambda i, j: (i / nu, t[j]), kind="back", inner=lambda p: (p.x, .33, min(p.z, .78))); at = lambda x, z: P[min(range(nv + 1), key=lambda j: abs(Z[j] - z))][min(nu, max(0, round((x + W) / (2 * W) * nu)))]
    for x, z in BUT: # covered buttons, drawn in deep; one hangs by its thread
        p = at(x, z); low = (x, z) == BUT[8]; n = Vector((.25 if low else 0, -1, .32 + (-.5 if low else 0))).normalized(); a = n.orthogonal().normalized(); b = n.cross(a); p = p + n * (.012 if low else .004) + Vector((0, 0, -.007 if low else 0)); R = [[p + (a * math.cos(TAU * i / 14) + b * math.sin(TAU * i / 14)) * q + n * h for i in range(15)] for q, h in ((.0105, -.006), (.0118, -.001), (.0108, .0024), (.0065, .0048), (0, .0055))]
        lay("button", R, (.03, .03), hide, False, lambda i, j: (.5 + .5 * (1 - j / 4) * math.cos(TAU * i / 14), .5 + .5 * (1 - j / 4) * math.sin(TAU * i / 14)), kind="button", inner=lambda p: (p.x, 1, p.z)); T.merge(S.L[-1])
    for s in (-1, 1): # its ends, piped; and the leather behind
        zs = np.linspace(.40, .846, 22); pr = lambda z, front: float(np.interp(z, *(([q[1] for q in BACK[:9]], [q[0] for q in BACK[:9]]) if front else ([q[1] for q in BACK[8:]][::-1], [q[0] for q in BACK[8:]][::-1]))))
        R = [[(s * (W - .010 + .012 * math.sin(math.pi * i / 6) ** .5), pr(z, 1) + (pr(z, 0) - pr(z, 1)) * i / 6, z) for i in range(7)] for z in zs]; lay("end", R, (.26, .45), hide, s < 0, lambda i, j: ((R[j][i][1] - .16) / .28, (R[j][i][2] - .40) / .46), kind="facing", side=s * 2, inner=lambda p: (0, p.y, p.z))
        piping([P[j][0 if s < 0 else nu] + Vector((s * .002, 0, 0)) for j in range(12, nv + 1, 1)])
    R = [[(x, .426 + .004 * N(x * 2, z * 3, 9) - .006 * (1 - bump(z - .4, .35)), z) for x in np.linspace(-1.075, 1.075, 13)] for z in np.linspace(BASE, .665, 8)]; lay("behind", R, (2.15, .54), hide, True, scale=.38, kind="plain", inner=lambda p: (p.x, 0, p.z))
def seats():
    for k in range(3):
        cx = (k - 1) * .6075 + (.002, -.003, .004)[k]; hw, y0, y1 = .3025, -.438 - (.0, .012, -.004)[k], .215; hd = (y1 - y0) / 2; turn = (.006, -.011, .008)[k]; sag = (.052, .040, .026)[k]; n = 46; z0 = .278; rc = .055
        def rim(a, b): # (a square with its corners rounded)
            x, y = a * hw, b * hd; qx, qy = max(0, abs(x) - (hw - rc)), max(0, abs(y) - (hd - rc)); q = max(qx, qy); r = math.hypot(qx, qy)
            if qx > 0 and qy > 0: x, y = math.copysign(hw - rc + qx * q / r, x), math.copysign(hd - rc + qy * q / r, y)
            return x, y
        put = lambda x, y, z: Vector((cx + x * math.cos(turn) - y * math.sin(turn), (y0 + y1) / 2 + x * math.sin(turn) + y * math.cos(turn), z))
        e = lambda i: (lambda q: math.copysign(1 - (1 - abs(q)) ** 1.25, q))(2 * i / n - 1)
        def top(i, j):
            a, b = e(i), e(j); x, y = rim(a, b); ed = min(1 - abs(a), 1 - abs(b)); cr = (1 - abs(a) ** 3.2) ** .5 * (1 - abs(b) ** 3.2) ** .5; hollow = math.exp(-((a - .06 * (k - 1)) ** 2 / .42 + (b + .12) ** 2 / .5)); r = math.hypot(a, b + .1); th = math.atan2(b + .1, a)
            z = .394 + .060 * cr - sag * hollow + .0065 * N(x * 6, y * 6, k * 5) - (.007 + .004 * N(a * 3, k, 2)) * bump(b + 1, .2) * bump(a - .1 * k, .6) + .0022 * N(a * 9, b * 1.5, k + 8) * bump(b + 1, .35)
            z += .0056 * math.sin(th * 13 + 4 * N(a * 2, b * 2, k)) * math.exp(-((r - .72) / .22) ** 2) * min(1, ed * 9) * (.4 + .9 * abs(N(th * 2, k, 3))) # (folds that run from the hollow to the seam)
            return put(x, y, z)
        P = [[top(i, j) for i in range(n + 1)] for j in range(n + 1)]; us = [(e(i) + 1) / 2 for i in range(n + 1)]; lay("seat", P, (2 * hw, 2 * hd), hide, False, lambda i, j: (us[i], us[j]), kind="seat", side=k, inner=lambda p: (p.x, p.y, -1))
        ring = [P[0][i] for i in range(n + 1)] + [P[j][n] for j in range(1, n + 1)] + [P[n][i] for i in range(n - 1, -1, -1)] + [P[j][0] for j in range(n - 1, -1, -1)]; ring = ring[::2] + [ring[0]]; t, l = along(ring); c = put(0, 0, 0)
        def side(q, i): p = ring[i]; o_ = Vector((p.x - c.x, p.y - c.y, 0)).normalized(); bul = (.016 + .006 * N(t[i] * 9, 1, k)) * math.sin(math.pi * min(1, q * 1.02)) ** .7 + .0035 * N(t[i] * 30, q * 3, k) * math.sin(math.pi * q); return Vector((p.x + o_.x * bul, p.y + o_.y * bul, p.z + (z0 - p.z) * q))
        R = [[side(q / 8, i) for i in range(len(ring))] for q in range(9)]; lay("boxing", R, (l, .125), hide, True, lambda i, j: (t[i], j / 8), kind="boxing", side=k, inner=lambda p: (c.x, c.y, p.z))
        out = lambda p: p + Vector((p.x - c.x, p.y - c.y, 0)).normalized() * .0025; piping([out(p) for p in ring]); fr = [i for i, p in enumerate(ring) if p.y < y0 + .25]; L = sorted(fr, key=lambda i: (ring[i].x)); L = [i for i in range(len(ring) - 12, len(ring) - 1)] + [i for i in range(0, 36)]; piping([out(side(1, i)) + Vector((0, 0, .003)) for i in L])
def rail():
    nu, nv = 60, 10; f = lambda x, z: F + .016 - .007 * math.sin(math.pi * min(1, max(0, (z - BASE) / .16))) - .004 * N(x * 4, z * 5, 1); P = [[(x, f(x, z), z) for x in np.linspace(-.925, .925, nu + 1)] for z in np.linspace(BASE, .292, nv + 1)]; lay("rail", P, (1.85, .167), hide, False, kind="rail", inner=lambda p: (p.x, 0, p.z))
    P = [[(x, F + .016 + (y * .6), .292 - .002 * y) for x in (-.925, -.3, .3, .925)] for y in (0, .3, 1.0)]; lay("deck", P, (1.85, .64), hide, False, scale=.2, kind="plain", inner=lambda p: (p.x, p.y, 0)) # (the deck under the seats)
    P = [[(x, y, BASE + .001) for x in (-1.074, 0, 1.074)] for y in (F + .012, .424)]; lay("under", P, (2.1, .8), hide, True, scale=.1, kind="plain", inner=lambda p: (p.x, p.y, 1))
    x = -.905
    while x < .91: rnd.random() > .04 and nail((x, f(x, BASE + .013) - .0008, BASE + .013 + rr(-.0006, .0006)), (0, -1, 0)); x += .0245
    for s in (-1, 1): # and along the sides' foot
        y = F + .03
        while y < .41: nail((s * 1.0785, y, BASE + .013), (s, 0, 0)); y += .036
FOOT = [(0, 0), (.021, 0), (.0245, .003), (.0265, .010), (.034, .022), (.0415, .040), (.0435, .056), (.040, .072), (.031, .084), (.0265, .088), (.028, .092), (.0335, .096), (.036, .102), (.036, .110), (.032, .115), (.030, .128)]
def feet():
    g = S.lay(.27, .16, wood)
    for x, y in ((-.99, -.345), (.99, -.345), (-.99, .345), (.99, .345)):
        n = 24; Q = [spline(FOOT, j / 34) for j in range(35)]; a0 = rr(0, 6); o = T.cut("foot", [[(x + r * math.cos(TAU * i / n + a0), y + r * math.sin(TAU * i / n + a0), max(0, z)) for i in range(n + 1)] for r, z in Q], S, g, (.27, .16)); S.L.append(T.merge(o))

# ---- what it is covered with -------------------------------------------------
def cells(u, v, size, seed=0):
    """Broken into plates: how far (0..1 of a plate) to the nearest crack, and which plate."""
    r = np.random.default_rng(seed).random((2, 256, 256)).astype(np.float32); x, y = u / size, v / size; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a = np.full(u.shape, 9., np.float32); b = a.copy()
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1): p, q = (j + dj) % 256, (i + di) % 256; d = np.hypot(i + di + r[0][p, q] - x, j + dj + r[1][p, q] - y); b = np.where(d < a, a, np.minimum(b, d)); a = np.minimum(a, d)
    return b - a
def web(u, v, size, seed, wide):
    """A net of cracks that wander, wide of that many metres, open in some places and shut in others."""
    q = .5 * size; uu, vv = u + q * (nz(u, v, size * 2.2, seed + 1) - .5) * 1.6, v + q * (nz(u, v, size * 2.2, seed + 2) - .5) * 1.6; d = cells(uu, vv, size, seed) * size * .5; w = wide * (.35 + 1.3 * nz(u, v, size * 3, seed + 3)); return st(w, w * .35, d)
def scars(u, v, w, h, n, seed, long=.09, wide=.0007):
    """Scratches, each its own way."""
    rg = np.random.default_rng(seed); out = np.zeros_like(u)
    for _ in range(n):
        a, b, l, t, c = rg.random() * w, rg.random() * h, long * (.2 + rg.random()), rg.random() * math.pi, (rg.random() - .5) * 6; x, y = u - a, v - b; p, q = x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t); q = q - c * p * p; ww = wide * (.5 + rg.random()); out = np.maximum(out, st(ww, ww * .3, np.abs(q)) * st(l / 2, l / 2 * .5, np.abs(p)) * (.3 + .7 * rg.random()))
    return out
def hide(u, v, w, h, g, kind, by=1.0, side=0):
    U, V = u / by, v / by; w, h = w / by, h / by; seed = {"arm": 100, "facing": 140, "back": 180, "seat": 220, "boxing": 260, "rail": 300, "button": 340, "plain": 380}[kind] + 9 * side; a, b = U / w, V / h; k0 = lambda *q: np.zeros_like(U)
    s, hh = shade("brown_leather", U + side * .37, V + seed * .013, .46); low, mid, fine = nz(U, V, .30, seed), nz(U, V, .06, seed + 1), nz(U, V, .012, seed + 2, 3)
    rub, flex, grease, dr, th, extra, pale = k0(), k0(), k0(), k0(), k0(), k0(), k0(); e = np.minimum(np.minimum(U, w - U), np.minimum(V, h - V))
    seam = lambda d, al, f=1.0: stitch(d, al, .0036, .00062)
    if kind == "seat":
        rub = np.exp(-(((a - .5) / .30) ** 2 + ((b - .40) / .33) ** 2)) * .75 + .9 * st(.17, .02, b) * st(0, .12, a) * st(1, .88, a); flex = .35 + .75 * st(.42, .04, b) + .4 * st(.10, .03, np.minimum(a, 1 - a)); grease = np.exp(-(((a - .5) / .2) ** 2 + ((b - .45) / .2) ** 2)) * .5; extra = st(.055, .0, e) * .5
    elif kind == "boxing": rub = np.exp(-((b - .25) / .3) ** 2) * .55; flex = .35 + .6 * st(.45, .05, b)
    elif kind == "arm": c = np.exp(-((b - .40) / .13) ** 2); rub = c * (.35 + .75 * st(.75, .15, a)); flex = .25 + .8 * c; grease = c * st(.34, .05, a) * 1.0 + .5 * np.exp(-(((a - .5) / .16) ** 2 + ((b - .38) / .07) ** 2))
    elif kind == "back": rub = .85 * np.exp(-((V - .55) / .055) ** 2) + .35 * nz(U, V, .2, seed + 5) * st(.2, .4, V); flex = .25 + .8 * np.exp(-((V - .54) / .09) ** 2); grease = np.exp(-((V - .47) / .07) ** 2) * st(.45, .7, nz(U, V * .3, .5, seed + 6))
    elif kind in ("facing", "rail"): rub = .95 * st(.026, .0, e) + .4 * st(.55, .8, nz(U, V, .10, seed + 5)); flex = .25; 
    elif kind == "button": rub = .8 * np.exp(-(np.hypot(a - .5, b - .5) / .25) ** 2) + .2
    if kind == "button": s = s * .6 + .4
    # the dye: brown, unevenly taken, gone dry and reddish where the light came to it
    c = np.float32([.122, .055, .027]) * ((.42 + .58 * s) * (.60 + .55 * low + .32 * mid))[..., None]; c = mix(c, c * np.float32([1.22, .96, .72]), st(.45, .75, nz(U, V, .22, seed + 7)) * .7)
    worn = np.clip(rub * (.35 + 1.05 * nz(U, V, .11, seed + 8)) + .25 * (fine - .5) * rub, 0, 1); c = mix(c, np.float32([.290, .165, .088]) * (.55 + .45 * s)[..., None], .80 * worn); c = mix(c, c * np.float32([.46, .42, .42]), np.clip(grease * (.3 + .9 * mid), 0, .8))
    # it cracks where it bends: fine nets first, then the plates let go and the raw hide shows
    fx = np.clip(flex * (.30 + 1.25 * nz(U, V, .09, seed + 9)), 0, 1); net = web(U, V, .0052, seed + 20, .00050) * st(.34, .66, fx); wide = web(U * 1.0, V * 1.35, .017, seed + 24, .0010) * st(.52, .84, fx); pl = cells(U + .002 * nz(U, V, .01, seed + 3), V + .002 * nz(U, V, .01, seed + 4), .0052, seed + 20); gone = st(.67, .80, fx * (.40 + .75 * nz(U, V, .016, seed + 28, 3))) * st(.06, .16, pl + .25 * (fine - .5))
    crack = np.maximum(net * .55, wide); c = mix(c, np.float32([.060, .032, .019]), np.maximum(net * .42, wide * .75)); lip = np.clip(web(U, V * 1.35, .017, seed + 24, .0026) * st(.52, .84, fx) - wide, 0, 1); c = mix(c, np.float32([.44, .30, .185]) * (.6 + .5 * fine)[..., None], .42 * lip + .62 * gone)
    sc = scars(U, V, w, h, {"seat": 26, "arm": 26, "rail": 26, "back": 18, "facing": 12}.get(kind, 0), seed + 40); c = mix(c, np.float32([.40, .25, .14]), sc * .55)
    # the folds sewing and sitting left
    if kind == "seat": rx, ry = a - .5, b - .55; fa, fb = np.arctan2(ry, rx) * .30, np.hypot(rx, ry) * .55; fs = .055
    elif kind == "boxing": fa, fb, fs = U + .5 * V, V * .35, .050
    elif kind == "arm": fa, fb, fs = U + .25 * V, V * .22, .060
    else: fa, fb, fs = U, V * .4, .090
    fold = np.abs(2 * nz(fa, fb, fs, seed + 11, 3) - 1); fold = np.exp(-(fold / .040) ** 2) * st(.42, .72, nz(U, V, .13, seed + 12)) * dict(seat=.8, boxing=.7, arm=.8, back=.45).get(kind, .12); c = c * (1 - .30 * fold)[..., None]
    ht = .00026 * hh - .00040 * net - .0011 * wide + .0004 * lip - .0007 * gone - .0011 * fold - .0003 * sc
    # seams: two rows of stitches either side of the piping
    if kind in ("seat", "boxing", "facing", "end"):
        d = np.minimum(V, h - V) if kind == "boxing" else e; q = V if kind == "boxing" else np.where(np.minimum(U, w - U) < np.minimum(V, h - V), V, U); al = U if kind == "boxing" else q; t1, p1 = seam(d - .0075, al); th, dr = t1, p1; pk = np.exp(-(d / .010) ** 2) * (.5 + .5 * np.sin(al * TAU / .013 + 6 * nz(U, V, .05, seed + 13))); ht = ht - .0008 * pk; c = c * (1 - .18 * pk)[..., None]
    if kind == "arm": th, dr = seam(U - .010, V)
    if kind == "back":
        x, z = U - W, .29 + V; d, r = folds(x, z); on = st(.94, .91, np.abs(x)) * st(.92, .86, z); f = np.exp(-(d / .0042) ** 2) * on; c = c * (1 - .72 * f - .30 * np.exp(-d / .018) * on)[..., None]; ht = ht - .0040 * np.exp(-(d / .0060) ** 2) * on; tug = np.exp(-(r / .035) ** 2) * on; ang = 0
        for bx, bz in BUT: m = np.exp(-(np.hypot(x - bx, z - bz) / .035) ** 2); ang = ang + m * np.sin(np.arctan2(z - bz, x - bx) * 11 + bx * 9)
        ht = ht + .0014 * ang; c = c * (1 - .12 * np.clip(-ang, 0, 1))[..., None]; pale = .5 * np.exp(-((d - .045) / .02) ** 2) * on * st(.4, .7, mid); c = mix(c, c * 1.45, pale)
    if kind == "seat" and side == 1: # torn once by the front edge, an L, and sewn up again with waxed thread
        for (x0, y0), (x1, y1) in (((.190, .118), (.262, .205)), ((.262, .205), (.345, .190))):
            vx, vy = x1 - x0, y1 - y0; l = math.hypot(vx, vy); vx, vy = vx / l, vy / l; p = (U - x0) * vx + (V - y0) * vy; q = -(U - x0) * vy + (V - y0) * vx + .0014 * (nz(U, V, .014, 501) - .5) * 2; ins = st(-.004, .002, p) * st(l + .004, l - .002, p); gap = st(.0013, .0005, np.abs(q)) * ins; curl = np.exp(-((np.abs(q) - .0030) / .0022) ** 2) * ins; c = mix(c, (.030, .017, .011), gap * .95); c = mix(c, np.float32([.47, .325, .205]), curl * .55); ht = ht - .0016 * gap + .0011 * curl
            m = p / .0095; i = np.floor(m); fr = m - i - .5; j = np.random.default_rng(77).random(64)[i.astype(int) % 64]; ys = q - .0008 * (j - .5) * 4; half = .0062 + .0022 * j; thr = st(.0011, .0006, np.abs((fr - ys * 34 * (.7 + .5 * j)) * .0095)) * st(half, half - .0008, np.abs(ys)) * ins; hole = st(.0013, .0006, np.hypot((fr - np.sign(ys) * half * 34 * (.7 + .5 * j)) * .0095, np.abs(ys) - half)) * ins
            c = mix(c, np.float32([.52, .43, .28]) * (.75 + .4 * fine)[..., None], thr * .95); c = mix(c, (.02, .012, .008), hole * .9); ht = ht + .0011 * thr - .0007 * hole; dr = np.maximum(dr, .4 * np.exp(-((np.abs(q) - half) / .003) ** 2) * ins)
    if kind == "arm" and side == 1: # a patch glued and sewn over a burn, of another hide
        x, y = np.abs(U - .20) - .033, np.abs(V - .43) - .027; q = np.maximum(x, y) + .003 * (nz(U, V, .03, 511) - .5) * 2; q = np.maximum(q, (x + y) * .707 + .006); inn = st(.0005, -.0005, q); s2, h2 = shade("brown_leather", V, U, .30); c = mix(c, np.float32([.225, .125, .062]) * ((.35 + .65 * s2) * (.75 + .4 * mid))[..., None], inn); t2, p2 = stitch(q + .0042, np.where(x > y, V, U), .0052, .0008); th, dr = np.maximum(th * (1 - inn), t2), np.maximum(dr * (1 - inn), p2 * inn); ht = ht * (1 - .5 * inn) + .0013 * inn; c = c * (1 - .5 * np.exp(-((q - .0012) / .0016) ** 2) * (1 - inn))[..., None]; crack = crack * (1 - inn)
    if kind == "arm" and side == -1: d = np.hypot(U - .33, V - .455) + .0012 * (mid - .5); ring = st(.0030, .0008, np.abs(d - .038)) * st(.35, .6, nz(U, V, .05, 521)); c = mix(c, (.045, .022, .012), ring * .6) # (a wet glass)
    c = mix(c * (1 - .30 * dr)[..., None], np.float32([.43, .30, .155]) * (.7 + .5 * fine)[..., None], th * .85); ht = ht - .0008 * dr + .0004 * th
    dust = st(.42, .15, g["ao"]); c = mix(c, (.095, .072, .052), .42 * dust * mid * 1.4) if kind not in ("plain",) else c * .55
    if kind in ("rail", "facing", "arm"): low_ = g["pos"][..., 2] - .06; kick = st(.30, .13, low_ + .05 * (mid - .5)) * (.35 + .8 * nz(U, V, .025, seed + 14)); c = mix(c, (.20, .145, .095), .38 * kick); c = mix(c, (.050, .032, .022), .5 * st(.62, .8, nz(U, V, .018, seed + 15)) * kick)
    ro = np.clip(.56 + .16 * (s - 1) * -1 - .13 * worn - .16 * np.clip(grease, 0, 1) + .22 * np.maximum(crack, gone) + .10 * (mid - .5) + .15 * dust, .28, .95); return c, ro, ht
def cordy(u, v, w, h, g, by=1): c = np.float32([.175, .085, .040]) * (.55 + .8 * nz(u, v, .02, 600))[..., None]; k = st(.55, .75, nz(u, v * .7, .008, 601)); c = mix(c, (.36, .23, .13), .55 * k); return c, .55 + .2 * k, .0002 * k
def nailhead(u, v, w, h, g, by=1): m = nz(u, v, .012, 610); c = np.float32([.33, .215, .085]) * (.5 + .8 * m)[..., None]; k = st(.5, .72, nz(u, v, .006, 611)); return mix(c, (.105, .060, .026), .75 * k), .34 + .4 * k, 0 * u
def wood(u, v, w, h, g, by=1):
    s, hh = shade("oak_veneer_01", v, u, .5); m = nz(u, v, .03, 620); c = np.float32([.115, .052, .024]) * ((.35 + .7 * s) * (.6 + .8 * m))[..., None]; k = np.exp(-((v / h - .56) / .10) ** 2) * st(.35, .6, nz(u, v, .012, 621)); c = mix(c, (.36, .215, .11), .7 * k); f = st(.35, .05, v / h) * nz(u, v, .01, 622); return mix(c, (.17, .125, .085), .6 * f), .42 + .3 * k + .3 * f, .0002 * hh - .0004 * k

if __name__ == "__main__":
    for turn in (0, 1):
        rnd.seed(41); small(); arms(); back(); seats(); rail(); feet()
        if not turn: [D.objects.remove(o) for o in list(D.objects)]; S.plan()
    o = K.join("furn sofa", S.L, 180); o.data.transform(PLACE); o.data.update(); print("sofa", K.tris(o), "triangles", flush=True); v = np.empty(3 * len(o.data.vertices)); o.data.vertices.foreach_get("co", v); o.data.calc_loop_triangles(); t = np.empty(3 * len(o.data.loop_triangles), np.int32); o.data.loop_triangles.foreach_get("vertices", t)
    json.dump({"sofa": [[round(q, 5) for q in v.tolist()], t.tolist()]}, open(K.OUT + "/sofa.json", "w")); fl = K.mesh("floor", [(1, 4, .0605), (5, 4, .0605), (5, 9, .0605), (1, 9, .0605)], [(0, 1, 2, 3)])
    if "shape" not in sys.argv: T.paint(S, o, SIZE)
    m = D.materials.new("furn-sofa"); m.use_nodes = True; o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
    bpy.ops.wm.save_as_mainfile(filepath=K.OUT + "/sofa.blend")
    if LOOK:
        import lookat; lookat.wear(o, "furn-sofa"); lookat.board("sofa", [((1.6, 5.4, 1.45), (3.4, 6.7, .45), 38), ((1.9, 7.9, 1.2), (3.3, 7.0, .5), 38), ((2.35, 6.4, 1.05), (3.15, 6.75, .48), 50), ((2.5, 6.0, .85), (3.2, 5.7, .55), 50)], (2.0, 5.5, 2.4))
