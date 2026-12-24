# The engine: a six-axle road diesel of the eighties and nineties with a wide
# nose, dark faded paint, a worn dull yellow edge, nobody's name on it and a
# number that never was. models/loco.glb: "loco" (sheet "loco"), "glass",
# "lamps". Metres, rail top z = 0, x from the nose (0) back, y across; the
# front platform reaches -0.55, the coupler (running.py) -1.0. The two sides
# mirror each other and share the sheet; what may not be mirrored (numbers,
# what stands on the middle line) is made once.
#   python loco.py [sheet size, 0: only a look] [samples]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, random, bpy, bmesh
from kit import box, tube, lathe, sweep, rounded, inset, plate, D, C
from mathutils import Matrix, Vector
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4); PI = math.pi; random.seed(7)
DK, HW, W, CAB = 1.62, .98, 1.5, 4.42 # the deck; half the hood; half the deck and cab; the cab's eaves
S, U = [], [] # (one side, mirrored; the single things)

# ---- what it is painted with ----
def picture(name, w, h, draw):
    """White on black, for lettering."""
    from PIL import Image, ImageDraw
    f = f"{K.OUT}/{name}.png"; im = Image.new("L", (w, h), 0); draw(ImageDraw.Draw(im)); im.save(f); i = D.images.load(f, check_existing=False); i.colorspace_settings.name = "Non-Color"; return i
def letters(d, xy, s, size, face="/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"):
    from PIL import ImageFont
    d.text(xy, s, 255, ImageFont.truetype(face, size), anchor="mm")
def soot(g, c, bare):
    # what the stack and the brakes' dust left: down from the roof in runs, more round the exhaust
    p = g.n("SeparateXYZ", {0: g.pos}).outputs; run = g.noise(.16, 5, (1, 1, .1), seed=9); up = g.ramp(g.math("ADD", p[2], g.math("MULTIPLY", g.math("SUBTRACT", run, .5), 2.2)), 3.0, 4.5)
    near = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", p[0], 8.6)), 4.5, .5); k = g.math("MULTIPLY", up, g.math("ADD", .42, g.math("MULTIPLY", near, .4)))
    c = g.mix(k, c, (.034, .031, .029, 1)); wash = g.math("MULTIPLY", g.ramp(g.noise(.07, 4, (1, 1, .05), seed=12), .55, .75), .3); return g.mix(wash, c, (.24, .235, .215, 1))
def stencil(img, axis, y0, y1, z0, z1, ink, under=None, flip=False):
    def f(g, c, bare):
        p = g.n("SeparateXYZ", {0: g.pos}).outputs; u = g.math("DIVIDE", g.math("SUBTRACT", p[axis], y0), y1 - y0); v = g.math("DIVIDE", g.math("SUBTRACT", p[2], z0), z1 - z0)
        t = g.n("TexImage", {"Vector": g.n("CombineXYZ", {0: u, 1: v})}, extension="CLIP"); t.image = img; a = g.math("MULTIPLY", t.outputs[0], g.math("SUBTRACT", .92, g.math("MULTIPLY", g.ramp(g.noise(.05, 5), .5, .72), .6)))
        return g.mix(a, soot(g, c, bare) if under is None else c, ink)
    return f
def chevron(g, c, bare):
    p = g.n("SeparateXYZ", {0: g.pos}).outputs; q = g.math("SUBTRACT", p[2], g.math("ABSOLUTE", p[1])); a = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("DIVIDE", q, .46)), .5)); return g.mix(g.ramp(a, .245, .255), c, (.36, .25, .07, 1))
M = lambda n, c, **k: K.worn(n, c, **{**dict(size=.9, wear=.36, dirt=.5, runs=.5, edge=.006, rough=.52, relief=.45, colour=soot), **k})
DARK = (.092, .135, .14); YEL = (.40, .275, .075)
body = M("body", DARK, seed=1, foot=2.35); body2 = M("body2", (.105, .142, .14), seed=4, wear=.46, foot=2.35); body3 = M("body3", (.08, .125, .135), seed=6, wear=.3, foot=2.35); yellow = M("yellow", YEL, seed=2, wear=.58, foot=1.75, colour=None, rough=.6); pilot = M("pilot", (.085, .1, .1), seed=3, wear=.55, foot=1.5, colour=chevron)
frame = M("frame", (.075, .078, .076), seed=5, wear=.45, foot=1.55, colour=None, rough=.68); tank = M("tank", (.082, .084, .08), seed=8, wear=.42, runs=.8, foot=1.15, colour=None, rough=.6); roof = M("roof", (.1, .105, .102), seed=7, wear=.5, rough=.75)
grille = M("grille", (.06, .064, .062), seed=9, wear=.35, dirt=.75, rough=.7); rail = M("rail", (.34, .31, .24), seed=10, wear=.6, edge=.003, colour=None); steel = M("steel", (.21, .19, .165), seed=11, wear=.5, edge=.003, colour=None, rough=.45); rubber = M("rubber", (.04, .04, .04), seed=12, wear=0, runs=0, rough=.8, colour=None)
inside = M("inside", (.2, .215, .19), seed=13, wear=.1, dirt=.4, runs=0, colour=None); seat = M("seat", (.075, .06, .05), seed=14, wear=.1, runs=0, colour=None, rough=.6)

