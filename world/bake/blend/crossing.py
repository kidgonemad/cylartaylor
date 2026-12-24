# The railway crossing: the crossbuck on its split post, the milepost, the pole
# fence along the track, the boards between the rails, the telegraph poles and
# the two signals. In the page's own metres; every piece wears its own patch of
# a painted sheet (crosssheet.py) and carries its shade, damp and tone at its
# corners.
#   python crosssheet.py ...; python crossing.py sign wood iron [look: pictures only | phone: the phone's file, its wires thinner made]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K; from kit import *
import random
from mathutils import noise as NO
from crosssheet import SIGN, WOOD, IRON, BL, BW, PW, PH, PDOWN
LOOK, PHONE = "look" in sys.argv, "phone" in sys.argv; K.start(8); R = random.Random(11); rr = R.uniform; pi = math.pi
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
    for _ in range(n * 2 // 3 if PHONE else n):
        a = q.uniform(0, 2 * pi); d = q.uniform(r0, r1); p = Vector(c) + Vector((math.cos(a) * d, math.sin(a) * d, -.01)); L = q.uniform(*tall) * (1.15 - .5 * d / r1); out = Vector((math.cos(a + q.uniform(-1.1, 1.1)), math.sin(a + q.uniform(-1.1, 1.1)), 0)); side = Vector((-out.y, out.x, 0)); an = q.uniform(1.15, 1.5); bow = q.uniform(.12, .5); wd = q.uniform(.0018, .0042); rows = []; k = 4 if PHONE else 5; col = q.uniform(.55, 1.15); ux = x + q.uniform(.004, w - .012)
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

# ---- the pole fence -----------------------------------------------------------------
frac = lambda x: x - math.floor(x); hash_ = lambda n: frac(math.sin(n * 127.1) * 43758.5453)
def pole(G, a, b, r0, r1, skin, long=True, n=12, step=.13, wild=.10, bow=.012, col=(1, 1, 1), ends=("END0", "END1"), roll=0.0, knobs=4, broken=(0, 0), hew=None, worn=None, endk=.95):
    """A peeled pole from a to b: never round, never straight, stubs where its limbs were, thinner to one end; sawn ends or (broken) snapped ones. Its skin's middle lies on top."""
    a, b = Vector(a), Vector(b); d, u, v = frame(b - a); L = (b - a).length; s = rr(0, 900); m = max(3, round(L / step)); bu, bv = rr(-bow, bow) * L, rr(-bow, bow) * L; K_ = [(rr(.08, .92) * L, rr(0, 2 * pi), rr(.12, .30)) for _ in range(knobs)]; rows = []
    x, y, w, h = G.lay[skin]; lenx = (w if long else h) - .01; off = rr(0, max(0, lenx - L)); turn_ = rr(0, 1) < .5; mid = lambda t: a + d * (L * t) + u * (bu * math.sin(pi * t) + .010 * fbm((t * L, s, 0), .7)) + v * (bv * math.sin(pi * t) + .010 * fbm((t * L, s, 9), .7))
    for i in range(m + 1):
        t = i / m; r = lerp(r0, r1, t); c = mid(t); row = []
        for j in range(n):
            w_ = 2 * pi * j / n - pi / 2 + roll; e = u * math.cos(w_) + v * math.sin(w_); q = r * (1 + wild * 1.5 * fbm((math.cos(w_) * .5 + s, math.sin(w_) * .5, t * L * 1.3), .5, 4))
            for at, an, k in K_: q += r * k * math.exp(-((t * L - at) / .055) ** 2) * max(0, math.cos(w_ - an)) ** 4
            if hew: q = min(q, r * hew[1] / max(.05, math.cos(w_ - hew[0]))) if math.cos(w_ - hew[0]) > .3 else q
            p = c + e * q
            if i in (0, m) and broken[i == m]: p += d * (1 if i else -1) * (broken[i == m] * r * (1.5 * max(-.5, fbm((math.cos(w_) * .8 + s, math.sin(w_) * .8, 3), .6, 2)) + .28 * fbm((math.cos(w_) * 3 + s, math.sin(w_) * 3, 7), .6)) ) # (one slanting break, a little ragged)
            row.append(worn(p) if worn else p)
        rows.append(row)
    T = lambda i, j: tuple(q * (.80 + .20 * math.sin(2 * pi * j / n - pi / 2) ) for q in col) if long else col
    ux = lambda t: (off + t * L) if not turn_ else (off + L - t * L); G.grid(rows, (lambda i, j: (x + .005 + min(lenx, ux(i / m)), y + .002 + j / n * (h - .004))) if long else (lambda i, j: (x + .002 + j / n * (w - .004), y + h - .005 - min(lenx, i / m * L))), T, True, True)
    for i, sg, r, cell, br in ((0, -1, r0, ends[0], broken[0]), (m, 1, r1, ends[1], broken[1])):
        ex, ey, ed, _ = G.lay[cell]; ring = rows[i]; c = sum(ring, Vector()) / n; big = max((q - c).length for q in ring); rl = rr(0, 6.28); uv = lambda p: (lambda X, Y: (ex + ed / 2 + (X * math.cos(rl) - Y * math.sin(rl)) / big * ed * .455, ey + ed / 2 + (X * math.sin(rl) + Y * math.cos(rl)) / big * ed * .455))((p - c).dot(u), (p - c).dot(v)); gx, gy = x + .2 + rr(0, 1.5), y + .02; uv = (lambda p: (gx + (p - c).dot(d), gy + (h - .04) * (.5 + .5 * (p - c).dot(u) / big) if long else y)) if br > .4 and long else uv; lip = [c + (q - c) * .93 + d * sg * r * .07 for q in ring]; col_ = tuple(q * endk for q in col); base = len(G.V)
        G.add(list(ring) + lip, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], [[uv(ring[j]), uv(ring[(j + 1) % n]), uv(lip[(j + 1) % n]), uv(lip[j])] for j in range(n)], tuple(.8 * q for q in col_)); G.disc(lip, uv, col_, c + d * sg * r * (.09 - (br > 0) * .35 - (br > .4) * .5))
    return mid
