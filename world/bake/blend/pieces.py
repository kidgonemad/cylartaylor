# What the things of his corner share (desk.py, player.py): a piece keeps its own
# coordinates, tint and grain while it is put in its place, and wears a scan
# worn by one rule. Everything is written in the PAGE's axes (x, y up, z to the
# lake); TURNED makes them Blender's at the very end of each group.
import kit as K, math, bpy, bmesh, random
import numpy as np
from kit import D, C, Vector, Matrix
PI = math.pi; R = random.Random(41); rnd = R.uniform; T = Matrix.Translation; TURNED = Matrix.Rotation(PI / 2, 4, "X")
def rot(rx=0, ry=0, rz=0): return Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X")

# ---- a piece: its shape, what it is made of, the way its grain runs (a), its tint; it keeps its own coordinates ----
def put(o, m, tint=(1, 1, 1), a=0, M=None, metal=0, turned=0, st=None):
    o = K.real(o); me = o.data; me.materials.clear(); me.materials.append(m)
    for p in me.polygons: p.material_index = 0
    n = len(me.loops); G = np.zeros((n, 3), np.float32); S = np.zeros((n, 3), np.float32); du, dv = rnd(0, 9), rnd(0, 9); b, c = [k for k in range(3) if k != a]
    for p in me.polygons:
        q = [abs(k) for k in p.normal]; d = q.index(max(q)); f = p.center; A0 = math.atan2(f[c], f[b])
        for l in p.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co
            if turned and d != a: A = math.atan2(v[c], v[b]) - A0; G[l] = (v[a] + du, (A0 + (A + PI) % (2 * PI) - PI) * turned + dv, 0)
            elif d == a: G[l] = (v[b] * .35 + du, v[c] + dv, 0)
            else: G[l] = (v[a] + du, v[b if d == c else c] + dv, 0)
            if st: S[l] = st(v, p.normal)
    for name, V in (("g", G), ("st", S), ("t", np.tile(np.array(tint, np.float32), (n, 1)))): me.attributes.new(name, "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", V.ravel())
    me.attributes.new("metal", "INT", "FACE").data.foreach_set("value", [metal] * len(me.polygons))
    if M is not None: me.transform(M)
    return o
def bx(c, s, m, tint=(1, 1, 1), a=0, b=.002, r=(0, 0, 0), seg=2, **k):
    """A block: its middle, its size, its rounding, its turn."""
    return put(K.box("b", -s[0] / 2, s[0] / 2, -s[1] / 2, s[1] / 2, -s[2] / 2, s[2] / 2, None, b, seg), m, tint, a, T(c) @ rot(*r), **k)
def tu(P, r, m, tint=(1, 1, 1), n=8, **k): return put(K.tube("t", P, r, None, n), m, tint, 1, **k)
def la(prof, at, m, tint=(1, 1, 1), n=32, M=None, wood=0, axis="y", **k): return put(K.lathe("l", prof, None, n, axis), m, tint, "xyz".index(axis), T(at) @ (M or Matrix()), turned=wood, **k)
def torus(at, A, r, m, tint=(1, 1, 1), n=32, k=8, sx=1, sz=1, flat=1, M=None, wrinkle=0, **q):
    V = []
    for i in range(n):
        a = 2 * PI * i / n
        for j in range(k): b = 2 * PI * j / k; w = r * (1 + wrinkle * math.sin(a * 23 + 2 * math.sin(a * 5))); V.append(((A + w * math.cos(b)) * math.cos(a) * sx, w * math.sin(b) * flat, (A + w * math.cos(b)) * math.sin(a) * sz))
    o = K.mesh("o", V, [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(n) for j in range(k)]); K.fix(o); return put(o, m, tint, 1, T(at) @ (M or Matrix()), **q)
def curve(P, n=6):
    """A soft line through points."""
    P = [Vector(p) for p in P]; Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for k in range(n): t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]
def screw(at, r, axis, tint=(.62, .52, .36), h=.0012):
    M = {"y": Matrix(), "x": Matrix.Rotation(-PI / 2, 4, "Z"), "z": Matrix.Rotation(PI / 2, 4, "X")}[axis]; t = rnd(0, 3)
    return [la([(0, 0), (r, 0), (r * .92, h * .7), (r * .5, h * 1.15), (0, h * 1.25)], at, metal_, tint, 12, M, metal=1), put(K.box("s", -r * .8, r * .8, h * 1.1, h * 1.34, -r * .13, r * .13), dark_, (.03, .025, .02), M=T(at) @ M @ Matrix.Rotation(t, 4, "Y"))]