# ---- shapes ----
def b(x0, x1, y0, y1, z0, z1, m=body, bev=.008, seg=1, to=S): o = box("b", x0, x1, y0, y1, z0, z1, m, bev, seg); to.append(o); return o
def rod(pts, r, m=rail, s=8, to=S): o = tube("rod", pts, r, m, s); to.append(o); return o
def add(o, to=S): to.append(o); return o
def bolt(x, y, z, r, h, m, axis="y", to=S): return add(lathe("bolt", [(0, 0), (r, 0), (r, h * .8), (r * .75, h), (0, h)], m, 6, axis, (x, y, z)), to)
def wall(loops, half, x, m, bev=.006, to=S):
    """A plate across the engine: loops in (y, z)."""
    o = plate("wall", loops, half, 0, m, bev); o.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(PI / 2, 4, "Z") @ o.matrix_world; C.view_layer.update(); to.append(o); return o
R4 = lambda a, b_, c, d, r=.05, n=2: rounded([(a, c), (b_, c), (b_, d), (a, d)], r, n)
def loft(P, x0, x1, m, bev=0):
    """The section P = [(y, z)] from x0 to x1."""
    n = len(P); o = K.mesh("loft", [(x, *p) for x in (x0, x1) for p in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], m); K.fix(o)
    if bev: K.mod(o, "BEVEL", width=bev, segments=1, limit_method="ANGLE")
    return o
def latch(x, y, z): b(x - .014, x + .014, y, y + .022, z - .055, z + .055, steel, 0); b(x - .035, x + .009, y + .018, y + .03, z - .016, z + .012, steel, 0)
def door(x0, x1, z0, z1, y, m=None, hinge=0, vents=0, latches=2):
    """A hood door: a pressed leaf standing proud, a gap round it, hinges down one side and latches down the other."""
    m = m or random.choice((body, body, body2, body3)); w = x1 - x0; o = b(x0 + .007, x1 - .007, y, y + .026 + random.uniform(-.003, .004), z0, z1, m, .009); o.location = (0, 0, 0)
    xh, xl = (x0 + .02, x1 - .06) if hinge == 0 else (x1 - .02, x0 + .06)
    for k in range(3): z = z0 + (z1 - z0) * (.12 + .38 * k); add(lathe("hinge", [(.011, -.05), (.011, .05)], m, 6, "z", (xh - .02 if hinge == 0 else xh + .02, y + .026, z)))
    for k in range(latches): latch(xl, y + .024, z0 + (z1 - z0) * ((.28, .72)[k] if latches == 2 else .5))
    for k in range(vents): z = z0 + .1 + k * .05; add(K.mesh("vent", [(x0 + .1, y + .028, z), (x1 - .1, y + .028, z), (x1 - .1, y + .05, z - .012), (x0 + .1, y + .05, z - .012), (x0 + .1, y + .028, z - .03), (x1 - .1, y + .028, z - .03)], [(0, 3, 2, 1), (3, 4, 5, 2)], m))
def slats(x0, x1, z0, z1, y, step=.075, m=grille, lean=.045, posts=1.1, fr=body):
    """A grille: a dark hollow, slats of bent sheet leaning over it, a frame with posts."""
    add(K.mesh("hollow", [(x0, y + .004, z0), (x1, y + .004, z0), (x1, y + .004, z1), (x0, y + .004, z1)], [(0, 1, 2, 3)], grille)); n = int((z1 - z0) / step)
    for k in range(n): z = z0 + (k + .25) * (z1 - z0) / n; add(K.mesh("slat", [(x, y + q, z + r) for x in (x0, x1) for q, r in ((.008, lean), (.05, 0), (.053, -.012), (.047, 0), (.008, lean - .004))], [(0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8)], m))
    add(plate("fr", [R4(x0 - .05, x1 + .05, z0 - .05, z1 + .05, .03, 1), R4(x0, x1, z0, z1, .02, 1)], .035, y + .03, fr, .008)); k = max(1, round((x1 - x0) / posts))
    for i in range(1, k): x = x0 + (x1 - x0) * i / k; b(x - .022, x + .022, y + .01, y + .062, z0, z1, fr, .006)

