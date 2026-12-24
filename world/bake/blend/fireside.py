# The fireside: a steel-string guitar as one is built (bookmatched spruce,
# sunburst, bound edges, carved heel), leaning on the pile of logs he sits on,
# the second log, the field stones round the fire and the charred wood in it.
#   python fireside.py guitar|logs|stones|char [sheet size, 0: only a look] [samples]
# -> models/fire-<part>.glb, textures/built/fire-<part>.ktx2 (fireside.js, and
# fire.js for the char). Metres, origin at (4, 0, 19.2) of the place: Blender's
# (x, y, z) = the place's (x - 4, 19.2 - z, y). Scans: Poly Haven, CC0.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, numpy as np, bpy, bmesh
from kit import box, tube, lathe, plate, rounded, inset, D, C
from mathutils import Matrix, Vector, noise as N3
import trunks as TR
WHAT = sys.argv[1]; SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 0; K.start(int(sys.argv[3]) if len(sys.argv) > 3 else 6); PI = math.pi
LOG = dict(x=0, y=.8, w=2.33, ry=.06); LOG2 = dict(x=2.05, y=-1.4, w=1.9, r=.21, ry=1.35); FIRE = (0, -.8)
h1 = lambda n: (math.sin(n * 127.1 + 11.7) * 43758.5453) % 1

# ---- logs -----------------------------------------------------------------
# every log carries its own measures on its corners: "m" = (turns round it, metres along, which) on the bark, (across, up, 10 + which) in radii on a sawn end
def log(name, L, r, seed, mats, na=44, step=.055, flat=None, bend=.012):
    """Along x, its middle at the origin. flat: [x0, x1, height over its middle] a seat hewn on its back."""
    nx = max(6, int(L / step)); V, F, M, U = [], [], [], []
    def rad(a, x):
        p = Vector((x * .9 + seed * 3.7, math.cos(a) * .7, math.sin(a) * .7 + seed)); return r * (1 + .075 * N3.noise(p) + .035 * N3.noise(p * 2.7) + .02 * math.sin(a * 2 + seed))
    mid = lambda x: (bend * math.sin(x * 1.9 + seed), bend * .7 * math.sin(x * 2.6 + seed * 2))
    def ring(x, k, dx=0.0):
        cy, cz = mid(x); o = len(V)
        for i in range(na):
            a = 2 * PI * i / na; q = rad(a, x) * k; y, z = cy + q * math.cos(a), cz + q * math.sin(a)
            if flat and flat[0] < x < flat[1]: z = min(z, flat[2] + .004 * N3.noise(Vector((x * 9, y * 9, seed))))
            V.append((x + dx + (.006 * N3.noise(Vector((y * 14, z * 14, seed + x))) if dx or k < 1 else 0), y, z))
        return o
    xs = [-L / 2 + L * i / nx for i in range(nx + 1)]; R = [ring(x, 1) for x in xs]
    for j in range(nx):
        for i in range(na): i2 = (i + 1) % na; F.append((R[j] + i, R[j + 1] + i, R[j + 1] + i2, R[j] + i2)); M.append(0); U.append([(i / na, xs[j], seed), (i / na, xs[j + 1], seed), ((i + 1) / na, xs[j + 1], seed), ((i + 1) / na, xs[j], seed)])
    for s, x in ((-1, xs[0]), (1, xs[-1])): # the end: the bark's own thickness first, then the wood standing a little proud
        P = [R[0] if s < 0 else R[-1], ring(x, .955, .003 * s), ring(x, .93, .007 * s), ring(x, .62, .008 * s), ring(x, .3, .006 * s)]; c = len(V); V.append((x + s * .007, *mid(x))); cy, cz = mid(x)
        uv = lambda v: ((V[v][1] - cy) / r, (V[v][2] - cz) / r, 10 + seed + s * .31)
        for j in range(4):
            for i in range(na): i2 = (i + 1) % na; f = (P[j] + i, P[j + 1] + i, P[j + 1] + i2, P[j] + i2); f = f if s < 0 else f[::-1]; F.append(f); M.append(1); U.append([uv(v) for v in f])
        for i in range(na): f = (P[4] + i, c, P[4] + (i + 1) % na); f = f if s < 0 else f[::-1]; F.append(f); M.append(1); U.append([uv(v) for v in f])
    o = K.mesh(name, V, F); K.fix(o)
    for m in mats: o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", M); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); k = {tuple(sorted(f)): (f, u) for f, u in zip(F, U)}
    for p in o.data.polygons:
        f, u = k[tuple(sorted(p.vertices))]; q = dict(zip(f, u))
        for li in p.loop_indices: a.data[li].vector = q[o.data.loops[li].vertex_index]
    o.data.shade_smooth(); return o
