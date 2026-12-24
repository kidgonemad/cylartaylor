# What stands and hangs about the hearth: the shelf over the fire (half a split
# log, bark still on it in places, strapped to its corbels), the candles in
# their own wax, matches, pine cones, bellows on a nail, the axe by the wood;
# and the frames round the covers and the map, with their mounts, wires, nails
# and glass. models/mantel.glb in the room's own metres (Blender y = -z of the
# page). Sheets: mantelwood, mantelbits, metalmantel; "glass..." wears none
# (house.js, CLEAR). Scans: Poly Haven (CC0).
#   python mantel.py [sheet size] [samples] [sheets to bake, comma between; "none": shapes only]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, random
import numpy as np
from mathutils import Vector, Matrix, noise
from kit import box, lathe, D, C, rounded
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
WHICH = sys.argv[3].split(",") if len(sys.argv) > 3 else None
import wares; from wares import *
wares.TAG = "mantel"; seed(23); BIN = dict(wood=[], bits=[], metal=[]); GLASS = []; rr = rnd.uniform
def add(sheet, *L): BIN[sheet] += L; return L[0]
def grid(name, P, m, wrap=True, caps=False):
    """Rows of points -> skin; wrap: each row runs round."""
    n = len(P[0]); F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n if wrap else n - 1)]
    if caps: F += [tuple(range(n))[::-1], tuple(range((len(P) - 1) * n, len(P) * n))]
    o = K.mesh(name, [p for r in P for p in r], F, m); K.fix(o); return o
fb = lambda *p, s=1.0, o=4: noise.fractal(Vector((*p, 0, 0)[:3]) / s, 1.0, 2.0, o)
step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
TOP = 1.5648; CAND = ((-.75, .2), (-.62, .13), (.66, .17)); CY = 8.43 # (house.js CANDLES)

# ---- the shelf: half a log, split and hewn flat, its bark let go here and there ----
def shelfwood():
    g = start("shelf", .006, .10); c, h, r = timber(g, (.40, .215, .098), .5, 1.15, .62); up = g.n("SeparateXYZ", {0: g.n("NewGeometry").outputs["Normal"]}).outputs[2]
    bark = g.n("Attribute", attribute_name="bark").outputs["Fac"]; f = g.noise(.016, 4, seed=11); bark = g.ramp(g.math("ADD", bark, g.math("MULTIPLY", g.math("SUBTRACT", f, .5), .7)), .40, .56)
    # the wood under the bark: pale, smooth, the beetles' galleries in it
    sap = g.math("MULTIPLY", g.ramp(up, .55, .15), g.ramp(up, -.95, -.6)); c = g.mix(g.math("MULTIPLY", sap, .45), c, mul(g, g.mix(.5, c, (.52, .34, .175, 1)), 1.18))
    w = g.n("TexNoise", {"Vector": g.pos, "Scale": 26.0, "Detail": 2}).outputs[1]; bv = g.n("VectorMath", {0: g.pos, 1: g.n("VectorMath", {0: w, "Scale": .035}, operation="SCALE")}, operation="ADD"); bo = g.n("TexVoronoi", {"Vector": g.n("Mapping", {"Vector": bv, "Scale": (15, 26, 26)}), "Scale": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0]
    gal = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(bo, .035, .018), sap), g.ramp(g.noise(.19, 3, seed=17), .54, .6)); c = g.mix(g.math("MULTIPLY", gal, .75), c, (.085, .045, .022, 1)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", gal, .0014))
    # knots
    for x, y, z, q in ((-.92, 8.30, 1.50, .020), (-.33, 8.285, 1.485, .016), (.24, 8.36, 1.565, .021), (.55, 8.29, 1.455, .023), (.97, 8.42, 1.565, .015), (-.55, 8.47, 1.565, .017)):
        d = g.n("VectorMath", {0: g.n("VectorMath", {0: g.n("VectorMath", {0: g.pos, 1: (x, y, z)}, operation="SUBTRACT"), 1: (.62, 1, 1)}, operation="MULTIPLY")}, operation="LENGTH").outputs["Value"]; d = g.math("ADD", d, g.math("MULTIPLY", g.math("SUBTRACT", g.noise(.02, 2, seed=x * 9), .5), q * .5)); kn = g.ramp(d, q, q * .72); rg = g.math("MULTIPLY", g.math("ADD", g.math("SINE", g.math("MULTIPLY", d, 2100.0)), 1.0), .5)
        c = g.mix(g.math("MULTIPLY", g.ramp(d, q * 2.1, q), .35), c, mul(g, c, .55)); c = g.mix(kn, c, g.mix(rg, (.125, .055, .022, 1), (.21, .098, .04, 1))); rim = g.math("MULTIPLY", g.ramp(d, q * 1.12, q * .98), g.ramp(d, q * .78, q * .92)); c = g.mix(g.math("MULTIPLY", rim, .8), c, (.028, .015, .008, 1)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", rim, .0011))
    # long checks, opened as it dried
    ck = g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", g.x, 1.15), 1: g.math("MULTIPLY", g.v, 17.0), 2: 3.7}), "Scale": 1.0, "Detail": 5, "Roughness": .62}).outputs[0]; ck = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", ck, .5)), .0085, .002), g.ramp(g.noise(.3, 2, seed=29), .46, .56)), g.math("SUBTRACT", 1.0, g.end)); c = g.mix(g.math("MULTIPLY", ck, .85), c, (.022, .012, .007, 1)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", ck, .0032))
    # on top: rings of cups, wax let fall by the candles and scraped off, dust along the wall; all of it rubbed by hands along the front
    flat = g.ramp(up, .75, .95)
    for x, y, q, s in ((.86, 8.42, .036, .8), (.78, 8.39, .036, .45), (.50, 8.37, .038, .55), (-.30, 8.40, .035, .5), (-.18, 8.36, .036, .3)):
        d = g.math("ABSOLUTE", g.math("SUBTRACT", g.n("VectorMath", {0: g.pos, 1: (x, y, TOP)}, operation="DISTANCE").outputs["Value"], q)); c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(d, .0034, .0012), g.ramp(g.noise(.03, 2, seed=x * 7), .38, .56)), g.math("MULTIPLY", flat, s)), c, mul(g, c, .30))
    drops = g.ramp(g.n("TexVoronoi", {"Vector": g.n("Mapping", {"Vector": g.pos, "Scale": (62, 62, 62)}), "Scale": 1.0}).outputs[0], .30, .22); by = 0.0
    for x, _ in CAND: by = g.math("MAXIMUM", by, g.ramp(g.n("VectorMath", {0: g.pos, 1: (x, 8.38, TOP)}, operation="DISTANCE").outputs["Value"], .20, .05))
    drops = g.math("MULTIPLY", g.math("MULTIPLY", drops, flat), g.ramp(g.math("MULTIPLY", by, g.noise(.03, 1, seed=41)), .28, .34)); c = g.mix(g.math("MULTIPLY", drops, .85), c, (.60, .50, .33, 1)); h = g.math("ADD", h, g.math("MULTIPLY", drops, .0011))
    c = g.mix(g.math("MULTIPLY", g.near, .4), c, mul(g, c, 1.7)); dust = g.math("MULTIPLY", flat, g.math("MULTIPLY", g.ramp(g.math("ADD", g.y, g.math("MULTIPLY", g.mid, .12)), 8.47, 8.62), .55)); c = g.mix(dust, c, (.235, .20, .16, 1))
    # bark: plates, black between them, its broken edge dark where it stands off the wood
    s = K.scan("pine_bark"); t = {}
    for k in "ch": q = g.n("TexImage", {"Vector": g.n("CombineXYZ", {0: g.math("DIVIDE", g.v, .34), 1: g.math("DIVIDE", g.u, .42)})}); q.image = s[k]; t[k] = q.outputs[0]
    bc = g.mix(.55, t["c"], g.mix(g.mid, (.115, .070, .044, 1), (.24, .165, .11, 1))); bc = g.mix(g.ramp(t["h"], .45, .12), bc, (.028, .017, .011, 1)); br = g.math("MULTIPLY", g.ramp(bark, .02, .4), g.ramp(bark, .98, .6)); c = g.mix(bark, c, bc); c = g.mix(g.math("MULTIPLY", br, .8), c, (.03, .018, .011, 1)); h = g.math("ADD", g.math("MULTIPLY", h, g.math("SUBTRACT", 1.0, bark)), g.math("MULTIPLY", bark, g.math("ADD", .0016, g.math("MULTIPLY", t["h"], .0068)))); r = g.math("ADD", g.math("MULTIPLY", r, g.math("SUBTRACT", 1.0, bark)), g.math("MULTIPLY", bark, .92))
    # and the smoke of all the winters along its belly, over the opening
    smoke = g.math("MULTIPLY", g.ramp(g.math("ADD", g.z, g.math("MULTIPLY", g.math("SUBTRACT", g.big, .5), .10)), 1.505, 1.405), g.ramp(g.math("ADD", g.math("ABSOLUTE", g.x), g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .5)), 1.05, .45)); c = g.mix(g.math("MULTIPLY", smoke, .86), c, (.020, .015, .012, 1)); r = g.math("ADD", r, g.math("MULTIPLY", smoke, .3), clamp=True)
    return done(g, c, r, h, .95, .55, shade=.5)
