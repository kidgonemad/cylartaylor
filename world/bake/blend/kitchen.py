# The kitchen along the right wall of the log house: a worktop of old planks,
# painted cupboards, an enamelled sink with its brass tap, crockery, bread and
# a linen towel. models/kitchen.glb in the room's own metres (Blender y = -z of
# the page), five sheets: wood, paint, ware, brass, soft. Scans: Poly Haven (CC0).
#   python kitchen.py [sheet size] [samples] [sheets to bake, comma between; "none": shapes only]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, random
import numpy as np
from mathutils import Vector, Matrix, noise
from kit import box, lathe, D, C, rounded
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
WHICH = sys.argv[3].split(",") if len(sys.argv) > 3 else None
PI = math.pi; rnd = random.Random(41); BIN = dict(wood=[], paint=[], ware=[], brass=[], soft=[])
R3 = lambda x=0, y=0, z=0: Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(x, 4, "X")
T = lambda x, y, z: Matrix.Translation((x, y, z))

# ---- what a shape carries to its paint: where the grain runs, its own place ----
def grain(o, axis=0, size=None):
    """uv "gr": metres along and across the grain, each piece from another part of the tree; sawn ends lie past u = 100."""
    m = o.data; l = m.uv_layers.get("gr") or m.uv_layers.new(name="gr"); a, b, c = axis, (axis + 1) % 3, (axis + 2) % 3; du, dv = rnd.uniform(0, 9), rnd.uniform(0, 9)
    for p in m.polygons:
        n = p.normal; k = max((0, 1, 2), key=lambda i: abs(n[i]) * (.8 if i == a else 1))
        for i in p.loop_indices:
            v = m.vertices[m.loops[i].vertex_index].co; l.data[i].uv = (100 + v[b], v[c]) if k == a else (v[a] + du, (v[c] if k == b else v[b]) + dv)
    return o
def loc(o):
    m = o.data; t = m.attributes.get("loc") or m.attributes.new("loc", "FLOAT_VECTOR", "POINT"); a = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", a); t.data.foreach_set("vector", a); return o
def at(o, M): o.data.transform(M); return o
def plate(*a):
    """kit's, its turn and place gone into its points, so that at() can move it."""
    o = K.plate(*a); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); return bm(o, lambda b: bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]))
def add(sheet, *L):
    for o in L: BIN[sheet].append(o)
    return L[0]
def bm(o, f):
    b = bmesh.new(); b.from_mesh(o.data); f(b); b.to_mesh(o.data); b.free(); return o
def stick(w, d, h, axis, m, bevel=.003, cuts=0, wob=0.0, seg=2):
    """A piece of timber about its own middle, its grain along axis, planed by hand (wob)."""
    o = K.real(box("s", -w / 2, w / 2, -d / 2, d / 2, -h / 2, h / 2, m, bevel, seg)); L = (w, d, h)[axis]; n = Vector([float(i == axis) for i in range(3)])
    if cuts:
        def f(b):
            for i in range(1, cuts): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=n * (L * (i / cuts - .5)), plane_no=n)
            s = rnd.uniform(0, 99)
            for v in b.verts:
                q = noise.noise_vector(v.co * 7 + Vector((s, 0, 0))) + noise.noise_vector(v.co * 31 + Vector((0, s, 0))) * .5; v.co += q * wob
        bm(o, f)
    return grain(o, axis)
def horn(name, pts, rad, m, sides=14, steps=6, flat=1.0, close=True, up=(0, 0, 1)):
    """A bent pipe or handle through pts (smoothed), its thickness given at each point; flat: its section's other half axis."""
    P = [Vector(p) for p in pts]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; r = list(rad) if hasattr(rad, "__len__") else [rad] * len(P); W, S = [], []
    for i in range(len(P) - 1):
        for k in range(steps + (i == len(P) - 2)):
            t = k / steps; a, b, c, d = Q[i:i + 4]; W.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)); S.append(r[i] + (r[i + 1] - r[i]) * (3 * t * t - 2 * t ** 3))
    n = len(W); V, F = [], []; tg = [(W[min(i + 1, n - 1)] - W[max(i - 1, 0)]).normalized() for i in range(n)]; u = Vector(up) - tg[0] * Vector(up).dot(tg[0])
    if u.length < .05: u = tg[0].orthogonal()
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized(); w = tg[i].cross(u)
        for k in range(sides): a = 2 * PI * k / sides; V.append(W[i] + u * math.cos(a) * S[i] + w * math.sin(a) * S[i] * flat)
    F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
    if close: F += [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
    o = K.mesh(name, V, F, m); K.fix(o); return o
def turned(prof, m, sides=40, axis="z"):
    """Lathed with its profile's corners rounded; (r, along[, own rounding])."""
    return lathe("t", rounded_line(prof), m, sides, axis)
def rounded_line(P, n=3):
    out = [P[0][:2]]
    for i in range(1, len(P) - 1):
        a, p, b = P[i - 1], P[i], P[i + 1]; q = p[2] if len(p) > 2 else 0
        if not q: out.append(p[:2]); continue
        da, db = math.dist(a[:2], p[:2]), math.dist(b[:2], p[:2]); q = min(q, da * .48, db * .48); s = [p[j] + (a[j] - p[j]) / da * q for j in (0, 1)]; e = [p[j] + (b[j] - p[j]) / db * q for j in (0, 1)]
        out += [tuple((1 - t) ** 2 * s[j] + 2 * t * (1 - t) * p[j] + t * t * e[j] for j in (0, 1)) for t in [k / n for k in range(n + 1)]]
    return out + [P[-1][:2]]

# ---- what it is made of ----
def start(name, edge=.004, reach=.12):
    g = K.G(name); N = g.n("NewGeometry"); g.pos = N.outputs["Position"]; g.bev = g.n("Bevel", {"Radius": edge}, samples=6).outputs[0]
    g.near = g.ramp(g.math("SUBTRACT", 1.0, g.n("VectorMath", {0: N.outputs["Normal"], 1: g.bev}, operation="DOT_PRODUCT").outputs["Value"]), .01, .17)
    g.shut = g.math("SUBTRACT", 1.0, g.n("AmbientOcclusion", {"Distance": reach}, samples=10).outputs["AO"])
    g.big, g.mid, g.fine = g.noise(.6, seed=1), g.noise(.07, seed=2), g.noise(.006, 3, seed=3)
    q = g.n("SeparateXYZ", {0: g.n("Attribute", attribute_name="loc").outputs["Vector"]}).outputs; g.lx, g.ly, g.lz = q[0], q[1], q[2]
    q = g.n("SeparateXYZ", {0: g.pos}).outputs; g.x, g.y, g.z = q[0], q[1], q[2]; return g
def mul(g, c, k): return g.mix(1.0, c, g.n("CombineColor", {i: k for i in range(3)}).outputs[0], "MULTIPLY")
def done(g, c, r, h=None, relief=1.0, dirt=.6, grime=(.05, .04, .028, 1), shade=.5):
    d = g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", g.mid, .3)), .35, .95), dirt); c = g.mix(d, c, grime); r = g.math("ADD", r, g.math("MULTIPLY", d, .3), clamp=True)
    c = mul(g, c, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.shut, shade)))
    nn = g.n("Bump", {"Strength": relief, "Distance": 1.0, "Height": h, "Normal": g.bev}).outputs[0] if h is not None else g.bev
    b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": 0.0, "Normal": nn}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m
def timber(g, tone, rough=.5, size=1.0, old=.55):
    """-> colour, height, roughness of old wood by "gr": a clean grain, a weathered beam's cracks over it, rings at the sawn ends."""
    q = g.n("SeparateXYZ", {0: g.n("UVMap", uv_map="gr").outputs[0]}).outputs; u, v = q[0], q[1]; g.end = g.math("GREATER_THAN", u, 50.0); g.u, g.v = u, v
    def tex(img, s, off=0.0, turn=False):
        a, b = (u, v) if turn else (v, u); t = g.n("TexImage", {"Vector": g.n("CombineXYZ", {0: g.math("ADD", g.math("DIVIDE", a, s), off), 1: g.math("DIVIDE", b, s)})}); t.image = img; return t.outputs[0]
    # grain in its own colour (oak, 1.83 m of it), a used table's scuffs and rubbed oil over it, a beam's open checks
    A, B, W = K.scan("oak_veneer_01", "4k"), K.scan("rough_wood"), K.scan("wood_table_worn"); a = tex(A["c"], 1.83 * size); gray = lambda c: g.n("RGBToBW", {0: c}).outputs[0]; aw = gray(a)
    b, bh = gray(tex(B["c"], 1.1 * size, .37)), tex(B["h"], 1.1 * size, .37); w1 = gray(tex(W["c"], .55 * max(size, .5), .11, True)); k = g.ramp(b, .035, .15)
    lit = g.math("POWER", g.math("DIVIDE", aw, .285), 1.0 + old); rub = g.math("ADD", 1 - .62 * old, g.math("MULTIPLY", g.ramp(w1, .012, .085), 1.05 * old)); open_ = g.math("ADD", 1 - .75 * old, g.math("MULTIPLY", k, .75 * old)); lum = g.math("MULTIPLY", g.math("MULTIPLY", lit, rub), open_)
    hue = g.mix(g.ramp(lum, .3, 1.2), (*(q * p for q, p in zip(tone, (.88, .78, .68))), 1), (*tone, 1)); c = mul(g, hue, lum)
    one = g.n("TexWhiteNoise", {"Vector": g.n("CombineXYZ", {0: g.math("FLOOR", g.math("MULTIPLY", g.x, 6.06)), 1: 1.0})}).outputs["Value"]; c = mul(g, c, g.math("ADD", .84, g.math("MULTIPLY", one, .3))) # (no two boards alike)
    # sawn ends: rings about a heart below, checks out from it
    w = g.math("SUBTRACT", u, 100.0); hx = g.math("SUBTRACT", w, .021); hy = g.math("ADD", v, .11); rr = g.math("ADD", g.math("SQRT", g.math("ADD", g.math("MULTIPLY", hx, hx), g.math("MULTIPLY", hy, hy))), g.math("MULTIPLY", g.mid, .012)); ring = g.math("ADD", .5, g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", rr, 2000.0)), .5))
    chk = g.ramp(g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", g.math("ARCTAN2", hx, hy), 26.0), 1: g.math("MULTIPLY", rr, 14.0)}), "Scale": 1.0, "Detail": 3}).outputs[0], .64, .7)
    e = g.mix(ring, tuple(q * .5 for q in tone) + (1,), tuple(q * .27 for q in tone) + (1,)); e = g.mix(chk, e, (.02, .013, .008, 1)); c = g.mix(g.end, c, e)
    h = g.math("ADD", g.math("MULTIPLY", bh, .0032 * old), g.math("ADD", g.math("MULTIPLY", aw, .0016), g.math("MULTIPLY", w1, .003 * old))); h = g.mix(g.end, h, g.math("SUBTRACT", g.math("MULTIPLY", ring, .0002), g.math("MULTIPLY", chk, .0012)))
    return c, h, g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, k), .2))
