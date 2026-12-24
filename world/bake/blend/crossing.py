# The railway crossing: the crossbuck on its split post, the milepost, the pole
# fence along the track, the boards between the rails, the telegraph poles and
# the two signals. In the page's own metres; every piece wears its own patch of
# a painted sheet (crosssheet.py) and carries its shade, damp and tone at its
# corners.
#   python crosssheet.py ...; python crossing.py [look: pictures only]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K; from kit import *
import random
from mathutils import noise as NO
from crosssheet import SIGN, BL, BW, PW, PH, PDOWN
LOOK = "look" in sys.argv; K.start(8); R = random.Random(11); rr = R.uniform; pi = math.pi
fbm = lambda p, s=1.0, o=3: NO.fractal(Vector(p) / s, 1.0, 2.0, o)
lerp = lambda a, b, t: a + (b - a) * t
sms = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (x - a) / (b - a))))
P = lambda x, y, z: Vector((x, -z, y)) # (the page's place, in Blender's)

class Made:
    """Corners, faces, where on its sheet each corner of a face lies (metres from the top left corner), and its tone."""
    def __init__(s, lay): s.lay, s.V, s.F, s.U, s.T = lay, [], [], [], []
    def add(s, V, F, U, T=(1, 1, 1)):
        n = len(s.V); M = s.lay["M"]; s.V += [tuple(v) for v in V]; s.F += [tuple(n + i for i in f) for f in F]; s.U += [[(x / M, 1 - y / M) for x, y in u] for u in U]; s.T += T if isinstance(T, list) else [[T] * len(f) for f in F]
    def grid(s, rows, uv, T=(1, 1, 1), shut=False, flip=False):
        """Rows of points -> a skin; uv(i, j) in metres; T(i, j) or one tone; shut: each row closes on itself (uv then has one column more)."""
        m, n = len(rows), len(rows[0]); V = [p for r in rows for p in r]; F, U, Q = [], [], []; t = T if callable(T) else lambda i, j: T
        for i in range(m - 1):
            for j in range(n if shut else n - 1):
                k = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; k = k[::-1] if flip else k; F.append(tuple(a * n + b % n for a, b in k)); U.append([uv(a, b) for a, b in k]); Q.append([t(a, b % n) for a, b in k])
        s.add(V, F, U, Q)
    def disc(s, ring, uv, T=(1, 1, 1), mid=None):
        s.add(list(ring) + [mid if mid is not None else sum(ring, Vector()) / len(ring)], [(i, (i + 1) % len(ring), len(ring)) for i in range(len(ring))], [[uv(ring[i]), uv(ring[(i + 1) % len(ring)]), uv(mid if mid is not None else sum(ring, Vector()) / len(ring))] for i in range(len(ring))], T)
def tone(v, warm=0.0, jit=.18): q = v * rr(1 - jit, 1 + jit); return (q * (1 + warm), q, q * (1 - warm))
def patch(G, cell, w, h):
    """A free corner of a patch w by h metres in a cell, and how much it must be drawn together to fit."""
    x, y, a, b = G.lay[cell]; k = min(1, (a - .008) / w, (b - .008) / h); return x + .004 + rr(0, max(0, a - .008 - w * k)), y + .004 + rr(0, max(0, b - .008 - h * k)), k
def frame(d, up=(0, 0, 1)):
    d = Vector(d).normalized(); u = d.cross(Vector(up)); u = u.normalized() if u.length > .05 else d.cross(Vector((1, .2, 0))).normalized(); return d, u, u.cross(d) # (along, to the right of it, up)
def turned(G, a, d, prof, cell, n=16, T=(1, 1, 1), turn=0.0, flat=None, up=(0, 0, 1)):
    """Turned: prof = [(radius, along)] about the line from a along d; flat: so many flat sides (a nut)."""
    d, u, v = frame(d, up); a = Vector(a); n = flat or n; rows = [[a + d * h + (u * math.cos(turn + 2 * pi * j / n) + v * math.sin(turn + 2 * pi * j / n)) * r for j in range(n)] for r, h in prof]; run = [0]
    for (r0, h0), (r1, h1) in zip(prof, prof[1:]): run.append(run[-1] + math.hypot(r1 - r0, h1 - h0))
    big = max(r for r, _ in prof); w = 2 * pi * big; x, y, k = patch(G, cell, w, run[-1]); G.grid(rows, lambda i, j: (x + j / n * w * k, y + run[i] * k), T, True, True)
