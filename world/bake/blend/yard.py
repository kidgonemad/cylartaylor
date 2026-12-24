# What stands about the house outside, of wood and iron, in the place's own
# metres: the pole fence along the track and the crossing sign ("fence"), the
# rain barrel, the woodpile under its lean-to, the chopping block and what fell
# round it ("things"). All of it wears one sheet (yardsheet.py), every piece its
# own patch of it, and carries its shade, damp, moss and wear at its corners.
#   python yardsheet.py ...; python yard.py [0: pictures only]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K; from kit import *
import random
from mathutils import noise as N
LOOK = len(sys.argv) > 1; K.start(8); R = random.Random(11); rr = R.uniform; pi = math.pi; M = 2.4
fbm = lambda p, s=1.0, o=3: N.fractal(Vector(p) / s, 1.0, 2.0, o)
lerp = lambda a, b, t: a + (b - a) * t
CELL = dict(grey=(0, 0, .85, 2.4), iron=(.85, 0, .15, 2.4), brown=(1.0, 0, .45, 1.15), split=(1.45, 0, .45, 1.15), bark=(1.9, 0, .5, 1.15))
ENDS = [(1.0, 1.66, .70)] + [(x, y, .33) for x, y in ((1.71, 1.67), (2.05, 1.67), (1.71, 2.03), (2.05, 2.03))]
BOARD = dict(RAILROAD=(1.0, 1.16), CROSSING=(1.0, 1.41))
P = lambda x, y, z: Vector((x, -z, y)) # (the page's place, in Blender's)

class Made:
    """Corners, faces, where on the sheet each corner of a face lies, and its tone."""
    def __init__(s): s.V, s.F, s.U, s.T = [], [], [], []
    def add(s, V, F, U, T): n = len(s.V); s.V += [tuple(v) for v in V]; s.F += [tuple(n + i for i in f) for f in F]; s.U += U; s.T += T # (U, T: a list for each face)
def spot(cell, w, h):
    """A free corner of a patch w by h metres in a cell, and how much it must be drawn together to fit."""
    x, y, a, b = CELL[cell]; k = min(1, (a - .016) / w, (b - .016) / h); return x + .008 + rr(0, max(0, a - .016 - w * k)), y + .008 + rr(0, max(0, b - .016 - h * k)), k
def tone(v, warm=0.0, jit=.18): q = v * rr(1 - jit, 1 + jit); return (q * (1 + warm), q, q * (1 - warm))
def pole(G, a, b, r0, r1, cell="grey", n=10, step=.17, wild=.10, bow=.02, col=(1, 1, 1), end=None, ends=True, flat=None, k=1.0, cap=.0, endcol=None):
    """A round or split pole: never straight, never round, thinner at one end; sawn or broken ends. flat: (angle, how deep) of a face hewn off."""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; d.normalize(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((1, 0, 0))).normalized(); v = d.cross(u); s = rr(0, 900); m = max(2, round(L / step)); W = 2 * pi * max(r0, r1); per = 1 if W < .42 or cell == "grey" and W < .8 else math.ceil(W / .42)
    bu, bv = rr(-bow, bow) * L, rr(-bow, bow) * L; tw = rr(-.5, .5); V = []; 
    for i in range(m + 1):
        t = i / m; r = lerp(r0, r1, t); c = a + d * (L * t) + u * (bu * math.sin(pi * t) + .012 * fbm((t * L, s, 0), .7)) + v * (bv * math.sin(pi * t) + .012 * fbm((t * L, s, 9), .7))
        for j in range(n):
            w = 2 * pi * j / n + tw * t; q = r * (1 + wild * fbm((math.cos(w) * .5 + s, math.sin(w) * .5, t * L * 1.3), .5, 4) * 1.6); e = u * math.cos(w) * q + v * math.sin(w) * q
            if flat: f = Vector((math.cos(flat[0]) , math.sin(flat[0]))); g = e.dot(u) * f.x + e.dot(v) * f.y; over = g - r * (1 - flat[1]); e -= (u * f.x + v * f.y) * max(0, over)
            V.append(c + e)
    F, U, T = [], [], []; O = [spot(cell, W / per * k, L * k) for _ in range(per)]
    for i in range(m):
        for j in range(n):
            F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)); p = j * per // n; x, y, q = O[p]; f0, f1 = j / n * per - p, (j + 1) / n * per - p; h0, h1 = i / m * L * k * q, (i + 1) / m * L * k * q; wd = W / per * k * q
            U.append([((x + z * wd) / M, (y + h) / M) for z, h in ((f0, h0), (f1, h0), (f1, h1), (f0, h1))]); T.append([col] * 4)
    if ends:
        for i, sg, r in ((0, -1, r0), (m, 1, r1)):
            E = ENDS[0] if r > .2 else R.choice(ENDS[1:]); cx, cy, D_ = E; ring = V[i * n:(i + 1) * n]; c = sum(ring, Vector()) / n; tr = rr(0, 2 * pi); lift = d * sg * cap * r; big = max((q - c).length for q in ring); z = len(V)
            V += [c + (q - c) * .96 + d * sg * .004 * (r / .08) ** .5 for q in ring] + [c + d * sg * .004 + lift]; uv = lambda q: ((cx + D_ / 2 + (((q - c).dot(u) * math.cos(tr) + (q - c).dot(v) * math.sin(tr)) / big) * D_ * .452) / M, (cy + D_ / 2 + ((-(q - c).dot(u) * math.sin(tr) + (q - c).dot(v) * math.cos(tr)) / big) * D_ * .452) / M); ec = endcol or col
            for j in range(n):
                j2 = (j + 1) % n
                for f in ((i * n + j, i * n + j2, z + j2, z + j), (z + j, z + j2, z + n)): F.append(f if sg > 0 else f[::-1]); U.append([uv(V[q]) for q in F[-1]]); T.append([ec] * len(f))
    G.add(V, F, U, T)