def plain(name, tone, rough=.55, size=1.0, old=.35, dirt=.6):
    g = start(name, .003); c, h, r = timber(g, tone, rough, size, old); c = g.mix(g.math("MULTIPLY", g.near, .45), c, tuple(min(1, q * 1.5) for q in tone) + (1,)); return done(g, c, r, h, .7, dirt)

TOPX, TOPY = (3.36, 4.06), (2.58, 5.09)
def marks():
    """The worktop's life, seen from above: r knife cuts, g water and wet iron, b rings of cups and pans."""
    from PIL import Image, ImageDraw, ImageFilter
    k = 1600; W, H = int((TOPX[1] - TOPX[0]) * k), int((TOPY[1] - TOPY[0]) * k); q = random.Random(7); P = lambda x, y: ((x - TOPX[0]) * k, (y - TOPY[0]) * k); im = [Image.new("L", (W, H)) for _ in range(3)]; d = [ImageDraw.Draw(i) for i in im]
    for cx, cy, sx, sy, n, a0 in ((3.50, 3.42, .06, .13, 210, .15), (3.52, 2.86, .07, .16, 120, -.3), (3.52, 4.45, .07, .15, 90, .5), (3.7, 3.8, .2, .9, 60, 0)):
        for _ in range(n):
            x, y, l, a = q.gauss(cx, sx), q.gauss(cy, sy), q.uniform(.015, .11), a0 + q.gauss(0, .3); p = [P(x + math.cos(a) * l * t, y + math.sin(a) * l * t + .004 * t * t) for t in (-.5, 0, .5)]; d[0].line(p, fill=q.randint(60, 255), width=q.choice((1, 1, 1, 2)))
    for _ in range(170): x, y = P(q.uniform(*TOPX), q.uniform(*TOPY)); r = q.uniform(1, 5); d[0].ellipse((x - r, y - r * q.uniform(.5, 2), x + r, y + r), fill=q.randint(60, 200))
    for x0, y0, x1, y1, f in ((3.36, 3.53, 4.06, 4.27, 150), (3.88, 3.6, 4.06, 4.2, 220), (3.4, 3.575, 3.9, 4.225, 235)): d[1].rectangle((*P(x0, y0), *P(x1, y1)), fill=f)
    for _ in range(16): x, y = P(q.uniform(3.42, 3.95), q.uniform(2.6, 5.05)); r = q.uniform(.012, .05) * k; d[1].ellipse((x - r, y - r, x + r, y + r * q.uniform(.6, 1.5)), fill=q.randint(40, 120))
    for x, y, r, f in ((3.52, 2.74, .036, 210), (3.55, 2.78, .036, 140), (3.49, 4.33, .038, 200), (3.47, 4.62, .036, 170), (3.78, 3.34, .034, 150), (3.6, 4.9, .085, 170), (3.72, 3.22, .1, 130), (3.5, 3.24, .036, 160)):
        a, b = P(x, y); s = r * k; g0 = q.uniform(0, 360); d[2].arc((a - s, b - s, a + s, b + s), g0, g0 + q.uniform(230, 350), fill=f, width=4)
    im[1] = im[1].filter(ImageFilter.GaussianBlur(26)); im[2] = im[2].filter(ImageFilter.GaussianBlur(1.6)); im[0] = im[0].filter(ImageFilter.GaussianBlur(.5)); f = K.OUT + "/kitchen-marks.png"; Image.merge("RGB", im).transpose(Image.FLIP_TOP_BOTTOM).save(f); i = D.images.load(f); i.colorspace_settings.name = "Non-Color"; return i
def worktop():
    g = start("worktop", .005, .09); c, h, r = timber(g, (.52, .315, .138), .40, 1.0, .6)
    uv = g.n("CombineXYZ", {0: g.math("DIVIDE", g.math("SUBTRACT", g.x, TOPX[0]), TOPX[1] - TOPX[0]), 1: g.math("DIVIDE", g.math("SUBTRACT", g.y, TOPY[0]), TOPY[1] - TOPY[0])}); t = g.n("TexImage", {"Vector": uv}); t.image = marks(); m = g.n("SeparateColor", {0: t.outputs[0]}).outputs
    up = g.ramp(g.n("SeparateXYZ", {0: g.n("NewGeometry").outputs["Normal"]}).outputs[2], .4, .9); cut, wet, cup = g.math("MULTIPLY", m[0], up), g.math("MULTIPLY", m[1], g.math("ADD", .3, g.math("MULTIPLY", up, .7))), g.math("MULTIPLY", m[2], up)
    # scrubbed pale where he works, dark with oil and water elsewhere
    c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.big, .38, .62), up), .28), c, mul(g, c, 1.45)); c = mul(g, c, g.math("ADD", .8, g.math("MULTIPLY", g.mid, .4)))
    c = g.mix(g.math("MULTIPLY", g.ramp(g.math("MULTIPLY", wet, g.math("ADD", .45, g.mid)), .25, .95), .86), c, mul(g, c, .26)); c = g.mix(g.math("MULTIPLY", g.ramp(g.math("MULTIPLY", cup, g.math("ADD", .5, g.mid)), .2, .8), .72), c, mul(g, c, .24)); c = g.mix(g.math("MULTIPLY", cut, .75), c, mul(g, c, .3))
    c = g.mix(g.math("MULTIPLY", g.near, .5), c, mul(g, c, 1.6)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", cut, .0011)); r = g.math("ADD", g.math("ADD", r, g.math("MULTIPLY", wet, .12)), g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .35), clamp=True); return done(g, c, r, h, .75, .45)
HANDS = []
def paint(name, coat, under=(.30, .185, .095), wear=.5, seed=0.0):
    """Two coats, brushed on along the grain: green over an old cream, rubbed through to the wood at edges and where hands go."""
    g = start(name, .0045, .07); w, h, wr = timber(g, under, .6, 1.0, .5); st = g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", g.u, 7.0), 1: g.math("MULTIPLY", g.v, 420.0), 2: seed}), "Scale": 1.0, "Detail": 3}).outputs[0]
    big, pat = g.noise(.33, seed=seed + 5), g.noise(.028, 5, seed=seed + 7); hand = 0.0
    for p in HANDS: hand = g.math("MAXIMUM", hand, g.ramp(g.n("VectorMath", {0: g.pos, 1: tuple(p)}, operation="DISTANCE").outputs["Value"], .115, .02))
    low = g.ramp(g.z, .30, .12); v = g.math("ADD", g.math("ADD", g.math("MULTIPLY", big, .42), g.math("MULTIPLY", pat, .5)), g.math("ADD", g.math("ADD", g.math("MULTIPLY", g.near, .36), g.math("MULTIPLY", hand, .1)), g.math("ADD", g.math("MULTIPLY", low, .09), g.math("MULTIPLY", st, .14))))
    lim = 1.0 - .34 * wear; a, b = g.ramp(v, lim - .035, lim - .02), g.ramp(v, lim + .015, lim + .03)
    p = g.mix(g.ramp(big, .35, .7), (*coat, 1), tuple(q * f for q, f in zip(coat, (1.28, 1.18, 1.0))) + (1,)); p = mul(g, p, g.math("ADD", .72, g.math("ADD", g.math("MULTIPLY", st, .3), g.math("MULTIPLY", g.mid, .28)))); c = g.mix(a, p, (.50, .44, .31, 1)); c = g.mix(b, c, w)
    c = g.mix(g.math("MULTIPLY", hand, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, b), .5)), c, (.055, .045, .03, 1)); run = g.noise(.045, 4, (1, 1, .09), seed=seed + 9); c = g.mix(g.math("MULTIPLY", g.ramp(run, .6, .78), .4), c, (.09, .07, .04, 1)); c = g.mix(g.math("MULTIPLY", low, .4), c, (.09, .07, .048, 1))
    hh = g.math("ADD", g.math("MULTIPLY", h, .35), g.math("ADD", g.math("MULTIPLY", st, .00022), g.math("MULTIPLY", g.math("SUBTRACT", 2.0, g.math("ADD", a, b)), .00028)))
    return done(g, c, g.math("ADD", g.math("ADD", .42, g.math("MULTIPLY", b, .3)), g.math("SUBTRACT", g.math("MULTIPLY", g.mid, .22), g.math("MULTIPLY", hand, .1)), clamp=True), hh, .9, .8)
