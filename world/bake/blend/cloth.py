# Everything soft in the room: curtains, rug, coir mat, cushions, a blanket
# over the sofa's arm, and by the door a coat, two hats and a pair of boots.
# What hangs or lies is let fall (Blender's cloth) and kept as it came to
# rest. models/cloth.glb in the room's own metres (Blender y = -z of the page),
# four sheets: cloth-curtain, cloth-rug, cloth-soft, cloth-small.
# Every piece is laid out flat on its sheet in true metres, as it was cut, and
# painted there from scans of real stuff (Poly Haven, CC0): threads run with
# the cut, seams and stitches where a tailor puts them, wear and mud by where
# each spot is in the room (baked: its place, and how shut in it lies).
#   python cloth.py [size] [look] ; needs the sofa's shape (sofa.py, first) for what lies on it
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, bpy, bmesh, math, json, random, time
import numpy as np
from mathutils import Vector, Matrix, noise
from kit import D, C
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1024; LOOK = "look" in sys.argv; T0 = time.time()
K.start(16); TAU = 2 * math.pi; rnd = random.Random(23); rr = rnd.uniform
lerp = lambda a, b, t: a + (b - a) * t
def said(*a): print(round(time.time() - T0), "s", *a, flush=True)

# ---- sheets: places for flat pieces, in metres ----
class Sheet:
    def __init__(s, name, m): s.name, s.m, s.top, s.R, s.L = name, m, np.full(int(m * 250), .006), [], [] # (top: how far up each 4 mm of its width is taken)
    def lay(s, w, h, paint, **k):
        n = math.ceil((w + .012) * 250); y, i = min((s.top[i:i + n].max(), i) for i in range(len(s.top) - n + 1)); assert y + h + .006 <= s.m, (s.name, "is full", y + h)
        s.top[i:i + n] = y + h + .010; at = (i / 250 + .006, float(y)); s.R.append((*at, w, h, paint, k)); return at
class Planned(Sheet):
    """A sheet that is filled twice: once to learn how large its pieces are, then with the tall ones first, as small as they fit."""
    def __init__(s, name): super().__init__(name, 9); s.want, s.at = [], None
    def lay(s, w, h, paint, **k):
        if s.at is None: s.want.append((w, h)); return (float(len(s.want)), 0.)
        at = s.at.pop(0); s.R.append((*at, w, h, paint, k)); return at
    def plan(s):
        m = math.sqrt(sum(w * h for w, h in s.want)) * 1.02; order = sorted(range(len(s.want)), key=lambda i: (-s.want[i][1], -s.want[i][0]))
        while True:
            Sheet.__init__(s, s.name, m); at = {}
            try:
                for i in order: at[i] = Sheet.lay(s, *s.want[i], None)
            except (AssertionError, ValueError): m *= 1.01; continue
            s.R, s.L = [], []; s.at = [at[i] for i in range(len(s.want))]; print(s.name, "sheet", round(m, 2), "m, full", round(sum(w * h for w, h in s.want) / m / m, 2), flush=True); return
CUR, RUG, SOFT, SMALL = (Planned("cloth-" + n) for n in ("curtain", "rug", "soft", "small"))
def cut(name, P, sheet, at, size, flip=False, uv=None):
    """A piece from rows of points, its flat shape size (w, h) at that place on the sheet."""
    nv, nu = len(P) - 1, len(P[0]) - 1; w, h = size; V = [q for row in P for q in row]; n = nu + 1
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(nv) for i in range(nu)]
    if flip: F = [f[::-1] for f in F]
    o = K.mesh(name, V, F); l = o.data.uv_layers.new(name="uv"); U = np.empty(2 * len(o.data.loops), np.float32)
    f = uv or (lambda i, j: (i / nu, j / nv))
    for p in o.data.polygons:
        for k in p.loop_indices: vi = o.data.loops[k].vertex_index; a, b = f(vi % n, vi // n); U[2 * k], U[2 * k + 1] = (at[0] + a * w) / sheet.m, (at[1] + b * h) / sheet.m
    l.data.foreach_set("uv", U); o.data.shade_smooth(); return o
def merge(o, d=1e-5):
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=d); b.to_mesh(o.data); b.free(); return o
def spline(Q, t):
    """Through the rows of Q (each a list of numbers) at t 0..1."""
    n = len(Q) - 1; x = min(max(t, 0), 1) * n; i = min(int(x), n - 1); f = x - i; a, b, c, d = Q[max(i - 1, 0)], Q[i], Q[i + 1], Q[min(i + 2, n)]
    return [.5 * (2 * q + (r - p) * f + (2 * p - 5 * q + 4 * r - s) * f * f + (3 * q - p - 3 * r + s) * f ** 3) for p, q, r, s in zip(a, b, c, d)]
def rope(sheet, at, pts, r, sides=6, name="cord", taper=1.0):
    """A cord through points; it wears one small patch of its sheet."""
    pts = [Vector(p) for p in pts]; P = []; L = 0; up = Vector((.31, .2, .93))
    for j, p in enumerate(pts):
        d = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized(); a = d.cross(up).normalized(); b = d.cross(a); q = r * lerp(1, taper, j / (len(pts) - 1)); P.append([p + (a * math.cos(TAU * i / sides) + b * math.sin(TAU * i / sides)) * q for i in range(sides + 1)])
    ln = sum((b - a).length for a, b in zip(pts, pts[1:])); o = cut(name, P, sheet, at, (min(TAU * r, .03), min(ln, .3))); return merge(o)

# ---- letting it fall ----
def solid(o, thick=.004): m = o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = thick; o.collision.cloth_friction = 18; return o
def fall(o, frames, pin=None, press=0.0, mass=.35, stiff=14, bend=1.2, hit=False, shrink=0.0, gravity=1.0, self_=False):
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); import hashlib # (what has fallen once is kept)
    kept = f"{K.OUT}/fall-{hashlib.md5(co.tobytes() + repr((frames, press, mass, stiff, bend, hit, shrink, gravity, self_, len(o.data.polygons))).encode()).hexdigest()}.npy"
    if os.path.exists(kept): o.data.vertices.foreach_set("co", np.load(kept)); o.data.update(); return o
    m = o.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = 7; s.mass = mass; s.air_damping = 2.5; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .5; s.bending_stiffness = bend; s.shrink_min = shrink; s.effector_weights.gravity = gravity
    if pin: g = o.vertex_groups.new(name="pin"); [g.add([i], w, "REPLACE") for i, w in pin.items()]; s.vertex_group_mass = "pin"
    if press: s.use_pressure = True; s.uniform_pressure_force = press
    c = m.collision_settings; c.use_collision = hit; c.distance_min = .005; c.collision_quality = 3; c.use_self_collision = self_; c.self_distance_min = .004
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; C.scene.frame_start, C.scene.frame_end = 1, frames
    for f in range(1, frames + 1): C.scene.frame_set(f)
    n = K.real(o); C.scene.frame_set(1); n.data.vertices.foreach_get("co", co); np.save(kept, co); return n