class G(K.G):
    def __init__(s, n): super().__init__(n); s.pos = s.n("NewGeometry").outputs["Position"]; s.nrm = s.n("NewGeometry").outputs["Normal"]
    def sep(s, v): return s.n("SeparateXYZ", {0: v}).outputs
    def grey(s, v): return s.n("CombineColor", {0: v, 1: v, 2: v}).outputs[0]
    def img(s, i, vec, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), **k):
        q = s.n("TexImage", {"Vector": s.n("Mapping", {"Vector": vec, "Scale": scale, "Location": loc, "Rotation": rot})}, **k); q.image = i; return q.outputs[0]
    def shut(s, d=.12): return s.math("SUBTRACT", 1.0, s.n("AmbientOcclusion", {"Distance": d}, samples=8).outputs["AO"])
    def near(s, r, a=.01, b=.2): return s.ramp(s.math("SUBTRACT", 1.0, s.n("VectorMath", {0: s.nrm, 1: s.n("Bevel", {"Radius": r}, samples=6).outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), a, b)
    def done(s, c, r, h=None, dist=1.0, bev=None):
        nn = s.n("Bevel", {"Radius": bev}, samples=6).outputs[0] if bev else s.nrm
        if h is not None: nn = s.n("Bump", {"Strength": 1.0, "Distance": dist, "Height": h, "Normal": nn}).outputs[0]
        b = s.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": 0.0, "Normal": nn}); s.n("OutputMaterial", {"Surface": b}); return s.m
SEAT = (-.05, .75, .092) # (hewn on the front one of the upper two, and less on the other)
PILE = [(-.27, .13, .14, "pine", -.05, .35), (.005, .13, .135, "plates", -.2, 0), (.28, .13, .14, "furrow", -.02, .22), (-.135, .355, .132, "plates", .06, .05), (.14, .355, .128, "furrow", .12, .3)] # (y, z, thick, which bark, how much of it gone, how mossy)
two_at = lambda: Matrix.Translation((LOG2["x"], LOG2["y"], LOG2["r"] - .012)) @ Matrix.Rotation(LOG2["ry"], 4, "Z")
SCAN = dict(pine="pine_bark", plates="bark_willow_02", furrow="bark_brown_02")
def second(mats=()): return TR.trunk("two", LOG2["w"], LOG2["r"], 9.4, mats, SCAN["pine"], two_at(), na=104, flat=(-.5, .45, .185), thick=.013, bare=-.05, moss=.12, checks=3, strips=12)
def seats():
    """The pile he sits on and the second log, with their stubs of branches and what grows on them."""
    sw = TR.sawn(); soot = (FIRE, 2.0); B = dict(pine=TR.bark("pine", SCAN["pine"], .14, 1.25, .62, (1, .97, .9), .3, .010, soot=soot), plates=TR.bark("plates", SCAN["plates"], .133, 1.05, .8, (1, .95, .88), .2, .010, soot=soot), furrow=TR.bark("furrow", SCAN["furrow"], .134, 1.3, .6, (1, .95, .86), .35, .010, soot=soot), big=TR.bark("big", SCAN["pine"], .21, 1.2, .6, (1, .95, .87), .35, .012, soot=soot))
    pm = Matrix.Translation((LOG["x"], LOG["y"], 0)) @ Matrix.Rotation(LOG["ry"], 4, "Z"); L = []
    for i, (y, z, r, k, bare, moss) in enumerate(PILE):
        W_ = LOG["w"] - .08 - ((i * .37) % 1) * .16; dx = (((i * .61) % 1) - .5) * .1; f = (SEAT[0] - dx, SEAT[1] - dx, SEAT[2] + (.012 if i == 4 else 0)) if i > 2 else None
        L.append(TR.trunk("log", W_, r, i * 1.7 + 1, (B[k], sw), SCAN[k], pm @ Matrix.Translation((dx, -y, z)), flat=f, bare=bare, moss=moss))
    L.append(second((B["big"], sw))); T2 = two_at() # (branches cut off short, each in its own bark)
    for m, l, r, tip, turn, k, sd in ((T2 @ Matrix.Translation((.66, -.07, .22)), .13, .030, 1.15, .3, "big", 5.5), (T2 @ Matrix.Translation((-.62, .15, .17)), .09, .022, .75, 1.0, "big", 6.2), (pm @ Matrix.Translation((-.62, .19, .465)), .08, .024, .85, .8, "plates", 7.3), (pm @ Matrix.Translation((.93, .40, .19)), .08, .02, .35, 1.4, "pine", 8.1)):
        L.append(TR.trunk("stub", l, r, sd, (B[k], sw), SCAN[k if k != "big" else "pine"], m @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-tip, 4, "Y"), na=20, step=.02, bend=0, thick=.004, checks=1, strips=2, block=99))
    F_ = TR.shelf(); F2 = TR.shelf("shelf2", (.22, .20, .17)); H_ = lambda *a: (math.sin(sum(q * k for q, k in zip(a, (12.7, 78.2, 3.1)))) * 43758.5) % 1
    for q, (m, y, r, x0, n, mat) in enumerate(((pm, -.27, .147, -.95, 9, F_), (pm, -.27, .147, .72, 6, F2), (T2, 0, .222, -.72, 8, F2))): # tiers of them, on the damp side towards the ground
        for i in range(n):
            a = -.45 + .85 * H_(i, q) ; x = x0 + (H_(i, q, 1) - .5) * .34; w = .018 + .026 * H_(i, q, 2); out = Matrix.Rotation(-a, 4, "X"); z = (.13 if q < 2 else 0)
            for side in ((1,) if q < 2 else (-1,)):
                p = Vector((x, side * (-1) * (r - .010) * math.cos(a) + (-y if q < 2 else 0), z + (r - .010) * math.sin(a))); L.append(TR.fungus((mat,), w, w * .85, m @ Matrix.Translation(p) @ Matrix.Rotation(0 if side > 0 else PI, 4, "Z") @ Matrix.Rotation((H_(i, q, 3) - .5) * .3, 4, "Y") @ Matrix.Rotation(.12, 4, "X"), i + q * 9.0))
    return L

# ---- the guitar -------------------------------------------------------------
# Its own frame: x across, z up from the tail, its face to -y. A 648 mm string, fourteen frets clear of the body.
SADDLE, NUT, HOLE, RH, F0, FACE = .211, .859, .350, .0505, .404, -.052; LEAN = math.radians(14)
HALF = [(0, 0), (.055, .0035), (.108, .019), (.152, .05), (.183, .094), (.196, .146), (.189, .2), (.168, .25), (.142, .295), (.1255, .335), (.1235, .366), (.1315, .402), (.1425, .434), (.1435, .46), (.129, .484), (.098, .4985), (.055, .5045), (.028, .505)]
def outline(n):
    P = HALF + [(-x, z) for x, z in HALF[:0:-1]]; Q = []; N = len(P)
    for i in range(N): # (a smooth line through them)
        a, b, c, d = (Vector(P[(i + k) % N]) for k in (-1, 0, 1, 2))
        for k in range(12): t = k / 12; Q.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    L = [0]; [L.append(L[-1] + (Q[(i + 1) % len(Q)] - Q[i]).length) for i in range(len(Q))]; out = []; j = 0
    for k in range(n):
        s = L[-1] * k / n
        while L[j + 1] < s: j += 1
        out.append(tuple(Q[j].lerp(Q[(j + 1) % len(Q)], (s - L[j]) / (L[j + 1] - L[j]))))
    return out
def loops(name, P, steps, m, cap=False):
    """Rings of a closed line: steps [(how far in, y or f(x, z) -> y)]."""
    n = len(P); V, F = [], []
    for d, y in steps:
        for x, z in inset(P, d): V.append((x, y(x, z) if callable(y) else y, z))
    for j in range(len(steps) - 1): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    if cap: F.append(tuple(range((len(steps) - 1) * n, len(steps) * n)))
    o = K.mesh(name, V, F, m); K.fix(o); return o
def burst(OUTL):
    """How far in from the edge, 0 at it to 1 at 0.13 m: a picture 0.5 m wide."""
    from PIL import Image, ImageDraw
    from PIL import ImageFilter
    n = 512; im = Image.new("L", (n, n), 0); ImageDraw.Draw(im).polygon([((x / .52 + .5) * n, (1 - (z + .007) / .52) * n) for x, z in OUTL], fill=255); a = np.asarray(im) > 0; ys, xs = np.nonzero(a); E = np.array([((x / .52 + .5) * n, (1 - (z + .007) / .52) * n) for x, z in outline(700)]); d = np.zeros((n, n), np.float32)
    for i in range(0, len(ys), 4000): p = np.stack([xs[i:i + 4000], ys[i:i + 4000]], 1); d[ys[i:i + 4000], xs[i:i + 4000]] = np.sqrt(((p[:, None] - E[None]) ** 2).sum(2)).min(1)
    f = K.OUT + "/burst.png"; Image.fromarray((np.clip(d / n * .52 / .13, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)).save(f); q = D.images.load(f, check_existing=False); q.colorspace_settings.name = "Non-Color"; return q
def lacquer(name, scan, size, tint, along="z", rough=.17, wear=.5, grain=.00012, kind=None, img=None, val=1.0, sat=1.0):
    """Wood under a film: a veneer scan with its grain along one way, matched at the middle, tinted; the film dulled by hands, scratched, chipped to the wood at the edges."""
    g = G(name); p = g.sep(g.pos); u = K.scan(scan); ax = g.math("ABSOLUTE", p[0]); X = g.math("ADD", ax, g.math("MULTIPLY", p[1], .9)) if kind == "side" else ax if kind in ("top", "back") else g.math("ADD", p[0], p[1])
    wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(.3, 2, seed=4), .5), .01); at = g.n("CombineXYZ", {0: g.math("DIVIDE", p[2], size * 2.2), 1: g.math("DIVIDE", g.math("ADD", X, wob), size)}) # (these scans run their grain along u)
    c = g.n("HueSaturation", {"Color": g.img(u["c"], at), "Saturation": sat, "Value": val}).outputs[0]; H = g.img(u["h"], at) if "h" in u else g.noise(.002, 2, (1, 1, .05)); mid, fine = g.noise(.045, 5, seed=2), g.noise(.004, 3, seed=6); c = g.mix(1.0, c, (*tint, 1), "MULTIPLY"); r = rough; bare = 0.0
    if kind == "top":
        d = g.img(img, g.n("CombineXYZ", {0: g.math("ADD", g.math("DIVIDE", p[0], .52), .5), 1: g.math("DIVIDE", g.math("ADD", p[2], .007), .52)}), extension="EXTEND"); d = g.math("ADD", d, g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .05)) # the sunburst, sprayed by hand
        c = g.mix(1.0, c, g.mix(g.ramp(d, .62, 1.0), (.75, .33, .085, 1), (1.0, .72, .37, 1)), "MULTIPLY"); c = g.mix(g.ramp(d, .72, .34), c, g.mix(1.0, c, (.34, .115, .045, 1), "MULTIPLY")); c = g.mix(g.ramp(d, .36, .08), c, (.022, .012, .009, 1))
        silk = g.noise(.012, 3, (.5, 1, 2.2), seed=9); c = g.mix(g.math("MULTIPLY", g.ramp(silk, .5, .8), g.math("MULTIPLY", g.ramp(d, .4, .9), .22)), c, g.mix(1.0, c, (1.35, 1.3, 1.2, 1), "MULTIPLY"))
        # the rosette: rings of ebony, maple and a rope of two woods
        dx, dz = p[0], g.math("SUBTRACT", p[2], HOLE); R = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", dx, dx), g.math("MULTIPLY", dz, dz))); an = g.math("ARCTAN2", dz, dx)
        band = lambda a, b: g.math("MULTIPLY", g.math("GREATER_THAN", R, a), g.math("LESS_THAN", R, b)); rope = g.math("GREATER_THAN", g.math("FRACT", g.math("ADD", g.math("MULTIPLY", an, 84 / (2 * PI)), g.math("MULTIPLY", g.math("SUBTRACT", R, .061), 260))), .5)
        for a, b, k in ((.0555, .0705, (.05, .03, .02, 1)), (.0562, .0570, (.55, .42, .26, 1)), (.0578, .0586, (.55, .42, .26, 1)), (.0674, .0682, (.55, .42, .26, 1)), (.0690, .0698, (.55, .42, .26, 1))): c = g.mix(band(a, b), c, k)
        c = g.mix(band(.0592, .0668), c, g.mix(rope, (.33, .17, .07, 1), (.60, .47, .29, 1)))
        # worn: dull and pale where the arm lies over the edge, the film rubbed through under the plectrum
        arm = g.math("SUBTRACT", 1.0, g.ramp(g.n("VectorMath", {0: g.n("CombineXYZ", {0: p[0], 2: p[2]}), 1: (-.186, 0, .2)}, operation="DISTANCE").outputs["Value"], .01, .085)); pick = g.math("SUBTRACT", 1.0, g.ramp(g.n("VectorMath", {0: g.n("CombineXYZ", {0: p[0], 2: p[2]}), 1: (.062, 0, .285)}, operation="DISTANCE").outputs["Value"], .01, .05))
        bare = g.math("MULTIPLY", g.ramp(g.math("ADD", g.math("MULTIPLY", g.math("MAXIMUM", arm, pick), .6), g.math("ADD", g.math("MULTIPLY", g.noise(.02, 6, (2.2, 1, .6), seed=19), .55), g.math("MULTIPLY", fine, .1))), .84, .93), .8); c = g.mix(g.math("MULTIPLY", bare, .75), c, (.36, .235, .125, 1)); r = g.math("ADD", rough, g.math("MULTIPLY", g.math("MAXIMUM", arm, pick), .2)); r = g.math("ADD", r, g.math("MULTIPLY", bare, .3))
    if name == "ebony": # (hollows the fingers have worn between the frets, grey where the strings rub)
        played = g.math("MULTIPLY", g.ramp(p[2], .60, .78), g.ramp(ax, .021, .012)); hol = g.math("MULTIPLY", played, g.ramp(g.noise(.014, 3, (1, 1, .6), seed=61), .42, .62)); c = g.mix(g.math("MULTIPLY", hol, .55), c, (.17, .125, .09, 1)); st = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("DIVIDE", g.math("ADD", p[0], .05), .0073)), .5)), .12, .04); c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", st, played), .35), c, (.26, .22, .18, 1)); r = g.math("SUBTRACT", rough, g.math("MULTIPLY", hol, .12))
    if kind == "back": c = g.mix(g.ramp(ax, .0032, .0026), c, g.mix(g.math("GREATER_THAN", g.math("FRACT", g.math("DIVIDE", p[2], .009)), .5), (.42, .30, .17, 1), (.07, .035, .02, 1)))
    # the film checked by forty winters: fine lines, most of them across the grain, dust in them; and rings and dents where it met buckles and tables
    q = g.n("Mapping", {"Vector": g.pos, "Scale": (1 / .075, 1 / .075, 1 / .017)}); q = g.n("VectorMath", {0: q, 1: g.n("VectorMath", {0: g.n("TexNoise", {"Vector": q, "Scale": 1.3, "Detail": 3}).outputs["Color"], 1: (.7, .7, .7)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    chk = g.n("TexVoronoi", {"Vector": q, "Scale": 1.0, "Randomness": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0]; chk = g.math("MULTIPLY", g.ramp(chk, .020, .007), g.math("MULTIPLY", g.ramp(g.noise(.11, 3, seed=44), .42, .6), wear)); c = g.mix(g.math("MULTIPLY", chk, .7), c, (.30, .22, .13, 1) if kind == "top" else (.10, .07, .045, 1))
    dent = g.math("MULTIPLY", g.ramp(g.noise(.004, 1, seed=52), .74, .8), g.ramp(g.noise(.07, 2, seed=53), .52, .66)); dent = g.math("MULTIPLY", dent, wear); c = g.mix(g.math("MULTIPLY", dent, .6), c, (.30, .19, .10, 1))
    scr = g.ramp(g.noise(.0016, 1, (1, 1, .02), seed=15), .74, .8); scr = g.math("MULTIPLY", scr, g.ramp(g.noise(.05, 3, seed=16), .5, .65)); ed = g.math("MULTIPLY", g.near(.002, .02, .25), g.ramp(g.math("ADD", mid, g.math("MULTIPLY", fine, .4)), .72, .8)); ed = g.math("MULTIPLY", ed, wear)
    c = g.mix(ed, c, (.38, .27, .16, 1)); c = g.mix(g.math("MULTIPLY", scr, .25), c, (.6, .5, .4, 1)); dirt = g.math("MULTIPLY", g.shut(.012), .7); c = g.mix(dirt, c, (.02, .013, .009, 1))
    r = g.math("ADD", r, g.math("ADD", g.math("MULTIPLY", g.ramp(mid, .4, .75), .16), g.math("ADD", g.math("MULTIPLY", scr, .2), g.math("ADD", g.math("MULTIPLY", ed, .4), g.math("MULTIPLY", chk, .3)))), clamp=True); h = g.math("ADD", g.math("ADD", g.math("MULTIPLY", H, grain), g.math("ADD", g.math("MULTIPLY", chk, -.00008), g.math("MULTIPLY", dent, -.0004))), g.math("ADD", g.math("MULTIPLY", scr, -.00004), g.math("MULTIPLY", ed, -.0003)))
    return g.done(c, r, h, bev=.0007)
def plain(name, col, rough, vary=.3, size=.01, dirt=.8, stretch=(1, 1, 1), bump=0.0, second=None):
    g = G(name); n = g.noise(size, 4, stretch, seed=len(name)); c = g.mix(n, tuple(k * (1 - vary) for k in col) + (1,), tuple(k * (1 + vary) for k in col) + (1,))
    if second: c = g.mix(g.ramp(g.noise(size * 1.7, 3, seed=31), .5, .62), c, (*second, 1))
    c = g.mix(g.math("MULTIPLY", g.shut(.008), dirt), c, (.025, .018, .013, 1)); return g.done(c, g.math("ADD", rough, g.math("MULTIPLY", n, .15)), g.math("MULTIPLY", n, bump) if bump else None, bev=.0005)
def guitar():
    NB = 128; O = outline(NB); fit = lambda z: .0 # O: the box seen from the front
    top = lacquer("top", "ash_veneer", .125, (.95, .86, .66), kind="top", img=burst(O), val=1.25, sat=.8); back = lacquer("back", "black_walnut_veneer_02", .16, (.43, .24, .15), kind="back", val=1.2, grain=.0002); sides = lacquer("sides", "black_walnut_veneer_02", .16, (.40, .22, .14), kind="side", val=1.2, grain=.0002)
    neckm = lacquer("neck", "black_walnut_veneer_02", .13, (.40, .235, .15), rough=.3, wear=.8, val=1.1, grain=.0002); face = lacquer("headface", "black_walnut_veneer_02", .1, (.20, .12, .085), rough=.2); ebony = lacquer("ebony", "black_walnut_veneer_02", .07, (.115, .08, .062), rough=.42, wear=.0, grain=.0002)
    cream = plain("cream", (.62, .52, .36), .3, .12, .02); bone = plain("bone", (.66, .60, .47), .35, .08, .01); dark = plain("dark", (.012, .009, .008), .9); pearl = plain("pearl", (.62, .64, .60), .18, .25, .004); nickel = plain("nickel", (.46, .44, .40), .25, .15, .01); fretm = plain("fret", (.50, .47, .41), .27, .15, .006, 1.0); bronze = plain("bronze", (.46, .27, .12), .33, .2, .0012, .3, (1, 1, 12), .00012); steel = plain("steel", (.48, .47, .45), .25, .12, .01, .2); shell = plain("shell", (.10, .035, .012), .16, .4, .008, .6, second=(.33, .13, .03))
    L = []; add = lambda o: (L.append(o), o)[1]; y0 = FACE; bk = lambda x, z: .050 - .012 * max(0, (z - .1) / .4); dome = lambda k: (lambda x, z: bk(x, z) + .013 * k) # the back leans in to the neck, and is arched
    add(plate("top", [inset(O, .0022), [(RH * math.cos(2 * PI * i / 48), HOLE + RH * math.sin(2 * PI * i / 48)) for i in range(48)]], .0014, y0 + .0014, top, .0002))
    add(loops("sides", O, [(.0002, y0 + .0062), (.0002, .0), (.0002, lambda x, z: bk(x, z) - .0062)], sides)); add(loops("bind", O, [(.0002, y0 + .0064), (-.0002, y0 + .006), (-.0002, y0 + .0016), (.0003, y0 + .0006), (.0012, y0 + .0001), (.0026, y0)], cream)); add(loops("bind", O, [(.0002, lambda x, z: bk(x, z) - .0064), (-.0002, lambda x, z: bk(x, z) - .006), (-.0002, lambda x, z: bk(x, z) - .0016), (.0012, lambda x, z: bk(x, z)), (.0028, lambda x, z: bk(x, z) + .0006)], cream))
    I0 = inset(O, .0026); V, F = [], []
    for s_, k in ((1, 0), (.94, .2), (.82, .52), (.62, .8), (.35, .97)): V += [(x * s_, bk(x * s_, .25 + (z - .25) * s_) + .0005 + .0125 * k, .25 + (z - .25) * s_) for x, z in I0]
    for j in range(4): F += [(j * NB + i, j * NB + (i + 1) % NB, (j + 1) * NB + (i + 1) % NB, (j + 1) * NB + i) for i in range(NB)]
    F.append(tuple(range(4 * NB, 5 * NB))); add(K.mesh("back", V, F, back)); K.fix(L[-1]); L[-1].data.flip_normals() if L[-1].data.polygons[0].normal.y < 0 else None
    for r in (.056,): add(loops("in", [(r * 1.6 * math.cos(2 * PI * i / 24), HOLE + r * 1.6 * math.sin(2 * PI * i / 24)) for i in range(24)], [(0, y0 + .003), (0, .03)], dark, True)).data.flip_normals() # (the dark in the box)
    add(plate("guard", [rounded([(.056, .322), (.0535, .305), (.044, .288), (.046, .262), (.074, .243), (.103, .238), (.119, .252), (.117, .288), (.098, .330), (.078, .362), (.066, .366), (.059, .345)], .02, 4)], .0006, y0 - .0005, shell, .0003))
    bel = rounded([(-.081, .188), (-.05, .1865), (0, .181), (.05, .1865), (.081, .188), (.083, .2), (.081, .2185), (.04, .2215), (-.04, .2215), (-.081, .2185), (-.083, .2)], .008, 3); add(plate("bridge", [bel], .0045, y0 - .0043, ebony, .002))
    add(box("saddle", -.037, .037, y0 - .0122, y0 - .006, SADDLE - .0014, SADDLE + .0014, bone, .0006)); L[-1].rotation_euler = (0, -.035, 0); L[-1].location = (math.sin(.035) * SADDLE, 0, SADDLE * (1 - math.cos(.035)))
    PIN = .1975; sx = [(k - 2.5) * .0108 for k in range(6)]
    for x in sx: add(lathe("pin", [(0, y0 - .0128), (.0022, y0 - .0126), (.0036, y0 - .0112), (.0038, y0 - .0098), (.003, y0 - .0086)], cream, 12, "y", (x, 0, PIN))); add(lathe("eye", [(0, y0 - .01295), (.0011, y0 - .0129), (.0012, y0 - .0124)], dark, 8, "y", (x, 0, PIN)))
    # neck and heel: rings from the box to the nut, a carved heel coming to a point with its cap
    V, F, U = [], [], []; n = 20; zs = [.4995, .503, .508, .515, .525, .538, .555, .58, .62, .67, .72, .77, .815, .843, .855, .8635]; hw = lambda z: .0277 - .0063 * (z - .5) / (NUT - .5)
    for z in zs:
        heel = math.exp(-((z - .4995) / .021) ** 2) * .5 + math.exp(-((z - .4995) / .045) ** 2) * .5; d = .0155 + .0035 * (NUT - z) / .36 + .066 * heel + .004 * math.exp(-((z - .858) / .012) ** 2); w = hw(z)
        for i in range(n + 1): a = PI * i / n; c, s = math.cos(a), math.sin(a); V.append((math.copysign(abs(c) ** (.9 - .25 * heel), c) * w * (1 - .42 * heel * s ** 1.5), y0 + .001 + s ** .85 * d, z))
    m_ = n + 1; F = [(j * m_ + i, j * m_ + i + 1, (j + 1) * m_ + i + 1, (j + 1) * m_ + i) for j in range(len(zs) - 1) for i in range(n)]; o = K.mesh("neck", V, F, neckm); K.fix(o)
    if sum(p.normal.y for p in o.data.polygons) < 0: o.data.flip_normals()
    add(o); add(box("cap", -.0135, .0135, .0365, .0395, .4995, .512, cream, .0012))
    bw = lambda z: .0283 - .0066 * (z - F0) / (NUT - F0); fb = [(y0 - .0058, 1.0), (y0 - .0066, .97), (y0 - .0070, .6), (y0 - .0072, .0), (y0 - .0070, -.6), (y0 - .0066, -.97), (y0 - .0058, -1.0), (y0, -1.0), (y0, 1.0)]
    V = [(bw(z) * k, y, z) for z in (F0, NUT) for y, k in fb]; q = len(fb); o = K.mesh("board", V, [(i, (i + 1) % q, q + (i + 1) % q, q + i) for i in range(q)] + [tuple(range(q)), tuple(range(q, 2 * q))], ebony); K.fix(o); add(o)
    for s in (-1, 1): add(K.mesh("fbind", [(s * (bw(z) + .0002), y, z) for z in (F0, NUT) for y in (y0 - .0062, y0)], [(0, 1, 3, 2)], cream)); K.fix(L[-1]); L[-1].data.flip_normals() if L[-1].data.polygons[0].normal.x * s < 0 else None
    fz = lambda k: NUT - (NUT - SADDLE) * (1 - 2 ** (-k / 12))
    for k in range(1, 21):
        z = fz(k); w = bw(z) - .0003; add(tube("fret", [(-w, y0 - .0060, z), (-w * .9, y0 - .0071, z), (0, y0 - .0076, z), (w * .9, y0 - .0071, z), (w, y0 - .0060, z)], .0011, fretm, 8)); mz = (fz(k) + fz(k - 1)) / 2
        for x in {3: [0], 5: [0], 7: [0], 9: [0], 12: [-.012, .012], 15: [0], 17: [0], 19: [0]}.get(k, []): add(lathe("dot", [(0, y0 - .00735), (.0031, y0 - .00725)], pearl, 14, "y", (x, 0, mz)))
        if k in (3, 5, 7, 9, 12, 15): add(lathe("sidedot", [(0, -bw(mz) - .0004), (.0011, -bw(mz) - .0003)], dark, 8, "x", (0, y0 - .003, mz)))
    add(box("nut", -.0216, .0216, y0 - .0095, y0 + .001, NUT, NUT + .0055, bone, .0009))
    # the head, laid back: neck wood behind, a dark veneer before, its crest a shallow scoop; three tuners a side
    T = Matrix.Translation((0, y0 - .0005, NUT + .005)) @ Matrix.Rotation(LEAN, 4, "X"); head = lambda o: (o.data.transform(T), add(o))[1]
    cr = [(.0215, 0), (.0225, .008), (.031, .028), (.0338, .05), (.0355, .1), (.0378, .152), (.0345, .172), (.016, .167), (0, .1705)]; cr = rounded(cr + [(-x, z) for x, z in cr[-2::-1]], .012, 3)
    for nm, h_, y, mm, bv in (("headback", .0066, .0083, neckm, .0022), ("headface", .0009, .0009, face, .0004)): o = plate(nm, [cr], h_, y, mm, bv); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); head(o)
    post = {}
    for s in (-1, 1):
        for k in range(3):
            z = .038 + k * .046; x = s * .0225; post[(s, k)] = (x, z)
            for P, mm in (([(0, -.0004), (.0058, -.0004), (.0062, -.0008), (.006, -.0022), (.0034, -.0026)], nickel), ([(.0030, -.002), (.0030, -.0085), (.0024, -.0105), (.0024, -.0125), (.0030, -.0145), (.0026, -.0155), (0, -.0157)], nickel)): head(lathe("post", P, mm, 14, "y", (x, 0, z)))
            head(box("gear", x - .0072, x + .0072, .0150, .0245, z - .0085, z + .0085, nickel, .0028, 2)); head(lathe("screw", [(0, .0252), (.0018, .0250), (.0022, .0243)], nickel, 8, "y", (x, 0, z)))
            head(tube("shaft", [(x, .0198, z), (s * .0465, .0198, z)], .0019, nickel, 8)); head(lathe("collar", [(.0019, s * .0435), (.0034, s * .044), (.003, s * .0475), (.0019, s * .048)], nickel, 10, "x", (0, .0198, z)))
            o = lathe("button", [(0, -.0098), (.004, -.0094), (.0075, -.0068), (.009, -.001), (.0088, .003), (.0066, .0074), (.003, .0094), (0, .0096)], cream, 14, "z", (0, 0, 0)); o.data.transform(Matrix.Translation((s * .0555, .0198, z)) @ Matrix.Diagonal((.92, .42, 1, 1))); head(o)
    # six strings, each its own gauge: out of its pin, over saddle and nut, wound down its post
    for k in range(6):
        r = (.00068, .00054, .00043, .00033, .00021, .00016)[k] * 1.12; mm = bronze if k < 4 else steel; s = -1 if k < 3 else 1; i = k if k < 3 else 5 - k; px, pz = post[(s, i)]; u = (k - 2.5) / 2.5
        a, b, c = (sx[k], y0 - .0085, PIN + .0025), (u * .0275, y0 - .0127, SADDLE + .0005 * k - .001), (u * .0178, y0 - .0098, NUT + .0015); d = T @ Vector((px - s * .003, -.0112, pz)); d2 = T @ Vector((px, -.0112, pz + .003))
        add(tube("string", [a, b, c, (c[0], c[1] + .0002, NUT + .005), tuple(d), tuple(d2)], r, mm, 8)); w = 3 if k < 3 else 4; H = [(px + (.0028 + r) * math.cos(t * PI / 5), -.0112 + t / 10 * r * 2.1, pz + (.0028 + r) * math.sin(t * PI / 5)) for t in range(w * 10)]; head(tube("wind", H, r, mm, 4)); head(tube("tail", [(px, -.0112, pz), (px + s * .004, -.0113, pz + .006), (px + s * .0065, -.0118, pz + .008)], r, mm, 4))
    add(lathe("endpin", [(.0065, .003), (.0068, -.002), (.0042, -.005), (.004, -.011), (.0072, -.014), (.0066, -.0165), (0, -.017)], ebony, 14, "z", (0, 0, 0))); add(lathe("heelpin", [(.005, .0), (.0036, .002), (.0036, .008), (.0062, .0105), (.0055, .0125), (0, .013)], nickel, 12, "y", (0, .039, .5065)))
    return L
def strap(m):
    """A leather strap: buttoned to the heel, up over the logs behind and down their front, its end on the ground."""
    g = G("leather"); u = K.scan("brown_leather"); a = g.sep(g.n("Attribute", attribute_name="m").outputs["Vector"]); c = g.n("HueSaturation", {"Color": g.tri(u["c"], .22), "Value": 1.9, "Saturation": .85}).outputs[0]; n = g.noise(.03, 5); e = g.math("ABSOLUTE", a[0]) # a: across -1..1, along in metres
    c = g.mix(g.ramp(e, .86, .97), c, (.055, .03, .018, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(n, .55, .75), .4), c, (.36, .22, .125, 1)); st = g.math("MULTIPLY", g.math("LESS_THAN", g.math("ABSOLUTE", g.math("SUBTRACT", e, .8)), .025), g.math("GREATER_THAN", g.math("FRACT", g.math("DIVIDE", a[1], .0065)), .3)); c = g.mix(st, c, (.55, .47, .33, 1))
    gro = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", e, .8)), .05, .02); h = g.math("ADD", g.math("MULTIPLY", g.tri(u["h"], .22), .0006), g.math("ADD", g.math("MULTIPLY", gro, -.0006), g.math("MULTIPLY", st, .0009))); hole = 0.0
    c = g.mix(g.math("MULTIPLY", g.shut(.02), .6), c, (.03, .018, .012, 1)); return g.done(c, g.math("ADD", .42, g.math("MULTIPLY", n, .25)), h)
def ribbon(name, P, N_, w, t, m):
    """P: its middle, N_: which way its outside faces; w(s): half its width."""
    V, F, U = [], [], []; n = len(P); s = 0
    prof = [(-1, -.5), (-.96, .5), (-.5, .62), (0, .66), (.5, .62), (.96, .5), (1, -.5), (.5, -.5), (0, -.5), (-.5, -.5)]; q = len(prof); S = []
    for i in range(n):
        d = (P[min(n - 1, i + 1)] - P[max(0, i - 1)]).normalized(); nn = (N_[i] - d * N_[i].dot(d)).normalized(); b = d.cross(nn); s += (P[i] - P[i - 1]).length if i else 0; S.append(s)
        for a, h in prof: V.append(P[i] + b * a * w(s) + nn * h * t)
    for i in range(n - 1):
        for k in range(q): k2 = (k + 1) % q; F.append((i * q + k, i * q + k2, (i + 1) * q + k2, (i + 1) * q + k)); U.append([(prof[k][0], S[i], 0), (prof[k2][0], S[i], 0), (prof[k2][0], S[i + 1], 0), (prof[k][0], S[i + 1], 0)])
    F += [tuple(range(q)), tuple(range((n - 1) * q, n * q))]; U += [[(p[0], S[0], 0) for p in prof], [(p[0], S[-1], 0) for p in prof]]
    o = K.mesh(name, V, F, m); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER")
    for p, u in zip(o.data.polygons, U):
        for li, v in zip(p.loop_indices, u): a.data[li].vector = v
    K.fix(o); return o
def lean(logs, pm):
    """Where it stands: its tail on the ground, tipped back against the second log. -> matrix from its frame to the place."""
    import mathutils; tr = []; V, F = [], []
    for o in logs: b = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [tuple(i + b for i in p.vertices) for p in o.data.polygons]
    T_ = mathutils.bvhtree.BVHTree.FromPolygons(V, F); gx = 0; back = [(x, .05 - .012 * max(0, (z - .1) / .4) + .013, z) for z in np.arange(.06, .5, .02) for x in (-.09, -.05, 0, .05, .09)] + [(0, y, z) for z, y in ((.52, .02), (.56, -.024), (.6, -.03), (.7, -.033), (.8, -.034))]
    def at(tip, y): return pm @ Matrix.Translation((gx, y, .0165 * math.cos(tip) + .02 * math.sin(tip) - .01)) @ Matrix.Rotation(-tip, 4, "X")
    def gap(tip, y): # how far each point of its back is from the bark behind it
        m = at(tip, y); d = (m.to_3x3() @ Vector((0, 1, 0))).normalized(); lo, hi = 9, 9
        for p in back:
            w = m @ Vector(p); hit = T_.ray_cast(w - d * .4, d, 2)
            if hit[0]: k = hit[3] - .4; (lo, hi) = (min(lo, k), hi) if w.z < .262 else (lo, min(hi, k))
        return lo, hi
    t = .36; y = -.62
    for _ in range(3): y += (min(gap(t, y)) - .0005) / math.cos(t)
    print("leans", t, "gap left", [round(q, 4) for q in gap(t, y)], "y", round(y, 3)); return at(t, y), T_

# ---- the stones and the char ------------------------------------------------
def stone(seed, size, sub=5, hot=None, split=0.0):
    """Field stone: broken along planes, its edges knocked round by ice and carrying. hot: the way to the fire, where the heat has thrown a shell off it (f.x there 1, just within its lip -> 0). split: cracked through, its halves so far apart."""
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); P = []; S_ = Vector((seed, seed * .7, 0)); lay = b.verts.layers.float_vector.new("f")
    for k in range(13): z = 1 - 2 * (k + .5) / 13; a = k * 2.399 + h1(seed) * 6; q = math.sqrt(1 - z * z); n = (Vector((q * math.cos(a), q * math.sin(a), z)) + Vector((h1(seed + k) - .5, h1(seed + k + .3) - .5, h1(seed + k + .6) - .5)) * .8).normalized(); P.append((n, .66 + .34 * h1(seed * 3 + k)))
    sp = [((Vector((hot.x, hot.y, .25 + .8 * h1(seed + 2))) + Vector((h1(seed + 5) - .5, h1(seed + 6) - .5, 0)) * .9).normalized(), .60 + .1 * h1(seed + 8)), ((Vector((hot.x * .3, hot.y * .3, 1)) + Vector((h1(seed + 15) - .5, h1(seed + 16) - .5, 0)) * 1.4).normalized(), .70 + .1 * h1(seed + 18))] if hot else []
    cut = Vector((math.cos(seed * 5), math.sin(seed * 5), .25)).normalized()
    for v in b.verts:
        d = v.co.normalized(); s = sum(math.exp(-17 * h / max(.05, d.dot(n))) for n, h in P if d.dot(n) > .05); r = min(1.25, -math.log(s) / 17); r += .045 * N3.noise(d * 2.3 + S_) + .022 * N3.fractal(d * 5 + S_, 1.0, 2.0, 4); fresh = 0
        for n, h in sp:
            if d.dot(n) > .1:
                e = (h + .05 * N3.fractal(d * 4 + S_, 1.0, 2.0, 3)) / d.dot(n); fresh = max(fresh, min(1, max(0, (r - e) / .05)))
                if e < r: r = e + .012 * math.sin((d.dot(n.orthogonal()) * r) * 26) * min(1, (r - e) * 9)
        p = d * r; w = .05 * N3.fractal(p * 3 + S_, 1.0, 2.0, 3); t = p.dot(cut) + w
        if split: p = p + cut * (split * math.tanh(t / .03)) - d * .16 * math.exp(-(t / .05) ** 2)
        v.co = p; v[lay] = (fresh, math.exp(-(t / .035) ** 2) if split else 0, h1(seed + 33))
    m = D.meshes.new("stone"); b.to_mesh(m); b.free(); o = D.objects.new("stone", m); C.scene.collection.objects.link(o); m.transform(Matrix.Diagonal((*size, 1))); m.shade_smooth(); return o
def rock(name, scan, tint, seed, size=.42, kind="4k"):
    g = TR.G(name); u = K.scan(scan, kind); T_ = (seed * 1.3, seed * .7, seed); f = g.attr("f"); c = g.mix(1.0, g.tri(u["c"], size, turn=T_), (*tint, 1), "MULTIPLY"); H = g.tri(u["h"], size, turn=T_); n, mid, fine = g.noise(.12, 5, seed=seed), g.noise(.03, 4, seed=seed + 1), g.noise(.0028, 3, seed=seed + 2); lum = g.n("RGBToBW", {0: c}).outputs[0]
    c = g.mix(1.0, c, g.grey(g.add(.62, g.mul(fine, .5), g.mul(f[2], .3))), "MULTIPLY"); p = g.n("VectorMath", {0: g.pos, 1: (*FIRE, 0)}, operation="SUBTRACT").outputs[0]; q = g.sep(p); flat = g.n("CombineXYZ", {0: q[0], 1: q[1]}).outputs[0]; d = g.n("VectorMath", {0: flat}, operation="LENGTH").outputs["Value"]; up = g.sep(g.nrm)[2]
    vein = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.noise(.16, 3, (1, .5, 1.6), seed=seed + 11), .5)), .009, .003); vein = g.mul(vein, g.ramp(g.noise(.3, 2, seed=seed + 12), .45, .55)); c = g.mix(g.mul(vein, .55), c, (.48, .46, .42, 1)) # (a seam of quartz)
    face = g.mul(g.n("VectorMath", {0: g.nrm, 1: g.n("VectorMath", {0: flat}, operation="NORMALIZE").outputs[0]}, operation="DOT_PRODUCT").outputs["Value"], -1.0); near = g.ramp(d, .74, .5)
    burnt = g.mul(g.ramp(g.add(face, n), .1, .7), near); c = g.mix(g.mul(burnt, .6), c, g.mix(1.0, c, (1.0, .56, .38, 1), "MULTIPLY"))
    fr = g.ramp(g.add(f[0], g.mul(g.math("SUBTRACT", fine, .5), .3)), .25, .5); c = g.mix(fr, c, g.mix(mid, (.36, .25, .19, 1), (.50, .41, .34, 1))) # where a shell has flown off: clean, pinkish, step on step
    # soot in tongues up the inner faces, the newest breaks nearly free of it
    lick = g.n("TexNoise", {"Vector": g.n("Mapping", {"Vector": g.pos, "Scale": (22, 22, 5)}), "Scale": 1.0, "Detail": 4}).outputs[0]; soot = g.mul(g.ramp(g.add(face, g.mul(lick, 1.3), g.mul(up, .15)), .55, 1.25), near, g.math("SUBTRACT", .96, g.mul(fr, .62)))
    c = g.mix(soot, c, g.mix(mid, (.022, .020, .019, 1), (.07, .062, .056, 1)))
    # cracks from the heat, open where it is hottest
    cr = g.n("TexVoronoi", {"Vector": g.n("VectorMath", {0: g.n("Mapping", {"Vector": g.pos, "Scale": (6, 6, 6), "Location": (seed, 0, 0)}), 1: g.n("VectorMath", {0: g.n("TexNoise", {"Vector": g.pos, "Scale": 26, "Detail": 4}).outputs["Color"], 1: (.35, .35, .35)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0], "Scale": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0]
    crack = g.math("MAXIMUM", g.mul(g.ramp(cr, .0075, .0015), g.ramp(g.add(g.mul(near, .45), g.noise(.09, 3, seed=seed + 21)), .92, 1.0)), g.ramp(f[1], .45, .95)); c = g.mix(g.mul(crack, .9), c, (.018, .014, .012, 1))
    ash = g.mul(g.ramp(g.add(up, g.mul(mid, .9), g.mul(n, .5)), 1.25, 1.62), g.ramp(d, .66, .5)); c = g.mix(g.mul(ash, .75), c, (.36, .34, .32, 1))
    # lichen in rosettes and moss, only where it never gets hot
    cold = g.mul(g.ramp(d, .60, .72), g.math("SUBTRACT", 1.0, fr)); v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 26.0, "Randomness": 1.0}, feature="F1").outputs[0]; ros = g.mul(g.ramp(g.add(v, g.mul(fine, .1)), .40, .34), g.ramp(g.noise(.09, 3, seed=seed + 7), .52, .56), cold); c = g.mix(g.mul(ros, .85), c, g.mix(g.ramp(v, .12, .34), (.20, .23, .16, 1), (.44, .47, .38, 1)))
    mo = g.mul(g.ramp(g.add(g.noise(.05, 4, seed=seed + 9), g.mul(up, .12)), .60, .66), cold); c = g.mix(mo, c, g.mix(fine, (.035, .05, .012, 1), (.13, .16, .045, 1))); e = g.ramp(g.add(q[2], g.mul(mid, .05)), .075, .015); c = g.mix(g.mul(e, .85), c, g.mix(near, (.075, .058, .042, 1), (.13, .12, .11, 1)))
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.08), .7))), "MULTIPLY"); return g.done(c, g.math("SUBTRACT", .93, g.mul(vein, .3)), g.add(g.mul(H, .010), g.mul(mid, .002), g.mul(fine, .0009), g.mul(crack, -.006), g.mul(mo, fine, .004), g.mul(ros, .0006)))
def charred():
    # char in plates as an alligator's back, checked deep across and along the grain; ash on the backs. The sheet's fourth channel is not how rough it is but how deep in a crack (fire.js lights them)
    g = G("charred"); q = g.sep(g.n("Attribute", attribute_name="m").outputs["Vector"]); a = g.math("MULTIPLY", q[0], 2 * PI); at = g.n("CombineXYZ", {0: g.math("MULTIPLY", g.math("COSINE", a), 1.35), 1: g.math("MULTIPLY", g.math("SINE", a), 1.35), 2: g.math("ADD", g.math("MULTIPLY", q[1], 17.0), g.math("MULTIPLY", q[2], 7.0))}).outputs[0]
    warp = g.n("VectorMath", {0: at, 1: g.n("VectorMath", {0: g.n("TexNoise", {"Vector": at, "Scale": 1.6, "Detail": 4}).outputs["Color"], 1: (.55, .55, .55)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    def vor(k): v = g.n("TexVoronoi", {"Vector": warp, "Scale": k, "Randomness": .75}, feature="DISTANCE_TO_EDGE"); w = g.n("TexVoronoi", {"Vector": warp, "Scale": k, "Randomness": .75}, feature="F1"); return v.outputs[0], g.sep(w.outputs["Color"])[0]
    e, idn = vor(1.7); e2, id2 = vor(4.6); fine = g.noise(.004, 4, seed=3); n = g.noise(.03, 5, seed=4); wide = g.math("ADD", .05, g.math("MULTIPLY", n, .16)); crack = g.math("SUBTRACT", 1.0, g.ramp(e, g.math("MULTIPLY", wide, .25), wide) if False else g.math("MINIMUM", 1.0, g.math("DIVIDE", e, wide))); crack = g.math("MAXIMUM", g.math("POWER", crack, 1.4), g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.math("MINIMUM", 1.0, g.math("DIVIDE", e2, .05))), .45))
    gr = g.noise(.006, 3, (1, 1, 1), seed=8); c = g.mix(idn, (.03, .027, .026, 1), (.085, .077, .072, 1)); c = g.mix(1.0, c, g.grey(g.math("ADD", .55, g.math("MULTIPLY", fine, .9))), "MULTIPLY"); ash = g.math("MULTIPLY", g.ramp(g.math("ADD", g.math("ADD", g.math("MULTIPLY", n, .8), g.math("MULTIPLY", fine, .25)), g.math("MULTIPLY", g.sep(g.nrm)[2], .28)), .62, .82), g.math("SUBTRACT", 1.0, crack)); c = g.mix(ash, c, (.42, .40, .375, 1)); c = g.mix(crack, c, (.012, .01, .009, 1))
    h = g.math("ADD", g.math("MULTIPLY", crack, -.007), g.math("ADD", g.math("MULTIPLY", idn, .0035), g.math("ADD", g.math("MULTIPLY", id2, .001), g.math("MULTIPLY", fine, .0009)))); return g.done(c, crack, h)
CHAR = [((-.42, .05, .13), (.09, .40, -.05), .058), ((.36, .05, .25), (-.07, .43, -.03), .050), ((.1, .05, -.42), (-.03, .38, .09), .054), ((.46, .09, -.17), (-.13, .08, .06), .062), ((-.38, .08, -.27), (.13, .13, .14), .048)] # (as they lay in fire.js: from, to in the place's axes, thickness)

# ---- each part --------------------------------------------------------------
def looks(views, tag):
    from PIL import Image
    I = []
    if os.environ.get("ONLY"): views = [views[int(k)] for k in os.environ["ONLY"]]
    for i, (e, a, l) in enumerate(views): f = f"{K.OUT}/fl-{WHAT}{i}.png"; K.look(f, e, a, l, (640, 640), sun=(-.4, -.55, .75), samples=6); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (640 * len(I), 640)); [w.paste(q, (i * 640, 0)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/{tag}.jpg", quality=88); sys.exit()
def finish(o, name, sizes, mats_angle=50, margin=.0008, share=1.0, q=None):
    K.unwrap(o, 66, margin); K.sheet(o, "fire-" + name, SIZE); o.name = o.data.name = name
    for a in list(o.data.attributes):
        if a.name == "m": o.data.attributes.remove(a)
    K.save("fire-" + name, [o], 1); import shutil
    if share < 1: print(K.subprocess.run(["node", K.HERE + "/lighter.mjs", f"{K.OUT}/fire-{name}.glb", f"{K.WORLD}/models/fire-{name}1.glb", str(share), ".004"], capture_output=True, text=True).stdout.split("\n")[-2])
    else: shutil.copy(f"{K.WORLD}/models/fire-{name}.glb", f"{K.WORLD}/models/fire-{name}1.glb")
    K.packs({"fire-" + name: sizes}, *(q or ((190, 220), (150, 190))))
if WHAT == "logs":
    o = K.join("logs", seats(), 60); TR.spread(o, TR.around((0, .8), (1.0, 2.2)) + TR.around((2.05, -1.4), (.9, 2.0)) + [(0, -.8, .3), (0, -.8, .7)], margin=.0012); o.name = "logs"
    if SIZE == 0: looks([((-1.1, -1.35, 1.0), (.1, .7, .25), 38), ((-1.75, .2, .5), (-1.1, .8, .25), 45), ((.5, -.2, .9), (.35, .8, .4), 45), ((1.0, -.7, .8), (2.05, -1.4, .2), 45), ((-.9, -.1, .35), (-.8, .55, .15), 45), ((2.9, -2.6, .9), (2.1, -1.5, .2), 45)], "logs")
    K.sheet(o, "fire-logs", SIZE); [o.data.attributes.remove(o.data.attributes[k]) for k in ("m", "f", "isle")]; K.save("fire-logs", [o], float(os.environ.get("SHARE", ".32"))); K.packs({"fire-logs": (SIZE, min(SIZE, 2048), 1024)}, (185, 200), (105, 110))
if WHAT == "guitar": logs = [second()]
if WHAT == "guitar":
    # against the second log, its face to the fire and a little to whoever comes down from the house
    c = Vector((LOG2["x"], LOG2["y"], 0)); f = Vector((FIRE[0], FIRE[1], 0)) - c; a = max((LOG2["ry"], LOG2["ry"] + PI), key=lambda q: Vector((math.sin(q), -math.cos(q), 0)).dot(f)); ax = Vector((math.cos(LOG2["ry"]), math.sin(LOG2["ry"]), 0)); ax = ax if ax.y > 0 else -ax; turn_ = math.radians(13) * (1 if Matrix.Rotation(a + .2, 3, "Z") @ Vector((0, -1, 0)) @ Vector((0, 1, 0)) > Matrix.Rotation(a, 3, "Z") @ Vector((0, -1, 0)) @ Vector((0, 1, 0)) else -1)
    pm = Matrix.Translation(c + ax * .16) @ Matrix.Rotation(a + turn_, 4, "Z"); m, tree = lean(logs, pm); L = guitar(); g_ = K.join("guitar", L, 50); inv = m.inverted()
    # the strap, laid in the place and brought back into the guitar's frame
    lea = strap(None); SD = -1 if (pm.to_3x3() @ Vector((1, 0, 0))).dot(ax) > 0 else 1; P = []; NN = []; a = m @ Vector((0, .049, .5065)); over = [(a, m.to_3x3() @ Vector((0, 1, 0)))]
    for k in range(1, 9): over.append((a.lerp(pm @ Vector((SD * .16, .06, .455)), k / 8) + Vector((0, 0, .03 * math.sin(k / 8 * PI))), Vector((0, .3, 1))))
    top = []
    for k in range(60): # along the top, turning, then down over the front
        t = k / 59; px = SD * (.16 + .26 * min(1, t * 1.7)); py = .06 - .52 * max(0, (t - .3) / .7) ** 1.3; w = pm @ Vector((px, py, 1.2)); h = tree.ray_cast(w, Vector((0, 0, -1)), 2); z = h[0].z if h[0] else 0
        top.append(Vector((w.x, w.y, max(z, .004))))
    for _ in range(3): top = [top[0]] + [Vector((p.x, p.y, max(p.z, (u.z + v.z) / 2 if abs(u.z - v.z) < .3 else p.z))) for u, p, v in zip(top, top[1:], top[2:])] + [top[-1]]
    over += [(p + Vector((0, 0, .003)), None) for p in top]; Q = [p for p, _ in over]
    R_ = [Q[0]]; # evenly spaced, eased, kept off the bark
    for p in Q[1:]:
        while (p - R_[-1]).length > .02: R_.append(R_[-1] + (p - R_[-1]).normalized() * .02)
    for _ in range(14): R_ = [R_[0]] + [(u + p * 2 + v) / 4 for u, p, v in zip(R_, R_[1:], R_[2:])] + [R_[-1]]
    def off(p):
        c, n, i, d = tree.find_nearest(p); s = (p - c).dot(n); q = c + n * .004 if s < .004 else p; q.z = max(q.z, .004); return q
    for _ in range(4): R_ = [R_[0]] + [off(p) for p in R_[1:]]; R_ = [R_[0]] + [(u + p * 4 + v) / 6 for u, p, v in zip(R_, R_[1:], R_[2:])] + [R_[-1]]
    R_ = [R_[0], R_[1]] + [off(p) for p in R_[2:]]; ns = []
    for p in R_: c, n, i, d = tree.find_nearest(p); f = min(1, max(0, (d - .02) / .06)); ns.append((n * (1 - f) + Vector((0, -.25, 1)) * f).normalized() if p.z > .03 else Vector((0, 0, 1)))
    for _ in range(6): ns = [ns[0]] + [(u + p + v).normalized() for u, p, v in zip(ns, ns[1:], ns[2:])] + [ns[-1]]
    tot = .02 * len(R_); wd = lambda s: .024 * min(1, .42 + max(0, s - .03) * 7, .42 + max(0, tot - .05 - s) * 7); sp = ribbon("strap", R_, ns, wd, .0026, lea)
    print("strap", round(tot, 2), "m")
    if SIZE == 0: # as it stands, on bare logs
        g_.data.transform(m); grey = plain("greylog", (.2, .15, .11), .9); [o.data.materials.append(grey) for o in logs]; f = m @ Vector((0, FACE, .3)); n = m.to_3x3() @ Vector((0, -1, 0))
        if os.environ.get('UP'): g_.data.transform(inv); [D.objects.remove(o) for o in logs]; looks([((-.25, -1.3, .75), (0, 0, .5), 42), ((-.1, -.42, .5), (.02, 0, .27), 42), ((-.55, .75, .55), (0, 0, .35), 42), ((-.02, -.3, 1.0), (0, 0, .93), 50)], 'up')
        looks([(tuple(f + n * 1.7 + Vector((-.5, 0, .5))), tuple(f + Vector((0, 0, .15))), 45), (tuple(m @ Vector((-.28, -.55, .42))), tuple(m @ Vector((0, FACE, .28))), 40), (tuple(m @ Vector((.25, -.3, 1.0))), tuple(m @ Vector((0, FACE, .92))), 45), (tuple(m @ Vector((-.75, .15, .75))), tuple(m @ Vector((0, .02, .52))), 45)], "guitar")
    keep = m; g_.data.transform(Matrix.Identity(4)); sp.data.transform(inv); sp.data.transform(Matrix.Translation((0, 3, 0))) # (baked apart: its place is given back below)
    a = g_.data.attributes.new("part", "INT", "FACE"); a = sp.data.attributes.new("part", "INT", "FACE"); a.data.foreach_set("value", [1] * len(sp.data.polygons)); all_ = K.join("guitar", [g_, sp], 50)
    K.unwrap(all_, 66, .0008); K.sheet(all_, "fire-guitar", SIZE); b = bmesh.new(); b.from_mesh(all_.data); k = b.faces.layers.int["part"]; bmesh.ops.translate(b, verts=list({v for f in b.faces if f[k] for v in f.verts}), vec=(0, -3, 0)); b.to_mesh(all_.data); b.free(); all_.data.transform(keep)
    for a in [a for a in all_.data.attributes if a.name in ("m", "part")]: all_.data.attributes.remove(a)
    all_.name = all_.data.name = "guitar"; K.save("fire-guitar", [all_], 1); import shutil; shutil.copy(f"{K.WORLD}/models/fire-guitar.glb", f"{K.WORLD}/models/fire-guitar1.glb"); K.packs({"fire-guitar": (SIZE, min(SIZE, 2048))}, (215, 230), (90, 75))
if WHAT == "stones":
    M = [rock("r1", "rock_boulder_dry", (.82, .80, .76), 1), rock("r2", "rock_08", (.80, .77, .73), 2), rock("r3", "rock_boulder_dry", (.95, .74, .60), 3), rock("r4", "rock_08", (.55, .58, .62), 4)]; S = []; lay = lambda o, k: (o.data.materials.append(M[k]), S.append(o))
    N_ = 12; wide = [.8 + .5 * h1(k * 3.7 + 1) for k in range(N_)]; tot = sum(wide); a = .3
    for k in range(N_): # each as wide as its place in the ring, some low, some standing
        da = 2 * PI * wide[k] / tot; a += da / 2; t = .54 * da / 2 * 1.10; u = .075 + .075 * h1(k + 5); r_ = .085 + .04 * h1(k + 9); tilt = Matrix.Rotation((h1(k + 7) - .5) * .5, 4, "Y") @ Matrix.Rotation((h1(k + 17) - .5) * .35, 4, "X"); o = stone(k * 3.1 + 2, (r_, t, u), hot=Vector((-1, 0, 0)) if h1(k + 90) < .72 else None, split=.03 if k in (3, 8) else 0); d = .525 + .035 * h1(k + 3)
        o.data.transform(Matrix.Translation((FIRE[0] + d * math.cos(a), FIRE[1] + d * math.sin(a), u * .60)) @ Matrix.Rotation(a, 4, "Z") @ tilt); lay(o, k * 7 % 4); a += da / 2
    for x, y, z, sz, tn, sd, k in ((-.95, -.45, .045, (.125, .1, .085), .8, 77, 2), (-.70, -.36, .02, (.05, .036, .034), 2.0, 78, 0), (.66, -.30, .02, (.06, .045, .03), .4, 79, 3)): o = stone(sd, sz); o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(tn, 4, "Z")); lay(o, k) # left over
    for k in range(16): a = h1(k + 60) * 6.28; d = .68 + .36 * h1(k + 70); s = .010 + .024 * h1(k + 80) ** 2; o = stone(k + 100, (s * 1.3, s, s * .45), 3); o.data.transform(Matrix.Translation((d * math.cos(a), FIRE[1] + d * math.sin(a), s * .2)) @ Matrix.Rotation(k, 4, "Z")); lay(o, k % 4) # shells and splinters that flew
    o = K.join("stones", S, 60); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if max(v.co.z for v in f.verts) < -.004], context="FACES"); b.to_mesh(o.data); b.free()
    if SIZE == 0: looks([((-.9, -2.2, 1.0), (0, -.8, .05), 45), ((.25, -.8, .55), (-.5, -.75, .05), 35), ((-1.1, -.1, .4), (-.45, -.55, .05), 45), ((.2, .5, .5), (.1, -.3, .05), 45)], "stones")
    K.mod(o, "DECIMATE", ratio=.45); o = K.real(o); o.data.shade_smooth(); K.layout(o, lambda c, n: .3 if n[2] < -.35 or c[2] < .012 else 1, .0012, 66, 2048); o.name = "stones"; K.sheet(o, "fire-stones", SIZE); [o.data.attributes.remove(o.data.attributes[k]) for k in ("f",)]; K.save("fire-stones", [o], .35); K.packs({"fire-stones": (SIZE, 1536, 768)}, (185, 200), (115, 115))
