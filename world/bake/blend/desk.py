# His corner of the room: the record shelf with some four hundred records, the
# changer's body on it, the plant, the frames round the covers, the desk with
# laptop, notebook and headphones, the lamps' bodies, the small amp.
# models/desk.glb, three sheets: desk-wood, desk-records, desk-things (bare
# metal shares the last). What moves, glows or is tapped stays in house.js.
#   python desk.py [sheet size, 0: only look] [samples] [which: wood,records,things]
# Everything here is written in the PAGE's axes (x, y up, z to the lake) and
# turned into Blender's at the very end of each group.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, random
import numpy as np
from kit import D, C, Vector, Matrix
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
WHICH = (sys.argv[3] if len(sys.argv) > 3 else "wood,records,things").split(",")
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
def spot(g, x, z): # (how far from a place in the room, seen from above)
    p = g.n("VectorMath", {0: g.pos, 1: (x, -z, 0)}, operation="SUBTRACT").outputs[0]; return g.n("VectorMath", {0: g.n("VectorMath", {0: p, 1: (1, 1, 0)}, operation="MULTIPLY").outputs[0]}, operation="LENGTH").outputs["Value"]
def used(g, c, r, h):
    """The marks of use: rings from cups, ink, scratches every way, dents."""
    y = g.sep(g.pos)[2]
    for x, z, rr, hh, k in ((-3.47, -4.78, .041, .785, .7), (-3.45, -4.70, .041, .785, .45), (-3.87, -4.08, .036, .785, .6), (-2.72, -8.76, .043, .8775, .7), (-2.24, -8.73, .04, .8775, .5)):
        d = g.math("ABSOLUTE", g.math("SUBTRACT", spot(g, x, z), rr)); f = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(d, .0032, .0012), g.ramp(g.mid, .36, .6)), g.math("MULTIPLY", g.ramp(y, hh - .003, hh - .002), k)); c = g.mix(f, c, g.mix(1.0, c, (.30, .22, .16, 1), "MULTIPLY"))
    for x, z, rr in ((-3.42, -4.17, .035), (-3.40, -4.06, .014), (-3.50, -4.13, .009), (-3.80, -3.86, .02)): # ink
        f = g.math("MULTIPLY", g.ramp(g.math("ADD", spot(g, x, z), g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .11)), rr, rr * .72), g.ramp(y, .782, .783)); c = g.mix(g.math("MULTIPLY", f, .8), c, (.022, .024, .045, 1))
    s = g.noise(.012, 2, (1, .05, 1), seed=5); s2 = g.noise(.011, 2, (.06, 1, 1), seed=6); s = g.math("MULTIPLY", g.math("MAXIMUM", g.ramp(s, .70, .74), g.ramp(s2, .71, .75)), g.ramp(g.big, .4, .6)); c = g.mix(g.math("MULTIPLY", s, .35), c, (.55, .38, .22, 1))
    v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 17.0}).outputs[0]; h = g.math("SUBTRACT", g.math("SUBTRACT", h, g.math("MULTIPLY", s, .00025)), g.math("MULTIPLY", g.ramp(v, .16, .02), .0009))
    return c, r, h
W1 = dict(rough=.5, wear=.6, dirt=.75, dust=.35)
def ringed(g, c, r, h):
    """A sleeve's front: worn round by the record in it, foxed; a plain band and an unreadable line."""
    x, y, _ = g.sep(g.st); d = g.math("POWER", g.math("ADD", g.math("POWER", x, 2), g.math("POWER", g.math("ADD", y, .002), 2)), .5); f = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", d, .1475)), .0045, .001), g.ramp(g.mid, .38, .62)); c = g.mix(g.math("MULTIPLY", f, .6), c, (.62, .54, .42, 1))
    k = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", y, .118)), .0135, .0125), g.ramp(x, 5, 4)); c = g.mix(g.math("MULTIPLY", k, .72), c, (.60, .53, .40, 1)); return g.mix(g.math("MULTIPLY", g.ramp(g.fine, .66, .72), .3), c, (.25, .17, .1, 1)), r, h
def spine(g, c, r, h):
    """What stands on a spine: two lines of letters too small to read, some a stripe, some nothing; faded."""
    s, t, seed = g.sep(g.st); on = g.ramp(g.math("ABSOLUTE", t), .5, .49); lum = g.n("RGBToBW", {0: c}).outputs[0]; ink = g.mix(g.ramp(lum, .10, .16), (.55, .47, .33, 1), (.05, .04, .04, 1))
    cell = lambda k, off: g.math("FLOOR", g.math("ADD", g.math("MULTIPLY", s, k), off)); wn = lambda a, b: g.n("TexWhiteNoise", {"Vector": g.n("CombineXYZ", {0: a, 1: b, 2: seed})}).outputs[0]
    glyph = g.math("MULTIPLY", g.ramp(wn(cell(420, 0), g.math("FLOOR", g.math("MULTIPLY", t, 9))), .38, .42), g.ramp(wn(cell(84, .3), 91.0), .24, .26)); s0 = g.math("MULTIPLY", wn(5.0, 5.0), .08)
    row = lambda a, b: g.math("MULTIPLY", g.ramp(g.math("ADD", s, s0), a, a + .002), g.ramp(g.math("ADD", s, s0), b, b - .002)); run = g.math("MAXIMUM", row(.74, .97), row(.36, .62)); f = g.math("MULTIPLY", g.math("MULTIPLY", glyph, run), g.ramp(g.math("ABSOLUTE", t), .23, .21))
    f = g.math("MULTIPLY", g.math("MULTIPLY", f, on), g.ramp(wn(1.0, 1.0), .80, .79)); band = g.math("MULTIPLY", g.math("MULTIPLY", row(.10, .15), on), g.ramp(wn(2.0, 2.0), .70, .71)); f = g.math("MULTIPLY", g.math("MAXIMUM", f, band), g.math("ADD", .3, g.math("MULTIPLY", g.mid, 1.0)), clamp=True)
    return g.mix(f, c, ink), r, h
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
def strobe(g, c, r, h):
    """The rim's dots: three rows, a little closer from row to row."""
    p = g.sep(g.n("VectorMath", {0: g.pos, 1: (-3.15, 8.86, .992)}, operation="SUBTRACT").outputs[0]); a = g.math("ADD", g.math("DIVIDE", g.math("ARCTAN2", p[1], p[0]), 2 * PI), .5); f = 0.0
    for k, (n, y) in enumerate(((180, .0032), (188, .0066), (196, .0100))):
        u = g.math("SUBTRACT", g.math("FRACT", g.math("MULTIPLY", a, n)), .5); u = g.math("MULTIPLY", u, 2 * PI * .153 / n); w = g.math("SUBTRACT", p[2], y); f = g.math("MAXIMUM", f, g.ramp(g.math("POWER", g.math("ADD", g.math("POWER", u, 2), g.math("POWER", w, 2)), .5), .00145, .00105))
    return g.mix(g.math("MULTIPLY", f, .9), c, (.72, .69, .62, 1)), r, h
def veins(g, c, r, h):
    u, v, _ = g.sep(g.st); a = g.math("ABSOLUTE", v); m = g.ramp(a, .055, .02); s = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", g.math("SUBTRACT", u, g.math("MULTIPLY", a, .16)), 42))), .22, .04), .35)
    f = g.math("MAXIMUM", m, s); e = g.math("MULTIPLY", g.ramp(g.math("ADD", a, g.math("MULTIPLY", g.mid, .3)), 1.02, 1.2), .6); c = g.mix(g.math("MULTIPLY", f, .5), c, (.21, .28, .09, 1)); return g.mix(e, c, (.24, .15, .05, 1)), r, g.math("SUBTRACT", h, g.math("MULTIPLY", f, .0005))
def lime(g, c, r, h):
    y = g.sep(g.pos)[2]; q = g.math("ADD", g.math("MULTIPLY", g.mid, .6), g.math("MULTIPLY", g.big, .5)); f = g.math("MULTIPLY", g.ramp(q, .5, .68), g.math("ADD", .45, g.math("MULTIPLY", g.ramp(y, .93, .885), .5))); return g.mix(f, c, (.52, .46, .38, 1)), g.math("ADD", r, .1), g.math("ADD", h, g.math("MULTIPLY", f, .0002))
def letters(g, c, r, h):
    x, y, seed = g.sep(g.st); q = lambda v, o: g.math("FLOOR", g.math("MULTIPLY", v, 900)); wn = g.n("TexWhiteNoise", {"Vector": g.n("CombineXYZ", {0: q(x, 0), 1: q(y, 0), 2: seed})}).outputs[0]
    f = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("ADD", x, .0022)), .0022, .0019), g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", y, .0025)), .0019, .0016)), g.ramp(wn, .42, .46)); return g.mix(g.math("MULTIPLY", f, .75), c, (.45, .45, .43, 1)), r, h