# ---- frame, deck, platforms ----
R = 22.45
P = [(1.30, 1.18), (1.46, 1.18), (1.46, 1.205), (1.355, 1.22), (1.355, 1.53), (1.52, 1.545), (1.52, 1.61), (1.30, 1.61)] # (the side sill: web, foot, the deck's edge)
add(sweep("sill", [(-y, z) for y, z in P[:5]] + [(-1.36, 1.6), (-1.30, 1.6)], (.95, 0, 0), (R - .95, 0, 0), frame)); add(sweep("edge", [(-y, z) for y, z in ((1.33, 1.548), (1.522, 1.548), (1.522, 1.612), (1.33, 1.612))], (.55, 0, 0), (R - .55, 0, 0), yellow))
x = 1.7
while x < R - 1.6: b(x - .012, x + .012, 1.35, 1.455, 1.2, 1.54, frame, 0); x += 1.18 + random.uniform(-.02, .02) # stiffeners
b(-.5, R, 0, 1.335, 1.585, DK, roof, 0); b(-.3, R - .2, 0, .42, .98, 1.58, frame, .02); b(1.0, R - 1.0, .3, 1.31, 1.50, 1.58, frame, 0)
for k in range(3): add(sweep("pipe", [(.021 * math.cos(a * PI / 3), .021 * math.sin(a * PI / 3)) for a in range(6)], (1.2, 1.40 + .0 * k, 1.27 + k * .075), (R - 1.2, 1.40, 1.27 + k * .075), frame))
for e, d in ((-.5, 1), (R, -1)): # each end: platform edge, step well with four treads, stringers
    X = lambda q: e + d * q; lo = lambda a, c: (min(X(a), X(c)), max(X(a), X(c)))
    for k, z in enumerate((.42, .72, 1.02, 1.32)): b(*lo(.12, .74), 1.12 + .02 * k, 1.47 - .02 * k, z, z + .028, frame, .006); b(*lo(.12, .74), 1.455 - .02 * k, 1.475 - .02 * k, z - .012, z + .034, yellow, .004); b(*lo(.12, .74), 1.10, 1.115, z, z + .3, frame, 0)
    b(*lo(.74, .765), 1.0, 1.49, .36, 1.6, frame, .006); b(*lo(.0, .14), .9, 1.5, 1.52, DK, roof, .008); b(*lo(.74, 1.1), .9, 1.5, 1.5, DK, roof, .008)
    for q in (.10, .80): rod([(X(q), 1.50, .62), (X(q), 1.545, .66), (X(q), 1.545, 2.45), (X(q), 1.50, 2.62), (X(q), 1.44, 2.66)], .017, rail)
    # rails across the platform: two posts and a chain's sag between
    for y in (.48, 1.38): rod([(X(.03), y, 1.5), (X(.03), y, 2.62)], .02, rail)
    rod([(X(.03), .48, 2.62), (X(.03), .95, 2.63), (X(.03), 1.38, 2.62)], .02, rail); rod([(X(.03), .48, 2.12), (X(.03), 1.38, 2.12)], .016, rail); rod([(X(.03), .48, 2.55), (X(.03), .3, 2.46), (X(.03), .12, 2.42), (X(.03), 0, 2.415)], .008, steel, 4)
    # draft pocket either side of the coupler, uncoupling, hoses for the brakes and the engines behind
    for k in range(4): y = .52 + .075 * k; z = 1.16; rod([(X(-.04), y, z), (X(-.10), y, z - .05), (X(-.12), y + .01, z - .3), (X(-.10), y + .015, z - .52 - .03 * (k % 3))], .017, rubber, 6); b(*lo(-.075, -.03), y - .025, y + .025, z - .03, z + .03, steel, .004); b(*lo(-.14, -.07), y - .012, y + .042, z - .6 - .03 * (k % 3), z - .52 - .03 * (k % 3), steel, .006)
    b(*lo(-.10, .0), .22, .42, 1.42, 1.58, frame, .012); add(lathe("mu", [(0, -.05), (.05, -.05), (.05, .02), (0, .03)], steel, 10, "x", (X(-.10), .32, 1.5)))
# the pilot: plate with the coupler's gate, ribs, a bent plow under it
pl = [(1.5, .42), (1.5, 1.6), (.0, 1.6), (0, 1.22), (.34, 1.22), (.36, .58), (0, .58), (0, .36), (1.35, .36)]
full = lambda q: [p for p in q if p[0] > 0] + [(-y, z) for y, z in q[::-1] if y > 0]
wall([rounded([(1.5, .40), (1.5, 1.6), (-1.5, 1.6), (-1.5, .40)], .06, 2), R4(-.33, .33, .56, 1.2, .05, 2)], .018, -.525, pilot, .006); wall([R4(-.40, .40, .49, 1.27, .06, 2), R4(-.32, .32, .57, 1.19, .05, 2)], .028, -.545, frame, .008)
wall([rounded([(1.5, .55), (1.5, 1.6), (-1.5, 1.6), (-1.5, .55)], .06, 2), R4(-.33, .33, .56, 1.2, .05, 2)], .018, R + .02, frame, .006)
add(K.mesh("plow", [(-.56, 1.46, .46), (-.60, 0, .46), (-.64, 1.40, .30), (-.80, 0, .30), (-.66, 1.36, .12), (-.90, 0, .12), (-.64, 1.36, .12), (-.88, 0, .12), (-.54, 1.46, .46), (-.58, 0, .46)], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 9, 8), (0, 2, 4, 6, 8)], pilot)); K.fix(S[-1])
for y in (.75, 1.2): bolt(-.55, y, .50, .02, -.02, steel, "x"); bolt(-.55, y, 1.45, .018, -.018, steel, "x")
for k in range(5): z = 1.44 + k * .036; b(-.62 + .012 * abs(k - 2), -.53, 0, .92, z, z + .018, frame, .004) # the anticlimber's ribs