def shelf():
    m = shelfwood(); n = 230; P, B = [], []; oy, oz = 8.44 - .021, 1.545 + .11
    def flaw(x, a): # (how much bark still holds: a from 0, the upper lip, to 1, below)
        return step(fb(x * 1.0, a * .35, 2.0, s=.21) + .30 * math.sin(x * 2.3 + .6) - .42 * abs(a - .45) + .10, -.03, .10)
    for i in range(n + 1):
        x = -1.15 + 2.3 * i / n; e = 1 - .035 * (i in (0, n)); f = .014 * fb(x, 0, 0, s=.5, o=3) + .004 * fb(x, 3, 0, s=.08, o=3); R_, b = [], []
        for k in range(15): # hewn flat with an adze: shallow scallops, a lip
            y = 8.60 + (8.274 + f - 8.60) * k / 14; sc = abs(math.sin((x * 1.0 + .35 * y + .03 * fb(x, y, 1, s=.2)) * PI / .092)); z = TOP - .0024 * (1 - sc) * (.4 + .6 * step(fb(x, y, 8, s=.3), -.4, .4)) - .0008 * abs(fb(x * .35, y, 5, s=.05)) - (.0045 if k == 14 else .0008 if k == 13 else 0); R_.append((y, z)); b.append(0)
        for k in range(22):
            t = k / 21; a = .10 + 1.36 * t; w = flaw(x, t); q = 1 + .035 * fb(x * 1.3, a * 2, 1, s=.16) + .014 * fb(x, a * 3, 4, s=.045) - .035 * (1 - w); y, z = 8.42 + f - math.cos(a) * .160 * q, 1.552 - math.sin(a) * .154 * q; R_.append((y, z)); b.append(w)
        for y in (8.45, 8.49, 8.53, 8.57, 8.60): R_.append((y, 1.397 + .0015 * fb(x, y, 2, s=.1))); b.append(0)
        P.append([(x + ((.012 * fb(y * 3, z * 3, i, s=.1)) if i in (0, n) else 0), 8.6 + (y - 8.6) * e - oy, 1.565 + (z - 1.565) * e - oz) for y, z in R_]); B += b
    o = grid("shelf", P, m, caps=True); a = o.data.attributes.new("bark", "FLOAT", "POINT"); a.data.foreach_set("value", B); bm(o, lambda b: bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])); grain(o, 0); at(o, T(0, oy, oz))
    ir = metal("strap", (.105, .092, .082), (.17, .075, .034), .62, .62, .9); L = []
    for s in (-1, 1): # an iron strap over each end, down the front and under, on forged nails
        x0 = s * 1.0; rib = []
        for y, z in ((8.575, TOP + .0012), (8.50, TOP + .0012), (8.42, TOP + .0014), (8.35, TOP + .0012), (8.29, TOP - .0002), (8.262, TOP - .008), (8.251, TOP - .024), (8.252, 1.515), (8.262, 1.485), (8.281, 1.452), (8.312, 1.424), (8.352, 1.402), (8.40, 1.392)):
            f = .010 * fb(x0, 0, 0, s=.5, o=3); rib.append((y + f * (1 - step(y, 8.35, 8.5)), z))
        V = []
        for k, (y, z) in enumerate(rib):
            p, q = rib[max(0, k - 1)], rib[min(len(rib) - 1, k + 1)]; ty, tz = q[0] - p[0], q[1] - p[1]; l = math.hypot(ty, tz); ny, nz = tz / l, -ty / l; ny, nz = (ny, nz) if (ny * -1 + nz * 1) > 0 else (-ny, -nz); w = .0165 * (1 + .05 * fb(k * .4, s, 0)) * (.8 if k == 0 else 1); V.append([(x0 + a + .0008 * fb(k, a, 5), y + ny * d, z + nz * d) for a, d in ((-w, 0), (-w, .0026), (-w + .0014, .0040), (w - .0014, .0040), (w, .0026), (w, 0))])
        add("metal", loc(grid("strap", V, ir, caps=True)))
        for y, z, ny, nz in ((8.545, TOP + .005, 0, 1), (8.395, TOP + .005, 0, 1), (8.247 + .010 * fb(x0, 0, 0, s=.5, o=3), 1.500, -1, 0)):
            hd = turned([(0, 0), (.0068, 0), (.0072, .0012, .0006), (.0045, .0036, .001), (0, .0044)], ir, 6); add("metal", loc(at(hd, T(x0 + rr(-.004, .004), y, z) @ (R3(PI / 2, 0, 0) if ny else Matrix()) @ R3(0, 0, rr(0, 1)))))
    return o