wood_ = stuff("wood", "fine_grained_wood", .9, deep=1.1, hook=used, **W1); old_ = stuff("old", "wood_table_worn", 1.1, sat=.8, deep=1.0, hook=used, relief=.0012, **{**W1, "rough": .46}); walnut_ = stuff("walnut", "black_walnut_veneer_01", .6, deep=1.1, rough=.36, wear=.5, dirt=.7, edge=.002, dust=.25)
paper_ = stuff("paper", None, rough=.85, wear=.1, bare=(.6, .5, .38), edge=.001, dirt=.5); card_ = stuff("card", None, rough=.55, wear=.95, bare=(.52, .43, .31), edge=.0018, dirt=.55, hook=spine, dust=.4); face_ = stuff("face", None, rough=.45, wear=.95, bare=(.55, .46, .34), edge=.003, dirt=.5, hook=ringed)
plastic_ = stuff("plastic", None, rough=.42, wear=.35, bare=(.2, .19, .17), edge=.0012, dirt=.5, dust=.35); key_ = stuff("key", None, rough=.5, wear=.3, bare=(.1, .1, .1), edge=.001, dirt=.6, hook=letters); dark_ = stuff("dark", None, rough=.85, wear=0, dirt=.3, dust=.2); alu_ = stuff("alu", None, rough=.36, rvar=.1, wear=.5, bare=(.6, .6, .6), edge=.001, dirt=.4)
metal_ = stuff("metal", None, rough=.32, rvar=.3, wear=.7, bare=(.85, .74, .55), edge=.0015, dirt=.9, dust=.12); platter_ = stuff("platter", None, rough=.35, wear=.2, dirt=.4, hook=strobe, bare=(.6, .6, .58))
leather_ = stuff("leather", "brown_leather", .35, sat=.3, deep=.9, rough=.48, wear=.55, bare=(.30, .19, .11), relief=.0008, edge=.002, dust=.2); tolex_ = stuff("tolex", None, rough=.55, wear=.8, bare=(.26, .2, .13), edge=.004, dirt=.5, dust=.4, hook=grain_bump(620, .0005, dark=.35)); grille_ = stuff("grille", None, rough=.8, wear=.2, dirt=.5, hook=weave(.0024, .0005, (.055, .036, .02)))
cloth_ = stuff("cloth", None, rough=.95, wear=.2, dirt=.4, hook=weave(.0011, .0002)); pot_ = stuff("pot", None, rough=.85, wear=.5, bare=(.62, .40, .27), dirt=.5, hook=lime); soil_ = stuff("soil", None, rough=.95, wear=0, dirt=.6, hook=grain_bump(260, .003, dark=.5)); leaf_ = stuff("leaf", None, rough=.34, wear=0, dirt=.3, dust=.3, edge=.0005, hook=veins)
BRASS, STEEL, IRON = (.60, .41, .17), (.52, .50, .46), (.14, .125, .11)
wood, recs, things = [], [], []

# ---- the shelf: x -3.55..-1.75, z -9.05..-8.67, on the floor at .06, its top at .878 ----
SX0, SX1, SM = -3.55, -1.75, -2.65; OAK = (.27, .135, .06)
def shade(c, k=.12): f = 1 + rnd(-k, k); return tuple(v * f * (1 + rnd(-k, k) * .25) for v in c)
def shelf():
    P = wood
    for z0, z1, dy in ((-9.05, -8.859, 0), (-8.858, -8.664, .0005)): P.append(bx((SM, .8600 - dy, (z0 + z1) / 2), (1.856, .035, z1 - z0), wood_, shade(OAK), 0, .0035))
    for x in (SX0, SX1): # each side of two boards, foot cut out, pegs
        for z0, z1 in ((-9.048, -8.872), (-8.871, -8.672)): P.append(bx((x, .4515, (z0 + z1) / 2), (.035, .782, z1 - z0), wood_, shade(OAK), 1, .003))
        s = 1 if x == SX1 else -1
        for y in (.08, .47):
            for z in (-8.96, -8.76): P += [bx((x + s * .021, y, z), (.02, .024, .055), wood_, shade((.22, .105, .046)), 0, .003), bx((x + s * .0318, y, z), (.0015, .024, .006), wood_, (.4, .22, .1), 2, .0004, (.06, 0, 0))]
    P.append(bx((SM, .4515, -8.853), (.032, .782, .350), wood_, shade(OAK), 1, .003))
    for a, b in ((SX0, SM), (SM, SX1)):
        for y in (.08, .47): P.append(bx(((a + b) / 2, y, -8.856), (.87, .034, .352), wood_, shade(OAK), 0, .003, (0, 0, rnd(-.0008, .0008))))
    for k in range(9): P.append(bx((SX0 + .12 + k * .195, .452, -9.039 + rnd(-.001, .001)), (.1925, .776, .010), wood_, shade((.16, .078, .036), .2), 1, .002, seg=1))
    for x in (SX0, SM, SX1): # plugs over the screws
        for z in (-8.98, -8.74): P.append(la([(0, 0), (.0065, 0), (.006, .0006), (0, .0008)], (x + rnd(-.002, .002), .8773, z), wood_, shade((.36, .19, .09)), 14))

# ---- the records ----
INKS = [(.50, .43, .31), (.56, .50, .40), (.44, .36, .24), (.60, .55, .46), (.030, .028, .027), (.045, .040, .036), (.022, .022, .026), (.25, .055, .032), (.30, .085, .04), (.035, .085, .13), (.06, .13, .19), (.05, .09, .05), (.13, .15, .07), (.33, .17, .05), (.42, .27, .08), (.12, .055, .08), (.17, .16, .15), (.10, .065, .045), (.28, .12, .10), (.16, .22, .22)]
def record(x, y, w, h, z, lean=0.0, yaw=0.0, whole=False):
    c = rnd(.0004, .0035); k = rnd(.0004, .003); e = min(.0011, w * .3); L = [(0, k), (.006, 0), (h - .007, 0), (h, c)]; V = []; F = []; dep = .314 if whole else .05
    if w > .0045 and R.random() < .07: prof = lambda q: [(0, -dep), (0, -q), (.0007, -q), (.0009, -.007 - q), (w - .0009, -.007 - q), (w - .0007, -q), (w, -q), (w, -dep)] # (put in the wrong way round: its open side)
    else: prof = lambda q: [(0, -dep), (0, -e - q), (e * .9, -q), (w - e * .9, -q), (w, -e - q), (w, -dep)]
    for yy, q in L: V += [(a, yy, b) for a, b in prof(q)]
    n = len(V) // 4; F = [(i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j) for i in range(3) for j in range(n - 1)] + [tuple(range(3 * n, 4 * n))]
    if not whole: V += [(0, h, -.2), (w, h, -.2)]; F.append((3 * n, 4 * n - 1, len(V) - 1, len(V) - 2)[::-1])
    o = K.mesh("r", V, F); s = rnd(0, 50); q = R.random(); col = INKS[int(q * q ** .2 * len(INKS)) % len(INKS)] if R.random() < .75 else R.choice(INKS)
    M = T((x, y, z)) @ Matrix.Rotation(lean, 4, "Z") @ T((w / 2, 0, -.15)) @ Matrix.Rotation(yaw, 4, "Y") @ T((-w / 2, 0, .15)); recs.append(put(o, card_, shade(col, .15), 1, M, st=lambda v, n: (v.y / h, v.x / w - .5 if n.z > .3 else 9, s)))
def cell(x0, x1, y, full, lean, front=0):
    x = x0 + .002; stop = x0 + (x1 - x0) * full; prev = .31
    while x < stop:
        w = R.choice([rnd(.0035, .006)] * 6 + [rnd(.006, .010)] * 3 + [rnd(.016, .03)]); w = min(w, max(.0035, x1 - .002 - x)); h = rnd(.309, .316) if R.random() < .93 else rnd(.262, .30); out = rnd(-.004, .004) + (rnd(.018, .05) if R.random() < .025 else 0)
        if x + w > x1 - .001: break
        record(x, y, w, h, -8.692 + out, 0, rnd(-.008, .008), out > .012 or h < .305 or prev < .305); prev = h; x += w + rnd(.0001, .0009)
    th = lean
    if lean:
        x += .3125 * math.sin(th)
        for k in range(R.randint(4, 6)):
            w = rnd(.004, .009); record(x, y + .0003, w, rnd(.311, .316), -8.692 + rnd(-.006, .006), th, rnd(-.01, .01), True); x += w / math.cos(th) + .0006; th += rnd(.004, .012); x += .31 * (math.sin(th) - math.sin(th - .008))
    return x
def sleeve(M, tint, t=.0045):
    # a sleeve lying or leaning with its face to the room: bent corners, a hair of the inner bag at its mouth
    b = K.box("s", -.157, .157, -.157, .157, -t, 0, None, 0); m = bmesh.new(); m.from_mesh(b.data); bmesh.ops.subdivide_edges(m, edges=m.edges, cuts=7, use_grid_fill=True)
    for v in m.verts: q = (abs(v.co.x) / .157 * abs(v.co.y) / .157) ** 9; v.co.z -= .004 * q * (1 + v.co.x * 5) - .0012 * math.sin(v.co.x * 14 + v.co.y * 9); v.co.x *= 1 - .008 * q; v.co.y *= 1 - .008 * q
    m.to_mesh(b.data); m.free(); K.mod(b, "BEVEL", width=.0008, segments=1, limit_method="ANGLE", angle_limit=1); return put(b, face_, tint, 0, M, st=lambda v, n: (v.x, v.y, 0) if n.z > .5 else (9, 9, 0))