def rod(G, pts, r, cell, n=8, T=(1, 1, 1), ends=True, long=False):
    """Pipe, wire, bar through points; long: its length lies along the sheet's x."""
    pts = [Vector(p) for p in pts]; rad = r if callable(r) else lambda t: r; run = [0]; rows = []; ref = None
    for p, q in zip(pts, pts[1:]): run.append(run[-1] + (q - p).length)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized(); u = (ref - d * ref.dot(d)).normalized() if ref else frame(d)[1]; ref = u; v = u.cross(d); q = rad(run[i] / run[-1]); rows.append([p + (u * math.cos(2 * pi * j / n) + v * math.sin(2 * pi * j / n)) * q for j in range(n)])
    w = 2 * pi * max(rad(0), rad(1)); L = run[-1]; cl = G.lay[cell][2 if long else 3] - .008; fold = lambda s: cl - abs(s % (2 * cl) - cl) # (longer than its patch: back and forth)
    x, y, k = patch(G, cell, *((min(L, cl), w) if long else (w, min(L, cl)))); G.grid(rows, (lambda i, j: (x + fold(run[i]), y + j / n * w * k)) if long else (lambda i, j: (x + j / n * w * k, y + fold(run[i]))), T, True, True)
    if ends:
        for row, sg in ((rows[0], -1), (rows[-1], 1)): c = sum(row, Vector()) / n; G.disc(row if sg > 0 else row[::-1], lambda p: (x + r_(p, c)[0] + rad(0), y + r_(p, c)[1] + rad(0)), T) if (r_ := lambda p, c: ((p - c).x * .7 + (p - c).y * .7, (p - c).z)) else 0
def brick(G, C_, ax, size, cell, T=(1, 1, 1), bev=.002, uv=None):
    """A bar or plate with rounded edges: C_ its middle, ax = (u, v, out), each face its own patch."""
    A_ = [Vector(q).normalized() for q in ax]; C_ = Vector(C_); H = [q / 2 for q in size]; b = min(bev, min(H) * .8)
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3; x, y, s = patch(G, cell, size[j], size[k])
        for sg in (-1, 1):
            Q = [C_ + A_[i] * sg * H[i] + A_[j] * a * (H[j] - b) + A_[k] * c * (H[k] - b) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; q = [(x + (a + 1) / 2 * size[j] * s, y + (c + 1) / 2 * size[k] * s) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; o = 1 if sg > 0 else -1; G.add(Q[::o], [(0, 1, 2, 3)], [q[::o]], T)
        for sj in (-1, 1): # (the rounded edges between two faces)
            for sk in (-1, 1): p0 = [C_ + A_[i] * e * (H[i] - b) + A_[j] * sj * H[j] + A_[k] * sk * (H[k] - b) for e in (-1, 1)]; p1 = [C_ + A_[i] * e * (H[i] - b) + A_[j] * sj * (H[j] - b) + A_[k] * sk * H[k] for e in (1, -1)]; G.add(p0 + p1, [(0, 1, 2, 3)], [[(x, y), (x + min(size[i], .1) * s, y), (x + min(size[i], .1) * s, y + b), (x, y + b)]], T)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): e = (sx, sy, sz); G.add([C_ + sum((A_[m] * e[m] * (H[m] - (b if m != i else 0)) for m in range(3)), Vector()) for i in range(3)], [(0, 1, 2)], [[(x, y), (x + b, y), (x, y + b)]], T)
def moved(G, M, n0=0): G.V[n0:] = [tuple(M @ Vector(v)) for v in G.V[n0:]]
def heap(name, G, sheet, angle=48):
    o = K.mesh(name, G.V, G.F); m = o.data; L = m.uv_layers.new(name="uv"); L.data.foreach_set("uv", np.array([q for f in G.U for q in f], np.float32).ravel()); a = m.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.array([(*q, 1) for f in G.T for q in f], np.float32).ravel())
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(angle)); K.mod(o, "WEIGHTED_NORMAL", keep_sharp=True); o = K.real(o); o.data.materials.clear(); o.data.materials.append(D.materials.get(sheet) or D.materials.new(sheet)); return o