def glaze(name, col, rough=.16, speck=0.0, dip=None, bands=(), rim=None, chip=0.0, stain=0.0, iron=(.035, .03, .032), pool=.35, crack=0.0, extra=None, knocks=()):
    """Fired glass on clay or iron. By the piece's own height: dip (z, colour of the bare foot), bands [(z0, z1, colour)], rim (z, colour); chip: gone at the edges down to iron ringed with rust."""
    g = start(name, .003, .05); c = g.mix(g.ramp(g.mid, .3, .75), (*col, 1), tuple(q * (1 - pool) for q in col) + (1,)); r = g.math("ADD", rough, g.math("MULTIPLY", g.mid, .1)); wav = g.math("ADD", g.lz, g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .009)); h = g.math("MULTIPLY", g.mid, .0007)
    if rough > .3: h = g.math("ADD", h, g.math("MULTIPLY", g.fine, .00012))
    for z0, z1, bc in bands: c = g.mix(g.math("MULTIPLY", g.ramp(g.lz, z0 - .0006, z0 + .0006), g.ramp(g.lz, z1 + .0006, z1 - .0006)), c, (*bc, 1))
    if speck: c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(.0032, 1, seed=5), .66, .72), speck), c, (.07, .045, .028, 1))
    if rim: c = g.mix(g.ramp(g.math("ADD", g.lz, g.math("MULTIPLY", g.fine, .002)), rim[0] - .001, rim[0] + .001), c, (*rim[1], 1))
    if dip: q = g.ramp(wav, dip[0] + .0006, dip[0] - .0006); c = g.mix(q, c, (*dip[1], 1)); r = g.math("ADD", r, g.math("MULTIPLY", q, .5)); h = g.math("ADD", h, g.math("MULTIPLY", q, -.0004))
    if stain: c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", g.mid, .4)), .45, 1.0), stain), c, (.23, .125, .05, 1))
    if crack: v = g.n("TexVoronoi", {"Vector": g.n("Mapping", {"Vector": g.pos, "Scale": (70, 70, 70)}), "Scale": 1.0}, feature="DISTANCE_TO_EDGE"); c = g.mix(g.math("MULTIPLY", g.ramp(v.outputs[0], .035, .0), g.math("MULTIPLY", crack, g.ramp(g.big, .4, .65))), c, (.25, .19, .12, 1))
    if extra: c, r = extra(g, c, r)
    for (px, py, pz), size in knocks: # (where something hard hit it: iron, a ring of rust, the enamel's broken lip)
        d = g.math("ADD", g.n("VectorMath", {0: g.pos, 1: (px, py, pz)}, operation="DISTANCE").outputs["Value"], g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", g.noise(.007, 3, seed=9), .5), size * 1.5), g.math("MULTIPLY", g.math("SUBTRACT", g.noise(.03, 2, seed=4), .5), size)))
        q = g.ramp(d, size, size * .9); c = g.mix(g.math("MULTIPLY", g.ramp(d, size * 1.7, size), .6), c, (.33, .14, .05, 1)); c = g.mix(q, c, (*iron, 1)); r = g.math("ADD", r, g.math("MULTIPLY", q, .5)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", q, .0009))
    if chip:
        v = g.math("ADD", g.math("MULTIPLY", g.near, .42), g.math("ADD", g.math("MULTIPLY", g.noise(.03, 3, seed=8), .85), g.math("MULTIPLY", g.fine, .12))); lim = 1.02 - .22 * chip; a, b = g.ramp(v, lim - .035, lim), g.ramp(v, lim + .002, lim + .012)
        c = g.mix(g.math("MULTIPLY", a, .75), c, (.30, .12, .04, 1)); c = g.mix(b, c, (*iron, 1)); r = g.math("ADD", r, g.math("MULTIPLY", b, .45)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", b, .0007))
    return done(g, c, g.math("ADD", r, 0.0, clamp=True), h, .8, .35, (.10, .075, .045, 1), .42)
def metal(name, col, dull, rough=.24, tar=.5, scratch=.5, green=0.0):
    g = start(name, .0025, .04); f = g.noise(.004, 3, (1, 1, .12), seed=4); t = g.ramp(g.math("ADD", g.math("MULTIPLY", g.shut, .75), g.math("SUBTRACT", g.math("MULTIPLY", g.mid, .75), g.math("MULTIPLY", g.near, .35))), .62 - .4 * tar, 1.02 - .4 * tar)
    c = g.mix(t, (*col, 1), (*dull, 1)); c = mul(g, c, g.math("ADD", .8, g.math("MULTIPLY", f, .36)))
    if green: c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", g.fine, .4)), .72, 1.05), green), c, (.12, .22, .16, 1))
    return done(g, c, g.math("ADD", g.math("ADD", rough, g.math("MULTIPLY", t, .3)), g.math("MULTIPLY", g.math("SUBTRACT", f, .5), .3 * scratch), clamp=True), g.math("ADD", g.math("MULTIPLY", f, .00008 * scratch), g.math("MULTIPLY", g.mid, .0003)), .8, .55, (.06, .04, .022, 1), .45)

# ---- worktop ----
X0, X1, Z0, Z1 = 3.38, 4.035, .871, .925 # its front and back, under and upper side
SY = (3.594, 4.206); SX = 3.892 # the gap the sink stands in
def halved(o):
    """A long board as two patches of the sheet, end to end: a shorter sheet, more dots to the metre."""
    def f(b):
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 3.84, 0), plane_no=(0, 1, 0), dist=1e-5); bmesh.ops.split_edges(b, edges=[e for e in b.edges if all(abs(v.co.y - 3.84) < 2e-5 for v in e.verts)])
    return bm(o, f)
def boards():
    m = worktop(); P = []; e = [X0, 3.546, 3.722, 3.89, X1]
    for i in range(4):
        for a, b in (((2.60, SY[0]), (SY[1], 5.07)) if e[i] < 3.8 else ((2.603, 5.066),)):
            a += rnd.uniform(-.002, .002); b += rnd.uniform(-.002, .002); w = e[i + 1] - e[i] - .0016; o = stick(w, b - a, Z1 - Z0, 1, m, .0055 if i == 0 else .003, int((b - a) / .045), .0009, 3)
            top = max(v.co.z for v in o.data.vertices); at(o, T((e[i] + e[i + 1]) / 2, (a + b) / 2, Z1 - top - rnd.uniform(0, .0007)))
            if i == 0: # the front edge: knocked and rubbed round
                for v in o.data.vertices:
                    if v.co.x < X0 + .02 and v.co.z > Z1 - .02: k = max(0, noise.noise(Vector((v.co.y * 9, 3, 1))) - .1) * .012; v.co.x += k; v.co.z -= k * .6
            bm(o, lambda b: bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < -.6 and f.calc_center_median().x > 3.45], context="FACES")); P.append(halved(o) if i == 3 else o)
    # two tongues of iron-nailed battens would not be seen; a strip against the logs is
    s = stick(.02, 2.45, .062, 1, m, .004, 40, .0008); at(s, T(4.024, 3.836, .9265 + .031)); P.append(halved(s)); return P
add("wood", *boards())

# ---- cupboards ----
FX = 3.437; KNOB, CUP = [], []
def panelled(w, h, m, st=.055, rl=.06, t=.021):
    """A framed door about its own middle, its face at y = 0 toward -y: two stiles, two rails, a raised field let in."""
    P = [at(stick(st, t, h, 2, m, .0025), T(s * (w - st) / 2, t / 2, 0)) for s in (-1, 1)] + [at(stick(w - 2 * st - .0006, t, rl, 0, m, .0025), T(0, t / 2 + .0004, s * (h - rl) / 2)) for s in (-1, 1)]; a, b = w - 2 * st, h - 2 * rl
    # moulding round the field, mitred
    for s in (-1, 1): P += [at(stick(.008, .008, b, 2, m, .003), T(s * (a / 2 - .004), .0075, 0)), at(stick(a, .008, .008, 0, m, .003), T(0, .0078, s * (b / 2 - .004)))]
    i, k = .034, .0055; V = [(-a / 2, .0125, -b / 2), (a / 2, .0125, -b / 2), (a / 2, .0125, b / 2), (-a / 2, .0125, b / 2)]; q = a / 2 - i, b / 2 - i; V += [(-q[0], .0125 - k, -q[1]), (q[0], .0125 - k, -q[1]), (q[0], .0125 - k, q[1]), (-q[0], .0125 - k, q[1])]; e = .0022; V += [(-q[0] + e, .0125 - k - .001, -q[1] + e), (q[0] - e, .0125 - k - .001, -q[1] + e), (q[0] - e, .0125 - k - .001, q[1] - e), (-q[0] + e, .0125 - k - .001, q[1] - e)]
    f = K.mesh("field", V, [(j + n, (j + 1) % 4 + n, (j + 1) % 4 + 4 + n, j + 4 + n) for n in (0, 4) for j in range(4)] + [(8, 9, 10, 11)], m); P.append(grain(f, 2)); return P
def front(P, y, z, tilt=0.0, out=0.0, turn=0.0, hinge=0):
    M = T(FX - out, y, z) @ R3(0, 0, -PI / 2) @ R3(0, tilt, 0)
    if turn: M = T(FX, y + hinge, z) @ R3(0, 0, turn) @ T(0, -hinge, 0) @ R3(0, 0, -PI / 2)
    return [at(o, M) for o in P]
def cupboards():
    green = None; B = [2.64, 3.105, 3.585, 4.215, 4.63, 5.03]; top, bot = .866, .145; st = .038; jobs = []
    zs = lambda n, hs: hs
    # openings: (y0, y1, z0, z1, kind)
    a, b = B[0] + st, B[1] - st / 2; O = [(a, b, .69, .832, "drawer"), (a, b, .455, .655, "drawer"), (a, b, .185, .42, "drawer")]
    O += [(B[1] + st / 2, B[2] - st / 2, .69, .832, "drawer"), (B[1] + st / 2, B[2] - st / 2, .185, .655, "doorL")]
    mid = (B[2] + B[3]) / 2; O += [(B[2] + st / 2, mid - .0012, .185, .655, "doorL"), (mid + .0012, B[3] - st / 2, .185, .655, "doorR")]
    for i in (3, 4): p, q = B[i] + st / 2, B[i + 1] - (st if i == 4 else st / 2); O += [(p, q, .69, .832, "drawer"), (p, q, .185, .655, "doorR" if i == 3 else "doorL")]
    for y0, y1, z0, z1, k in O:
        if k == "drawer": CUP.append((y0 + y1, (z0 + z1) / 2 + .004)); HANDS.append((FX - .01, (y0 + y1) / 2, (z0 + z1) / 2))
        else: y = y1 - .028 if k == "doorL" else y0 + .028; KNOB.append((y, z1 - .13)); HANDS.append((FX - .01, y, z1 - .13))
    m = paint("green", (.105, .155, .092), seed=1, wear=.92); P = []; d = .021
    bar = lambda y0, y1, z0, z1, ax: P.append(at(stick(d, y1 - y0, z1 - z0, ax, m, .0018), T(FX + d / 2 + rnd.uniform(0, .0004), (y0 + y1) / 2, (z0 + z1) / 2)))
    bar(B[0], B[0] + st, bot, top, 2); bar(B[5] - st, B[5], bot, top, 2)
    for i in range(1, 5): bar(B[i] - st / 2, B[i] + st / 2, bot, top if i not in (2, 3) else top, 2)
    for i in range(5):
        p = B[i] + (st if i == 0 else st / 2) + .0004; q = B[i + 1] - (st if i == 4 else st / 2) - .0004; bar(p, q, bot, .183, 1)
        if i != 2: bar(p, q, .834, top, 1); bar(p, q, .657, .688, 1)
        else: bar(p, q, .657, .70, 1)
        if i == 0: bar(p, q, .422, .453, 1)
    g = .0024
    for n, (y0, y1, z0, z1, k) in enumerate(O):
        w, h = y1 - y0 - 2 * g, z1 - z0 - 2 * g; y, z = (y0 + y1) / 2, (z0 + z1) / 2
        if k == "drawer":
            f = stick(w, .021, h, 0, m, .0035); at(f, T(0, .0105, 0)); L = [f]; e = [at(stick(w - .05, .004, .007, 0, m, .0018), T(0, -.0008, s * (h / 2 - .026))) for s in (-1, 1)] + [at(stick(.007, .004, h - .05, 2, m, .0018), T(s * (w / 2 - .026), -.0008, 0)) for s in (-1, 1)]; L += e
            P += front(L, y, z, rnd.uniform(-.004, .004), [.0, .004, .001, .012, .0, .002][n % 6])
        else: P += front(panelled(w, h, m), y, z, rnd.uniform(-.002, .002), 0, {4: .035, 8: .02}.get(n, 0) * (1 if k == "doorL" else -1), (-w / 2 if k == "doorL" else w / 2))
    # ends of the run, framed too; the box behind, the board at the foot
    for y, r in ((2.622, 0), (5.048, PI)): P += [at(o, T((FX + 4.03) / 2, y, (bot + top) / 2 - .002) @ R3(0, 0, r)) for o in panelled(4.03 - FX, top - bot, m, .07, .08)]
    k = paint("dark", (.05, .06, .042), seed=4, wear=.35)
    P += [grain(K.real(box("in", FX + .019, 4.02, 2.645, 3.58, bot, top - .002, k)), 2), grain(K.real(box("in", FX + .019, 4.02, 4.22, 5.025, bot, top - .002, k)), 2), grain(K.real(box("in", FX + .019, 4.02, 3.58, 4.22, bot, .69, k)), 2)]
    P.append(at(stick(.02, 2.40, .086, 1, k, .002, 20, .0006), T(3.512, 3.835, .102))); return P