# ---- the curtains ----
WIN = dict(front=[(1.45, 3.35, .8625, 2.2875), (-3.35, -1.45, .8625, 2.2875)], back=[(1.7, 3.1, 1.1475, 2.2875)], left=[(-5.2, -3.6, 1.005, 2.145)])
def curtains():
    FW, NU, NV = .84, 78, 60
    for w, L in WIN.items():
        for a0, a1, y0, y1 in L:
            top = y1 + .2 - .024; hh = y1 - y0; hem = max(top - hh - .42, .812 if w == "left" else .952 if w == "front" and a0 > 0 else 0); tall = top - hem
            place = dict(front=lambda u, d, z: (u, 2.2 + d, z), back=lambda u, d, z: (u, 9.4 - d, z), left=lambda u, d, z: (-4.4 + d, -u, z))[w]
            for sd in (-1, 1):
                ph, c = rr(0, 9), (a0 - .15 if sd < 0 else a1 + .15); folds = 7; at = CUR.lay(FW, tall + .035, tartan, cell=.2, off=(rr(0, 1), 0), hem=.035); P = []
                wide = [0]; ws = [rr(.75, 1.3) for _ in range(folds)]; [wide.append(wide[-1] + q) for q in ws]
                def across(t): # which fold, how far through it: no two as broad
                    x = t * wide[-1]; i = min(folds - 1, max(k for k in range(folds) if wide[k] <= x + 1e-9)); return i, (x - wide[i]) / ws[i]
                for j in range(NV + 1):
                    f = j / NV; row = []
                    for i in range(NU + 1):
                        k, q = across(i / NU); amp = .036 * ws[k] ** .7 * (.72 + .28 * f); u = (i / NU - .5) * (.355 + .03 * f) + .006 * math.sin(TAU * 2 * q) * f; d = amp * math.sin(TAU * q) + .012 * f * noise.noise(Vector((i / NU * 3 + ph, f * 2, ph)))
                        row.append((u, d, -f * (tall)))
                    P.append(row)
                # (hung with the hem up: the cloth falls in the frame of its own window)
                o = cut("curtain", P[::-1], CUR, (at[0], at[1] + .035), (FW, tall)); n = NU + 1
                pin = {NV * n + i: 1.0 for i in range(n)}; pin.update({(NV - 1) * n + i: .35 for i in range(n)})
                o = fall(o, 34, pin, mass=.32, stiff=18, bend=.9); q = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", q); q = q.reshape(-1, n, 3)[::-1]
                q[..., 1] = np.clip(q[..., 1], -.062, .062);
                stretch = tall / max(1e-6, -q[-1, :, 2].mean()); q[..., 2] *= stretch; q[..., 2] = np.maximum(q[..., 2], -tall - .006)
                D.objects.remove(o)
                # its hem turned up behind and sewn; a heading folded over at the top
                R_ = [list(map(tuple, r)) for r in q]; last = q[-1]; nr = np.gradient(last, axis=0); nr = np.stack([-nr[:, 1], nr[:, 0], 0 * nr[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
                for up, off in ((-.002, .0022), (.004, .0045), (.034, .0034)): R_.append([tuple(p + v * off + np.array([0, 0, up])) for p, v in zip(last, nr)])
                hs = [tall * (1 - j / NV) for j in range(NV + 1)] + [-.003, -.008, -.035]
                o = cut("curtain", [[place(c + p[0], .55 + p[1], top + p[2]) for p in r] for r in R_], CUR, (0, 0), (1, 1), w != "back", lambda i, j: (at[0] + FW * i / NU, at[1] + .035 + hs[j])); CUR.L.append(o)
    said("curtains")

# ---- the rug, with its fringe; the mat ----
def rug():
    x0, y0, w, h = -1.0, 5.75, 2.7, 2.0; at = RUG.lay(w + .036, h + .036, rugwool); nu, nv = 108, 80; P = []
    us = [-.018, -.012] + [w * i / nu for i in range(nu + 1)] + [w + .012, w + .018]; vs = [-.018, -.012] + [h * i / nv for i in range(nv + 1)] + [h + .012, h + .018]
    def hill(x, y): # (walked on: it has crept, and lies in shallow waves; one corner has been kicked up)
        z = .0022 * noise.noise(Vector((x * 2.1, y * 2.6, 3))) + .0016 * noise.noise(Vector((x * 7, y * 7, 8))); z += .0075 * math.exp(-((x - .55 - .25 * y) / .055) ** 2) * math.exp(-((y - .15) / .38) ** 2) + .006 * math.exp(-((y - 1.72 + .2 * x) / .05) ** 2) * math.exp(-((x - .3) / .5) ** 2)
        return z + .014 * math.exp(-(((x - w) / .10) ** 2 + (y / .12) ** 2))
    def wander(x, y): return .009 * math.sin(y * 4.1 + .5) + .006 * noise.noise(Vector((y * 3, 1, x))), .012 * math.sin(x * 2.9 + 1) + .007 * noise.noise(Vector((x * 3.3, 5, y)))
    for v in vs:
        row = []
        for u in us:
            cu, cv = min(max(u, 0), w), min(max(v, 0), h); a, b = wander(cu, cv); e = max(abs(u - cu), abs(v - cv)); z = .0755 + hill(cu, cv) - (0 if e == 0 else .0045 if e < .015 else .0135); k = .55 if e < .015 else .35
            row.append((x0 + cu + (u - cu) * k + a, y0 + cv + (v - cv) * k + b, z))
        P.append(row)
    RUG.L.append(cut("rug", P, RUG, at, (w + .036, h + .036), False, lambda i, j: ((us[i] + .018) / (w + .036), (vs[j] + .018) / (h + .036))))
    yarn = RUG.lay(.05, .3, cord, tone=(.50, .42, .29))
    for s in (0, 1):
        k = 0; v = .012
        while v < h - .006:
            X = w * s; a, b = wander(X, v); d = 1 if s else -1; base = Vector((x0 + X + a + d * .005, y0 + v + b, .071 + hill(X, v) * .8)); an = .6 * rr(-.75, .75) + .25 * math.sin(v * 5 + s); l = rr(.042, .080); lay = Vector((d * math.cos(an), math.sin(an), 0)); side = Vector((-lay.y, lay.x, 0))
            kn = base + lay * .012 + Vector((0, 0, -.0005)); RUG.L.append(rope(RUG, yarn, [base - lay * .004, base + lay * .006, kn], .0032, 5)); o = K.mesh("knot", *ball(kn, (.0062, .0068, .0052), 6, 4)); patch(o, RUG, yarn, .03, .02); RUG.L.append(o)
            for q in range(3):
                g = rr(-.16, .16) + (q - 1) * .10; cu = .5 * rr(-.75, .75); pts = []
                for j in range(4): t = j / 3; p = kn + lay * (l * t * math.cos(g)) + side * (l * (t * math.sin(g) + cu * t * t * .5)); p.z = max(.0635, lerp(kn.z, .0635 + .001 * q, min(1, t * 2.2))); pts.append(p)
                RUG.L.append(rope(RUG, yarn, pts, .0042, 3, taper=.8))
            v += rr(.0185, .0235)
    # a boot has caught the corner by the sofa and thrown it over on itself
    c, s = math.cos(.70), math.sin(.70); X, Y, r = x0 + w - .150, y0 + .175, .0105; along = (c, -s)
    for o in RUG.L:
        for v in o.data.vertices:
            q = (v.co.x - X) * along[0] + (v.co.y - Y) * along[1]; g = v.co.z - .0605
            if q <= 0: continue
            a = q / r; keep = v.co.copy(); up = g
            if a < math.pi: d, z = (r - up + .012) * math.sin(a), .0 + r + .006 - (r + .006 - up) * math.cos(a)
            else: d, z = -(q - math.pi * r) * .985, 2 * (r + .006) - up + .010 * math.exp(-((q - .10) / .05) ** 2) - .0085 * min(1, max(0, q - .05) / .12)
            v.co.x, v.co.y, v.co.z = keep.x + along[0] * (d - q), keep.y + along[1] * (d - q), .0605 + max(.0030, z)
        o.data.update()
    # the mat: coir standing in a woven back, trodden down in the middle; its bristles out past the edge
    w, h, X0, Y0 = .9, .5, -.40, 2.70; at = RUG.lay(w, h, coir); nu, nv = 60, 36
    def mz(x, y): e = min(x, w - x, y, h - y); return .0645 + .021 * min(1, e / .006) ** .5 * (1 - .28 * math.exp(-(((x - .43) / .24) ** 2 + ((y - .26) / .15) ** 2))) + .0016 * noise.noise(Vector((x * 30, y * 30, 2)))
    us, vs = ([0, .003, .008] + [lerp(.02, q - .02, i / (n - 6)) for i in range(n - 5)] + [q - .008, q - .003, q] for q, n in ((w, nu), (h, nv))); wob = lambda x, y: (X0 + x + .004 * math.sin(y * 9), Y0 + y + .005 * math.sin(x * 6 + 1), mz(x, y) - (.003 if min(x, w - x, y, h - y) <= 0 else 0))
    RUG.L.append(cut("mat", [[wob(x, y) for x in us] for y in vs], RUG, at, (w, h), False, lambda i, j: (us[i] / w, vs[j] / h)))
    V, F = [], []; per = 2 * (w + h); n = 1300; tone = RUG.lay(.05, .3, cord, tone=(.33, .21, .095))
    for i in range(n):
        t = (i + rr(-.4, .4)) / n * per % per; x, y, d = (t, 0, (0, -1)) if t < w else (w, t - w, (1, 0)) if t < w + h else (2 * w + h - t, h, (0, 1)) if t < 2 * w + h else (0, per - t, (-1, 0)); o_ = rr(0, .008); x -= d[0] * o_; y -= d[1] * o_
        p = Vector((X0 + x + .004 * math.sin(y * 9), Y0 + y + .005 * math.sin(x * 6 + 1), .068 + rr(0, .012))); q = p + Vector((d[0] * rr(.004, .013) + rr(-.005, .005), d[1] * rr(.004, .013) + rr(-.005, .005), rr(-.002, .011))); s = Vector((-d[1], d[0], .3)) * .0011; V += [p - s, p + s, q]; F.append((3 * i, 3 * i + 1, 3 * i + 2)); 
    o = K.mesh("bristle", V, F); patch(o, RUG, tone, .04, .25); RUG.L.append(o); said("rug and mat")
def ball(c, r, nu=8, nv=6):
    V = [(c[0] + r[0] * math.sin(math.pi * j / nv) * math.cos(TAU * i / nu), c[1] + r[1] * math.sin(math.pi * j / nv) * math.sin(TAU * i / nu), c[2] - r[2] * math.cos(math.pi * j / nv)) for j in range(nv + 1) for i in range(nu)]
    return V, [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
def patch(o, sheet, at, w, h):
    """Small things all of one stuff: laid on its patch by where they are."""
    if o.name.startswith("knot"): merge(o)
    l = o.data.uv_layers.new(name="uv")
    if o.name.startswith("knot"): # (in one piece: its yarn runs on)
        f = o.data.vertices[0].co.copy(); a, b = rr(.3, .6), rr(.1, .8)
        for k in o.data.loops: q = o.data.vertices[k.vertex_index].co - f; l.data[k.index].uv = ((at[0] + w * a + q.x * .8) / sheet.m, (at[1] + h * b + q.y * .8 + q.z) / sheet.m)
        o.data.shade_smooth(); return o
    for p in o.data.polygons:
        a, b = rr(0, .7), rr(0, .7)
        for n, k in enumerate(p.loop_indices): l.data[k].uv = ((at[0] + w * (a + .3 * (n in (1, 2)))) / sheet.m, (at[1] + h * (b + .3 * (n > 1))) / sheet.m)
    o.data.shade_smooth(); return o

# ---- on the sofa ----
def sofa():
    SOFA = json.load(open(os.environ.get("SOFA", K.OUT + "/sofa.json")))["sofa"]; v = np.array(SOFA[0]).reshape(-1, 3); o = K.mesh("sofa", v.tolist(), np.array(SOFA[1]).reshape(-1, 3).tolist()); return merge(o, 1e-4)
def blanket(S):
    w, h = .92, 1.62; at = SOFT.lay(w, h, throw); nu, nv = 74, 126; P = []
    # (thrown across the arm: held flat above it, a little askew and gathered, and let go)
    for j in range(nv + 1):
        v = (j / nv - .5) * h; row = []
        for i in range(nu + 1):
            u = (i / nu - .5) * w; g = .80 + .05 * math.sin(v * 3); x = 3.33 + u * g + v * .05 + .010 * math.sin(u * 17 + v * 3); y = 5.80 + v * .93 - u * .06; arch = .87 + .03 * math.cos(v * 5) + .012 * math.sin(u * 17 + v * 3 + 1) + .012 * noise.noise(Vector((u * 5, v * 5, 1)))
            row.append((x, y, arch))
        P.append(row)
    o = cut("blanket", P, SOFT, at, (w, h)); from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co.copy() for v in S.data.vertices], [tuple(p.vertices) for p in S.data.polygons]); pin = {}
    for j in range(nv + 1): # (where it bears on the arm's back it stays: wool on cloth does not slide)
        if abs((j / nv - .5) * h + .10) > .015: continue
        for i in range(9, nu - 8, 11):
            v = o.data.vertices[j * (nu + 1) + i]; hit = tree.ray_cast(Vector((v.co.x, v.co.y, 1.4)), Vector((0, 0, -1)))[0]
            if hit and hit.z < .9: v.co.z = hit.z + .009; pin[j * (nu + 1) + i] = .4
    print("held by", len(pin), flush=True); o = fall(o, 60, pin, mass=.45, stiff=12, bend=2.2, hit=True, self_=True)
    # thick wool: a second face a few millimetres in, the edge between them round
    K.mod(o, "SMOOTH", factor=.5, iterations=7); m = K.mod(o, "SOLIDIFY", thickness=.0045, offset=-1.0); o = K.real(o); SOFT.L.append(o); said("blanket")
    yarn = SOFT.lay(.05, .3, cord, tone=(.52, .45, .34)); q = np.array([v.co for v in o.data.vertices])[:(nu + 1) * (nv + 1)].reshape(nv + 1, nu + 1, 3)
    for e, d in ((0, 1), (nv, -1)): # a short fringe, falling as the edge falls
        for i in range(1, nu):
            p = Vector(q[e, i]); out = (p - Vector(q[e + 3 * d, i])).normalized(); hang = Vector((0, 0, -1)) if p.z > .62 or p.y < 5.5 else Vector((0, 0, 0)); l = rr(.03, .05); pts = [p]
            for k in range(1, 4): t = k / 3; r = p + (out * (1 - t * .7) + hang * t * .8 + Vector((rr(-.12, .12), rr(-.12, .12), 0))) * l * t; pts.append(r)
            SOFT.L.append(rope(SOFT, yarn, pts, .0026, 4, taper=.6))
def cushion(at_, turn, size, paint, S, seed=0, **k):
    """A stuffed square: fat in the middle, hollow by its corners, puckered along the seam, a dent where somebody leaned; pushed in and let down till it touches."""
    from mathutils.bvhtree import BVHTree
    n = 40; A, B = SOFT.lay(size, size, paint, **k), SOFT.lay(size, size, paint, **k); f = lambda i: (i / n - .5) * size; tree = BVHTree.FromPolygons([v.co.copy() for v in S.data.vertices], [tuple(p.vertices) for p in S.data.polygons])
    def spot(s, i, j):
        a, b = 2 * i / n - 1, 2 * j / n - 1; e = (max(0, 1 - abs(a) ** 2.6) * max(0, 1 - abs(b) ** 2.6)) ** .5; x = f(i) * (1 - .085 * (1 - b * b)); y = f(j) * (1 - .085 * (1 - a * a)); rim = math.exp(-((1 - max(abs(a), abs(b))) / .10) ** 2); run = b if abs(a) > abs(b) else a
        z = s * .078 * e * (1 + .16 * noise.noise(Vector((a * 1.6 + seed, b * 1.6, s)))) + .0048 * rim * math.sin(run * 19 + 2 * math.sin(run * 5 + seed) + seed + s) + .010 * noise.noise(Vector((a * 1.2, b * 1.2, seed + 5))) - (.024 * math.exp(-((a + .1) ** 2 + (b - .15) ** 2) / .16) if s > 0 else 0)
        z += s * .010 * e * abs(noise.noise(Vector((a * 3 + seed, b * 3, 9)))) - s * .011 * e * math.exp(-((a * b * 4 - .9 + .2 * math.sin(seed + a * 3)) / .22) ** 2) + .012 * (a * b) * abs(a * b); return Vector((x, y, z))
    P = {(s, i, j): turn @ spot(s, i, j) for s in (1, -1) for i in range(n + 1) for j in range(n + 1)}
    def gap(at, way, over=-9): # how far it can go that way before it touches
        d = [h[3] for (s, i, j), p in P.items() if not (i % 2 or j % 2) and p.z > over for h in (tree.ray_cast(at + p, way),) if h[0] is not None]; return min(d) if d else 0
    at = Vector((at_[0], at_[1], 1.02)); at.z -= gap(at, Vector((0, 0, -1))) - .002; at.x += max(0, gap(at, Vector((1, 0, 0)), .08) - .002); at.z -= gap(at, Vector((0, 0, -1))) - .002; at.x += .016; at.z -= .020 # (let down on the seat, pushed to the back, and heavy)
    side = lambda s, a: cut("cushion", [[at + P[s, i, j] for i in range(n + 1)] for j in range(n + 1)], SOFT, a, (size, size), s < 0)
    o = K.join("cushion", [side(1, A), side(-1, B)], 180); merge(o, 2e-4); SOFT.L.append(o); print("cushion at", [round(q, 2) for q in at], flush=True); return o
def piping(o, sheet, tone):
    """A corded seam: along the edge where the two faces meet."""
    b = bmesh.new(); b.from_mesh(o.data); uv = b.loops.layers.uv.active; E = []
    for e in b.edges:
        if len(e.link_loops) == 2 and (e.link_loops[0][uv].uv - e.link_loops[1].link_loop_next[uv].uv).length > .02: E.append((e.verts[0].index, e.verts[1].index))
    co = {v.index: v.co.copy() for v in b.verts}; b.free(); nx = {}
    for a, c in E: nx.setdefault(a, []).append(c); nx.setdefault(c, []).append(a)
    if not nx: return
    s = E[0][0]; way = [s]; was = None
    while True:
        n_ = [q for q in nx[way[-1]] if q != was]; was = way[-1]
        if not n_ or n_[0] == s or len(way) > 400: break
        way.append(n_[0])
    pts = [co[i] for i in way] + [co[way[0]]]; at = sheet.lay(.03, .3, cord, tone=tone); r = rope(sheet, at, pts, .0042, 7, "piping"); sheet.L.append(r)

# ---- before the hearth ----
SKIN = Matrix.Translation((-1.52, 7.12, .0605)) @ Matrix.Rotation(.42, 4, "Z")
def sheepskin():
    """A whole fleece, wool up: locks that lean and part, trodden flat in the middle, its thin edge curling; legs and neck still show in its outline."""
    def rim(a): # (its outline: the four legs, the broad rump, the neck)
        r = 1 / ((abs(math.cos(a)) / .47) ** 2 + (abs(math.sin(a)) / .285) ** 2) ** .5 - .022 * math.exp(-(math.cos(a) / .30) ** 2)
        for b, w, k in ((.66, .20, .135), (math.pi - .60, .19, .120), (math.pi + .66, .18, .115), (-.70, .20, .140), (.03, .20, .030), (math.pi - .02, .17, .120)): d = (a - b + math.pi) % TAU - math.pi; r += k * math.exp(-(d / w) ** 2)
        return r + .012 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, 1))) + .008 * noise.noise(Vector((math.cos(a) * 11, math.sin(a) * 11, 2)))
    R_ = np.random.default_rng(31); G_ = {}
    def lock(x, y): # (locks an inch across: how high here, how near its middle)
        s = .046; i, j = math.floor(x / s), math.floor(y / s); best = 9; 
        for b in range(j - 1, j + 2):
            for a in range(i - 1, i + 2):
                if (a, b) not in G_: G_[a, b] = R_.random(3)
                p = G_[a, b]; d = math.hypot((a + p[0]) * s - x, (b + p[1]) * s - y) / s
                if d < best: best, tall = d, p[2]
        return (.5 + .5 * math.cos(math.pi * min(1, best * .95))) * (.55 + .7 * tall)
    m = 1.24; at = SMALL.lay(m, .90, fleece); nr, na = 46, 176; P = []; f = lambda x, y: SKIN @ Vector((x, y, 0))
    def high(x, y, e): # e: how far in from the edge
        tread = math.exp(-((x + .05) / .22) ** 2 - ((y - .02) / .17) ** 2); k = min(1, e / .05) ** .6; return .004 + k * (.028 - .012 * tread + (.011 - .005 * tread) * lock(x, y) + .006 * noise.noise(Vector((x * 7, y * 7, 3)))) + .010 * math.exp(-((x - .42) / .10) ** 2 - ((y + .30) / .10) ** 2)
    pts = []
    for j in range(nr + 1):
        t = (j / nr) ** .85; row = []
        for i in range(na + 1): a = TAU * (i % na) / na; r = rim(a); x, y = r * t * math.cos(a), r * t * math.sin(a); e = r * (1 - t); h = high(x, y, e); row.append(SKIN @ Vector((x, y, h))); pts.append((x, y))
        P.append(row)
    o = cut("skin", P, SMALL, at, (m, .90), True, lambda i, j: (.5 + pts[j * (na + 1) + i][0] / m, .5 + pts[j * (na + 1) + i][1] / .90)); SMALL.L.append(merge(o))
    # single locks: a fringe of them along the edge, others standing out of the pile; each a curved wisp
    V, F, U = [], [], []
    for k in range(720):
        edge = True; a = rr(0, TAU); r = rim(a); t = 1 - rr(0, .035) if edge else math.sqrt(rr(0, .93)); x, y = r * t * math.cos(a), r * t * math.sin(a); h = high(x, y, r * (1 - t)) - .002; b = a + rr(-.6, .6) if edge else 2.1 * noise.noise(Vector((x * 4, y * 4, 8))) + a + rr(-.8, .8); l = rr(.016, .034) if edge else rr(.012, .022); d = Vector((math.cos(b), math.sin(b), 0)); s = Vector((-d.y, d.x, 0)); w = rr(.0022, .0042); cu = rr(-.9, .9); n0 = len(V)
        for q in range(4): z = q / 3; c = Vector((x, y, h)) + d * l * z + s * l * cu * z * z + Vector((0, 0, (.010 if edge else .012) * math.sin(math.pi * min(1, z * .9)) - (h - .0015) * z * z * (1 if edge else .15))); c.z = max(.0012, c.z); g = w * (1 - .62 * z * z); V += [c - s * g, c + s * g]
        F += [(n0 + 2, n0 + 3, n0 + 1, n0), (n0 + 4, n0 + 5, n0 + 3, n0 + 2), (n0 + 6, n0 + 7, n0 + 5, n0 + 4)]
    o = K.mesh("wisps", [SKIN @ v for v in V], F); l = o.data.uv_layers.new(name="uv")
    for p in o.data.polygons:
        for k in p.loop_indices: q = V[o.data.loops[k].vertex_index]; l.data[k].uv = ((at[0] + m / 2 + min(.6, max(-.6, q.x * .97))) / SMALL.m, (at[1] + .45 + min(.44, max(-.44, q.y * .97))) / SMALL.m)
    o.data.shade_smooth(); SMALL.L.append(o); said("sheepskin")