# ---- what things are made of ----
def mean_way(im):
    """A scan's middle colour, and whether its grain runs up the picture."""
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::2, ::2, :3]; g = a.mean(2); return np.power(a, 2.2).mean((0, 1)), np.abs(np.diff(g, axis=1)).mean() > np.abs(np.diff(g, axis=0)).mean()
def stuff(name, scan=None, size=1.0, sat=.6, deep=1.0, rough=.5, rvar=.18, wear=.5, bare=(.5, .36, .22), dirt=.6, relief=.0006, edge=.003, dust=0, hook=None, bump=None):
    """tint (attribute t) times a scan's own pattern; paler where it is rubbed, darker where it is shut in."""
    g = K.G(name); geo = g.n("NewGeometry"); g.pos = geo.outputs["Position"]; at = lambda n: g.n("Attribute", attribute_name=n).outputs["Vector"]; g.g, g.st = at("g"), at("st"); tint = at("t"); g.sep = lambda v: g.n("SeparateXYZ", {0: v}).outputs
    bev = g.n("Bevel", {"Radius": edge}, samples=5); near = g.ramp(g.math("SUBTRACT", 1.0, g.n("VectorMath", {0: geo.outputs["Normal"], 1: bev.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), .006, .13)
    shut = g.math("SUBTRACT", 1.0, g.n("AmbientOcclusion", {"Distance": .05}, samples=8).outputs["AO"])
    g.big, g.mid, g.fine = big, mid, fine = g.noise(.5, 5), g.noise(.06, 5, seed=1), g.noise(.004, 3, seed=2); grey = lambda v: g.n("CombineColor", {0: v, 1: v, 2: v}).outputs[0]; g.grey = grey
    c = tint; h = g.math("MULTIPLY", fine, .00006); r = g.math("ADD", rough - rvar / 2, g.math("MULTIPLY", mid, rvar))
    if scan:
        u = K.scan(scan); avg, up = mean_way(u["c"]); lum = float(avg.mean()); v = g.n("Mapping", {"Vector": g.g, "Scale": (1 / size,) * 3, "Rotation": (0, 0, PI / 2 if up else 0)}).outputs[0]
        def tex(k): q = g.n("TexImage", {"Vector": v}); q.image = u[k]; return q.outputs[0]
        p = g.n("VectorMath", {0: tex("c"), 1: tuple(1 / (lum * (1 - sat) + float(k) * sat + 1e-4) for k in avg)}, operation="MULTIPLY").outputs[0]; p = g.n("VectorMath", {0: g.n("VectorMath", {0: p, 1: (1, 1, 1)}, operation="SUBTRACT").outputs[0], 1: (deep,) * 3, 2: (1, 1, 1)}, operation="MULTIPLY_ADD").outputs[0]
        c = g.n("VectorMath", {0: c, 1: p}, operation="MULTIPLY").outputs[0]
        if "h" in u: h = g.math("ADD", h, g.math("MULTIPLY", tex("h"), relief))
        if "r" in u: r = g.math("ADD", r, g.math("MULTIPLY", g.math("SUBTRACT", tex("r"), .5), .3))
    c = g.mix(1.0, c, grey(g.math("ADD", .68, g.math("ADD", g.math("MULTIPLY", big, .34), g.math("MULTIPLY", mid, .3)))), "MULTIPLY")
    rub = g.math("MULTIPLY", g.math("MULTIPLY", near, g.ramp(g.math("ADD", mid, g.math("MULTIPLY", fine, .3)), .44, .72)), wear, clamp=True); c = g.mix(rub, c, (*bare, 1)); r = g.math("ADD", r, g.math("MULTIPLY", rub, .12)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", rub, .0003))
    if hook: c, r, h = hook(g, c, r, h)
    d = g.math("MULTIPLY", g.ramp(g.math("ADD", shut, g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .5)), .25, .85), dirt); c = g.mix(d, c, g.mix(1.0, c, (.34, .26, .19, 1), "MULTIPLY")); r = g.math("ADD", r, g.math("MULTIPLY", d, .22))
    if dust: # (lies on what faces up, thicker where nobody wipes)
        f = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.sep(geo.outputs["Normal"])[2], .6, .98), g.math("ADD", g.ramp(shut, .05, .5), g.math("MULTIPLY", mid, .5))), dust, clamp=True); c = g.mix(f, c, (.30, .25, .19, 1)); r = g.math("ADD", r, g.math("MULTIPLY", f, .4))
    c = g.mix(1.0, c, grey(g.math("SUBTRACT", 1.0, g.math("MULTIPLY", shut, .45))), "MULTIPLY")
    nn = g.n("Bump", {"Strength": 1.0, "Distance": 1.0, "Height": h, "Normal": bev.outputs[0]}); b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": g.math("MAXIMUM", g.math("MINIMUM", r, 1.0), .1), "Normal": nn.outputs[0]}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m
def grain_bump(k, depth, way="F1", dark=.0):
    def f(g, c, r, h):
        v = g.n("TexVoronoi", {"Vector": g.n("VectorMath", {0: g.g, 1: (k, k, k)}, operation="MULTIPLY").outputs[0], "Scale": 1.0}).outputs[0]; q = g.ramp(v, .15, .75); return g.mix(g.math("MULTIPLY", q, dark), c, (.012, .01, .008, 1)), r, g.math("SUBTRACT", h, g.math("MULTIPLY", q, depth))
    return f
def weave(p, depth, two=None):
    """Threads over and under, some of a second colour."""
    def f(g, c, r, h):
        x, y, _ = g.sep(g.g); X, Y = (g.math("MULTIPLY", q, PI / p) for q in (x, y)); a, b = (g.math("ABSOLUTE", g.math("SINE", q)) for q in (X, Y)); ov = g.math("GREATER_THAN", g.math("MULTIPLY", g.math("SINE", g.math("ADD", X, 0)), g.math("SINE", Y)), 0.0)
        t = g.math("ADD", g.math("MULTIPLY", a, ov), g.math("MULTIPLY", b, g.math("SUBTRACT", 1.0, ov)))
        if two: c = g.mix(g.math("MULTIPLY", ov, .8), c, (*two, 1)); st = g.math("GREATER_THAN", g.math("SINE", g.math("MULTIPLY", x, 2 * PI / .021)), .93); c = g.mix(g.math("MULTIPLY", st, .7), c, (.42, .26, .08, 1))
        return g.mix(1.0, c, g.grey(g.math("ADD", .42, g.math("MULTIPLY", t, .62))), "MULTIPLY"), r, g.math("ADD", h, g.math("MULTIPLY", t, depth))
    return f
def shade(c, k=.12): f = 1 + rnd(-k, k); return tuple(v * f * (1 + rnd(-k, k) * .25) for v in c)