# ---- the nose ----
def nose():
    o = [(1.95, 1.43), (.34, 1.43), (.0, .84), (.0, -.84), (.34, -1.43), (1.95, -1.43)]; top = lambda x: 3.38 + .05 * x
    v = [(x, y, DK) for x, y in o] + [(x + (.07 if x < 1 else 0), y * .985, top(x)) for x, y in o]; n = 6; q = K.mesh("nose", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], body); K.fix(q); K.mod(q, "BEVEL", width=.06, segments=3, limit_method="ANGLE", angle_limit=.5); return q
add(nose(), U)
q = len(U); b(-.012, .06, -.80, -.24, DK + .06, 3.12, body2, .014, 2, U); U[-1].rotation_euler = (0, 0, 0) # its door, with hinges, latch, a small lamp's grab
for z in (1.85, 2.4, 2.95): add(lathe("hinge", [(.014, -.06), (.014, .06)], body, 8, "z", (-.004, -.82, z)), U)
b(-.045, -.01, -.33, -.29, 2.28, 2.5, steel, .004, 1, U); rod([(.0, -.18, 1.95), (-.05, -.18, 1.95), (-.05, -.18, 2.75), (.0, -.18, 2.75)], .012, rail, 6, U)
b(-.03, .08, .22, .74, 2.35, 2.75, body3, .01, 1, U) # sand box lid, its clamp; grab irons
b(-.05, -.02, .46, .5, 2.33, 2.4, steel, .003, 1, U)
for k in range(4): z = 1.86 + k * .32; add(tube("rod", [(.1, 1.12, z), (.04, 1.13, z), (.21, 1.40, z), (.27, 1.38, z)], .012, rail, 8), S)
wall([R4(-.33, .33, 2.90, 3.24, .07, 3), *[[(s * .15 + .105 * math.cos(-a * PI / 8), 3.07 + .105 * math.sin(-a * PI / 8)) for a in range(16)] for s in (-1, 1)]], .10, -.02, body3, .012, U) # the lamps' case
for s in (-1, 1): add(lathe("dish", [(.105, -.115), (.10, -.075), (.0, -.06)], steel, 16, "x", (0, s * .15, 3.07)), U)
b(-.46, -.30, 1.02, 1.24, DK, 1.66, frame, .004); b(-.47, -.29, 1.02, 1.26, 1.66, 1.90, body3, .025, 2); add(lathe("ditch", [(.095, -.03), (.108, -.03), (.108, .02), (.09, .02)], steel, 16, "x", (-.475, 1.14, 1.78))) # ditch lights on the deck