# ---- by the door ----
def tubes(name, rings, n, sheet, paint, flip=False, **k):
    """A closed skin through rings (functions of the angle), laid out by its true girth and length."""
    P = [[r(TAU * i / n) for i in range(n + 1)] for r in rings]; g = max(sum((Vector(a) - Vector(b)).length for a, b in zip(r, r[1:])) for r in P); l = [0]
    for a, b in zip(P, P[1:]): l.append(l[-1] + sum((Vector(p) - Vector(q)).length for p, q in zip(a, b)) / len(a))
    at = sheet.lay(g, l[-1], paint, **k); o = cut(name, P, sheet, at, (g, l[-1]), flip, lambda i, j: (i / n, l[j] / l[-1])); return o, at, (g, l[-1])
def coat():
    X, Y = .985, 2.645; prof = [(1.852, .030, .020, .0), (1.835, .052, .030, .0), (1.79, .088, .042, .05), (1.735, .128, .048, .12), (1.66, .150, .052, .25), (1.55, .150, .054, .45), (1.40, .142, .055, .7), (1.22, .146, .056, .9), (1.08, .154, .057, 1.0), (1.02, .157, .057, 1.0)]
    def ring(t):
        z, a, b, f = spline(prof, t)
        def at(th):
            c, s = math.cos(th), math.sin(th); w = 1 + f * (.25 * math.sin(5 * th + 1.2 + .8 * math.sin(t * 4)) + .15 * math.sin(9 * th + 2.1 * t + .4)); q = Vector((X + a * c * w + .012 * math.sin(t * 5), Y + b * s * w + .012 * f, z - (1 - abs(c)) * 0 + .006 * f * math.sin(3 * th)))
            q.x += .010 * noise.noise(Vector((q.x * 14, q.y * 14, q.z * 9))); q.y = max(2.592, q.y + .024 * noise.noise(Vector((q.x * 11, 4, q.z * 8)))); return tuple(q)
        return at
    o, *_ = tubes("coat", [ring(j / 62) for j in range(63)], 96, SOFT, canvas); SOFT.L.append(o)
    # turned in at the hem
    P = [[ring(1)(TAU * i / 96) for i in range(97)]]; c = Vector((X, Y, 0)); P.append([(lerp(p[0], X, .045), lerp(p[1], Y, .09), p[2] - .002) for p in P[0]]); P.append([(lerp(p[0], X, .06), lerp(p[1], Y, .12), p[2] + .05) for p in P[0]]); at = SOFT.lay(.9, .06, canvas); SOFT.L.append(cut("coathem", P, SOFT, at, (.9, .06)))
    for s in (-1, 1): # the sleeves: slack tubes from the shoulder, bent a little at the elbow, creased there
        way = [(s * .112, .004, 1.722, .038), (s * .135, .022, 1.675, .052), (s * .142, .034, 1.58, .053), (s * .138, .042, 1.46, .049), (s * .126, .050, 1.345, .047), (s * .124, .056, 1.23, .044), (s * .128, .056, 1.135, .042), (s * .129, .056, 1.105, .0415)]
        if s > 0: way = [(a * .93, b + .004, z + .012 * (1.72 - z), r) for a, b, z, r in way]
        def ring2(t, way=way, s=s):
            x, y, z, r = spline(way, t); e = math.exp(-((t - .6) / .16) ** 2)
            def at(th):
                k = r * (1 + .13 * e * math.sin(t * 74 + 1.5 * math.cos(th - 1)) * max(0, math.cos(th - (1.2 if s > 0 else 2)) * .6 + .4) + .16 * math.sin(3 * th + t * 5 + s) + .05 * math.sin(6 * th - t * 9)); q = Vector((X + x + k * math.cos(th), Y + y + k * .72 * math.sin(th), z + .004 * math.sin(2 * th))); q.x += .006 * noise.noise(q * 13); q.y = max(2.592, q.y); return tuple(q)
            return at
        o, *_ = tubes("sleeve", [ring2(j / 52) for j in range(53)], 34, SOFT, canvas, cuff=True); SOFT.L.append(o)
        P = [[ring2(1)(TAU * i / 34) for i in range(35)]]; m = Vector((sum(p[0] for p in P[0]) / 35, sum(p[1] for p in P[0]) / 35)); P += [[(lerp(p[0], m.x, k), lerp(p[1], m.y, k), p[2] + dz) for p in P[0]] for k, dz in ((.07, -.0015), (.12, .055))]; at = SOFT.lay(.3, .06, canvas); SOFT.L.append(cut("cuff", P, SOFT, at, (.3, .06)))
    # the collar, corduroy, fallen open; the loop it hangs by
    P = []
    for j in range(9):
        t = j / 8; row = []
        for i in range(41): th = math.pi * (-.12 + 1.24 * i / 40); f = math.sin(math.pi * i / 40); a, b, z = spline([(.040, .024, 1.838), (.049, .034, 1.868), (.062, .046, 1.862), (.088 + .010 * f, .050, 1.815), (.104 + .008 * f, .052, 1.785 + .018 * f)], t); row.append((X + a * math.cos(th) * 1.05, Y + b * math.sin(th) + .003, z + .004 * math.sin(i * .7) * t))
        P.append(row)
    at = SOFT.lay(.34, .11, cord_uroy); o = cut("collar", P, SOFT, at, (.34, .11), False); K.mod(o, "SOLIDIFY", thickness=.005, offset=0); SOFT.L.append(K.real(o))
    at = SOFT.lay(.03, .12, cord, tone=(.10, .065, .035)); SOFT.L.append(rope(SOFT, at, [(X - .02, 2.612, 1.835), (X - .012, 2.632, 1.862), (X + .006, 2.638, 1.8655), (X + .021, 2.628, 1.855), (X + .024, 2.612, 1.832)], .0028, 6)); said("coat")
