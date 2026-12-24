# What tells that somebody was just here: his winter things about the room, by
# the door, the hearth, the desk, on shelves and on the floor. All of it stands
# or hangs on what was there before; nothing of that is touched.
# models/lived.glb: two sheets (lived, lived-b), a shape for each.
#   python lived.py <a|b|ab> [sheet size, 0: only look] [samples]; ONLY=door,hearth looks at some; V=0,3 at some views
# Written in the PAGE's axes: x, y up, z to the lake (pieces.py).
import sys, os, time; T0 = time.time(); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, random
import numpy as np
from kit import D, C, Vector, Matrix
from mathutils import noise as N
from pieces import *
PART = sys.argv[1] if len(sys.argv) > 1 else "a"; SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 0; K.start(int(sys.argv[3]) if len(sys.argv) > 3 else 4)
ONLY = [s for s in os.environ.get("ONLY", "").split(",") if s]; TAU = 2 * PI; FLOOR = .0615; SETS = {"a": [], "b": []}; things = []
lerp = lambda a, b, t: a + (b - a) * t
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x))
nz = lambda x, y=0.0, z=0.0: N.noise(Vector((x, y, z)))
def add(*L):
    for o in L: add(*o) if isinstance(o, (list, tuple)) else things.append(o)
def spline(Q, t):
    n = len(Q) - 1; x = clamp(t) * n; i = min(int(x), n - 1); f = x - i; a, b, c, d = Q[max(i - 1, 0)], Q[i], Q[i + 1], Q[min(i + 2, n)]
    return [.5 * (2 * q + (r - p) * f + (2 * p - 5 * q + 4 * r - s) * f * f + (3 * q - p - 3 * r + s) * f ** 3) for p, q, r, s in zip(a, b, c, d)]
def skin(P, m, tint, M=None, ring=False, flip=False, thick=0, soft=True, seam=None):
    """Rows of points made a skin that knows its own flat metres (g), so that threads follow the cloth; ring: each row closes. seam(i, j): how far from its next seam (st)."""
    nv, nu = len(P), len(P[0]); V = [tuple(q) for r in P for q in r]; w = nu if ring else nu - 1
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 1) for i in range(w)]
    if flip: F = [f[::-1] for f in F]
    o = K.mesh("s", V, F); d = lambda a, b: (Vector(a) - Vector(b)).length; mid = P[nv // 2]; U = [0.0]
    for i in range(nu): U.append(U[-1] + max(d(r[i], r[(i + 1) % nu]) for r in (P[0], mid, P[-1])))
    W = [0.0]
    for a, b in zip(P, P[1:]): W.append(W[-1] + sum(d(a[i], b[i]) for i in range(0, nu, 4)) / len(range(0, nu, 4)))
    G = np.zeros((len(o.data.loops), 3), np.float32); S = G.copy(); S[:, 0] = 9; du, dv = rnd(0, 9), rnd(0, 9); k = 0
    for j in range(nv - 1):
        for i in range(w):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for a, b in (q[::-1] if flip else q):
                G[k] = (U[a] + du, W[b] + dv, 0)
                if seam: S[k] = seam(a, b, U[a], W[b], U, W)
                k += 1
    me = o.data; me.materials.append(m)
    for name, A in (("g", G), ("st", S), ("t", np.tile(np.array(tint, np.float32), (len(G), 1)))): me.attributes.new(name, "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", A.ravel())
    me.attributes.new("metal", "INT", "FACE").data.foreach_set("value", [0] * len(me.polygons))
    if soft: me.shade_smooth()
    if thick: K.mod(o, "SOLIDIFY", thickness=thick, offset=0); o = K.real(o)
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-7); b.to_mesh(o.data); b.free()
    if M is not None: o.data.transform(M)
    return o
def tu(P, r, m, tint=(1, 1, 1), n=8, **k):
    """A cord or rod; a thin one is marked: it needs its colour, not a patch of its own (laid)."""
    o = put(K.tube("t", P, r, None, n), m, tint, 1, **k)
    if r < .0064: o["thin"] = 1
    return o
def blob(at, r, m, tint, rough=.25, seed=0, n=2, M=None, foot=None):
    """A lump, uneven; foot: cut flat there."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=n, radius=1); o = C.object
    for v in o.data.vertices:
        q = v.co.copy(); k = 1 + rough * (N.noise(q * 1.3 + Vector((seed * 3.7, 0, 1))) + .5 * N.noise(q * 3.1 + Vector((seed, 5, 1)))); v.co = Vector((q.x * r[0] * k, q.y * r[1] * k, q.z * r[2] * k))
        if foot is not None and v.co.y < foot: v.co.y = foot
    o.data.shade_smooth(); return put(o, m, tint, 1, T(at) @ (M or Matrix()))
def crumple(r, seed, m, tint, M, st, foot):
    """A sheet balled in the fist: flat bits between sharp folds."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = C.object; q = random.Random(seed); F = [(Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized(), q.uniform(.68, 1.0)) for _ in range(26)]
    for v in o.data.vertices: d = v.co.normalized(); k = min(1.15, min((h / max(.05, d.dot(n)) for n, h in F if d.dot(n) > .05), default=1.0)); k *= 1 - .26 * max(0, nz(*(d * 2.6 + Vector((seed, 0, 0))))) + q.uniform(-.045, .045); v.co = d * k * r; v.co.y = max(-foot, v.co.y)
    o.data.shade_flat(); add(put(o, m, tint, 1, M, st=st))
def patch(surf, a0, a1, b0, b1, off, thick, m, tint, nu=14, nv=16, r=.12, M=None, stitch=.005, up=None):
    """A piece sewn on another (surf(a, b) -> its point, its outward way): lies on it, corners rounded, border stitched."""
    P = []; w = (Vector(surf(a1, (b0 + b1) / 2)[0]) - Vector(surf(a0, (b0 + b1) / 2)[0])).length; h = (Vector(surf((a0 + a1) / 2, b1)[0]) - Vector(surf((a0 + a1) / 2, b0)[0])).length
    for j in range(nv + 1):
        row = []; v = j / nv; e = min(v, 1 - v) * h; cut = r * w * (1 - math.sqrt(max(0, 1 - (1 - min(1, e / (r * w + 1e-9))) ** 2))) / w
        for i in range(nu + 1): u = lerp(cut, 1 - cut, i / nu); p, q = surf(lerp(a0, a1, u), lerp(b0, b1, v)); row.append(Vector(p) + Vector(q) * (off + (up(u, v) if up else 0)))
        P.append(row)
    return skin(P, m, tint, M, thick=thick, seam=lambda i, j, x, y, U, W: (min(x - U[0], U[nu] - x, y, W[-1] - y), x if min(y, W[-1] - y) < min(x, U[nu] - x) else y, 0))

# ---- what they are made of ----
def mul(g, c, k): return g.mix(1.0, c, g.grey(k), "MULTIPLY")
def stitched(g, c, r, h, light=(.34, .28, .17), at=.0045):
    x, y, _ = g.sep(g.st); s = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", x, at)), .0011, .0004), g.math("GREATER_THAN", g.math("SINE", g.math("MULTIPLY", y, TAU / .0052)), -.35)); d = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", x, at)), .0036, .0)
    return g.mix(s, mul(g, c, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", d, .35))), (*light, 1)), r, g.math("ADD", g.math("SUBTRACT", h, g.math("MULTIPLY", d, .0007)), g.math("MULTIPLY", s, .0005))
def waxed(g, c, r, h):
    """Waxed cotton: the wax gone from the ridges, dark where rain ran, mud splashed at the hem."""
    p = g.ramp(g.math("ADD", g.math("MULTIPLY", g.mid, .7), g.math("MULTIPLY", g.big, .5)), .48, .74); c = g.mix(g.math("MULTIPLY", p, .45), c, (.155, .130, .075, 1)); r = g.math("ADD", r, g.math("MULTIPLY", p, .22))
    f = g.noise(.012, 3, (1, 1, 1), seed=4); c = g.mix(g.math("MULTIPLY", g.ramp(f, .62, .72), .25), c, (.30, .26, .18, 1)); y = g.sep(g.pos)[2]; w = g.math("MULTIPLY", g.ramp(g.math("ADD", y, g.math("MULTIPLY", g.mid, .3)), 1.32, 1.14), .55); c = g.mix(w, c, (.030, .026, .018, 1)); r = g.math("SUBTRACT", r, g.math("MULTIPLY", w, .22))
    return stitched(g, c, r, g.math("ADD", h, g.math("MULTIPLY", g.noise(.02, 4, seed=8), .0012)))
def cords(g, c, r, h): x = g.sep(g.g)[0]; s = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", x, PI / .0042))); return mul(g, c, g.math("ADD", .45, g.math("MULTIPLY", s, .7))), r, g.math("ADD", h, g.math("MULTIPLY", s, .0009))
def knit(p, bands=None):
    """Stitches in columns, each a small V; bands: [(from, to, colour)] along the length."""
    def f(g, c, r, h):
        x, y, _ = g.sep(g.g); u = g.math("FRACT", g.math("DIVIDE", x, p)); a = g.math("ABSOLUTE", g.math("SUBTRACT", u, .5)); v = g.math("FRACT", g.math("ADD", g.math("DIVIDE", y, p * .8), g.math("MULTIPLY", a, 1.2))); t = g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", v, PI)), g.math("SUBTRACT", 1.0, g.math("POWER", g.math("ABSOLUTE", g.math("SUBTRACT", g.math("MULTIPLY", a, 4), 1.0)), 2.0)))
        for z0, z1, to in bands or []: z = g.sep(g.st)[1]; c = g.mix(g.math("MULTIPLY", g.math("GREATER_THAN", z, z0), g.math("LESS_THAN", z, z1)), c, (*to, 1))
        fz = g.ramp(g.noise(.0022, 2, seed=5), .5, .8); return g.mix(g.math("MULTIPLY", fz, .18), mul(g, c, g.math("ADD", .42, g.math("MULTIPLY", t, .75))), (.5, .45, .38, 1)), r, g.math("ADD", h, g.math("MULTIPLY", t, .0011))
    return f
def felted(g, c, r, h):
    f = g.noise(.0035, 3, (1, 1, 1), seed=6); s = g.ramp(g.math("ADD", g.math("MULTIPLY", g.mid, .6), g.math("MULTIPLY", g.big, .5)), .50, .68); return g.mix(g.math("MULTIPLY", s, .3), mul(g, c, g.math("ADD", .75, g.math("MULTIPLY", f, .5))), (.20, .165, .12, 1)), r, g.math("ADD", h, g.math("MULTIPLY", f, .0004))
def duck(g, c, r, h): # (heavy canvas: threads, oil and use)
    c, r, h = weave(.0026, .0005)(g, c, r, h); s = g.ramp(g.math("ADD", g.math("MULTIPLY", g.mid, .8), g.math("MULTIPLY", g.fine, .15)), .50, .70); return stitched(g, g.mix(g.math("MULTIPLY", s, .55), c, (.11, .082, .05, 1)), r, h, (.10, .07, .04))
def rusty(k=.5, col=(.115, .045, .018)):
    def f(g, c, r, h): s = g.math("MULTIPLY", g.ramp(g.math("ADD", g.math("MULTIPLY", g.mid, .62), g.math("ADD", g.math("MULTIPLY", g.big, .3), g.math("MULTIPLY", g.fine, .2))), .66 - .2 * k, .78 - .2 * k), .9); return g.mix(s, c, g.mix(g.fine, (*col, 1), (col[0] * 2.1, col[1] * 2.2, col[2] * 2.2, 1))), g.math("ADD", r, g.math("MULTIPLY", s, .4)), g.math("ADD", h, g.math("MULTIPLY", g.math("MULTIPLY", s, g.fine), .0006))
    return f
def zinced(g, c, r, h): # (galvanised: its flowers, white bloom where water stood)
    v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 62.0}).outputs[1]; c = g.mix(.30, c, g.n("VectorMath", {0: v, 1: (.33, .33, .33)}, operation="MULTIPLY").outputs[0]) if False else mul(g, c, g.math("ADD", .72, g.math("MULTIPLY", g.sep(v)[0], .45))); s = g.ramp(g.math("ADD", g.math("MULTIPLY", g.mid, .7), g.math("MULTIPLY", g.fine, .25)), .52, .66); c = g.mix(g.math("MULTIPLY", s, .5), c, (.40, .39, .36, 1)); return rusty(.36)(g, c, g.math("ADD", r, g.math("MULTIPLY", s, .25)), h)
def wet(g, c, r, h): return c, .10, g.math("MULTIPLY", g.mid, .0006)
def snowy(g, c, r, h): f = g.noise(.006, 4, seed=2); return mul(g, c, g.math("ADD", .72, g.math("MULTIPLY", f, .5))), r, g.math("ADD", h, g.math("MULTIPLY", f, .0022))
def rubbed(g, c, r, h): # (rubber: grey bloom, dried salt in a wavy line)
    y = g.sep(g.pos)[2]; q = g.math("ADD", y, g.math("MULTIPLY", g.mid, .06)); s = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", q, FLOOR + .105)), .008, .001), g.ramp(g.fine, .35, .6)); return g.mix(g.math("MULTIPLY", s, .6), g.mix(g.math("MULTIPLY", g.ramp(g.mid, .45, .7), .3), c, (.12, .11, .10, 1)), (.42, .40, .36, 1)), r, h
def salted(g, c, r, h): # (leather that dried and got wet and dried)
    y = g.sep(g.pos)[2]; q = g.math("ADD", y, g.math("MULTIPLY", g.mid, .09)); s = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", q, FLOOR + .215)), .010, .001), g.ramp(g.fine, .3, .6)); w = g.ramp(q, FLOOR + .22, FLOOR + .19); c = g.mix(g.math("MULTIPLY", w, .6), c, (.035, .020, .011, 1)); return stitched(g, g.mix(g.math("MULTIPLY", s, .5), c, (.42, .37, .30, 1)), g.math("SUBTRACT", r, g.math("MULTIPLY", w, .16)), h, (.42, .33, .20))
old_ = stuff("old", "wood_table_worn", 1.1, sat=.7, deep=1.2, rough=.62, wear=.7, bare=(.46, .33, .20), dirt=.8, dust=.45, relief=.0008); ash_ = stuff("ash", "fine_grained_wood", .7, sat=.6, deep=1.1, rough=.5, wear=.7, bare=(.52, .38, .22), dirt=.7, edge=.0025, relief=.0006)
iron_ = stuff("iron", None, rough=.52, rvar=.25, wear=.65, bare=(.20, .185, .165), dirt=.5, edge=.0016, hook=rusty(.42)); zinc_ = stuff("zinc", None, rough=.48, wear=.4, bare=(.46, .45, .42), dirt=.8, edge=.002, hook=zinced)
wax_ = stuff("wax", None, rough=.50, wear=.75, bare=(.21, .175, .10), dirt=.55, edge=.007, hook=waxed); cord_ = stuff("cordu", None, rough=.95, wear=.5, bare=(.26, .17, .09), dirt=.5, edge=.004, hook=cords); lining_ = stuff("lining", None, rough=.95, wear=.1, dirt=.6, hook=weave(.012, .0004, (.13, .035, .025)))
wool_ = stuff("wool", None, rough=.98, wear=.25, bare=(.42, .36, .27), dirt=.5, edge=.004, hook=knit(.0052)); felt_ = stuff("felt", None, rough=.97, wear=.5, bare=(.22, .19, .15), dirt=.5, edge=.004, dust=.35, hook=felted); duck_ = stuff("duck", None, rough=.92, wear=.7, bare=(.44, .38, .27), dirt=.7, edge=.004, hook=duck)
hide_ = stuff("hide", "brown_leather", .35, sat=.3, deep=1.1, rough=.52, wear=.75, bare=(.30, .175, .085), dirt=.7, edge=.004, relief=.0008, hook=salted); strap_ = stuff("strap", "brown_leather", .3, sat=.3, rough=.5, wear=.8, bare=(.30, .17, .08), dirt=.7, edge=.0018)
rub_ = stuff("rub", None, rough=.55, wear=.4, bare=(.13, .125, .115), dirt=.6, edge=.002, hook=rubbed); snow_ = stuff("snow", None, rough=.75, wear=0, dirt=.12, hook=snowy); wet_ = stuff("wet", None, rough=.1, wear=0, dirt=0, hook=wet); wetw_ = stuff("wetw", "wood_table_worn", 1.1, sat=.7, deep=1.1, rough=.14, rvar=.06, wear=0, dirt=0); gut_ = stuff("gut", None, rough=.5, wear=.3, bare=(.62, .52, .36), dirt=.7, edge=.001); lace_ = stuff("lace", None, rough=.9, wear=.2, dirt=.6, edge=.001)
IRON, BRASS, OLD, ASH = (.045, .042, .040), (.42, .29, .11), (.215, .135, .078), (.33, .215, .115)

# ======== (1) by the door ==================================================
def hook(M):
    """A smith's hook on its plate (its own axes: x out from the wall, y up)."""
    L = [put(K.box("p", 0, .0035, -.062, .058, -.011, .011, None, .0014, 2), iron_, IRON, 1, M)]
    for P, r in (([(.002, -.045, 0), (.018, -.060, 0), (.042, -.060, 0), (.060, -.040, 0), (.064, -.012, 0), (.066, .002, 0)], .0046), ([(.002, .022, 0), (.022, .026, 0), (.044, .040, 0), (.056, .062, 0), (.060, .080, 0)], .0044)):
        L.append(tu([M @ p for p in curve(P, 6)], r, iron_, IRON, 10)); L.append(la([(0, -.0085), (.0055, -.0065), (.0083, 0), (.0055, .0065), (0, .0085)], M @ Vector(P[-1]), iron_, IRON, 14))
    for y in (-.050, .046): L.append(la([(0, 0), (.0042, 0), (.0036, .0014), (.0016, .0022), (0, .0024)], (0, 0, 0), iron_, (.06, .052, .045), 10, M @ T((.0034, y, 0)) @ Matrix.Rotation(-PI / 2, 4, "Z")))
    return L
WL = -4.022 # (the crest of the left wall's logs up there)
def corner():
    z0, z1 = -3.245, -2.635; o = K.box("b", WL - .012, WL + .016, 1.735, 1.852, z0, z1, None, .004, 3); add(put(o, old_, OLD, 2))
    for z in (z0 + .035, z1 - .035):
        for y in (1.765, 1.823): add(la([(0, 0), (.0046, 0), (.0038, .0015), (0, .0022)], (WL + .0158, y, z), iron_, (.07, .055, .045), 10, Matrix.Rotation(-PI / 2, 4, "Z")))
    H = [-3.165, -2.955, -2.745]
    for z in H: add(hook(T((WL + .016, 1.80, z)) @ rot(rnd(-.03, .03))))
    coat(WL + .016, H[1]); scarf(WL + .016, H[0]); bag(WL + .016, H[2]); hat(WL + .016, H[2])