# ---- the cab: plates with real windows ----
CX0, CX1 = 1.92, 4.95; side = [R4(2.42, 3.32, 3.28, 4.1, .06), R4(3.46, 4.36, 3.28, 4.1, .06)]
add(plate("cabside", [rounded([(CX0, DK), (CX1, DK), (CX1, CAB), (CX0 + .02, CAB)], .02, 1), *side], .03, W - .03, body, .008)); add(plate("skin", [R4(2.0, 2.3, 1.75, 3.15, .03, 1)], .008, W + .004, body2, .004))
for L in side: add(plate("gasket", [inset(L, -.028), inset(L, .012)], .042, W - .03, rubber, .006))
b(3.37, 3.41, W - .02, W + .02, 3.22, 4.16, steel, .004); b(2.40, 4.40, W - .005, W + .06, 3.19, 3.225, steel, .008) # window track, arm rest
for x0, x1 in ((2.38, 3.36), (3.42, 4.40)): add(K.mesh("shade", [(x0, W, 4.2), (x1, W, 4.2), (x1, W + .3, 4.13), (x0, W + .3, 4.13), (x1, W + .3, 4.10), (x0, W + .3, 4.10), (x1, W, 4.17), (x0, W, 4.17)], [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7), (0, 3, 5, 7), (1, 6, 4, 2)], body3))
wsh = R4(.10, 1.32, 3.56, 4.26, .07); wm = [(-y, z) for y, z in wsh[::-1]]
wall([rounded([(W, DK), (W, CAB), (-W, CAB), (-W, DK)], .02, 1), wsh, wm], .03, CX0, body, .008)
wall([inset(wsh, -.032), inset(wsh, .012)], .045, CX0, rubber, .006); wall([R4(-W, W, DK, CAB, .02, 1), R4(1.08, 1.44, 1.7, 3.7, .04), R4(-1.44, -1.08, 1.7, 3.7, .04)], .03, CX1, body, .006); b(CX1 - .01, CX1 + .025, 1.09, 1.43, 1.71, 3.69, body2, .01); b(CX1 + .02, CX1 + .05, 1.12, 1.16, 2.55, 2.75, steel, .004)
rod([(CX0 - .05, .72, 4.32), (CX0 - .075, .72, 4.30), (CX0 - .075, .50, 3.68)], .008, rubber, 4); b(CX0 - .085, CX0 - .06, .46, .5, 3.62, 4.12, rubber, .004); b(CX0 - .07, CX0 - .02, .68, .76, 4.28, 4.36, steel, .008) # wiper
rf = rounded([(1.54, CAB - .02), (1.54, CAB + .035), (1.0, 4.60), (.0, 4.655)], .05, 2); add(loft([(0, CAB - .02)] + rf[:], CX0 - .10, CX1 + .06, roof, bev=.012)) # roof with a drip edge
b(CX0 - .13, CX0 - .02, .62, 1.24, 4.36, 4.60, body3, .015); rod([(CX0 + .1, 1.50, 4.35), (CX0 + .1, 1.72, 4.3), (CX0 + .1, 1.76, 3.95)], .009, steel, 5); b(CX0 + .08, CX0 + .11, 1.66, 1.86, 3.62, 4.0, rubber, .01) # number board's case, mirror
b(3.0, 4.0, .35, 1.15, 4.55, 4.78, roof, .03, 2); add(lathe("dome", [(.12, 0), (.12, .05), (.08, .1), (0, .12)], roof, 12, "z", (2.5, 0, 4.63)), U)
for y, l, z in ((-.24, .30, 4.80), (-.12, .42, 4.86), (0, .36, 4.80), (.12, .5, 4.86), (.24, .33, 4.80)): add(lathe("horn", [(.0, .05), (.022, .05), (.024, -l * .5), (.045, -l * .85), (.075, -l), (.068, -l), (.02, -l * .6), (0, -l * .6)], steel, 10, "x", (4.6, y, z)), U)
b(4.55, 4.66, -.3, .3, 4.74, 4.79, steel, .01, 1, U); b(4.57, 4.63, -.04, .04, 4.62, 4.75, steel, .005, 1, U)
# in it: floor, back wall, a desk on the driver's side, seats
b(CX0 + .05, CX1 - .05, 0, W - .07, 2.48, 2.52, inside, 0); b(CX1 - .10, CX1 - .06, 0, W - .07, 2.5, CAB, inside, 0); b(CX0 + .04, CX0 + .42, .05, 1.42, 2.5, 3.42, inside, .03); b(CX0 + .44, CX0 + .95, .12, .42, 2.5, 3.45, inside, .04); b(CX0 + .05, CX1, 0, W - .07, CAB - .06, CAB - .03, inside, 0)
for z, r in ((3.5, .02), (3.47, .015)): rod([(CX0 + .6 + r, .28, 3.4), (CX0 + .62 + r, .28, z + .1)], r * .6, steel, 5)
for x in (3.2, 4.25): b(x, x + .5, .72, 1.2, 2.92, 3.04, seat, .04, 2); b(x + .44, x + .56, .74, 1.18, 3.0, 3.72, seat, .04, 2); b(x + .2, x + .3, .92, 1.0, 2.5, 2.95, steel, .01); b(x + .47, x + .55, .84, 1.08, 3.75, 3.92, seat, .03, 2)

# ---- the long hood ----
HT = 4.22; H0, H1 = 4.98, 21.62; sec = lambda w, t, r=.13: [(0, DK), (w, DK)] + rounded([(w + .001, DK + 1), (w, t), (0, t + .035)], r, 3)[1:-1] + [(0, t + .035)]
add(loft(sec(HW, HT), H0, H1, body, bev=.0)); b(H0, H1, HW, HW + .02, DK, DK + .10, body3, .006)
b(5.02, 6.55, HW, HW + .24, DK, DK + .62, body2, .015); b(5.0, 6.57, HW - .01, HW + .27, DK + .62, DK + .66, body3, .012) # battery box, its lids
for x in (5.25, 5.75, 6.25): b(x, x + .08, HW + .24, HW + .27, DK + .5, DK + .64, steel, .004)
door(5.06, 5.80, 2.38, 3.40, HW, vents=0); door(5.80, 6.54, 2.38, 3.40, HW, hinge=1); slats(5.14, 6.46, 3.52, 4.0, HW, .06)
slats(6.78, 8.04, 2.95, 4.0, HW, .07); door(6.72, 7.42, DK + .13, 2.82, HW); door(7.42, 8.10, DK + .13, 2.82, HW, hinge=1)
x = 8.16; k = 0
while x < 15.3: # the engine's doors, pairs of unlike width, some with vents, some replaced by a flat patch
    w = (.70, .70, .62, .84, .84, .70, .66, .74, .74, .62)[k % 10]; door(x, x + w, DK + .13, 3.36 if 9.3 < x < 13.3 else 3.74, HW, hinge=k % 2, vents=(0, 0, 5, 0, 7, 0, 0, 5)[k % 8], latches=2); x += w + (.0 if k % 2 == 0 else .035); k += 1