add("wood", shelf())

# ---- candles: burnt a while, each its own way ----
def wax(name="wax"):
    g = start(name, .002, .03); c = g.mix(g.ramp(g.mid, .3, .7), (.70, .585, .385, 1), (.63, .50, .30, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(g.fine, .60, .74), .30), c, (.33, .25, .16, 1)); f = g.ramp(g.math("ADD", g.lz, g.math("MULTIPLY", g.mid, .03)), .035, .0); c = g.mix(g.math("MULTIPLY", f, .30), c, (.36, .26, .15, 1))
    return done(g, c, g.math("ADD", .34, g.math("MULTIPLY", g.mid, .22)), g.math("ADD", g.math("MULTIPLY", g.mid, .0009), g.math("MULTIPLY", g.fine, .00012)), .8, .35, (.16, .11, .06, 1), .25)
WAX = wax(); SOOT = glaze("wick", (.012, .010, .009), .9); CANDLE = []
def candle(x, h, base, r0, runs, lean=0.0):
    """runs: [(which way round, how far down it got (0 the foot, 1 the top), how thick)]"""
    N, M = 72, 46; H = TOP + h - base; P = []; lip = lambda a: .0035 * math.sin(a * 2 + x * 9) + .0016 * math.sin(a * 5 + x) - .0065 * max([math.exp(-((((a - q + PI) % (2 * PI)) - PI) / .30) ** 2) * min(1, w / .0035) for q, _, w in runs] + [0])
    def rad(a, t):
        r = r0 * (1.045 - .06 * t + .012 * fb(math.cos(a), math.sin(a), t * 4 + x, s=.8)) + .0005 * fb(t * 30, x, 0, s=1.0)
        for q, d, w in runs:
            da = ((a - q + .10 * math.sin(t * 9 + q * 5) + PI) % (2 * PI)) - PI; ww = .125 + .035 * math.sin(t * 13 + q); body = step(t, d - .012, d + .035); bead = math.exp(-((t - d - .02) / .030) ** 2) * .55; r += w * math.exp(-(da / ww) ** 2) * (body * (.85 + .15 * math.sin(t * 11 + q * 3)) + bead)
        return r + .0035 * math.exp(-t * H / .004)
    for i in range(M + 1):
        t = i / M; P.append([(rad(a, t) * math.cos(a), rad(a, t) * math.sin(a), H * t + lip(a) * t ** 6) for a in [2 * PI * k / N for k in range(N)]])
    for q, d in ((.955, .0012), (.90, .0008), (.84, -.0030), (.70, -.0062), (.40, -.0085), (.15, -.0080)): P.append([(rad(a, 1) * q * math.cos(a), rad(a, 1) * q * math.sin(a), H + lip(a) * max(0, (q - .4) / .6) + d) for a in [2 * PI * k / N for k in range(N)]])
    o = grid("candle", P, WAX, caps=True); at(o, T(x, CY, base)); w = horn("wick", [(0, 0, -.010), (.0006, 0, -.001), (.0002, .0004, .006), (.0022, .0008, .0115)], [.0012, .0012, .0011, .0008], SOOT, 7, 3); at(w, T(x, CY, base + H)); return [loc(o), loc(w)]
def puddle(x, y, z, r, seed_, m=None, h=.0028):
    N = 56; f = lambda a: r * (1 + .22 * fb(math.cos(a) * 1.3, math.sin(a) * 1.3, seed_, s=1.0, o=3) + .10 * math.sin(a * 3 + seed_)); P = []
    for q, d in ((1.0, 0.0), (1.005, .32), (.975, .72), (.92, .93), (.80, 1.0), (.55, 1.02), (.25, 1.05)): P.append([(x + f(a) * q * math.cos(a), y + f(a) * q * math.sin(a), z + h * d) for a in [2 * PI * k / N for k in range(N)]])
    return loc(grid("puddle", P, m or WAX, caps=True))
def saucer(name, prof, m, sides=64, dents=0.0, s=0): # beaten thin, not quite round any more
    o = turned(prof, m, sides)
    for v in o.data.vertices: q = noise.noise_vector(Vector((v.co.x * 14, v.co.y * 14, s))) * dents; v.co.z += q.z * min(1, v.co.xy.length / .05); v.co.x += q.x * .5; v.co.y += q.y * .5
    return o