def felt_hat():
    """A brimmed felt hat, its crown pinched, on the peg by its crown: the brim to the wall."""
    M = Matrix.Translation((.815, 2.728, 1.79)) @ Matrix.Rotation(.13, 4, "X") @ Matrix.Rotation(-math.pi / 2, 4, "X") @ Matrix.Rotation(.35, 4, "Z") ; n = 88
    cr = [(0, .098), (.030, .101), (.052, .103), (.066, .099), (.075, .086), (.081, .060), (.086, .030), (.089, .008), (.094, .000)]; br = [(.094, .0), (.104, -.0015), (.120, -.001), (.140, .001), (.158, .004), (.168, .007)]
    def pt(r, h, th, lift=0.0):
        c, s = math.cos(th), math.sin(th); ox, oy = r * .93, r * 1.10
        if h > .02 or r < .08: # the crease along the top, a dent at either side in front
            k = min(1, h / .1); q = max(0, 1 - (r / .07) ** 2) if r < .07 else 0; h -= .030 * math.exp(-((r * c) / .020) ** 2) * k * max(0, 1 - (r / .085) ** 4); d = math.exp(-((s * r - .045) / .030) ** 2) * k ** 2; ox *= 1 - .20 * d; h -= .005 * d
        if r > .094: f = (r - .094) / .074; h += f ** 1.7 * (.030 * c * c - .016 * max(0, s) ** 2 - .006 * max(0, -s)) + .004 * f * math.sin(3 * th + 1)
        v = Vector((ox * c, oy * s, h + lift)); v += noise.noise_vector(v * 13) * .0028; return tuple(M @ v)
    rows = [spline(cr, i / 26) for i in range(27)] + [spline(br, i / 16) for i in range(1, 17)]
    o, *_ = tubes("hat", [lambda th, q=q: pt(q[0], q[1], th) for q in rows], n, SMALL, felt); o.data.flip_normals(); SMALL.L.append(o)
    under = [(.1688, .0055, 0), (.1675, .0035, 0)] + [(*spline(br, 1 - i / 12), -.0028) for i in range(1, 13)] + [(.088, .02, -.002), (.082, .05, -.003)]
    o, *_ = tubes("hatunder", [lambda th, q=q: pt(q[0], q[1], th, q[2]) for q in under], n, SMALL, felt); o.data.flip_normals(); SMALL.L.append(o)
    o, *_ = tubes("band", [lambda th, q=q: pt(q[0], q[1], th) for q in ((.0893, .0015), (.0915, .003), (.0905, .012), (.0888, .022), (.0868, .0235))], n, SMALL, strap, tone=(.105, .052, .024)); o.data.flip_normals(); SMALL.L.append(o)
def knit_cap():
    X, Y, n = 1.165, 2.640, 72; prof = [(1.857, .004, .003), (1.852, .020, .012), (1.832, .046, .024), (1.80, .066, .031), (1.76, .078, .034), (1.71, .084, .035), (1.672, .086, .035), (1.666, .090, .038), (1.660, .0935, .0405), (1.640, .0945, .041), (1.612, .0935, .040), (1.606, .090, .037), (1.61, .085, .033), (1.65, .080, .029)]
    def ring(t):
        z, a, b = spline(prof, t); f = 1 - abs(t - .4)
        return lambda th: (X + a * math.cos(th) * (1 + .05 * math.sin(3 * th + t * 4)) + .010 * math.sin(t * 5), max(2.590, Y + b * math.sin(th) * (1 + .16 * math.sin(4 * th + 3 * t)) + .006 * math.sin(z * 60 + 2 * th) * f), z + .005 * math.sin(th * 2 + 1) * t)
    o, *_ = tubes("cap", [ring(j / 60) for j in range(61)], n, SMALL, knit); o.data.flip_normals(); SMALL.L.append(o)