def slab(G, C_, ax, len_, wid, thk, cell="grey", col=(1, 1, 1), n=6, bev=.004, wear=None, cup=.0, endk=.7, uvf=None, wob=.0025):
    """A board: C_ its middle, ax = (along, across, out); rounded edges, a little cupped, sagged and wandering."""
    A, B, O = [Vector(q).normalized() for q in ax]; w, t = wid / 2, thk / 2; s = rr(0, 900); S = []
    for x, y in ((w, t), (-w, t), (-w, -t), (w, -t)):
        sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1); e = [(x - sx * bev, y), (x, y - sy * bev)]; S += e if sx * sy < 0 else e[::-1]
    S = S[1:] + S[:1] if False else S; q = len(S); V = []; run = [0]
    for i in range(q): a, b = S[i], S[(i + 1) % q]; run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for i in range(n + 1):
        h = (i / n - .5) * len_
        for x, y in S: p = Vector(C_) + A * (h + (.004 * fbm((x * 20, s, h > 0), .5) if i in (0, n) else 0)) + B * (x + wob * fbm((h, s, 1 if x > 0 else 7), .4)) + O * (y + cup * ((x / w) ** 2 - .5) * wid + wob * fbm((h, s, 20), .6)); V.append(wear(p) if wear else p)
    F, U, T = [], [], []; x0, y0, k = spot(cell, run[-1], len_)
    for i in range(n):
        for j in range(q):
            F.append((i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j)); h0, h1 = i / n * len_ * k, (i + 1) / n * len_ * k
            U.append([((x0 + a * k) / M, (y0 + b) / M) for a, b in ((run[j], h0), (run[j + 1], h0), (run[j + 1], h1), (run[j], h1))]); T.append([col] * 4)
    ex, ey, ed = R.choice(ENDS[1:]); ox, oy = rr(-.05, .05), rr(.0, .07)
    for i, sg in ((0, -1), (n, 1)):
        f = tuple(i * q + j for j in range(q)); F.append(f if sg > 0 else f[::-1]); U.append([((ex + ed / 2 + ox + (S[j % q][0]) * min(1, .2 / wid)) / M, (ey + ed / 2 + oy + S[j % q][1]) / M) for j in (range(q) if sg > 0 else range(q)[::-1])]); T.append([tuple(c * endk for c in col)] * q)
    if uvf:
        for k_, f in enumerate(F):
            r = uvf([V[i] for i in f])
            if r: U[k_] = r
    G.add(V, F, U, T)
def bead(G, p, r, d=(0, 0, 1), col=(1, 1, 1), n=7, tall=.55):
    """A nail's or bolt's head."""
    d = Vector(d).normalized(); u = d.cross(Vector((.3, .2, 1))).normalized(); v = d.cross(u); p = Vector(p); V = [p + (u * math.cos(2 * pi * j / n) + v * math.sin(2 * pi * j / n)) * r * q + d * r * h for q, h in ((1, 0), (.82, tall * .8)) for j in range(n)] + [p + d * r * tall]; x, y, k = spot("iron", r * 2, r * 2)
    F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)]; uv = lambda q: ((x + r + (q - p).dot(u)) / M, (y + r + (q - p).dot(v)) / M); G.add(V, F, [[uv(V[i]) for i in f] for f in F], [[col] * len(f) for f in F])
def band(G, C_, rad, y0, y1, thk=.0036, n=52, col=(1, 1, 1), cone=0.0):
    """An iron hoop lying close on a round thing that stands: rad(y) its outside there."""
    V, F, U = [], [], []; prof = [(y0, -.004), (y0, thk), ((y0 + y1) / 2, thk * 1.25), (y1, thk), (y1, -.004)]; x, yy, k = spot("iron", .10, 2.2); mm = len(prof); run = [0, .007, .007 + (y1 - y0) / 2, .007 + y1 - y0, .014 + y1 - y0]
    for j in range(n + 1): a = 2 * pi * j / n; V += [Vector(C_) + Vector((math.cos(a) * (rad(h) + o), math.sin(a) * (rad(h) + o), h)) for h, o in prof]
    for j in range(n):
        for i in range(mm - 1): F.append((j * mm + i, (j + 1) * mm + i, (j + 1) * mm + i + 1, j * mm + i + 1)); U.append([((x + run[a]) / M, (yy + b / n * 2.2 * k) / M) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))])
    G.add(V, F, U, [[col] * 4 for _ in F])