def candles():
    tin = metal("pewter", (.50, .47, .42), (.13, .105, .082), .36, .62, .9); br = metal("stick", (.86, .60, .26), (.27, .155, .066), .30, .66, .8, .35)
    pl = saucer("plate", [(0, .0016), (.070, .0016), (.078, .0004, .002), (.084, .0022, .002), (.096, .0088, .004), (.121, .0112, .002), (.1236, .0128, .0008), (.1225, .0146, .0008), (.1195, .0136, .0008), (.095, .0112, .004), (.082, .0050, .003), (.076, .0040, .002), (0, .0040)], tin, 72, .0016, 3); at(pl, T(-.688, 8.428, TOP)); add("metal", loc(pl)); z = TOP + .0040
    CANDLE.extend(candle(-.75, .2, z + .0012, .0262, [(4.3, .10, .0046), (4.75, .43, .0034), (5.9, .02, .0052), (3.3, .62, .0028), (.6, .3, .003)])); CANDLE.extend(candle(-.62, .13, z + .0012, .0268, [(4.6, .0, .0056), (5.2, .28, .0038), (3.7, .50, .0032), (2.2, .1, .004)]))
    CANDLE.append(puddle(-.752, 8.424, z - .0004, .043, 1.3)); CANDLE.append(puddle(-.616, 8.417, z - .0004, .040, 4.1)); CANDLE.append(puddle(-.690, 8.372, z - .0002, .012, 7.7, h=.0016)); CANDLE.append(puddle(-.70, 8.335, TOP, .0085, 2.2, h=.0014))
    # a chamberstick: saucer, socket with its lip, a ring for the finger with a thumb rest
    st = saucer("saucer", [(0, .0022), (.046, .0022), (.050, .0006, .001), (.055, .0022, .001), (.066, .0098, .004), (.0725, .0142, .001), (.0722, .0160, .0008), (.0700, .0152, .0008), (.0625, .0100, .004), (.052, .0052, .002), (.016, .0056), (.013, .0085, .002), (.0125, .015, .002), (.0165, .0185, .002), (.0285, .0205, .001), (.0315, .0225, .001), (.0315, .0245, .001), (.0290, .0245, .001), (.0280, .0225), (0, .0225)], br, 64, .0009, 9); at(st, T(.66, CY, TOP)); add("metal", loc(st))
    lp = horn("ring", [(.070, 0, .012), (.082, 0, .020), (.099, 0, .022), (.111, 0, .010), (.104, 0, -.003), (.088, 0, -.004), (.076, 0, .004)], .0030, br, 10, 5, 1.7, up=(0, 1, 0)); at(lp, T(.66, CY, TOP + .006) @ R3(0, 0, -.75)); add("metal", loc(lp)); tr = horn("rest", [(.074, 0, .0165), (.088, 0, .0245), (.103, 0, .0262), (.109, 0, .0285)], [.0045, .0075, .008, .004], br, 12, 4, .22, up=(0, 1, 0)); at(tr, T(.66, CY, TOP + .004) @ R3(0, 0, -.75)); add("metal", loc(tr))
    CANDLE.extend(candle(.66, .17, TOP + .0222, .0238, [(4.5, -.02, .0050), (5.4, .2, .0044), (3.9, .47, .0030), (1.2, .15, .004)])); CANDLE.append(puddle(.655, 8.405, TOP + .0050, .026, 5.5, h=.0024)); CANDLE.append(puddle(.66, CY, TOP + .0236, .0292, 6.5, h=.0014))
candles()

# ---- matches: a box pushed half open, two struck ones beside it ----
def matches():
    g = start("card", .0008, .02); s = g.ramp(g.fine, .35, .7); face = g.mix(s, (.33, .060, .030, 1), (.27, .045, .024, 1)); ab = lambda q, o, w: g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.math("ABSOLUTE", q), o)), w, w * .7)
    bord = g.math("MAXIMUM", g.math("MULTIPLY", ab(g.lx, .0455, .0011), g.ramp(g.math("ABSOLUTE", g.ly), .0285, .0275)), g.math("MULTIPLY", ab(g.ly, .0270, .0011), g.ramp(g.math("ABSOLUTE", g.lx), .0470, .0460))); a = g.math("ARCTAN2", g.ly, g.lx); rd = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", g.lx, g.lx), g.math("MULTIPLY", g.ly, g.ly))); star = g.ramp(rd, g.math("ADD", .0135, g.math("MULTIPLY", g.math("COSINE", g.math("MULTIPLY", a, 8.0)), .0055)), g.math("ADD", .0128, g.math("MULTIPLY", g.math("COSINE", g.math("MULTIPLY", a, 8.0)), .0055)))
    ring = g.math("MULTIPLY", ab(rd, .0215, .0008), 1.0); ink = g.math("MULTIPLY", g.math("MAXIMUM", bord, g.math("MAXIMUM", star, ring)), g.ramp(g.fine, .75, .55)); c = g.mix(ink, face, (.62, .50, .30, 1))
    side = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.ly), .0322, .0326), 1.0); strk = g.mix(g.ramp(g.noise(.0016, 2, (.25, 1, 1), seed=3), .42, .6), (.050, .026, .020, 1), (.15, .095, .07, 1)); c = g.mix(side, c, strk); bare = g.ramp(g.math("ADD", g.math("MULTIPLY", g.near, .55), g.math("MULTIPLY", g.mid, .8)), .62, .72); c = g.mix(bare, c, (.42, .32, .20, 1)); card = done(g, c, .72, g.math("MULTIPLY", g.fine, .0002), .8, .5)
    g = start("board", .0008, .02); board = done(g, g.mix(g.fine, (.46, .36, .23, 1), (.33, .25, .15, 1)), .85, g.math("MULTIPLY", g.fine, .0002), .8, .5); pine = plain("splint", (.62, .44, .24), .7, .3, .15); red = glaze("head", (.34, .035, .022), .6, speck=.6); black = glaze("burnt", (.018, .015, .013), .85)
    M = T(-.405, 8.385, TOP + .0003) @ R3(0, 0, .42); hx, hy, H, t = .051, .0325, .026, .0009; L = []
    for y0, y1, z0, z1 in ((-hy, hy, 0, t), (-hy, hy, H - t, H), (-hy, -hy + t, t, H - t), (hy - t, hy, t, H - t)): L.append(loc(K.real(box("sleeve", -hx, hx, y0, y1, z0, z1, card, .0004, 1))))
    o = .034
    for x0, x1, y0, y1, z0, z1 in ((-hx + .001, hx - .001, -hy + .0014, hy - .0014, t, 2 * t), (-hx + .001, -hx + .001 + t, -hy + .0014, hy - .0014, t, .020), (hx - .001 - t, hx - .001, -hy + .0014, hy - .0014, t, .0205), (-hx + .001, hx - .001, -hy + .0014, -hy + .0014 + t, t, .020), (-hx + .001, hx - .001, hy - .0014 - t, hy - .0014, t, .020)): L.append(loc(at(K.real(box("drawer", x0, x1, y0, y1, z0, z1, board, .0003, 1)), T(o, 0, 0))))
    def match(M_, burnt=False, l=.088):
        s = stick(l, .0024, .0024, 0, pine, .0004, 8 if burnt else 0, .0010 if burnt else 0, 1); h = K.real(bpy_ball(.0021, 8, red if not burnt else black)); h.data.transform(T(l / 2 - .001, 0, 0) @ Matrix.Diagonal((1.7, 1, 1, 1))); R = [s, h]
        if burnt: b = horn("char", [(l / 2 - .026, 0, 0), (l / 2 - .012, .0006, .0004), (l / 2, .0022, .0014)], [.00165, .0014, .0011], black, 7, 3); R.append(b)
        return [at(q, M_) for q in R]
    for k in range(17): y = -.0275 + .0033 * k + rr(-.0004, .0004); L += match(T(o + .0005 + rr(-.0012, .0012), y, t * 2 + .0014 + .0026 * (k % 2) + rr(0, .0012)) @ R3(0, 0, rr(-.02, .02) + (PI if k in (5, 11) else 0)))
    L = [at(q, M) for q in L]; L += match(T(-.30, 8.335, TOP + .0014) @ R3(0, 0, -.5), True); L += match(T(-.632, 8.352, TOP + .0140) @ R3(0, -.02, .35), True, .07); return [loc(q) for q in L]