def boots():
    prof = [(.088, .262, -.050, .272, .050), (.086, .225, -.045, .23, .0485), (.083, .18, -.040, .185, .0445), (.084, .145, -.036, .14, .0415), (.097, .120, -.045, .085, .041), (.116, .105, -.049, .045, .0405), (.137, .095, -.025, .026, .040), (.163, .085, .055, .024, .0425), (.193, .076, .125, .024, .0475), (.224, .069, .185, .024, .0475), (.250, .058, .225, .025, .041), (.267, .042, .254, .027, .024)]
    for k, (at_, turn, lean, m) in enumerate((((.955, 2.615, .0612), .16, .0, 1), ((1.092, 2.628, .0612), -.20, .030, -1))):
        M = Matrix.Translation(at_) @ Matrix.Rotation(turn, 4, "Z")
        def P(t, th, out=0.0, lean=lean, m=m):
            ay, az, by, bz, w = spline(prof, t); c, s = math.cos(th), math.sin(th); e = .82 + .1 * min(1, t * 2) if c > 0 or t < .3 else lerp(.92, .50, min(1, (t - .3) * 5)); sc = lambda q: math.copysign(abs(q) ** e, q); f = .5 + .5 * sc(c); y, z = by + (ay - by) * f, bz + (az - bz) * f; bz -= .013 * min(1, max(0, t - .3) * 5); w *= 1 - .18 * max(0, c) ** 3 * (t > .4) * 1; x = w * math.copysign(abs(s) ** e, s) * (1 + .06 * m * (t > .55) * math.copysign(1, s))
            d = Vector((s, (ay - by) * c * 6, (az - bz) * c * 6)).normalized() if abs(s) + abs(c) else Vector((0, 0, 1)); q = Vector((x, y, z)) + d * out; q.z = max(q.z, .013 - abs(out))
            sg = max(0, (z - .13) / .14); q.x += m * lean * sg ** 1.6; q.y += -.006 * sg ** 2 * k; q += d * (.0022 * math.sin(z * 95 + 2 * s + k) * math.exp(-((z - .155) / .035) ** 2) + .0016 * math.sin(y * 150 + 3 * s) * math.exp(-((y - .175) / .02) ** 2) * max(0, c) + .0012 * noise.noise(Vector((x * 40, y * 40, z * 40 + 9 * k)))) ; return q
        n = 48; rows = [(lambda th, t=t, o=o, z=z: tuple(M @ (P(t, th, o) + Vector((0, 0, z))))) for t, o, z in [(.10, -.0075, .006), (.05, -.0070, .004), (.0, -.0062, .001), (.0, -.004, .0042), (.0, -.0015, .0045), (.0, .0008, .001)]] + [(lambda th, t=j / 58: tuple(M @ P(t, th))) for j in range(1, 59)] + [lambda th: tuple(M @ Vector((0, .264, .034)).lerp(P(1, th), .45)), lambda th: tuple(M @ Vector((0, .266, .034)))]
        o, *_ = tubes("boot", rows, n, SMALL, hide, foot=at_[2]); o.data.flip_normals(); SMALL.L.append(o)
        # the sole: a welt with its stitches, the rubber under it, a heel
        half = [(-.055, .0), (-.052, .020), (-.040, .032), (-.015, .0365), (.03, .0345), (.075, .0345), (.12, .042), (.165, .0515), (.20, .0520), (.235, .044), (.258, .029), (.270, .012), (.273, .0)]
        def line(g): L = [(w * (1.05 if m > 0 else .96), y) for y, w in [spline(half, i / 30) for i in range(31)]] + [(-w * (.96 if m > 0 else 1.05), y) for y, w in [spline(half, 1 - i / 30) for i in range(1, 30)]]; L.append(L[0]); return [(x * (1 + (g - .003) / .044), .108 + (y - .108) * (1 + (g - .002) / .165)) for x, y in L]
        rings = [(-.018, .0400), (-.0085, .0325), (-.0030, .0285), (.0008, .0270), (.0018, .0255), (.0018, .0225), (.0004, .0215), (.0014, .0205), (.0014, .0130), (.0, .0115), (-.03, .0115)]; Q = [[tuple(M @ Vector((x, y, z))) for x, y in line(g)] for g, z in rings]; at = SMALL.lay(.7, .05, rubber); SMALL.L.append(cut("sole", Q, SMALL, at, (.7, .05), True))
        for y0, y1 in ((-.056, .040), (.095, .273)):
            q = [p for p in line(.001) if y0 <= p[1] <= y1]; q.append(q[0]); Q = [[tuple(M @ Vector((x * g, lerp((y0 + y1) / 2, y, g), z))) for x, y in q] for g, z in ((.99, .0135), (1, .012), (1, .002), (.985, .0002), (.9, .0))]; at = SMALL.lay(.6, .03, rubber); SMALL.L.append(cut("lug", Q, SMALL, at, (.6, .03), True))
        # eyelets, laces crossing over the tongue, ends hanging
        eye = SMALL.lay(.03, .06, brass); lace = SMALL.lay(.03, .3, cord, tone=(.30, .22, .115)); E = []
        for j in range(6):
            t = .045 + .062 * j if j < 4 else .24 + .058 * (j - 3); row = []
            for s in (-1, 1): a = s * (.36 + .02 * j); p = P(t, a, .0012); nrm = (P(t, a, .01) - p).normalized(); row.append((p, nrm)); T_ = nrm.cross(Vector((0, 0, 1))).normalized(); B_ = nrm.cross(T_); SMALL.L.append(rope(SMALL, eye, [tuple(M @ (p + (T_ * math.cos(q * TAU / 10) + B_ * math.sin(q * TAU / 10)) * .0036)) for q in range(11)], .0013, 5))
            E.append(row)
        mid = lambda a, b, h: (a[0] + b[0]) / 2 + ((a[1] + b[1]) / 2).normalized() * h
        for j in range(5):
            for s in (0, 1): a, b = E[j + 1][s], E[j][1 - s]; SMALL.L.append(rope(SMALL, lace, [tuple(M @ p) for p in (a[0] - a[1] * .001, a[0] + a[1] * .0025, a[0].lerp(b[0], .25) + a[1] * .005, mid(a, b, .0066 + .0024 * s), a[0].lerp(b[0], .75) + b[1] * .005, b[0] + b[1] * .0025, b[0] - b[1] * .001)], .0019, 6))
        a, b = E[0]; SMALL.L.append(rope(SMALL, lace, [tuple(M @ p) for p in (a[0], mid(a, b, .005), b[0])], .0019, 6))
        for s in (0, 1):
            p, q = E[0][s]; d = Vector((1 if s else -1, .35, 0)); SMALL.L.append(rope(SMALL, lace, [tuple(M @ v) for v in (p, p + q * .005 + d * .004, p + d * .014 + Vector((0, .004, -.02)), p + d * .022 + Vector((0, .008, -.055)), p + d * .020 + Vector((0, .014, -.10 - .02 * s)), p + d * .024 + Vector((0, .017, -.125 - .03 * s)))], .0018, 6))
    said("hats and boots")

# ---- painting: every piece in its own flat metres -------------------------
PX = {}
def tex(name, part, res="2k"):
    k = (name, part)
    if k not in PX:
        im = K.scan(name, res)[part]; a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[..., :3]
        if part == "c": a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        PX[k] = a if part == "c" else a[..., 0]
    return PX[k]
def samp(a, u, v):
    h, w = a.shape[:2]; x, y = np.mod(u, 1) * w - .5, np.mod(v, 1) * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, g = x - i, y - j
    if a.ndim == 3: f, g = f[..., None], g[..., None]
    return (a[j % h, i % w] * (1 - f) + a[j % h, (i + 1) % w] * f) * (1 - g) + (a[(j + 1) % h, i % w] * (1 - f) + a[(j + 1) % h, (i + 1) % w] * f) * g
DOTS, SMALLER = [600.0], {}
def shade(name, u, v, size):
    """A scan's own light and dark (mean 1) and its height, no finer than the sheet can hold (or it would beat against it)."""
    c = tex(name, "c"); n = max(1, 2 ** round(math.log2(max(1, c.shape[0] / size / DOTS[0] * 1.1)))); k = (name, n)
    if k not in SMALLER:
        hh = tex(name, "h") if "h" in K.scan(name) else c.mean(2); l = c @ np.array([.3, .59, .11], np.float32); less = lambda a: a[:a.shape[0] // n * n, :a.shape[1] // n * n].reshape(a.shape[0] // n, n, a.shape[1] // n, n).mean((1, 3)); SMALLER[k] = less(l) / l.mean(), (less(hh) - hh.mean()) / (hh.std() + 1e-6)
    a, b = SMALLER[k]; return samp(a, u / size, v / size), samp(b, u / size, v / size)
LAT = {}
def nz(u, v, size, seed=0, oct=4):
    """Smooth noise 0..1 with that broadest measure in metres."""
    if seed not in LAT: LAT[seed] = np.random.default_rng(seed + 11).random((256, 256)).astype(np.float32)
    t, a, o = 0, 0, 1
    for k in range(oct): x, y = u / size * 2 ** k + 17.3 * k, v / size * 2 ** k + 5.1 * k; i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); t = t + o * samp(LAT[seed], (i + f + .5) / 256, (j + g + .5) / 256); a += o; o *= .5
    return t / a
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: np.asarray(a, np.float32) * (1 - t[..., None]) + np.asarray(b, np.float32) * t[..., None]
def stitch(d, along, pitch=.0032, r=.0007):
    """A line of thread d metres off: (where the thread is, how the cloth is drawn in round it)."""
    on = st(-.25, .1, np.sin(along * TAU / pitch)); return st(r * 1.5, r * .6, np.abs(d)) * on, np.exp(-(d / .0028) ** 2)
RED, BLACK, GOLD, GREEN, CREAM = (.275, .062, .038), (.038, .030, .028), (.44, .27, .09), (.050, .085, .056), (.56, .47, .33)
def sett(k, e):
    c = np.broadcast_to(np.float32(RED), (*k.shape, 3)); b = lambda a, z: st(a - e, a + e, k) * (1 - st(z - e, z + e, k)); c = mix(c, BLACK, 1 - st(.27 - e, .27 + e, k)); c = mix(c, GOLD, b(.36, .40)); c = mix(c, GREEN, b(.60, .78)); return mix(c, CREAM, st(.95 - e, .95 + e, k))
def plaid(u, v, cell, thread, e):
    """Both ways across, one thread over and one under, each thread of one colour."""
    q = lambda a: np.abs(np.mod((np.floor(a / thread) + .5) * thread / cell, 1) - .5) * 2
    a, b = sett(q(u), e), sett(q(v), e); over = np.mod(np.floor(u / thread) + np.floor(v / thread), 4) < 2; return np.where(over[..., None], a * .78 + b * .22, a * .22 + b * .78)
def tartan(u, v, w, h, g, cell, off, hem):
    s, hh = shade("wool_boucle", u, v, .55); t, h2 = shade("poly_wool_herringbone", u, v, .30); wob = .0018 * (nz(u, v, .12, 3) - .5)
    c = plaid(u + off[0] + wob, v + wob + .013, cell, .0017, .02) * (.55 + .30 * s + .15 * t)[..., None] * (.82 + .36 * nz(u, v, .5, 5))[..., None]
    fade = .22 * st(.35, .75, nz(u, v * .4, .5, 6)) + .10; c = mix(c, c.mean(2, keepdims=True) * np.float32([1.25, 1.08, .86]) + .02, fade) # (sun on the side by the glass)
    y = v - hem; a, p = stitch(y - .032, u); b, p2 = stitch(u - .008, v); b2, p3 = stitch(u - w + .008, v); th, dr = np.maximum(a, np.maximum(b, b2)), np.maximum(p, np.maximum(p2, p3)); c = mix(c, (.30, .10, .07), th * .7) * (1 - .22 * dr)[..., None]
    c = mix(c, (.13, .095, .065), .35 * st(.10, 0, y) * st(.3, .7, nz(u, v, .06, 7))); return c, .93 - .04 * s, .00016 * hh + .00010 * h2 - .0006 * dr + .0004 * th