def bent(G, pts, r, col=(1, 1, 1), n=5):
    """Wire or thin rod through points."""
    pts = [Vector(p) for p in pts]; V, F, U = [], [], []; x, y, k = spot("iron", .05, 1.5); h = [0]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized(); u = d.cross(Vector((.21, .13, .97))).normalized(); v = d.cross(u); V += [p + (u * math.cos(2 * pi * j / n) + v * math.sin(2 * pi * j / n)) * r for j in range(n)]
        if i: h.append(h[-1] + (p - pts[i - 1]).length)
    for i in range(len(pts) - 1):
        for j in range(n): F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)); U.append([((x + a * .008) / M, (y + min(b * k, 2.2)) / M) for a, b in ((j, h[i]), (j + 1, h[i]), (j + 1, h[i + 1]), (j, h[i + 1]))])
    G.add(V, F, U, [[col] * 4 for _ in F])
def heap(name, G, angle=48):
    o = K.mesh(name, G.V, G.F); m = o.data; L = m.uv_layers.new(name="uv"); L.data.foreach_set("uv", np.array([q for f in G.U for q in f], np.float32).ravel()); a = m.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.array([(*q, 1) for f in G.T for q in f], np.float32).ravel())
    b = bmesh.new(); b.from_mesh(m); 
    bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(angle)); K.mod(o, "WEIGHTED_NORMAL", keep_sharp=True); return K.real(o)

# ---- the fence and the sign ----------------------------------------------------
def frac(x): return x - math.floor(x)
hash_ = lambda n: frac(math.sin(n * 127.1) * 43758.5453)
def fence():
    G = Made(); z = 7.7
    for a, b in ((-19, -1.1), (2.9, 20)): # (as yard.js has them: what is built round it stays where it is)
        n = round((b - a) / 2.5); at = lambda i: (a + (b - a) * i / n, z + math.sin(i * 2.1 + a) * .12)
        for i in range(n + 1):
            x, zz = at(i); top = 1.1 + hash_(i + a) * .16; X, Z = x + (hash_(i) - .5) * .12, zz + (hash_(i + 5) - .5) * .12; r = .062 + .018 * hash_(i * 7 + a)
            pole(G, P(x, -.12, zz), P(X, top, Z), r * 1.08, r * .96, n=12, step=.15, wild=.13, bow=.006, col=tone(1.0, .02), endcol=tone(.62, 0), cap=.12)
            if i == n: break
            x2, z2 = at(i + 1)
            for k, y in enumerate((.42, .72, 1.0)):
                d = (hash_(i * 3 + k) - .5) * .12; down = .3 + .08 * k if hash_(i * 5.7 + k * 1.9 + a) < .14 else 0; e = (hash_(i * 3 + k + 50) - .5) * .12 - down; q = .034 + .018 * hash_(i * 11 + k); over = .1 + .2 * hash_(i * 13 + k); flip = hash_(i * 17 + k) < .5
                p0, p1 = P(x - over, y + d, zz + .085 + .012 * k), P(x2 + .1 + .2 * hash_(i * 19 + k), y + e, z2 + .085 + .012 * k); r0, r1 = (q, q * .72) if flip else (q * .72, q)
                pole(G, p0, p1, r0 * 1.12, r1 * 1.12, n=9, step=.2, wild=.16, bow=.012, col=tone(1.06, .02), endcol=tone(.6), flat=(rr(0, 6.28), rr(.15, .5)) if hash_(i * 23 + k) < .55 else None)
                for w, y_, zf in ((x, y + d, zz), (x2, y + e, z2)): # (a spike at either post, wire where one has pulled out)
                    if down and w == x2: continue
                    bead(G, P(w + rr(-.012, .012), y_ + rr(-.01, .01), zf + .085 + .012 * k + .036), .007, (0, -1, 0), tone(.8), 6)
                if hash_(i * 29 + k) < .3:
                    c = P(x, y + d, zz + .045); pts = [c + Vector((math.sin(t) * .02 + rr(-.004, .004), math.cos(t) * .115, math.sin(t) * .062)) for t in [q * .5236 for q in range(13)]]; bent(G, pts, .0022, tone(.75))
    # the sign: a post that has split, two boards let into nothing but their bolts
    bx, bz = 0.0 - .9, 10.2 - 2.2; yb = 2.45
    def lean(p): p.x += .004 * math.sin(p.z * 2.1); return p
    slab(G, P(bx, 1.36, bz), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), 3.02, .105, .105, col=tone(.95, .02, .02), n=16, bev=.009, wear=lean, wob=.004, endk=.55)
    pole(G, P(bx, 2.868, bz), P(bx, 2.905, bz), .066, .03, n=8, step=.04, wild=.04, bow=0, col=(.62, .6, .56), ends=True) # (its top cut to throw the rain)
    for word, ang, zb in (("RAILROAD", -.6, bz - .087), ("CROSSING", .6, bz - .063)):
        A = Vector((-math.cos(ang), 0, -math.sin(ang))); O = Vector((0, 1, 0)); B = O.cross(A) * 1.0 # (as he reads it, coming from the house)
        A = Vector((-math.cos(ang), 0, math.sin(ang) * -1)); up = Vector((0, 0, 1)); B = (up - A * up.dot(A)).normalized(); c = P(bx, yb, zb); x0, y0 = BOARD[word]
        def face(vs):
            n_ = (vs[1] - vs[0]).cross(vs[2] - vs[0]).normalized()
            if abs(n_.dot(O)) < .8: return None
            sg = 1 if (sum(vs, Vector()) / len(vs) - c).dot(O) > 0 else -1; return [((x0 + .62 + (p - c).dot(A) * sg * .985) / M, (y0 + .12 + (p - c).dot(B) * .985) / M) for p in vs] if sg > 0 else None
        slab(G, c, (A, B, O), 1.22, .225, .022, col=tone(1.0, 0, .02), n=8, bev=.003, cup=.03, uvf=face, wob=.003)
    for dx, dy in ((.036, .031), (-.036, -.031)): c = P(bx + dx, yb + dy, bz - .0985); bead(G, c, .021, (0, 1, 0), tone(.55), 4, .12); bead(G, c + Vector((0, .002, 0)), .0125, (0, 1, 0), tone(.8), 8, .7); bead(G, P(bx + dx, yb + dy, bz + .053), .013, (0, -1, 0), tone(.7), 6, .6)
    return G