def staple(G, c, along, out, w=.016, r=.0021, T=(1, 1, 1)):
    d, u, v = frame(along); out = Vector(out).normalized(); c = Vector(c); q = [(-w / 2, -.012), (-w / 2, .004), (-w / 2 + .003, .0085), (0, .0100), (w / 2 - .003, .0085), (w / 2, .004), (w / 2, -.012)]; rod(G, [c + Vector(along).normalized() * a + out * b for a, b in q], r, "WIRE", 5, T, False)
def nail(G, c, out, r=.0065, proud=.003, T=(1, 1, 1)): turned(G, Vector(c) - Vector(out).normalized() * .01, out, [(r * .4, 0), (r * .4, .01 + proud), (r, .01 + proud + .0004), (r * .96, .0118 + proud), (r * .5, .0128 + proud), (.0001, .013 + proud)], "IRON", 8, T)
def fence():
    G = Made(WOOD); W_ = Made(WOOD); z = 7.7; barb = []
    for run, (a, b) in enumerate(((-19, -1.1), (2.9, 20))): # (as before: what is built round it, and what stops a walker, stays where it is)
        n = round((b - a) / 2.5); at = lambda i: (a + (b - a) * i / n, z + math.sin(i * 2.1 + a) * .12); hold = []
        for i in range(n + 1):
            x, zz = at(i); hs = lambda k: hash_(i * 7.3 + a + k); top = 1.10 + hs(1) * .20; lx, lz = (hs(2) - .5) * .20, (hs(3) - .5) * .16; r = .060 + .020 * hs(4); short = hs(5) < .12
            if short: top *= .86
            worn = lambda p, tp=top: Vector((p.x, p.y, p.z - (.012 * max(0, fbm((p.x * 9, p.y * 9, 1), .3)) if p.z > tp - .03 else 0)))
            pole(G, P(x, -.14, zz), P(x + lx, top, zz + lz), r * 1.12, r * .94, "POST%d" % (hs(6) < .5), False, 14, .10, .10, .012, tone(1.0, .015, .14), ("END3", ("END0", "END1", "END2", "END3")[int(hs(7) * 4)]), rr(0, 6.28), 3, (0, .5 if short else .12 * hs(8)), None, worn, .8); hold.append((x, zz, lx, lz, top, r)); s_ = lambda y: P(x + lx * (y + .14) / (top + .14), y, zz + lz * (y + .14) / (top + .14)) # (the post's own line)
            if hs(9) < .55: # (moss cushions and a tuft at the foot)
                g0 = P(x, 0, zz)
                for q in range(3): an = rr(0, 6.28); cushion(G, g0 + Vector((math.cos(an) * (r + .02), math.sin(an) * (r + .02), rr(0, .02))), rr(.03, .055))
        for i in range(n):
            (x, zz, lx, lz, top, r), (x2, z2, lx2, lz2, top2, r2) = hold[i], hold[i + 1]
            for k, y in enumerate((.42, .74, 1.03)):
                h = lambda e: hash_(i * 13.7 + k * 3.1 + a + e); fall = h(1) < .13; gone = run == 0 and i == 3 and k == 2; q = .038 + .017 * h(2); skin = "RAIL%d" % int(h(3) * 5); ya, yb = y + (h(4) - .5) * .11, y + (h(5) - .5) * .11 - (.30 + .08 * k if fall else 0); ya = min(ya, top - .05); yb = min(yb, top2 - .05)
                oa, ob = .06 + .20 * h(6), .06 + .22 * h(7); flip = h(8) < .5; r0, r1 = (q, q * .74) if flip else (q * .74, q); side = r + .030 + .010 * k; f0, f1 = (ya + .14) / (top + .14), (yb + .14) / (top2 + .14); dx = (yb - ya) / 2.5
                pa, pb = P(x - oa + lx * f0, ya - oa * dx, zz + lz * f0 + side), P(x2 + ob + lx2 * f1, yb + ob * dx, z2 + lz2 * f1 + r2 + .030 + .010 * k)
                if gone: pa, pb = P(x + .55, .05, zz + .32), P(x2 + .42, .045, z2 + .52) # (this one has come down and lies in the grass)
                snap = h(9) < .16 and not gone and not fall; col = tone(1.0, .02, .16)
                if snap: # (broken through, its two halves hanging)
                    m = lerp(.35, .65, h(10)); pm = pa.lerp(pb, m); pole(G, pa, pm + Vector((0, 0, -(.235 if k else .36) - .02 * h(11))), r0, lerp(r0, r1, m), skin, True, 12, .16, .11, .010, col, ("END2", "END1"), 0, 3, (.1, 1.0)); pole(G, pm + Vector((.06, -.02, -(.215 if k else .37) - .03 * h(12))), pb, lerp(r0, r1, m), r1, skin, True, 12, .16, .11, .010, col, ("END1", "END0"), 0, 3, (1.0, .15))
                else: pole(G, pa, pb, r0, r1, skin, True, 12, .16, .11, .012, col, (("END0", "END2", "END1")[int(h(13) * 3)], ("END0", "END2", "END3")[int(h(14) * 3)]), rr(-.4, .4), 5, (.25 * (h(15) < .3), .25 * (h(16) < .3)), (rr(0, 6.28), rr(.62, .86)) if h(17) < .4 else None)
                if gone: continue
                for e, (px, py, pz, rad) in enumerate(((x + lx * f0, ya, zz + lz * f0 + side, r0), (x2 + lx2 * f1, yb, z2 + lz2 * f1 + r2 + .030 + .010 * k, r1))):
                    if e and fall:
                        if h(18) < .6: rod(W_, [P(px + .004, y_, pz - .02 + .004 * math.sin(y_ * 60)) for y_ in [py + .10, py + .06, py + .02, py - .01]], .0021, "WIRE", 5, tone(.9), False) # (the nail drew, a twist of wire was put on)
                        continue
                    nail(W_, P(px + rr(-.012, .012), py + rr(-.01, .01), pz + rad * .96), P(0, 0, 1), .007, rr(.0, .006), tone(.85, .03))
                if h(19) < .28: # (mended: wound round post and rail with wire)
                    c = P(x + lx * f0, ya, zz + lz * f0 + side * .55); ho, ve = side * .5 + r0 + .012, r0 + .008; rod(W_, [c + Vector((rr(-.004, .004) + .011 * math.sin(t * .5), -math.cos(t) * (ho + .02), math.sin(t) * ve * 1.25)) for t in [q_ * .4488 * (1.5 if PHONE else 1) for q_ in range(29 if PHONE else 43)]], .0019, "WIRE", 5, tone(.85, .02), False)
        # two strands on the track's far side: barbed above, smooth below, stapled to every post, sagging, the upper one parted once
        for k, y in enumerate((.92, .56)):
            for i in range(n):
                if run == 0 and k == 0 and i == 4: continue
                (x, zz, lx, lz, top, r), (x2, z2, lx2, lz2, top2, r2) = hold[i], hold[i + 1]; yy0, yy1 = min(y + .03 * hash_(i + k * 9 + a), top - .1), min(y + .03 * hash_(i + 1 + k * 9 + a), top2 - .1); fa, fb = (yy0 + .14) / (top + .14), (yy1 + .14) / (top2 + .14); A_, B_ = P(x + lx * fa, yy0, zz + lz * fa - r - .004), P(x2 + lx2 * fb, yy1, z2 + lz2 * fb - r2 - .004); sag = rr(.03, .10) * (1.4 if k else 1); N_ = 7 if PHONE else 16; line = lambda t: A_.lerp(B_, t) + Vector((0, .006 * math.sin(t * 21 + i), -sag * 4 * t * (1 - t)))
                if k: rod(W_, [line(t / N_) for t in range(N_ + 1)], .0021, "WIRE", 3 if PHONE else 4, tone(.95, .02, .1), False)
                else:
                    N2 = 9 if PHONE else 40; bend_ = abs((x + x2) / 2 - 1) < 9 and not PHONE # (two wires twisted, a four-pointed barb every five inches)
                    for ph in (0,) if PHONE else (0, pi): rod(W_, [line(t / N2) + Vector((0, 0 if PHONE else math.cos(t * 1.95 + ph) * .0017, 0 if PHONE else math.sin(t * 1.95 + ph) * .0017)) for t in range(N2 + 1)], .0021 if PHONE else .00125, "WIRE", 3, tone(.95, .03, .1), False)
                    L = (B_ - A_).length; q = .06
                    while q < L - .05:
                        c = line(q / L); d, u, v = frame(line(min(1, q / L + .01)) - line(q / L)); tw = rr(0, 6.28)
                        if not PHONE or abs(x - 1) < 9: rod(W_, [c + d * (-.005 + .0025 * j) + (u * math.cos(tw + j * 2.1) + v * math.sin(tw + j * 2.1)) * .0036 for j in range(3 if PHONE else 5)], .0016 if PHONE else .0011, "WIRE", 3, (.9, .88, .86), False)
                        for s in (-1, 1):
                            for o in (0, 2.0)[:2 if bend_ else 1]: e = u * math.cos(tw + o) + v * math.sin(tw + o); G_ = c + d * s * .004; rod(W_, [G_ - e * .003, G_ + e * s * .0165 + d * s * .005], lambda t: .0011 * (1 - .75 * t), "WIRE", 3, (.95, .92, .9), False)
                        q += .127
                staple(W_, A_ + Vector((0, 0, 0)), (.25, 0, 1), P(0, 0, -1), .018, .0018, tone(.9))
    cushion_seed = 0; return G, W_