def coat(w, z0):
    """A waxed coat by its loop: heavy, creased where he bends, the collar of corduroy fallen open."""
    top = 1.752; X = lambda a, d, y: Vector((max(w - .010, w + d), y, z0 - a)); prof = [(0, .030, .022, .0), (.018, .056, .034, .0), (.06, .094, .046, .05), (.115, .134, .053, .12), (.19, .158, .058, .25), (.30, .158, .060, .45), (.45, .150, .061, .7), (.62, .156, .062, .9), (.77, .168, .064, 1.0), (.84, .172, .064, 1.0)]
    def at(t, th):
        y, a, b, f = spline(prof, t); c, s = math.cos(th), math.sin(th); k = 1 + f * (.17 * math.sin(4 * th + .9 + .9 * math.sin(t * 3.2)) + .10 * math.sin(7 * th + 2.4 * t + 1)); q = Vector((a * c * k + .010 * math.sin(t * 5 + 2), .058 + b * s * k + .010 * f, top - y + .007 * f * math.sin(3 * th + 1)))
        q.x += .012 * nz(q.x * 12, q.y * 12, q.z * 9); q.y += .022 * nz(q.x * 10, 7, q.z * 8) + .004 * nz(q.x * 40, 3, q.z * 26); return X(q.x, q.y, q.z)
    n, m = 110, 70; add(skin([[at(j / m, TAU * i / n) for i in range(n)] for j in range(m + 1)] + [[at(1, TAU * i / n).lerp(X(0, .058, top - .84), k) + Vector((0, dy, 0)) for i in range(n)] for k, dy in ((.04, -.0015), (.09, .02), (.10, .12))], wax_, (.080, .070, .036), ring=True))
    def out(a, b): p = at(b, a); q = (at(b, a + .02) - at(b, a - .02)).cross(at(b + .008, a) - at(b - .008, a)).normalized(); return p, q if q.x > 0 or abs(q.x) < .2 and (p.z - z0) * q.z > 0 else -q
    add(patch(out, 1.40, 1.56, .10, .985, .0030, .0028, wax_, (.074, .064, .033), 6, 60, .1)) # the placket
    for a0, a1 in ((.62, 1.20), (1.80, 2.42)): add(patch(out, a0, a1, .665, .895, .0034, .0024, wax_, (.082, .072, .037), 14, 18, .10, up=lambda u, v: .012 * math.sin(PI * u) * math.sin(PI * min(1, v * 1.1)))); add(patch(out, a0 - .03, a1 + .03, .640, .735, .0105, .0030, wax_, (.075, .066, .034), 14, 9, .16, up=lambda u, v: .012 * math.sin(PI * u) * v + .003 * v))
    add(patch(out, 1.85, 2.18, .335, .475, .0032, .0022, wax_, (.078, .068, .035), 10, 10, .08))
    for t in (.17, .30, .44, .58, .72, .86): p, q = out(1.475, t); add(la([(0, 0), (.0068, 0), (.0070, .0014), (.0052, .0028), (.0034, .0022), (0, .0026)], p + q * .0044, iron_, (.30, .20, .085), 16, Vector((0, 1, 0)).rotation_difference(q).to_matrix().to_4x4()))
    for a in (.91, 2.11): p, q = out(a, .712); add(la([(0, 0), (.0068, 0), (.0070, .0014), (.0052, .0028), (.0034, .0022), (0, .0026)], p + q * .0245, iron_, (.30, .20, .085), 16, Vector((0, 1, 0)).rotation_difference(q).to_matrix().to_4x4()))
    for s in (-1, 1):
        way = [(s * .118, .058, .118, .036), (s * .150, .066, .165, .053), (s * .162, .080, .26, .055), (s * .158, .090, .38, .051), (s * .146, .100, .49, .049), (s * .140, .106, .60, .047), (s * .146, .104, .69, .0455), (s * .148, .103, .725, .045)]
        if s > 0: way = [(a * .95, b + .006, y - .02 * y, r) for a, b, y, r in way]
        def arm(t, th, s=s, way=way):
            a, b, y, r = spline(way, t); e = math.exp(-((t - .57) / .17) ** 2); k = r * (1 + .13 * e * math.sin(t * 66 + 1.5 * math.cos(th - 1)) * (.45 + .55 * math.cos(th - 1.4)) + .13 * math.sin(3 * th + t * 5 + s) + .05 * math.sin(6 * th - t * 9)); q = Vector((a + k * math.cos(th), b + k * .74 * math.sin(th), top - y + .004 * math.sin(2 * th))); q.x += .007 * nz(q.x * 13, q.y * 13, q.z * 13 + s); return X(*q)
        n, m = 40, 60; mid = X(way[-1][0], way[-1][1], top - way[-1][2]); add(skin([[arm(j / m, TAU * i / n) for i in range(n)] for j in range(m + 1)] + [[arm(1, TAU * i / n).lerp(mid, k) + Vector((0, dy, 0)) for i in range(n)] for k, dy in ((.06, -.002), (.12, .004), (.14, .05))], wax_, (.080, .070, .036), ring=True, seam=lambda i, j, x, y, U, W: (abs(y - W[-4]) + .001, x, 0)))
    P = []
    for j in range(11): # the collar
        t = j / 10; row = []
        for i in range(45): th = PI * (-.14 + 1.28 * i / 44); f = math.sin(PI * i / 44); a, b, y = spline([(.040, .028, .004), (.050, .036, -.030), (.066, .050, -.022), (.094 + .012 * f, .054, .030), (.114 + .010 * f, .056, .066 - .020 * f)], t); row.append(X(a * math.cos(th) * 1.06, .050 + b * math.sin(th) + .004, top - y + .004 * math.sin(i * .7) * t))
        P.append(row)
    add(skin(P, cord_, (.135, .080, .040), thick=.0055)); add(tu(curve([X(-.020, .020, top - .008), X(-.012, .056, top + .004), X(0, .068, top + .008), X(.012, .056, top + .004), X(.020, .020, top - .008)], 5), .0028, strap_, (.09, .05, .025), 7))
def scarf(w, z0):
    """A long knitted scarf thrown over the hook, one end lower, its fringe tangled."""
    top = 1.752; X = lambda a, d, y: Vector((max(w - .004, w + d), y, z0 - a)); IND, CR = (.060, .078, .115), (.46, .40, .30)
    for e, (low, a1, d1, wide) in enumerate(((1.02, -.020, .030, .145), (.80, .028, .060, .160))):
        P = []; m = 74
        for j in range(m + 1):
            t = j / m; y = lerp(top + .010, low, t); row = []; s = clamp(t / .13); ww = lerp(.040, wide * (.78 + .1 * math.sin(t * 7 + e)), s ** .7); hang = lerp(.052, d1, s) + (.018 if e else -.004) * math.sin(PI * min(1, t * 2.2)) * 0
            for i in range(27): u = i / 26 - .5; f = (.010 + .007 * t) * math.sin(u * 13.5 + 1.2 + e * 2 + .9 * math.sin(t * 4)); row.append(X(a1 * s + u * ww + .008 * math.sin(t * 5 + e), hang + f * (.4 + .6 * s) + .006 * nz(u * 4, t * 6, e), y - .010 * abs(u) * (1 - s) * 4 + .006 * math.sin(u * 9 + e) * t))
            P.append(row)
        o = skin(P, wool_, IND, thick=.0062)
        # (bands towards the end: colour laid at the corners)
        a = o.data.attributes["t"].data; q = np.empty(len(a) * 3, np.float32); a.foreach_get("vector", q); q = q.reshape(-1, 3); ys = np.array([o.data.vertices[l.vertex_index].co.y for l in o.data.loops]); f = [(.035, .058), (.078, .110), (.130, .153), (.30, .312)]
        for y0, y1 in f: q[(ys > low + y0) & (ys < low + y1)] = CR
        a.foreach_set("vector", q.ravel()); add(o); last = P[-1]
        for i in range(0, 27, 2): p = last[i]; l = rnd(.045, .065); add(tu(curve([p + Vector((0, .003, 0)), p + Vector((rnd(-.003, .003), -l * .4, rnd(-.004, .004))), p + Vector((rnd(-.004, .006), -l, rnd(-.010, .010)))], 3), .0021, wool_, IND if i % 4 else CR, 5))
    P = [[X(math.sin(b) * 0 + (i / 8 - .5) * .050, .052 + .034 * math.cos(b), top + .002 + .018 * math.sin(b)) for i in range(9)] for b in [PI * k / 10 for k in range(11)]]; add(skin(P, wool_, IND, thick=.006))
def bag(w, z0):
    """A canvas satchel by its strap: flap with two leather tongues, gone soft and dark where a hand goes."""
    X = lambda a, d, y: Vector((max(w - .004, w + d), y, z0 - a)); cy = 1.255
    def body(t, th): # (t from the top edge to the bottom)
        c, s = math.cos(th), math.sin(th); e = .55; q = lambda v: math.copysign(abs(v) ** e, v); k = 1 - .10 * (1 - t) ** 2; h = .125 * k; b = .030 + .024 * math.sin(PI * clamp(.12 + .75 * t)) ; a_ = h * q(c); return X(a_ + .003 * nz(t * 5, th, 2), .052 + b * q(s) * (1 + .22 * nz(t * 3, th * 1.2, 4)), cy + .125 - .235 * t - .010 * (1 - (a_ / .125) ** 2) * (1 - t) + .008 * nz(th, t * 4, 7))
    n = 60; low = [X(0, .052, cy - .118)] * n; add(skin([[body(j / 26, TAU * i / n) for i in range(n)] for j in range(27)] + [[body(1, TAU * i / n).lerp(low[i], k) - Vector((0, d, 0)) for i in range(n)] for k, d in ((.10, .004), (.5, .006), (1, .005))], duck_, (.255, .215, .135), ring=True))
    def front(a, b): p = body(b, a); q = (body(b, a + .02) - body(b, a - .02)).cross(body(b + .02, a) - body(b - .02, a)).normalized(); return p, q if q.x > 0 else -q
    P = []
    for j in range(29): # the flap: from the back over the top and down the front
        t = j / 28; row = []
        for i in range(25):
            u = i / 24 - .5; c = .008 * max(0, (abs(u) * 2) ** 6) * (t > .8); 
            if t < .28: b = PI * t / .28; p = X(u * .238, .052 - .040 * math.cos(b), cy + .117 + .016 * math.sin(b) - .010 * (1 - 4 * u * u))
            else: v = (t - .28) / .72 * (.60 - c * 3); th = math.acos(clamp(math.copysign(abs(u * 2 * .96) ** (1 / .55), u), -1, 1)); q = front(th, v); p = q[0] + Vector((.006 + .004 * v + .004 * nz(u * 5, v * 5, 3), 0, 0)); p.z = z0 - u * .246
            row.append(p)
        P.append(row)
    add(skin(P, duck_, (.275, .232, .148), thick=.0030, seam=lambda i, j, x, y, U, W: (min(x, U[24] - x, W[-1] - y), y if min(x, U[24] - x) < W[-1] - y else x, 0)))
    for s in (-1, 1): # tongues and buckles
        a = s * .062; row = []; rim = P[17][12 + s * 6]; Q = [P[k][12 + s * 6] + Vector((.0045, 0, 0)) for k in (13, 16, 19, 22, 25, 28)]; Q.append(Q[-1] + Vector((.002, -.030, 0))); Q.append(Q[-1] + Vector((.001, -.020, 0))); L = curve(Q, 4)
        add(skin([[p + Vector((.0, 0, k * .0095)) for k in (-1, -.5, 0, .5, 1)] for p in L], strap_, (.150, .078, .036), thick=.0030)); b = L[-9]; M = T(b + Vector((.004, 0, 0))); add(tu([M @ Vector(p) for p in ((0, -.011, -.013), (0, .011, -.013), (0, .011, .013), (0, -.011, .013), (0, -.011, -.013))], .0017, iron_, (.32, .23, .10), 8)); add(tu([M @ Vector(p) for p in ((.001, .011, 0), (.003, 0, 0), (.001, -.012, 0))], .0014, iron_, (.32, .23, .10), 8))
    for s in (-1, 1): # the strap, both its halves
        L = curve([X(0, .054, 1.756), X(s * .012, .056, 1.750), X(s * .040, .054, 1.68), X(s * .078, .050, 1.55), X(s * .108, .049, 1.44), X(s * .121, .050, 1.36), X(s * .1265, .052, 1.27)], 6); add(skin([[p + Vector((k * .0170, abs(k) * -.001, s * k * .003)) for k in (-1, -.5, 0, .5, 1)] for p in L], duck_, (.215, .175, .105), thick=.0030)); add(bx(X(s * .1275, .052, 1.285), (.030, .050, .0035), strap_, (.14, .07, .032), 1, .001))
def hat(w, z0):
    """A brimmed felt hat, sat upon more than once, over the same hook."""
    M = T((w + .118, 1.862, z0 - .002)) @ Matrix.Rotation(-.30, 4, "Z") @ Matrix.Rotation(-PI / 2 * .93, 4, "Z") @ Matrix.Rotation(.5, 4, "Y"); n = 96
    cr = [(0, .108), (.030, .110), (.052, .110), (.066, .104), (.075, .088), (.080, .060), (.085, .030), (.089, .008), (.094, .000)]; br = [(.094, .0), (.104, -.0015), (.122, -.001), (.145, .002), (.166, .005), (.178, .009)]
    def pt(r, h, th, lift=0.0):
        c, s = math.cos(th), math.sin(th); ox, oz = r * .93, r * 1.10
        if h > .02 or r < .08: k = min(1, h / .1); h -= .034 * math.exp(-((r * c) / .021) ** 2) * k * max(0, 1 - (r / .085) ** 4); d = math.exp(-((s * r - .045) / .030) ** 2) * k ** 2; ox *= 1 - .24 * d; h -= .006 * d
        if r > .094: f = (r - .094) / .084; h += f ** 1.6 * (.040 * c * c - .024 * max(0, s) ** 2 - .008 * max(0, -s)) + .006 * f * math.sin(3 * th + 2)
        v = Vector((ox * c, h + lift, oz * s)); return M @ (v + N.noise_vector(v * 13) * .0034)
    H = (.070, .058, .048); add(skin([[pt(*spline(cr, i / 28), TAU * k / n) for k in range(n)] for i in range(29)] + [[pt(*spline(br, i / 16), TAU * k / n) for k in range(n)] for i in range(1, 17)], felt_, H, ring=True, flip=True))
    add(skin([[pt(a, b, TAU * k / n, c) for k in range(n)] for a, b, c in [(.1788, .0075, 0), (.1775, .0055, 0)] + [(*spline(br, 1 - i / 12), -.0030) for i in range(1, 13)] + [(.088, .02, -.002), (.082, .05, -.003), (.074, .082, -.003), (.04, .098, -.003), (.004, .098, -.003)]], felt_, H, ring=True, flip=True))
    add(skin([[pt(a, b, TAU * k / n) for k in range(n)] for a, b in ((.0893, .0015), (.0936, .003), (.0926, .014), (.0908, .026), (.0866, .0275))], strap_, (.045, .030, .020), ring=True, flip=True))
def pacboot(at, turn, lean, m, k_, snow):
    """A snow boot: rubber foot with its bead, leather shaft, felt standing out of it, the lace loose."""
    prof = [(.088, .285, -.050, .292, .055), (.086, .238, -.045, .24, .0520), (.083, .185, -.040, .188, .0475), (.084, .145, -.036, .14, .0445), (.097, .120, -.045, .085, .044), (.116, .105, -.049, .045, .0435), (.137, .095, -.025, .026, .043), (.163, .085, .055, .024, .0455), (.193, .076, .125, .024, .0505), (.224, .069, .185, .024, .0505), (.250, .058, .225, .025, .044), (.267, .042, .254, .027, .026)]
    M = T((at[0], FLOOR + .0075, at[1])) @ Matrix.Rotation(turn, 4, "Y") # (its toe towards the room, -z)
    def P(t, th, o=0.0):
        ay, az, by, bz, w = spline(prof, t); c, s = math.cos(th), math.sin(th); e = .82 + .1 * min(1, t * 2) if c > 0 or t < .3 else lerp(.92, .50, min(1, (t - .3) * 5)); sc = lambda q: math.copysign(abs(q) ** e, q); f = .5 + .5 * sc(c); y, z = by + (ay - by) * f, bz + (az - bz) * f; w *= 1 - .18 * max(0, c) ** 3 * (t > .4); x = w * math.copysign(abs(s) ** e, s) * (1 + .06 * m * (t > .55) * math.copysign(1, s))
        d = Vector((s, (ay - by) * c * 6, (az - bz) * c * 6)); d = d.normalized() if d.length else Vector((0, 0, 1)); q = Vector((x, y, z)) + d * o; q.z = max(q.z, .016 - abs(o)); sg = max(0, (z - .13) / .15); q.x += m * lean * sg ** 1.6; q.y -= .010 * sg ** 2 * k_
        q += d * (.0026 * math.sin(z * 90 + 2 * s + k_ * 3) * math.exp(-((z - .175) / .035) ** 2) + .0018 * nz(x * 36, y * 36, z * 36 + 9 * k_)); return M @ Vector((q.x, q.z, -q.y))
    n = 50; add(skin([[P(t, TAU * i / n, o) + Vector((0, y, 0)) for i in range(n)] for t, o, y in ((.10, -.0085, .0), (.0, -.0075, .0), (.0, -.004, .003), (.0, .0008, .001))] + [[P(j / 40 * .50, TAU * i / n) for i in range(n)] for j in range(1, 41)], hide_, (.150, .080, .038), ring=True, flip=True, seam=lambda i, j, x, y, U, W: (abs(y - W[3] - .012) + .001, x, 0)))
    add(skin([[P(t, TAU * i / n, o) + Vector((0, y, 0)) for i in range(n)] for t, o, y in ((.12, -.0145, .0), (.0, -.0140, .010), (.0, -.0115, .0165), (.0, -.0080, .0125), (.0, -.0072, .001))], felt_, (.36, .33, .27), ring=True, flip=True))
    rub = [(.32, .0005), (.318, .0045), (.326, .0070), (.336, .0066), (.343, .0045)] + [(.343 + .657 * j / 40, .0042) for j in range(1, 41)]; tip = M @ Vector((0, .036, -.272)); L = [[P(t, TAU * i / n, o) for i in range(n)] for t, o in rub]; add(skin(L + [[p.lerp(tip, k) for p in L[-1]] for k in (.45, 1)], rub_, (.042, .038, .033), ring=True, flip=True))
    half = [(-.058, .0), (-.055, .022), (-.042, .035), (-.015, .0400), (.03, .0385), (.075, .0385), (.12, .046), (.165, .0555), (.20, .0560), (.235, .048), (.260, .032), (.274, .013), (.277, .0)]
    def line(g): Q = [(w * (1.05 if m > 0 else .96), y) for y, w in [spline(half, i / 30) for i in range(31)]] + [(-w * (.96 if m > 0 else 1.05), y) for y, w in [spline(half, 1 - i / 30) for i in range(1, 30)]]; return [(x * (1 + (g - .003) / .044), .108 + (y - .108) * (1 + (g - .002) / .165)) for x, y in Q]
    add(skin([[M @ Vector((x, z, -y)) for x, y in line(g)] for g, z in ((-.02, .040), (-.004, .034), (.002, .031), (.0035, .028), (.0035, .021), (.0018, .0195), (.0035, .018), (.0035, .0035), (.0015, .0), (-.03, .0))], rub_, (.060, .052, .042), ring=True, soft=False))
    E = [] # eyelets, the lace: only half pulled up
    for j in range(5):
        t = .035 + .066 * j; row = []
        for s in (-1, 1): a = s * (.38 + .02 * j); p = P(t, a, .0012); q = (P(t, a, .01) - p).normalized(); row.append((p, q)); add(la([(.0022, 0), (.0042, 0), (.0040, .0012), (.0022, .0012)], p, iron_, (.34, .24, .10), 10, Vector((0, 1, 0)).rotation_difference(q).to_matrix().to_4x4()))
        E.append(row)
    for j in range(4):
        for s in (0, 1): a, b = E[j + 1][s], E[j][1 - s]; q = (a[1] + b[1]).normalized(); add(tu(curve([a[0], a[0] + a[1] * .003, a[0].lerp(b[0], .5) + q * (.0085 + .0024 * s), b[0] + b[1] * .003, b[0]], 3), .0019, lace_, (.40, .30, .15), 6))
    for s in (0, 1): p, q = E[0][s]; side = (E[0][s][0] - E[0][1 - s][0]).normalized(); add(tu(curve([p, p + q * .010 + side * .006, p + q * .018 + side * .018 - Vector((0, .03, 0)), p + q * .020 + side * .022 - Vector((0, .085, 0)), p + q * .030 + side * .020 - Vector((0, .125 + .03 * s, 0))], 4), .0018, lace_, (.40, .30, .15), 6))
    for t, th, r in snow: p = P(t, th, .004); add(blob(p, (r, r * .55, r * .9), snow_, (.66, .70, .76), .5, rnd(0, 90), 2))
def tray():
    """A galvanised tray, its rim rolled; two boots on it, the snow from them running together."""
    x0, x1, z0, z1 = 1.385, 1.965, -3.045, -2.615; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; base = K.rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .035, 5); P = []; n = 160
    def ring(w): # (even steps round the outline)
        L = K.inset(base, w); d = [0]; [d.append(d[-1] + math.dist(a, b)) for a, b in zip(L, L[1:] + L[:1])]; out = []
        for i in range(n): s = d[-1] * i / n; k = max(j for j in range(len(L)) if d[j] <= s + 1e-9); f = (s - d[k]) / (d[k + 1] - d[k]); a, b = L[k], L[(k + 1) % len(L)]; out.append((lerp(a[0], b[0], f), lerp(a[1], b[1], f)))
        return out
    dent = lambda x, z: .0022 * nz(x * 6, z * 6, 3)
    for w, y in ((.012, .0005), (.004, .004), (.0005, .026), (-.003, .0285), (-.005, .027), (-.0045, .0238), (-.001, .0245), (.0015, .026), (.0055, .0065), (.012, .0030), (.018, .0026)): P.append([Vector((x, FLOOR + y + (dent(x, z) if y > .02 else 0), z)) for x, z in ring(w)])
    add(skin(P, zinc_, (.30, .305, .30), ring=True)); inner = ring(.018)
    add(skin([[Vector((lerp(x, cx, k), FLOOR + .0026 + (.0016 * math.sin(lerp(x, cx, k) * TAU / .055) ** 2 if 0 < k < 1 else 0), lerp(z, cz, k))) for x, z in inner] for k in [i / 14 for i in range(15)]], zinc_, (.29, .295, .29), ring=True)); add(put(K.box("u", x0 + .012, x1 - .012, FLOOR - .0005, FLOOR + .0012, z0 + .012, z1 - .012, None, .0004, 1), zinc_, (.2, .2, .2)))
    pacboot((1.565, -2.722), .10, .010, 1, 0, [(.80, .5, .014), (.88, -.3, .017), (.93, .2, .011), (.70, 1.2, .010)]); pacboot((1.735, -2.708), -.16, .034, -1, 1, [(.86, .1, .015), (.78, -.8, .012), (.60, .2, .009)])
    for x, z, a, b, s in ((1.60, -2.985, .070, .030, 1), (1.76, -2.955, .085, .034, 2), (1.90, -2.80, .032, .080, 3), (1.45, -2.86, .035, .070, 4)): # what has melted
        P = [[Vector((clamp(x + a * k * (1 + .32 * nz(math.cos(t) * .9, math.sin(t) * .9, s)) * math.cos(t), x0 + .012, x1 - .012), FLOOR + .0044 + (.0010 if k < .93 else 0), clamp(z + b * k * (1 + .32 * nz(math.cos(t) * .9 + 4, math.sin(t) * .9, s)) * math.sin(t), z0 + .012, z1 - .012))) for t in [TAU * i / 40 for i in range(40)]] for k in (1, .96, .9, .5, .0)]; add(skin(P, wet_, (.060, .062, .060), ring=True, flip=True))
    for k in range(26): r = rnd(.004, .016); add(blob((rnd(x0 + .04, x1 - .04), FLOOR + .0040, rnd(z0 + .03, z0 + .11)), (r, r * .6, r * rnd(.7, 1.2)), snow_, (.62, .66, .72), .5, k, 1 if r < .009 else 2, foot=0))
    for x, z, a, b, s in ((1.52, -3.125, .060, .030, 7), (1.665, -3.21, .022, .016, 8), (1.30, -3.03, .018, .024, 9)): # what ran and dripped beside it
        add(skin([[Vector((x + a * k * (1 + .4 * nz(math.cos(t) * .9, math.sin(t) * .9, s)) * math.cos(t), FLOOR + (.0011 if k < .95 else .0002), z + b * k * (1 + .4 * nz(math.cos(t) + 4, math.sin(t) * .9, s)) * math.sin(t))) for t in [TAU * i / 32 for i in range(32)]] for k in (1, .94, .8, .0)], wetw_, (.072, .045, .027), ring=True, flip=True))