# ---- the crossbuck ---------------------------------------------------------------
AT = P(-.9, 0, 8.0) # (its foot; it looks at the house, so its right hand is the page's -x)
local = lambda a, b, o: Vector((-a, o, b))
def plate_(G, w, h, t, front, back, bend, place, r=.012, T=(1, 1, 1)):
    """A sheet of steel with rounded corners: bend(x, y) how far it stands out there, place(a, b, o) where that is. front, back: cells it lies in the middle of."""
    def line(L, n): e = [0, .0008, r * .35, r * .7, r]; return e + [r + (L - 2 * r) * i / n for i in range(1, n)] + [L - q for q in e[::-1]]
    X, Y = line(w, 34), line(h, 9)
    def pt(x, y, ins): # (x, y from the top left; square corners drawn onto the arc)
        a, b = x - w / 2, h / 2 - y; hx, hy = w / 2 - r, h / 2 - r; ca, cb = max(0, abs(a) - hx) / r, max(0, abs(b) - hy) / r
        if ca and cb: ca, cb = ca * math.sqrt(1 - cb * cb / 2), cb * math.sqrt(1 - ca * ca / 2); a, b = math.copysign(hx + ca * r, a), math.copysign(hy + cb * r, b)
        return a * (1 - ins / w * 2), b * (1 - ins / h * 2)
    for cell, sg in ((front, 1), (back, -1)):
        cx, cy, cw, ch = G.lay[cell]; ox, oy = cx + (cw - w) / 2, cy + (ch - h) / 2; rows = []
        for y in Y: rows.append([(lambda q: place(q[0], q[1], bend(x, y) + sg * t / 2))(pt(x, y, .0007)) for x in X])
        G.grid(rows, lambda i, j: (ox + (X[j] if sg > 0 else w - X[j]), oy + Y[i]), T, flip=sg > 0)
    ring = [(x, 0) for x in X[:-1]] + [(w, y) for y in Y[:-1]] + [(x, h) for x in X[:0:-1]] + [(0, y) for y in Y[:0:-1]]; cx, cy, cw, ch = G.lay[front]; ox, oy = cx + (cw - w) / 2, cy + (ch - h) / 2
    prof = [(.0007, t / 2), (0, t / 2 - .0006), (0, -t / 2 + .0006), (.0007, -t / 2)]; G.grid([[(lambda q: place(q[0], q[1], bend(x, y) + o))(pt(x, y, ins)) for x, y in ring] for ins, o in prof], lambda i, j: (lambda p: (ox + min(max(p[0], .0015), w - .0015), oy + min(max(p[1], .0015), h - .0015)))(ring[j % len(ring)]), tuple(.8 * q for q in T), True)
def bolt(G, p, o, r=.0125, washer=.024, stick=0.0, T=None):
    """Hexagon head on a square of iron that has bitten into the plate; stick: the thread that stands out of a nut."""
    T = T or tone(.95, .04); d = Vector(o).normalized(); brick(G, Vector(p) + d * .0015, (frame(d)[1] + frame(d)[2] * rr(-.2, .2), frame(d)[2] - frame(d)[1] * rr(-.2, .2), d) if False else (frame(d)[1], frame(d)[2], d), (washer * 2, washer * 2, .003), "IRON", T, .0007); tr = rr(0, 1); turned(G, Vector(p) + d * .003, d, [(r * .98, 0), (r, .0008), (r, r * .62), (r * .86, r * .76), (.0001, r * .78)], "IRON", T=T, turn=tr, flat=6)
    if stick: turned(G, Vector(p) + d * .003, d, [(r * .52, 0), (r * .52, stick), (r * .42, stick + .0015), (.0001, stick + .0016)], "IRON", 9, T)