def bpy_ball(r, seg, m):
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(5, seg * 2 // 3), radius=r); me = D.meshes.new("ball"); b.to_mesh(me); b.free(); me.materials.append(m); o = D.objects.new("ball", me); C.scene.collection.objects.link(o); return o
add("bits", *matches())

# ---- cones brought in from the pines; three stones from the shore ----
def cones():
    g = start("cone", .002, .03); tip = g.n("Attribute", attribute_name="tip").outputs["Fac"]; c = g.mix(g.ramp(g.math("ADD", tip, g.math("MULTIPLY", g.fine, .25)), .25, 1.0), (.085, .042, .020, 1), (.33, .205, .115, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", tip, g.math("MULTIPLY", g.fine, .2)), .98, 1.1), .6), c, (.46, .36, .25, 1)); m = done(g, c, .8, g.math("MULTIPLY", g.fine, .0006), .9, .5, shade=.7); L = []
    def cone(M, l, r, n, s):
        V, F, A = [], [], []; V0 = [(r * .22 * math.cos(a) * w, r * .22 * math.sin(a) * w, z * l) for z, w in ((.06, .6), (.35, 1.2), (.75, .8), (.97, .2)) for a in [k * PI / 4 for k in range(8)]]; V += V0; A += [0] * len(V0); F += [(i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k) for i in range(3) for k in range(8)]
        for k in range(n):
            u = (k + .5) / n; a = k * 2.39996 + s; z = l * (.03 + .93 * u ** .92); R_ = r * (math.sin(PI * min(1, .16 + u * .80)) ** .62) * (1 + .06 * fb(k * .7, s, 0)); w = R_ * (.27 + .12 * (1 - u)); open_ = .55 - .75 * u; ca, sa = math.cos(a), math.sin(a); b = len(V)
            for q, wi, up, th, tt in ((.18, .5, 0.0, .0012, 0), (.62, .92, .08, .0014, .35), (.90, 1.0, .20, .0024, .85), (1.03, .55, .33, .0020, 1.0)):
                for e in (-1, 0, 1): x, y = R_ * q, w * wi * e; zz = z + R_ * up * (open_ + .35) - abs(e) * w * .16; V += [(x * ca - y * sa, x * sa + y * ca, zz + th / 2 * (1.5 if e == 0 else .5)), (x * ca - y * sa, x * sa + y * ca, zz - th / 2)]; A += [tt, tt * .5]
            for i in range(3):
                for j in range(2): p = b + i * 6 + j * 2; F += [(p, p + 2, p + 8, p + 6), (p + 1, p + 7, p + 9, p + 3)]
                p = b + i * 6; F += [(p, p + 6, p + 7, p + 1), (p + 4, p + 5, p + 11, p + 10)]
            p = b + 18; F += [(p, p + 2, p + 3, p + 1), (p + 2, p + 4, p + 5, p + 3)]
        o = K.mesh("cone", V, F, m); q = o.data.attributes.new("tip", "FLOAT", "POINT"); q.data.foreach_set("value", A); K.fix(o); at(o, M); lo = min(v.co.z for v in o.data.vertices); at(o, T(0, 0, TOP + .0002 - lo)); return loc(o)
    L.append(cone(T(.335, 8.385, 0) @ R3(0, 0, .5) @ R3(0, PI / 2 - .20, 0) @ T(0, 0, -.03), .074, .0265, 74, .3)); L.append(cone(T(.415, 8.43, 0) @ R3(.06, .05, 0), .058, .0275, 60, 1.9)); return L
add("bits", *cones())
def pebbles():
    g = start("pebble", .003, .03); L = []; z = TOP
    for k, (rx, ry, rz, c0, c1, a) in enumerate(((.043, .034, .0135, (.21, .205, .20), (.13, .13, .13), .3), (.032, .025, .0115, (.30, .22, .16), (.20, .125, .085), 1.2), (.020, .017, .0085, (.42, .40, .36), (.30, .28, .25), 2.2))):
        g = start(f"pebble{k}", .003, .03); v = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.noise(.05, 3, (1, .4, 1), seed=k + 3), .5)), .02, .006); c = g.mix(g.fine, (*c0, 1), (*c1, 1)); c = g.mix(g.math("MULTIPLY", v, .5 if k != 1 else .15), c, (.55, .53, .48, 1)); m = done(g, c, .6, g.math("MULTIPLY", g.fine, .0003), .8, .5); o = bpy_ball(1, 32, m)
        for q in o.data.vertices: p = q.co.copy(); q.co = Vector((math.copysign(abs(p.x) ** .92, p.x) * rx, math.copysign(abs(p.y) ** .92, p.y) * ry, math.copysign(abs(p.z) ** .85, p.z) * rz)) * (1 + .10 * noise.noise(p * 1.1 + Vector((k * 5, 0, 0))))
        at(o, R3(0, 0, a) @ R3(rr(-.05, .05), rr(-.05, .05), 0)); lo, hi = min(q.co.z for q in o.data.vertices), max(q.co.z for q in o.data.vertices); at(o, T(-.895 + rr(-.002, .002), 8.42 + rr(-.002, .002), z - lo - (.0008 if k else 0))); z += hi - lo - .0008; L.append(loc(o))
    return L
add("bits", *pebbles())