def records():
    hi, lo = .4872, .0972; a, m0, m1, b = SX0 + .0185, SM - .017, SM + .017, SX1 - .0185
    cell(a, m0, lo, 1, 0); cell(m1, b, lo, .80, .13); cell(a, m0, hi, .84, .10); x = cell(m1, b, hi, .46, .12)
    # the last of them turned to the room, one before the other
    F = [(.045, .10, .13), (.36, .13, .05), (.50, .43, .30), (.10, .10, .09), (.22, .05, .035), (.12, .15, .08), (.45, .38, .27), (.07, .06, .06), (.30, .22, .10)]; cx = b - .160
    for k, f in enumerate(F): recs.append(sleeve(T((cx - .001 * k + rnd(-.0025, .0015), hi + .0005, -8.745 - k * .0062)) @ rot(-.17 + k * .003, 0, rnd(-.004, .004)) @ T((0, .157, 0)), shade(f)))
    # one lying on the top beside the changer, its record out
    recs.append(sleeve(T((-2.705, .8833, -8.842)) @ rot(-PI / 2, .13, 0), (.40, .19, .06)))

# ---- the changer: walnut case with mitred corners, cloth before its loudspeaker, a deck let in ----
def changer():
    global things
    x, z = -3.15, -8.86; cx, cz = -3.1, -8.86; w, d = .46, .35; y0, y1 = .8875, .9845; WAL = (.115, .052, .024)
    f = cz + d / 2; t = .016
    for s in (-1, 1): wood.append(bx((cx + s * (w / 2 - t / 2), (y0 + y1) / 2, cz), (t, y1 - y0, d), walnut_, shade(WAL), 2, .0035))
    wood.append(bx((cx, (y0 + y1) / 2, cz - d / 2 + t / 2), (w - 2 * t - .0004, y1 - y0 - .001, t), walnut_, shade(WAL), 0, .003)); wood.append(bx((cx, y0 + .008, f - t / 2), (w - 2 * t - .0004, .0155, t), walnut_, shade(WAL), 0, .0025)); wood.append(bx((cx, y1 - .0065, f - t / 2), (w - 2 * t - .0004, .0125, t), walnut_, shade(WAL), 0, .0025))
    wood.append(bx((cx + .128, (y0 + y1) / 2 + .0015, f - t / 2 - .001), (.012, .0685, t - .003), walnut_, shade(WAL), 1, .0015)); wood.append(bx((cx, y0 + .003, cz), (w - .02, .004, d - .02), walnut_, WAL, 0, .001))
    things.append(bx((cx - .044, .9375, f - .0105), (.334, .071, .004), grille_, (.33, .235, .12), 0, .001)); things.append(bx((cx + .172, .9375, f - .0085), (.078, .071, .003), alu_, (.42, .36, .25), 0, .001)) # the plate his two front knobs sit on
    for s, yy in ((-1, 0), (1, 0)): knob((cx + .172 + s * .0185, .938, f - .007), .0125, .017, "z", (.045, .03, .02), rnd(-2, 2))
    for sx in (-1, 1):
        for sz in (-1, 1): things.append(la([(0, 0), (.0125, 0), (.0145, .002), (.0145, .007), (.012, .0105), (0, .0105)], (cx + sx * .19, .8776, cz + sz * .135), dark_, (.018, .017, .016), 20))
    # deck plate with a rolled edge, four screws; the platter's well shows as a dark ring
    things.append(bx((cx, .9862, cz), (.428, .0055, .318), plastic_, (.115, .098, .078), 0, .0024, seg=3)); things += [q for sx in (-1, 1) for sz in (-1, 1) for q in screw((cx + sx * .203, .9888, cz + sz * .148), .0035, "y", STEEL)]
    things.append(la([(0, .9891), (.1565, .9891), (.1575, .9897), (.159, .9897), (.1595, .9888)], (x, 0, z), dark_, (.028, .024, .02), 72))
    things.append(la([(.02, .9905), (.1495, .9905), (.1528, .9922), (.1533, .9938), (.1533, 1.0030), (.1520, 1.0050), (.1490, 1.0056), (.02, 1.0050)], (x, 0, z), platter_, (.052, .05, .047), 96))
    things.append(la([(0, 1.0052), (.1475, 1.0052), (.148, 1.0058), (.1475, 1.0070), (.135, 1.0071), (.134, 1.0067), (.0525, 1.0067), (.0515, 1.0071), (.012, 1.0071), (0, 1.0071)], (x, 0, z), cloth_, (.05, .032, .024), 72))
    things.append(la([(.0036, 1.0), (.0036, 1.112), (.003, 1.116), (.0015, 1.1185), (0, 1.119)], (x, 0, z), metal_, STEEL, 12, metal=1)); things.append(la([(.0155, 1.0070), (.0155, 1.0078), (.011, 1.0086), (.0045, 1.0088)], (x, 0, z), metal_, STEEL, 24, metal=1))
    # what holds the waiting records level: post, bent arm, its foot
    px, pz = x - .13, z - .142; things.append(la([(.013, .988), (.013, .991), (.0095, .993), (.0085, 1.0), (.0062, 1.004), (.0062, 1.098), (.0085, 1.1), (.0085, 1.113), (.006, 1.1165), (0, 1.1175)], (px, 0, pz), metal_, STEEL, 20, metal=1))
    things.append(tu(curve([(px, 1.108, pz), (px + .045, 1.1165, pz + .05), (x - .03, 1.117, z - .032), (x, 1.1135, z)]), .0042, metal_, STEEL, 10, metal=1)); things.append(la([(.0045, 1.1055), (.0165, 1.106), (.018, 1.108), (.0175, 1.113), (.014, 1.1168), (.0045, 1.118)], (x, 0, z), plastic_, (.03, .025, .021), 28))
    # the tone arm's base and column (the arm itself turns: house.js), its clip
    ax, ay, az = -2.94, 1.05, -8.965; things.append(la([(0, .9885), (.0225, .9885), (.0235, .991), (.0225, .995), (.0185, .9975), (.0175, 1.011), (.0155, 1.0135), (0, 1.0135)], (ax, 0, az), plastic_, (.05, .043, .036), 32)); things.append(la([(.011, 1.0125), (.011, 1.034), (.0085, 1.036), (.0085, 1.0405), (0, 1.0412)], (ax, 0, az), metal_, STEEL, 24, metal=1))
    for s in (-1, 1): things.append(bx((ax + s * .0088, 1.047, az), (.003, .017, .011), metal_, STEEL, 1, .001, (0, .5, 0), metal=1))
    DD, LL = math.hypot(x - ax, z - az), .222; rest = math.acos((DD * DD + LL * LL - .187 ** 2) / (2 * DD * LL)); v = (Matrix.Rotation(-rest, 4, "Y") @ Vector((x - ax, 0, z - az))).normalized(); q = Vector((ax, 0, az)) + v * .13
    things.append(la([(.0085, .9888), (.0085, .991), (.0045, .993), (.004, 1.036), (0, 1.0365)], (q.x, 0, q.z), plastic_, (.045, .038, .032), 16)); side = Vector((-v.z, 0, v.x)); things.append(tu(curve([Vector((q.x, 1.050, q.z)) + side * .0078, Vector((q.x, 1.041, q.z)) + side * .0066, Vector((q.x, 1.0375, q.z)), Vector((q.x, 1.041, q.z)) - side * .0066, Vector((q.x, 1.050, q.z)) - side * .0078], 4), .0016, plastic_, (.045, .038, .032), 8))
    for k, c in enumerate(((.05, .043, .036), (.55, .47, .34))): knob((-2.925, .9885, z + .1 + k * .036), .0125, .014, "y", c, rnd(-1, 1))
    things.append(tu(curve([(-3.22, .93, -9.034), (-3.24, .905, -9.052), (-3.30, .884, -9.05), (-3.45, .882, -9.046), (-3.585, .8815, -9.05), (-3.60, .7, -9.052), (-3.62, .35, -9.05), (-3.66, .08, -9.045)]), .0028, dark_, (.05, .032, .02), 8))