def crossbuck():
    G = Made(SIGN); hw = PW / 2; W4 = SIGN["P1"][3] / 4
    # the post: weathered square timber, its arrises gone, split from the top where water stood in the heart
    U = [-1, -.93, -.78, -.45, -.1, None, None, None, .62, .84, .95]; cut = PH - 1.55; Z = sorted([-PDOWN, cut, PH] + [q for i in range(1, 19) if abs((q := i * .11 - .06) - cut) > .02] + [2.0 + i * .06 for i in range(16)])
    def ring(z):
        row, run = [], []; k = max(0, (z - 1.86) / (PH - 1.86)); wd = .0004 + .0075 * k ** .8; dp = .0006 + .05 * k ** .6
        for f in range(4):
            s0 = (.30 if f == 0 else .25 if f == 2 else .12) + .10 * fbm((z * 1.4, f * 7, 1), .5); own = k if f in (0, 2) else 0
            for i, u in enumerate(U):
                dn = 0
                if u is None: q = i - 6; u = s0 + (q * wd / hw if own else q * .06); dn = dp if q == 0 and own else 0
                a = u * hw; r = .010 + .007 * max(0, fbm((z * 2.2, f if u > -.5 else (f - 1) % 4, 4), .4)) ; edge = max(0, abs(a) - (hw - r)); o = hw - (r - math.sqrt(max(0, r * r - edge * edge * .88))) - dn - .0035 * (.5 + fbm((a * 9, z * .9, f * 5), .3)) - .010 * max(0, .25 - z) * 3
                if abs(u) == 1: o = hw - r * .40
                x, y = ((a, o), (o, -a), (-a, -o), (-o, a))[f]; sp = 1 + (.05 * k * k if own else 0); row.append((x + .003 * math.sin(z * 2.1), y)); run.append(f * W4 + (u + 1) / 2 * W4)
        return row, run + [4 * W4]
    rows, runs = zip(*[ring(z) for z in Z]); pts = [[local(a, z - (.020 * (.5 - o / PW) if z == PH else 0), o) for a, o in row] for z, row in zip(Z, rows)]; n = len(rows[0]); dark = lambda i, j: (.35,) * 3 if j % 11 == 6 and j // 11 in (0, 2) and Z[i] > 1.95 else (1, 1, 1); c0 = Z.index(cut)
    for key, a, b, z0 in (("P2", 0, c0 + 1, cut), ("P1", c0, len(Z), PH)): x, y, _, w = SIGN[key]; G.grid(pts[a:b], lambda i, j: (x + z0 - Z[a + i], y + w - runs[a + i][j]), lambda i, j: dark(a + i, j), True)
    x, y, w, _ = SIGN["END"]; k = w * .94 / PW; G.add(pts[-1] + [p + Vector((0, 0, .0)) for p in []], [tuple(range(n))[::-1]], [[(x + w / 2 - p.x * k, y + w / 2 - p.y * k) for p in pts[-1]][::-1]], (.9, .9, .88))
    # its two blades, one bolted over the other, the plate under them
    zc = 2.50; t = .0026
    def blade(front, back, ang, o, bend): c, s = math.cos(ang), math.sin(ang); plate_(G, BL, BW, t, front, back, bend, lambda a, b, d: local(a * c - b * s, zc + a * s + b * c, o + d))
    m = lambda x, c, w: math.exp(-((x - c) / w) ** 2)
    blade("RF", "RB", -pi / 4, hw + .0035, lambda x, y: .0010 * math.sin(x * 9) + .034 * sms(x, .20, -.04) ** 2 * (.35 + .65 * sms(y, .05, .24)) - .010 * m(x, .95, .12) * sms(y, .13, 0) + .006 * sms(x, 1.0, 1.22))
    blade("CF", "CB", pi / 4, hw + .0072, lambda x, y: .0008 * math.sin(x * 11 + 1) + .026 * sms(x, 1.13 - .30 * (.115 - y), 1.235) * sms(y, .17, .0) + .012 * sms(x, .22, 0) ** 2 - .007 * m(x, .30, .07) * sms(y, .14, .23))
    for b in (.038, -.038): bolt(G, local(0, zc + b, hw + .0088), local(0, 0, 1), .0125, .019); bolt(G, local(rr(-.003, .003), zc + b, -hw - .001), local(0, 0, -1), .0125, .021, .022)
    zp = 1.945; plate_(G, .26, .20, .002, "TF", "TB", lambda x, y: .007 * sms(x, .20, .27) * sms(y, .08, .0) + .004 * sms(x, .05, 0), lambda a, b, d: local(a * math.cos(.035) - b * math.sin(.035), zp + b * math.cos(.035) + a * math.sin(.035), hw + .0022 + d), .010)
    for a, b in ((.034, .087), (-.034, -.087)): turned(G, local(a, zp + b, hw + .003), local(0, 0, 1), [(.0115, 0), (.0115, .0012), (.0068, .0014), (.0066, .0050), (.004, .0066), (.0001, .0068)], "IRON", 12, tone(.9, .04))
    for a, z in ((-.031, 1.70), (.026, 1.66), (.01, 2.86)): turned(G, local(a, z, hw - .006), local(rr(-.2, .2), rr(-.1, .3), 1), [(.0014, 0), (.0014, .016), (.0040, .0162), (.0042, .0175), (.003, .0185), (.0001, .0187)], "IRON", 8, tone(.8, .05)) # (nails left standing)
    # the strip that has let go: down from where it still holds, out, and curled up at its end
    x, y, w, h = SIGN["STRIP"]; q = [(0, 0)]; an = -pi / 2 + .10; L = .215; m_ = 26
    for i in range(m_): s_ = i / m_; an += (.050 if s_ < .45 else .17) * 1.0; q.append((q[-1][0] + math.cos(an) * L / m_, q[-1][1] + math.sin(an) * L / m_))
    wide = lambda i: [(-.0255 + .051 * j / 4) * (1 - .10 * sms(i / m_, .85, 1) * (j % 2)) for j in range(5)]
    for sg in (1, -1): G.grid([[local(.004 + a + .010 * (i / m_) ** 2, .899 + q[i][1] + .004 * math.sin(a * 60) * i / m_, hw - .0012 + q[i][0] + sg * .0003) for a in wide(i)] for i in range(m_ + 1)], lambda i, j: (x + (.001 if sg > 0 else w / 2 + .001) + j / 4 * (w / 2 - .002), y + .002 + i / m_ * (h - .004)), (1.0, 1.0, .98), flip=sg > 0)
    lean = AT_ = Matrix.Translation(AT) @ Matrix.Rotation(.034, 4, "Y") @ Matrix.Rotation(-.026, 4, "X"); moved(G, lean)
    collar(G, AT, hw + .004, .30, .055, 5); grass(G, AT, .075, .27, 74, 6)
    return G