# ---- bellows on a nail under the right corbel ----
def bellows():
    wd = plain("bellow", (.265, .125, .050), .38, .8, .45); lg = start("hide", .003, .04); f = lg.noise(.004, 4, seed=8); c = lg.mix(lg.ramp(lg.mid, .3, .72), (.115, .052, .024, 1), (.062, .028, .014, 1)); c = lg.mix(lg.math("MULTIPLY", lg.near, .75), c, (.25, .135, .068, 1)); hide = done(lg, c, .55, lg.math("ADD", lg.math("MULTIPLY", f, .0004), lg.math("MULTIPLY", lg.mid, .0012)), .9, .6); br = metal("tacks", (.80, .55, .24), (.26, .15, .062), .3, .6, .7, .2)
    X, Z, Y = .805, .83, 8.496; h0 = [(-.012, -.170), (-.045, -.120), (-.083, -.055), (-.094, .010), (-.078, .066), (-.040, .098), (-.020, .118), (-.0165, .150), (-.024, .185), (-.020, .208), (0, .214)]
    half = [(w, z) for w, z in h0]; O = half + [(-w, z) for w, z in half[::-1][1:]]; O = [(p[0], p[1], .012) for p in O[::-1]]; ol = rounded(O, .012, 3); y = lambda z, k: Y - .008 - k * (.052 if z > .1 else .024 + .028 * (z + .17) / .27)
    P = []
    for k in (0, 1): # the two boards, the front one with a turned ring on it
        L = [ol] if k else [ol, [(.0062 * math.cos(t), .190 + .0062 * math.sin(t)) for t in [q * PI / 8 for q in range(16)]]]; b = plate("board", L, .0052, 0, wd, .0022); grain(b, 2)
        for v in b.data.vertices: v.co.y += y(v.co.z, k) - Y
        P.append(b)
    for r0 in (.050, .034): t = lathe("ringed", rounded_line([(r0 - .006, 0), (r0 - .004, -.0035, .002), (r0 + .002, -.0035, .002), (r0 + .004, 0)], 3), wd, 56, "y"); o = grain(t, 2); at(o, T(0, y(0, 1) - Y - .0050, .005) @ R3(.104, 0, 0)); P.append(o)
    sk = [p for p in ol if p[1] < .094]; i0 = max(range(len(ol)), key=lambda i: math.dist(ol[i], ol[i - 1])); n = len(ol); S = []
    seq = [ol[(j) % n] for j in range(n)]; j0 = next(j for j in range(n) if seq[j][1] < .094 and seq[j - 1][1] >= .094); ring = []
    j = j0
    while seq[j % n][1] < .094: ring.append(seq[j % n]); j += 1
    fine = [ring[0]]
    for a, b in zip(ring, ring[1:]):
        m = max(1, int(math.dist(a, b) / .007)); fine += [(a[0] + (b[0] - a[0]) * q / m, a[1] + (b[1] - a[1]) * q / m) for q in range(1, m + 1)]
    for t, d in ((0, .0015), (.04, .0022), (.08, .0008), (.27, -.0085), (.42, -.001), (.5, .0012), (.58, -.001), (.73, -.0085), (.92, .0008), (.96, .0022), (1, .0015)): # leather, folded inward twice
        S.append([(x * (1 + d / .08) + .0012 * fb(x * 9, z * 9, t * 5), Y - Y + (y(z, 0) + (y(z, 1) - y(z, 0)) * t) - Y, z + (d * .6 if z < 0 else -d * .2) + .0014 * fb(z * 40, t * 3, 2)) for x, z in fine])
    o = grid("skin", S, hide, wrap=False); K.mod(o, "SOLIDIFY", thickness=.0016, offset=0); P.append(loc(K.real(o)))
    M = T(X, Y, Z) @ R3(0, -.05, 0); T_ = []
    for k in (0, 1):
        for q in range(0, len(fine), 2): x, z = fine[q]; tk = turned([(0, .0012), (.0030, .0008, .0008), (.0036, 0), (0, 0)], br, 10, "x"); l = math.hypot(x, z) or 1; at(tk, T(x * 1.012 + .0014 * x / l, y(z, k) - Y, z + .0014 * z / l) @ R3(0, -math.atan2(z, x), 0)); T_.append(tk)
    yn = (y(-.17, 0) + y(-.17, 1)) / 2 - Y; T_.append(at(turned([(0, .006), (.0165, .006, .002), (.0175, -.004, .002), (.0145, -.010, .002), (.0125, -.020), (.0105, -.060), (.0075, -.118, .003), (.0092, -.123, .002), (.0092, -.129, .001), (.0062, -.131), (.0055, -.10), (0, -.099)], br, 28), T(0, yn, -.165)))
    # its thong, and the nail in the joint of the stones
    th = horn("thong", [(0, .010 + y(.19, 0) - Y, .190), (-.004, -.004 + y(.19, 0) - Y, .193), (-.0045, -.006, .215), (-.001, -.008, .238), (.004, -.007, .2385), (.0055, -.005, .214), (.003, .001, .190)], [.0021] * 7, hide, 7, 5); P.append(loc(th))
    ir = D.materials["strap"]; nl = [(0, .040, .232), (0, .012, .235), (0, -.012, .240)]; T_.append(horn("nail", nl, [.0030, .0030, .0028], ir, 6, 2)); T_.append(at(turned([(0, -.0028), (.0066, -.0016, .001), (.0070, .0010, .001), (0, .0016)], ir, 7, "y"), T(0, -.0125, .240)))
    for o in P + T_: at(o, M)
    add("wood", *[o for o in P if o.data.materials[0].name == "bellow"]); add("bits", *[loc(o) for o in P if o.data.materials[0].name != "bellow"]); add("metal", *[loc(o) for o in T_])
bellows()