def cushion(G, c, r, flat=.5):
    """A cushion of moss."""
    x, y, w, h = G.lay["MOSS"]; s = rr(0, 99); n, m = 10, 4; q = rr(0, w - .1), rr(0, h - .1); rows = [[Vector(c) + Vector((math.cos(2 * pi * j / n), math.sin(2 * pi * j / n), 0)) * r * math.cos(e) * (1 + .3 * fbm((j * .7, s, 0), 1)) + Vector((0, 0, r * flat * math.sin(e) * (1 + .3 * fbm((j, i, s), 1)))) for j in range(n)] for i, e in enumerate([k / m * 1.5 for k in range(m + 1)])]; tri = lambda t: 1 - abs(2 * t - 1)
    G.grid(rows, lambda i, j: (x + q[0] + .004 + tri(j / n) * .08, y + q[1] + .004 + i / m * .08), (.95, .95, .95), True)
# ---- the boards between the rails -------------------------------------------------------
def boards():
    """Nine, a gap for the flanges inside each rail; every one hollowed by feet, its ends eaten, no two at one height."""
    G = Made(WOOD); cx, Z, L = 1.3, 10.2, 2.6; sd = .055; H = .13
    for k, dz in enumerate((-1.193, -.932, -.523, -.262, 0, .26, .522, .934, 1.196)):
        skin = k % 3; x, y, w, h = WOOD[f"BOARD{skin}"]; end = k // 3 % 2; wide = (.250, .243, .252, .246, .254, .245, .250, .244, .251)[k]; hw = wide / 2; s = rr(0, 900); y0 = .291 + rr(-.005, .004); tilt = rr(-.018, .018); yaw = rr(-.004, .004); dx = rr(-.05, .05); m = 26; worn = .4 + .6 * math.exp(-(dz / .9) ** 2); chips = [(rr(-1.25, 1.25), rr(.05, .22), rr(.008, .026), R.choice((-1, 1))) for _ in range(4)]; e0, e1 = rr(.0, .05), rr(.0, .05); rows, run = [], []; col = tone(1.0, .02, .20)
        prof = [(-1, -H), (-1, -.05), (-1, -.013), (-.985, -.004), (-.95, 0), (-.5, 0), (0, 0), (.5, 0), (.95, 0), (.985, -.004), (1, -.013), (1, -.05), (1, -H)]; vs = [.0, .040, sd - .010, sd - .004, sd, sd + .11 * .62, .18, .36 - sd - .068, .36 - sd, .36 - sd + .004, .36 - sd + .010, .320, .36]
        for i in range(m + 1):
            t = i / m * 2 - 1; X = t * (L / 2 - (e0 if t < 0 else e1)); near = min(1, (1 - abs(t)) * L / 2 / .10); row = []
            for q, o in prof:
                zz = q * hw; top = o > -.02; bite = sum(c * max(0, 1 - ((X - a) / b) ** 2) for a, b, c, sg in chips if q * sg > .9) if top else 0; dip = (.007 * worn * math.exp(-((X - .05) / .75) ** 2) * (1 - q * q * .5) + .0022 * fbm((X * 2.5, zz * 12, s), .5) + .020 * (1 - near) ** 2 + bite * .8) if top else 0; row.append(P(cx + dx + X + (.012 * fbm((zz * 30, s, t > 0), .5) if i in (0, m) else 0) - yaw * zz, y0 + o - dip + tilt * zz, Z + dz + zz * (1 - .05 * (1 - near)) - math.copysign(bite, q) + yaw * X + .003 * fbm((X, s, 4), .6)))
            rows.append(row)
        ux = lambda i: x + .05 + (1 - i / m if end else i / m) * 2.6; uy = lambda j: y + (vs[j] if not end else .36 - vs[j]); G.grid(rows, lambda i, j: (ux(i), uy(j)), col)
        for i, sg in ((0, -1), (m, 1)): ex, ey, ed, _ = WOOD["END%d" % (k * 3 % 4)]; ring = rows[i]; f = list(range(len(ring))); G.add(ring, [tuple(f if sg > 0 else f[::-1])], [[(ex + .015 + vs_ * .15, ey + .02 + (y0 - ring[j].z) * .8) for j, vs_ in (((j, (prof[j][0] + 1) / 2) for j in f) if sg > 0 else ((j, (prof[j][0] + 1) / 2) for j in f[::-1]))]], tuple(.62 * c for c in col))
        for i, xq in enumerate((.15, .77, 1.40, 2.02, 2.52)): # (boat spikes, their square heads hammered and polished, two have worked up)
            for q in ((-.5, .5) if hash_(k * 5 + i) < .4 else (R.choice((-.45, .4, 0)),)):
                X = (xq + .05 - 1.35); up = .014 if hash_(k * 3.3 + i * 7) < .07 else rr(-.001, .003); dip = .007 * worn * math.exp(-((X - .05) / .75) ** 2); c = P(cx + dx + X, y0 - dip + up, Z + dz + q * hw); a = rr(0, 1.5); u_ = Vector((math.cos(a), math.sin(a), rr(-.05, .05))); v_ = Vector((-math.sin(a), math.cos(a), rr(-.05, .05))); brick(G, c, (u_, v_, u_.cross(v_)), (.019, .019, .012 + 2 * max(0, up)), "IRON", tone(.95 if up < .01 else 1.1, .02), .003)
    return G