SILL = (.852, -2.734) # (the window's board: its top, its front edge)
def snowshoe(x, turn, m, foot):
    """Bent ash, laced with rawhide, its harness of worn leather; stands on its tail against the window's board."""
    ln = .92; tilt = math.atan2(foot + SILL[1] * 0, .8); M = T((x, FLOOR + .004, SILL[1] - foot)) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Rotation(math.atan2(foot - .012, SILL[0] - FLOOR), 4, "X")
    prof = [(0, .010), (.10, .014), (.19, .045), (.30, .088), (.44, .116), (.58, .125), (.70, .121), (.80, .102), (.87, .070), (.91, .034), (.925, .0)]
    wd = lambda y: max(0, next((lerp(a[1], b[1], (y - a[0]) / (b[0] - a[0])) for a, b in zip(prof, prof[1:]) if a[0] <= y <= b[0]), 0)); toe = lambda y: .055 * clamp((y - .72) / .2) ** 2
    H = [Vector((w, y, -toe(y))) for y, w in [spline([(q[0], q[1]) for q in prof], i / 34) for i in range(35)]]; L = H + [Vector((-p.x, p.y, p.z)) for p in H[::-1][1:]]; add(tu([M @ p for p in L], .0088, ash_, ASH, 10))
    for y, w in ((.655, .0), (.335, .0)): q = wd(y) - .002; add(put(K.box("c", -q, q, y - .011, y + .011, -.0055, .0055, None, .0025, 2), ash_, ASH, 0, M @ T((0, 0, -toe(y)))))
    def run(a, b, s, r=.0016): # (a cord from rim to rim, over and under)
        add(tu([M @ (Vector((lerp(a[0], b[0], k), lerp(a[1], b[1], k), -toe(lerp(a[1], b[1], k)) + s * .0022 * math.cos(k * PI * 9)))) for k in [i / 10 for i in range(11)]], r, gut_, shade((.42, .33, .20)), 5))
    def fan(y0, y1, step, slope, r=.0015):
        for d in (-1, 1):
            c = y0 - slope * .13
            while c < y1 + slope * .13:
                pts = [(u, c + d * slope * u) for u in [(-.13 + .26 * i / 80) for i in range(81)]]; ins = [p for p in pts if y0 <= p[1] <= y1 and abs(p[0]) <= wd(p[1]) - .001]
                if len(ins) > 5: run(ins[0], ins[-1], d, r)
                c += step
    fan(.345, .645, .031, 1.35, .0019); fan(.665, .905, .024, .9); fan(.115, .325, .026, 1.1)
    for y in np.arange(.37, .64, .034): q = wd(y); run((-q, y), (q, y), 1, .0018)
    for y in (.60, .632): q = wd(y); run((-q, y), (q, y), 1, .0032)
    for s in (-1, 1): # the harness
        add(skin([[M @ Vector((s * .036 + dx * .011, p.y, p.z)) for dx in (-1, 0, 1)] for p in curve([(0, .52, -.004), (0, .555, -.020), (0, .60, -.032), (0, .640, -.012), (0, .650, -.004)], 5)], strap_, (.115, .060, .030), thick=.003))
    add(skin([[M @ Vector((p.x, p.y + d * .013, p.z)) for d in (-1, 0, 1)] for p in curve([(-.058, .575, -.004), (-.046, .575, -.030), (0, .580, -.046), (.046, .575, -.030), (.058, .575, -.004)], 6)], strap_, (.125, .066, .032), thick=.003)); add(skin([[M @ Vector((p.x + d * .009, p.y, p.z)) for d in (-1, 0, 1)] for p in curve([(.058, .575, -.006), (.066, .50, -.014), (.050, .42, -.020 - .01 * m), (.028, .36, -.012), (.035, .30, -.010)], 6)], strap_, (.115, .060, .030), thick=.0028))
def shovel(x):
    """A grain scoop turned to snow: steel worn silver at its lip, an ash shaft, its grip of wood in an iron yoke."""
    foot = .30; ln = 1.24; a = math.atan2(foot - .020, SILL[0] - FLOOR); M = T((x, FLOOR + .001, SILL[1] - foot)) @ Matrix.Rotation(-.12, 4, "Y") @ Matrix.Rotation(a, 4, "X"); P = []
    for j in range(17):
        t = j / 16; y = .36 * t; row = []
        for i in range(25): u = i / 24 * 2 - 1; w = .150 * (1 - .10 * t - .55 * clamp((t - .86) / .14) ** 2); side = abs(u) ** 5; row.append(M @ Vector((u * w, y + .004 * nz(u * 4, 1, 1) * (t == 0) + .0, -.040 * side * (1 - .3 * (1 - t)) - .028 * clamp((t - .72) / .28) ** 2 + .002 * nz(u * 3, t * 4, 8))))
        P.append(row)
    add(skin(P, iron_, (.165, .165, .16), thick=.0022)); S = lambda y: Vector((0, y, -.018 - .010 * math.sin(clamp((y - .3) / .9) * PI))); add(tu([M @ S(.20 + (ln - .30) * k / 24) for k in range(25)], .0150, ash_, (.36, .245, .135), 16)); add(put(K.lathe("soc", [(.0152, 0), (.0172, .002), (.0176, .10), (.0166, .13), (.0152, .131)], None, 20, "y"), iron_, IRON, 1, M @ T(S(.315))))
    for y in (.345, .415): add(la([(0, 0), (.0045, 0), (.0035, .002), (0, .0026)], (0, 0, 0), iron_, (.2, .19, .17), 10, M @ T(S(y) + Vector((0, 0, -.0172))) @ Matrix.Rotation(-PI / 2, 4, "X")))
    top = S(ln - .10)
    for s in (-1, 1): add(tu([M @ (top + Vector(p)) for p in curve([(0, -.05, -.0155 * 0 + .0), (s * .016, -.01, 0), (s * .044, .030, 0), (s * .056, .062, 0), (s * .056, .098, 0)], 6)], .0062, iron_, IRON, 10))
    add(la([(0, -.066), (.0125, -.066), (.0145, -.060), (.0158, 0), (.0145, .060), (.0125, .066), (0, .066)], (0, 0, 0), ash_, (.33, .215, .115), 22, M @ T(top + Vector((0, .094, 0))) @ Matrix.Rotation(PI / 2, 4, "Z"), wood=0))
    for k in range(9): r = rnd(.008, .02); add(blob(M @ Vector((rnd(-.09, .09), .018 + .06 * rnd(0, 1) ** 2, -.012 * 0 - .004)), (r, r * .7, r * .5), snow_, (.62, .66, .72), .5, k + 40, 2))
    add(skin([[Vector((x + .11 * k * (1 + .5 * nz(math.cos(t) * 1.4, math.sin(t) * 1.4, 21)) * math.cos(t), FLOOR + (.0011 if k < .95 else .0002), SILL[1] - foot - .01 + .05 * k * (1 + .6 * nz(math.cos(t) + 4, math.sin(t) * 1.4, 20)) * math.sin(t))) for t in [TAU * i / 40 for i in range(40)]] for k in (1, .94, .8, .0)], wetw_, (.072, .045, .027), ring=True, flip=True))
def glove(M, s, curl):
    """A knitted glove laid down flat and wet, its fingers half bent."""
    G_ = (.30, .275, .225); f = lambda P, rs, fl: skin([[M @ (Vector(p) + (Vector((-d.y, d.x, 0)).normalized() * math.cos(TAU * i / 14) * r + Vector((0, 0, 1)) * (math.sin(TAU * i / 14) * r * fl))) for i in range(14)] for p, d, r in zip(P, [(Vector(b) - Vector(a)) for a, b in zip(P, P[1:] + [P[-1]])][:-1] + [Vector(P[-1]) - Vector(P[-2])], rs)], wool_, G_, ring=True)
    P = [(0, y, .013 + .002 * math.sin(y * 30)) for y in np.linspace(-.085, .105, 20)]; rs = [spline([(.040, .55), (.037, .5), (.038, .42), (.047, .40), (.050, .38), (.047, .36), (.040, .32)], k / 19) for k in range(20)]
    add(skin([[M @ Vector((r * math.cos(TAU * i / 40) * (1 + .03 * math.sin(i * 1.57)), p[1], max(.0006, p[2] * (.9) + r * fl * .62 * math.sin(TAU * i / 40)))) for i in range(40)] for p, (r, fl) in zip(P, rs)], wool_, G_, ring=True))
    for k, (x, l, a) in enumerate(((-.034, .060, -.10), (-.012, .074, -.03), (.011, .070, .04), (.033, .055, .13))):
        a = a * s + curl * .06 * k; Q = curve([(x, .085, .012), (x + a * .3 * l, .105, .013), (x + a * l * .8, .105 + l * .55, .016 + curl * .010 * (k % 2)), (x + a * l * 1.3, .105 + l, .0105)], 4); m = len(Q); o = f([tuple(q) for q in Q], [.0118 * (1 if q < m - 3 else (1, .86, .55, .05)[q - m + 4]) for q in range(m)], .82); add(o)
    Q = curve([(s * .030, -.022, .012), (s * .052, .006, .013), (s * .066, .034, .016), (s * .068, .060, .0115)], 4); m = len(Q); add(f([tuple(q) for q in Q], [.0135 * (1 if q < m - 3 else (1, .86, .55, .05)[q - m + 4]) for q in range(m)], .82))
def gloves():
    up = Matrix.Rotation(-PI / 2, 4, "X"); y = SILL[0] + .0005; glove(T((2.18, y, -2.655)) @ Matrix.Rotation(1.15, 4, "Y") @ up, 1, 1); glove(T((2.365, y, -2.650)) @ Matrix.Rotation(1.9, 4, "Y") @ up, -1, .4)
def door(): corner(); tray(); snowshoe(2.42, .10, 1, .235); snowshoe(2.63, -.14, -1, .30); shovel(2.98); gloves()