def knob(at, r, h, axis, tint, turn=0, ring=True):
    M = T(at) @ {"y": Matrix(), "z": Matrix.Rotation(PI / 2, 4, "X"), "x": Matrix.Rotation(-PI / 2, 4, "Z")}[axis] @ Matrix.Rotation(turn, 4, "Y"); n = 40; V = []; L = [(1.12, 0), (1.12, .16), (1, .2), (.93, .86), (.84, 1), (.70, 1.0), (.66, .96)]
    for k in range(n):
        a = 2 * PI * k / n
        for i, (q, y) in enumerate(L): f = 1 - (.05 if k % 2 and 2 <= i <= 4 else 0); V.append((r * q * f * math.cos(a), h * y, r * q * f * math.sin(a)))
    V.append((0, h * .955, 0)); m = len(L); o = K.mesh("k", V, [(k * m + i, k * m + i + 1, (k + 1) % n * m + i + 1, (k + 1) % n * m + i) for k in range(n) for i in range(m - 1)] + [(k * m + m - 1, n * m, (k + 1) % n * m + m - 1) for k in range(n)]); K.fix(o); things.append(put(o, plastic_, tint, 1, M))
    pale = sum(tint) > .6; things.append(put(K.box("p", r * .15, r * .93, h * .94, h * 1.03, -r * .06, r * .06, None, r * .03, 1), plastic_, (.05, .04, .03) if pale else (.55, .48, .36), M=M))
    if ring: things.append(la([(r * .4, h * .955), (r * .6, h * .97), (r * .64, h * .99), (r * .69, h * .985)], (0, 0, 0), metal_, BRASS, 24, M, metal=1))

# ---- the plant ----
def plant():
    global things
    x, z, y = -2.05, -8.86, .8778; TER = (.40, .165, .085)
    things.append(la([(0, .004), (.02, .001), (.074, .001), (.084, .006), (.091, .017), (.0905, .0195), (.0875, .0195), (.081, .009), (.074, .006), (0, .006)], (x, y, z), pot_, TER, 48))
    things.append(la([(0, .006), (.056, .006), (.060, .0095), (.0765, .104), (.0775, .108), (.0845, .1085), (.0865, .112), (.0885, .140), (.0865, .1435), (.0825, .1435), (.0795, .140), (.077, .118), (0, .118)], (x, y, z), pot_, TER, 48))
    b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=16, y_segments=16, size=.0785)
    for v in list(b.verts):
        a, c = v.co.x / .0785, v.co.y / .0785; v.co = (a * math.sqrt(1 - c * c / 2) * .0785, .122 + .005 * math.sin(a * 5 + c * 3) + rnd(-.0022, .0022), -c * math.sqrt(1 - a * a / 2) * .0785)
    m = D.meshes.new("s"); b.to_mesh(m); b.free(); o = D.objects.new("soil", m); C.scene.collection.objects.link(o); things.append(put(o, soil_, (.055, .034, .02), 0, T((x, y, z))))
    for k in range(9): a = rnd(0, 6.3); q = rnd(.03, .07); s = rnd(.003, .006); things.append(la([(0, -s * .6), (s * .8, -s * .3), (s, 0), (s * .7, s * .5), (0, s * .6)], (x + q * math.cos(a), y + .127, z + q * math.sin(a)), pot_, shade((.36, .31, .25), .3), 7, rot(rnd(-.4, .4), 0, rnd(-.4, .4))))
    for sx, sz, H, bend, n in ((.012, .01, .40, (.05, .035), 11), (-.022, -.004, .30, (-.075, .03), 9), (.004, -.02, .22, (.03, -.01), 6), (-.005, .026, .17, (-.01, .06), 5)):
        P = [Vector((x + sx + bend[0] * t * t + .006 * math.sin(t * 7), y + .118 + H * t, z + sz + bend[1] * t * t)) for t in [k / 14 for k in range(15)]]; things.append(tu(P, .0042, leaf_, (.13, .085, .045), 8))
        for k in range(n):
            t = (k + 1.6) / (n + .8); i = min(13, int(t * 14)); p = P[i].lerp(P[i + 1], t * 14 - i); a = k * 2.4 + sx * 90; up = .25 + t * .95 + rnd(-.15, .15); L = (.105 + .05 * math.sin(PI * min(1, t * 1.15))) * rnd(.85, 1.1)
            if t > .95: up, L = 1.35, .06
            if p.z + math.sin(a) * L * math.cos(up) < -9.0: a = -a # (away from the wall)
            d = Vector((math.cos(a), 0, math.sin(a))); st = [p, p + d * .010 + Vector((0, .006, 0)), p + d * .022 + Vector((0, .010 + .008 * up, 0))]; things.append(tu(curve(st, 3), .0016, leaf_, (.16, .19, .06), 6)); leaf(st[-1], d, up, L, rnd(-.3, .3), shade((.040, .092, .032) if t < .85 else (.075, .145, .04), .22))