def rugwool(u, v, w, h, g):
    x, y = u - .018, v - .018; wob = .010 * (nz(u, v, .5, 1) - .5) + .004 * (nz(u, v, .09, 2) - .5); s, hh = shade("wool_boucle", u, v, .62); s2, h2 = shade("curly_teddy_natural", v * 1.03, u, .5)
    c = plaid(x + wob, y + wob * .8 + .06, .385, .0040, .034); c = mix(c, c.mean(2, keepdims=True) * np.float32([1.12, .98, .82]), .16 + .30 * nz(u, v, .8, 17)); c = mix(c, c * np.float32([.70, .62, .55]), st(.45, .80, nz(u, v, .33, 18)) * .7); pile = nz(u, v, .012, 4, 2)
    c = c * (.48 + .34 * s + .18 * s2)[..., None] * (.70 + .6 * nz(u, v, .7, 8))[..., None]
    ridge = .5 + .5 * np.sin(v / .0040 * TAU + 2 * nz(u, v, .03, 9)); c *= (.86 + .2 * ridge)[..., None]
    # walked on: from the door's side to the fire and before the sofa the nap is down and pale, in one place through to the warp
    path = np.exp(-((x - 1.02 - .22 * np.sin(y * 1.6)) / .30) ** 2) * .8 + np.exp(-(((x - 2.42) / .22) ** 2)) * np.exp(-((y - 1.0) / .75) ** 2) * .6; worn = np.clip(path * (.4 + 1.0 * nz(u, v, .22, 10)), 0, 1)
    gray = c.mean(2, keepdims=True); c = mix(c, gray * np.float32([1.35, 1.08, .82]) + .022, .55 * worn); bare = st(.98, 1.2, worn * .8 + .55 * nz(u, v, .035, 11)); c = mix(c, np.float32([.33, .26, .17]) * (.55 + .5 * ridge)[..., None], bare * .6)
    stain = st(.045, .036, np.hypot(x - 2.28, y - .64) + .012 * nz(u, v, .05, 12)); c = mix(c, c * np.float32([.55, .42, .32]), stain * .75); c = mix(c, c * np.float32([.60, .52, .42]), .6 * st(.60, .74, nz(u, v, .30, 13)))
    rg = np.random.default_rng(5); mark = np.zeros_like(u) # sparks out of the hearth, ash trodden in
    for _ in range(26): a, b, q = rg.random() * 1.9 + .1, h - .05 - rg.random() ** 2 * .7, .0016 + rg.random() ** 3 * .006; d = np.hypot(x - a, y - b) + .0015 * (nz(u, v, .006, 14, 2) - .5); mark = np.maximum(mark, st(q * 1.5, q, d))
    c = mix(c, (.022, .016, .013), mark * .92); ash = st(1.55, 2.0, y) * st(.5, .72, nz(u, v, .09, 15)); c = mix(c, (.34, .32, .29), .30 * ash); e = np.minimum(np.minimum(x, w - .036 - x), np.minimum(y, h - .036 - y)); c = mix(c, np.float32([.17, .045, .03]) * s[..., None], st(.016, .012, e))
    c = mix(c, (.12, .09, .062), .30 * st(.12, 0, e) * nz(u, v, .05, 16)); return c, np.full_like(u, .95), .00055 * hh + .0003 * h2 + .0006 * ridge * (1 - .5 * worn) + .0011 * pile * (1 - worn) - .0016 * mark - .0010 * bare
def cord(u, v, w, h, g, tone):
    s, hh = shade("wool_boucle", u, v, .4); tw = .5 + .5 * np.sin((v + u * 1.4) * TAU / .0052); return np.float32(tone) * ((.55 + .45 * s) * (.62 + .5 * tw) * (.75 + .5 * nz(u, v, .05, 20)))[..., None], np.full_like(u, .93), .0006 * tw
def coir(u, v, w, h, g):
    x = u / .0062 + .35 * np.floor(v / .0054) % 1; i, j = np.floor(x), np.floor(v / .0054); r = np.random.default_rng(3).random((512, 512)); t = r[j.astype(int) % 512, i.astype(int) % 512]; t2 = r[(j.astype(int) + 99) % 512, (i.astype(int) + 7) % 512]
    d = np.hypot(x - i - .3 - .4 * t, v / .0054 - j - .3 - .4 * t2); tip = np.clip(1.05 - d * 1.35, 0, 1); f = nz(u * 3, v, .0035, 21, 3); s, hh = shade("dirty_carpet", u, v, .5); e = np.minimum(np.minimum(u, w - u), np.minimum(v, h - v))
    c = np.float32([.36, .225, .095]) * ((.25 + .85 * tip) * (.55 + .7 * t) * (.62 + .6 * f) * (.6 + .4 * s))[..., None]; line = st(.030, .033, e + .003 * (f - .5)) * st(.050, .047, e + .003 * (f - .5)) + st(.060, .063, e + .003 * (f - .5)) * st(.071, .068, e + .003 * (t - .5)); c = mix(c, c * np.float32([.24, .22, .24]), line * .9)
    tr = np.exp(-(((u - .43) / .26) ** 2 + ((v - .26) / .17) ** 2)); c = mix(c, np.float32([.25, .195, .13]) * (.4 + .8 * f * tip + .2)[..., None], np.clip(tr * (.35 + .8 * nz(u, v, .08, 22)), 0, .75)); mud = st(.60, .72, nz(u, v, .035, 23)) * tr; c = mix(c, (.105, .078, .052), mud * .8); return c, np.full_like(u, .95), .0030 * tip * (1 - .5 * tr) + .001 * f
def throw(u, v, w, h, g):
    s, hh = shade("poly_wool_herringbone", u, v, .42); s2, h2 = shade("wool_boucle", u, v, .6); e = .0022; band = lambda a, b: st(a - e, a + e, v) * (1 - st(b - e, b + e, v)); wob = .003 * (nz(u, v, .1, 30) - .5); v = v + wob
    zig = .5 + .5 * np.sin((v + np.abs(np.mod(u, .024) - .012)) * TAU / .0068); c = mix(np.broadcast_to(np.float32([.47, .40, .29]), (*u.shape, 3)), (.30, .245, .175), zig * .26)
    for m in (0, 1):
        q = lambda a, b: band(a, b) if m == 0 else band(h - b, h - a)
        for a, b, t in ((.10, .185, (.075, .10, .115)), (.200, .212, (.36, .19, .055)), (.225, .310, (.20, .052, .034)), (.323, .335, (.075, .10, .115))): c = mix(c, t, q(a, b) * (.86 + .1 * zig))
    c = c * ((.55 + .10 * s + .35 * s2) * (.80 + .4 * nz(u, v, .35, 31)))[..., None]; a, p = stitch(u - .010, v, .009, .0012); b, p2 = stitch(u - w + .010, v, .009, .0012); c = mix(c, (.40, .33, .22), np.maximum(a, b)); return c, np.full_like(u, .94), .0003 * hh + .00035 * h2 + .00035 * zig - .0007 * np.maximum(p, p2)
def woven(u, v, w, h, g, tone, kind):
    if kind == "herring": s, hh = shade("poly_wool_herringbone", u, v, .34); zig = .5 + .5 * np.sin((v + np.abs(np.mod(u, .028) - .014)) * TAU / .0074); s = s * .5 + .15 + .72 * zig; hh = hh * .5 + 1.5 * zig
    else: s, hh = shade("ribbed_corduroy", v, u, .40) if kind == "cord" else shade("rough_linen", u, v, .5)
    e = np.minimum(np.minimum(u, w - u), np.minimum(v, h - v)); c = np.float32(tone) * ((.40 + .60 * s) * (.62 + .45 * nz(u, v, .2, 33) + .35 * nz(u, v, .025, 35)))[..., None]; mid = np.exp(-(((u / w - .5) / .26) ** 2 + ((v / h - .5) / .26) ** 2)); c = mix(c, c * 1.35 + .02, mid * .35 * nz(u, v, .05, 34)); d = np.exp(-(e / .006) ** 2); return c * (1 - .35 * d)[..., None], np.full_like(u, .92), .00035 * hh - .0009 * d + .0007 * d * np.sin(np.where(np.minimum(u, w - u) < np.minimum(v, h - v), v, u) * TAU / .021)
def kilim(u, v, w, h, g):
    """A flat-woven cushion: bands and a field of stepped diamonds, each a run of weft of its own dye."""
    q = .0062; a, b = np.abs(np.floor((u - w / 2) / q) + .5), np.abs(np.floor((v - h / 2) / q) + .5); H = h / 2 / q; dy = np.float32([[.215, .050, .022], [.52, .42, .27], [.030, .038, .062], [.30, .155, .040], [.060, .030, .018]]); k = np.zeros(u.shape, int)
    step = lambda x, y, r, s=2: np.floor(x / s) + np.floor(y / s) < r / s # (its edge goes up in stairs, as a slit weave must)
    for r, c in ((30, 4), (28, 1), (23, 0), (19, 2), (13, 1), (9, 3), (4, 4)): k = np.where(step(a, b, r), c, k)
    m = np.mod(np.floor((u - w / 2) / q) + 7, 14) - 6.5; n = b - (H - 11.5); band = np.abs(n) < 6.5; k = np.where(band, 2, k)
    for r, c in ((6.5, 1), (4.5, 0), (2.5, 3)): k = np.where(band & (np.abs(m) + np.abs(n) < r), c, k)
    for z, c in ((7.0, 1), (8.2, 4), (-7.0, 1), (-8.2, 4)): k = np.where(np.abs(n - z) < .7, c, k)
    for cx in (1, -1): k = np.where(step(np.abs(a - 30), np.abs(b - 13), 7, 1) & ~band, 1, k); k = np.where(step(np.abs(a - 30), np.abs(b - 13), 4, 1) & ~band, 2, k)
    s, hh = shade("rough_linen", u, v, .34); lot = nz(u * .12, v, .010, 61, 2); rib = .5 + .5 * np.sin(v * TAU / .0044) # (every bobbin took the dye a little differently)
    c = dy[k] * ((.50 + .50 * s) * (.58 + .62 * lot) * (.80 + .20 * rib) * (.80 + .4 * nz(u, v, .16, 62)))[..., None]; worn = np.exp(-(((u / w - .5) / .30) ** 2 + ((v / h - .5) / .30) ** 2)) * st(.45, .75, nz(u, v, .03, 63)); c = mix(c, c * .8 + np.float32([.10, .075, .05]), .45 * worn)
    e = np.minimum(np.minimum(u, w - u), np.minimum(v, h - v)); d = np.exp(-(e / .006) ** 2); return c * (1 - .4 * d)[..., None], np.full_like(u, .93), .0003 * hh + .00035 * rib - .0009 * d
