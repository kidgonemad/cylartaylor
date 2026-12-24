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
def blob(at, r, m, tint, rough=.25, seed=0, n=2, M=None, foot=None):
    """A lump, uneven; foot: cut flat there."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=n, radius=1); o = C.object
    for v in o.data.vertices:
        q = v.co.copy(); k = 1 + rough * (N.noise(q * 1.3 + Vector((seed * 3.7, 0, 1))) + .5 * N.noise(q * 3.1 + Vector((seed, 5, 1)))); v.co = Vector((q.x * r[0] * k, q.y * r[1] * k, q.z * r[2] * k))
        if foot is not None and v.co.y < foot: v.co.y = foot
    o.data.shade_smooth(); return put(o, m, tint, 1, T(at) @ (M or Matrix()))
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
rub_ = stuff("rub", None, rough=.55, wear=.4, bare=(.13, .125, .115), dirt=.6, edge=.002, hook=rubbed); snow_ = stuff("snow", None, rough=.75, wear=0, dirt=.12, hook=snowy); wet_ = stuff("wet", None, rough=.1, wear=0, dirt=0, hook=wet); gut_ = stuff("gut", None, rough=.5, wear=.3, bare=(.62, .52, .36), dirt=.7, edge=.001); lace_ = stuff("lace", None, rough=.9, wear=.2, dirt=.6, edge=.001)
IRON, BRASS, OLD, ASH = (.045, .042, .040), (.42, .29, .11), (.215, .135, .078), (.40, .275, .155)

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
    add(skin([[pt(a, b, TAU * k / n) for k in range(n)] for a, b in ((.0893, .0015), (.0918, .003), (.0908, .014), (.0890, .026), (.0866, .0275))], strap_, (.045, .030, .020), ring=True, flip=True))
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
        P = [[Vector((clamp(x + a * k * (1 + .32 * nz(math.cos(t) * .9, math.sin(t) * .9, s)) * math.cos(t), x0 + .012, x1 - .012), FLOOR + .0044 + (.0010 if k < .93 else 0), clamp(z + b * k * (1 + .32 * nz(math.cos(t) * .9 + 4, math.sin(t) * .9, s)) * math.sin(t), z0 + .012, z1 - .012))) for t in [TAU * i / 40 for i in range(40)]] for k in (1, .96, .9, .5, .0)]; add(skin(P, wet_, (.105, .108, .106), ring=True, flip=True))
    for k in range(26): r = rnd(.004, .016); add(blob((rnd(x0 + .04, x1 - .04), FLOOR + .0040, rnd(z0 + .03, z0 + .11)), (r, r * .6, r * rnd(.7, 1.2)), snow_, (.62, .66, .72), .5, k, 1 if r < .009 else 2, foot=0))
    for x, z, a, b, s in ((1.52, -3.125, .060, .030, 7), (1.665, -3.21, .022, .016, 8), (1.30, -3.03, .018, .024, 9)): # what ran and dripped beside it
        add(skin([[Vector((x + a * k * (1 + .4 * nz(math.cos(t) * .9, math.sin(t) * .9, s)) * math.cos(t), FLOOR + (.0011 if k < .95 else .0002), z + b * k * (1 + .4 * nz(math.cos(t) + 4, math.sin(t) * .9, s)) * math.sin(t))) for t in [TAU * i / 32 for i in range(32)]] for k in (1, .94, .8, .0)], wet_, (.095, .066, .042), ring=True, flip=True))
SILL = (.852, -2.734) # (the window's board: its top, its front edge)
def snowshoe(x, turn, m, foot):
    """Bent ash, laced with rawhide, its harness of worn leather; stands on its tail against the window's board."""
    ln = .92; tilt = math.atan2(foot + SILL[1] * 0, .8); M = T((x, FLOOR + .004, SILL[1] - foot)) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Rotation(math.atan2(foot - .012, SILL[0] - FLOOR), 4, "X")
    prof = [(0, .010), (.10, .014), (.19, .045), (.30, .088), (.44, .116), (.58, .125), (.70, .121), (.80, .102), (.87, .070), (.91, .034), (.925, .0)]
    wd = lambda y: max(0, next((lerp(a[1], b[1], (y - a[0]) / (b[0] - a[0])) for a, b in zip(prof, prof[1:]) if a[0] <= y <= b[0]), 0)); toe = lambda y: .055 * clamp((y - .72) / .2) ** 2
    H = [Vector((w, y, -toe(y))) for y, w in [spline([(q[0], q[1]) for q in prof], i / 34) for i in range(35)]]; L = H + [Vector((-p.x, p.y, p.z)) for p in H[::-1][1:]]; add(tu([M @ p for p in L], .0088, ash_, ASH, 10))
    for y, w in ((.655, .0), (.335, .0)): q = wd(y) - .002; add(put(K.box("c", -q, q, y - .011, y + .011, -.0055, .0055, None, .0025, 2), ash_, ASH, 0, M @ T((0, 0, -toe(y)))))
    def run(a, b, s, r=.0016): # (a cord from rim to rim, over and under)
        add(tu([M @ (Vector((lerp(a[0], b[0], k), lerp(a[1], b[1], k), -toe(lerp(a[1], b[1], k)) + s * .0022 * math.cos(k * PI * 9)))) for k in [i / 10 for i in range(11)]], r, gut_, shade((.50, .40, .25)), 5))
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
    add(skin([[Vector((x + .11 * k * (1 + .5 * nz(math.cos(t) * 1.4, math.sin(t) * 1.4, 21)) * math.cos(t), FLOOR + (.0011 if k < .95 else .0002), SILL[1] - foot - .01 + .05 * k * (1 + .6 * nz(math.cos(t) + 4, math.sin(t) * 1.4, 20)) * math.sin(t))) for t in [TAU * i / 40 for i in range(40)]] for k in (1, .94, .8, .0)], wet_, (.095, .066, .042), ring=True, flip=True))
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