def leaf(at, d, up, L, roll, tint):
    N, W = 9, 6; wd = L * .245; V = []; curl = rnd(.7, 1.5)
    s = Vector((-d.z, 0, d.x)); X = []
    p = Vector(at); e = up
    for i in range(N + 1): X.append((p.copy(), e)); e -= curl * (.5 + i / N) / N * .9; p = p + (d * math.cos(e) + Vector((0, math.sin(e), 0))) * (L / N)
    for top in (1, 0):
        for i, (q, e) in enumerate(X):
            u = i / N; w = wd * max(.02, math.sin(PI * min(1, u ** .82)) ** .75) * (1 if u < .9 else 1.0); n = Vector((0, math.cos(e), 0)) - d * math.sin(e); ss = s * math.cos(roll) + n * math.sin(roll); nn = n * math.cos(roll) - s * math.sin(roll)
            for j in range(W + 1): v = j / W * 2 - 1; V.append(q + ss * (v * w * .97) + nn * (abs(v) ** 1.4 * w * .34 + .0018 * math.sin(u * 17 + v * 2 + L * 90) * abs(v) + (.0005 if top else 0)))
    n = (N + 1) * (W + 1); I = lambda t, i, j: (0 if t else n) + i * (W + 1) + j
    F = [(I(1, i, j), I(1, i, j + 1), I(1, i + 1, j + 1), I(1, i + 1, j)) for i in range(N) for j in range(W)] + [(I(0, i, j), I(0, i + 1, j), I(0, i + 1, j + 1), I(0, i, j + 1)) for i in range(N) for j in range(W)] + [f for i in range(N) for f in ((I(1, i, 0), I(1, i + 1, 0), I(0, i + 1, 0), I(0, i, 0)), (I(1, i, W), I(0, i, W), I(0, i + 1, W), I(1, i + 1, W)))]
    o = K.mesh("leaf", V, F); K.fix(o); i0 = {v.index: ((v.index % n) // (W + 1) / N, (v.index % n) % (W + 1) / W * 2 - 1) for v in o.data.vertices}; o = put(o, leaf_, tint)
    S = np.zeros((len(o.data.loops), 3), np.float32)
    for l in o.data.loops: S[l.index, :2] = i0[l.vertex_index]
    o.data.attributes["st"].data.foreach_set("vector", S.ravel()); things.append(o)

# ---- the covers' frames: four mitred sticks, a mount with a cut edge, a back; the pictures themselves are house.js's ----
PROF = [(.0165, -.0175), (.0165, .0125), (.0185, .0150), (.0225, .0156), (.0245, .0190), (.0300, .0222), (.0370, .0225), (.0415, .0195), (.0440, .0130), (.0440, -.0175)]
def frame(w, at, ry, tint, tall=0, lift=0):
    M = T(at) @ Matrix.Rotation(ry, 4, "Y"); n = len(PROF); wide = w; tall = tall or w
    for k in range(4):
        w, side = (wide, tall) if k % 2 == 0 else (tall, wide)
        g = .00025; V = [((s * (w / 2 + o - g)), side / 2 + o, d) for s in (-1, 1) for o, d in PROF]; o = K.mesh("f", V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]); K.fix(o); wood.append(put(o, walnut_, shade(tint, .18), 0, M @ Matrix.Rotation(k * PI / 2, 4, "Z")))
        V = [(s * (w / 2 + r), side / 2 + r, d + lift) for r, d in ((.0175, .0098), (.0012, .0098), (-.0018, .0052)) for s in (-1, 1)]
        recs.append(put(K.mesh("m", V, [(1, 0, 2, 3), (3, 2, 4, 5)]), paper_, (.56, .50, .40), 0, M @ Matrix.Rotation(k * PI / 2, 4, "Z")))
    # (no back: picture and mount hide it)
def frames():
    for x, t in ((-3.3, (.085, .040, .020)), (-2.65, (.095, .046, .022)), (-2.0, (.080, .037, .019))): frame(.52, (x, 1.75, -8.99), 0, t)
    for z in (-7.2, -6.5): frame(.42, (3.98, 1.72, z), -PI / 2, (.09, .042, .02))
    frame(1.5, (-4.0, 1.72, -7.05), PI / 2, (.10, .048, .023), .98, .002) # (the map)

# ---- the desk: x -4.04..-3.36, z -5.3..-3.6, its top at .785 ----
def desk():
    P = wood; TOP = (.235, .118, .055); LEG = (.150, .070, .033); x = -4.04
    for w in (.148, .131, .152, .118, .131): P.append(bx((x + w / 2, .7650 + rnd(-.0003, .0002), -4.45 + rnd(-.002, .002)), (w - .0008, .040, 1.70), old_, shade(TOP, .14), 2, .0035, (0, 0, rnd(-.0012, .0012)))); x += w
    for a in (-3.965, -3.435):
        for b in (-5.205, -3.695):
            P += [bx((a, .672, b), (.074, .146, .074), old_, LEG, 1, .004), bx((a, .185, b), (.074, .11, .074), old_, LEG, 1, .004)]
            P.append(la([(.026, .236), (.036, .243), (.0375, .252), (.034, .260), (.024, .268), (.0245, .276), (.031, .30), (.0365, .345), (.037, .385), (.033, .45), (.0265, .515), (.0235, .545), (.0245, .553), (.034, .560), (.0372, .569), (.036, .579), (.027, .586), (.026, .604)], (a, 0, b), old_, LEG, 28, wood=.035))
            P.append(la([(0, .0605), (.024, .0605), (.028, .066), (.0345, .085), (.0345, .102), (.029, .116), (.026, .122), (.026, .135)], (a, 0, b), old_, LEG, 28, wood=.035))
    y = .688; h = .112
    P.append(bx((-3.985, y, -4.45), (.022, h, 1.44), old_, shade(LEG), 2, .003))
    for b in (-5.215, -3.685): P.append(bx((-3.70, y, b), (.46, h, .022), old_, shade(LEG), 0, .003))
    z0, z1 = -4.80, -4.10; fx = -3.418
    for a, b in ((-5.17, z0), (z1, -3.73)): P.append(bx((fx, y, (a + b) / 2), (.024, h, b - a), old_, shade(LEG), 2, .003))
    P += [bx((fx, y - h / 2 + .008, -4.45), (.024, .016, .70), old_, shade(LEG), 2, .002), bx((fx, y + h / 2 - .005, -4.45), (.024, .010, .70), old_, shade(LEG), 2, .001), bx((fx + .004, y + .0035, -4.4485), (.022, .0795, .6945), old_, shade((.19, .092, .043)), 2, .004, (0, .004, 0)), bx((fx - .016, y, -4.45), (.006, .1, .72), old_, (.02, .012, .008), 2, .0005)]
    for z in (-4.63, -4.27): # cup pulls of iron, a keyhole between
        b = K.mesh("cup", [(-.040 + 0, 0, 0)], []) if False else None; V = []; n, m = 12, 6
        for i in range(n + 1):
            a = PI * i / n
            for j in range(m + 1): t = j / m * PI / 2; V.append((.020 * math.sin(t) * (.3 + .7 * math.sin(a)) + .001, .016 - .026 * math.sin(a) ** .0 * (1 - math.cos(t)) * .9 - (.0 if j else 0), -.042 * math.cos(a) * (1 - .12 * (1 - math.cos(t)))))
        o = K.mesh("pull", V, [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]); K.mod(o, "SOLIDIFY", thickness=.0016); things.append(put(o, metal_, IRON, 2, T((fx + .0152, y + .002, z)), metal=1)); things.append(bx((fx + .0157, y + .0185, z), (.0016, .008, .094), metal_, IRON, 2, .0007, metal=1))
        for s in (-1, 1): things.extend(screw((fx + .0164, y + .0188, z + s * .041), .0028, "x", IRON))
    things.append(put(K.plate("esc", [K.rounded([(-.008, -.016), (.008, -.016), (.010, .008), (0, .018), (-.010, .008)], .004, 3)], .0009, 0, None, .0004), metal_, BRASS, 1, T((fx + .0154, y + .003, -4.45)) @ Matrix.Rotation(PI / 2, 4, "Y"), metal=1)); things.append(bx((fx + .0165, y + .001, -4.45), (.0004, .009, .003), dark_, (.01, .008, .006), 1, .0001))
    for b in (-5.205, -3.695): P.append(bx((-3.70, .178, b), (.462, .052, .030), old_, shade(LEG), 0, .005))
    P.append(bx((-3.70, .178, -4.45), (.062, .028, 1.57), old_, shade((.19, .092, .043)), 2, .005))
    for s, b in ((-1, -5.205), (1, -3.695)): P.append(bx((-3.70, .181, b + s * .0245), (.012, .060, .013), old_, (.3, .16, .08), 1, .002, (s * -.06, .03, 0)))
    for a in (-3.965, -3.435): # pegs through the joints
        for b in (-5.205, -3.695):
            s = 1 if a > -3.7 else -1; P += [la([(0, 0), (.0055, 0), (.005, .0012), (0, .0016)], (a + s * .037, yy, b + d), old_, (.10, .046, .022), 10, Matrix.Rotation(-s * PI / 2, 4, "Z")) for yy, d in ((.71, .012), (.66, -.012), (.18, .0))]

# ---- on it: the laptop ----
def laptop():
    global things
    AL, y0, cz = (.40, .40, .405), .7868, -4.35; x0, x1 = -3.742, -3.500; mx = (x0 + x1) / 2; top = .8030
    # the lower half: a tray, the keys' well let into its top
    out = K.rounded([(x0, -.170), (x1, -.170), (x1, .170), (x0, .170)], .011, 4); well = K.rounded([(-3.7335, -.146), (-3.6245, -.146), (-3.6245, .146), (-3.7335, .146)], .003, 2)
    F = lambda o, y: T((0, y, cz)) @ Matrix.Rotation(PI / 2, 4, "X") # (plate(axis z) lies in x, -z)
    things.append(put(K.plate("base", [out], .0066, 0, None, .0022, "z"), alu_, AL, 0, F(0, y0 + .0068 + .0006))); things.append(put(K.plate("deck", [out, well], .0012, 0, None, .0005, "z"), alu_, AL, 0, F(0, top - .0012)))
    pad = K.rounded([(-3.604, -.052), (-3.521, -.052), (-3.521, .052), (-3.604, .052)], .003, 3); things.append(put(K.plate("pad", [pad], .0004, 0, None, .0002, "z"), alu_, (.33, .33, .335), 0, F(0, top + .0001))); things.append(put(K.plate("line", [K.inset(pad, -.0006)], .0002, 0, None, 0, "z"), dark_, (.03, .03, .03), 0, F(0, top - .0001)))
    things.append(bx((-3.679, .8008, cz), (.110, .0006, .294), plastic_, (.02, .02, .021), 0, .0001, seg=1))
    def key(x, z, w, d, k):
        o = K.box("k", -d / 2, d / 2, 0, .0024, -w / 2, w / 2, None, .0009, 2); m = o.data
        things.append(put(o, key_, shade((.021, .021, .023), .1), 0, T((x, .8012, z)), st=lambda v, n: (v.x, v.z, k) if n.y > .7 else (9, 9, 0)))
    rows = [(-3.7265, .0085, [1] * 14), (-3.7105, .0158, [1] * 13 + [1.6]), (-3.6918, .0158, [1.5] + [1] * 12 + [1.1]), (-3.6731, .0158, [1.8] + [1] * 11 + [1.8]), (-3.6544, .0158, [2.3] + [1] * 10 + [2.3]), (-3.6357, .0158, [1, 1, 1, 1.3, 5.4, 1.3, 1, 1, 1, 1])]
    for i, (x, d, W) in enumerate(rows): # (he sits at +x: the left end of a row is at +z)
        u = .2876 / sum(W); z = cz + .1438
        for j, w in enumerate(W): key(x, z - w * u / 2, w * u - .0028, d, i * 20 + j + 1 if w < 3 else 0); z -= w * u
    for z in (cz - .157, cz + .157): # the grilles beside the keys
        for i in range(9): things.append(la([(0, 0), (.0011, 0), (0, .0001)], (-3.725 + i * .012, top + .00005, z), dark_, (.03, .03, .03), 6))
    for s, L in ((1, ((-3.722, .0095, .0035), (-3.704, .009, .0028), (-3.688, .009, .0028), (-3.664, .0036, .0036))), (-1, ((-3.722, .013, .0052), (-3.698, .009, .0028), (-3.676, .0036, .0036)))):
        for x, w, h in L:
            zz = cz + s * .1700; things.append(bx((x, .7945, zz), (w + .0011, h + .0011, .0006), metal_, STEEL, 0, .0002, metal=1, seg=1)); things.append(bx((x, .7945, zz + s * .0002), (w, h, .0006), dark_, (.012, .012, .013), 0, .0002, seg=1))
    for a in (x0 + .018, x1 - .018):
        for b in (-.15, .15): things.append(la([(0, 0), (.0065, 0), (.007, .0008), (.007, .0024), (0, .0024)], (a, .7852, cz + b), dark_, (.018, .018, .018), 16))
    things.append(bx((x1 - .0006, top - .0006, cz), (.004, .0022, .040), dark_, (.10, .10, .10), 2, .0008)) # the thumb's notch
    # the lid: about the screen's own middle (house.js: turned a quarter, leaned back .25)
    M = T((-3.768, .902, cz)) @ Matrix.Rotation(.25, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "Y") # (x to the reader's right, y up it, z out of it)
    rr = lambda w, a, b, r: K.rounded([(-w, a), (w, a), (w, b), (-w, b)], r, 4); L = lambda n, loops, half, z, b: put(K.plate(n, loops, half, 0, None, b, "z"), {"lid": alu_, "gum": dark_}.get(n, plastic_), {"lid": AL, "gum": (.016, .016, .016)}.get(n, (.014, .014, .015)), 0, M @ T((0, 0, z)))
    things.append(L("lid", [rr(.170, -.1105, .1145, .010)], .0029, -.0043, .0014)); things.append(L("bezel", [rr(.1675, -.108, .112, .008), rr(.1535, -.0985, .0985, .002)], .0011, -.0004, .0003)); things.append(L("gum", [rr(.1688, -.1092, .1133, .009), rr(.1672, -.1077, .1117, .008)], .0012, .0001, .0005))
    things.append(put(K.lathe("eye", [(0, 0), (.0016, 0), (0, .0002)], None, 10, "z"), dark_, (.05, .05, .07), 0, M @ T((0, .1055, .0008))))
    q = M @ Vector((0, -.1105, -.0042))
    for z in (-.105, .105): things.append(put(K.lathe("hinge", [(0, -.034), (.0040, -.034), (.0046, -.033), (.0046, .033), (.0040, .034), (0, .034)], None, 16, "z"), alu_, (.12, .12, .125), 2, T((q.x + .0012, q.y - .0002, cz + z))))

# ---- the notebook's covers and leaves, the pencil (the two written pages are house.js's) ----
def notebook():
    global things
    B = Matrix(((0, -1, 0, 0), (0, 0, 1, 0), (-1, 0, 0, 0), (0, 0, 0, 1))); M = Matrix.Rotation(0, 4, "Y") @ T((-3.57, .786, -3.93)) @ Matrix.Rotation(.17, 4, "Y") @ B
    for s in (-1, 1): things.append(put(K.box("cover", *sorted((s * .004, s * .157)), -.111, .111, 0, .0026, None, .0011, 2), leather_, (.075, .028, .018), 0, M))
    things.append(put(K.box("back", -.0065, .0065, -.111, .111, -.0003, .0022, None, .001, 2), leather_, (.065, .024, .016), 1, M))
    for s in (-1, 1): # leaves, each a little short of the next, swelling from the spine; the under ones curl
        for k in range(9):
            f = k / 8; V = []; N = 12; ex = rnd(-.0012, .0012); ey = rnd(-.0008, .0008); y1 = .104 - (0 if k == 8 else 0)
            for i in range(N + 1):
                u = .1475 * i / N; e = (u - .032) / .05; up = .006 + .0085 * math.exp(-e * e) * min(1, u / .014) if i else .0035; zz = .0030 + (up - .0012 - .0030) * (f * .93 + .03) + (1 - f) * .0
                for yy in (-y1 + ey, y1 + ey): V.append((s * (u + .001 + ex * i / N), yy, zz))
            o = K.mesh("leaf", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(N)]); K.mod(o, "SOLIDIFY", thickness=.00032, offset=0); recs.append(put(o, paper_, shade((.60, .52, .38), .06), 0, M))
    things.append(put(K.tube("ribbon", curve([(.001, .11, .0095), (.002, .117, .006), (.004, .126, .0008), (.012, .150, .0004), (.009, .172, .0004)]), .0011, None, 6), cloth_, (.28, .03, .025), 1, M))
    a, b = Vector((.028, .055, .0165)), Vector((.112, -.075, .0125)); d = (b - a).normalized(); Q = M @ T(a) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4(); H = lambda p, m, t, n, **k: things.append(put(K.lathe("p", p, None, n), m, t, 1, Q, **k))
    H([(.0036, .0195), (.0038, .021), (.0038, .137)], plastic_, (.46, .20, .025), 6); H([(.0010, .0048), (.0036, .0197)], paper_, (.50, .32, .17), 12); H([(0, 0), (.0004, .0006), (.0011, .005)], dark_, (.03, .03, .032), 8); H([(.0039, .1365), (.0041, .1375), (.0037, .139), (.0041, .1405), (.0037, .142), (.0041, .1435), (.0039, .1465)], metal_, (.5, .44, .3), 16, metal=1); H([(.0036, .146), (.0036, .152), (.0028, .1545), (0, .155)], dark_, (.36, .13, .10), 12)
    for k in range(5): a = rnd(0, 6); things.append(put(K.box("crumb", 0, .0022, 0, .0007, 0, .0008, None, 0), dark_, (.3, .11, .09), M=T((-3.47 + rnd(-.03, .03), .7853, -3.90 + rnd(-.05, .05))) @ Matrix.Rotation(a, 4, "Y")))