for x in (8.5, 9.0, 13.8, 14.6): b(x, x + .34, HW - .01, HW + .012, 3.86, 4.0, body2, .006)
# the dynamic brake's blister: wider, a grille in its side, a hatch over it
add(loft([(0, 3.42), (HW - .02, 3.42), (1.17, 3.56)] + rounded([(1.17, 3.6), (1.17, 4.38), (0, 4.45)], .12, 3)[1:-1] + [(0, 4.45)], 9.35, 13.25, body2, bev=.015)); slats(9.62, 11.2, 3.68, 4.16, 1.17, .06); slats(11.42, 13.0, 3.68, 4.16, 1.17, .06)
for x in (9.5, 11.31, 13.1): b(x - .03, x + .03, .2, 1.19, 4.36, 4.47, body, .01)
# the radiators: wings that reach out, screens leaning under them, doors below, three fans on top
x0, x1 = 15.62, 21.35; add(loft([(0, 3.28), (HW - .02, 3.28), (1.43, 3.62), (1.46, 3.68), (1.46, 4.18), (1.38, 4.27), (0, 4.36)], x0, x1, body, bev=.014)); slats(x0 + .16, x1 - .16, 3.72, 4.12, 1.46, .055, posts=.92)
for i in range(7): xx = x0 + .1 + i * (x1 - x0 - .2) / 6; add(K.mesh("rib", [(xx - .012, HW - .02, 3.26), (xx - .012, 1.44, 3.615), (xx - .012, 1.40, 3.58), (xx - .012, HW, 2.98), (xx + .012, HW - .02, 3.26), (xx + .012, 1.44, 3.615), (xx + .012, 1.40, 3.58), (xx + .012, HW, 2.98)], [(0, 1, 2, 3), (4, 7, 6, 5), (3, 2, 6, 7), (2, 1, 5, 6)], body3))
x = x0 + .06; k = 0
while x < x1 - .5: w = (.92, .92, .66, .80, .80, .98)[k % 6]; w = min(w, x1 - x); door(x, x + w, DK + .13, 3.0, HW, hinge=k % 2, vents=(0, 6, 0, 0, 9)[k % 5]); x += w + .01; k += 1
for x in (16.7, 18.45, 20.2): add(lathe("fan", [(.72, 4.30), (.72, 4.5), (.66, 4.52), (.62, 4.46), (.62, 4.36), (.1, 4.36), (.1, 4.44), (0, 4.45)], roof, 24, "z", (x, 0, 0)), U)
for x in (16.7, 18.45, 20.2):
    for a in range(4): t = a * PI / 4 + .2; add(tube("rod", [(x - .66 * math.cos(t), -.66 * math.sin(t), 4.5), (x + .66 * math.cos(t), .66 * math.sin(t), 4.5)], .01, steel, 4), U)
b(8.35, 9.05, -.24, .24, 4.2, 4.56, grille, .02, 2, U); b(8.42, 8.98, -.17, .17, 4.5, 4.565, rubber, .0, 1, U); add(lathe("bell", [(.0, .20), (.05, .20), (.07, .14), (.09, .05), (.13, 0), (.12, 0), (.0, .1)], steel, 14, "z", (7.4, .55, 4.3)), U); rod([(7.4, .36, 4.24), (7.4, .36, 4.52), (7.4, .55, 4.55), (7.4, .74, 4.52), (7.4, .74, 4.24)], .016, steel, 5, U)
for x in (6.2, 8.0, 14.2, 15.2): b(x - .05, x + .05, .60, .72, 4.24, 4.30, steel, .01) # lifting eyes
# its back end: door, grab irons, lamps' case, sand box
b(H1 - .01, H1 + .03, .18, .80, DK + .1, 3.3, body2, .014); b(H1 + .0, H1 + .10, 0, .34, 3.5, 3.8, body3, .02, 2); b(H1, H1 + .3, .55, .95, DK, 2.3, body3, .02)
for k in range(5): z = 1.95 + k * .38; rod([(H1 - .02, .86, z), (H1 + .06, .86, z), (H1 + .06, .95, z), (H1 - .02, .95, z)], .011, rail, 4)