# ======== (2) by the hearth ================================================
def ringed(g, c, r, h):
    """A sawn end: rings about its heart (st), checks that run out from it, the saw's strokes, grey from standing."""
    x, y, _ = g.sep(g.st); d = g.math("POWER", g.math("ADD", g.math("POWER", x, 2), g.math("POWER", y, 2)), .5); q = g.math("ADD", d, g.math("MULTIPLY", g.mid, .010)); s = g.math("ADD", .5, g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", q, TAU / .0042)), .5)); c = mul(g, c, g.math("ADD", .62, g.math("MULTIPLY", s, .5)))
    a = g.math("ADD", g.math("ARCTAN2", y, x), g.math("MULTIPLY", g.mid, .3)); k = g.math("MULTIPLY", g.ramp(g.math("SINE", g.math("MULTIPLY", a, 9)), .985, .999), g.ramp(d, .008, .03)); c = g.mix(k, c, (.05, .032, .02, 1)); return c, r, g.math("SUBTRACT", g.math("ADD", h, g.math("MULTIPLY", s, .0003)), g.math("MULTIPLY", k, .002))
def printed(g, c, r, h):
    """Newsprint: columns of lines nobody can read, a heading of bars, a grey picture; yellow at the edges."""
    x, y, _ = g.sep(g.st); col = g.math("FRACT", g.math("DIVIDE", x, .038)); ln = g.math("FRACT", g.math("DIVIDE", y, .0036)); n = lambda sx, sy, z: g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", x, sx), 1: g.math("FLOOR", g.math("DIVIDE", y, sy)), 2: z}), "Scale": 1.0, "Detail": 1.0}).outputs[0]
    ink = g.math("MULTIPLY", g.math("MULTIPLY", g.math("LESS_THAN", ln, .5), g.math("GREATER_THAN", n(420, .0036, 1), .44)), g.math("MULTIPLY", g.math("GREATER_THAN", col, .07), g.math("LESS_THAN", col, .95))); top = g.math("GREATER_THAN", y, .055); big = g.math("MULTIPLY", g.math("MULTIPLY", g.math("LESS_THAN", y, .083), g.math("GREATER_THAN", y, .064)), g.math("GREATER_THAN", n(120, .1, 4), .43))
    pic = g.math("MULTIPLY", g.math("MULTIPLY", g.math("GREATER_THAN", x, .0), g.math("LESS_THAN", x, .074)), g.math("MULTIPLY", g.math("GREATER_THAN", y, -.045), g.math("LESS_THAN", y, .040))); i = g.math("ADD", g.math("MULTIPLY", g.math("MULTIPLY", ink, .55), g.math("SUBTRACT", 1.0, g.math("MAXIMUM", top, pic))), g.math("ADD", g.math("MULTIPLY", big, .8), g.math("MULTIPLY", pic, g.math("ADD", .25, g.math("MULTIPLY", g.mid, .7)))), clamp=True)
    return g.mix(g.math("MULTIPLY", i, .95), c, (.045, .042, .038, 1)), r, h
def sooty(g, c, r, h): # (cast iron that lives by the fire: brown bloom, soot below, polished by its lid)
    y = g.sep(g.pos)[2]; c, r, h = rusty(.34, (.075, .036, .018))(g, c, r, h); s = g.ramp(g.math("ADD", y, g.math("MULTIPLY", g.mid, .06)), .44, .33); return g.mix(s, c, (.012, .011, .010, 1)), g.math("ADD", r, g.math("MULTIPLY", s, .35)), g.math("ADD", h, g.math("MULTIPLY", g.fine, .0004))
rawo_ = stuff("rawo", "fine_grained_wood", .5, sat=.6, deep=1.6, rough=.8, wear=.3, bare=(.6, .45, .28), dirt=.7, edge=.003, relief=.0022); end_ = stuff("end", None, rough=.85, wear=.3, bare=(.5, .38, .24), dirt=.4, edge=.003, hook=ringed); bark_ = stuff("bark", "bark_brown_02", .55, sat=.45, deep=1.1, rough=.95, wear=.5, bare=(.26, .17, .10), dirt=.8, relief=.005, edge=.006)
news_ = stuff("news", None, rough=.95, wear=.2, bare=(.42, .36, .26), dirt=.4, edge=.004, hook=printed); cast_ = stuff("cast", None, rough=.62, rvar=.25, wear=.55, bare=(.13, .12, .11), dirt=.5, edge=.004, hook=sooty); paint_ = stuff("paint", None, rough=.45, wear=.95, bare=(.26, .24, .21), dirt=.7, edge=.002, hook=rusty(.36))
PALE = (.44, .29, .155)
def split(M, l, r, a, seed, tint=PALE):
    """A log split with the axe: bark on its round side, torn fibres on the flat ones; along its own x."""
    n = 14; off = lambda x, k: Vector((0, .006 * nz(x * 5, k * 1.7, seed) + .010 * nz(x * 1.6, 3, seed), .006 * nz(x * 5, k * 1.7 + 9, seed) + .010 * nz(x * 1.6, 5, seed))); X = [-l / 2 + l * i / n for i in range(n + 1)]; arc = [-a / 2 + a * k / 9 for k in range(10)]
    A = lambda x, t: Vector((x, r * (1 + .07 * nz(t * 3, x * 4, seed)) * math.cos(t), r * (1 + .07 * nz(t * 3, x * 4, seed)) * math.sin(t))) + off(x, 0); E = lambda x: Vector((x, r * .10 + .006 * nz(x * 9, 1, seed), .006 * nz(x * 7, 2, seed))) + off(x, 0)
    face = lambda x: [A(x, arc[-1]).lerp(E(x), k / 5) + (Vector((0, .004 * nz(x * 14, k, seed), .004 * nz(x * 14, k, seed + 4))) if 0 < k < 5 else Vector()) for k in range(6)] + [E(x).lerp(A(x, arc[0]), k / 5) + (Vector((0, .004 * nz(x * 14, k + 7, seed), .004 * nz(x * 14, k, seed + 8))) if 0 < k < 5 else Vector()) for k in range(1, 6)]
    B = lambda x, k: A(x, arc[k]) * 1 + Vector((0, math.cos(arc[k]), math.sin(arc[k]))) * ((.0045 + .0055 * nz(arc[k] * 14, x * 16, seed)) if 0 < k < 9 else 0)
    e = skin([[M @ B(x, k) for k in range(10)] for x in X], bark_, shade((.15, .105, .072)), flip=True); f = skin([[M @ p for p in face(x)] for x in X], rawo_, shade(tint), flip=True); 
    for p in (e, f): b = p.data.attributes["g"].data; q = np.empty(len(b) * 3, np.float32); b.foreach_get("vector", q); q = q.reshape(-1, 3)[:, [1, 0, 2]]; b.foreach_set("vector", q.ravel().copy()); add(p)
    for x, s in ((X[0], 1), (X[-1], -1)): R_ = [A(x, t) for t in arc] + face(x)[1:-1]; o = K.mesh("e", [M @ p for p in R_], [tuple(range(len(R_)))[::s]]); o = put(o, end_, shade((.40, .265, .145), .08)); at = o.data.attributes["st"].data; [setattr(at[l.index], "vector", (R_[l.vertex_index].y, R_[l.vertex_index].z, 0)) for l in o.data.loops]; add(o)
def sock(x, lean, way, tint, bands, k, toe=False):
    """A thick ragg sock pegged to the line, heavy at the heel where it is still wet."""
    top = 1.412 - .024 * math.cos(x / .66 * PI / 2); w = [(0, .0, .047, .010), (0, -.05, .046, .011), (0, -.12, .042, .014), (.002, -.19, .040, .017), (.008, -.235, .046, .021), (.030, -.268, .050, .023), (.070, -.290, .043, .020), (.118, -.312, .041, .018), (.160, -.334, .036, .015), (.186, -.347, .020, .010), (.194, -.351, .002, .002)]
    if toe: w = [(q[0] * .35, q[1] * 1.12, q[2], q[3]) for q in w]
    M = T((x, top - .002, -8.2385)) @ Matrix.Rotation(lean, 4, "Z") @ Matrix.Rotation(.10 * way, 4, "Y"); P = []; m = 44; n = 36
    for j in range(m + 1):
        a, b, r, d = spline(w, j / m); a2, b2, *_ = spline(w, min(1, j / m + .02)); a1, b1, *_ = spline(w, max(0, j / m - .02)); t = Vector((a2 - a1, b2 - b1, 0)).normalized(); s = Vector((-t.y, t.x, 0)); P.append([M @ Vector(((a + s.x * r * math.cos(q)) * way, b + s.y * r * math.cos(q), d * math.sin(q) * (1 + .3 * nz(j * .12, q, k)) + .010 * nz(j * .07, k, 2) * j / m)) for q in [TAU * i / n for i in range(n)]])
    L = [[p + (P[0][i] - p) * 0 + Vector((0, -.012, 0)) for i, p in enumerate(P[0])]]; mid = sum(P[0], Vector()) / n; add(skin([[p.lerp(mid, .2) + Vector((0, dy, 0)) for p in P[0]] for dy in (-.05, -.004)] + [[p.lerp(mid, .08) + Vector((0, .002, 0)) for p in P[0]]] + P, wool_, tint, ring=True, flip=way < 0))
    o = things[-1]; at = o.data.attributes["t"].data; q = np.empty(len(at) * 3, np.float32); at.foreach_get("vector", q); q = q.reshape(-1, 3); y = np.array([(o.data.vertices[l.vertex_index].co - M.translation).length for l in o.data.loops])
    for y0, y1, c in bands: q[(y > y0) & (y < y1)] = c
    at.foreach_set("vector", q.ravel())
    for dx in ((-.018, .020) if not toe else (.002,)): # (pegs)
        c = M @ Vector((dx * way, .010, 0)); [add(bx((c.x, c.y - .004, c.z + s * .0062), (.0095, .070, .0052), ash_, (.40, .29, .17), 1, .0012, (s * .06, 0, rnd(-.08, .08)))) for s in (-1, 1)]; add(tu([c + Vector((-.0062, .004, 0)), c + Vector((.0062, .004, 0))], .0032, iron_, (.16, .15, .14), 8))
def hearthside():
    for s in (-1, 1): add(la([(0, -.012), (.0022, -.012), (.0022, .016), (.0052, .016), (.0052, .019), (0, .020)], (s * .672, 1.452, -8.252), iron_, IRON, 10, Matrix.Rotation(PI / 2 - .2, 4, "X")))
    add(tu([(x, 1.452 - .040 * math.cos(x / .66 * PI / 2) * 1.0, -8.2385) for x in np.linspace(-.67, .67, 41)], .0021, lace_, (.36, .30, .20), 6))
    for s in (-1, 1): add(torus((s * .672, 1.450, -8.240), .0045, .0021, lace_, (.36, .30, .20), 12, 6, M=Matrix.Rotation(PI / 2, 4, "X"))); add(tu(curve([(s * .672, 1.446, -8.239), (s * .678, 1.425, -8.236), (s * .674, 1.400, -8.238)], 4), .0019, lace_, (.36, .30, .20), 5))
    RAG, OAT = (.19, .175, .155), (.50, .43, .32); CRM, RED = (.66, .58, .44), (.185, .045, .030)
    sock(-.43, .03, 1, RAG, [(.058, .076, RED), (.076, .092, CRM), (.092, .102, RED), (.335, .50, CRM)], 1); sock(-.255, -.04, 1, RAG, [(.058, .076, RED), (.076, .092, CRM), (.092, .102, RED), (.335, .50, CRM)], 2); sock(.10, .05, -1, OAT, [(.060, .105, (.10, .070, .045)), (.345, .5, (.10, .070, .045))], 3); sock(.335, -.03, -1, OAT, [(.060, .105, (.10, .070, .045)), (.345, .5, (.10, .070, .045))], 4, True)
    # the kettle, on the slab by the fire
    O = T((-.545, .3035, -8.235)) @ Matrix.Rotation(-.75, 4, "Y"); add(la([(0, .010), (.060, .010), (.084, .016), (.100, .036), (.106, .062), (.104, .088), (.094, .110), (.076, .126), (.058, .133), (.054, .137), (.056, .141), (.052, .143)], (0, 0, 0), cast_, IRON, 48, O)); add(la([(.0555, .1385), (.0575, .1420), (.050, .1475), (.030, .1545), (.011, .1575), (.0075, .163), (.0105, .1690), (.0110, .1745), (.0075, .1785), (0, .1795)], (0, 0, 0), cast_, IRON, 36, O))
    for k in range(3): a = k * TAU / 3 + .3; add(la([(0, 0), (.0075, 0), (.0095, .008), (.011, .022), (0, .024)], (0, 0, 0), cast_, IRON, 12, O @ T((.070 * math.cos(a), 0, .070 * math.sin(a)))))
    Q = curve([(.086, .058, 0), (.112, .070, 0), (.132, .094, 0), (.143, .122, 0), (.158, .136, 0)], 6); n = len(Q); add(skin([[O @ (Vector(p) + (Vector((-.55, .83, 0)) * math.cos(q) + Vector((0, 0, 1)) * math.sin(q)) * lerp(.0215, .0110, i / (n - 1))) for q in [TAU * k / 18 for k in range(18)]] for i, p in enumerate(Q)] + [[O @ (Vector(Q[-1]) + Vector((-.006, -.004, 0)) + (Vector((-.55, .83, 0)) * math.cos(q) + Vector((0, 0, 1)) * math.sin(q)) * .0080) for q in [TAU * k / 18 for k in range(18)]]], cast_, IRON, ring=True))
    for s in (-1, 1): add(torus((0, 0, 0), .0085, .0036, cast_, IRON, 18, 8, M=O @ T((s * .092 * .0, .128, s * .078)) @ Matrix.Rotation(PI / 2, 4, "Z")))
    H = [(0, .128 + .115 * math.sin(a) , .082 * math.cos(a) * (1 + .12 * math.sin(a))) for a in [PI * k / 26 for k in range(27)]]; add(tu([O @ (Matrix.Rotation(.55, 4, "Z") @ (Vector(p) - Vector((0, .128, 0))) + Vector((0, .128, 0))) for p in H], .0037, iron_, IRON, 10))
    # old papers for lighting, one page balled up; matches in their tin
    def paper(c, turn, w, d, y, tint, seed):
        P = []; m = T((c[0], y, c[1])) @ Matrix.Rotation(turn, 4, "Y"); f = lambda u, v: .0014 + .0030 * max(0, nz(u * 9, v * 9, seed)) + (.010 * clamp((abs(v) * 2 - .8) / .2) ** 2 * clamp((u + .2) * 2) if seed == 3 else 0)
        nu, nv = 18, 14; O_ = [[(u, v) for u in np.linspace(-w / 2, w / 2, nu + 1)] for v in np.linspace(-d / 2, d / 2, nv + 1)]; o = skin([[m @ Vector((u, f(u / w, v / d) + .0045, v)) for u, v in r] for r in O_], news_, tint, thick=.0052, flip=True); at = o.data.attributes["st"].data; I = m.inverted(); [setattr(at[l.index], "vector", ((I @ o.data.vertices[l.vertex_index].co).x, -(I @ o.data.vertices[l.vertex_index].co).z, 0)) for l in o.data.loops]; add(o)
    for k, (dx, dz, t) in enumerate(((.004, .003, .22), (-.006, .001, .30), (.003, -.004, .17), (0, 0, .26))): paper((.660 + dx, -8.150 + dz), t, .285, .185, .3030 + .0062 * k, shade((.56, .51, .40), .05), k)
    crumple(.052, 1, news_, (.55, .50, .40), T((.405, .345, -8.105)), lambda v, n: (v.x * 1.6 + .03, v.y + v.z * 1.4, 0), .040)
    M = T((.700, .3345, -8.135)) @ Matrix.Rotation(-.5, 4, "Y"); w, d, h = .074, .046, .017 # (the tin)
    add(put(K.box("t", -w / 2, w / 2, 0, .0012, -d / 2, d / 2, None, .0005, 1), paint_, (.13, .035, .022), 0, M)); [add(put(K.box("t", *q, None, .0005, 1), paint_, (.13, .035, .022), 0, M)) for q in ((-w / 2, w / 2, 0, h, -d / 2, -d / 2 + .0012), (-w / 2, w / 2, 0, h, d / 2 - .0012, d / 2), (-w / 2, -w / 2 + .0012, 0, h, -d / 2, d / 2), (w / 2 - .0012, w / 2, 0, h, -d / 2, d / 2))]
    add(put(K.box("lid", -w / 2 - .001, w / 2 + .001, 0, .0060, -.001, d + .001, None, .0016, 3), paint_, (.15, .040, .025), 0, M @ T((0, h, -d / 2)) @ Matrix.Rotation(-1.25, 4, "X")))
    def match(p, a, l=.050): add(bx(p, (l, .0021, .0021), ash_, (.50, .36, .20), 0, .0002, (0, a, 0), 1)); add(blob(Vector(p) + Matrix.Rotation(a, 3, "Y") @ Vector((l / 2, 0, 0)), (.0030, .0021, .0021), paint_, (.20, .03, .02), .2, 1, 1))
    for k in range(13): c = M @ Vector((rnd(-.006, .006), .004 + .0024 * (k // 5), -.015 + .0068 * (k % 5) + rnd(-.001, .001))); match(c, -.5 + rnd(-.09, .09))
    match((.600, .3305, -8.205), .9); match((.765, .3305, -8.190), 2.6)
    # a canvas sling with what he carried in
    M = T((1.930, FLOOR, -8.110)) @ Matrix.Rotation(.22, 4, "Y"); prof = [(-.245, .150), (-.215, .165), (-.190, .120), (-.165, .050), (-.120, .012), (-.05, .0035), (.05, .0035), (.120, .012), (.170, .055), (.200, .125), (.235, .150), (.275, .118), (.300, .060)]
    P = [[M @ Vector((x * (1 - .03 * abs(q[0]) / .3) + .004 * nz(q[0] * 9, x * 7, 3), q[1] + .010 * nz(q[0] * 7, x * 6, 5) * (q[1] > .02), q[0] + .012 * nz(x * 5, q[1] * 9, 6) * (q[1] > .02))) for x in np.linspace(-.155, .155, 17)] for q in [spline(prof, k / 44) for k in range(45)]]; add(skin(P, duck_, (.205, .160, .095), thick=.0035, seam=lambda i, j, x, y, U, W: (min(x, U[16] - x), y, 0)))
    for z, y, t in ((-.252, .160, .05), (.302, .046, -.12)): add(la([(0, -.185), (.0125, -.185), (.0145, -.178), (.0140, 0), (.0145, .178), (.0125, .185), (0, .185)], (0, 0, 0), ash_, (.30, .19, .10), 16, M @ T((0, y, z)) @ Matrix.Rotation(PI / 2 + t * .3, 4, "Z") ))
    for k, (y, z, r, a, t) in enumerate(((.012, -.075, .098, 1.5, 1.55), (.012, .070, .100, 1.45, 1.45), (.092, -.085, .092, 1.3, -.4), (.096, .075, .095, 1.35, 3.3), (.150, -.005, .090, 1.5, 4.6), (.185, .070, .070, 1.7, 1.2))):
        split(M @ T((rnd(-.02, .02), y, z)) @ Matrix.Rotation(rnd(-.07, .07), 4, "Y") @ Matrix.Rotation(t, 4, "X"), rnd(.37, .41), r, a, k * 3.1 + 2)

# ======== (3) the desk and the wall by it ==================================
def papers():
    """His sheets, six to a picture: a hand that writes lines and crosses them out, never a word; chord boxes, tablature, a card of mountains."""
    from PIL import Image, ImageDraw, ImageFilter
    f = K.OUT + "/lived-papers.png"; W, H = 840, 1090; S = 2; q = random.Random(5); A = Image.new("RGB", (W * 3, H * 2))
    def word(d, x, y, w, k, ink, hi):
        P = []; n = max(6, int(w / 5)); a = q.uniform(0, 6); tall = [q.random() < .20 for _ in range(n // 3 + 2)]; deep = [q.random() < .13 for _ in range(n // 3 + 2)]
        for i in range(n * 3): t = i / (n * 3 - 1); p = t * n * 2.1 + a; c = int(p / TAU) % len(tall); up = 2.3 if tall[c] else 1; P.append((x + w * t + hi * .28 * math.sin(p + 1.3), y - hi * (.5 + .5 * math.sin(p)) * up * (1 - .15 * t) + (hi * 1.3 if deep[c] and math.sin(p) < -.6 else 0) + hi * .1 * math.sin(t * 5 + a)))
        d.line([(u * S, v * S) for u, v in P], fill=ink, width=k, joint="curve")
    def page(kind, back, ink, seed):
        q.seed(seed); im = Image.new("RGB", (W * S, H * S), back); d = ImageDraw.Draw(im); l = 34
        if kind in ("lined", "torn"):
            for y in range(120, H, l): d.line([(0, y * S), (W * S, y * S)], fill=tuple(int(b * .86 + c * .14) for b, c in zip(back, (90, 120, 170))), width=2)
            d.line([(92 * S, 0), (92 * S, H * S)], fill=(205, 150, 140), width=2)
        if kind == "tab":
            for b in range(7):
                y0 = 90 + b * 140; [d.line([(60 * S, (y0 + k * 13) * S), ((W - 60) * S, (y0 + k * 13) * S)], fill=(120, 116, 108), width=2) for k in range(6)]; [d.line([(x * S, y0 * S), (x * S, (y0 + 65) * S)], fill=(120, 116, 108), width=2) for x in (60, 300, 540, W - 60)]
                for x in range(85, W - 80, 30):
                    if q.random() < .7 and b < 5: k = q.randrange(6); d.ellipse([((x - 5) * S), (y0 + k * 13 - 6) * S, (x + 5) * S, (y0 + k * 13 + 6) * S], fill=back, outline=ink, width=3)
                if b < 5: word(d, 80 + q.uniform(0, 100), y0 + 104, q.uniform(200, 420), 7, ink, 10)
        elif kind != "card":
            y = 150 if kind != "loose" else 110; word(d, 130, y - 46, q.uniform(180, 330), 11, ink, 18); d.line([(130 * S, (y - 34) * S), ((130 + q.uniform(180, 300)) * S, (y - 38) * S)], fill=ink, width=5); y += l
            while y < H - 90:
                if q.random() < .17: y += l; continue
                x = 112 + q.uniform(-6, 12); end = q.uniform(.58, .95) * W; y1 = y
                while x < end: w = q.choice((26, 38, 52, 68, 90)) * q.uniform(.8, 1.2); word(d, x, y - 4 + (x - 110) * -.008, min(w, W - 40 - x), 7, ink, 11.5); x += w + 17
                if q.random() < .2: a, b = 118, end - q.uniform(0, 200); [d.line([(u * S, (y - 9 + 5 * math.sin(u * .21 + k)) * S) for u in range(int(a), int(max(a + 40, b)), 7)], fill=ink, width=7) for k in range(2)]
                elif q.random() < .12: word(d, 300, y - 24, 90, 3, ink, 7)
                y += l
            if kind == "torn": # (chord boxes down the side)
                for k in range(5):
                    x0, y0 = W - 150, 170 + k * 150; [d.line([((x0 + i * 16) * S, y0 * S), ((x0 + i * 16) * S, (y0 + 84) * S)], fill=ink, width=3) for i in range(6)]; [d.line([(x0 * S, (y0 + i * 21) * S), ((x0 + 80) * S, (y0 + i * 21) * S)], fill=ink, width=3 if i else 8) for i in range(5)]
                    for _ in range(3): i, j = q.randrange(6), q.randrange(4); d.ellipse([(x0 + i * 16 - 6) * S, (y0 + j * 21 + 5) * S, (x0 + i * 16 + 6) * S, (y0 + j * 21 + 17) * S], fill=ink)
        if kind == "card": # (it lies on its side: 150 mm by 105 over the cell's upper part)
            h = int(W * .7); a = np.zeros((h * S, W * S, 3), np.float32); Y = np.linspace(0, 1, h * S)[:, None]; X = np.linspace(0, 1, W * S)[None]
            a[:] = np.array((.42, .55, .70)) * (1 - Y[..., None]) + np.array((.93, .72, .52)) * Y[..., None]; r = np.random.RandomState(3)
            def ridge(base, amp, k): x = X[0]; z = sum(amp / 1.75 ** o * np.abs(((x * k * 2 ** o + r.rand() * 9) % 2) - 1) * (1 if o < 3 else .7) for o in range(7)); return (base - z)[None]
            for base, amp, k, rock, snow in ((.70, .27, 1.6, (.40, .45, .55), .16), (.76, .20, 2.4, (.24, .30, .38), .07)):
                e = ridge(base, amp, k); m = Y > e; g_ = np.random.RandomState(int(k * 10)).rand(h // 6, W // 6); g_ = np.asarray(Image.fromarray((g_ * 255).astype(np.uint8)).resize((W * S, h * S), Image.BICUBIC), np.float32) / 255; sn = m & (Y < e + snow * (.4 + g_)); a[m] = np.array(rock); a[m] *= (.8 + .4 * g_[m])[:, None]; a[sn] = np.array((.90, .90, .93)) * (.75 + .3 * g_[sn])[:, None]
            e = ridge(.80, .05, 30) ; m = Y > e; a[m] = np.array((.09, .15, .11)); w_ = np.broadcast_to(Y > .83, a.shape[:2]); n_ = w_.sum(0)[0]; a[-n_:] = a[-2 * n_:-n_][::-1] * np.array((.62, .70, .78)); im.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (0, 0)); d.rectangle([0, 0, W * S - 1, h * S - 1], outline=(236, 228, 206), width=26 * S)
        im = im.resize((W, H), Image.LANCZOS); b = np.asarray(im, np.float32) / 255; r = np.random.RandomState(seed); n = np.asarray(Image.fromarray((r.rand(16, 12) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255; ex = np.minimum(np.minimum(np.arange(W), W - 1 - np.arange(W))[None], np.minimum(np.arange(H), H - 1 - np.arange(H))[:, None]) / 60; b = b * (.90 + .12 * n[..., None]) * (1 - .22 * np.clip(1 - ex, 0, 1) ** 2 * n)[..., None] ** np.array((.5, 1, 1.7)) if kind != "card" else b
        if seed in (12, 15): Yy, Xx = np.mgrid[0:H, 0:W]; cx, cy = (560, 760) if seed == 12 else (250, 640); d_ = np.hypot(Xx - cx, Yy - cy); k = np.exp(-((d_ - 150) / 6) ** 2) * (.35 + .9 * n) + .16 * (d_ < 150) * n; b *= 1 - np.clip(k, 0, 1)[..., None] * np.array((.35, .55, .75))
        return Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8))
    for i, (k, back, ink, sd) in enumerate((("lined", (236, 228, 200), (52, 50, 56), 11), ("loose", (228, 214, 180), (36, 48, 96), 12), ("torn", (238, 233, 214), (40, 40, 44), 13), ("tab", (234, 226, 204), (58, 50, 46), 14), ("lined", (240, 226, 160), (44, 52, 92), 15), ("card", (225, 214, 190), (60, 60, 60), 16))): A.paste(page(k, back, ink, sd), (i % 3 * W, i // 3 * H))
    A.save(f); im = D.images.load(f); return im
PAPERS = papers()
def inked(g, c, r, h):
    x, y, z = g.sep(g.st); q = g.n("TexImage", {"Vector": g.n("CombineXYZ", {0: x, 1: y})}); q.image = PAPERS; on = g.math("LESS_THAN", x, 1.5); return g.mix(on, c, g.mix(1.0, q.outputs[0], c, "MULTIPLY")), r, h
def corky(g, c, r, h):
    v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 260.0}); a = g.sep(v.outputs[1])[0]; d = g.ramp(a, .72, .86); c = mul(g, c, g.math("ADD", .72, g.math("MULTIPLY", a, .5))); c = g.mix(g.math("MULTIPLY", d, .75), c, (.085, .045, .022, 1)); k = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 38.0}).outputs[0]; k = g.ramp(k, .06, .045); return g.mix(k, c, (.03, .018, .010, 1)), r, g.math("SUBTRACT", g.math("ADD", h, g.math("MULTIPLY", a, .0006)), g.math("MULTIPLY", k, .002))
def glazed(g, c, r, h): # (stoneware: bare clay at the foot, the glaze run and speckled)
    s = g.ramp(g.fine, .60, .68); c = g.mix(g.math("MULTIPLY", s, .5), c, (.10, .06, .035, 1)); return c, r, h
paper_ = stuff("paper", None, rough=.93, rvar=.08, wear=.25, bare=(.55, .48, .34), dirt=.35, edge=.002, hook=inked); cork_ = stuff("cork", None, rough=.95, wear=.2, bare=(.5, .34, .2), dirt=.5, hook=corky); clay_ = stuff("clay", None, rough=.24, wear=.7, bare=(.34, .22, .14), dirt=.6, edge=.002, hook=glazed)
nick_ = stuff("nick", None, rough=.26, rvar=.25, wear=.7, bare=(.50, .47, .40), dirt=.9, edge=.0012, hook=rusty(.12)); plas_ = stuff("plas", None, rough=.3, wear=.6, bare=(.45, .42, .38), dirt=.4, edge=.001); blk_ = stuff("blk", None, rough=.55, wear=.7, bare=(.16, .15, .14), dirt=.6, edge=.0014, dust=.35); 
def wired(g, c, r, h): # (woven wire)
    x, y, _ = g.sep(g.g); k = g.math("MULTIPLY", g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", x, PI / .0021))), g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", y, PI / .0021)))); d = g.ramp(k, .25, .6); return g.mix(d, c, (.02, .019, .018, 1)), r, g.math("SUBTRACT", h, g.math("MULTIPLY", d, .0006))
mesh_ = stuff("mesh", None, rough=.4, wear=.6, bare=(.45, .43, .39), dirt=.9, edge=.001, hook=wired); coffee_ = stuff("coffee", None, rough=.1, wear=0, dirt=0)
DESK = .7868
def sheetof(cell, M, w, h, curl, tint=(1, 1, 1), part=(0, 0, 1, 1), wob=.0015, seed=0, thick=0):
    """One paper: lies in its own x, y, its face to z; curl(u, v): how far it stands off."""
    nu, nv = 14, 18; n = [(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; P = [[M @ Vector(((i / nu - .5) * w, (.5 - j / nv) * h, .0008 + curl(i / nu, j / nv) + wob * abs(nz(i * .35, j * .3, seed)))) for i in range(nu + 1)] for j in range(nv + 1)]
    cx, cy = cell % 3, 1 - cell // 3; e = .006; at = lambda i, j: ((cx + e + (1 - 2 * e) * lerp(part[0], part[2], i / nu)) / 3, (cy + 1 - e - (1 - 2 * e) * lerp(part[1], part[3], j / nv)) / 2, 0)
    add(skin(P, paper_, tint, thick=thick, flip=True, seam=lambda i, j, *a: at(i, j)))
def pin(p, out, tint): add(la([(0, -.001), (.0011, -.001), (.0011, .0045), (.0032, .0050), (.0036, .0065), (.0024, .0085), (.0024, .0120), (.0046, .0142), (.0048, .0156), (.0034, .0166), (0, .0168)], p, plas_, tint, 14, Vector((0, 1, 0)).rotation_difference(Vector(out).normalized()).to_matrix().to_4x4()))
def board():
    """The cork by the desk: what he is working on, one corner always loose."""
    X = -4.052; z0, z1, y0, y1 = -6.150, -5.600, 1.165, 1.835; add(put(K.box("c", X, X + .012, y0 + .01, y1 - .01, z0 + .01, z1 - .01, None, .001, 1), cork_, (.40, .245, .125), 2))
    for a, b, q in (((X - .002, y1 - .018, (z0 + z1) / 2), (.024, .036, z1 - z0), 2), ((X - .002, y0 + .018, (z0 + z1) / 2), (.024, .036, z1 - z0), 2), ((X - .002, (y0 + y1) / 2, z0 + .018), (.023, y1 - y0 - .070, .036), 1), ((X - .002, (y0 + y1) / 2, z1 - .018), (.023, y1 - y0 - .070, .036), 1)): add(bx((a[0] + .012, a[1], a[2]), b, old_, (.17, .10, .055), q, .003, (rnd(-.004, .004), 0, 0)))
    face = lambda y, z, t, d=0.0: Matrix(((0, 0, 1, X + .0120 + d), (0, 1, 0, y), (-1, 0, 0, z), (0, 0, 0, 1))) @ Matrix.Rotation(t, 4, "Z") # (seen from the room: right is -z)
    a = lambda k, p=2: (lambda u, v: k * max(0, v - .35) ** p); RED, WHITE, GREEN, YEL = (.30, .035, .025), (.55, .52, .45), (.05, .16, .09), (.45, .29, .04)
    M = face(1.625, -5.760, .05); sheetof(0, M, .200, .265, lambda u, v: .045 * max(0, v - .45) ** 2 + .035 * max(0, u + v - 1.45) ** 1.5, seed=1); pin(M @ Vector((.004, .122, .001)), (1, .15, .1), RED)
    M = face(1.600, -5.985, -.06, .0010); sheetof(1, M, .195, .250, lambda u, v: .030 * max(0, v - .5) ** 2 + .05 * max(0, (1 - u) + v - 1.5) ** 1.5, seed=2); pin(M @ Vector((-.07, .115, .001)), (1, .1, 0), YEL); pin(M @ Vector((.075, .114, .001)), (1, .1, -.1), WHITE)
    M = face(1.385, -5.900, .03, .0065); sheetof(2, M, .180, .230, lambda u, v: .05 * max(0, v - .4) ** 2 + .02 * max(0, u - .7) ** 1.5, seed=3); pin(M @ Vector((.0, .104, .002)), (1, .2, 0), GREEN)
    M = face(1.345, -5.715, -.10, .0080); sheetof(5, M, .148, .1035, lambda u, v: .014 * abs(u - .5) ** 1.5, part=(0, 0, 1, .54), seed=4); pin(M @ Vector((.0, .044, .001)), (1, .1, .1), RED)
    M = face(1.240, -6.055, .16, .0015); sheetof(4, M, .076, .076, lambda u, v: .10 * max(0, v - .3) ** 2, part=(.1, .1, .5, .42), seed=5); pin(M @ Vector((0, .031, .001)), (1, .1, 0), WHITE)
    M = face(1.030, -5.835, -.03, .012); sheetof(3, M, .200, .262, lambda u, v: .012 + .05 * max(0, v - .3) ** 2 - .02 * v, seed=6); add(la([(.0013, -.02), (.0013, .009), (.0032, .0092), (.0032, .0105), (0, .0108)], M @ Vector((0, .118, .008)), iron_, IRON, 8, Matrix.Rotation(-PI / 2, 4, "Z"))) # (the one below: to the logs with a nail)
    coil(T((X + .0235, 1.735, -5.625 + .008)) @ Matrix.Rotation(PI / 2, 4, "Z") @ T((-.0, 0, 0)), .047); add(la([(.0013, -.02), (.0013, .012), (.0030, .0122), (.0030, .0135), (0, .0138)], (X + .022, 1.780, -5.617), iron_, IRON, 8, Matrix.Rotation(-PI / 2, 4, "Z")))
def coil(M, r0):
    """Old strings wound up, their ends turned round the ring; the bronze gone dull."""
    for k in range(3):
        r = .0007 + .0002 * k; P = [M @ Vector(((r0 + .0022 * math.sin(t * 1.7 + k * 2)) * math.cos(t), .0014 * math.sin(t * .37 + k) + .0016 * k, (r0 + .0022 * math.sin(t * 1.7 + k * 2)) * math.sin(t))) for t in [TAU * 2.6 * i / 76 + k for i in range(77)]]; e = P[-1] + (P[-1] - P[-2]) * 5 + (M.to_3x3() @ Vector((.006, .004, .004 * k))); add(tu(P + [e], r, nick_, (.36, .22, .10) if k else (.34, .33, .31), 5))
    for a in (.4, 2.6, 4.3): add(tu([M @ Vector(((r0 + .0052 * math.cos(q)) * math.cos(a + q * .012), .0016 + .0052 * math.sin(q), (r0 + .0052 * math.cos(q)) * math.sin(a + q * .012))) for q in [TAU * 3 * i / 30 for i in range(31)]], .0006, nick_, (.34, .22, .10), 4))
def deskthings():
    flat = lambda x, z, t, y=DESK: T((x, y, z)) @ Matrix.Rotation(t, 4, "Y") @ Matrix.Rotation(-PI / 2, 4, "X")
    sheetof(4, flat(-3.575, -5.196, .35), .148, .185, lambda u, v: .012 * max(0, u + (1 - v) - 1.5) ** 1.5, seed=7, wob=.0008)
    # the mug, stoneware, half drunk, and where it stood before
    O = T((-3.455, DESK + .0012, -5.205)) @ Matrix.Rotation(.8, 4, "Y"); add(la([(0, .003), (.028, .003), (.031, .0), (.034, .001), (.037, .006), (.0405, .020), (.0415, .050), (.0405, .080), (.0410, .092), (.0400, .0945), (.0382, .0935), (.0374, .084), (.0378, .050)], (0, 0, 0), clay_, (.21, .235, .235), 44, O)); add(la([(.0379, .052), (0, .052)], (0, 0, 0), coffee_, (.030, .013, .006), 32, O)); add(la([(.0383, .0525), (.0385, .064), (.0380, .066)], (0, 0, 0), clay_, (.13, .085, .05), 32, O))
    add(skin([[O @ (Vector(p) + Vector((-d.y, d.x, 0)) * math.cos(q) * .0044 + Vector((0, 0, 1)) * math.sin(q) * .0075) for q in [TAU * k / 12 for k in range(12)]] for p, d in (lambda Q: [(p, (Vector(Q[min(i + 1, len(Q) - 1)]) - Vector(Q[max(i - 1, 0)])).normalized()) for i, p in enumerate(Q)])(curve([(.0385, .078, 0), (.055, .081, 0), (.069, .068, 0), (.070, .048, 0), (.060, .030, 0), (.039, .024, 0)], 6))], clay_, (.21, .235, .235), ring=True))
    for x, z, r, k in ((-3.402, -5.118, .0345, 1), (-3.418, -5.290 + .03, .0340, 2)): add(skin([[Vector((x + (r + w) * math.cos(t), DESK + (.0005 if 0 < j < 3 else .0001), z + (r + w) * math.sin(t))) for t in [(.4 * k + TAU * .93 * i / 60) for i in range(61)]] for j, w in enumerate((-.0014, -.0008, .0010, .0018))], coffee_, (.100, .056, .028), flip=True))
    # a small dish with his picks
    O = T((-3.700, DESK, -5.225)); add(la([(0, .0035), (.020, .003), (.024, .0), (.027, .001), (.040, .009), (.048, .0175), (.0478, .0190), (.0462, .0188), (.038, .0110), (.026, .0050), (0, .0045)], (0, 0, 0), clay_, (.30, .20, .12), 40, O))
    def pick(M, tint): Q = K.rounded([(-.0132, .012, .007), (.0132, .012, .007), (0, -.0165, .0035)], .005, 5); o = K.plate("pick", [Q], .0005, 0, plas_, .0003, "z"); add(put(o, plas_, tint, 0, M @ Matrix.Rotation(-PI / 2, 4, "X")))
    TOR, IV, RD, BL, BK = (.19, .075, .020), (.60, .55, .43), (.33, .035, .025), (.05, .12, .22), (.03, .03, .032)
    for k, (x, z, y, t, tx, tz) in enumerate(((.010, .006, .0062, .3, .05, .06), (-.014, .004, .0066, 2.0, -.05, -.08), (.002, -.016, .0074, 4.0, .12, .0), (.004, .016, .0090, 1.2, -.14, .1), (-.008, -.004, .0098, 5.2, .1, .15), (.020, -.008, .0118, 3.3, .1, .3))): pick(O @ T((x, y, z)) @ rot(tx, t, tz), (TOR, IV, RD, BL, TOR, BK)[k])
    pick(T((-3.628, DESK + .0008, -5.300 + .02)) @ rot(0, .8, 0), TOR); pick(T((-3.398, DESK + .0007, -4.795)) @ rot(0, 2.8, 0), IV)
    # the harmonica: comb between two worn plates
    O = T((-3.424, DESK, -4.660)) @ Matrix.Rotation(PI / 2 + .22, 4, "Y"); add(put(K.box("h", -.049, .049, .0070, .0135, -.0125, .0125, None, .0012, 2), old_, (.10, .045, .022), 0, O))
    for k in range(10): add(put(K.box("h", -.0385 + k * .0079, -.0385 + k * .0079 + .0056, .0082, .0123, .0122, .0131, None, .0001, 1), coffee_, (.008, .006, .005), 0, O))
    for s in (-1, 1): # (its covers, bowed, open behind)
        P = [[O @ Vector((x, .0102 + s * (.0034 + .0068 * math.sin(clamp(v * 1.08) * PI * .62) ** .7 * (1 - .5 * clamp((abs(x) - .040) / .009) ** 2)), .0118 - v * .0235)) for x in np.linspace(-.050, .050, 15)] for v in [k / 12 for k in range(13)]]; add(skin(P, nick_, (.46, .44, .40), thick=.0006))
        for x in (-.0455, .0455): add(la([(0, 0), (.0021, 0), (.0017, .0009), (0, .0012)], (0, 0, 0), nick_, (.42, .30, .12), 10, O @ T((x, .0102 + s * .0055, 0)) @ Matrix.Rotation(0 if s > 0 else PI, 4, "X")))
    # a capo: its sprung jaw, rubber on both bars
    O = T((-3.418, DESK + .0078, -4.005)) @ Matrix.Rotation(1.35, 4, "Y") @ Matrix.Rotation(PI / 2, 4, "X"); [add(tu([O @ Vector(p) for p in curve(Q, 5)], r, blk_ if m else rub_, (.040, .040, .042) if m else (.05, .045, .04), 16)) for Q, r, m in (([(-.034, .012, 0), (0, .0135, 0), (.026, .012, 0), (.036, .002, 0), (.034, -.012, 0), (.022, -.030, 0), (.014, -.046, 0)], .0058, 1), ([(-.030, -.008, 0), (0, -.0075, 0), (.024, -.006, 0), (.040, -.016, 0), (.050, -.034, 0), (.052, -.046, 0)], .0052, 1), ([(-.033, .0065, 0), (.018, .0075, 0)], .0044, 0), ([(-.029, -.0025, 0), (.018, -.0015, 0)], .0040, 0))]; add(la([(0, -.0085), (.0042, -.0085), (.0042, .0085), (0, .0085)], (0, 0, 0), nick_, (.42, .41, .38), 14, O @ T((.030, -.004, 0)) @ Matrix.Rotation(PI / 2, 4, "X")))
    # a small old microphone on a round iron foot; its lead goes over the back of the desk
    O = T((-3.800, DESK, -3.745)) @ Matrix.Rotation(.15, 4, "Y"); add(la([(0, .0), (.054, .0), (.0565, .003), (.0560, .010), (.050, .0150), (.030, .0185), (.014, .0215), (.0095, .028), (.0072, .034), (0, .034)], (0, 0, 0), blk_, (.040, .040, .041), 44, O)); add(tu([O @ Vector((0, y, 0)) for y in (.030, .125)], .0056, nick_, (.40, .39, .37), 14)); add(la([(.0058, .118), (.0090, .120), (.0090, .136), (.0066, .139)], (0, 0, 0), nick_, (.42, .41, .38), 18, O))
    neck = curve([(0, .135, 0), (.001, .160, 0), (.010, .184, 0), (.026, .200, 0)], 7); add(la([(0, 0)] + [(.0052 + .0007 * (k % 2), .001 + .0021 * k) for k in range(1, 3)] + [(0, .008)], (0, 0, 0), nick_, (.3, .3, .28), 12, O @ T(neck[0])))
    for k, p in enumerate(neck): add(torus((0, 0, 0), .0034, .0021, nick_, (.36, .35, .33), 12, 6, M=O @ T(p) @ Vector((0, 1, 0)).rotation_difference((Vector(neck[min(k + 1, len(neck) - 1)]) - Vector(neck[max(k - 1, 0)])).normalized()).to_matrix().to_4x4()))
    H = O @ T(neck[-1]) @ Matrix.Rotation(-PI / 2 + .42, 4, "Z"); body = [(0, -.012), (.0085, -.012), (.0100, -.006), (.0112, .010), (.0150, .040), (.0168, .046), (.0205, .049), (.0205, .054), (.0190, .056)]; add(la(body, (0, 0, 0), blk_, (.050, .049, .047), 32, H)); add(la([(.0190, .055), (.0222, .058), (.0232, .066), (.0222, .078), (.0180, .088), (.0095, .0935), (0, .0948)], (0, 0, 0), mesh_, (.33, .32, .30), 36, H)); add(la([(.0236, .0635), (.0244, .0650), (.0244, .0680), (.0236, .0695)], (0, 0, 0), nick_, (.44, .43, .40), 36, H))
    e = H @ Vector((0, -.012, 0)); add(tu(curve([e, e + Vector((-.016, -.006, .002)), (-3.850, DESK + .11, -3.748), (-3.872, DESK + .045, -3.740), (-3.900, DESK + .0045, -3.725), (-3.940, DESK + .0030, -3.690), (-3.985, DESK + .0030, -3.700), (-4.030, DESK + .0034, -3.735), (-4.0465, DESK - .010, -3.742), (-4.0475, .60, -3.745), (-4.046, .35, -3.760), (-4.035, .12, -3.780), (-4.010, .0660, -3.800), (-3.960, .0650, -3.860), (-3.955, .0650, -4.02), (-3.965, .070, -4.16)], 8), .0026, blk_, (.030, .029, .028), 7))
    for x, z, r, k in ((-3.215, -5.385, .034, 1), (-3.455, -5.560, .031, 2)): # (lines that were no good)
        crumple(r, k + 4, paper_, (.66, .61, .50), T((x, FLOOR + r * .82, z)) @ rot(0, k, 0), lambda v, n: (9, 0, 0), r * .82)

# ======== (4) shelves =======================================================
def banded(P):
    """Stripes across a weave: P = [(from, to, colour)] in the piece's own metres along g.y, over and over every `every`."""
    def f(g, c, r, h):
        x, y, _ = g.sep(g.g); y = g.math("FRACT", g.math("DIVIDE", g.math("ADD", y, g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .006)), P[0]))
        for a, b, to in P[1]: c = g.mix(g.math("MULTIPLY", g.math("GREATER_THAN", y, a), g.math("LESS_THAN", y, b)), c, (*to, 1))
        c, r, h = weave(.0060, .0009)(g, c, r, h); f_ = g.ramp(g.noise(.003, 2, seed=5), .5, .8); return g.mix(g.math("MULTIPLY", f_, .16), c, (.42, .37, .30, 1)), r, h
    return f
def ragged(g, c, r, h): # (a rug of old shirts: each row another rag)
    x, y, _ = g.sep(g.g); q = g.math("DIVIDE", g.math("ADD", y, g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .010)), .0135); k = g.math("FLOOR", q); a = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", q), .5)); w = g.n("TexWhiteNoise", {"W": k}, noise_dimensions="1D").outputs[0]; e = g.n("TexWhiteNoise", {"W": g.math("ADD", g.math("FLOOR", g.math("DIVIDE", k, 4.0)), .5)}, noise_dimensions="1D").outputs[0]
    for lo, hi, to in ((0, .22, (.075, .092, .115)), (.22, .36, (.21, .060, .043)), (.36, .62, (.34, .30, .225)), (.62, .82, (.115, .115, .085)), (.82, 1.1, (.17, .115, .068))): c = g.mix(g.math("MULTIPLY", g.math("GREATER_THAN", e, lo), g.math("LESS_THAN", e, hi)), c, (*to, 1))
    c = mul(g, c, g.math("ADD", .62, g.math("MULTIPLY", w, .7))); u = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", g.math("ADD", x, g.math("MULTIPLY", g.math("MODULO", k, 2.0), .009)), PI / .018))); t = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.math("MULTIPLY", a, 1.7)), g.math("ADD", .55, g.math("MULTIPLY", u, .45))); c = mul(g, c, g.math("ADD", .35, g.math("MULTIPLY", t, .85)))
    d = g.ramp(g.math("ADD", g.math("MULTIPLY", g.big, .7), g.math("MULTIPLY", g.mid, .4)), .48, .70); return g.mix(g.math("ADD", .16, g.math("MULTIPLY", d, .46)), c, (.13, .10, .072, 1)), r, g.math("ADD", h, g.math("MULTIPLY", t, .0022))
def chipped(g, c, r, h): # (enamel: let go to black iron at edges and where it was knocked)
    v = g.math("ADD", g.math("MULTIPLY", g.mid, .8), g.math("MULTIPLY", g.fine, .16)); k = g.ramp(v, .645, .66); e = g.ramp(v, .615, .645); c = g.mix(g.math("MULTIPLY", e, .5), c, (.20, .09, .04, 1)); return g.mix(k, c, (.028, .020, .016, 1)), g.math("ADD", r, g.math("MULTIPLY", k, .4)), g.math("SUBTRACT", h, g.math("MULTIPLY", k, .0006))
def carved(g, c, r, h): # (gouge strokes)
    p = g.n("VectorMath", {0: g.pos, 1: (1, 1, .45)}, operation="MULTIPLY").outputs[0]; v = g.n("TexVoronoi", {"Vector": p, "Scale": 105.0}).outputs[0]; q = g.ramp(v, .1, .8); return mul(g, c, g.math("SUBTRACT", 1.08, g.math("MULTIPLY", q, .32))), r, g.math("ADD", h, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, q), .0009))