add("paint", *cupboards())

# ---- brass on it, and the tap ----
def brass_things():
    br = metal("brass", (.95, .69, .32), (.46, .28, .115), .24, .42, .5, .4); old = metal("oldbrass", (.80, .55, .25), (.30, .18, .08), .32, .6, .6, .3); P = []
    for y, z in KNOB:
        k = turned([(0, -.030), (.008, -.030, .003), (.0145, -.025, .004), (.0145, -.019, .004), (.0065, -.0125, .003), (.0055, -.005, .002), (.012, -.003, .001), (.0125, 0), (0, 0)], old, 28, "x"); P.append(at(k, T(FX + .0005, y, z)))
        # its latch: a turning finger on the frame beside
    for y2, z in CUP:
        y = y2 / 2; n, q = 20, 8; V = []; w, d, h = .044, .021, .027
        for i in range(n + 1):
            t = PI * i / n
            for j in range(q + 1): f = PI / 2 * j / q; V.append((FX - .001 - d * math.sin(f) * math.sin(t) ** .7, y + w * math.cos(t) * (.82 + .18 * math.cos(f)), z - .012 + h * math.sin(t) ** .55 * math.cos(f)))
        o = K.mesh("cup", V, [(i * (q + 1) + j, i * (q + 1) + j + 1, (i + 1) * (q + 1) + j + 1, (i + 1) * (q + 1) + j) for i in range(n) for j in range(q)], old); bm(o, lambda b: bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)); K.fix(o); K.mod(o, "SOLIDIFY", thickness=.0018, offset=0); P.append(K.real(o))
        P.append(at(K.real(box("lip", -.0012, .0004, -.051, .051, -.0035, .0035, old, .0008, 1)), T(FX, y, z + .0165)))
        for s in (-1, 1): P.append(at(turned([(0, -.0032), (.0022, -.003, .001), (.0036, -.0012), (.0036, 0), (0, 0)], old, 12, "x"), T(FX, y + s * .047, z + .0165)))
    # butt hinges: three knuckles and two balls standing out of the gap
    for i, (y, z) in enumerate(((3.124, .60), (3.124, .24), (3.604, .60), (3.604, .24), (4.196, .60), (4.196, .24), (4.611, .60), (4.611, .24), (4.649, .60), (4.649, .24))):
        pr = [(0, -.031), (.003, -.030, .001), (.0035, -.0275), (.002, -.026)]
        for a in (-.025, -.008, .009): pr += [(.0042, a), (.0042, a + .0155), (.0034, a + .0162)]
        pr += [(.002, .026), (.0035, .0275), (.003, .030, .001), (0, .031)]; P.append(at(turned(pr, old, 14), T(FX - .0022, y, z)))
    # the tap
    tx, yc, z0 = 3.945, 3.90, .926
    for s in (-1, 1):
        y = yc + s * .085; P.append(at(turned([(0, 0), (.0245, 0), (.0245, .003, .001), (.021, .0065, .003), (.0135, .0085, .002), (.0125, .018), (.0125, .034), (.0158, .036, .001), (.0158, .046, .001), (.0125, .048), (.0125, .053), (.0165, .058, .003), (.0165, .078, .004), (.0125, .083, .002), (.0085, .086), (.0085, .094), (.012, .0955, .001), (.012, .101, .002), (0, .102)], br, 36), T(tx, y, z0)))
        P.append(at(lathe("nut", [(0, 0), (.0182, 0), (.0190, .0012), (.0190, .0105), (.0182, .0118), (0, .0118)], br, 6, "z"), T(tx, y, z0 + .0355) @ R3(0, 0, .2 + s * .3)))
        turn = .35 if s > 0 else 1.0; H = T(tx, y, z0 + .104) @ R3(0, 0, turn) # cross handle: four arms, a ball at each end
        for k in range(4):
            a = turned([(0, 0), (.0062, .004), (.0045, .014, .004), (.0043, .024, .004), (.0068, .0295, .003), (.0068, .035, .003), (.0035, .038, .002), (0, .0385)], br, 14, "x"); P.append(at(a, H @ R3(0, 0, k * PI / 2)))
        P.append(at(turned([(0, -.007), (.0105, -.007, .002), (.0118, 0, .004), (.0112, .0065, .002), (.0092, .0078), (0, .0068)], br, 28), H))
    b = z0 + .068; P.append(horn("bridge", [(tx, yc - .085, b), (tx, yc - .04, b), (tx, yc, b), (tx, yc + .04, b), (tx, yc + .085, b)], [.0088, .0086, .0105, .0086, .0088], br, 18, 5)); P.append(at(turned([(0, -.019), (.0105, -.018, .003), (.0165, -.009, .005), (.0165, .009, .005), (.0125, .016, .002), (.0125, .022), (.0162, .024, .001), (.0162, .034, .001), (.0112, .036), (.0104, .042), (0, .042)], br, 32), T(tx, yc, b)))
    for s in (-1, 1): P.append(at(turned([(.0088, -.004), (.0125, -.003, .001), (.0125, .003, .001), (.0088, .004)], br, 24, "y"), T(tx, yc + s * .062, b)))
    P.append(horn("neck", [(tx, yc, b + .03), (tx, yc, 1.10), (tx - .006, yc, 1.165), (tx - .035, yc, 1.212), (tx - .083, yc, 1.232), (tx - .131, yc, 1.212), (tx - .160, yc, 1.168), (tx - .168, yc, 1.118)], [.0104, .010, .0098, .0096, .0095, .0095, .0095, .0098], br, 20, 7)); P.append(at(turned([(0, .004), (.0078, .003), (.0092, 0, .001), (.0128, 0, .001), (.0135, .012, .002), (.0122, .019, .002), (.0098, .021)], br, 28), T(tx - .1685, yc, 1.1)))
    # the drain: flange, a cross, a strainer with holes seen as a dished ring of slots
    st = metal("steel", (.82, .80, .75), (.42, .34, .26), .3, .5, .8); P.append(at(turned([(.017, -.006), (.030, -.004), (.034, .0002, .002), (.043, .0022, .002), (.0455, .0008, .001), (.0455, -.004)], st, 40), T(3.66, 3.90, .7315)))
    for k in range(3): P.append(at(K.real(box("bar", -.031, .031, -.0024, .0024, -.0045, -.002, st, .0008, 1)), T(3.66, 3.90, .7315) @ R3(0, 0, k * PI / 3)))
    P.append(at(turned([(0, -.002), (.0055, -.0018, .001), (.0062, -.004), (0, -.0045)], br, 16), T(3.66, 3.90, .7325)))
    # hooks under the shelf
    dk = metal("iron", (.20, .185, .165), (.07, .05, .036), .42, .5, .4)
    for y in HOOKS:
        P.append(horn("hook", [(3.885, y, SH - .002), (3.885, y, SH - .014), (3.885, y - .009, SH - .022), (3.885, y - .012, SH - .034), (3.885, y - .003, SH - .043), (3.885, y + .009, SH - .037), (3.885, y + .012, SH - .028)], [.0021, .0021, .0021, .0021, .0021, .002, .0014], dk, 8, 4)); P.append(at(turned([(0, 0), (.0065, 0), (.006, -.0025, .001), (.0021, -.004), (0, -.004)], dk, 16), T(3.885, y, SH)))
    # a knife: blade ground to an edge, bolster, rivets
    M = KNIFE; pr = [(0, .012), (0, -.012), (.10, -.0118), (.135, -.0065), (.158, .004), (.165, .0105), (.13, .0125)]; V = []
    for x, y in pr: th = .0011 * (1 - x / .2); V += [(x, y, -th), (x, y, th)]
    n = len(pr); edge = {1, 2, 3, 4}
    for i in edge: q = V[2 * i]; V[2 * i] = (q[0], q[1], -.00015); V[2 * i + 1] = (q[0], q[1], .00015)
    c = [(x, (y + .012) * .62 - .0045 + (.004 if x > .13 else 0)) for x, y in pr]
    F = [tuple(2 * i for i in range(n))[::-1], tuple(2 * i + 1 for i in range(n))] + [(2 * i, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1, 2 * i + 1) for i in range(n)]; o = K.mesh("blade", V, F, st); K.fix(o); P.append(at(o, M)); P.append(at(K.real(box("bol", -.012, .001, -.0115, .0125, -.0045, .0045, st, .0018)), M))
    for x in (-.03, -.06, -.09): P.append(at(turned([(0, -.0078), (.003, -.0076, .0005), (.003, .0076, .0005), (0, .0078)], br, 12), M @ T(x, 0, 0)))
    return P
SH = 1.607; HOOKS = (5.42, 5.28, 5.14, 5.00); KNIFE = T(3.515, 3.375, .9712) @ R3(0, 0, PI / 2 + .1)
add("brass", *brass_things())