# ---- the axe against the wall by the wood ----
def axe():
    g = start("hickory", .003, .03); c, h, r = timber(g, (.50, .30, .145), .42, .7, .35); hand = g.math("MAXIMUM", g.ramp(g.lz, .22, .06), g.math("MULTIPLY", g.ramp(g.lz, .34, .42), g.ramp(g.lz, .60, .48))); c = g.mix(g.math("MULTIPLY", hand, .60), c, mul(g, c, .45)); r = g.math("SUBTRACT", r, g.math("MULTIPLY", hand, .14)); c = g.mix(g.math("MULTIPLY", g.ramp(g.lz, .55, .63), g.math("MULTIPLY", g.ramp(g.noise(.012, 3, seed=5), .44, .56), .6)), c, (.09, .05, .025, 1)); wd = done(g, c, r, h, .8, .6)
    P = [(-.020, 0, .004), (-.012, 0, .020), (.002, 0, .045), (.010, 0, .10), (.006, 0, .20), (-.004, 0, .32), (-.006, 0, .45), (0, 0, .56), (.002, 0, .64), (.002, 0, .694)]; ha = horn("haft", P, [.0125, .0205, .0195, .0165, .0162, .0170, .0180, .0200, .0205, .0195], wd, 24, 7, .60, up=(1, 0, 0)); loc(ha); grain(ha, 2)
    st = start("axehead", .002, .03); bx_ = g_ = st; e = g_.math("ADD", g_.lx, g_.math("MULTIPLY", g_.math("SUBTRACT", g_.mid, .5), .010)); bit = g_.ramp(e, .108, .114); c = g_.mix(g_.ramp(g_.mid, .32, .7), (.085, .078, .072, 1), (.15, .135, .12, 1)); ru = g_.math("MULTIPLY", g_.ramp(g_.noise(.02, 5, seed=6), .50, .66), .8); c = g_.mix(ru, c, (.20, .080, .032, 1)); f = g_.noise(.0022, 2, (1, .1, .25), seed=9); c = g_.mix(bit, c, mul(g_, (.62, .60, .56, 1), g_.math("ADD", .7, g_.math("MULTIPLY", f, .5)))); c = g_.mix(g_.math("MULTIPLY", g_.near, .5), c, (.36, .33, .30, 1))
    hd = done(g_, c, g_.math("SUBTRACT", g_.math("ADD", .52, g_.math("MULTIPLY", ru, .3)), g_.math("MULTIPLY", bit, .22)), g_.math("ADD", g_.math("MULTIPLY", g_.noise(.008, 4, seed=2), .0009), g_.math("MULTIPLY", ru, .0004)), .9, .5); Q = []
    for s, t, lo, hi in ((-.046, .0125, -.029, .031), (-.043, .0150, -.032, .034), (-.030, .0162, -.034, .035), (-.012, .0178, -.035, .035), (.006, .0178, -.035, .035), (.022, .0150, -.034, .035), (.040, .0110, -.034, .036), (.060, .0078, -.040, .038), (.080, .0056, -.052, .041), (.100, .0038, -.066, .044), (.116, .0022, -.076, .047), (.126, .0005, -.080, .048)):
        bow = lambda z: -.010 * ((z + .015) / .062) ** 2 * step(s, .04, .126); b = min(t * .7, .0035); R_ = []
        for y, z in ((t - b, lo), (t, lo + b), (t * (1.06 if abs(s) < .02 else 1), (lo * 2 + hi) / 3), (t * (1.06 if abs(s) < .02 else 1), (lo + hi * 2) / 3), (t, hi - b), (t - b, hi), (-t + b, hi), (-t, hi - b), (-t * (1.06 if abs(s) < .02 else 1), (lo + hi * 2) / 3), (-t * (1.06 if abs(s) < .02 else 1), (lo * 2 + hi) / 3), (-t, lo + b), (-t + b, lo)): R_.append((s + bow(z), y, z))
        Q.append(R_)
    he = loc(grid("head", Q, hd, caps=True)); at(he, T(.004, 0, .655)); wd2 = plain("wedge", (.36, .20, .09), .6, .3, .3); we = stick(.030, .004, .008, 0, wd2, .001); at(we, T(.002, 0, .694))
    M = T(1.94, 8.800, .0605) @ R3(-.305, 0, 0) @ R3(0, 0, .30); at(ha, M); at(he, M); at(we, M); add("wood", ha, we); add("metal", he)
    print("axe reaches y", max(v.co.y for v in he.data.vertices), "floor", min(v.co.z for v in ha.data.vertices))
axe()

# ---- frames: mitred oak, a worn gilt slip, a mount cut on the bevel, wire, nail, glass ----
def frames():
    g = start("frame", .0022, .03); c, h, r = timber(g, (.150, .068, .030), .36, .6, .45); c = mul(g, c, .92); bare = g.ramp(g.math("ADD", g.math("MULTIPLY", g.near, .62), g.math("MULTIPLY", g.noise(.02, 4, seed=4), .62)), .60, .74); c = g.mix(g.math("MULTIPLY", bare, .75), c, (.36, .195, .09, 1)); up = g.n("SeparateXYZ", {0: g.n("NewGeometry").outputs["Normal"]}).outputs[2]; c = g.mix(g.math("MULTIPLY", g.ramp(up, .5, .95), g.math("ADD", .28, g.math("MULTIPLY", g.mid, .4))), c, (.235, .20, .16, 1)); wd = done(g, c, g.math("ADD", r, g.math("MULTIPLY", bare, .25)), h, .7, .6)
    g = start("gilt", .0012, .02); q = g.ramp(g.math("ADD", g.math("MULTIPLY", g.near, .4), g.math("MULTIPLY", g.noise(.009, 4, seed=6), .8)), .52, .64); c = g.mix(g.mid, (.52, .345, .13, 1), (.40, .25, .085, 1)); c = g.mix(q, c, (.20, .050, .026, 1)); gilt = done(g, c, .42, g.math("MULTIPLY", q, -.0002), .8, .6)
    g = start("mount", .001, .02); st = g.ramp(g.noise(.09, 5, seed=3), .58, .72); c = g.mix(g.fine, (.60, .53, .405, 1), (.54, .465, .345, 1)); c = g.mix(g.math("MULTIPLY", st, .4), c, (.38, .27, .15, 1)); fox = g.ramp(g.noise(.0045, 1, seed=12), .74, .80); c = g.mix(g.math("MULTIPLY", fox, .5), c, (.27, .15, .07, 1)); card = done(g, c, .92, g.math("MULTIPLY", g.fine, .00012), .7, .5)
    wire = metal("wire", (.42, .33, .20), (.13, .085, .05), .4, .5, .4); ir = D.materials["strap"]; OUT_ = [(.0160, -.0175), (.0160, .0118), (.0230, .0150), (.0262, .0172), (.0282, .0215), (.0330, .0243), (.0395, .0250), (.0438, .0232), (.0462, .0185), (.0470, .0100), (.0470, -.0175)]; SLIP = [(.0125, .0100), (.0128, .0126), (.0150, .0138), (.0172, .0122), (.0172, .0100)]
    def frame(w, tall, M, lift=0.0, tilt=0.0, wall=.05):
        M = M @ R3(0, tilt, 0)
        for k in range(4):
            a, b = (w, tall) if k % 2 == 0 else (tall, w); N = max(6, int(a / .07)); s0 = rr(0, 99)
            for prof, m, S in ((OUT_, wd, "wood"), (SLIP, gilt, "bits")):
                n = len(prof); V = []
                for i in range(N + 1): t = i / N * 2 - 1; V.append([(t * (a / 2 + o - .0001), -(d + lift) + .0004 * fb(t * a / 2, s0, o * 40, s=.12), b / 2 + o + .0006 * fb(t * a / 2, s0 + 3, 0, s=.2)) for o, d in prof])
                o = grid("stick", V, m, caps=True); (grain(o, 0) if m is wd else loc(o)); at(o, M @ R3(0, k * PI / 2, 0)); add(S, o)
            V = [[(s * (a / 2 + r), -(d + lift), b / 2 + r) for s in (-1, 1)] for r, d in ((.0165, .0098), (.0012, .0098), (-.0018, .0052))]; o = grid("mount", V, card, wrap=False); at(o, M @ R3(0, k * PI / 2, 0)); add("bits", loc(o))
        # nails across the mitres' backs show at the side; the wire it hangs by
        n = M @ Vector((0, .0, tall / 2 + .047 + .070)); e = [M @ Vector((s * w * .36, .006, tall / 2 + .040)) for s in (-1, 1)]; nn = n + (M.to_3x3() @ Vector((0, .004, 0)))
        add("metal", loc(horn("wire", [tuple(e[0]), tuple(e[0].lerp(nn, .5)), tuple(nn), tuple(e[1].lerp(nn, .5)), tuple(e[1])], .0009, wire, 5, 2, up=(0, 0, 1))))
        d = M.to_3x3() @ Vector((0, 1, 0)); add("metal", loc(horn("nail", [tuple(n + d * wall), tuple(n + d * .01), tuple(n - d * .008)], [.0021, .0021, .0021], ir, 7, 2, up=(0, 0, 1)))); hd = turned([(0, -.0022), (.0045, -.0014, .0008), (.0048, .0004), (0, .0008)], ir, 9, "y"); add("metal", loc(at(hd, T(*(n - d * .009)) @ M.to_3x3().to_4x4())))
        x, z, y = w / 2 + .0162, tall / 2 + .0162, -(.0114 + lift); q = K.mesh("glass", [M @ Vector(p) for p in ((-x, y, -z), (x, y, -z), (x, y, z), (-x, y, z))], [(0, 1, 2, 3)]); GLASS.append(q)
    for x, t in ((-3.3, .006), (-2.65, -.004), (-2.0, .009)): frame(.52, .52, T(x, 8.99, 1.75), 0, t)
    for y, t in ((7.2, -.007), (6.5, .005)): frame(.42, .42, T(3.98, y, 1.72) @ R3(0, 0, -PI / 2), 0, t)
    frame(1.5, .98, T(-4.0, 7.05, 1.72) @ R3(0, 0, PI / 2), .002, 0)