def collar(G, c, r0, r1, tall, seed, n=30):
    """Earth trodden and washed up round a foot."""
    x, y, w, h = G.lay["EARTH"]; rows = []; m = 6; tri = lambda s: abs(s % 2 - 1)
    for i in range(m + 1): t = i / m; rows.append([Vector(c) + Vector(((r0 + (r1 - r0) * t * (1 + .13 * fbm((math.cos(a) * 2, math.sin(a) * 2, seed), 1))) * math.cos(a), (r0 + (r1 - r0) * t * (1 + .13 * fbm((math.cos(a) * 2, math.sin(a) * 2, seed), 1))) * math.sin(a), tall * (1 - t) ** 1.6 * (1 + .7 * fbm((math.cos(a) * 3, math.sin(a) * 3, seed + t * 3), .7)) - .045 * t + .006 * fbm((a * 3, t * 5, seed), .3))) for a in [2 * pi * j / n for j in range(n)]])
    G.grid(rows, lambda i, j: (x + .003 + tri(j / n * 8 + .3) * (w - .006), y + .003 + i / m * (h - .006)), (.9, .9, .9), True)
def grass(G, c, r0, r1, n, seed, tall=(.12, .42)):
    """Dead and living blades, each folded along its middle and bent over by its own weight."""
    x, y, w, h = G.lay["STRAW"]; q = random.Random(seed)
    for _ in range(n):
        a = q.uniform(0, 2 * pi); d = q.uniform(r0, r1); p = Vector(c) + Vector((math.cos(a) * d, math.sin(a) * d, -.01)); L = q.uniform(*tall) * (1.15 - .5 * d / r1); out = Vector((math.cos(a + q.uniform(-1.1, 1.1)), math.sin(a + q.uniform(-1.1, 1.1)), 0)); side = Vector((-out.y, out.x, 0)); an = q.uniform(1.15, 1.5); bow = q.uniform(.12, .5); wd = q.uniform(.0018, .0042); rows = []; k = 5; col = q.uniform(.55, 1.15); ux = x + q.uniform(.004, w - .012)
        for i in range(k + 1):
            t = i / k; hw_ = wd * (1 - t ** 1.7) + .0002; rows.append([p - side * hw_, p + out * hw_ * .45, p + side * hw_, p - out * hw_ * .25]); p = p + (out * math.cos(an) + Vector((0, 0, math.sin(an)))) * L / k; an -= bow * (1 + t)
        G.grid(rows, lambda i, j: (ux + j * .0018, y + h - .004 - i / k * (h - .008)), (col, col, col * .95), True)