# ---- the sink ----
def sink():
    def rust(g, c, r):
        # where the tap has dripped for years; hard water where it stands
        wob = g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .02); y = g.math("ABSOLUTE", g.math("ADD", g.math("SUBTRACT", g.y, 3.9), wob)); a = g.math("MULTIPLY", g.ramp(y, .011, .001), g.math("MULTIPLY", g.ramp(g.x, 3.67, 3.72), g.math("MULTIPLY", g.ramp(g.x, 3.80, 3.77), g.ramp(g.z, .80, .75))))
        d = g.n("VectorMath", {0: g.pos, 1: (3.66, 3.9, .73)}, operation="DISTANCE").outputs["Value"]; b = g.math("MULTIPLY", g.ramp(g.math("ADD", d, g.math("MULTIPLY", wob, 2.0)), .075, .042), g.ramp(g.z, .76, .74)); c = g.mix(g.math("MULTIPLY", g.math("MAXIMUM", a, g.math("MULTIPLY", b, .8)), .62), c, (.36, .15, .04, 1))
        sc = g.math("MULTIPLY", g.ramp(g.z, .80, .735), g.math("MULTIPLY", g.ramp(g.x, 3.41, 3.425), g.ramp(g.noise(.004, 2, (1, .15, 1), seed=6), .5, .75))); return g.mix(g.math("MULTIPLY", sc, .1), c, (.33, .27, .2, 1)), g.math("ADD", r, g.math("MULTIPLY", sc, .25))
    m = glaze("enamel", (.74, .675, .555), .14, crack=.12, pool=.08, extra=rust, knocks=(((3.389, 4.105, .921), .0075), ((3.398, 4.118, .930), .004), ((3.394, 3.632, .918), .006), ((3.40, 4.188, .86), .005), ((3.389, 3.97, .716), .008), ((3.872, 3.70, .931), .005))); N = 12 # points to a corner
    def ring(x0, x1, y0, y1, r, z):
        out = []
        for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 1), (x0 + r, y0 + r, 2), (x1 - r, y0 + r, 3)):
            for k in range(N): t = (a + k / (N - 1)) * PI / 2; out.append([cx + r * math.cos(t), cy + r * math.sin(t), z])
            nx = {0: (x0 + r, y1), 1: (x0, y0 + r), 2: (x1 - r, y0), 3: (x1, y1 - r)}[a]; l = out[-1]
            for k in range(1, 8): out.append([l[0] + (nx[0] - l[0]) * k / 8, l[1] + (nx[1] - l[1]) * k / 8, z])
        return out
    ox0, ox1, oy0, oy1 = 3.389, 3.886, 3.60, 4.20; rim = .933; L = [ring(ox0 + .012, ox1 - .012, oy0 + .012, oy1 - .012, .02, .700), ring(ox0 + .004, ox1 - .004, oy0 + .004, oy1 - .004, .02, .7025), ring(ox0, ox1, oy0, oy1, .021, .711), ring(ox0 + .001, ox1, oy0, oy1, .021, .80), ring(ox0, ox1, oy0, oy1, .021, .898)]
    w = .034; hw = w / 2 # rolled rim: a half round, a little proud of the front
    for k in range(9): t = PI * k / 8; i = hw - hw * 1.14 * math.cos(t); L.append(ring(ox0 + i, ox1 - i, oy0 + i, oy1 - i, max(.012, .024 + i * .55), rim - .016 + .016 * math.sin(t)))
    ix0, ix1, iy0, iy1 = ox0 + w, ox1 - w, oy0 + w, oy1 - w
    for z, i in ((.90, .002), (.85, .004), (.79, .008)): L.append(ring(ix0 + i, ix1 - i, iy0 + i, iy1 - i, .05, z))
    for k in range(1, 7): t = PI / 2 * k / 6; i = .008 + .04 * (1 - math.cos(t)); L.append(ring(ix0 + i, ix1 - i, iy0 + i, iy1 - i, .055, .785 - .04 * math.sin(t)))
    F0 = L[-1]; n = len(F0)
    for s in (.75, .5, .3, .12, 0): # the floor falls to the drain
        z = .7318 + .0132 * s ** 1.3; R = []
        for p in F0: a = math.atan2(p[1] - 3.9, p[0] - 3.66); c = (3.66 + .044 * math.cos(a), 3.9 + .044 * math.sin(a)); R.append([c[0] + (p[0] - c[0]) * s, c[1] + (p[1] - c[1]) * s, z])
        L.append(R)
    V = [Vector(p) for r in L for p in r]
    for v in V: v += noise.noise_vector(v * 6) * .0011 # (nothing out of a kiln is straight)
    o = K.mesh("sink", V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(L) - 1) for k in range(n)], m); K.fix(o)
    if sum(1 for p in o.data.polygons if p.center.z > .93 and p.normal.z > 0) < 10: o.data.flip_normals()
    dark = glaze("hole", (.02, .018, .015), .5); h = turned([(0, -.03), (.03, -.03), (.034, -.002)], dark, 24); at(h, T(3.66, 3.9, .7315)); return [loc(o), loc(h)]
add("ware", *sink())

# ---- crockery ----
def cup(m, r=.039, h=.084, foot=.031, belly=0.0, t=.0032, big=1.0, sides=44, inside=None):
    pr = [(0, .0028), (foot - .006, .0028), (foot - .004, .0004, .001), (foot, .0004, .001), (foot + .001, .004, .002), (r + belly, .02, .012), (r + belly, h * .55, .02), (r, h - .004), (r + .0004, h, .0015), (r - t, h, .0015), (r - t, h - .006), (r + belly - t, h * .5, .02), (r + belly - t - .002, .013, .01), (0, .0085)]
    b = loc(lathe("cup", rounded_line(pr, 4), m, sides, "z")); r2 = r + belly * .8
    k = loc(horn("ear", [(r2 - .003, 0, h * .80), (r2 + .010 * big, 0, h * .845), (r2 + .024 * big, 0, h * .74), (r2 + .027 * big, 0, h * .53), (r2 + .017 * big, 0, h * .30), (r2 - .003, 0, h * .215)], [.0072, .0056, .005, .005, .0054, .0078], m, 14, 6, .68, up=(0, 1, 0))); return [b, k]
def crockery():
    P = []; clay = (.36, .235, .14)
    # four standing by the window, each its own potter's
    S = [(3.62, 2.95, 2.5, dict(col=(.62, .52, .35), dip=(.021, clay), speck=.8, rough=.2, stain=.3), dict(belly=.003, h=.086)),
         (3.74, 2.955, 4.0, dict(col=(.23, .042, .02), rough=.13, pool=.5, dip=(.007, clay), rim=(.0795, (.20, .11, .05))), dict(r=.037, h=.084, belly=.005)),
         (3.65, 2.83, 3.4, dict(col=(.055, .105, .13), rough=.17, pool=.55, dip=(.012, (.45, .37, .27)), speck=.5), dict(r=.040, h=.079, foot=.034, big=1.1)),
         (3.77, 2.835, 1.9, dict(col=(.70, .65, .55), rough=.12, bands=((.066, .069, (.11, .16, .24)), (.0715, .0728, (.11, .16, .24))), crack=.5, stain=.4), dict(r=.038, h=.088, belly=.001))]
    for i, (x, y, a, k, s) in enumerate(S): m = glaze(f"mug{i}", chip=0, **k); P += [at(o, T(x, y, .9258) @ R3(0, 0, a)) for o in cup(m, **s)]
    # four hanging, enamelled iron with a dark rolled rim
    for i, (y, c) in enumerate(zip(HOOKS, ((.25, .028, .015), (.62, .55, .42), (.04, .085, .105), (.42, .235, .045)))):
        m = glaze(f"tin{i}", c, .15, rim=(.0785, (.03, .032, .045)), chip=.8, pool=.15, speck=.25 if i == 1 else 0); h = cup(m, r=.0385, h=.081, foot=.035, t=.0018, big=1.05)
        # hangs from the top of its handle's inside, mouth to the side
        M = T(3.885, y - .0015, SH - .0425) @ R3(0, 0, .15 + i * .42 + PI) @ R3(0, -(PI / 2 + .24 + i * .03), 0) @ T(-(.0385 + .0215), 0, -.081 * .54); P += [at(o, M) for o in h]
    # plates on edge at the shelf's end
    for k, c in enumerate(((.70, .655, .55), (.66, .61, .50), (.13, .215, .25), (.71, .67, .57))):
        m = glaze(f"plate{k}", c, .13, crack=.5, stain=.12, chip=.25 if k == 3 else 0, iron=(.4, .3, .2), pool=.12, bands=((.0137, .0143, (.10, .15, .23)),) if k != 2 else ()); R = .1 - .002 * (k % 2)
        pl = loc(lathe("plate", rounded_line([(0, .003), (.050, .003), (.052, 0, .001), (.057, 0, .001), (.058, .004, .001), (.068, .0065, .006), (R - .001, .0145), (R, .0165, .0012), (R - .002, .0178, .001), (.069, .0105, .008), (.056, .0068, .006), (0, .0062)], 4), m, 56, "z")); lean = .13
        P.append(at(pl, T(3.962 - k * .0235, 5.00 - .006 * (k % 2), SH + .0262 + .0035 + R * math.cos(lean)) @ R3(0, 0, .02 * k) @ R3(0, -(PI / 2 - lean), 0)))
    # jars: a stoneware crock, an enamelled tin, a spice jar
    J = SH + .0262
    P.append(at(loc(turned([(0, 0), (.036, 0, .001), (.041, .005, .004), (.0425, .06, .03), (.042, .095, .02), (.034, .108, .01), (.0345, .118, .002), (.031, .1185, .001), (.031, .108), (0, .107)], glaze("crock", (.50, .40, .24), .24, speck=.7, dip=(.016, (.30, .19, .11)), bands=((.07, .073, (.10, .13, .2)), (.077, .078, (.10, .13, .2)))), 44)), T(3.905, 5.42, J)))
    t = glaze("canister", (.26, .032, .018), .17, chip=1.0, bands=((.082, .090, (.70, .62, .45)),), rim=(.0935, (.03, .03, .035))); P += [at(loc(o), T(3.9, 5.315, J)) for o in (turned([(0, 0), (.0355, 0, .002), (.037, .004, .002), (.037, .092, .001), (.0385, .0935, .001), (.0385, .096, .001), (.035, .097), (0, .097)], t, 44), at(turned([(.0395, .0), (.0395, .010, .002), (.030, .0155, .008), (.012, .0185, .004), (0, .019)], t, 44), T(0, 0, .0965)), at(turned([(0, 0), (.004, 0), (.0035, .005, .002), (.0085, .010, .004), (.0065, .016, .003), (0, .017)], t, 20), T(0, 0, .115)))]
    P.append(at(loc(turned([(0, 0), (.030, 0, .001), (.038, .008, .008), (.0405, .05, .03), (.036, .10, .03), (.0285, .125, .01), (.030, .134, .002), (.026, .1345, .001), (.026, .125), (0, .124)], glaze("tall", (.66, .59, .44), .16, dip=(.034, clay), pool=.4, stain=.25), 44)), T(3.905, 5.225, J)))
    # a crock of wooden spoons by the window
    P.append(at(loc(turned([(0, .002), (.045, .002), (.047, 0, .001), (.051, .001, .002), (.055, .012, .01), (.056, .07, .03), (.052, .118, .01), (.0555, .127, .003), (.0525, .132, .002), (.048, .127, .002), (.048, .11), (.049, .02, .01), (0, .012)], glaze("spooncrock", (.55, .46, .31), .22, speck=.6, dip=(.028, (.33, .21, .12)), bands=((.088, .092, (.12, .10, .08)),), stain=.3), 48)), T(3.93, 3.315, .9258)))
    # ceramic buttons in the tap's crosses
    w = glaze("button", (.80, .76, .67), .1, crack=.6)
    for s in (-1, 1): P.append(at(loc(turned([(0, .004), (.0088, .0045), (.0088, .0078, .001), (.006, .0098, .003), (0, .0104)], w, 24)), T(3.945, 3.9 + s * .085, .926 + .104)))
    return P