# ---- about the house ------------------------------------------------------------
def barrel(G, x, y, z):
    H0, NS = .84, 22; c = P(x, y, z); rad = lambda h: .283 + .052 * (1 - (2 * h / H0 - 1) ** 2); h1 = lambda i: frac(math.sin(i * 53.1 + 2) * 43758.5453)
    for k in range(NS):
        a0 = k / NS * 2 * pi; wide = 2 * pi / NS - .008; out = (h1(k) - .5) * .003; V = []; q = [(-.53, 0), (-.5, 1), (-.42, 1.06), (0, 1.09), (.42, 1.06), (.5, 1), (.53, 0)]; n = 9; col = tone(1.0, .02, .22); top = H0 - .006 * h1(k + 30)
        for i in range(n + 1):
            h = top * i / n
            for s, o in q: a = a0 + s * wide; r = rad(h) + out - .024 + .022 * o; V.append(c + Vector((math.sin(a) * r, -math.cos(a) * r, h)))
        F, U = [], []; m = len(q); run = [0, .024, .034, .07, .106, .116, .14]; ux, uy, kk = spot("brown", .14, H0)
        for i in range(n):
            for j in range(m - 1): F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)); U.append([((ux + run[p] * kk) / M, (uy + r_ / n * H0 * kk) / M) for p, r_ in ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))])
        for i in range(n - 1, n): F.append(((i + 1) * m, (i + 1) * m + m - 1, i * m + m - 1, i * m)); U.append([((ux + p * kk) / M, (uy + r_ / n * H0 * kk) / M) for p, r_ in ((0, i + 1), (.09, i + 1), (.09, i), (0, i))]) # (their inner face shows above the head)
        ex, ey, ed = ENDS[1 + k % 4]
        F.append(tuple(n * m + j for j in range(m))); U.append([((ex + .10 + run[j] * .7) / M, (ey + .16 + (0 if j in (0, m - 1) else .022)) / M) for j in range(m)])
        G.add(V, F, U, [[tuple(t * (.8 if len(f) > 4 else 1) for t in col)] * len(f) for f in F])
    for k in range(6): # its head, let in below the staves' ends: six boards cut to the round
        r = .268; a, b = (k - 3) * .0893 + .001, (k - 2) * .0893 - .001; w = lambda t: math.sqrt(max(0, r * r - t * t)); top = [(w(lerp(a, b, i / 6)), lerp(a, b, i / 6)) for i in range(7)] + [(-w(lerp(b, a, i / 6)), lerp(b, a, i / 6)) for i in range(7)]; h = .808 + rr(-.001, .001); V = [c + Vector((p, q_, h - d)) for d in (0, .02) for p, q_ in top]; m = len(top); ux, uy, kk = spot("brown", .09, .54); col = tone(.92, .02, .2)
        F = [tuple(range(m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]; uv = lambda v: ((ux + (v.y - c.y - a) * kk) / M, (uy + (v.x - c.x + .27) * kk + (c.z + h - v.z)) / M); G.add(V, F, [[uv(V[i]) for i in f] for f in F], [[col] * len(f) for f in F])
    for yy, w in ((.024, .040), (.127, .032), (.252, .032), (.592, .032), (.717, .032), (.815, .040)):
        band(G, c, lambda h: rad(h) + .0008, yy - w / 2, yy + w / 2, col=tone(.78, .03, .2))
        for e in (-.013, .013): a = yy * 9 + e * 3; bead(G, c + Vector((math.sin(a) * (rad(yy) + .003), -math.cos(a) * (rad(yy) + .003), yy + e * .6)), .0062, (math.sin(a), -math.cos(a), 0), tone(.9), 7)
    a = .72; q = c + Vector((math.sin(a) * rad(.42), -math.cos(a) * rad(.42), .42)); d = Vector((math.sin(a), -math.cos(a), 0)); pole(G, q - d * .02, q + d * .026, .021, .017, "brown", n=10, step=.02, wild=.03, bow=0, col=(.8, .74, .66))
def split(G, x, zc, yc, poly, half, off, tilt, bark, rows, col):
    """One piece of the pile: its outline [(z, y)], ends out along x."""
    n = len(poly); V = []; s = rr(0, 900); m = 4 if rows else 1
    # (its corners are rounded: each cut into two)
    Q = []; B = []
    for i in range(n):
        p0, p, p1 = [Vector(poly[j % n]) for j in (i - 1, i, i + 1)]; e = min(.012, (p - p0).length * .25, (p1 - p).length * .25); Q += [p + (p0 - p).normalized() * e, p + (p1 - p).normalized() * e]; B += [bark and i == bark[0], bark and bark[0] <= i < bark[0] + bark[1]]
    k = len(Q)
    for i in range(m + 1):
        u = i / m * 2 - 1
        for j, q in enumerate(Q): w = 1 + .05 * fbm((u * half * 3, s + j * .35, 1), .3); V.append(P(off + u * half, yc + (q.y - yc) * w, zc + (q.x - zc) * w + tilt * u * half))
    F, U, T = [], [], []; per = [0]
    for j in range(k): per.append(per[-1] + (Q[(j + 1) % k] - Q[j]).length)
    a, b = spot("split", per[-1], 2 * half), spot("bark", per[-1], 2 * half)
    for j in range(k):
        isb = B[j]; ux, uy, kk = b if isb else a
        for i in range(m): F.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)); U.append([((ux + p * kk) / M, (uy + r_ / m * 2 * half * kk) / M) for p, r_ in ((per[j], i), (per[j + 1], i), (per[j + 1], i + 1), (per[j], i + 1))]); T.append([(1, 1, 1) if isb else col] * 4)
    # (which part of the tree's round it was: its heart lies off to one side)
    ex, ey, ed = R.choice(ENDS[1:]); a0 = rr(0, 6.28); far = max(math.hypot(q.x - zc, q.y - yc) for q in Q); of = max(0, ed * .44 - far) * rr(.5, 1) if bark or R.random() < .8 else 0; e_ = rr(1.0, 1.3); ec = tuple(c * e_ for c in col)
    for i, sg in ((0, -1), (m, 1)): f = [i * k + j for j in range(k)]; f = f if sg > 0 else f[::-1]; F.append(tuple(f)); U.append([((ex + ed / 2 + math.cos(a0) * of + (Q[q - i * k].x - zc)) / M, (ey + ed / 2 + math.sin(a0) * of + (Q[q - i * k].y - yc)) / M) for q in f]); T.append([ec] * k)
    G.add(V, F, U, T)