# ---- the headphones, laid down on their backs, their coiled lead run to the laptop ----
def phones():
    global things
    hx, hz, y = -3.64, -4.76, .7855; BLK = (.022, .021, .020)
    for s in (-1, 1):
        c = (hx + s * .080, y, hz + .004); E = Matrix.Rotation(s * .10, 4, "Z")
        things.append(la([(0, 0), (.024, 0), (.0265, .0012), (.028, .0035), (.0345, .0045), (.0405, .0085), (.0425, .0130), (.0425, .0185), (.0405, .0210), (0, .0210)], c, plastic_, BLK, 44)); things.append(la([(.0425, .0132), (.0433, .0138), (.0433, .0158), (.0425, .0164)], c, metal_, STEEL, 44, metal=1))
        things.append(torus((c[0], y + .0285, c[2]), .0305, .0118, leather_, (.036, .026, .020), 56, 12, 1, .97, .82, wrinkle=.035)); things.append(torus((c[0], y + .0212, c[2]), .0385, .0022, leather_, (.03, .022, .017), 44, 6)); things.append(la([(0, .0222), (.021, .0228), (.024, .0215)], c, cloth_, (.03, .028, .026), 24))
        # the yoke: a bent rod to both sides of the cup, a slider with its notches, the joint
        Y = [(c[0] + math.cos(a) * .0455, y + .0135, c[2] + math.sin(a) * .0455) for a in [PI + k * PI / 14 for k in range(15)]]; things.append(tu(Y, .0021, metal_, STEEL, 8, metal=1))
        for q in (Y[0], Y[-1]): things.append(la([(0, -.004), (.0035, -.004), (.0042, -.003), (.0042, .003), (.0035, .004), (0, .004)], q, plastic_, BLK, 16, axis="x"))
        things.append(bx((c[0] - s * .003, y + .0135, c[2] - .052), (.016, .012, .017), plastic_, BLK, 0, .003, (0, s * .3, 0)))
    arc = lambda r, y0, n=36, a0=.52: [(hx + r * math.cos(a), y0, hz - r * 1.22 * math.sin(a)) for a in [a0 + (PI - 2 * a0) * k / n for k in range(n + 1)]]
    def strip(P, w, t, m, tint, fat=0, **k): # (a band on its edge: w up, t thick, fuller in its middle)
        V = []; n = len(P); q = 8; pr = [(math.cos(2 * PI * j / q + PI / 8), math.sin(2 * PI * j / q + PI / 8)) for j in range(q)]
        for i, p in enumerate(P):
            a, b = Vector(P[max(0, i - 1)]), Vector(P[min(n - 1, i + 1)]); d = (b - a).normalized(); o = Vector((d.z, 0, -d.x)); f = 1 + fat * math.sin(PI * i / (n - 1)) + (.04 * math.sin(i * 2.1) if fat else 0)
            for u, v in pr: su = math.copysign(abs(u) ** .5, u); V.append(Vector(p) + o * (su * t / 2 * f) + Vector((0, math.copysign(abs(v) ** .5, v) * w / 2, 0)))
        o = K.mesh("strip", V, [(i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j) for i in range(n - 1) for j in range(q)] + [tuple(range(q)), tuple(range((n - 1) * q, n * q))]); K.fix(o); things.append(put(o, m, tint, 0, **k))
    strip(arc(.0905, y + .0135), .017, .0017, metal_, STEEL, metal=1); strip(arc(.0872, y + .0135, 30, .8), .025, .007, leather_, (.045, .030, .022), .45); strip(arc(.0925, y + .0135, 30, .95), .024, .003, leather_, (.045, .030, .022))
    things.append(tu(curve([(hx - .080, y + .008, hz - .040), (hx - .062, y + .003, hz - .085), (hx - .02, y + .0025, hz - .097), (hx + .03, y + .0025, hz - .09), (hx + .066, y + .003, hz - .07), (hx + .080, y + .008, hz - .040)]), .0011, dark_, BLK, 6))
    # the lead: straight, then coiled, then straight to the port
    P0 = [(hx + .080, y + .011, hz + .046), (hx + .088, y + .003, hz + .068), (hx + .098, y + .0058, hz + .085)]; mid = curve([P0[-1], (hx + .108, y + .0058, hz + .14), (hx + .075, y + .0058, hz + .188), (hx + .02, y + .0058, hz + .175), (hx - .035, y + .0058, hz + .185)], 24); P1 = [mid[-1], (hx - .058, y + .003, hz + .205), (hx - .052, y + .0045, hz + .222), (-3.676, .7945, -4.527)]
    n = len(mid) - 1; turns = 58; H = []
    for i in range(turns * 8 + 1):
        t = i / (turns * 8) * n; k = min(n - 1, int(t)); p = mid[k].lerp(mid[k + 1], t - k); d = (mid[k + 1] - mid[k]).normalized(); o = Vector((-d.z, 0, d.x)); a = i * PI / 4; q = .0041 * min(1, i / 8, (turns * 8 - i) / 8); H.append(p + o * (q * math.cos(a)) + Vector((0, q * math.sin(a), 0)))
    things.append(tu(H, .00125, dark_, (.024, .023, .022), 6)); things.append(tu(curve(P0), .0017, dark_, (.024, .023, .022), 8)); things.append(tu(curve(P1), .0017, dark_, (.024, .023, .022), 8)); things.append(put(K.lathe("jack", [(0, .0005), (.0024, .0005), (.0034, -.002), (.0034, -.012), (.0024, -.017), (0, -.017)], None, 14, "z"), plastic_, BLK, 2, T((-3.676, .7945, -4.520))))