def seedy(g, c, r, h): # (what is put up in a jar: pieces close together)
    v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 62.0}); q = g.ramp(v.outputs[0], .1, .75); k = g.sep(v.outputs[1])[0]; return mul(g, c, g.math("MULTIPLY", g.math("SUBTRACT", 1.25, g.math("MULTIPLY", q, .75)), g.math("ADD", .7, g.math("MULTIPLY", k, .6)))), .10, h
enam_ = stuff("enam", None, rough=.20, rvar=.12, wear=.9, bare=(.035, .025, .02), dirt=.6, edge=.0022, dust=.3, hook=chipped); carv_ = stuff("carv", "fine_grained_wood", .4, sat=.6, deep=.9, rough=.5, wear=.7, bare=(.42, .27, .15), dirt=.9, edge=.003, dust=.3, hook=carved); jam_ = stuff("jam", None, rough=.1, wear=0, dirt=.35, hook=seedy)
lac_ = stuff("lac", "black_walnut_veneer_01", .42, sat=.6, deep=1.0, rough=.30, wear=.8, bare=(.36, .22, .12), dirt=.6, edge=.003, dust=.4); clo_ = stuff("clo", None, rough=.75, wear=.75, bare=(.38, .32, .23), dirt=.6, edge=.0025, dust=.5, hook=weave(.0024, .0003)); page_ = stuff("page", None, rough=.95, wear=0, dirt=.5, hook=lambda g, c, r, h: (mul(g, c, g.math("ADD", .7, g.math("MULTIPLY", g.noise(.0014, 1, (1, 1, .02), seed=3), .6))), r, h)); grille_ = stuff("grille", None, rough=.9, wear=.2, bare=(.4, .3, .18), dirt=.7, hook=weave(.0050, .0007, (.20, .125, .06)))
rag_ = stuff("rag", None, rough=.97, wear=.15, bare=(.4, .34, .26), dirt=.4, hook=ragged); plaidw_ = stuff("plaidw", None, rough=.97, wear=.2, bare=(.45, .38, .28), dirt=.5, edge=.005, hook=banded((.30, ((.0, .12, (.30, .045, .032)), (.12, .16, (.045, .040, .036)), (.42, .46, (.045, .040, .036)), (.46, .58, (.30, .045, .032)))))); bluew_ = stuff("bluew", None, rough=.97, wear=.2, bare=(.45, .42, .36), dirt=.5, edge=.005, hook=banded((.42, ((.05, .11, (.50, .45, .35)), (.15, .18, (.50, .45, .35))))))
wick_ = stuff("wick", None, rough=.75, wear=.6, bare=(.46, .32, .17), dirt=.9, edge=.002, dust=.25); yarn_ = stuff("yarn", None, rough=.98, wear=.1, bare=(.5, .45, .36), dirt=.6, edge=.001, hook=lambda g, c, r, h: (mul(g, c, g.math("ADD", .6, g.math("MULTIPLY", g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", g.sep(g.g)[1], PI / .0042))), .6))), r, h))
HOLD = [] # (what the clear glass is made of: a shape of its own)
def glassy(prof, M, n=30):
    V = [M @ Vector((r * math.cos(TAU * k / n), y, r * math.sin(TAU * k / n))) for r, y in prof for k in range(n)]; o = K.mesh("glass", V, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(prof) - 1) for i in range(n)]); o.data.shade_smooth(); HOLD.append(o)
def shelf(s, x, y, z0, z1, d, at, seed):
    """An old thick board, its front edge rubbed round, on wrought brackets screwed to the logs. s: which way the room lies from that wall."""
    n = 26; P = []
    for i in range(n + 1): # (its section all along: never quite straight)
        z = lerp(z0, z1, i / n); w = d + .006 * nz(z * 3, seed) + .003 * nz(z * 14, seed); u = y + .002 * nz(z * 2.3, seed + 4); L = [(0, 0), (w - .007, .0005), (w - .0018, -.003), (w, -.010), (w - .001, -.026), (w - .006, -.033), (0, -.034)]; P.append([Vector((x + s * a, u + b, z)) for a, b in L])
    o = skin(P, old_, OLD, ring=True, flip=s < 0); b = o.data.attributes["g"].data; q = np.empty(len(b) * 3, np.float32); b.foreach_get("vector", q); q = q.reshape(-1, 3)[:, [1, 0, 2]]; b.foreach_set("vector", q.ravel().copy()); add(o)
    for z, p in ((z0, P[0]), (z1, P[-1])): e = K.mesh("e", p, [tuple(range(7))[::1 if (z == z0) == (s > 0) else -1]]); K.fix(e); add(put(e, end_, (.22, .14, .08), 2, st=lambda v, n_: (v.x - x - .03 * s, v.y - y + .07, 0)))
    for z in at:
        B = y - .0345; add(bx((x + s * .003, B - .095, z), (.006, .190, .026), iron_, IRON, 1, .0014)); add(bx((x + s * (d - .03) / 2, B - .003, z), (d - .03, .006, .026), iron_, IRON, 0, .0014)); add(tu([Vector((x + s * a, B + b, z)) for a, b in curve([(d - .055, -.007), (d - .075, -.020), (d * .55, -.055), (d * .30, -.095), (.030, -.150), (.008, -.172)], 6)], .0052, iron_, IRON, 10))
        add(tu([Vector((x + s * (.052 + (.021 - .0011 * k) * math.cos(k * .42)), B - .040 + (.021 - .0011 * k) * math.sin(k * .42), z)) for k in range(17)], .0038, iron_, IRON, 8))
        for a in (-.030, -.165): add(la([(0, 0), (.0046, 0), (.0038, .0015), (0, .0022)], (x + s * .006, B + a, z), iron_, (.08, .065, .055), 10, Matrix.Rotation(-s * PI / 2, 4, "Z")))
def jar(at, h, tint, full, turn=0, cloth_=None):
    O = T(at) @ Matrix.Rotation(turn, 4, "Y"); r = .041; add(la([(0, .004), (r - .005, .0042), (r - .002, .010), (r - .002, h * full), (r - .006, h * full + .002), (0, h * full + .0025)], (0, 0, 0), jam_, tint, 30, O)); glassy([(.012, .0008), (r - .003, .0008), (r, .006), (r, h * .74), (r - .002, h * .80), (.031, h * .86), (.031, h * .90)], O)
    if cloth_: add(skin([[O @ Vector(((.034 + a) * math.cos(t) * (1 + b * .14 * math.sin(9 * t)), h * .905 + y - b * .012 * (1 + .5 * math.sin(9 * t + 1)), (.034 + a) * math.sin(t) * (1 + b * .14 * math.sin(9 * t)))) for t in [TAU * i / 54 for i in range(54)]] for a, y, b in ((-.033, .016, 0), (-.016, .0155, 0), (-.003, .013, 0), (.0005, .006, 0), (0, -.004, .1), (.007, -.010, .7), (.013, -.015, 1))], duck_, cloth_, ring=True, flip=True)); add(torus((0, 0, 0), .0350, .0014, lace_, (.36, .28, .16), 30, 6, M=O @ T((0, h * .905 - .003, 0))))
    else: add(la([(.0335, h * .855), (.0350, h * .857), (.0350, h * .865), (.0342, h * .87), (.0350, h * .885), (.0350, h * .955), (.0335, h * .972), (.028, h * .975), (.026, h * .968), (0, h * .968)], (0, 0, 0), zinc_, (.32, .31, .28), 36, O))
def books(x, y, z, way, S, s):
    """Old bindings in a row, some lean: (thick, high, deep, tint, lean)."""
    for t, hh, dd, c, ln in S:
        M = T((x, y, z)) @ Matrix.Rotation(ln, 4, "X"); f = dd # (spine to the room; page block a little in)
        add(put(K.box("p", -dd / 2 + .003, dd / 2 - .002, .003, hh - .003, -t / 2 + .002, t / 2 - .002, None, .0008, 1), page_, (.46, .39, .27), 1, M))
        for a in (-1, 1): add(put(K.box("c", -dd / 2, dd / 2, 0, hh, a * t / 2 - .0012 * (a > 0) - .0002, a * t / 2 + .0012 * (a < 0) + .0002, None, .0006, 1), clo_, c, 1, M))
        add(skin([[M @ Vector((s * (dd / 2 + .0036 * math.cos(q)), yy, (t / 2 + .0004) * math.sin(q))) for q in np.linspace(-PI / 2, PI / 2, 9)] for yy in [0, .001] + [hh * k / 14 for k in range(1, 14)] + [hh - .001, hh]], clo_, c, thick=.0014, flip=s < 0))
        for yy in (.16, .20, .78, .84): add(skin([[M @ Vector((s * (dd / 2 + .0062 * math.cos(q)), hh * yy + dy, (t / 2 + .0022) * math.sin(q))) for q in np.linspace(-PI / 2 * .9, PI / 2 * .9, 9)] for dy in (0, .0016 if yy != .20 else .010)], strap_ if t > .03 else clo_, (.34, .24, .10) if t > .028 else shade((.30, .24, .15)), flip=s < 0))
        z += way * (t + .0015 + abs(math.sin(ln)) * hh * .0)
def radio(at, turn):
    """A table radio in a walnut case, its cloth sagging, one knob a replacement; it is off."""
    O = T(at) @ Matrix.Rotation(turn, 4, "Y"); w, h, d = .33, .215, .165; out = K.rounded([(-w / 2, .010, .004), (w / 2, .010, .004), (w / 2, h, .045), (-w / 2, h, .045)], .02, 8); o = K.plate("r", [out], d / 2, 0, lac_, .004, "z"); add(put(o, lac_, (.17, .085, .042), 0, O)) # (front: +z here)
    zf = d / 2; add(put(K.plate("g", [K.rounded([(-.140, .062), (.040, .062), (.040, .188), (-.140, .188)], .022, 6)], .0022, 0, None, .001, "z"), grille_, (.34, .235, .12), 0, O @ T((0, 0, zf + .0006))))
    for k in range(5): add(put(K.box("b", -.1385 + .0300 * k + .012, -.1385 + .0300 * k + .0185, .064, .186, 0, .0065, None, .002, 2), lac_, (.13, .062, .030), 1, O @ T((0, 0, zf))))
    add(put(K.plate("d", [[(.098 + .042 * math.cos(t), .135 + .042 * math.sin(t)) for t in [TAU * i / 48 for i in range(48)]]], .0016, 0, None, .0006, "z"), paper_, (.62, .52, .33), 0, O @ T((0, 0, zf)), st=lambda v, n: (9, 0, 0))); add(torus((0, 0, 0), .0430, .0032, nick_, (.42, .30, .12), 48, 8, M=O @ T((.098, .135, zf + .001)) @ Matrix.Rotation(PI / 2, 4, "X")))
    for k in range(25): a = -.3 + (PI + .6) * k / 24; add(put(K.box("t", .029 if k % 4 else .025, .036, -.0004, .0004, 0, .0003, None, 0), blk_, (.03, .025, .02), 0, O @ T((.098, .135, zf + .0017)) @ Matrix.Rotation(a, 4, "Z")))
    add(put(K.box("n", -.006, .034, -.0007, .0007, 0, .0008, None, 0), plas_, (.33, .035, .025), 0, O @ T((.098, .135, zf + .0022)) @ Matrix.Rotation(1.1, 4, "Z")))
    for x, y, r, c in ((.072, .052, .0145, (.10, .050, .025)), (.124, .052, .0145, (.045, .040, .036)), (.098, .135, .0075, (.42, .30, .12))): add(la([(0, 0), (r, 0), (r * 1.04, .002)] + [(r * .98, .010), (r * .90, .0135), (r * .5, .0145), (0, .0140)], (0, 0, 0), plas_, c, 22, O @ T((x, y, zf + .001)) @ Matrix.Rotation(PI / 2, 4, "X")))
    for x in (-.13, .13): add(put(K.box("f", x - .02, x + .02, 0, .012, -.06, .06, None, .003, 2), lac_, (.10, .05, .025), 2, O))
def bear(at, turn, k=1.0):
    """A bear cut out of one block with a knife, walking, its nose down."""
    O = T(at) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Scale(k, 4); B = bmesh.new()
    def b(x, y, z, rx, ry, rz): bmesh.ops.create_icosphere(B, subdivisions=3, radius=1, matrix=T((x, y, z)) @ Matrix.Diagonal((rx, ry, rz, 1)))
    for q in ((-.045, .088, 0, .050, .042, .036), (.005, .086, 0, .052, .040, .034), (.045, .098, 0, .042, .042, .033), (.088, .086, .002, .032, .029, .026), (.112, .074, .004, .022, .016, .015), (.127, .070, .005, .012, .010, .010), (.078, .114, .018, .009, .012, .007), (.079, .114, -.014, .009, .012, .007),
              (-.066, .050, .021, .022, .034, .017), (-.078, .020, .023, .015, .026, .013), (-.066, .008, .024, .022, .010, .014), (-.040, .050, -.021, .022, .034, .017), (-.034, .020, -.023, .015, .026, .013), (-.024, .008, -.024, .022, .010, .014), (.050, .052, .020, .018, .036, .016), (.062, .022, .021, .014, .026, .013), (.074, .008, .021, .021, .010, .014), (.030, .052, -.020, .018, .036, .016), (.024, .022, -.021, .014, .026, .013), (.034, .008, -.021, .021, .010, .014), (-.093, .092, 0, .010, .012, .008)): b(*q)
    me = D.meshes.new("bear"); B.to_mesh(me); B.free(); o = D.objects.new("bear", me); C.scene.collection.objects.link(o); K.mod(o, "REMESH", mode="VOXEL", voxel_size=.0030); K.mod(o, "SMOOTH", factor=.5, iterations=5); K.mod(o, "DECIMATE", ratio=.35); o = K.real(o)
    for v in o.data.vertices: v.co.y = max(.0, v.co.y); v.co += v.normal * .0016 * nz(*(v.co * 60))
    o.data.shade_smooth(); add(put(o, carv_, (.205, .105, .050), 0, O)); [add(blob(O @ Vector(p), (r * k,) * 3, blk_, (.02, .018, .016), .1, 1, 1)) for p, r in (((.1345, .0745, .005), .0045), ((.102, .092, .0205), .0026), ((.102, .092, -.013), .0026))]
def stormlamp(at, turn):
    """A barn lantern, dark now: tin founts, wire guard, its globe smoked at the top."""
    O = T(at) @ Matrix.Rotation(turn, 4, "Y"); TN = (.26, .055, .035); add(la([(0, .002), (.058, .002), (.066, .006), (.068, .014), (.068, .040), (.062, .050), (.036, .056), (.030, .060), (.030, .070), (.040, .074), (.040, .082), (.030, .084), (0, .084)], (0, 0, 0), paint_, TN, 40, O)); add(la([(.034, .198), (.040, .200), (.042, .212), (.036, .218), (.030, .240), (.022, .246), (.022, .262), (.034, .266), (.030, .274), (0, .280)], (0, 0, 0), paint_, TN, 36, O)); add(la([(.012, .084), (.013, .092), (.006, .098), (.004, .106), (0, .107)], (0, 0, 0), nick_, (.36, .26, .11), 18, O)); add(put(K.box("w", -.006, .006, .104, .113, -.0008, .0008, None, 0), lace_, (.05, .04, .035), 1, O)); add(la([(0, 0), (.011, 0), (.011, .007), (.007, .010), (0, .010)], (0, 0, 0), paint_, TN, 16, O @ T((.044, .050, .010)) @ Matrix.Rotation(-.4, 4, "Z")))
    glassy([(.034, .083), (.040, .092), (.050, .118), (.053, .140), (.050, .162), (.040, .184), (.036, .199)], O, 32)
    for s in (-1, 1): add(tu([O @ Vector(p) for p in curve([(s * .066, .020, 0), (s * .080, .034, 0), (s * .084, .070, 0), (s * .084, .150, 0), (s * .080, .205, 0), (s * .062, .232, 0), (s * .036, .238, 0)], 5)], .0060, paint_, TN, 10)); add(tu([O @ Vector((.058 * math.cos(t), .128 + s * .018, .058 * math.sin(t))) for t in [TAU * i / 30 for i in range(31)]], .0013, iron_, IRON, 5))
    add(tu([O @ (Matrix.Rotation(1.50, 4, "X") @ Vector((.088 * math.cos(a), .100 * math.sin(a), 0)) + Vector((0, .208, 0))) for a in [PI * i / 26 for i in range(27)]], .0017, iron_, (.12, .11, .10), 6))
def shelves():
    X, Y = 4.036, 2.170; shelf(-1, X, Y, -7.70, -5.64, .205, (-7.52, -6.85, -5.93), 1); x = X - .105
    PEACH, BEET, BEAN, BERRY = (.55, .22, .045), (.16, .018, .030), (.17, .19, .050), (.060, .018, .045)
    jar((x - .005, Y, -5.725), .175, PEACH, .74, .3); jar((x + .012, Y, -5.830), .175, BEET, .70, 1, (.30, .06, .045)); jar((x - .012, Y, -5.930), .150, BEAN, .72, 2); jar((x + .010, Y, -6.028), .175, PEACH, .52, 3, (.34, .30, .20)); jar((x + .045, Y, -5.780), .150, BERRY, .7, 1); 
    radio((x + .005, Y, -6.330), -PI / 2 + .10)
    books(x + .008, Y, -6.560, -1, [(.036, .222, .155, (.115, .030, .022), 0), (.024, .198, .135, (.055, .075, .050), 0), (.030, .205, .140, (.20, .135, .065), 0), (.044, .235, .160, (.050, .055, .075), 0), (.020, .180, .125, (.27, .22, .14), .0), (.028, .210, .145, (.12, .055, .028), 0)], -1); books(x + .012, Y + .002, -6.790, -1, [(.026, .200, .135, (.075, .030, .038), .16)], -1)
    # enamel: a coffee pot, a plate on its edge behind it, a cup
    O = T((x, Y, -6.985)) @ Matrix.Rotation(2.2, 4, "Y"); BLU, WHT, RIM = (.050, .085, .150), (.60, .59, .54), (.030, .045, .085); add(la([(0, .002), (.066, .002), (.071, .005), (.0705, .012), (.060, .080), (.048, .150), (.0455, .160), (.0475, .163), (.0475, .166), (.044, .167)], (0, 0, 0), enam_, BLU, 40, O)); add(la([(.0465, .1665), (.0475, .169), (.036, .178), (.014, .185), (.008, .187), (.006, .192), (.009, .197), (.0095, .202), (.006, .206), (0, .207)], (0, 0, 0), enam_, BLU, 32, O))
    Q = curve([(.060, .070, 0), (.080, .086, 0), (.090, .110, 0), (.098, .138, 0), (.108, .150, 0)], 5); add(skin([[O @ (Vector(p) + (Vector((-.75, .66, 0)) * math.cos(q) + Vector((0, 0, 1)) * math.sin(q)) * lerp(.0175, .0085, i / (len(Q) - 1))) for q in [TAU * k / 14 for k in range(14)]] for i, p in enumerate(Q)], enam_, BLU, ring=True)); add(skin([[O @ (Vector(p) + Vector((0, 0, k * .0065)) + Vector((-.0015 * abs(k), 0, 0))) for k in (-1, -.5, 0, .5, 1)] for p in curve([(-.050, .142, 0), (-.078, .150, 0), (-.096, .130, 0), (-.094, .094, 0), (-.076, .062, 0), (-.063, .056, 0)], 5)], enam_, BLU, thick=.0024))
    for z, t, c in ((-7.110, .20, WHT),): add(la([(0, .012), (.066, .012), (.074, .010), (.084, .002), (.108, -.004), (.112, -.0035), (.1125, -.002), (.108, -.0015), (.085, .0045), (.074, .0125), (0, .0145)], (0, 0, 0), enam_, c, 48, T((X - .034 + (z + 7.110) * .3 * 0, Y + .1115, z - .09)) @ Matrix.Rotation(PI / 2 - t, 4, "Z")))
    add(la([(0, .002), (.030, .002), (.034, .005), (.038, .055), (.0400, .058), (.0402, .060), (.0385, .0605), (.0365, .055), (.033, .008), (0, .006)], (x - .045, Y, -7.205), enam_, WHT, 36)); add(skin([[Vector(p) + Vector((0, 0, k * .0050)) for k in (-1, 0, 1)] for p in curve([(x - .084, Y + .048, -7.205), (x - .104, Y + .050, -7.205), (x - .108, Y + .032, -7.205), (x - .096, Y + .016, -7.205), (x - .079, Y + .014, -7.205)], 5)], enam_, WHT, thick=.0022))
    # pencils in a jar
    O = T((x - .02, Y, -7.355)); glassy([(.012, .001), (.032, .001), (.035, .006), (.035, .094), (.036, .098)], O, 28); add(la([(0, .0025), (.030, .0025), (.030, .004), (0, .0045)], (0, 0, 0), jam_, (.12, .10, .08), 20, O))
    for k in range(9):
        a = k * 2.4; l = rnd(.13, .185); lo = Vector((.017 * math.cos(a), .005, .017 * math.sin(a))); hi = Vector((.031 * math.cos(a + 2.7 + rnd(-.4, .4)), .096, .031 * math.sin(a + 2.7))); d = (hi - lo).normalized(); M = O @ T(lo) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4(); pencil(M, l, ((.42, .22, .030), (.30, .04, .03), (.045, .09, .06), (.05, .07, .14), (.32, .20, .10))[k % 5], k % 3 > 0)
    stormlamp((x + .004, Y, -7.545), .7)
    # the short one over the cork board: the bear, two books on their backs, a tin
    X, Y = -4.050, 2.120; shelf(1, X, Y, -6.215, -5.575, .180, (-6.08, -5.71), 7); bear((X + .098, Y, -5.760), PI / 2 + .35, 1.0)
    for k, (t, w, d, c, a) in enumerate(((.034, .215, .150, (.10, .045, .025), .06), (.026, .190, .130, (.060, .080, .085), -.12))): # (lying)
        y = Y + .0005 + (.036 if k else 0); M = T((X + .092, y + t / 2, -6.020)) @ Matrix.Rotation(a, 4, "Y"); add(put(K.box("p", -d / 2 + .003, d / 2 - .003, -t / 2 + .002, t / 2 - .002, -w / 2 + .003, w / 2 - .003, None, .0008, 1), page_, (.45, .38, .26), 0, M)); [add(put(K.box("c", -d / 2, d / 2 + .001, q * t / 2 - .0014 * (q > 0), q * t / 2 + .0014 * (q < 0), -w / 2, w / 2, None, .0007, 1), clo_, c, 2, M)) for q in (-1, 1)]; add(skin([[M @ Vector((d / 2 + .0040 * math.cos(q), (t / 2) * math.sin(q), z)) for q in np.linspace(-PI / 2, PI / 2, 9)] for z in np.linspace(-w / 2, w / 2, 9)], clo_, c, thick=.0014))
    add(la([(0, 0), (.030, 0), (.0315, .0015), (.0315, .044), (.0325, .045), (.0325, .062), (.031, .064), (0, .0645)], (X + .085, Y + .0645, -6.035), paint_, (.075, .11, .075), 32))
def pencil(M, l, tint, sharp=True, r=.0036):
    H = lambda y, k, t=0: [M @ Vector((k * math.cos(TAU * i / 6 + t), y, k * math.sin(TAU * i / 6 + t))) for i in range(6)]; add(skin([H(.0, r * .9), H(0, r), H(l - .017, r)], plas_, tint, ring=True, soft=False)); add(la([(0, 0), (r * .92, 0), (r * .92, .0002)], (0, 0, 0), ash_, (.5, .33, .18), 6, M @ T((0, -.0002, 0))))
    if sharp: add(la([(r * .98, l - .017), (.0012, l - .003)], (0, 0, 0), ash_, (.50, .34, .19), 12, M)); add(la([(.0012, l - .003), (0, l)], (0, 0, 0), blk_, (.05, .05, .05), 8, M))
    else: add(la([(r * 1.04, l - .017), (r * 1.06, l - .006), (r * .95, l - .0055), (r * .95, l), (0, l + .001)], (0, 0, 0), plas_, (.40, .16, .12), 12, M))

# ======== (5) floor and corners ============================================
def folded(M, w, d, h, layers, m, tint, seed):
    """A blanket folded several times over: thick and round at its folds, its layers slipping and sagging, no edge quite over another."""
    P = []; L = []; t = h / layers
    for k in range(layers): # (one long line back and forth, seen from the side)
        y = t * (k + .5); a, b = (-d / 2, d / 2) if k % 2 == 0 else (d / 2, -d / 2); e = [.016 * nz(k * 1.7 + j * 5, seed, 3) for j in (0, 1)]
        L += [(lerp(a + e[0], b + e[1], i / 11), y) for i in range(12)]
        if k < layers - 1: s = 1 if b > 0 else -1; c = b + e[1]; L += [(c + s * t * .62 * math.sin(PI * i / 7), y + t * .5 * (1 - math.cos(PI * i / 7))) for i in range(1, 7)]
    n = 34
    for i in range(n + 1): # (and along the open sides: each layer ends where it likes, rolled a little under)
        q = i / n * 2 - 1; row = []
        for z, y in L: k = int(y / t); u = q * (w / 2 + .020 * nz(k * 2.3, seed, 7 + (q > 0)) + .008 * nz(z * 9, k, seed)); f = y / h; sag = -.020 * f * abs(q) ** 5 - .012 * f * clamp(abs(z) / (d / 2) - .55) ** 2 * 4; row.append(M @ Vector((u, max(t * .42, y + sag + .010 * f * nz(u * 6, z * 6, seed) + .0035 * nz(u * 17, z * 17, seed + k)), z + .012 * nz(u * 4, k, seed))))
        P.append(row)
    add(skin([list(r) for r in zip(*P)], m, tint, thick=t * .80)); o = things[-1]; K.mod(o, "BEVEL", width=t * .30, segments=3, limit_method="ANGLE", angle_limit=math.radians(50)); things[-1] = K.real(o)
def trunk():
    """The trunk under the cork board: canvas gone brown, ash slats, tin corners, one strap done up; blankets on it."""
    x0, x1, z0, z1, h = -4.035, -3.615, -6.225, -5.525, .395; F = FLOOR + .012; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; w, l = x1 - x0, z1 - z0; seam = F + h * .72; CAN = (.120, .082, .046); TIN = (.24, .22, .18)
    for y0, y1, b in ((F, seam - .0015, .006), (seam + .0015, F + h, .012)): add(put(K.box("t", x0, x1, y0, y1, z0, z1, None, b, 3), duck_, CAN if b < .01 else (.128, .088, .050), 2))
    add(put(K.box("t", x0 + .004, x1 - .004, seam - .01, seam + .01, z0 + .004, z1 - .004, None, 0), blk_, (.02, .018, .016)))
    for x in (x0 + .025, x1 - .025):
        for z in (z0 + .03, z1 - .03): add(put(K.box("f", x - .02, x + .02, FLOOR, F + .002, z - .025, z + .025, None, .003, 2), old_, OLD, 2))
    for k in (-.24, 0, .24): # slats over the lid and down the front, each clasped in tin
        z = cz + k; add(put(K.box("s", x0 + .01, x1 - .01, F + h - .001, F + h + .011, z - .021, z + .021, None, .003, 2), ash_, (.25, .155, .080), 0)); add(put(K.box("s", x1 - .001, x1 + .010, F + .03, seam - .012, z - .021, z + .021, None, .003, 2), ash_, (.25, .155, .080), 1)); add(put(K.box("s", x1 - .001, x1 + .010, seam + .012, F + h - .024, z - .021, z + .021, None, .003, 2), ash_, (.25, .155, .080), 1))
        for q in ((x1 - .034, x1 - .004, F + h + .008, F + h + .0125), (x1 + .007, x1 + .0115, F + h - .056, F + h - .026), (x1 + .007, x1 + .0115, F + .028, F + .058)): add(put(K.box("c", *q, z - .023, z + .023, None, .0012, 2), nick_, TIN))
    for y0, y1 in ((F - .001, F + .022), (seam - .024, seam - .003), (seam + .003, seam + .024), (F + h - .020, F + h - .0035)): # tin along every edge, nailed
        add(put(K.box("e", x0 - .002, x1 + .002, y0, y1, z0 - .002, z1 + .002, None, .0025, 2), nick_, TIN, 2)); [add(la([(0, 0), (.0030, 0), (.0024, .0012), (0, .0017)], (x1 + .0018, (y0 + y1) / 2, z0 + .03 + k * .049), nick_, (.34, .26, .14), 8, Matrix.Rotation(-PI / 2, 4, "Z"))) for k in range(14)]
    for sx in (0, 1):
        for sz in (0, 1):
            for y in (F, F + h): c = Vector((x1 if sx else x0, y, z1 if sz else z0)); add(blob(c + Vector((-.010 if sx else .010, .010 if y == F else -.010, -.010 if sz else .010)), (.0175, .0175, .0175), nick_, TIN, .03, 1, 2))
    add(put(K.plate("l", [K.rounded([(-.042, -.042), (.042, -.042), (.048, .030), (0, .040), (-.048, .030)], .008, 4)], .0016, 0, None, .0007, "z"), nick_, (.40, .29, .12), 0, T((x1 + .0125, seam - .018, cz)) @ Matrix.Rotation(PI / 2, 4, "Y"))); add(torus((x1 + .0145, seam - .030, cz), .0060, .0018, nick_, (.42, .31, .13), 16, 6, M=Matrix.Rotation(PI / 2, 4, "Z"))); add(bx((x1 + .0165, seam + .012, cz), (.0045, .062, .021), nick_, (.40, .29, .12), 1, .0016))
    for k, y in ((-.12, 0), (.12, 0)): # straps: one done up, one hanging
        z = cz + k; Q = [(x0 + .02, F + h + .003), (cx, F + h + .0035), (x1 - .012, F + h + .0035), (x1 + .0045, F + h - .008), (x1 + .0055, seam + .02), (x1 + .0070, seam - .02)] + ([(x1 + .0060, seam - .09), (x1 + .010, seam - .15)] if k > 0 else [(x1 + .022, seam - .055), (x1 + .016, seam - .10)])
        add(skin([[Vector((a, b, z + d * .0125 + (.012 * clamp(j / 40 - .75) if k < 0 else 0))) for d in (-1, -.5, 0, .5, 1)] for j, (a, b) in enumerate([(p.x, p.y) for p in curve([(a, b, 0) for a, b in Q], 7)])], strap_, (.115, .058, .028), thick=.0036))
        M = T((x1 + .0115, seam - (.055 if k > 0 else .150), z)) @ Matrix.Rotation(PI / 2, 4, "Y"); add(tu([M @ Vector(p) for p in ((-.017, -.012, 0), (.017, -.012, 0), (.017, .012, 0), (-.017, .012, 0), (-.017, -.012, 0))], .0019, nick_, (.42, .31, .13), 8)); add(tu([M @ Vector(p) for p in ((0, -.012, 0), (.002, .013, .002))], .0015, nick_, (.42, .31, .13), 6))
        if k < 0: add(skin([[Vector((x1 + .0045 + .001 * abs(d), y, z + d * .0125)) for d in (-1, 0, 1)] for y in np.linspace(F + .03, seam - .135, 8)], strap_, (.115, .058, .028), thick=.0034))
    top = F + h + .0115; folded(T((cx - .010, top, cz - .085)) @ Matrix.Rotation(.05, 4, "Y") @ Matrix.Rotation(PI / 2, 4, "Y"), .42, .315, .100, 3, plaidw_, (.36, .31, .23), 1); folded(T((cx - .018, top + .098, cz - .075)) @ Matrix.Rotation(-.07, 4, "Y") @ Matrix.Rotation(PI / 2, 4, "Y"), .39, .300, .086, 3, bluew_, (.085, .105, .140), 2); folded(T((cx - .012, top + .182, cz - .095)) @ Matrix.Rotation(.10, 4, "Y") @ Matrix.Rotation(PI / 2, 4, "Y"), .35, .285, .064, 2, wool_, (.44, .39, .29), 3)
def crate():
    """A crate of records by the sofa's end: rough boards, wire at the corners, one sleeve half out."""
    M = T((3.755, FLOOR, -5.300)) @ Matrix.Rotation(.08, 4, "Y"); w, h, d = .385, .335, .330; tn = lambda: shade((.30, .20, .11), .22)
    for s in (-1, 1):
        for k in range(3): add(put(K.box("b", -w / 2, w / 2, .004 + k * .100, .092 + k * .100 + rnd(-.004, .002), s * (d / 2 - .0055) - .0055, s * (d / 2 - .0055) + .0055, None, .0016, 2), old_, tn(), 0, M @ rot(0, 0, rnd(-.006, .006))))
        add(put(K.box("e", s * (w / 2 - .009) - .009, s * (w / 2 - .009) + .009, .002, .200, -d / 2 + .0115, d / 2 - .0115, None, .0016, 2), old_, tn(), 2, M)); add(put(K.box("e", s * (w / 2 - .009) - .009, s * (w / 2 - .009) + .009, .262, h, -d / 2 + .0115, d / 2 - .0115, None, .0030, 2), old_, tn(), 2, M)); [add(put(K.box("e", s * (w / 2 - .009) - .009, s * (w / 2 - .009) + .009, .199, .263, q * (d / 2 - .045) - .033, q * (d / 2 - .045) + .033, None, .0016, 2), old_, tn(), 2, M)) for q in (-1, 1)]
        for q in (-1, 1): [add(la([(0, 0), (.0026, 0), (.0020, .0010), (0, .0013)], (0, 0, 0), iron_, (.09, .06, .045), 8, M @ T((s * (w / 2 - .009), y, q * d / 2)) @ Matrix.Rotation(q * PI / 2, 4, "X"))) for y in (.030, .066, .130, .166, .230, .266)]
    add(put(K.box("f", -w / 2 + .016, w / 2 - .016, .001, .010, -d / 2 + .010, d / 2 - .010, None, .001, 1), old_, (.2, .13, .07), 0, M))
    x = -w / 2 + .022; k = 0; COL = ((.10, .16, .20), (.40, .33, .22), (.28, .06, .04), (.07, .07, .075), (.13, .17, .09), (.45, .41, .33), (.20, .11, .06), (.33, .22, .07), (.16, .10, .16), (.09, .12, .19))
    while x < w / 2 - .030: # sleeves on edge, all leaning the same way; ring wear, split corners
        t = rnd(.0028, .0046); lean = -.20 + .10 * (x / w + .5) + rnd(-.015, .015); up = (.062 if k == 9 else rnd(0, .006)); turn = .10 if k == 9 else rnd(-.01, .01); O = M @ T((x, .011 + up, rnd(-.003, .003))) @ Matrix.Rotation(turn, 4, "X") @ Matrix.Rotation(lean, 4, "Z"); n = 9; c = shade(COL[k * 7 % 10], .15); warp = rnd(-.003, .003)
        o = K.box("s", -t / 2, t / 2, 0, .312, -.1525, .1525, None, 0); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > .1], cuts=5, use_grid_fill=True); b.to_mesh(o.data); b.free()
        for v in o.data.vertices: a, q = v.co.y / .312, v.co.z / .1525; v.co.x += warp * math.sin(a * PI) + .0012 * nz(a * 5, q * 5, k); v.co.y -= .007 * clamp(abs(q) - .8) * 5 * (a > .9) * (.4 + .6 * rnd(0, 1))
        o = put(o, sleeve_, c, 1, O, st=lambda v, n_, k=k: (v.z, v.y - .156, k)); add(o); x += t + rnd(.0006, .0040); k += 1
        if k == 10: P = O @ T((0, .012, .022)); add(la([(0, -.0009), (.150, -.0009), (.1510, 0), (.150, .0009), (0, .0009)], (0, 0, 0), vinyl_, (.018, .017, .017), 64, P @ T((0, .156, 0)) @ Matrix.Rotation(PI / 2, 4, "Z")))
def sleeved(g, c, r, h): # (a pressed ring, white at the edges, two shapes of colour, never a word)
    y, z, k = g.sep(g.st); d = g.math("POWER", g.math("ADD", g.math("POWER", y, 2), g.math("POWER", z, 2)), .5); a = g.math("SINE", g.math("ADD", g.math("MULTIPLY", z, 21.0), g.math("MULTIPLY", k, 2.3))); c = g.mix(g.math("MULTIPLY", g.ramp(a, .1, .2), .5), c, (.42, .36, .25, 1)); s = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", d, .147)), .006, .001), g.ramp(g.mid, .38, .6)); e = g.ramp(g.math("MAXIMUM", g.math("ABSOLUTE", y), g.math("ABSOLUTE", z)), .1485, .1525); w = g.math("MAXIMUM", g.math("MULTIPLY", s, .5), g.math("MULTIPLY", g.math("MULTIPLY", e, g.ramp(g.mid, .30, .55)), .8)); return g.mix(w, c, (.50, .45, .36, 1)), g.math("ADD", r, g.math("MULTIPLY", w, .3)), h
sleeve_ = stuff("sleeve", None, rough=.55, wear=.6, bare=(.5, .45, .36), dirt=.5, edge=.0012, dust=.3, hook=sleeved); vinyl_ = stuff("vinyl", None, rough=.24, wear=.2, dirt=.2)
def basket():
    """A willow basket: the osiers go in and out of their stakes; wool in it, a sock on its needles."""
    O = T((3.255, FLOOR, -5.285)); n = 22; R_ = lambda y: .118 + .034 * math.sin(clamp(y / .21) * PI * .62); WI = (.30, .185, .090)
    for k in range(17): # (rows of weavers)
        y = .008 + k * .0118; add(tu([O @ Vector(((R_(y) + .0052 * math.cos(PI * n * t / TAU + PI * k)) * math.cos(t), y + .0012 * nz(math.cos(t) * 3, k), (R_(y) + .0052 * math.cos(PI * n * t / TAU + PI * k)) * math.sin(t))) for t in [TAU * i / 88 for i in range(89)]], .0050, wick_, shade(WI, .25), 6))
    for k in range(n): a = TAU * k / n; add(tu([O @ Vector((R_(y) * math.cos(a), y, R_(y) * math.sin(a))) for y in np.linspace(.002, .212, 7)], .0036, wick_, shade(WI, .2), 6))
    for s in (0, 1): add(tu([O @ Vector(((R_(.21) + .0075 * math.cos(t * 13 + PI * s)) * math.cos(t), .213 + .0075 * math.sin(t * 13 + PI * s), (R_(.21) + .0075 * math.cos(t * 13 + PI * s)) * math.sin(t))) for t in [TAU * i / 156 for i in range(157)]], .0062, wick_, shade(WI, .15), 6))
    add(la([(0, .003), (.112, .003), (.116, .006), (0, .008)], (0, 0, 0), wick_, (.14, .09, .05), 26, O))
    for s in (0, 1): add(tu([O @ Vector((.150 * math.cos(a) + .006 * math.cos(a * 15 + PI * s), .205 + .165 * math.sin(a) + .004 * math.sin(a * 15 + PI * s), .007 * math.sin(a * 15 + PI * s))) for a in [PI * i / 50 for i in range(51)]], .0056, wick_, shade(WI, .15), 6))
    for x, y, z, r, c, k in ((-.050, .165, .038, .062, (.32, .055, .040), 1), (.052, .160, .045, .058, (.46, .40, .30), 2), (.006, .168, -.058, .064, (.075, .105, .135), 3), (-.004, .222, .012, .046, (.36, .24, .06), 4), (0, .085, 0, .095, (.12, .10, .08), 5)): ball(O @ T((x, y, z)), r, c, k)
    for s in (-1, 1): add(la([(0, 0), (.0012, .004), (.0024, .015), (.0024, .290), (.0055, .292), (.0060, .298), (0, .303)], (0, 0, 0), ash_, (.42, .30, .17), 10, O @ T((s * .012, .195, .010)) @ rot(.42 + .1 * s, 0, -.42 * s)))
    e = O @ Vector((-.095, .218, .085)); add(tu(curve([O @ Vector((-.050, .222, .055)), e, e + Vector((-.045, -.03, .030)), e + Vector((-.055, -.13, .040)), Vector((e.x - .060, FLOOR + .003, e.z + .060)), Vector((e.x - .120, FLOOR + .0022, e.z + .115)), Vector((e.x - .060, FLOOR + .0022, e.z + .180)), Vector((e.x + .05, FLOOR + .0022, e.z + .150))], 8), .0019, yarn_, (.32, .055, .040), 5))
def ball(M, r, c, seed):
    """Wool wound this way and that."""
    q = random.Random(seed); A = M @ Matrix.Rotation(q.uniform(0, PI), 4, "X") @ Matrix.Rotation(q.uniform(0, PI), 4, "Z"); prof = [(max(.0001, r * .985 * math.sin(PI * i / 22)), -r * .985 * math.cos(PI * i / 22)) for i in range(23)]
    add(skin([[A @ Vector((k * math.cos(TAU * i / 40), y, k * math.sin(TAU * i / 40))) for i in range(40)] for k, y in prof], yarn_, c, ring=True, flip=True))
    for k in range(5): # (bands of turns laid across one another)
        B = M @ Matrix.Rotation(q.uniform(0, PI), 4, "X") @ Matrix.Rotation(q.uniform(0, PI), 4, "Z"); w = r * q.uniform(.25, .42); c0 = q.uniform(-.25, .25) * r; L = [c0 - w + 2 * w * i / 8 for i in range(9)]; add(skin([[B @ (Vector((math.sqrt(max(1e-6, r * r - y * y)) * math.cos(t), y, math.sqrt(max(1e-6, r * r - y * y)) * math.sin(t))) * (1.012 + .004 * k - .05 * (abs(y - c0) / w) ** 4)) for t in [TAU * i / 40 for i in range(40)]] for y in L], yarn_, shade(c, .12), ring=True, flip=True))
def dogbed():
    """The dog is out. His bed under the back window: a corduroy ring trodden low where he climbs in, a plaid thrown over, a chewed bone."""
    M = T((2.690, FLOOR, -8.545)) @ Matrix.Rotation(-.06, 4, "Y"); n = 96; m = 26; a_, b_ = .335, .225
    def ring(t, q): # q: round the roll
        low = 1 - .48 * math.exp(-((((t - 1.35) + PI) % TAU - PI) / .42) ** 2); r = .078 * (1 + .05 * nz(math.cos(t) * 4, math.sin(t) * 4, 1)); h = r * low; u = Vector((math.cos(t) / a_, 0, math.sin(t) / b_)).normalized(); f = 1 + .022 * math.sin(t * 26 + 2 * math.sin(t * 5)) * math.sin(q) ** 2
        return M @ (Vector((a_ * math.cos(t), max(.001, h * .92 + h * math.sin(q) * f), b_ * math.sin(t))) + u * r * 1.05 * math.cos(q) * f)
    o = skin([[ring(TAU * i / n, TAU * j / m) for i in range(n)] for j in range(m + 1)], cord_, (.150, .098, .056), ring=True, flip=False); add(o)
    def pad(x, z): d = (x / a_) ** 2 + (z / b_) ** 2; return .050 + .020 * d - .012 * math.exp(-((x + .05) / .13) ** 2 - ((z - .01) / .10) ** 2) + .005 * nz(x * 9, z * 9, 4) + .003 * nz(x * 24, z * 24, 4)
    add(skin([[M @ Vector((a_ * k * math.cos(t), pad(a_ * k * math.cos(t), b_ * k * math.sin(t)), b_ * k * math.sin(t))) for t in [TAU * i / 60 for i in range(60)]] for k in (1, .9, .8, .68, .55, .4, .25, .1, .0)], felt_, (.30, .245, .175), ring=True))
    # the plaid: slept into folds, over the far side of the ring
    P = []; nu, nv = 54, 44
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv; x = -.33 + .56 * u + .05 * math.sin(v * 3 + 1) + .03 * nz(u * 3, v * 3, 9); z = -.335 + .47 * v + .04 * math.sin(u * 4); w = .018 * math.sin(u * 17 + 3 * math.sin(v * 3.2)) * (.4 + .6 * v) + .012 * math.sin(v * 21 + 2 * math.sin(u * 5)) + .010 * nz(u * 9, v * 9, 2)
            t = math.atan2(z / b_, x / a_); d = math.hypot(x / a_, z / b_); s = (d - 1) * math.hypot(a_ * math.cos(t), b_ * math.sin(t)); low = 1 - .48 * math.exp(-((((t - 1.35) + PI) % TAU - PI) / .42) ** 2); r = .078 * low; y = r * .92 + math.sqrt(max(0, r * r * 1.10 - s * s)) if abs(s) < r * 1.04 else (.052 + .012 * d if s < 0 else .0); y = max(y, .008 if s > 0 else pad(x, z) + .004); row.append((x, y, z, w))
        P.append(row)
    Y = np.array([[p[1] for p in r] for r in P])
    for _ in range(2): Q = np.pad(Y, 1, mode="edge"); Y = np.maximum(Y, (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) / 4) # (it spans the hollows)
    add(skin([[M @ Vector((p[0], Y[j][i] + .007 + abs(p[3]) * 1.15, p[2])) for i, p in enumerate(r)] for j, r in enumerate(P)], plaidw_, (.40, .35, .26), thick=.006, flip=True))
    B = M @ T((.120, .0175, .365)) @ rot(0, .7, 0); add(la([(0, -.066), (.010, -.066), (.0165, -.060), (.0170, -.050), (.0105, -.036), (.0085, 0), (.0105, .034), (.0175, .050), (.0165, .061), (.009, .067), (0, .067)], (0, 0, 0), gut_, (.50, .43, .31), 18, B @ Matrix.Rotation(PI / 2, 4, "Z")))
def runner():
    """A rag runner before the kitchen: trodden grey down its middle, rucked up at one end, its ends knotted."""
    x0, x1, z0, z1 = 2.700, 3.255, -4.930, -3.380; nu, nv = 16, 90; P = []
    for j in range(nv + 1):
        v = j / nv; z = lerp(z0, z1, v); row = []; k = z + 3.86
        for i in range(nu + 1): u = i / nu; e = min(u, 1 - u) * .555; x = lerp(x0, x1, u) + .018 * math.sin(z * 2.1) + .006 * nz(z * 9, u); y = .0085 + .0012 * nz(u * 9, z * 9, 3) + .026 * math.exp(-((k - .05 * (u - .5)) / .030) ** 2) * (.35 + .65 * u) + .013 * math.exp(-((k - .115 + .08 * u) / .026) ** 2) * u + .010 * clamp(1 - e / .03) ** 2 * abs(nz(z * 4, u > .5)) ; row.append(Vector((x, FLOOR + y, z)))
        P.append(row)
    add(skin(P, rag_, (.25, .22, .17), thick=.0100, flip=True))
    for s, r in ((-1, P[0]), (1, P[-1])):
        for i in range(0, nu + 1):
            for q in (0, 1): p = r[i] + Vector((.012 * q, -.003, 0)); l = rnd(.03, .055); add(tu(curve([p, p + Vector((rnd(-.006, .006), -.002, s * l * .5)), Vector((p.x + rnd(-.014, .014), FLOOR + .0028, p.z + s * l))], 3), .0025, lace_, shade((.36, .31, .23)), 5))

# ======== (6) small life ====================================================
def small():
    q = random.Random(12); u = q.uniform
    # crumbs by the cup on the low table, a crust; a pencil that rolled away; bark and ash before the hearth
    for k in range(34): x, z = 2.13 + q.gauss(0, .055), -6.745 + q.gauss(0, .045); r = u(.0008, .0028); add(blob((x, .4825 + r * .4, z), (r, r * .7, r * u(.7, 1.3)), rawo_, shade((.46, .29, .13), .3), .5, k, 1))
    add(blob((2.112, .4900, -6.700), (.021, .0085, .013), rawo_, (.40, .23, .095), .45, 5, 3))
    d = Vector((math.cos(.9), 0, math.sin(.9))); add_pencil = T((-2.700, FLOOR + .0036, -5.060)) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4(); pencil(add_pencil, .148, (.42, .22, .030), False)
    for k in range(58): # (flakes of bark and splinters)
        side = k % 5 == 0; x, z = (u(1.35, 2.35), u(-7.93, -7.70)) if side else (u(-.75, 1.10), -7.985 + abs(q.gauss(0, .075))); 
        if -.62 < x < .02 and z > -7.93: continue
        y = FLOOR + .0008 + (.013 if z > -7.80 else 0); r = u(.004, .017); n = q.randint(5, 8); O = T((x, y, z)) @ Matrix.Rotation(u(0, 6), 4, "Y") @ Matrix.Rotation(u(-.12, .12), 4, "X"); L = [(r * u(.7, 1.2) * math.cos(TAU * i / n), r * u(.25, .55) * math.sin(TAU * i / n)) for i in range(n)]; add(skin([[O @ Vector((a * m_, y_, b * m_)) for a, b in L] for m_, y_ in ((1, 0), (.95, .0022), (0, .0034))], bark_ if q.random() < .6 else rawo_, shade((.15, .10, .066) if q.random() < .7 else PALE, .25), ring=True, flip=True, soft=False))
    for k in range(26): x, z, r = u(-.35, .62), -7.978 + abs(q.gauss(0, .040)), u(.0015, .0045); add(blob((x, FLOOR + r * .3, z), (r * 1.4, r * .5, r), felt_, shade((.33, .32, .30) if k % 3 else (.03, .028, .026), .2), .5, k, 1))
    # where the stool is drawn back from the desk: pale strokes in the boards, two and two
    for k, (x, z, a, l) in enumerate(((-3.10, -4.60, .10, .40), (-3.12, -4.30, .06, .44), (-3.07, -4.585, .16, .27), (-3.14, -4.315, .00, .30), (-2.98, -4.44, .30, .20))):
        L = [Vector((x + t * l * math.cos(a) , FLOOR + .0005, z + t * l * math.sin(a) + .03 * t * t * (1 if k % 2 else -1))) for t in np.linspace(0, 1, 18)]; add(skin([[p + Vector((0, 0, s * .0022 * (1 - abs(2 * i / 17 - 1) ** 3) * (.6 + .6 * abs(nz(i * .7, k))))) for s in (-1, 0, 1)] for i, p in enumerate(L)], rawo_, (.33, .215, .125), flip=True))
    # a cobweb in the corner over the desk, grey with dust, and what fell into it
    c = Vector((-4.040, 2.700, -2.560)); WEB = (.40, .38, .34); A = [c + Vector(p) for p in ((.0, .15, .0), (.23, .10, -.004), (.29, -.03, -.002), (.0, -.20, -.0), (.004, -.09, -.23), (.002, .08, -.25))]; h = c + Vector((.075, -.005, -.075))
    for p in A: add(tu(curve([h, h.lerp(p, .5) + Vector((0, -.008, 0)), p], 4), .00075, lace_, WEB, 4))
    for r in (.22, .36, .50, .64, .80): S = [h.lerp(p, r * u(.93, 1.05)) for p in A]; [add(tu([a, a.lerp(b, .5) + (h - a) * .07 + Vector((0, -.012 * r, 0)), b], .00055, lace_, WEB, 4)) for a, b in zip(S, S[1:] + S[:1])]
    add(blob(h.lerp(A[4], .5), (.0045, .003, .003), blk_, (.05, .045, .04), .4, 3, 1))
    # herbs drying from the beam by the kitchen, each bunch on its string from a nail
    for k, (z, dx, l, c1, big) in enumerate(((-3.62, .02, .34, (.150, .165, .085), 1.0), (-3.86, -.02, .42, (.185, .150, .075), .9), (-4.10, .01, .30, (.120, .135, .080), 1.1), (-4.36, -.01, .38, (.21, .125, .115), .85))):
        top = Vector((2.2 + dx, 3.226, z)); tie = top - Vector((0, l, 0)); add(tu(curve([top + Vector((0, .010, 0)), top - Vector((.004, l * .5, 0)), tie], 4), .0018, lace_, (.36, .28, .16), 5)); add(la([(.0016, -.012), (.0016, .014), (0, .015)], top, iron_, IRON, 7)); add(torus(tie - Vector((0, .012, 0)), .0105, .0030, lace_, (.36, .28, .16), 14, 6))
        for i in range(15):
            a, t = i * 2.4, math.sqrt((i + .5) / 15) * .28; d = Vector((math.cos(a) * t, -1, math.sin(a) * t)).normalized(); s = Vector((math.cos(a), 0, math.sin(a))); L = u(.20, .32) * big; p0 = tie + Vector((s.x * .006, .045 * u(.6, 1.2), s.z * .006)); Q = curve([p0, tie + s * .005 - Vector((0, .012, 0)), tie + d * L * .5 + s * .010, tie + d * L + s * .004], 4); add(tu(Q, .0014, rawo_, shade((.19, .15, .08), .2), 4))
            for j in range(9): # (leaves, curled as they dried)
                f = .40 + .60 * j / 8; p = Q[min(len(Q) - 1, int(f * (len(Q) - 1)))]; w = (Matrix.Rotation(u(0, TAU), 3, "Y") @ Vector((1, u(-1.3, .1), 0))).normalized(); e = w.cross(Vector((0, 1, 0))).normalized(); ll = u(.022, .042) * big; ww = ll * u(.20, .34); up = w.cross(e)
                add(skin([[p + w * ll * v + e * ww * x * math.sin(PI * clamp(v * .93 + .05)) + up * (ww * .55 * x * x + ll * .22 * v * v) for x in (-1, 0, 1)] for v in (0, .3, .62, 1)], duck_, shade(tuple(v * 1.5 for v in c1), .30)))

GROUPS = dict(a=[door, hearthside, board, deskthings], b=[shelves, trunk, crate, basket, dogbed, runner, small])
def wall(x0, x1, y0, y1, z0, z1, m): return put(K.box("w", x0, x1, y0, y1, z0, z1, None, 0), m, (.30, .20, .12))
def seen(p, n):
    """What looks at the wall, the floor or into itself gets little of the sheet."""
    if p[0] < -4.052 + .045 and -6.15 < p[2] < -5.6 and .87 < p[1] < 1.8 and n[0] > .5: return .8 if p[0] < -4.0398 or p[1] > 1.16 and (abs(p[2] + 5.875) > .238 or abs(p[1] - 1.5) > .297) else 1.9 # (what is written; the cork behind it)
    if 3.57 < p[0] < 3.94 and -5.46 < p[2] < -5.14 and p[1] < .43: return .10 if abs(n[0]) > .6 and abs(p[0] - 3.755) < .168 and p[1] < .27 else .5 if abs(n[0]) > .6 else 1.0 # (sleeve against sleeve)
    if p[0] < -3.55 and -6.2 < p[2] < -5.6 and .478 < p[1] < .700 and abs(n[1]) > .6: return .12 # (fold upon fold)
    if -4.05 < p[0] < -3.6 and -6.25 < p[2] < -5.5 and p[1] < .60 and (abs(n[1]) > .7 and p[1] < .464 or n[0] < -.7): return .08 # (inside the trunk, and its back)
    if -4.05 < p[0] < -3.6 and -6.24 < p[2] < -5.5 and p[1] < .5: return .8
    if 2.2 < p[0] < 3.1 and -9 < p[2] < -8.1 and p[1] < .2: return .8 if p[1] > .03 else .2
    if p[1] > 2.05 and n[1] < -.75 and p[1] < 2.2: return 1.0 # (a shelf is seen from below)
    if n[1] < -.75: return .3
    if p[1] > 2.2 and .5 < p[0] < 3: return .6 # (the herbs)
    if 2.6 < p[0] < 3.35 and p[1] < .12 and p[2] > -5: return .72 # (the runner)
    if p[0] < -3.8 and n[0] < -.6: return .3
    if p[2] > -2.75 and n[2] > .7: return .35
    if 2.25 < p[0] < 2.8 and p[1] < 1 and p[2] > -3.1: return .7 # (laces)
    return 1.0
def one(name, L):
    """As K.join(), for pieces that are plain meshes already (many hundreds of them)."""
    bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in L]; C.view_layer.objects.active = L[0]; bpy.ops.object.join(); o = L[0]; o.name = name; return o