add("ware", *crockery())
def kettle():
    m = glaze("kettle", (.012, .036, .044), .14, knocks=(((3.605, 4.622, .948), .0055), ((3.612, 4.60, .935), .004), ((3.632, 4.61, 1.045), .003)), chip=.95, speck=.0, pool=.3, rim=None); lt = glaze("kettlerim", (.03, .03, .034), .25, chip=.4); P = []; KM = T(3.70, 4.655, .9258)
    P.append(loc(turned([(0, .002), (.080, .002), (.084, 0, .001), (.092, .003, .004), (.1015, .02, .014), (.1015, .05, .02), (.090, .098, .035), (.066, .124, .012), (.056, .128), (.0545, .131, .001), (.050, .131)], m, 56))); P.append(loc(turned([(.0615, .1255), (.0622, .1275, .001), (.0615, .1295, .001), (.0575, .1295)], lt, 48)))
    P.append(loc(turned([(.0585, .1285), (.0595, .1305, .001), (.0575, .134, .003), (.034, .146, .014), (.010, .1495), (0, .15)], m, 48))); P.append(loc(turned([(0, .148), (.006, .149), (.0052, .154, .002), (.0125, .160, .004), (.0125, .167, .004), (.006, .1705, .002), (0, .171)], lt, 24)))
    a = 2.18; ca, sa = math.cos(a), math.sin(a); q = lambda r, z: (r * ca, r * sa, z)
    s = horn("spout", [q(.078, .034), q(.108, .052), q(.128, .088), q(.143, .118), q(.158, .129)], [.0235, .021, .0155, .0118, .0112], m, 20, 7, 1.0, False); K.mod(s, "SOLIDIFY", thickness=.0016, offset=-1); P.append(loc(K.real(s))); P.append(loc(horn("lip", [q(.1555, .1275), q(.1583, .1293), q(.1597, .1302)], [.0126, .0128, .0122], lt, 20, 2, 1.0)))
    # ears and the bail
    b = a + PI / 2; cb, sb = math.cos(b), math.sin(b)
    for e in (-1, 1): P.append(loc(at(K.real(box("ear", -.007, .007, -.0018, .0018, -.012, .014, lt, .0016)), T(e * .0815 * cb, e * .0815 * sb, .119) @ R3(0, 0, b + PI / 2))))
    # it stands across the spout, up over the lid
    arch = [(.0835, .124), (.086, .150), (.078, .190), (.055, .215), (.036, .2195)]
    for e in (-1, 1): P.append(loc(horn("bail", [(e * r * cb, e * r * sb, z) for r, z in arch], .0028, lt, 10, 6)))
    for o in P: at(o, KM)
    grip = turned([(0, -.038), (.0065, -.038, .002), (.0092, -.03, .006), (.0108, 0, .02), (.0092, .03, .006), (.0065, .038, .002), (0, .038)], plain("grip", (.30, .145, .06), .4, .4, .3), 20, "x"); grain(grip, 0); add("wood", at(grip, KM @ T(0, 0, .2195) @ R3(0, 0, b))); return P
add("ware", *kettle())

def pendant():
    """An enamelled shade over the sink on its brass holder and a cloth-covered cord; the bulb is house.js's."""
    m = glaze("shade", (.030, .052, .040), .16, chip=.6, pool=.2); w = glaze("shadein", (.70, .64, .52), .22, stain=.2, pool=.08); k = glaze("cord", (.055, .040, .026), .85); rim = glaze("shaderim", (.02, .02, .022), .25, chip=.5); A = T(3.6, 3.9, 1.99); P = []
    out = rounded_line([(.142, .0), (.139, .010, .006), (.120, .034, .02), (.078, .062, .02), (.040, .078, .012), (.034, .106, .004), (.026, .110)], 5)
    P.append(at(loc(lathe_open(out, m)), A)); P.append(at(loc(lathe_open([(r - .0016, z - .0010) for r, z in out][::-1], w)), A)); P.append(at(loc(turned([(.1435, -.0022), (.1450, 0, .001), (.1435, .0022), (.1395, .0012), (.1395, -.0012), (.1435, -.0022)], rim, 56)), A))
    P.append(loc(horn("cord", [(3.6, 3.9, 2.155), (3.6005, 3.9004, 2.5), (3.5995, 3.8998, 3.0), (3.6, 3.9, 3.5)], .0036, k, 8, 10, up=(1, 0, 0)))); b = metal("holder", (.90, .64, .30), (.40, .24, .10), .3, .55, .5)
    add("brass", at(turned([(.012, .02), (.0265, .055, .003), (.0265, .108, .002), (.031, .110, .001), (.031, .116, .002), (.0225, .119, .002), (.0225, .142, .003), (.0135, .152, .004), (.0085, .168, .002), (0, .169)], b, 32), A)); return P
def lathe_open(pr, m, n=56):
    V = [(r * math.cos(2 * PI * k / n), r * math.sin(2 * PI * k / n), z) for r, z in pr for k in range(n)]; o = K.mesh("open", V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(pr) - 1) for k in range(n)], m); return o
add("ware", *pendant())

# ---- wood that stands about: shelf, brackets, a board, lids, spoons, brush ----
def about():
    sh = plain("shelf", (.34, .185, .085), .5, 1.0, .5); P = []; ya, yb = 4.84, 5.54; s = stick(.195, yb - ya, .0265, 1, sh, .003, 16, .0008); P.append(at(s, T(3.9, 5.19, SH + .0128)))
    P.append(at(stick(.012, yb - ya - .02, .012, 1, sh, .003, 10, .0005), T(3.824, 5.19, SH + .031))) # a bead, so nothing walks off
    br = plain("bracket", (.27, .14, .062), .55, .8, .45)
    for y in (4.93, 5.35):
        out = [(3.835, SH - .0005), (3.835, SH - .024)] + [(3.985 - .135 * (1 - k / 9), SH - .024 - .125 * (k / 9) ** 2.2 - .003 * math.sin(k * .7)) for k in range(1, 10)] + [(3.985, SH - .175), (4.012, SH - .175), (4.012, SH - .0005)]
        o = plate("bracket", [rounded(out, .006, 2)], .011, -y, br, .002); at(o, T(0, 2 * y, 0)); P.append(grain(o, 0))
    # a bread board leaning at the logs, a hole in its handle; its face dished and cut
    bd = plain("lean", (.44, .25, .115), .5, .9, .42); w, h = .112, .30; L = rounded([(-w, 0, .02), (w, 0, .02), (w, h - .075, .035), (.030, h - .045, .03), (.026, h + .035, .024), (-.026, h + .035, .024), (-.030, h - .045, .03), (-w, h - .075, .035)], .02, 6)
    o = plate("board", [L, [(.011 * math.cos(t), h + .008 + .011 * math.sin(t)) for t in [k * PI / 8 for k in range(16)]]], .0105, 0, bd, .003); grain(o, 2); P.append(at(o, T(3.935, 4.435, .9262) @ R3(0, .165, 0) @ R3(0, 0, PI / 2) @ R3(.0, .0, 0)))
    ck = plain("cork", (.40, .25, .135), .75, .35, .2)
    for y, z, r in ((5.42, .1185, .0325), (5.225, .1345, .0275)): P.append(at(grain(turned([(0, -.008), (r - .003, -.008), (r - .001, .001), (r + .002, .002, .001), (r + .0025, .013, .003), (0, .0145)], ck, 28), 0), T(3.905, y, SH + .0262 + z)))
    # spoons and a spatula
    sp = plain("spoon", (.46, .29, .15), .6, .5, .25); bx, by, bz = 3.93, 3.315, .942
    for k, (a, tilt, l, kind) in enumerate(((.4, .20, .265, 0), (2.3, .24, .28, 1), (3.9, .17, .25, 0), (5.2, .26, .24, 2))):
        s = [horn("stem", [(0, 0, 0), (0, 0, l * .5), (0, 0, l * .8), (0, 0, l * .86)], [.0052, .0046, .0055, .0075], sp, 10, 4, .8)]
        if kind == 2: b = plate("blade", [rounded([(-.009, l * .8), (.009, l * .8), (.023, l * .93), (.022, l * 1.12), (-.024, l * 1.15), (-.023, l * .93)], .01, 4)], .0028, 0, sp, .0016)
        else:
            b = lathe("bowl", rounded_line([(0, -.004), (.010, -.0035), (.0185, .0005, .004), (.0215, .005, .001), (.0200, .0056, .001), (.0165, .0025, .005), (0, -.0005)], 4), sp, 28, "z"); at(b, T(0, 0, l * .82 + .028) @ R3(PI / 2 + .12, 0, 0) @ Matrix.Diagonal((1.0, 1.4, 1.25, 1)))
        s.append(b); M = T(bx - .026 * math.cos(a), by - .026 * math.sin(a), bz) @ R3(0, 0, a) @ R3(0, tilt, 0) @ R3(0, 0, k * 1.7); P += [at(grain(q, 2), M) for q in s]
    # knife's handle, two scales; the brush's block
    hd = plain("scales", (.12, .06, .03), .42, .3, .3); o = plate("scale", [rounded([(-.012, .0115), (-.012, -.010), (-.05, -.0125), (-.095, -.0105), (-.116, -.015), (-.119, .004), (-.105, .0105), (-.06, .009)], .006, 4)], .0074, 0, hd, .003, "z"); P.append(at(grain(o, 0), KNIFE))
    bk = plain("brush", (.42, .25, .12), .6, .5, .3); o = plate("block", [rounded([(-.024, -.066), (.024, -.066), (.027, 0), (.022, .066), (-.022, .066), (-.027, 0)], .02, 5)], .0085, 0, bk, .004, "z"); P.append(at(grain(o, 1), BRUSH @ T(0, 0, .0285)))
    return P
BRUSH = T(3.968, 4.12, .9258) @ R3(0, 0, .12)
add("wood", *about())