frames()

NAME = dict(wood="mantelwood", bits="mantelbits", metal="metalmantel"); OBJ = {}
if __name__ == "__main__":
    import time; t0 = time.time()
    for o in CANDLE: o.data.attributes.new("cand", "INT", "FACE").data.foreach_set("value", [1] * len(o.data.polygons)); BIN["bits"].append(o)
    for k, L in BIN.items(): OBJ[k] = K.join(NAME[k], L, {"wood": 40, "bits": 50, "metal": 40}[k]); print(k, K.tris(OBJ[k]), "triangles", flush=True)
    walls = [K.real(box("w", -2.1, 2.1, 8.605, 9.2, 0, 3)), K.real(box("w", -4.4, -1.5, 9.02, 9.2, 0, 3)), K.real(box("w", 1.7, 4.4, 9.10, 9.2, 0, 3)), K.real(box("w", 4.02, 4.2, 2, 9, 0, 3)), K.real(box("w", -4.2, -4.04, 2, 9, 0, 3))]
    print("joined", round(time.time() - t0), "s", flush=True)
    unseen(list(OBJ.values()), lambda d: d.z > -.6 and d.y < .45, walls)
    for o in walls: D.objects.remove(o)
    if os.environ.get("LOOK"):
        for i, v in enumerate(os.environ["LOOK"].split(";")): e = [float(q) for q in v.split(",")]; K.look(f"/tmp/s/lm{i}.png", e[:3], e[3:6], e[6] if len(e) > 6 else 35, (900, 640), (-.35, -.6, .65), 8)
        print("look", time.time() - t0); sys.exit()
    for k, o in OBJ.items():
        b_ = WHICH is None or k in WHICH; unwrap(o, .0012, b_)
        if b_: K.sheet(o, NAME[k], SIZE * 5 // 4 if k == "wood" else SIZE // 2 if k == "metal" else SIZE); print(k, round(time.time() - t0), "s", flush=True)
        else: m = D.materials.new(NAME[k]); o.data.materials.clear(); o.data.materials.append(m); [setattr(p, "material_index", 0) for p in o.data.polygons]
        m = o.data.materials[0]; m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.1 * len(m.name) / 2, .1 * list(OBJ).index(k), .5, 1)
        o.data.calc_loop_triangles(); L = o.data.uv_layers["uv"].data; a2 = a3 = 0
        for t in o.data.loop_triangles: p, q, r = [L[i].uv for i in t.loops]; a3 += t.area; a2 += abs((q - p).cross(r - p)) / 2
        print("texels a metre at 1024:", k, round(1024 * math.sqrt(a2 / a3)), "area", round(a3, 2), "filled", round(a2, 2))
        for q in [q.name for q in o.data.uv_layers if q.name != "uv"]: o.data.uv_layers.remove(o.data.uv_layers[q])
        for a in ("loc", "bark", "tip"):
            if o.data.attributes.get(a): o.data.attributes.remove(o.data.attributes[a])
    # the candles by themselves: their flames shine down into them (house.js, FV_CANDLE)
    o = OBJ["bits"]; c = K.copy(o); c.data = o.data.copy(); c.name = c.data.name = "candle"
    for q, want in ((o, 0), (c, 1)): b = bmesh.new(); b.from_mesh(q.data); l = b.faces.layers.int["cand"]; bmesh.ops.delete(b, geom=[f for f in b.faces if (f[l] == 1) != bool(want)], context="FACES"); b.to_mesh(q.data); b.free(); q.data.attributes.remove(q.data.attributes["cand"])
    gl = K.join("glasspanes", GLASS); gl.data.materials.append(D.materials.new("clear")); gl.data.uv_layers.new(name="uv") if not gl.data.uv_layers else 0
    K.packs({NAME[k]: (9999, 512 if k == "metal" else 1408 if k == "wood" else 896, 512 if k == "metal" else 832 if k == "wood" else 512) for k in OBJ if WHICH is None or k in WHICH}, (170, 160), (115, 80))
    K.savetoned("mantel", [*OBJ.values(), c, gl], "pack.mjs", .5, .0005)