def fill(o):
    U = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2); return round(sum(abs(sum(U[a][0] * U[b][1] - U[b][0] * U[a][1] for a, b in zip(p.loop_indices, list(p.loop_indices[1:]) + [p.loop_indices[0]]))) / 2 for p in o.data.polygons), 3)
def laid(name):
    """All of it one shape on one sheet: what is seen in patches of its own, crumbs, threads and leaves in small cells along the top."""
    big, bits = [], []
    for o in things: A = sum(p.area for p in o.data.polygons); o["area"] = A; (bits if A < .0020 or (o.get("thin") and A < .02) else big).append(o)
    bits.sort(key=lambda o: -o["area"]); x = y = 0.0; row = 0.0
    for o in bits: # (a cell for each, both its sides in it, as large as it is looked at)
        k = 6 if o["area"] < .00004 else max(9, min(44, math.sqrt(o["area"]) * 420)); k = k / 2048; V = np.array([v.co for v in o.data.vertices]); lo, hi = V.min(0), V.max(0); a, b = np.argsort(lo - hi)[:2]; e = max(1e-6, hi[a] - lo[a]), max(1e-6, hi[b] - lo[b])
        if x + k > 1: x, y, row = 0.0, y + row, 0.0
        u = o.data.uv_layers.new(name="uv"); I = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", I); m_ = 1.2 / 2048; U = np.stack([x + m_ + (V[I][:, a] - lo[a]) / e[0] * (k - 2 * m_), y + m_ + (V[I][:, b] - lo[b]) / e[1] * (k - 2 * m_)], 1).astype(np.float32); u.data.foreach_set("uv", U.ravel()); x += k; row = max(row, k)
    if os.environ.get("AREAS"): print(sorted(((round(sum(p.area * seen(o.data.vertices[p.vertices[0]].co, p.normal) ** 2 for p in o.data.polygons), 3), o.data.materials[0].name, tuple(round(v, 2) for v in o.data.vertices[0].co)) for o in big), reverse=True)[:16], flush=True)
    if os.environ.get("DIAG"): one(name, big); bpy.ops.wm.save_as_mainfile(filepath=K.OUT + "/diag.blend", copy=True); sys.exit()
    strip = y + row; print(len(big), "pieces,", len(bits), "bits in", round(strip, 3), "of the sheet", flush=True); o = one(name, big); K.layout(o, lambda m, q: seen((m[0], m[1], m[2]), (q[0], q[1], q[2])), margin=.0005, at=SIZE); L = o.data.uv_layers[0].data; was = np.empty(len(L) * 2, np.float32); L.foreach_get("uv", was); full = fill(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=.0004, margin_method="FRACTION"); bpy.ops.object.mode_set(mode="OBJECT"); fill(o) < full and o.data.uv_layers[0].data.foreach_set("uv", was); print("full to", fill(o), flush=True); u = o.data.uv_layers[0].data; U = np.empty(len(u) * 2, np.float32); u.foreach_get("uv", U); U = U.reshape(-1, 2); U[:, 1] = strip + U[:, 1] * (1 - strip); u.foreach_set("uv", U.ravel()); o.data.uv_layers[0].name = "uv"
    o = one(name, [o] + bits) if bits else o; o.data.transform(TURNED); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(40)); K.mod(o, "WEIGHTED_NORMAL", keep_sharp=True); o = K.real(o); print(name, K.tris(o), "triangles", flush=True); return o