# ---- soft things: bread, soap, bristles, the towel ----
def soft():
    P = []
    # crust: a round-ended loaf, slashed, floured; its cut face
    g = start("crust", .006, .05); f = g.noise(.012, 4, seed=21); top = g.ramp(g.lz, .01, .07); c = g.mix(g.ramp(g.math("ADD", g.math("MULTIPLY", g.mid, .6), g.math("MULTIPLY", top, .5)), .3, .85), (.52, .27, .095, 1), (.24, .092, .03, 1)); att = g.n("Attribute", attribute_name="slash").outputs["Fac"]
    c = g.mix(g.math("MULTIPLY", att, .85), c, (.62, .39, .17, 1)); fl = g.math("MULTIPLY", g.ramp(g.math("ADD", f, g.math("MULTIPLY", g.mid, .4)), .62, .82), g.math("MULTIPLY", top, g.math("SUBTRACT", 1.0, att))); c = g.mix(g.math("MULTIPLY", fl, .75), c, (.74, .64, .5, 1)); crust = done(g, c, g.math("ADD", .55, g.math("MULTIPLY", fl, .35)), g.math("ADD", g.math("MULTIPLY", f, .0022), g.math("MULTIPLY", g.fine, .0007)), .9, .3)
    g = start("crumb", .002, .03); v = g.n("TexVoronoi", {"Vector": g.n("Mapping", {"Vector": g.n("VectorMath", {0: g.pos, 1: g.n("VectorMath", {0: g.n("TexNoise", {"Vector": g.pos, "Scale": 90.0}).outputs[1], "Scale": .012}, operation="SCALE")}, operation="ADD"), "Scale": (125, 125, 170)}), "Scale": 1.0}).outputs[0]; big = g.n("TexVoronoi", {"Vector": g.n("Mapping", {"Vector": g.pos, "Scale": (52, 52, 78)}), "Scale": 1.0}).outputs[0]
    hole = g.math("MAXIMUM", g.ramp(v, .40, .22), g.ramp(big, .24, .15)); c = g.mix(g.math("MULTIPLY", hole, .65), (.70, .53, .29, 1), (.36, .205, .08, 1)); c = mul(g, c, g.math("ADD", .8, g.math("MULTIPLY", g.mid, .4))); crumb = done(g, c, .88, g.math("SUBTRACT", g.math("MULTIPLY", g.fine, .0004), g.math("MULTIPLY", hole, .0016)), .9, .2)
    LX, LY, LZ = .115, .064, .083
    def body(u, w): # u along, w round
        s = math.sin(u) ** .72; x = -math.cos(u) * LX; y = math.cos(w) * LY * s; z = math.sin(w); z = (LZ * z * s if z > 0 else z * .02 * s); q = Vector((x, y, z)); q += noise.noise_vector(q * 22 + Vector((5, 0, 0))) * .0045 * s + noise.noise_vector(q * 70) * .0012 * s
        sl = 0.0
        if z > .02:
            for k in (-.062, -.022, .02, .06): d = (x - k) - y * .55; e = abs(d) / .0085; sl = max(sl, max(0, 1 - e * e) * min(1, (z - .02) / .025))
            q.z -= sl * .0075; q += Vector((0, 0, .003 * math.sin(min(1, sl * 3) * PI))) if sl < .3 else Vector()
        q.z = max(q.z, 0); return q, sl
    NU, NW = 88, 64; cutx = .058
    def piece(xa, xb, name):
        V, S, F = [], [], []; us = [math.acos(-max(-1, min(1, x / LX))) for x in np.linspace(xa, xb, max(4, int(NU * (xb - xa) / (2 * LX))))]
        for u in us:
            for k in range(NW): q, s = body(u, 2 * PI * k / NW); V.append(q); S.append(s)
        n = len(us); F = [(i * NW + k, i * NW + (k + 1) % NW, (i + 1) * NW + (k + 1) % NW, (i + 1) * NW + k) for i in range(n - 1) for k in range(NW)]
        o = K.mesh(name, V, F, crust); o.data.materials.append(crumb); at_ = o.data.attributes.new("slash", "FLOAT", "POINT"); at_.data.foreach_set("value", S)
        def caps(b):
            b.verts.ensure_lookup_table(); A = b.verts[:]
            for i, x in ((0, xa), (n - 1, xb)):
                if abs(x) > LX * .985: continue
                R = [A[i * NW + k] for k in range(NW)]
                for v in R: v.co.x = x + noise.noise(v.co * 40) * .0008
                c0 = sum((v.co for v in R), Vector()) / NW; prev = R
                for t in (.955, .7, .4): nx = [b.verts.new(c0 + (v.co - c0) * t + Vector((noise.noise(v.co * 60 * t) * .0012 + (.0012 if t < .95 else 0) * (1 if i == 0 else -1), 0, 0))) for v in R]; [setattr(b.faces.new((prev[k], prev[(k + 1) % NW], nx[(k + 1) % NW], nx[k])), "material_index", 0 if t > .95 else 1) for k in range(NW)]; prev = nx
                b.faces.new(prev).material_index = 1
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return loc(bm(o, caps))
    BZ = .9635; P.append(at(piece(-LX, cutx, "loaf"), T(3.622, 3.455, BZ) @ R3(0, 0, 2.35)))
    P.append(at(at(piece(cutx + .001, cutx + .013, "slice"), T(-cutx - .007, 0, 0)), T(3.553, 3.553, BZ + .0066) @ R3(0, 0, .5) @ R3(0, PI / 2, 0) @ T(0, 0, -.04)))
    q = random.Random(3)
    for k in range(70): # crumbs, most of them by the cut
        a, r = q.uniform(0, 2 * PI), abs(q.gauss(0, .055)); x, y = 3.548 + r * math.cos(a) * .7, 3.50 + r * math.sin(a) * 1.3; on = 3.505 < x < 3.715 and 3.245 < y < 3.635; s = q.uniform(.0008, .0026)
        b = K.mesh("crumb", [Vector(v) * s * q.uniform(.6, 1.3) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -.5))], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], crumb if q.random() < .7 else crust)
        if x > 3.39: P.append(at(b, T(x, y, (BZ if on else .9256) + s * .4)))
    # soap in a dish: worn hollow, cracked, wet underneath
    g = start("soap", .004, .03); ck = g.ramp(g.noise(.03, 2, (.3, 2.2, 1), seed=31), .505, .5); ck = g.math("MULTIPLY", ck, g.ramp(g.noise(.03, 2, (.3, 2.2, 1), seed=31), .487, .492)); c = g.mix(g.ramp(g.mid, .3, .7), (.66, .55, .33, 1), (.52, .41, .22, 1)); c = g.mix(g.math("MULTIPLY", ck, .7), c, (.2, .14, .07, 1)); soap = done(g, c, .38, g.math("SUBTRACT", g.math("MULTIPLY", g.mid, .001), g.math("MULTIPLY", ck, .0006)), .8, .3)
    V, F = [], []; n, r = 28, 14
    for i in range(r + 1):
        f = -PI / 2 + PI * i / r
        for k in range(n): a = 2 * PI * k / n; e = lambda t, p: math.copysign(abs(t) ** p, t); x, y, z = .023 * e(math.cos(f), .45) * e(math.cos(a), .6), .037 * e(math.cos(f), .45) * e(math.sin(a), .6), .0115 * e(math.sin(f), .6); z -= (.0035 * math.exp(-(x / .013) ** 2 - (y / .026) ** 2) if z > 0 else 0); V.append((x, y, z))
    o = K.mesh("soap", V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(r) for k in range(n)], soap); bm(o, lambda b: bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)); K.fix(o); P.append(at(o, T(3.958, 3.525, .9258 + .0235) @ R3(.03, .05, .2)))
    # bristles in tufts
    g = start("bristle", .001, .02); br = done(g, g.mix(g.ramp(g.fine, .3, .7), (.50, .37, .19, 1), (.32, .21, .10, 1)), .8, None, 1, .5)
    for i in range(5):
        for j in range(13):
            x, y = (i - 2) * .0088, (j - 6) * .0092 + (i % 2) * .003
            if abs(y) > .058 or (abs(x) / .024) ** 2 + (y / .066) ** 4 > 1.05: continue
            sx, sy = x * .22 + q.gauss(0, .0016), y * .1 + q.gauss(0, .0016); P.append(at(horn("tuft", [(x + sx, y + sy, .0008 + q.uniform(0, .0008)), (x + sx * .4, y + sy * .4, .011), (x, y, .0225)], [.0042, .0034, .0024], br, 6, 2), BRUSH))
    return P
add("soft", *soft())
def dish():
    m = glaze("dish", (.62, .60, .50), .15, stain=.35, crack=.5); V, F = [], []; n = 40
    pr = rounded_line([(.70, .0), (.74, .0, .002), (.80, .003, .002), (1.0, .0165, .004), (.985, .0185, .001), (.95, .0175, .001), (.76, .0078, .006), (0, .0068)], 4)
    for r, z in pr:
        for k in range(n): a = 2 * PI * k / n; V.append((.038 * r * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), .055 * r * math.copysign(abs(math.sin(a)) ** .8, math.sin(a)), z))
    o = K.mesh("dish", V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(pr) - 1) for k in range(n)], m); bm(o, lambda b: bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)); K.fix(o); L = [o]
    for k in (-1, 0, 1): L.append(horn("rib", [(-.022, k * .018, .0075), (0, k * .018, .0092), (.022, k * .018, .0075)], .0028, m, 8, 4))
    return [at(loc(q), T(3.958, 3.525, .9258) @ R3(0, 0, .08)) for q in L]