def camp(u, v, w, h, g):
    """Made from the end of an old camp blanket: thick twill, felted, three stripes woven in at either side."""
    s, hh = shade("poly_wool_herringbone", u, v, .30); tw = .5 + .5 * np.sin((u + v) * TAU / .0052); c = np.float32([.070, .078, .046]) * np.ones(u.shape + (1,), np.float32); x = np.abs(v - h / 2) + .0010 * (nz(u, v, .012, 71) - .5)
    for z, t, k in ((.092, .011, (.50, .40, .24)), (.122, .017, (.20, .035, .018)), (.152, .011, (.50, .40, .24))): c = mix(c, k, st(t / 2 + .0006, t / 2 - .0006, np.abs(x - z)))
    pill = st(.70, .82, nz(u, v, .0075, 72, 2)) * st(.4, .7, nz(u, v, .08, 73)); c = c * ((.45 + .55 * s) * (.74 + .30 * tw) * (.62 + .72 * nz(u, v, .11, 74)))[..., None]; c = mix(c, c * 1.5 + .02, .5 * pill); fade = st(.35, .8, nz(u, v, .22, 75)); c = mix(c, c * 1.18 + np.float32([.018, .015, .008]), .6 * fade)
    e = np.minimum(np.minimum(u, w - u), np.minimum(v, h - v)); d = np.exp(-(e / .006) ** 2); return c * (1 - .4 * d)[..., None], np.full_like(u, .95), .0004 * hh + .0003 * tw + .0008 * pill - .0009 * d
def fleece(u, v, w, h, g):
    """Cream wool, yellower at its tips, grey where it is walked on, dark down between the locks."""
    a, b = u + .010 * (nz(u, v, .05, 80) - .5), v + .010 * (nz(u, v, .05, 81) - .5); r = np.random.default_rng(82).random((3, 256, 256)).astype(np.float32); s = .0145; x, y = a / s, b / s; i, j = np.floor(x).astype(int), np.floor(y).astype(int); d1 = np.full(u.shape, 9., np.float32); tone = np.zeros_like(u); ang = np.zeros_like(u)
    for q in (-1, 0, 1):
        for p in (-1, 0, 1): e, f = (j + q) % 256, (i + p) % 256; dx, dy = i + p + r[0][e, f] - x, j + q + r[1][e, f] - y; d = np.hypot(dx, dy); m = d < d1; d1 = np.where(m, d, d1); tone = np.where(m, r[2][e, f], tone); ang = np.where(m, np.arctan2(dy, dx), ang)
    curl = .5 + .5 * np.sin(d1 * 17 + ang * 2 + tone * 40); fine = nz(u * 1.0, v, .0022, 83, 2); up = np.clip(1 - d1 * .95, 0, 1); s_, hh = shade("curly_teddy_natural", u, v, .30); low = nz(u, v, .16, 84); mid = nz(u, v, .04, 85)
    c = np.float32([.86, .75, .575]) * ((.50 + .50 * up ** .7) * (.80 + .16 * curl + .20 * (fine - .5) * 2) * (.72 + .30 * s_) * (.80 + .34 * tone))[..., None]; c = mix(c, c * np.float32([1.02, .86, .60]), .55 * st(.4, .75, low)); tread = np.exp(-(((u - w / 2 + .05) / .24) ** 2 + ((v - h / 2 - .02) / .19) ** 2)); c = mix(c, c * np.float32([.74, .70, .66]), tread * (.35 + .5 * mid)); c = mix(c, (.34, .26, .17), .35 * st(.68, .82, nz(u, v, .05, 86)))
    return c, np.full_like(u, .96), .0011 * up + .00035 * curl + .0002 * fine + .0002 * hh
def canvas(u, v, w, h, g, cuff=False):
    s, hh = shade("denim_fabric", u, v, .30); z = g["pos"][..., 2]; low = nz(u, v, .16, 40); c = np.float32([.275, .165, .075]) * ((.25 + .75 * s) * (.60 + .72 * low))[..., None]; crease = nz(u, v * 1.6, .022, 41); c = mix(c, np.float32([.42, .30, .17]) * (.5 + .5 * s)[..., None], .20 * st(.5, .8, crease)) # (the wax gone along the folds)
    th, dr = np.zeros_like(u), np.zeros_like(u)
    lines = [(v - h + (.0 if h < .1 else .024), u), (v - h + (.0 if h < .1 else .030), u)]
    if h > .3: lines += [(u - w * .5 + .004, v), (u - w * .5 - .004, v)] + ([] if cuff else [(v - .20, u), (v - .206, u)])
    for d, a in lines: q, p = stitch(d, a, .0042, .0008); th, dr = np.maximum(th, q), np.maximum(dr, p)
    c = mix(c * (1 - .30 * dr)[..., None], (.46, .34, .17), th * .8)
    if h > .3 and not cuff: # two pockets, their flaps, on the side that shows
        for m in (-1, 1): a, b = np.abs(u - w * (.25 + .115 * m)) - .058, np.abs(v - h + .19) - .075; e = np.maximum(a, b); q, p = stitch(e + .005, np.where(a > b, v, u), .0042, .0008); inn = st(.0008, -.0008, e); c = mix(c * (1 + .06 * inn - .45 * np.exp(-(e / .0016) ** 2))[..., None], (.46, .34, .17), q * .8); dr = np.maximum(dr, p * .5); dr = dr - inn * .8
    grime = np.maximum(st(.66, .80, nz(u, v, .11, 42)), st(.07, 0, h - v) * .7 * (1 if cuff else .5)); c = mix(c, (.075, .055, .036), .55 * grime); return c, .80 - .16 * st(.4, .7, low), .00045 * hh - .0014 * dr + .0005 * th + .0012 * crease
def cord_uroy(u, v, w, h, g): s, hh = shade("ribbed_corduroy", u, v, .24); return np.float32([.125, .068, .034]) * ((.35 + .65 * s) * (.8 + .4 * nz(u, v, .05, 45)))[..., None], np.full_like(u, .88), .0006 * hh
def felt(u, v, w, h, g):
    flat = (u, v); u, v = g["pos"][..., 0] + .6 * g["pos"][..., 1], g["pos"][..., 2] + .6 * g["pos"][..., 1] # (by where it is: laid out round its middle, everything ran together there)
    s, hh = shade("polar_fleece", u, v, .45); l = nz(u, v, .06, 50); c = np.float32([.235, .165, .105]) * ((.72 + .28 * s) * (.72 + .55 * l))[..., None]; sweat = st(.02, 0, np.abs(flat[1] - h * .52)) if h > .12 else 0 * u; c = mix(c, (.085, .055, .034), .5 * sweat * nz(u, v, .02, 51)); dust = st(.6, .78, nz(u, v, .04, 52)); c = mix(c, (.40, .33, .25), .3 * dust); rim = st(.006, .002, h - flat[1]) if h > .15 else 0 * u; c = mix(c, c * .6, rim); return c, np.full_like(u, .93), .00012 * hh + .0002 * nz(u, v, .003, 53, 2)
def strap(u, v, w, h, g, tone): s, hh = shade("brown_leather", u, v, .35); return np.float32(tone) * ((.4 + .6 * s) * (.7 + .5 * nz(u, v, .03, 55)))[..., None], .50 + .2 * nz(u, v, .02, 56), .0002 * hh
def knit(u, v, w, h, g):
    # stocking stitch: vees in rows, the cuff in ribs
    p, q = w / 64, .0052; rib = v > h * .60; x = np.mod(u / p, 1); y = np.mod(v / q + np.abs(x - .5) * 1.1, 1); vee = np.clip(1 - np.abs(np.abs(x - .5) - .25) * 4.2, 0, 1) ** .6 * (.45 + .55 * np.sin(y * math.pi)); vee = np.where(rib, vee * (.35 + .65 * (np.mod(u / (2 * p), 1) < .5)), vee)
    s, hh = shade("wool_boucle", u, v, .3); row = np.random.default_rng(9).random(999)[np.floor(v / q).astype(int) % 999]; c = np.float32([.085, .115, .150]) * ((.30 + .95 * vee) * (.5 + .5 * s) * (.8 + .3 * row))[..., None]; c = mix(c, np.float32([.42, .36, .27]) * (.3 + .9 * vee)[..., None], st(.30, .31, v / h) * st(.40, .39, v / h) * .9); return c, np.full_like(u, .95), .0016 * vee + .0002 * hh
def hide(u, v, w, h, g, foot):
    s, hh = shade("brown_leather", u, v, .30); z = g["pos"][..., 2] - foot; l = nz(u, v, .05, 60); c = np.float32([.235, .115, .048]) * ((.45 + .55 * s) * (.60 + .75 * l))[..., None]; a = np.abs(np.mod(u / w + .5, 1) - .5) * w # (how far round from the front)
    crack = st(.62, .74, nz(u, v * 2.5, .007, 61, 3)); c = mix(c, np.float32([.38, .24, .13]), .40 * crack)
    # the tongue between the facings, seams in pairs, the toe scuffed pale, the heel's counter
    top = st(h * .55, h * .53, v); fac = st(.0135, .0125, a) * top; c = mix(c, c * .42, fac); th, dr = np.zeros_like(u), np.zeros_like(u)
    for d, al, on in ((a - .017, v, top), (a - .030, v, top), (a - .0325, v, top), (v - h * .60, u, 1), (v - h * .60 - .0035, u, 1), (v - .105, u, st(.03, .032, a)), (v - .040, u, 1)): q, p = stitch(d, al, .0030, .0006); th, dr = np.maximum(th, q * on), np.maximum(dr, p * on)
    c = mix(c * (1 - .35 * dr)[..., None], (.42, .30, .15), th * .75); scuff = st(.80, .97, v / h + .22 * (nz(u, v, .018, 62) - .5)); c = mix(c, (.42, .29, .18), .55 * scuff * nz(u, v, .006, 63))
    c = mix(c, (.035, .022, .014), st(.050, .030, v) * .85); mud = st(.075, .022, z + .05 * (nz(u, v, .03, 64) - .5)); mud = np.maximum(mud * st(.25, .5, nz(u, v, .012, 65) + mud * .4), .5 * st(.72, .8, nz(u, v, .016, 66)) * st(.16, .06, z)); c = mix(c, np.float32([.215, .165, .115]) * (.55 + .7 * nz(u, v, .008, 67))[..., None], mud * .88)
    return c, np.clip(.46 + .22 * l + .4 * mud - .06 * s, 0, 1), .00025 * hh - .0008 * dr + .0004 * th - .0014 * fac + .0010 * mud * nz(u, v, .006, 68) - .0003 * crack