# ---- the lamps: the shades and bulbs are house.js's, all that carries them is here ----
def lamp(x, y0, z, y, r, h, floor):
    global things
    yb, sy = y - h * .1, y - h / 2; top = y + h / 2
    if floor:
        W = (.150, .066, .030); p = [(0, .001), (.128, .001), (.134, .006), (.136, .015), (.131, .024), (.118, .029), (.112, .036), (.085, .043), (.05, .052), (.034, .066), (.030, .078)]; wood.append(la(p, (x, y0, z), old_, W, 48, wood=.1))
        H = sy - y0 - .10; q = [(.030, .076), (.034, .084), (.030, .092), (.022, .098)] + [(.0205 + .009 * math.sin(PI * k / 10) ** 1.5, .10 + .20 * k / 10) for k in range(11)] + [(.026, .306), (.0295, .314), (.026, .322), (.0185, .328), (.0165, .36), (.0155, H * .55), (.0150, H - .09), (.022, H - .082), (.024, H - .074), (.020, H - .064), (.0145, H - .055), (.0165, H - .02), (.022, H - .008), (.022, H)]; wood.append(la(q, (x, y0, z), old_, W, 32, wood=.02)); stem0 = y0 + H
        for hh, rr in ((.0755, .0315), (H, .0165)): things.append(la([(0, 0), (rr, 0), (rr + .0015, .002), (rr, .0045), (.008, .006)], (x, y0 + hh, z), metal_, BRASS, 28, metal=1))
    else:
        things.append(la([(0, .0008), (.078, .0008), (.081, .004), (.080, .010), (.074, .014), (.062, .016), (.05, .021), (.032, .034), (.022, .048), (.017, .056), (.019, .060), (.017, .064), (.0105, .068), (.0085, .08), (.0085, .14), (.014, .146), (.0165, .153), (.014, .160), (.0085, .166), (.007, .18)], (x, y0, z), metal_, BRASS, 48, metal=1)); stem0 = y0 + .17
        things.append(la([(0, 0), (.0765, 0), (.0765, .001), (0, .001)], (x, y0 + .0001, z), dark_, (.03, .045, .03), 32))
    things.append(la([(.0062, stem0), (.0062, yb - .098), (.012, yb - .096), (.013, yb - .090), (.0085, yb - .084), (.0085, yb - .080), (.0165, yb - .076), (.0180, yb - .070), (.0180, yb - .040), (.0165, yb - .036), (.0165, yb - .028), (.012, yb - .026)], (x, 0, z), metal_, BRASS, 28, metal=1))
    things.append(tu([(x + .018, yb - .055, z), (x + .030, yb - .055, z)], .0016, metal_, BRASS, 8, metal=1)); things.append(bx((x + .033, yb - .055, z), (.008, .010, .003), metal_, BRASS, 0, .0012, (.4, 0, 0), metal=1))
    # the harp round the bulb, the spider, the finial; tape round the shade's two rims
    hw = min(.052, r * .4); things.append(tu(curve([(x, yb - .080, z - .012), (x, yb - .066, z - hw * .8), (x, yb - .01, z - hw), (x, top - .03, z - hw * .8), (x, top - .006, z), (x, top - .03, z + hw * .8), (x, yb - .01, z + hw), (x, yb - .066, z + hw * .8), (x, yb - .080, z + .012)]), .0017, metal_, BRASS, 8, metal=1))
    r1 = r * .68; things += [tu([(x + .006 * math.cos(a), top - .006, z + .006 * math.sin(a)), (x + (r1 - .003) * math.cos(a), top - .008, z + (r1 - .003) * math.sin(a))], .0015, metal_, BRASS, 8, metal=1) for a in (.3, .3 + 2 * PI / 3, .3 + 4 * PI / 3)]
    things.append(la([(.010, top - .008), (.010, top - .004), (.004, top - .002), (.004, top + .004), (.0085, top + .010), (.0095, top + .016), (.006, top + .023), (.0025, top + .027), (0, top + .028)], (x, 0, z), metal_, BRASS, 20, metal=1))
    for rr, yy in ((r1 + .0002, top), (r + .0002, sy)): things.append(torus((x, yy, z), rr, .0024, cloth_, (.50, .36, .20), 64, 8, flat=1.5))
    if floor: P = [(x, y0 + .012, z - .13), (x + .03, y0 + .004, z - .2), (x - .05, y0 + .004, z - .32), (x - .02, y0 + .004, z - .42), (x - .09, y0 + .004, z - .5)]
    else: P = [(x - .07, y0 + .008, z), (x - .095, y0 + .003, z - .02), (x - .13, y0 + .003, z - .08), (x - .20, y0 + .003, z - .10), (x - .222, y0 - .008, z - .102), (x - .226, y0 - .10, z - .10), (x - .226, .2, z - .09), (x - .22, .064, z - .02)]
    if z < -8.4: P = [Vector(p).lerp(Vector((x, p[1], z)), 0) + Vector((.0 if i < 2 else .10 * i / 4, 0, .10 * i / 4 if i > 1 else 0)) for i, p in enumerate(P)]
    things.append(tu(curve(P), .0026, cloth_, (.16, .10, .05), 8))
def lamps(): lamp(-3.7, .06, -8.15, 1.52, .19, .26, True); lamp(3.55, .06, -8.5, 1.5, .21, .28, True); lamp(-3.82, .785, -5.05, 1.24, .13, .18, False)