add("ware", *dish())
def towel():
    g = start("linen", .001, .05); q = g.n("SeparateXYZ", {0: g.n("UVMap", uv_map="gr").outputs[0]}).outputs; u, v = q[0], q[1] # (u along its length, v across)
    a, b = g.math("SINE", g.math("MULTIPLY", u, 2 * PI / .0024)), g.math("SINE", g.math("MULTIPLY", v, 2 * PI / .0024)); wv = g.math("MULTIPLY", a, b); slub = g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", u, 30.0), 1: g.math("MULTIPLY", v, 900.0)}), "Scale": 1.0, "Detail": 2}).outputs[0]; sl2 = g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", u, 900.0), 1: g.math("MULTIPLY", v, 30.0)}), "Scale": 1.0, "Detail": 2}).outputs[0]
    c = g.mix(g.ramp(g.math("ADD", slub, sl2), .75, 1.3), (.56, .455, .30, 1), (.72, .62, .45, 1))
    for z0, z1, col in ((.605, .612, 0), (.622, .650, 0), (.660, .667, 0), (.070, .077, 0), (.087, .115, 0)): c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(u, z0 - .0008, z0 + .0008), g.ramp(u, z1 + .0008, z1 - .0008)), g.math("ADD", .82, g.math("MULTIPLY", wv, .16))), c, (.24, .022, .014, 1))
    c = g.mix(g.math("MULTIPLY", g.ramp(g.big, .5, .75), .25), c, (.40, .30, .18, 1)); hem = g.math("MULTIPLY", g.math("MAXIMUM", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", u, .016)), .0012, .0004), g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", u, .704)), .0012, .0004)), g.ramp(g.math("SINE", g.math("MULTIPLY", v, 1500.0)), -.2, .2)); c = g.mix(g.math("MULTIPLY", hem, .5), c, (.30, .22, .14, 1))
    m = done(g, c, .92, g.math("ADD", g.math("MULTIPLY", wv, .00016), g.math("SUBTRACT", g.math("MULTIPLY", g.math("ADD", slub, sl2), .00035), g.math("MULTIPLY", hem, .0008))), .9, .35, shade=.55)
    W, L, NU, NV = .33, .72, 120, 56; YC = 3.785; V = []; up = .19 # up: how much hangs inside
    for i in range(NU + 1):
        s = L * i / NU
        for k in range(NV + 1):
            t = k / NV - .5; d = s - up; f = min(1, abs(d) / .25); y = YC + t * W * (.83 + .04 * f); wave = (math.sin(t * 19 + .6 + d * 2) + .55 * math.sin(t * 34 + 2 + d * 4)) * (.0025 + .0085 * f)
            r = .020; h = PI * r # over the rim, down both sides
            if d < -h / 2: x, z = 3.4245 + .006 + abs(wave) * .8, .918 + (d + h / 2)
            elif d > h / 2: x, z = 3.3845 - .004 - abs(wave + .006), .918 - (d - h / 2)
            else: p = d / r; x, z = 3.4055 - math.sin(p) * (r + .003), .918 + math.cos(p) * (r + .001) * .9 + abs(wave) * .5
            V.append((x, y, z))
    n = NV + 1; o = K.mesh("towel", V, [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k) for i in range(NU) for k in range(NV)], m); l = o.data.uv_layers.new(name="gr")
    for lp in o.data.loops: i, k = divmod(lp.vertex_index, n); l.data[lp.index].uv = (L * i / NU, W * k / NV)
    pin = o.vertex_groups.new(name="pin"); pin.add([i * n + k for i in range(NU + 1) for k in range(n) if abs(L * i / NU - up) < .012], 1.0, "REPLACE")
    # what it lies on: the rim, the bowl's inside, the front and the doors below
    S = [K.real(box("c", 3.391, 3.4215, 3.5, 4.3, .70, .9315, None, .014, 4)), K.real(box("c", 3.434, 3.46, 3.5, 4.3, .14, .72))]
    for c_ in S: c_.modifiers.new("c", "COLLISION"); c_.collision.thickness_outer = .003; c_.collision.cloth_friction = 12
    k = o.modifiers.new("cloth", "CLOTH"); s = k.settings; s.quality = 8; s.mass = .22; s.tension_stiffness = 18; s.compression_stiffness = 18; s.shear_stiffness = 12; s.bending_stiffness = .6; s.vertex_group_mass = "pin"; s.pin_stiffness = 4; s.shrink_min = -.006; s.air_damping = 2; k.collision_settings.distance_min = .003; k.collision_settings.use_self_collision = True; k.collision_settings.self_distance_min = .003; k.point_cache.frame_end = 70
    f = K.OUT + "/kitchen-towel.npy" # (hung once: the simulation takes a while)
    if os.path.exists(f) and not os.environ.get("HANG"): o.modifiers.clear(); o.data.vertices.foreach_set("co", np.load(f)); o.data.update()
    else:
        for fr in range(1, 71): C.scene.frame_set(fr)
        o = K.real(o); a = np.empty(3 * len(o.data.vertices), np.float32); o.data.vertices.foreach_get("co", a); np.save(f, a)
    for c_ in S: D.objects.remove(c_)
    print("towel", [tuple(round(f(v.co[i] for v in o.data.vertices), 3) for f in (min, max)) for i in range(3)], flush=True)
    A = np.empty(3 * len(o.data.vertices), np.float32); o.data.vertices.foreach_get("co", A); A = A.reshape(NU + 1, n, 3); e = NU - 20; d = (A[e] - A[e - 12]) / 12; d[:, 2] = -L / NU * .985
    for i in range(e, NU + 1): A[i] = A[e] + d * (i - e) # (the hem's weight pulls its end straight)
    for i in range(NU + 1): # (over the rim and a hand below it the cloth lies smooth; its folds begin under that)
        w = 1 - min(1, max(0, (abs(L * i / NU - up) - .035) / .10)); w = w * w * (3 - 2 * w)
        if w: t = np.linspace(-1, 1, n); A[i][:, [0, 2]] += w * (np.stack([np.polyval(np.polyfit(t, A[i][:, c], 2), t) for c in (0, 2)], 1) - A[i][:, [0, 2]])
    o.data.vertices.foreach_set("co", A.ravel()); o.data.update(); vg = o.vertex_groups.new(name="hem")
    for i in range(NU + 1):
        for j in range(n): e = min(L * i / NU, L - L * i / NU); vg.add([i * n + j], 1.0 if e < .016 or j < 2 or j > n - 3 else .5, "REPLACE")
    back = m.copy(); back.name = "linenback"; o.data.materials.append(back); K.mod(o, "SOLIDIFY", thickness=.0028, offset=0, vertex_group="hem", material_offset=1); return K.real(o)
add("soft", towel())

# ---- one shape and one sheet for each kind ----
def unseen(L):
    """Takes away what no eye in the room can reach (backs, undersides, insides of closed boxes): the sheet is for the rest."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in L: n = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [tuple(n + i for i in p.vertices) for p in o.data.polygons]
    tree = BVHTree.FromPolygons(V, F); q = random.Random(5); W = []
    while len(W) < 70:
        d = Vector([q.gauss(0, 1) for _ in range(3)]).normalized()
        if d.x < .3 and d.z > -.55: W.append(d)
    for o in L:
        P, vs = o.data.polygons, o.data.vertices; gone = set()
        for p in P:
            c, n = p.center, p.normal; I = list(p.vertices); pts = [c] + [c.lerp(vs[i].co, .93) for i in (I if len(I) < 9 else I[::len(I) // 8])] + [c.lerp((vs[I[k - 1]].co + vs[I[k]].co) / 2, .93) for k in range(len(I)) if len(I) < 9 and p.area > 1e-3]
            if not any(d.dot(n) > .03 and tree.ray_cast(a + n * 2e-4, d, .7)[0] is None for a in pts for d in W): gone.add(p.index)
        def f(b): b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in gone], context="FACES")
        if gone: print("unseen", o.name, len(gone), "of", len(P), flush=True); bm(o, f)
def unwrap(o, margin, fresh):
    """As kit's, but the grain's own uv stays until the sheet is baked; kept on disk, since no two unwraps come out alike."""
    f = f"{K.OUT}/kitchen-uv-{o.name}.npy"
    if not fresh and os.path.exists(f):
        a = np.load(f)
        if len(a) == 2 * len(o.data.loops): l = o.data.uv_layers.new(name="uv"); l.data.foreach_set("uv", a); o.data.uv_layers.active = l; l.active_render = True; return
        print("NOTE", o.name, "has changed: its old sheet no longer fits", flush=True)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; l = o.data.uv_layers.new(name="uv"); o.data.uv_layers.active = l; l.active_render = True
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=margin, area_weight=.5, correct_aspect=True, rotate_method="AXIS_ALIGNED"); bpy.ops.object.mode_set(mode="OBJECT"); l, w = o.data.uv_layers["uv"], o.data.uv_layers.get("gr"); names = [m.name for m in o.data.materials]
    for p in o.data.polygons: # (the towel lies flat in its own weave, not cut up along its folds)
        if names[p.material_index] in ("linen", "linenback"):
            for j in p.loop_indices: q = w.data[j].uv; l.data[j].uv = (q[0] + (names[p.material_index] == "linenback"), q[1])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    l = o.data.uv_layers["uv"]; small = [i for i, m in enumerate(o.data.materials) if m.name in ("dark", "linenback")] # (seen through the gaps only: few dots)
    for p in o.data.polygons:
        if p.material_index in small:
            for j in p.loop_indices: l.data[j].uv *= .3
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin=margin); bpy.ops.object.mode_set(mode="OBJECT"); l = o.data.uv_layers["uv"]; a = np.empty(2 * len(o.data.loops), np.float32); l.data.foreach_get("uv", a); np.save(f, a)
NAME = dict(wood="kitchenwood", paint="kitchenpaint", ware="kitchenware", brass="kitchenbrass", soft="kitchensoft"); OBJ = {}
if __name__ == "__main__":
    import time; t0 = time.time()
    for k, L in BIN.items(): OBJ[k] = K.join(("metal" if k == "brass" else "") + NAME[k], L, {"paint": 30, "wood": 40, "ware": 50, "brass": 40, "soft": 60}[k]); print(k, K.tris(OBJ[k]), "triangles", flush=True)
    unseen([o for k, o in OBJ.items() if k != "soft"])
    if os.environ.get("LOOK"): # shapes and paint before any baking
        for i, v in enumerate(os.environ["LOOK"].split(";")): e = [float(q) for q in v.split(",")]; K.look(f"/tmp/s/look{i}.png", e[:3], e[3:6], e[6] if len(e) > 6 else 35, (900, 640), (-.6, .25, .65), 10)
        print("look", time.time() - t0); sys.exit()
    for k, o in OBJ.items():
        unwrap(o, .0012, WHICH is None or k in WHICH)
        if WHICH is None or k in WHICH: K.sheet(o, NAME[k], SIZE * 3 // 2 if k == "wood" else SIZE); print(k, round(time.time() - t0), "s", flush=True)
        else: m = D.materials.new(NAME[k]); o.data.materials.clear(); o.data.materials.append(m); [setattr(p, "material_index", 0) for p in o.data.polygons]
        m = o.data.materials[0]; m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.1 * len(m.name) / 2, .1 * list(OBJ).index(k), .5, 1) # (sheets that differ only in name would be packed as one)
        for q in [q.name for q in o.data.uv_layers if q.name != "uv"]: o.data.uv_layers.remove(o.data.uv_layers[q])
        for a in ("loc", "slash"):
            if o.data.attributes.get(a): o.data.attributes.remove(o.data.attributes[a])
    K.packs({NAME[k]: (9999, 512 if k == "brass" else 1280 if k == "wood" else 1024) for k in OBJ if WHICH is None or k in WHICH}, (170, 160), (115, 80))
    K.savetoned("kitchen", list(OBJ.values()), "pack.mjs", .5, .0005)