def cord(G, x, z0, z1, y0, y1, W=.135):
    HT = W * .82; S = []; j = 0; y = y0 + HT * .45
    while y < y1:
        z = z0 + (W * .5 if j % 2 else 0)
        while z <= z1:
            p = (z + rr(-.5, .5) * W * .75, y + rr(-.5, .5) * HT * .7, rr(.86, 1.2) if R.random() > .2 else rr(.5, .75))
            if p[1] < y1 - .05 - .1 * abs(math.sin(z * 2.7 + x)) - .05 * R.random(): S.append(p)
            z += W
        y += HT; j += 1
    for cz, cy, own in S:
        poly = [(cz + math.cos(k / 9 * 6.283 + cz * 9) * W * .86, max(y0, cy + math.sin(k / 9 * 6.283 + cz * 9) * W * .86)) for k in range(9)]; up = True
        for oz, oy, _ in S:
            dz, dy = oz - cz, oy - cy; dd = dz * dz + dy * dy
            if not dd or dd > W * W * 6: continue
            if dy > .04 and abs(dz) < W * .8: up = False
            l = math.sqrt(dd); g = l / 2 - .003; f = lambda q: ((q[0] - cz) * dz + (q[1] - cy) * dy) / l - g; out = []
            for k, p in enumerate(poly):
                q = poly[(k + 1) % len(poly)]; a, b = f(p), f(q)
                if a <= 0: out.append(p)
                if a * b < 0: t = a / (a - b); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            poly = out
            if len(poly) < 3: break
        poly = [p for k, p in enumerate(poly) if math.dist(p, poly[(k + 1) % len(poly)]) > .016] if len(poly) > 2 else []
        if len(poly) < 3: continue
        n = len(poly); far = [math.dist(p, (cz, cy)) for p in poly]; bark = (R.randrange(n), R.choice((2, 2, 3, 4))) if R.random() < .78 else None; v = own; warm = rr(-.02, .06)
        split(G, x, cz, cy, poly, .26 + .05 * R.random(), x + rr(-.5, .5) * .08, rr(-.5, .5) * .05, bark, up, (v * (1 + warm), v, v * (1 - warm)))