# ---- the telegraph -------------------------------------------------------------------------
POLES = [(x, 13.1 + (i % 2) * .12) for i, x in enumerate((-58, -34.5, -11.2, 18, 40, 62))] # (as yard.js has them)
def telegraph():
    """Six tarred poles, on each two arms on iron braces, glass on oak pins; four wires that sag from one to the next."""
    G, W_ = Made(WOOD), Made(WOOD); ties = []
    for i, (x, z) in enumerate(POLES):
        near = 2 <= i <= 3; tall = 7.6 + .35 * math.sin(i * 2.7); c = P(x, 0, z); r0, r1 = .152, .102; n = 18 if near else 10; Z = [-.25, 0, .06, .3, .8] + [1.3 + j * .7 for j in range(int((tall - 1.3) / .7))] + [tall - .02, tall]; s = rr(0, 900); X0, Y0, W0, H0 = WOOD["POLE"]; rows = []; tri = lambda t: 1 - abs(t % 2 - 1); tilt = Matrix.Rotation(.018 * math.sin(i * 5 + 1), 4, "Y") @ Matrix.Rotation(.014 * math.sin(i * 3.1), 4, "X"); mv = Matrix.Translation(c) @ tilt @ Matrix.Rotation(.05 * math.sin(i * 7), 4, "Z"); n0, w0 = len(G.V), len(W_.V)
        for zz in Z: t = max(0, zz) / tall; r = lerp(r0, r1, t) * (.93 if zz == tall else 1) + .02 * max(0, .3 - zz) * (zz < .3); rows.append([Vector((math.cos(2 * pi * j / n) * r * (1 + .06 * fbm((math.cos(2 * pi * j / n), math.sin(2 * pi * j / n), zz * .5 + s), .8)) + .02 * math.sin(zz * .7 + i), math.sin(2 * pi * j / n) * r * (1 + .06 * fbm((math.cos(2 * pi * j / n), math.sin(2 * pi * j / n), zz * .5 + s), .8)), zz)) for j in range(n)])
        T = lambda a, j: (lambda q: (.75 + .45 * q, .75 + .43 * q, .75 + .40 * q))(sms(Z[a], 2.0, 6.5) if Z[a] > .25 else -.35); G.grid(rows, lambda a, j: (X0 + .01 + tri(Z[a] / 2.86 + .1) * 2.86, Y0 + .004 + tri(j / n * 2) * (H0 - .008)), T, True); top = rows[-1]; ex, ey, ed, _ = WOOD["END3"]; G.disc(top, lambda p: (ex + ed / 2 + p.x / r1 * ed * .42, ey + ed / 2 + p.y / r1 * ed * .42), (.8, .8, .8), Vector((.02 * math.sin(tall * .7 + i), 0, tall + .03)))
        for lvl, (za, half) in enumerate(((tall - .30, 1.0), (tall - .92, .78))):
            ax_, ay, aw, ah = WOOD["ARM"]; lean = .02 * math.sin(i * 4 + lvl) + (.055 if (i, lvl) == (3, 1) else 0); at = lambda o, up, out=0: Vector((-.118 - out, o * math.cos(lean), za + up + o * math.sin(lean))) # (across the track's line, on the pole's -x side)
            u_, v_, o_ = Vector((0, math.cos(lean), math.sin(lean))), Vector((0, -math.sin(lean), math.cos(lean))), Vector((1, 0, 0)); sec = [(-.044, -.055), (.044, -.055), (.048, -.050), (.048, .040), (.030, .057), (-.030, .057), (-.048, .040), (-.048, -.050)]; rn = [0]
            for p, q in zip(sec, sec[1:] + sec[:1]): rn.append(rn[-1] + math.dist(p, q))
            m = 8; rows = [[at((q / m * 2 - 1) * half, b * (1 + .03 * fbm((q, b * 9, s), 1)) - .01 * (q / m * 2 - 1) ** 2, a) for a, b in sec] for q in range(m + 1)]; G.grid(rows, lambda a, j: (ax_ + .02 + a / m * half * 2, ay + .005 + rn[j]), tone(1.0, .02), True)
            for q, sg in ((0, -1), (m, 1)): f = list(range(8)); f = f if sg > 0 else f[::-1]; G.add(rows[q], [tuple(f)], [[(ex + ed / 2 + sec[j][0], ey + ed / 2 + sec[j][1]) for j in f]], (1.1, 1.05, 1))
            turned(G, at(0, 0, .049), (-1, 0, 0), [(.026, 0), (.026, .004), (.012, .0045), (.012, .018), (.0001, .019)], "IRON", 8, tone(.8), flat=6)
            for sg in (-1, 1): # (flat iron braces down to the pole)
                p0, p1 = at(sg * half * .55, -.02, .052), Vector((-.108, sg * .02, za - .42)); d = p1 - p0; brick(G, (p0 + p1) / 2, (d, d.cross(Vector((1, 0, 0))), (1, 0, 0)), (d.length + .04, .032, .006), "IRON", tone(.75, .03), .001)
            for q, o in enumerate((-.90, .90) if lvl == 0 else (-.86, .86)):
                o *= half; p = at(o, .055); miss = (i, lvl, q) == (2, 1, 1); turned(G, p, v_, [(.017, -.01), (.016, .05), (.012, .105)], "ARM", 7, tone(.9)) # (the pin; one has lost its glass)
                if miss: ties.append((i, lvl, q, None)); continue
                T_ = tone(1.0, 0, .12); T_ = T_ if hash_(i * 3 + lvl + q * 5) < .75 else (T_[0] * 3.0, T_[1] * 1.15, T_[2] * 1.05); turned(G, p + v_ * .040, v_, [(.030, .006), (.046, .0), (.0485, .004), (.046, .034), (.040, .042), (.033, .050), (.034, .058), (.040, .062), (.040, .069), (.030, .082), (.016, .090), (.0001, .092)], "GLASS", 16 if near else 9, T_); tie = p + v_ * .040 + v_ * .054
                rod(W_, [tie + Vector((math.cos(e) * .036, math.sin(e) * .036, .002 * e / 6)) for e in [f_ * .7 for f_ in range(10)]], .0028, "WIRE", 4, (.9, .9, .9), False); ties.append((i, lvl, q, mv @ (tie + o_ * -.036 * 0 + u_ * .036 * (1 if q else -1))))
        if near: # (climbing irons, a tin number without a name, a ground wire down one side, old staples and a guy for a line that is gone)
            for q in range(7): an = pi / 2 * (1 if q % 2 else -1) + .2; h_ = 2.3 + q * .42; r = lerp(r0, r1, h_ / tall); e = Vector((math.cos(an), math.sin(an), 0)); rod(G, [e * (r - .03) + Vector((0, 0, h_)), e * (r + .11) + Vector((0, 0, h_ + .004)), e * (r + .118) + Vector((0, 0, h_ + .012)), e * (r + .12) + Vector((0, 0, h_ + .034))], .0085, "IRON", 7, tone(.85))
            for q in range(3): brick(G, Vector((.0, r0 * .985, 1.72 - q * .055)), ((1, 0, 0), (0, 0, 1), (0, 1, 0)), (.045, .048, .0015), "WIRE", (2.6, 2.6, 2.5), .0004)
            an = 2.4; rod(W_, [Vector((math.cos(an + .03 * math.sin(h_ * 3)) * (lerp(r0, r1, max(0, h_) / tall) * 1.05 + .004), math.sin(an + .03 * math.sin(h_ * 3)) * (lerp(r0, r1, max(0, h_) / tall) * 1.05 + .004), h_)) for h_ in [-.05 + .3 * f_ for f_ in range(26)] if h_ < tall], .003, "WIRE", 4, tone(.9), False)
        moved(G, mv, n0); moved(W_, mv, w0)
        if near:
            for q in range(4): an = rr(0, 6.28); cushion(G, c + Vector((math.cos(an) * (r0 + .02), math.sin(an) * (r0 + .02), 0)), rr(.04, .08))
    at = {(i, l, q): p for i, l, q, p in ties}
    for i in range(len(POLES) - 1):
        for l in (0, 1):
            for q in (0, 1):
                a, b = at[(i, l, q)], at[(i + 1, l, q)]
                if a is None or b is None: # (its glass is gone: the wire lies on the arm)
                    k = (i, l, 0) if a is None else (i + 1, l, 0); oth = at[k]; pz = POLES[k[0]]; low = Vector((oth.x, -2 * pz[1] - oth.y, oth.z - .035)); a, b = (low, b) if a is None else (a, low)
                L = (b - a).length; sag = (L / 24) ** 2 * (.62 + .10 * hash_(i * 5 + l * 3 + q)); n = 14 if PHONE else 26; rod(W_, [a.lerp(b, t / n) - Vector((0, 0, sag * 4 * t / n * (1 - t / n))) for t in range(n + 1)], .0062, "WIRE", 3 if PHONE else 4, (.55, .55, .56), False)
    return G, W_