# ---- handrails ----
Y = 1.47; zs = DK + 1.05; xs = [5.35 + i * 1.375 for i in range(12)]
rod([(5.05, 1.40, zs + .02), (5.2, Y, zs)] + [(x + .7, Y, zs - .006) for x in xs[:-1]] + [(21.0, Y, zs), (R - .77, Y, zs - .02), (R - .5, Y + .03, zs - .04)], .02, rail, 8); rod([(5.2, Y, DK + .55), (R - .8, Y, DK + .55)], .013, rail, 8)
for x in xs + [21.1]: rod([(x, Y, 1.52), (x, Y, zs - .01)], .019, rail, 8); b(x - .035, x + .035, 1.45, 1.53, 1.48, 1.545, steel, .006); add(lathe("ball", [(0, -.03), (.03, -.02), (.034, 0), (.03, .02), (0, .03)], rail, 8, "z", (x, Y, zs - .004)))
rod([(.35, 1.47, zs - .06), (1.2, 1.47, zs), (1.86, 1.47, zs)], .02, rail, 8); rod([(1.25, 1.47, 1.55), (1.25, 1.47, zs)], .019, rail, 8)
for x in (CX0 + .08, CX1 - .08): rod([(x, W, 1.9), (x, W + .06, 1.92), (x, W + .06, 3.3), (x, W, 3.32)], .014, rail, 8)

# ---- under it: the tank, reservoirs, boxes ----
T0, T1 = 7.05, 14.75; prof = [(0, .24)] + rounded([(0, .24), (1.02, .24), (1.45, .52), (1.45, .93), (1.10, 1.0), (0, 1.0)], .13, 3)[1:-2] + [(0, 1.0)]
add(loft(prof, T0, T1, tank, bev=.02)); ring = [(y + (.012 if y > .1 else 0), z + (-.012 if z < .3 else .012 if z > .95 else 0)) for y, z in prof]
for x in (T0 + .02, 9.3, 9.42, 12.4, T1 - .06): add(loft(ring, x, x + .035, tank))
for x in (8.0, 13.6): add(lathe("filler", [(.0, 1.60), (.055, 1.60), (.06, 1.585), (.06, 1.56), (.045, 1.555), (.045, 1.44), (0, 1.44)], steel, 12, "y", (x, 0, .84))); b(x - .09, x + .09, 1.44, 1.455, .72, .96, frame, .004); add(lathe("gauge", [(0, 1.472), (.05, 1.472), (.058, 1.465), (.058, 1.44)], steel, 14, "y", (x + .42, 0, .72))); rod([(x + .22, 1.40, .97), (x + .22, 1.44, 1.05), (x + .22, 1.44, 1.16)], .02, frame, 6)
add(lathe("air", [(0, 7.7), (.10, 7.73), (.155, 7.80), (.17, 7.9), (.17, 10.6), (.155, 10.7), (.10, 10.77), (0, 10.8)], tank, 18, "x", (0, 1.24, 1.18))); add(lathe("air", [(0, 11.0), (.10, 11.03), (.155, 11.1), (.17, 11.2), (.17, 13.9), (.155, 14.0), (.10, 14.07), (0, 14.1)], tank, 18, "x", (0, 1.24, 1.18)))
for x in (8.2, 10.3, 11.5, 13.6): add(lathe("strap", [(.176, x), (.176, x + .05)], steel, 18, "x", (0, 1.24, 1.18)))
rod([(10.75, 1.24, 1.18), (10.9, 1.28, 1.18), (11.05, 1.24, 1.18)], .02, frame); b(14.9, 15.12, 1.0, 1.36, .72, 1.18, frame, .02); b(6.62, 6.95, 1.05, 1.38, .70, 1.15, frame, .02); rod([(14.4, 1.36, 1.1), (14.7, 1.36, 1.0), (15.0, 1.34, .74), (15.0, 1.3, .5)], .016, frame)
for x in (T0 + .5, 10.4, 13.9): b(x, x + .3, 1.448, 1.46, .55, .75, frame, .003)