def pile(G):
    x0, x1, z0, z1, h = -6.6, -5.2, -9.6, -5.6, 1.3
    for x in (x0 + .33, x1 - .33): cord(G, x, z0 + .06, z1 - .06, .17, h - .02)
    for x in (x0 + .33, x1 - .33):
        pole(G, P(x, .12, z0 - .05), P(x, .12, z1 + .05), .055, .05, n=9, step=.3, col=tone(.6))
        for z in (z0 + .3, (z0 + z1) / 2, z1 - .3): slab(G, P(x, .045, z), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), .62, .12, .10, col=tone(.5), n=2)
    for x, top in ((x0 + .05, h + .08), (x1 - .05, h + .32)):
        for z in (z0 - .10, z1 + .10): pole(G, P(x, -.42, z), P(x + rr(-.02, .02), top, z + rr(-.02, .02)), .058, .05, n=10, step=.2, col=tone(.9), wild=.12)
        pole(G, P(x, top + .03, z0 - .26), P(x, top + .03, z1 + .26), .042, .036, n=9, step=.3, col=tone(.85), bow=.004)
    # its roof: slab boards run down the slope, a second lot over the joints, a few held by stones long gone
    ang = .17; A = Vector((math.cos(ang), 0, math.sin(ang))); O = Vector((-math.sin(ang), 0, math.cos(ang))); B = Vector((0, 1, 0)); cx = (x0 + x1) / 2; z = z0 - .34; i = 0
    while z < z1 + .32:
        w = rr(.15, .23); lay = .012 if i % 2 else .038; c = P(cx + rr(-.03, .03), h + .275 + lay, z + w / 2); slab(G, c, (A, B, O), 1.86 + rr(-.08, .08), w + (.05 if not i % 2 else .0), .021, col=tone(1.0, .01, .24), n=5, cup=rr(.0, .05), bev=.003)
        for e in (-.62, .62): bead(G, c + A * e + O * .0115 + B * rr(-.05, .05), .006, O, tone(.7), 6)
        z += w - .004; i += 1