# ---- the signals ------------------------------------------------------------------------------
SIGNALS = ((41, 10.2 - 2.35, -1), (-36, 10.2 + 2.35, 1)) # (x, z, which way it looks: as signal.js has them)
def signal(G, n, x, z, to):
    """One: its concrete foot, a jointed mast, the ladder behind, three lenses under hoods on a black board, a number, its pipe of cables, and the box its relays are in. Built with its face to +z."""
    n0 = len(G.V); V = lambda a, b, c: Vector((a, -c, b)); lens = lambda e: 1.3 + 1.878 + 1.55 + e * .356; TOP = 5.62; Xa, Ya, Za = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1); col = tone(1, 0, .06)
    brick(G, V(0, .08, 0), (Xa, Za, Ya), (.64, .64, .56), "CONC", (.95, .95, .93), .022); turned(G, V(0, .36, 0), Ya, [(.20, -.01), (.20, .028), (.192, .036), (.115, .05), (.10, .14), (.094, .22), (.094, .25), (.0725, .256)], "MAST", 24, col)
    for a in (-1, 1):
        for b in (-1, 1): turned(G, V(a * .125, .385, b * .125), Ya, [(.026, 0), (.026, .024), (.013, .025), (.013, .06), (.011, .064), (.0001, .065)], "RUST", 8, tone(.8), flat=6)
    turned(G, V(0, .60, 0), Ya, [(.0712, 0), (.0708, 1.0), (.0705, 2.0)], "MAST", 22, col); turned(G, V(0, 2.58, 0), Ya, [(.0705, 0), (.088, .004), (.088, .10), (.0665, .105)], "MAST", 20, tone(.9)); turned(G, V(0, 2.66, 0), Ya, [(.0660, 0), (.0655, 1.5), (.065, TOP - 2.66), (.080, TOP - 2.655), (.080, TOP - 2.62), (.045, TOP - 2.58), (.020, TOP - 2.565), (.026, TOP - 2.53), (.016, TOP - 2.50), (.0001, TOP - 2.495)], "MAST", 22, col)
    for e in (-1, 1): brick(G, V(.204 * e, 2.92, -.297), (Ya, Xa, Za), (5.10, .010, .052), "BAR", col, .002) # the ladder
    q = .62
    while q < 5.3: rod(G, [V(-.204, q, -.297), V(.204, q, -.297)], .0095, "RUST" if hash_(q * 31 + n) < .35 else "BAR", 7, tone(.95), False); q += .292
    for y in (1.66, 3.24, 4.79): # (iron straps from the mast to it)
        turned(G, V(0, y - .03, 0), Ya, [(.068, 0), (.080, .002), (.080, .058), (.068, .06)], "BAR", 18, tone(.85))
        for e in (-1, 1): a, b = V(.055 * e, y, -.045), V(.199 * e, y, -.297); d = b - a; brick(G, (a + b) / 2, (d, Ya, d.cross(Ya)), (d.length, .040, .008), "BAR", tone(.9), .001)
    # the board behind the lenses, round at both ends, the housing before and behind it
    y0, y1 = lens(0), lens(2); R0 = .30; seg = 14; out = [V(R0 * math.cos(pi * k / seg), y1 + R0 * math.sin(pi * k / seg), 0) for k in range(seg + 1)] + [V(-R0 * math.cos(pi * k / seg), y0 - R0 * math.sin(pi * k / seg), 0) for k in range(seg + 1)]; hx, hy, hw, hh = IRON["HEAD"]; uv = lambda p: (hx + hw / 2 + p.x, hy + hh / 2 - (p.z - (y0 + y1) / 2)); m = len(out)
    for zf, sg in ((.402, 1), (.396, -1)): f = tuple(range(m)); ring = [p + Za * zf for p in out]; G.add(ring, [f if sg > 0 else f[::-1]], [[uv(ring[i]) for i in (f if sg > 0 else f[::-1])]], (1, 1, 1))
    G.grid([[p + Za * zf for p in out] for zf in (.402, .396)], lambda i, j: (hx + .02 + j / m * .6, hy + .02 + i * .006), (.8, .8, .8), True); mid_ = (y0 + y1) / 2
    brick(G, V(0, mid_, .235), (Ya, Xa, Za), (1.16, .40, .33), "HEAD", (1, 1, 1), .02); brick(G, V(0, mid_, .068), (Ya, Xa, Za), (1.10, .35, .012), "HEAD", (.9, .9, .9), .003)
    for y in (y0 - .16, mid_, y1 + .16): turned(G, V(.19, y - .035, .075), Ya, [(.012, 0), (.012, .07)], "RUST", 8, tone(.8)) # (the door's hinges and its lock at the back)
    brick(G, V(-.165, mid_, .055), (Ya, Xa, Za), (.06, .025, .02), "RUST", tone(.8), .003)
    for e in (y0 - .30, y1 + .05): brick(G, V(0, e, .085), (Xa, Ya, Za), (.17, .07, .15), "HEAD", (.9, .9, .9), .006); turned(G, V(0, e - .035, 0), Ya, [(.066, 0), (.084, .002), (.084, .068), (.066, .07)], "HEAD", 18, (.9, .9, .9))
    for e in range(3):
        y = lens(e); c = V(0, y, 0); turned(G, c + Za * .40, Za, [(.170, 0), (.170, .020), (.160, .032), (.128, .034), (.122, .026)], "HEAD", 28, (1, 1, 1), up=(0, 0, 1)); gx, gy, gw, _ = IRON["GLASS"]; ring = [c + Za * .424 + Xa * math.cos(2 * pi * k / 28) * .125 + Ya * math.sin(2 * pi * k / 28) * .125 for k in range(28)]; G.disc(ring, lambda p: (gx + gw / 2 + p.x * .85, gy + gw / 2 - (p.z - y) * .85), (1, 1, 1), c + Za * .447) # (bezel and glass)
        for k in range(4): an = pi / 4 + k * pi / 2; turned(G, c + Za * .42 + Xa * math.cos(an) * .152 + Ya * math.sin(an) * .152, Za, [(.010, 0), (.010, .014), (.0001, .015)], "RUST", 6, tone(.7), flat=6)
        n_ = 18; op = 2.36; dent = .012 * hash_(e + n * 3.3); arc = lambda t, r, z_: c + Xa * math.sin((t * 2 - 1) * op) * r + Ya * (math.cos((t * 2 - 1) * op) * r - .10 * (z_ - .43) - dent * (z_ - .43) / .3 * math.exp(-((t - .55) / .12) ** 2) * 1.5) + Za * z_; far = lambda t: .43 + .31 * (1 - .62 * abs(t * 2 - 1) ** 2.4) # (the hood: rolled sheet, longer above than below)
        for r_, cell, fl in ((.158, "HEAD", False), (.1545, "INNER", True)): bx, by, bw, bh = IRON[cell]; G.grid([[arc(j / n_, r_, lerp(.41, far(j / n_), i / 5)) for j in range(n_ + 1)] for i in range(6)], lambda i, j: (bx + .01 + j / n_ * min(.62, bw - .02), by + .05 + .32 * e % .6 + i / 5 * .30), (1, 1, 1), flip=fl)
        G.grid([[arc(j / n_, r_, far(j / n_)) for j in range(n_ + 1)] for r_ in (.158, .1545)], lambda i, j: (IRON["RUST"][0] + .01 + j / n_ * .3, IRON["RUST"][1] + .02 + i * .004), (.9, .9, .9))
    # the pipe up to it, the number, the box beside with its own pipes
    rod(G, [V(.105, .30, .02), V(.105, 1.0, .02), V(.10, 2.0, .02), V(.10, 3.6, .02), V(.10, 4.05, .03), V(.08, 4.20, .09), V(.06, 4.30, .19), V(.05, 4.42, .22)], .019, "BAR", 9, tone(.9))
    for y in (.95, 1.95, 3.0, 3.9): brick(G, V(.06, y, .035), (Xa, Ya, Za), (.13, .028, .05), "RUST", tone(.8), .002)
    px_, py_, pw, _ = IRON["PLATE"]; y = 2.24; pl = [V(a * .10, y + b * .1025, .0815) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; oy = py_ + .21 * n; q = [(px_ + (a + 1) / 2 * .2, oy + .205 - (b + 1) / 2 * .205) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; G.add(pl, [(0, 1, 2, 3)], [q]); back = [p - Za * .003 for p in pl]; G.add(back, [(3, 2, 1, 0)], [[(IRON["BAR"][0] + .02 + k * .03, IRON["BAR"][1] + .1) for k in range(4)]], (.6, .6, .6)); G.grid([pl, back], lambda i, j: (px_ + .002 + j * .04, oy + .002 + i * .002), (.7, .7, .7), True); brick(G, V(0, y, .074), (Ya, Xa, Za), (.23, .03, .008), "BAR", tone(.8), .001)
    side = -1.25; by = .12; brick(G, V(side, .03, -.1), (Xa, Za, Ya), (.95, .72, .30), "CONC", (.92, .92, .9), .02); w, d, h = .78, .50, 1.36; B = V(side, by + .06 + h / 2, -.1)
    for f, (nrm, cell) in enumerate(((Za, "BOXF"), (-Za, "BOXS"), (Xa, "BOXS"), (-Xa, "BOXS"))):
        r_ = Ya.cross(nrm); ww, dd = (w, d) if f < 2 else (d, w); bx, by_, bw, bh = IRON[cell]; ring = [B + nrm * dd / 2 + r_ * a * (ww / 2 - .004) + Ya * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; G.add(ring, [(0, 1, 2, 3)], [[(bx + .002 + (a + 1) / 2 * (bw - .004), by_ + .002 + (1 - (b + 1) / 2) * (bh - .004)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]) # (its face: doors, vents, hinges)
        c0 = B + nrm * (dd / 2 - .004) + r_ * ww / 2; G.add([ring[1], c0 - Ya * h / 2, c0 + Ya * h / 2, ring[2]], [(0, 1, 2, 3)], [[(bx + bw - .004, by_ + bh - .004), (bx + bw - .002, by_ + bh - .004), (bx + bw - .002, by_ + .004), (bx + bw - .004, by_ + .004)]], (.8, .8, .8))
        c1 = B + nrm * (dd / 2 - .004) - r_ * ww / 2; G.add([c1 - Ya * h / 2, ring[0], ring[3], c1 + Ya * h / 2], [(0, 1, 2, 3)], [[(bx + .002, by_ + bh - .004), (bx + .004, by_ + bh - .004), (bx + .004, by_ + .004), (bx + .002, by_ + .004)]], (.8, .8, .8))
    brick(G, B + Ya * (h / 2 + .02), (Xa, Za, Ya), (w + .10, d + .12, .035), "BOXS", tone(.95), .006); brick(G, B + Ya * (h / 2 + .045), (Xa, Za, Ya), (w * .6, d * .6, .03), "BOXS", tone(.95), .01); turned(G, B + Ya * (h / 2 + .055), Ya, [(.05, 0), (.05, .05), (.085, .06), (.085, .075), (.03, .10), (.0001, .102)], "BAR", 14, tone(.9))
    brick(G, B + Za * (d / 2 + .012) + Xa * .035, (Xa, Ya, Za), (.10, .022, .010), "RUST", tone(.8), .002); brick(G, B + Za * (d / 2 + .02) + Xa * .02 - Ya * .045, (Xa, Ya, Za), (.045, .05, .018), "RUST", tone(1.1), .005); rod(G, [B + Za * (d / 2 + .02) + Xa * (.02 + .013 * math.cos(a)) + Ya * (-.02 + .028 * math.sin(a)) for a in [pi * k / 6 for k in range(7)]], .0035, "BAR", 6, (1.2, 1.2, 1.2), False)
    for k, o in enumerate((-.16, .02, .19)): rod(G, [V(side + .385, .55 + .12 * k, -.1 + o * .8), V(side + .47 + .04 * k, .50 + .12 * k, -.1 + o * .7), V(side + .56 + .05 * k, .20, -.08 + o * .5), V(side + .74, .06 + .02 * k, -.05 + o * .4), V(-.34, .09 + .03 * k, o * .3), V(-.30, .30 + .02 * k, o * .25), V(-.12, .38 + .02 * k, o * .2)], .016 - .003 * k, "CABLE", 8, tone(1.2)) # (cables, hung slack from one to the other)
    moved(G, Matrix.Translation(P(x, 0, z)) @ Matrix.Rotation(to * pi / 2 + .02 * (n - .5), 4, "Z") @ Matrix.Rotation(.007 * (1 - 2 * n), 4, "Y"), n0)
def signals():
    G = Made(IRON)
    for n, s in enumerate(SIGNALS): signal(G, n, *s)
    return G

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
    want = [a for a in sys.argv[1:] if a not in ("look", "phone")] or ["sign"]; objs = []
    if "sign" in want: objs += [heap("crossbuck", crossbuck(), "cross-sign"), heap("milepost", milepost(), "cross-sign")]
    if "wood" in want:
        g, w = fence(); objs += [heap("fence", g, "cross-wood"), heap("wire", w, "cross-wood", 80)]; objs.append(heap("boards", boards(), "cross-wood")); g, w = telegraph(); objs += [heap("telegraph", g, "cross-wood"), heap("wires", w, "cross-wood", 80)]
    if "iron" in want: objs.append(heap("signals", signals(), "cross-iron"))
    for o in objs: n = o.name.split(".")[0]; shade(o, damp=dict(fence=.45).get(n, 0), moss=dict(fence=.35).get(n, 0))
    if LOOK:
        for n in {o.data.materials[0].name for o in objs}: dress(n)
        K.box("ground", -60, 60, -40, 20, -.2, 0)
        if "iron" in want: views("looki", [((37.5, 1.7, 9.6), (41, 2.6, 7.85), 24), ((38.6, 5.0, 8.6), (41, 5.0, 7.85), 45), ((42.5, 5.2, 9.2), (41, 5.0, 7.85), 40), ((38.8, 1.5, 6.8), (41, .8, 7.2), 32)])
        if "wood" in want: views("lookw", [((.5, 1.55, 4.2), (3.5, .8, 7.7), 40), ((4.2, 1.5, 5.0), (7.5, .8, 7.7), 40), ((3.4, 1.2, 6.9), (2.95, .8, 7.7), 40), ((6.0, 1.3, 7.0), (6.5, .9, 7.7), 60), ((1.4, 1.55, 8.0), (1.3, .25, 10.2), 32), ((.6, .8, 9.1), (.6, .28, 9.7), 45), ((16, 1.6, 11), (18, 5.5, 13.2), 24), ((17, 7.2, 11.6), (18, 7.3, 13.2), 45)])
        if "sign" in want: views("look", [((.3, 1.6, 5.0), (-.9, 1.7, 8.0), 50), ((-.6, 2.2, 7.0), (-.9, 2.4, 8.0), 35), ((-2.2, 1.7, 9.2), (-.9, 2.2, 8.0), 40), ((-.7, 1.1, 7.0), (-.9, .75, 8.0), 45), ((3.6, 1.2, 7.4), (4.55, .45, 8.52), 50), ((-1.4, 3.3, 7.3), (-.9, 2.75, 8.0), 50), ((-.45, 2.3, 7.45), (-.6, 2.65, 7.95), 40), ((-.5, .55, 7.2), (-.9, .2, 8.0), 45)])
    else:
        import shutil; to = f"{WORLD}/models/"; keep_ = "crossing.glb" if PHONE else "crossing1.glb" # (pack.mjs writes both: each run keeps its own)
        if os.path.exists(to + keep_): shutil.copy(to + keep_, f"{OUT}/kept-{keep_}")
        K.savetoned("crossing", objs, "pack.mjs", .62, .0006)
        if os.path.exists(f"{OUT}/kept-{keep_}"): shutil.copy(f"{OUT}/kept-{keep_}", to + keep_)