GROUPS = dict(a=[door], b=[])
def wall(x0, x1, y0, y1, z0, z1, m): return put(K.box("w", x0, x1, y0, y1, z0, z1, None, 0), m, (.30, .20, .12))
def seen(p, n):
    """What looks at the wall, the floor or into itself gets little of the sheet."""
    if n[1] < -.75: return .3
    if p[0] < -3.8 and n[0] < -.6: return .3
    if p[2] > -2.75 and n[2] > .7: return .35
    return 1.0
PXL = int(os.environ.get("PXL", 480))
def look():
    o = K.join("look", things, 40); o.data.transform(TURNED); print("triangles", K.tris(o), flush=True)
    for q in ((-4.4, 4.4, 0, FLOOR, -9.4, -2.2), (-4.4, 4.4, 0, 3, -2.546, -2.3), (-4.4, WL, 0, 3, -9, -2.3), (1.34, 3.29, .73, SILL[0], SILL[1], -2.3)): w = wall(*q, ash_); w.data.transform(TURNED)
    from PIL import Image
    V = [((-2.6, 3.7, 1.55), (-4.0, 2.93, 1.40), 40), ((-3.1, 2.75, 1.55), (-4.0, 2.90, 1.40), 40), ((1.75, 4.6, 1.5), (1.95, 2.75, .45), 34), ((1.35, 3.6, .75), (1.68, 2.8, .17), 40), ((2.3, 3.7, 1.35), (2.45, 2.7, .75), 34), ((3.3, 3.5, 1.2), (2.7, 2.75, .6), 34)]; I = []
    for i in [int(k) for k in os.environ.get("V", "0,1,2,3,4,5").split(",")]: e, a, l = V[i]; f = f"{K.OUT}/lv{i}.png"; K.look(f, e, a, l, (PXL, PXL), sun=(-.1, .5, .75), samples=4); I.append(Image.open(f).convert("RGB"))
    n = min(3, len(I)); w = Image.new("RGB", (PXL * n, PXL * -(-len(I) // n))); [w.paste(q, (i % n * PXL, i // n * PXL)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/lived-look.jpg", quality=86); sys.exit()
for p in "" if PART[0] == "-" else PART: # (-a: only packs what is baked)
    things.clear()
    for f in GROUPS[p]:
        if not ONLY or f.__name__ in ONLY: f(); print(f.__name__, len(things), round(time.time() - T0), "s", flush=True)
    if SIZE == 0: look()
    n = "lived" if p == "a" else "lived-b"; o = K.join(n, things, 40); o.data.transform(TURNED); print(n, K.tris(o), "triangles", round(time.time() - T0), "s", flush=True)
    K.layout(o, lambda m, q: seen((m[0], m[2], -m[1]), (q[0], q[2], -q[1])), at=SIZE); print("laid out", round(time.time() - T0), "s", flush=True); K.sheet(o, n, SIZE); o.name = o.data.name = n; print("baked", round(time.time() - T0), "s", flush=True)
    for a in ("g", "st", "t", "metal"): o.data.attributes.remove(o.data.attributes[a])
    bpy.ops.wm.save_as_mainfile(filepath=f"{K.OUT}/{n}.blend", check_existing=False, copy=True)
# ---- both shapes into one file, their sheets packed ----
have = [n for n in ("lived", "lived-b") if os.path.exists(f"{K.OUT}/{n}.blend")]; objs = []
for q in list(D.objects): D.objects.remove(q)
for q in list(D.materials) + list(D.meshes): (D.materials if isinstance(q, bpy.types.Material) else D.meshes).remove(q)
for n in have:
    with D.libraries.load(f"{K.OUT}/{n}.blend") as (src, dst): dst.objects = [n]
    o = dst.objects[0]; C.scene.collection.objects.link(o); o.name = n; objs.append(o); o.data.materials[0].name = n
K.save_shares("lived", objs, *(f"{n}={os.environ.get('SHARE', '.24')}" for n in have), "slip=.0016"); K.packs({n: (min(SIZE, 4096), min(SIZE, 2048), 1024) for n in have if n == ("lived" if "a" in PART else "lived-b") or "ab" in PART}, (150, 140), (105, 110)); print("done", round(time.time() - T0), "s", flush=True)