def rubber(u, v, w, h, g): l = nz(u, v, .02, 70); c = np.float32([.060, .046, .036]) * (.6 + .8 * l)[..., None]; q, p = stitch(v - h * .16, u, .0055, .0010); c = mix(c, (.40, .30, .17), q * .7); mud = st(.38, .62, nz(u, v, .015, 71)); return mix(c, np.float32([.205, .155, .108]) * (.6 + .6 * nz(u, v, .006, 72))[..., None], mud * .85), .78 + .15 * mud, .0010 * mud - .0004 * p
def brass(u, v, w, h, g): return np.float32([.30, .20, .085]) * (.6 + .6 * nz(u, v, .006, 75))[..., None], .38 + .2 * nz(u, v, .004, 76), 0 * u

# ---- sheets ------------------------------------------------------------------
def baked(o, n):
    """For every dot of its sheet: how open it lies, and where in the room."""
    g = K.G("find"); P = g.n("NewGeometry").outputs["Position"]; ao = g.n("AmbientOcclusion", {"Distance": .16}, samples=1).outputs["AO"]; e = g.n("Emission"); g.n("OutputMaterial", {"Surface": e.outputs[0]}); im = D.images.new("find", n, n, alpha=True, float_buffer=True); q = g.n("TexImage"); q.image = im; g.t.nodes.active = q; q.select = True
    o.data.materials.clear(); o.data.materials.append(g.m); C.scene.render.bake.margin = 6; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; R_ = []
    for src, s in ((ao, 48), (P, 1)):
        g.t.links.new(src, e.inputs["Color"]); C.scene.cycles.samples = s; bpy.ops.object.bake(type="EMIT"); a = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(a); R_.append(a.reshape(n, n, 4)[..., :3].copy())
    return R_
def sized(a, n):
    if a.shape[0] == n: return a
    x = (np.arange(n) + .5) / n; u, v = np.meshgrid(x, x); return samp(a, u, v)
def paint(S, o, size):
    n0 = min(1024, size); ao, pos = baked(o, n0); from PIL import Image, ImageFilter; k = ao[..., 0]; k = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255; ao, pos = sized(k, size), sized(pos, size)
    col, ro, ht = np.full((size, size, 3), .15, np.float32), np.full((size, size), .9, np.float32), np.zeros((size, size), np.float32); px = size / S.m; DOTS[0] = px
    for x, y, w, h, f, kw in S.R:
        m = 5 / px; a, b, c_, d = max(0, int((x - m) * px)), min(size, int((x + w + m) * px) + 1), max(0, int((y - m) * px)), min(size, int((y + h + m) * px) + 1); u, v = np.meshgrid((np.arange(a, b) + .5) / px - x, (np.arange(c_, d) + .5) / px - y); u, v = np.clip(u, 0, w).astype(np.float32), np.clip(v, 0, h).astype(np.float32); s = (slice(c_, d), slice(a, b))
        c, r, q = f(u, v, w, h, dict(pos=pos[s], ao=ao[s]), **kw); col[s], ro[s], ht[s] = c, r, q
    col = col * (.42 + .58 * st(.12, .92, ao))[..., None]; gx, gy = np.gradient(ht, axis=1) * px, np.gradient(ht, axis=0) * px; l = np.hypot(gx, gy); f = np.minimum(1, 1.1 / np.maximum(l, 1e-6)); nx, ny = -gx * f, -gy * f; nzz = 1 / np.sqrt(1 + nx * nx + ny * ny); nrm = np.dstack([nx * nzz, ny * nzz, nzz]) * .5 + .5
    s = np.clip(col, 0, 1); s = np.where(s <= .0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - .055); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[::-1]
    Image.fromarray(u8(np.dstack([s, np.clip(ro, 0, 1)]))).save(f"{K.OUT}/{S.name}.png", compress_level=1); Image.fromarray(u8(nrm)).save(f"{K.OUT}/{S.name}-n.png", compress_level=1); said("sheet", S.name, size, round(px), "dots a metre")

if __name__ == "__main__":
    for turn in (0, 1): # (once to learn how much stuff it takes, once to cut it)
        rnd.seed(23)
        S = solid(sofa()); curtains(); rug(); blanket(S)
        Rz = lambda a, x: Matrix.Rotation(a, 4, x)
        c1 = cushion((2.95, 7.22, .82), Rz(.16, "Z") @ Rz(math.radians(-68), "Y") @ Rz(.10, "Z"), .47, kilim, S, 1)
        c2 = cushion((2.95, 6.66, .80), Rz(-.16, "Z") @ Rz(math.radians(-60), "Y") @ Rz(.07, "Z"), .42, camp, S, 4); piping(c1, SOFT, (.060, .030, .018)); piping(c2, SOFT, (.30, .24, .15)); said("cushions")
        sheepskin(); coat(); felt_hat(); knit_cap(); boots()
        if not turn: [D.objects.remove(o) for o in list(D.objects)]; [q.plan() for q in (CUR, RUG, SOFT, SMALL)]
    ob = {}
    for s in (CUR, RUG, SOFT, SMALL): ob[s.name] = K.join(s.name.replace("cloth-", "") if s is not CUR else "curtain", s.L, 180 if s is not SMALL else 50); print(s.name, K.tris(ob[s.name]), "triangles; full to", round(float(s.top.max()), 2), "of", s.m, flush=True)
    # the fringe's yarn takes its light from above: thin as it is, half of each thread would else wear the light of the floor's underside
    o = ob["cloth-rug"]; d = o.data; N = [Vector(q.vector) for q in d.corner_normals]; x0, x1 = -1.0 - .004, 1.7 + .004
    for l in d.loops:
        p = d.vertices[l.vertex_index].co
        if p.y > 5.6 and p.z < .0790 and (p.x < x0 or (p.x > x1 and p.y > 6.05)): q = N[l.index]; N[l.index] = Vector((q.x * .45, q.y * .45, abs(q.z) + .55)).normalized()
    d.normals_split_custom_set(N)
    for a, b, c in (((-9, 9), (0, 12), .0605),): f = K.mesh("floor", [(a[0], b[0], c), (a[1], b[0], c), (a[1], b[1], c), (a[0], b[1], c)], [(0, 1, 2, 3)])
    wall = K.mesh("wall", [(.66, 2.575, 0), (1.45, 2.575, 0), (1.45, 2.575, 3), (.66, 2.575, 3)], [(3, 2, 1, 0)])
    for s in (CUR, RUG, SOFT, SMALL):
        if s.name in os.environ.get("ONLY", s.name): paint(s, ob[s.name], SIZE)
    for s in (CUR, RUG, SOFT, SMALL): # from here on it wears its sheet
        o = ob[s.name]; m = D.materials.new(s.name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.1 * len(s.name) / 2, .5, .5, 1); o.data.materials.clear(); o.data.materials.append(m)
        for p in o.data.polygons: p.material_index = 0
    if LOOK:
        from PIL import Image
        for s in (CUR, RUG, SOFT, SMALL): m = ob[s.name].data.materials[0]; t = m.node_tree; q = t.nodes.new("ShaderNodeTexImage"); q.image = D.images.load(f"{K.OUT}/{s.name}.png"); q.image.alpha_mode = "CHANNEL_PACKED"; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); t.links.new(q.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .85; e = t.nodes.new("ShaderNodeTexImage"); e.image = D.images.load(f"{K.OUT}/{s.name}-n.png"); e.image.colorspace_settings.name = "Non-Color"; nn = t.nodes.new("ShaderNodeNormalMap"); t.links.new(e.outputs[0], nn.inputs["Color"]); t.links.new(nn.outputs[0], b.inputs["Normal"])
        V = [((.3, 4.4, 1.6), (1.0, 2.6, 1.35), 40, (-.3, .8, .6)), ((1.5, 3.05, .45), (1.03, 2.70, .13), 50, (.2, .8, .6)), ((1.5, 5.2, 1.6), (3.4, 6.6, .55), 32, (-.7, -.2, .7)), ((2.0, 6.0, 1.25), (3.3, 6.9, .65), 42, (-.6, -.5, .7)), ((2.3, 4.6, 1.3), (3.35, 5.65, .55), 42, (-.6, -.5, .7)), ((.05, 4.0, 1.2), (.05, 2.95, .06), 45, (-.6, .4, .6)), ((.9, 5.1, .75), (1.6, 5.95, .06), 45, (-.6, -.4, .6)), ((-.5, 6.0, 1.1), (-1.5, 7.1, .06), 42, (.6, -.4, .5)), ((-.9, 6.6, .45), (-1.4, 7.1, .06), 45, (.6, -.4, .4))]
        W = Image.new("RGB", (1500, 1560))
        for i, (e, a, l, u) in enumerate(V): K.look(f"{K.OUT}/cl{i}.png", e, a, l, (500, 520), u, 12); W.paste(Image.open(f"{K.OUT}/cl{i}.png").convert("RGB"), (i % 3 * 500, i // 3 * 520))
        W.save(f"{K.OUT}/cloth-look.png"); said("look")
    K.packs({s.name: (min(SIZE, 2048), 2048, 1024) for s in (CUR, RUG, SOFT, SMALL) if s.name in os.environ.get("ONLY", s.name)}, (200, 200), (140, 130))
    K.save_shares("cloth", list(ob.values()), "cloth-curtain=.13", "cloth-rug=.14", "cloth-soft=.15", "cloth-small=.18")