if WHAT == "char":
    m = charred(); L = []
    for k, (a, b, r) in enumerate(CHAR):
        a, b = Vector((a[0], -a[2], a[1])), Vector((b[0], -b[2], b[1])); d = b - a; l = d.length; o = log("char", l, r, k * 1.3 + .4, (m, m), 40, .016, bend=.004)
        for v in o.data.vertices: # burnt thin toward the fire, in lumps
            t = min(1, max(0, v.co.x / l + .5)); p = Vector((v.co.x * 12, v.co.y * 14, v.co.z * 14 + k)); s = (1.05 - .42 * t ** 1.6) * (1 + .16 * N3.noise(p) + .1 * N3.noise(p * 2.3)); v.co.y *= s; v.co.z *= s
        q = o.data.attributes["m"].data
        for e in q: # (ends go on as its sides do)
            if e.vector.z > 9: e.vector = (math.atan2(e.vector.y, e.vector.x) / (2 * PI), .3 + .1 * math.hypot(e.vector.x, e.vector.y), e.vector.z)
        o.data.transform(Matrix.Translation((a + b) / 2) @ d.to_track_quat("X", "Z").to_matrix().to_4x4()); L.append(o)
    if SIZE == 0: looks([((-.6, -1.0, .6), (0, 0, .18), 45), ((.35, -.45, .4), (0, 0, .22), 45)], "char")
    finish(K.join("char", L, 60), "char", (SIZE, min(SIZE, 768)), share=.6, q=((190, 220), (120, 130)))