def milepost():
    G = Made(SIGN); x, y, W, HT = SIGN["MP"]; hw = .076; side = W / 4; top = HT - .06; Z = [-.06, 0, .08, .2, .32, .44, .56, .68, .80, top - .055, top - .025, top]
    def ring(z):
        row = []; k = 1 - .10 * max(0, z) / top; cap = max(0, (z - (top - .055)) / .055)
        for f in range(4):
            for u in (-1, -.90, -.72, -.3, .1, .5, .78, .93):
                a = u * hw; bite = .010 * max(0, fbm((z * 5, f if u > 0 else (f - 1) % 4, 2), .5)) if abs(u) > .85 else 0; o = hw * (1 - .10 * (abs(u) == 1) - .03 * (abs(u) in (.90, .93))) - bite - .0015 * fbm((a * 20, z * 4, f), .4); s = k * (1 - .62 * cap ** 1.3); a_ = a * (.985 if abs(u) < 1 else .94); px, py = ((a_, o), (o, -a_), (-a_, -o), (-o, a_))[f]; row.append(local(px * s, z, py * s))
        return row
    pts = [ring(z) for z in Z]; runs = [f * side + (u + 1) / 2 * side for f in range(4) for u in (-1, -.90, -.72, -.3, .1, .5, .78, .93)] + [W]; G.grid(pts, lambda i, j: (x + runs[j], y + min(HT - .002, HT - .06 - Z[i])), (.92, .92, .92), True); n = len(runs) - 1; G.add(pts[-1], [tuple(range(n))[::-1]], [[(x + .076 + p.x * .9, y + .03 + p.y * .3) for p in pts[-1]][::-1]], (.8, .8, .78))
    c = P(4.55, 0, 8.52); moved(G, Matrix.Translation(c + Vector((0, 0, .01))) @ Matrix.Rotation(-.5, 4, "Z") @ Matrix.Rotation(-.05, 4, "Y") @ Matrix.Rotation(.03, 4, "X")); collar(G, c, hw, .26, .045, 9); grass(G, c, .10, .27, 60, 10, (.10, .34)); return G