# ---- the amp: x -3.99..-3.71, y .06...56, z -6.49..-5.91, its face to +x ----
def amp():
    global things
    TX = (.040, .030, .024); x0, x1, y0, y1, z0, z1 = -3.99, -3.712, .072, .560, -6.490, -5.910; t = .020; cz = (z0 + z1) / 2; mx = (x0 + x1) / 2; f = x1 - .014
    for s in (-1, 1): things.append(bx((mx, (y0 + y1) / 2, cz + s * ((z1 - z0) / 2 - t / 2)), (x1 - x0, y1 - y0, t), tolex_, TX, 1, .007, seg=3))
    for y in (y0 + t / 2, y1 - t / 2): things.append(bx((mx, y, cz), (x1 - x0 - .001, t - .0004, z1 - z0 - .012), tolex_, TX, 2, .006, seg=3))
    things.append(bx((x0 + .012, (y0 + y1) / 2, cz), (.010, y1 - y0 - .03, z1 - z0 - .03), tolex_, TX, 2, .002)); things.append(bx((f - .0105, .2545, cz), (.012, .325, z1 - z0 - .041), dark_, (.02, .015, .01), 2, .001))
    # the cloth, stretched over its board and bellied a little; piping round it; the panel over it leaned back
    b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=20, y_segments=14, size=1); W, H = (z1 - z0 - .044) / 2, .160
    for v in b.verts: a, c = v.co.x, v.co.y; v.co = (.0035 * (1 - a ** 8) * (1 - c ** 8) + .0008 * math.sin(a * 5 + c * 3), c * H, -a * W)
    m = D.meshes.new("g"); b.to_mesh(m); b.free(); o = D.objects.new("grille", m); C.scene.collection.objects.link(o); things.append(put(o, grille_, (.36, .25, .125), 2, T((f - .002, .2545, cz))))
    q = [(f + .001, .2545 + sy * H, cz + sz * W) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    for a, c in zip(q, q[1:]): things.append(tu([a, c], .0032, plastic_, (.55, .47, .34), 10))
    things.append(bx((f - .002, .432, cz), (.012, .022, z1 - z0 - .041), tolex_, TX, 2, .003)); things.append(bx((f - .004, .4905, cz), (.006, .092, z1 - z0 - .042), metal_, (.46, .35, .19), 2, .001, metal=1))
    for sz in (-1, 1):
        for yy in (.4535, .5275): things.extend(screw((f - .001, yy, cz + sz * .258), .0036, "x", STEEL))
    for k in range(6):
        z = -6.38 + k * .07; a = rnd(-2.2, 2.2); knob((f - .001, .485, z), .0145, .017, "x", (.055, .035, .022), a)
        for i in range(11): A = -PI / 2 - 2.3 + i * .46; L = .0225; things.append(put(K.box("tick", -.0002, .0002, -.0014, .0014, -.0004, .0004, None, 0), dark_, (.02, .015, .01), M=T((f - .0007, .485 - L * math.sin(A), z + L * math.cos(A))) @ Matrix.Rotation(A + PI / 2, 4, "X")))
        things.append(bx((f - .0007, .4555, z), (.0004, .0032, .020), dark_, (.03, .02, .014), 2, .0001, seg=1))
    # jack with its nut and plug, the jewel's ring, a switch
    zj = -6.445; things += [la([(.0045, 0), (.0085, 0), (.0085, .003), (.0065, .0045), (.0045, .0045)], (f - .001, .480, zj), metal_, STEEL, 6, Matrix.Rotation(-PI / 2, 4, "Z"), metal=1), la([(0, .002), (.0055, .002), (.0065, .004), (.0065, .026), (.0050, .034), (.0032, .040), (0, .041)], (f, .480, zj), metal_, STEEL, 20, Matrix.Rotation(-PI / 2, 4, "Z"), metal=1)]
    things += [la([(.0092, 0), (.0125, 0), (.0125, .002), (.0105, .0045), (.0092, .005)], (f - .001, .48, -5.98), metal_, STEEL, 24, Matrix.Rotation(-PI / 2, 4, "Z"), metal=1), la([(.0032, 0), (.0062, 0), (.0062, .003), (.0032, .004)], (f - .001, .513, -5.94), metal_, STEEL, 6, Matrix.Rotation(-PI / 2, 4, "Z"), metal=1), tu([(f, .513, -5.94), (f + .012, .517, -5.94)], .0021, metal_, STEEL, 8, metal=1)]
    things.append(tu(curve([(f + .036, .480, zj), (f + .060, .470, zj), (f + .078, .40, zj + .01), (f + .080, .22, zj + .02), (f + .085, .085, zj + .02), (f + .11, .0638, zj + .06), (f + .17, .0638, zj + .16), (f + .10, .0638, zj + .27), (f + .06, .0638, zj + .17), (f + .13, .0705, zj + .09), (f + .19, .0638, zj + .19), (f + .11, .0705, zj + .29), (f + .055, .0710, zj + .19), (f + .10, .077, zj + .10), (f + .17, .071, zj + .24), (f + .13, .0638, zj + .36), (f + .05, .0638, zj + .42)], 9), .0033, dark_, (.026, .024, .022), 8))
    # corner caps: the corner itself, pressed in tin, a screw on each side
    for sx, ex in ((-1, x0), (1, x1)):
        for sy, ey in ((-1, y0), (1, y1)):
            for sz, ez in ((-1, z0), (1, z1)):
                b = K.box("cap", -.034, .0014, -.034, .0014, -.034, .0014, None, 0); m = bmesh.new(); m.from_mesh(b.data); bmesh.ops.delete(m, geom=[g for g in m.faces if min(v.co[i] for v in g.verts for i in range(3) if all(abs(w.co[i] + .034) < 1e-6 for w in g.verts)) < 0] if False else [g for g in m.faces if any(all(abs(w.co[i] + .034) < 1e-6 for w in g.verts) for i in range(3))], context="FACES")
                for v in m.verts:
                    if sum(abs(v.co[i] + .034) < 1e-6 for i in range(3)) == 2: pass
                m.to_mesh(b.data); m.free(); K.mod(b, "BEVEL", width=.0075, segments=3, limit_method="ANGLE"); K.mod(b, "SOLIDIFY", thickness=.0012, offset=-1)
                o = put(b, metal_, (.40, .33, .22), 1, T((ex, ey, ez)) @ Matrix.Diagonal((sx, sy, sz, 1)), metal=1)
                if sx * sy * sz < 0: o.data.flip_normals()
                things.append(o); things.extend(screw((ex - sx * .021, ey - sy * .021, ez + sz * .0012), .0036, "z", STEEL) if sz > 0 else [])
    # the strap on top: leather over steel, its two ends under caps
    H = curve([(mx, y1 + .003, cz - .125), (mx, y1 + .006, cz - .105), (mx, y1 + .021, cz - .06), (mx, y1 + .0255, cz), (mx, y1 + .021, cz + .06), (mx, y1 + .006, cz + .105), (mx, y1 + .003, cz + .125)]); V = []
    for i, p in enumerate(H):
        u = i / (len(H) - 1); w = .011 + .003 * math.sin(PI * u); hh = .0028 + .0032 * math.sin(PI * u) ** 2
        for j in range(8): a = 2 * PI * j / 8 + PI / 8; V.append((p.x + math.copysign(abs(math.cos(a)) ** .6, math.cos(a)) * w, p.y + math.copysign(abs(math.sin(a)) ** .6, math.sin(a)) * hh, p.z))
    n = len(H); o = K.mesh("strap", V, [(i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j) for i in range(n - 1) for j in range(8)]); K.fix(o); things.append(put(o, leather_, (.06, .036, .024), 2))
    for s in (-1, 1): things.append(bx((mx, y1 + .0055, cz + s * .118), (.032, .0115, .034), metal_, (.40, .33, .22), 2, .004, metal=1, seg=3)); things.extend(screw((mx, y1 + .0112, cz + s * .118), .0042, "y", STEEL))
    for a in (x0 + .045, x1 - .045):
        for b in (z0 + .06, z1 - .06): things.append(la([(0, 0), (.015, 0), (.018, .003), (.0165, .0125), (0, .0125)], (a, .0602, b), dark_, (.02, .019, .018), 20))

shelf(); records(); changer(); plant(); frames(); desk(); laptop(); notebook(); phones(); lamps(); amp()
def group(name, L):
    o = K.join(name, L, 40); o.data.transform(TURNED); o.data.name = name; print(name, K.tris(o), "triangles", flush=True); return o
objs = {k: group("desk-" + k, L) for k, L in (("wood", wood), ("records", recs), ("things", things))}
if SIZE == 0:
    from PIL import Image
    V = [((-2.3, 7.2, 1.55), (-2.85, 8.9, .95), 30), ((-2.75, 8.0, 1.35), (-3.12, 8.86, .95), 45), ((-2.1, 4.0, 1.6), (-3.75, 4.5, .75), 32), ((-3.1, 4.2, 1.15), (-3.62, 4.4, .8), 40), ((-3.0, 6.6, .75), (-3.85, 6.2, .3), 35), ((-1.9, 8.2, 1.2), (-2.1, 8.86, 1.05), 40)]; I = []
    pick = [int(k) for k in os.environ.get("V", "012345")]
    for i in pick: e, a, l = V[i]; f = f"{K.OUT}/dk{i}.png"; K.look(f, e, a, l, (760, 560), sun=(.6, -.35, .75), samples=6); I.append(Image.open(f).convert("RGB"))
    n = min(3, len(I)); w = Image.new("RGB", (760 * n, 560 * -(-len(I) // n))); [w.paste(q, (i % n * 760, i // n * 560)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/desk-look.jpg", quality=86); sys.exit()
out = []
for k, o in objs.items():
    n = f"desk-{k}"; f = f"{K.OUT}/{n}.blend"
    metal = np.empty(len(o.data.polygons), np.int32); o.data.attributes["metal"].data.foreach_get("value", metal)
    K.unwrap(o, 60, .0006)
    if k in WHICH: K.sheet(o, n, SIZE)
    else: o.data.materials.clear(); o.data.materials.append(D.materials.new(n)); [setattr(p, "material_index", 0) for p in o.data.polygons]
    if metal.any():
        m = o.copy(); m.data = o.data.copy(); C.scene.collection.objects.link(m); m.name = m.data.name = "metal-desk"
        for q, keep in ((o, 0), (m, 1)): b = bmesh.new(); b.from_mesh(q.data); L = b.faces.layers.int["metal"]; bmesh.ops.delete(b, geom=[x for x in b.faces if x[L] != keep], context="FACES"); b.to_mesh(q.data); b.free()
        out.append(m)
    out.append(o)
for i, o in enumerate(out): # (each sheet its own colour: pack.mjs takes materials that differ only by name for one)
    m = o.data.materials[0]; m.use_nodes = True; k = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
    if not k: k = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled"); e = m.node_tree.nodes.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(k.outputs[0], e.inputs[0])
    k.inputs["Base Color"].default_value = (.2 + .2 * sorted(objs).index(m.name[5:]), .5, .5, 1)
    for a in ("g", "st", "t", "metal"): o.data.attributes.remove(o.data.attributes[a])
K.save("desk", out, float(os.environ.get("PHONE", "1")))
for k in objs.keys() & set(WHICH): K.pack("desk-" + k, (SIZE, min(SIZE, 2048)))