# ---- the numbers (each its own way round) ----
num = picture("num", 1024, 512, lambda d: letters(d, (512, 262), "4417", 500)); bd = picture("board", 1024, 384, lambda d: letters(d, (512, 200), "4417", 390)); 
small = picture("small", 1024, 512, lambda d: [letters(d, (512, 80 + 105 * i), s, 92) for i, s in enumerate(("FUEL CAP 4400 GAL", "SAND 48 CU FT", "BLT 6-91  LT WT 391000", "DO NOT HUMP"))])
for s in (-1, 1):
    a, c = (2.55, 4.45) if s < 0 else (4.45, 2.55); m = M(f"num{s}", DARK, seed=1, foot=2.35, colour=stencil(num, 0, a, c, 2.12, 3.07, (.42, .405, .36, 1))); b(2.5, 4.5, *sorted((s * W, s * (W + .003))), 2.14, 3.05, m, .001, 1, U)
    a, c = (8.9, 10.5) if s < 0 else (10.5, 8.9); m = M(f"small{s}", (.075, .078, .076), seed=5, foot=1.0, colour=stencil(small, 0, a, c, .5, 1.0 + .3, (.36, .35, .31, 1), 1)) if 0 else None
    y0, y1 = (1.22, .64) if s > 0 else (-.64, -1.22); m = M(f"board{s}", (.022, .022, .022), seed=3, wear=.1, runs=.2, colour=stencil(bd, 1, y0, y1, 4.38, 4.58, (.55, .54, .5, 1), 1)); b(CX0 - .137, CX0 - .125, *sorted((y0, y1)), 4.38, 4.58, m, .002, 1, U)

# ---- put together ----
def cut(o):
    """The side of y > 0 only, open at the middle."""
    m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.bisect_plane(m, geom=m.verts[:] + m.edges[:] + m.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True); bmesh.ops.delete(m, geom=[f for f in m.faces if all(abs(v.co.y) < 1e-4 for v in f.verts)], context="FACES"); m.to_mesh(o.data); m.free(); return o
def mirror(o):
    n = K.copy(o); n.data = o.data.copy(); n.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); n.data.flip_normals(); return n
half = cut(K.join("half", S)); one = K.join("one", U); print("side", K.tris(half), "single", K.tris(one), flush=True)
gm = K.G("glass").m; lm = K.G("lamps").m; g = [] # glass: panes set in the gaskets
for s in (-1, 1):
    for L in side: g.append(K.mesh("pane", [(x, s * (W - .03), z) for x, z in L], [tuple(range(len(L)))], gm))
    L = [(s * y, z) for y, z in wsh]; g.append(K.mesh("pane", [(CX0, y, z) for y, z in L], [tuple(range(len(L)))], gm))
lens = lambda x, y, z, r: lathe("lens", [(0, x - r * .16), (r * .5, x - r * .12), (r, x)], lm, 16, "x", (0, y, z))
L = [lens(-.098, s * .15, 3.07, .10) for s in (-1, 1)] + [lens(-.49, s * 1.14, 1.78, .092) for s in (-1, 1)]
glass = K.join("glass", g); lamps = K.join("lamps", L)
for o in (glass, lamps): b_ = bmesh.new(); b_.from_mesh(o.data); [b_.faces.remove(f) for f in b_.faces[:] if o is lamps and len(f.verts) > 6]; b_.to_mesh(o.data); b_.free()
if SIZE == 0:
    from PIL import Image
    mirror(half); lm.node_tree.nodes.clear(); V = [((-4.2, -5.6, 2.3), (1.6, 0, 2.3), 34), ((5.5, -7.5, 1.9), (9, 0, 2.2), 26), ((14.5, -7, 1.6), (18.5, 0, 2.3), 26), ((-1.2, -3.4, 1.7), (1.2, -.8, 1.9), 28)]; I = []
    for i, (e, a, l) in enumerate(V): f = f"{K.OUT}/ll{i}.png"; K.look(f, e, a, l, (800, 520), sun=(-.5, -.6, .7), samples=8); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (1600, 1040)); [w.paste(q, (i % 2 * 800, i // 2 * 520)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/loco-look.jpg", quality=86); sys.exit()
mate = mirror(half); n = len(half.data.polygons)
for i, o in enumerate((half, one)): o.data.attributes.new("part", "INT", "FACE").data.foreach_set("value", [i] * len(o.data.polygons))
bpy.ops.object.select_all(action="DESELECT"); half.select_set(True); one.select_set(True); C.view_layer.objects.active = half; bpy.ops.object.join(); K.unwrap(half, 66, .0008); K.sheet(half, "loco", SIZE); D.objects.remove(mate)
m2 = K.copy(half); m2.data = half.data.copy(); q = bmesh.new(); q.from_mesh(m2.data); k = q.faces.layers.int["part"]; bmesh.ops.delete(q, geom=[f for f in q.faces if f[k] == 1], context="FACES"); q.to_mesh(m2.data); q.free(); m2.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); m2.data.flip_normals()
loco = K.join("loco", [half, m2]); loco.data.attributes.remove(loco.data.attributes["part"])
for o, n in ((loco, "loco"), (glass, "glass"), (lamps, "lamps")): o.name = o.data.name = n
K.save("loco", [loco, glass, lamps], 1)
import subprocess; print(subprocess.run(["node", K.HERE + "/lighter.mjs", K.OUT + "/loco.glb", K.WORLD + "/models/loco1.glb", "glass=1,lamps=1,.5", ".002"], capture_output=True, text=True).stdout.split("\n")[-2])
K.pack("loco", (SIZE, SIZE // 2))