PXL = int(os.environ.get("PXL", 480))
def look():
    things.extend(HOLD and [put(o, jam_, (.5, .5, .5)) for o in HOLD] if os.environ.get('GLASS') else [])
    o = K.join("look", things, 40); o.data.transform(TURNED); print("triangles", K.tris(o), flush=True)
    for q in ((-4.4, 4.4, 0, FLOOR, -9.4, -2.2), (-4.4, 4.4, 0, 3, -2.546, -2.3), (-4.4, WL, 0, 3, -3.5, -2.3), (-4.4, -4.053, 0, 3, -9, -3.5), (4.039, 4.4, 0, 3, -9, -2.3), (-4.04, -3.36, .72, DESK, -5.3, -3.6), (-1.16, 1.16, 0, .303, -9, -8.0), (-1.16, 1.16, 1.394, 1.565, -9, -8.252), (-1, 1, 1, 1.4, -9, -8.483), (1.34, 3.29, .73, SILL[0], SILL[1], -2.3)): w = wall(*q, ash_); w.data.transform(TURNED)
    from PIL import Image
    V = [((-2.6, 3.7, 1.55), (-4.0, 2.93, 1.40), 40), ((-3.1, 2.75, 1.55), (-4.0, 2.90, 1.40), 40), ((1.75, 4.6, 1.5), (1.95, 2.75, .45), 34), ((1.35, 3.6, .75), (1.68, 2.8, .17), 40), ((2.3, 3.7, 1.35), (2.45, 2.7, .75), 34), ((3.3, 3.5, 1.2), (2.7, 2.75, .6), 34), ((.2, 6.9, 1.35), (0, 8.25, 1.2), 30), ((.3, 7.3, 1.0), (.55, 8.15, .33), 45), ((-.2, 7.4, .9), (-.53, 8.25, .4), 45), ((1.0, 7.0, 1.2), (1.5, 8.0, .15), 42), ((-3.1, 5.85, 1.5), (-4.05, 5.87, 1.42), 38), ((-3.0, 5.6, 1.25), (-3.6, 5.2, .82), 45), ((-3.2, 4.0, 1.1), (-3.8, 3.74, .88), 55), ((-3.05, 4.75, 1.0), (-3.42, 4.68, .79), 60), ((-3.05, 4.1, 1.0), (-3.42, 4.02, .79), 60), ((2.6, 6.2, 1.9), (4.0, 6.1, 2.24), 40), ((2.6, 6.9, 1.9), (4.0, 7.15, 2.24), 40), ((-3.1, 5.7, 1.9), (-4.0, 5.78, 2.19), 50), ((2.2, 5.5, 1.5), (4.0, 6.7, 2.1), 30), ((-2.6, 5.5, 1.35), (-3.85, 5.87, .42), 45), ((2.75, 4.35, 1.2), (3.5, 5.3, .2), 42), ((2.4, 7.3, 1.2), (2.69, 8.5, .1), 42), ((1.9, 3.2, 1.6), (2.95, 4.2, .05), 32), ((.4, 6.9, .9), (.5, 7.95, .06), 45), ((.9, 5.0, 2.0), (2.2, 4.0, 2.8), 50)]; I = []
    for i in [int(k) for k in os.environ.get("V", "0,1,2,3,4,5").split(",")]: e, a, l = V[i]; f = f"{K.OUT}/lv{i}.png"; K.look(f, e, a, l, (PXL, PXL), sun=(-.1, .5, .75), samples=4); I.append(Image.open(f).convert("RGB"))
    n = min(3, len(I)); w = Image.new("RGB", (PXL * n, PXL * -(-len(I) // n))); [w.paste(q, (i % n * PXL, i // n * PXL)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/lived-look.jpg", quality=86); sys.exit()
for p in "" if PART[0] == "-" else PART: # (-a: only packs what is baked)
    things.clear()
    for f in GROUPS[p]:
        if not ONLY or f.__name__ in ONLY: f(); print(f.__name__, len(things), round(time.time() - T0), "s", flush=True)
    if SIZE == 0: look()
    n = "lived" if p == "a" else "lived-b"; o = laid(n); print("laid out", round(time.time() - T0), "s", flush=True); K.sheet(o, n, SIZE); o.name = o.data.name = n; print("baked", round(time.time() - T0), "s", flush=True)
    for a in ("g", "st", "t", "metal"): o.data.attributes.remove(o.data.attributes[a])
    if HOLD: q = K.join("glass-lived", HOLD, 180); q.data.transform(TURNED); q.name = q.data.name = "glass-lived"
    bpy.ops.wm.save_as_mainfile(filepath=f"{K.OUT}/{n}.blend", check_existing=False, copy=True)
PHONE = int(os.environ.get("PHONE", 0))
def filled(f):
    """What is empty on a sheet takes the colour of what lies next to it: no dark seams when it is made small, and a smaller file."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; A = np.asarray(Image.open(f)); void = (A[..., :3].max(-1) == 0)
    if void.mean() < .02: return
    L = [(A.astype(np.float32) * ~void[..., None], (~void).astype(np.float32))]
    while L[-1][1].shape[0] > 1: c, w = L[-1]; h = c.shape[0] // 2; c, w = c.reshape(h, 2, h, 2, -1).sum((1, 3)), w.reshape(h, 2, h, 2).sum((1, 3)); q = np.maximum(w, 1); L.append((c / q[..., None], np.minimum(w, 1)))
    up = L[-1][0]
    for c, w in L[-2::-1]: up = np.where(w[..., None] > 0, c, up.repeat(2, 0).repeat(2, 1))
    Image.fromarray(np.clip(up + .5, 0, 255).astype(np.uint8)).save(f, compress_level=1); print(os.path.basename(f), "filled", round(float(void.mean()), 3), flush=True)
# ---- both shapes into one file, their sheets packed ----
have = [n for n in ("lived", "lived-b") if os.path.exists(f"{K.OUT}/{n}.blend")]; objs = []
for q in list(D.objects): D.objects.remove(q)
for q in list(D.materials) + list(D.meshes): (D.materials if isinstance(q, bpy.types.Material) else D.meshes).remove(q)
for n in have:
    with D.libraries.load(f"{K.OUT}/{n}.blend") as (src, dst): dst.objects = [q for q in src.objects if q in (n, "glass-lived")]
    for o in dst.objects:
        C.scene.collection.objects.link(o); objs.append(o)
        if o.name.startswith("glass"): o.data.materials.clear(); o.data.materials.append(D.materials.new("lived-glass")); o.data.uv_layers or o.data.uv_layers.new(name="uv")
        else: o.name = n; o.data.materials[0].name = n
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[1])
ZONES = [f"at:{q}" for q in ("lived,2.53,-2.88,.36,.27", "lived-b,2.2,-3.99,.62,.2")] # (what is all cords and withes may lose more)
QC, QN = (int(q) for q in os.environ.get("Q", "30,20").split(",")); K.save_shares("lived", objs, *(f"{n}={os.environ.get('SHARE', '.10,.092').split(',')[n != 'lived']}" for n in have), *ZONES, "slip=.0015", "most=.0022", "bits=14,8,12"); [filled(f"{K.OUT}/{n}.png") for n in have]; K.packs({n: (min(SIZE, 4096), min(SIZE, PHONE or (1600 if n == "lived" else 1536)), 768) for n in have if "g" not in PART and (n == ("lived" if "a" in PART else "lived-b") or "ab" in PART)}, (150, 140), (QC, QN)); print("done", round(time.time() - T0), "s", flush=True)