def block(G, x, z, r, h):
    s = 3.3; V = []; f = lambda a, t: 1 + .035 * math.sin(a * 3 + 1) + .022 * math.sin(a * 5 + 2.2) + .10 * (1 - t) ** 3 * (.6 + .5 * math.sin(a * 4 + .7)) + .05 * fbm((math.cos(a) * 1.4, math.sin(a) * 1.4, t * 1.3 + s), .35, 4)
    m = 14; n = 66; bare = {}; # (columns of corners: either edge of a bare place is two, one on the bark, one at its foot)
    for c0, c1, t0, t1 in ((10, 13, .62, 1.1), (38, 42, .45, 1.1)): # (knocked off at the rim, where the axe went wide)
        for j in range(c0, c1 + 1): bare[j] = (c0, c1, t0, t1)
    ang = lambda j, t: 2 * pi * j / n + (.05 * fbm((j // 5, t * 3.1, s), .22, 3) if j in bare else 0)
    deep = lambda j, t: 0 if j not in bare else (1 if bare[j][0] < j < bare[j][1] else 0) * max(0, min(1, (t - bare[j][2] + .04 * math.sin(j * 9.1)) * 14, (bare[j][3] + .05 * math.sin(j * 7.3) - t) * 14))
    for i in range(m + 1):
        t = i / m
        for j in range(n): a = ang(j, t); q = r * f(a, t) - .013 * deep(j, t); V.append(P(x + math.cos(a) * q, -.03 + (h + .03) * t + (.008 * fbm((math.cos(a) * 3, math.sin(a) * 3, 5), .5) if i == m else 0), z + math.sin(a) * q))
    F, U, T = [], [], []; per = 6; W = 2 * pi * r / per * 1.05; O = [spot("bark", W, h)] * per # (one piece, turned over every other time: no seam)
    G2 = [spot("split", W, h) for _ in range(per)]
    for i in range(m):
        for j in range(n):
            p = j * per // n; off = deep(j, (i + .5) / m) + deep(j + 1, (i + .5) / m) > .5; ux, uy, k = (G2 if off else O)[p]; F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)); U.append([((ux + ((a / n * per - p) if p % 2 == 0 else 1 - (a / n * per - p)) * W * k) / M, (uy + b / m * h * k) / M) for a, b in ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))]); T.append([(.62, .58, .52) if off else (1.1, 1.05, 1.0)] * 4)
    # the top: rings, the axe's cuts across it, one side lower where it splits what it is given
    ex, ey, ed = ENDS[0]; K_ = 9; rng_ = [(rr(0, pi), rr(-.6, .6) * r, rr(.05, .13), rr(-.5, .5) * r) for _ in range(16)]; base = len(V); top = lambda px, pz: h + .006 * fbm((px * 4, pz * 4, 2), .5) - .018 * math.exp(-(((px - .05) / .12) ** 2 + ((pz + .04) / .14) ** 2)) - sum(.012 * math.exp(-((px * math.cos(a) + pz * math.sin(a) - o) / .006) ** 2) * (abs(-px * math.sin(a) + pz * math.cos(a) - q) < l) for a, o, l, q in rng_)
    for i in range(K_ + 1):
        t = 1 - i / K_
        for j in range(n): a = ang(j, 1); q = (r * f(a, 1) - .013 * deep(j, 1)) * (.975 if i == 0 else t); px, pz = math.cos(a) * q, math.sin(a) * q; V.append(P(x + px, top(px, pz) + (.004 if i else -.002), z + pz))
    uv = lambda v: ((ex + ed / 2 + (v.x - x) / (r * 1.07) * ed * .452) / M, (ey + ed / 2 + (v.y + z) / (r * 1.07) * ed * .452) / M)
    for j in range(n): F.append((m * n + j, m * n + (j + 1) % n, base + (j + 1) % n, base + j)); U.append([uv(V[q]) for q in F[-1]]); T.append([(.7, .66, .6)] * 4)
    for i in range(K_):
        for j in range(n): F.append((base + i * n + j, base + i * n + (j + 1) % n, base + (i + 1) * n + (j + 1) % n, base + (i + 1) * n + j)); U.append([uv(V[q]) for q in F[-1]]); T.append([(1.0, .97, .92)] * 4)
    G.add(V, F, U, T)
    # what he has split and not carried off, and the chips
    for a, d, ry, half, col in ((.4, .62, .7, .17, .95), (1.7, .70, 2.1, .19, .8), (2.9, .58, -.4, .16, 1.0), (4.6, .78, 1.2, .18, .7), (5.3, .52, .2, .15, .9)):
        px, pz = x + math.cos(a) * d, z + math.sin(a) * d; q = Made(); w = rr(.05, .07); poly = [(-w, .0), (w * .9, .004), (w * .35, w * 1.5), (-w * .5, w * 1.25)]; split(q, 0, 0, w * .6, poly, half, 0, 0, (1, 1) if col < .9 else None, 1, tone(col, .03)); rot = Matrix.Rotation(ry, 4, "Z"); mv = P(px, .006, pz); q.V = [tuple(rot @ Vector(v) + mv) for v in q.V]; G.add(q.V, q.F, q.U, q.T)
    for _ in range(64):
        a, d = rr(0, 6.28), r + .04 + abs(R.gauss(0, .34)); l, w, t = rr(.02, .085), rr(.008, .026), rr(.002, .006); c = P(x + math.cos(a) * d, .005 + t + rr(0, .006), z + math.sin(a) * d); ax = Vector((math.cos(a * 7), math.sin(a * 7), rr(-.18, .18))).normalized(); up = Vector((rr(-.2, .2), rr(-.2, .2), 1)); b_ = up.cross(ax).normalized(); slab(G, c, (ax, b_, ax.cross(b_)), l, w, t, "split", tone(1.05, .03, .25), n=1, bev=.0008, wob=0)
def lampiron(G):
    """What the porch bulb hangs from: an iron arm off the wall, a turned rose, the cord round it, an enamelled shade's ring."""
    a = P(0, 2.75, -2.2); pts = [a + (P(0, 2.30, -1.9) - a) * t + Vector((0, 0, .05 * math.sin(pi * t))) for t in [i / 8 for i in range(9)]]; bent(G, pts, .009, tone(.7), 7)
    bent(G, [p + Vector((.012 * math.cos(i * 2.2), 0, .012 * math.sin(i * 2.2))) for i, p in enumerate(pts)], .0032, tone(.35), 5)
    c = P(0, 2.235, -1.9); band(G, c, lambda h: .034 - .010 * h / .06, 0, .06, .002, 16, tone(.6)); band(G, c, lambda h: .024, .055, .075, .001, 14, tone(.6)); bead(G, c + Vector((0, 0, .072)), .024, (0, 0, 1), tone(.6), 14, .5); bead(G, a + Vector((0, -.01, 0)), .045, (0, -1, 0), tone(.6), 14, .25)

def shade(o, damp, reach=.22):
    """Shade where it is shut in, damp and moss low down, silver on top, worn edges: into the corners' tones, 1.6 to the byte's 255."""
    m = o.data; n = len(m.vertices); a = m.color_attributes.new("ao", "FLOAT_COLOR", "CORNER"); m.color_attributes.active_color = a; g = K.box("ground", -30, 30, -40, 20, -.2, 0); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
    C.scene.render.bake.target = "VERTEX_COLORS"; C.scene.world.light_settings.distance = reach; C.scene.cycles.samples = 24; bpy.ops.object.bake(type="AO"); nl = len(m.loops); vi = np.empty(nl, np.int32); m.loops.foreach_get("vertex_index", vi); q = np.empty(nl * 4, np.float32); m.color_attributes["ao"].data.foreach_get("color", q); ao = q.reshape(-1, 4)[:, 0]
    m.color_attributes.remove(m.color_attributes["ao"]); D.objects.remove(g); co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); no = np.empty(nl * 3, np.float32); m.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3); w = co[vi]; z = w[:, 2]
    f1 = np.array([fbm(p, .16, 4) for p in co], np.float32)[vi]; f2 = np.array([fbm(p, .7, 3) for p in co], np.float32)[vi]; sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    c = np.empty(nl * 4, np.float32); m.color_attributes["Col"].data.foreach_get("color", c); c = c.reshape(-1, 4); t = c[:, :3] * (1 + .22 * f1 + .16 * f2)[:, None]; t *= (1 - .60 * (1 - np.clip(ao * 1.08, 0, 1)) ** 1.15)[:, None]
    low = 1 - sm(z + f2 * .15, .02, damp); t *= 1 - low[:, None] * np.array((.52, .55, .60)); up = sm(no[:, 2], .3, .9); t *= 1 + .14 * up[:, None]
    moss = sm(f1 * .55 + f2 * .6 + .28 * (no[:, 1] > .2) + .22 * low + .10 * up, .34, .62) * (z > .02); g_ = t.mean(1, keepdims=True); t = t * (1 - .55 * moss[:, None]) + g_ * np.array((.60, .78, .30)) * .55 * moss[:, None]
    c[:, :3] = np.clip(t / 1.6, .004, 1); c[:, 3] = 1; m.color_attributes["Col"].data.foreach_set("color", c.ravel()); m.color_attributes.active_color = m.color_attributes["Col"]; m.color_attributes.render_color_index = 0; print(o.name, "triangles", K.tris(o), "tone %.2f" % t.mean(), flush=True)

F_ = heap("fence", fence()); G = Made(); barrel(G, 3.95, .05, -1.72); pile(G); block(G, -5.6, -1.8, .32, .5); lampiron(G); T_ = heap("things", G)
wood = D.materials.new("yard"); wood.use_nodes = True; t = wood.node_tree
for o in (F_, T_): o.data.materials.append(wood); shade(o, .55)
if LOOK:
    b = t.nodes["Principled BSDF"]; im = t.nodes.new("ShaderNodeTexImage"); im.image = D.images.load(f"{OUT}/yard.png"); vc = t.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; mx = t.nodes.new("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"; m2 = t.nodes.new("ShaderNodeVectorMath"); m2.operation = "SCALE"; m2.inputs["Scale"].default_value = 1.6
    t.links.new(im.outputs[0], mx.inputs[0]); t.links.new(vc.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], m2.inputs[0]); t.links.new(m2.outputs[0], b.inputs["Base Color"]); ni = t.nodes.new("ShaderNodeTexImage"); ni.image = D.images.load(f"{OUT}/yard-n.png"); ni.image.colorspace_settings.name = "Non-Color"; nm = t.nodes.new("ShaderNodeNormalMap"); t.links.new(ni.outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], b.inputs["Normal"]); b.inputs["Roughness"].default_value = .85
    K.box("ground", -30, 30, -40, 20, -.2, 0); V = [((-.9, 5.2, 1.6), (-.9, -8, 2.2), 60), ((1.5, -4.2, 1.5), (5.5, -7.7, .7), 40), ((2.6, .2, 1.4), (3.95, 1.72, .5), 50), ((-3.0, 5.4, 1.5), (-5.9, 7.6, .7), 40), ((-4.2, 1.1, 1.3), (-5.6, 1.8, .3), 45), ((-3.6, 6.2, 1.2), (-5.4, 6.7, .9), 70)]
    from PIL import Image
    S = Image.new("RGB", (1500, 2 * 500))
    for i, (e, a, l) in enumerate(V): K.look(f"{OUT}/y{i}.png", e, a, l, (500, 500), sun=(-.4, .6, .7), samples=10); S.paste(Image.open(f"{OUT}/y{i}.png").convert("RGB"), (i % 3 * 500, i // 3 * 500))
    S.save(f"{OUT}/yard-look.jpg", quality=88)
else: K.savetoned("yard", [F_, T_], "pack.mjs", .74, .0002)