# ---- the shade and the damp of a place, into the corners' tones ---------------------
def shade(o, reach=.22, damp=0.0, moss=0.0):
    """Shade where it is shut in, damp low down, a little moss: 1.6 to the byte's 255."""
    m = o.data; n = len(m.vertices); a = m.color_attributes.new("ao", "FLOAT_COLOR", "CORNER"); m.color_attributes.active_color = a; g = K.box("ground", -60, 60, -40, 20, -.2, 0); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
    C.scene.render.bake.target = "VERTEX_COLORS"; C.scene.world.light_settings.distance = reach; C.scene.cycles.samples = 24; bpy.ops.object.bake(type="AO"); nl = len(m.loops); vi = np.empty(nl, np.int32); m.loops.foreach_get("vertex_index", vi); q = np.empty(nl * 4, np.float32); m.color_attributes["ao"].data.foreach_get("color", q); ao = q.reshape(-1, 4)[:, 0]
    m.color_attributes.remove(m.color_attributes["ao"]); D.objects.remove(g); co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); w = co[vi]; z = w[:, 2]; no = np.empty(nl * 3, np.float32); m.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3); sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    c = np.empty(nl * 4, np.float32); m.color_attributes["Col"].data.foreach_get("color", c); c = c.reshape(-1, 4); t = c[:, :3] * (1 - .62 * (1 - np.clip(ao * 1.08, 0, 1)) ** 1.15)[:, None]
    if damp or moss:
        f1 = np.array([fbm(p, .16, 4) for p in co], np.float32)[vi]; f2 = np.array([fbm(p, .7, 3) for p in co], np.float32)[vi]; t *= (1 + .16 * f1 + .14 * f2)[:, None]; low = 1 - sm(z + f2 * .15, .02, max(damp, .03)); t *= 1 - low[:, None] * np.array((.50, .53, .60)); up = sm(no[:, 2], .3, .9); t *= 1 + .10 * up[:, None]
        g_ = t.mean(1, keepdims=True); k = moss * sm(f1 * .55 + f2 * .6 + .28 * (no[:, 1] > .2) + .30 * low + .12 * up, .30, .62)[:, None]; t = t * (1 - k) + g_ * np.array((.66, .80, .36)) * k
    c[:, :3] = np.clip(t / 1.6, .004, 1); c[:, 3] = 1; m.color_attributes["Col"].data.foreach_set("color", c.ravel()); m.color_attributes.active_color = m.color_attributes["Col"]; m.color_attributes.render_color_index = 0; print(o.name, "triangles", K.tris(o), "tone %.2f" % t.mean(), flush=True)

def dress(name): # (for the pictures: the sheet on, with its relief and the tones)
    m = D.materials[name]; m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; im = t.nodes.new("ShaderNodeTexImage"); im.image = D.images.load(f"{OUT}/{name}.png"); im.image.alpha_mode = "CHANNEL_PACKED"; vc = t.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; mx = t.nodes.new("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"; m2 = t.nodes.new("ShaderNodeVectorMath"); m2.operation = "SCALE"; m2.inputs["Scale"].default_value = 1.6
    t.links.new(im.outputs[0], mx.inputs[0]); t.links.new(vc.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], m2.inputs[0]); t.links.new(m2.outputs[0], b.inputs["Base Color"]); ni = t.nodes.new("ShaderNodeTexImage"); ni.image = D.images.load(f"{OUT}/{name}-n.png"); ni.image.colorspace_settings.name = "Non-Color"; nm = t.nodes.new("ShaderNodeNormalMap"); t.links.new(ni.outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], b.inputs["Normal"]); t.links.new(im.outputs[1], b.inputs["Roughness"])
def views(file, V, size=(500, 700), cols=4, sun=(-.4, .6, .7)):
    from PIL import Image
    S = Image.new("RGB", (cols * size[0], math.ceil(len(V) / cols) * size[1]))
    for i, (e, a, l) in enumerate(V): K.look(f"{OUT}/v{i}.png", P(*e), P(*a), l, size, sun=sun, samples=12); S.paste(Image.open(f"{OUT}/v{i}.png").convert("RGB"), (i % cols * size[0], i // cols * size[1]))
    S.save(f"{OUT}/{file}.jpg", quality=90)

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a != "look"] or ["sign"]; objs = []
    if "sign" in want: objs += [heap("crossbuck", crossbuck(), "cross-sign"), heap("milepost", milepost(), "cross-sign")]
    for o in objs: shade(o)
    if LOOK:
        for n in {o.data.materials[0].name for o in objs}: dress(n)
        K.box("ground", -60, 60, -40, 20, -.2, 0)
        views("look", [((.3, 1.6, 5.0), (-.9, 1.7, 8.0), 50), ((-.6, 2.2, 7.0), (-.9, 2.4, 8.0), 35), ((-2.2, 1.7, 9.2), (-.9, 2.2, 8.0), 40), ((-.7, 1.1, 7.0), (-.9, .75, 8.0), 45), ((3.6, 1.2, 7.4), (4.55, .45, 8.52), 50), ((-1.4, 3.3, 7.3), (-.9, 2.75, 8.0), 50), ((-.45, 2.3, 7.45), (-.6, 2.65, 7.95), 40), ((-.5, .55, 7.2), (-.9, .2, 8.0), 45)])
    else:
        K.savetoned("crossing", objs, "pack.mjs", .74, .0002)
