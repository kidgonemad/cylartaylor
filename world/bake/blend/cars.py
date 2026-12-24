# The freight's cars: a three-bay covered hopper, a box car with its posts
# outside and a tank car, x 0..16.9 (front..back), z 0 at the rail's top, without what runs
# on the rails. Each is one quarter (the near side, front half) turned over
# twice, so that its sheet is fine enough to stand in front of; what makes
# the halves differ (rust, dirt, letters) is worked out on the page in the
# car's own metres (cars.js), and here every plate is bent a little.
#   python cars.py hopper|boxcar|tank [size] [look]   bakes one; python cars.py save   writes models/cars.glb
# The sheet: red how open it lies, green how near a worn edge, blue how tight
# a corner, fourth what it is (1 painted, .66 galvanised, .33 bare iron, 0 underframe).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix, noise
L, M = 16.9, 8.45
KIND = dict(body=1.0, zinc=.66, iron=.33, under=0.0)
R = random.Random(7)
P = []  # (what the quarter is made of)

def put(o, kind="body"):
    o.data.materials.clear(); o.data.materials.append(MAT[kind]); P.append(o); return o
def box(a, b, c, d, e, f, kind="body", bevel=.004, seg=1): return put(K.box("b", a, b, c, d, e, f, None, bevel, seg), kind)
def sweep(sec, a, b, kind="body", up=(0, 0, 1)): return put(K.sweep("s", sec, a, b, None, up), kind)
def rod(pts, r=.011, kind="iron", sides=8): return put(K.tube("t", pts, r, None, sides), kind)
def arc(a, m, b, n=5):  # a bend from a over m to b
    a, m, b = map(Vector, (a, m, b)); return [tuple((a * (1 - t) + m * t) * (1 - t) + (m * (1 - t) + b * t) * t) for t in [i / n for i in range(n + 1)]]
def grab(a, b, out, r=.011, kind="iron"):  # a grab iron: two feet with their bolts, bent out by out
    a, b, o = Vector(a), Vector(b), Vector(out); d = (b - a).normalized() * .045
    rod([tuple(a - o * .1)] + arc(a + o * .5, a + o, a + o + d, 3) + arc(b + o - d, b + o, b + o * .5, 3) + [tuple(b - o * .1)], r, kind)
    n = o.normalized()
    for p in (a, b): bolt(p + n * .002, n)
def bolt(at, n, r=.014, h=.012, kind="body"):
    n = Vector(n).normalized(); m = Matrix.Translation(Vector(at)) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()
    k = 6; V = [m @ Vector((r * s * math.cos(i * math.tau / k), r * s * math.sin(i * math.tau / k), z)) for s, z in ((1, 0), (.86, h)) for i in range(k)]
    return put(K.mesh("bolt", V, [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k, 2 * k))]), kind)
def plate(pts, th, kind="body"):  # a flat plate: outline in space, thickness along its normal (inwards)
    pts = [Vector(p) for p in pts]; n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * th; k = len(pts)
    o = K.mesh("p", pts + [p - n for p in pts], [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]); K.fix(o); return put(o, kind)
def bead(a, b, r=.006): return rod([a, b], r, "body", 5)  # a weld
def facing(o, out):  # (an open sheet has one side to be seen from: the one towards out)
    n = Vector(); out = Vector(out)
    for p in o.data.polygons: n += p.normal * p.area
    if n.dot(out) < 0: o.data.flip_normals()
    return o
def grid(name, f, nu, nv, kind="body", out=(0, -1, 0)):  # a sheet given by f(u, v)
    V = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    return put(facing(K.mesh(name, V, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]), out), kind)
def cyl(a, b, r, kind="iron", sides=12): return put(K.tube("c", [a, b], r, None, sides), kind)
# rolled and pressed sections (u out to the side, v up)
def hat(w, d, f, t=.008): # a post: flanges f wide, web w wide standing d off the sheet, its bends eased
    e = .012; return [(-w / 2 - f, 0), (-w / 2 - .012, 0), (-w / 2 + .008, d - e), (-w / 2 + .008 + e, d), (w / 2 - .008 - e, d), (w / 2 - .008, d - e), (w / 2 + .012, 0), (w / 2 + f, 0), (w / 2 + f, t), (w / 2 + .018, t)][:8]
def post(x, z0, z1, y, w=.12, d=.095, f=.055, slant=.05, kind="body"):
    """A pressed post on the near side: closed on top by a slanted cap."""
    s = hat(w, d, f); t = .009; n = len(s); V, F = [], []
    ys = lambda v, k: y - v - t * (1 if v < .001 else 0)
    rows = [(z0, 0), (z0 + .001, 1), (z1 - slant, 1), (z1, 0)]
    for z, full in rows: V += [(x + u, y - (v if full else min(v, .012)) - t, z) for u, v in s]
    for r in range(len(rows) - 1): F += [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for i in range(n - 1)]
    k = len(V); V += [(x - w / 2 - f, y, z0), (x - w / 2 - f, y, z1), (x + w / 2 + f, y, z0), (x + w / 2 + f, y, z1)]
    m = (len(rows) - 1) * n; F += [(0, k, k + 1, m), (n - 1, m + n - 1, k + 3, k + 2)]
    o = K.mesh("post", V, F); K.fix(o); facing(o, (0, -1, 0)); K.mod(o, "BEVEL", width=.004, segments=1, limit_method="ANGLE", angle_limit=.6); return put(o, kind)

def chain(a, b, n):
    """Links from a to b, each turned a quarter on from the last."""
    a, b = Vector(a), Vector(b); d = (b - a) / n; e = d.normalized(); u = e.orthogonal().normalized(); v = e.cross(u); h = d.length * .66
    for i in range(n):
        c, s = a + d * (i + .5), u if i % 2 else v; P = [c + e * (h * math.sin(t) * 1.0) + s * (.013 * math.cos(t)) for t in [math.tau * k / 8 for k in range(8)]]; rod([tuple(p) for p in P + P[:1]], .0052, "iron", 4)
def rack(x0, x1, y0, y1, z, h=.02):
    """A toothed bar, teeth up."""
    n = round((x1 - x0) / .03); P = [(x0, z)] ; w = (x1 - x0) / n
    for i in range(n): P += [(x0 + (i + .15) * w, z + h), (x0 + (i + .5) * w, z + h), (x0 + (i + .7) * w, z + .004), (x0 + (i + .98) * w, z + .004)]
    P += [(x1, z), (x1, z - .016), (x0, z - .016)]; k = len(P); V = [(x, y, q) for y in (y0, y1) for x, q in P]
    o = K.mesh("rack", V, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]); K.fix(o); return put(o, "iron")

def masks(kind):
    """What the sheet keeps of a surface, as light it sends out."""
    g = K.G(kind); pos = g.n("NewGeometry"); bev = g.n("Bevel", {"Radius": .011}, samples=8)
    dot = g.n("VectorMath", {0: pos.outputs["Normal"], 1: bev.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]; edge = g.ramp(g.math("SUBTRACT", 1.0, dot), .002, .14)
    wide = g.n("AmbientOcclusion", {"Distance": .55}, samples=4).outputs["AO"]; near = g.n("AmbientOcclusion", {"Distance": .05}, samples=4).outputs["AO"]
    col = g.n("CombineColor", {0: wide, 1: g.math("MULTIPLY", edge, g.ramp(near, .55, .95)), 2: g.math("SUBTRACT", 1.0, near)}); e = g.n("Emission", {"Color": col.outputs[0]}); out = g.n("OutputMaterial", {"Surface": e.outputs[0]})
    b = g.n("BsdfPrincipled", {"Normal": bev.outputs[0]}); g.keep = (e, b, out); MODE.append(g); return g.m
MODE = []

# ---- the hopper --------------------------------------------------------------
W, SILL, TOP = 1.49, 1.17, 4.17 # the side sheet's outside, the sill's foot, the top chord's foot
def ladder(x0, x1, z0, z1, y, step=.38, r=.0125):
    for x in (x0, x1): sweep([(-.004, -.026), (.004, -.026), (.004, .026), (-.004, .026)], (x, y, z0), (x, y, z1), up=(0, 1, 0))
    z = z0 + .12
    while z < z1 - .05:
        rod([(x0 - .012, y, z), (x1 + .012, y, z)], r)
        z += step
    for z in (z0 + .06, (z0 + z1) / 2, z1 - .1): # what holds it off the body
        for x in (x0, x1): box(x - .005, x + .005, y, -W + .02, z - .025, z + .025, bevel=0); bolt((x + (.005 if x > (x0 + x1) / 2 else -.005), y + .035, z), (1 if x > (x0 + x1) / 2 else -1, 0, 0), .013)
def endframe(chord):
    """What both cars' ends have low down: the stirrup under the ladder."""
    for y in (-1.545,):
        rod([(.12, y, 1.2)] + arc((.12, y, .86), (.12, y, .72), (.2, y, .72), 4) + arc((.48, y, .72), (.56, y, .72), (.56, y, .86), 4) + [(.56, y, 1.2)], .014)
        for x in (.12, .56): box(x - .03, x + .03, y - .012, y + .02, 1.18, 1.3, "iron", .003); bolt((x, y - .012, 1.25), (0, -1, 0))
def hopper():
    X0, SL0, SL1, Z0 = .30, (.95, 3.5), (3.42, 1.16), 1.17 # end of the roof, the slope sheet's head and foot
    slope = lambda x: SL0[1] + (x - SL0[0]) * (SL1[1] - SL0[1]) / (SL1[0] - SL0[0])
    N, B0 = 12, .98; BAY = (L - 2 * B0) / N # posts at B0 + k BAY
    # the side sheets: each bay dished between its posts, none like the last
    for k in range(7):
        a, b = B0 + k * BAY, min(B0 + (k + 1) * BAY, M + .001); d, tilt = R.uniform(-.007, .019), R.uniform(-1, 1)
        if a > M: break
        full = B0 + (k + 1) * BAY
        def f(u, v, a=a, b=b, d=d, tilt=tilt, full=full):
            x = a + (b - a) * u; lo = max(Z0 + .1, slope(x) - .02); z = lo + (TOP + .03 - lo) * v; s = (x - a) / (full - a)
            return (x, -W + d * math.sin(math.pi * min(1, s)) ** 1.0 * math.sin(math.pi * v) * (1 + .35 * tilt * math.sin(5 * v)) , z)
        grid("sheet", f, 8, 10)
    plate([(X0 + .06, -W, 3.52), (B0, -W, 3.48), (B0, -W, TOP + .03), (X0 + .06, -W, TOP + .03)], .008) # (over the platform, back to the end)
    for z in (2.62,): bead((1.92, -W - .001, z), (M, -W - .001, z), .0045) # the sheets' weld along the car
    for k in range(7):
        x = B0 + k * BAY
        if x > M + .2: break
        lo = max(SILL + .235, slope(x) + .02); post(x, lo, TOP + .02, -W)
        if lo > SILL + .5: # where the sheet stops short a leg goes on down to the sill, with a gusset at its foot
            sweep([(-.05, -.004), (.05, -.004), (.05, .004), (.004, .004), (.004, .07), (-.004, .07), (-.004, .004), (-.05, .004)], (x, -W - .01, SILL + .22), (x, -W - .01, lo + .1), up=(0, 1, 0))
            plate([(x + .006, -W, SILL + .24), (x + .22, -W, SILL + .24), (x + .006, -W, SILL + .5)], .008)
        for z in (lo + .06, TOP - .06): bolt((x - .098, -W - .009, z), (0, -1, 0), .011, .009); bolt((x + .098, -W - .009, z), (0, -1, 0), .011, .009)
    # side sill: a channel, its lips outward; the chord a bent plate over the sheet
    put(sill(.02, M + .1))
    put(chord(X0 - .02, M + .1))
    # the slope sheet at the end, its stiffeners underneath, the end sheet over it
    grid("slope", lambda u, v: (SL0[0] + (SL1[0] - SL0[0]) * v, -W + .004 + (W) * u, slope(SL0[0] + (SL1[0] - SL0[0]) * v) + .008 * math.sin(math.pi * v * 3) * math.sin(math.pi * u * 2)), 6, 10, out=(-1, 0, -1))
    for y in (-1.02, -.48): # (bent channels up the back of it)
        a, b = Vector((SL0[0] + .02, y, SL0[1] - .02)), Vector((SL1[0] - .45, y, slope(SL1[0] - .45))); sweep([(-.045, 0), (.045, 0), (.03, -.075), (-.03, -.075)][::-1], a, b)
    grid("end", lambda u, v: (SL0[0] - .0 - .06 * v, -W + .004 + W * u, SL0[1] + (TOP + .1 - SL0[1]) * v), 4, 4, out=(-1, 0, 0))
    box(X0 + .0, X0 + .09, -W - .03, .1, TOP - .05, TOP + .14, bevel=.008, seg=2) # the end's top chord
    plate([(X0 + .05, -.1, TOP + .09), (X0 + .05, -W, TOP + .09), (SL0[0], -W, TOP + .09), (SL0[0], -.1, TOP + .09)], .006) # the hood over the cage
    # end cage: corner post, a post by the coupler, braces down to the deck, a rail across
    sweep([(0, 0), (.1, 0), (.1, .01), (.01, .01), (.01, .1), (0, .1)], (X0 + .01, -W + .01, SILL + .2), (X0 + .01, -W + .01, TOP), up=(0, 1, 0))
    sweep(K_I(.1, .1, .009), (X0 + .06, -.56, SILL + .2), (X0 + .06, -.56, TOP), up=(1, 0, 0))
    sweep([(0, 0), (.075, 0), (.075, .008), (.008, .008), (.008, .075), (0, .075)], (X0 + .1, -W + .05, SILL + .25), (2.1, -W + .05, slope(2.1) - .02), up=(0, 1, 0))
    sweep([(0, 0), (.075, 0), (.075, .008), (.008, .008), (.008, .075), (0, .075)], (X0 + .12, -.56, SILL + .22), (1.75, -.56, slope(1.75) - .03), up=(0, 1, 0))
    plate([(X0 + .06, -W - .009, TOP - .03), (X0 + .06, -W - .009, TOP - 1.05), (X0 + .16, -W - .009, TOP - 1.05), (X0 + .5, -W - .009, TOP - .68), (X0 + .5, -W - .009, TOP - .03)], .009)
    plate([(X0 + .03, -W - .04, TOP + .1), (X0 + .03, .1, TOP + .1), (X0 + .03, .1, 4.395), (X0 + .03, -.5, 4.395), (X0 + .03, -W - .04, 4.285)], .008)
    sweep(K_I(.11, .11, .01), (2.35, -.62, 1.12), (2.35, -.62, slope(2.35) - .02), up=(1, 0, 0)); sweep(K_I(.11, .11, .01), (2.35, -1.2, 1.18), (2.35, -1.2, slope(2.35) - .02), up=(1, 0, 0))
    # deck: end sill, bolster, floor plate with holes of a grating, centre sill
    box(.0, .2, -W - .06, .1, SILL, SILL + .23, bevel=.012, seg=2)
    box(1.62, 2.18, -W + .03, .1, .93, 1.2, "under", .01); box(1.7, 2.1, -.62, .1, .75, .95, "under", .012) # (the bolster, tapering out to the side)
    plate([(.2, -W + .02, SILL + .21), (.2, -.1, SILL + .21), (.75, -.1, SILL + .21), (.75, -W + .02, SILL + .21)][::-1], .008, "under")
    grating(.21, .72, -1.36, -.3, SILL + .245, .06)
    put(csill(.02, M + .1), "under")
    chutes(M)
    # roof: sheets falling to the side with standing laps, the trough of hatches, running boards on brackets
    roofz = lambda y: 4.40 - .11 * max(0, (abs(y) - .5)) / 1.02
    nr = 8
    for k in range(nr):
        a = X0 + k * (M - X0) / nr; b = X0 + (k + 1) * (M - X0) / nr + (.02 if k == nr - 1 else 0); q = R.uniform(.002, .007)
        grid("roof", lambda u, v: (a + (b - a) * u, -(W + .05) + (W + .05) * v, roofz(-(W + .05) + (W + .05) * v) + q * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 1.5))), 5, 8, out=(0, 0, 1))
        put(lap(a, roofz))
    put(eave(X0, M + .1))
    # the trough: a long low coaming, its lid in lengths, each with straps, latches and hinges
    y = .33
    box(1.05, M + .1, -y, .1, 4.36, 4.475, bevel=.004)
    n = 4; ll = (M - 1.05) / n
    for k in range(n):
        a = 1.05 + k * ll + .012; b = a + ll - .024; sag = R.uniform(.0, .006)
        grid("lid", lambda u, v: (a + (b - a) * u, -(y + .035) + (y + .035) * min(1, max(0, (v * 6 - 1) / 5)), 4.455 if v == 0 else 4.515 + .028 * math.sin(math.pi / 2 * min(1, (v * 6 - 1) / 5)) - sag * math.sin(math.pi * u)), 6, 6, out=(0, -.2, 1))
        for u in (0, 1): plate([(a if u == 0 else b, -(y + .035), 4.455), (a if u == 0 else b, 0, 4.455), (a if u == 0 else b, 0, 4.542), (a if u == 0 else b, -(y + .035), 4.515)][:: 1 if u else -1], .004)
        for t in (.2, .8):
            x = a + (b - a) * t; box(x - .03, x + .03, -(y + .045), .02, 4.538, 4.552, bevel=.003); box(x - .03, x + .03, -(y + .055), -(y + .04), 4.42, 4.55, bevel=.003)
            rod([(x, -(y + .06), 4.40), (x, -(y + .075), 4.47), (x, -(y + .055), 4.57), (x + .0, -(y - .09), 4.585)], .012); box(x - .025, x + .025, -(y + .09), -(y + .0), 4.385, 4.43, "iron", .004)
    grating(-.0, M + .1, -.98, -.5, 4.53, .085, long=True)
    x = .55
    while x < M + .1:
        box(x - .02, x + .02, -1.0, -.46, 4.50, 4.512, "zinc", .002); box(x - .02, x - .012, -1.0, -.94, roofz(.97) - .01, 4.51, "zinc", 0); box(x - .02, x - .012, -.55, -.46, roofz(.5) - .01, 4.51, "zinc", 0); x += 1.13
    # ladders and grabs
    ladder(.1, .54, 1.36, 4.28, -W - .085)
    for z in (1.75, 2.13, 2.51, 2.89, 3.27, 3.65, 4.03): grab((X0 - .0, -1.42, z), (X0, -1.0, z), (-.075, 0, 0))
    grab((.42, -1.36, 4.37), (.42, -1.02, 4.38), (0, 0, .11))
    endframe(0)
    put(jackpad(1.9))
def K_I(w, h, t): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + t), (t / 2, -h / 2 + t), (t / 2, h / 2 - t), (w / 2, h / 2 - t), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, h / 2 - t), (-t / 2, h / 2 - t), (-t / 2, -h / 2 + t), (-w / 2, -h / 2 + t)]
def along(name, prof, a, b, bevel=.004): # a section in (y, z) drawn along the car
    n = len(prof); o = K.mesh(name, [(x, *p) for x in (a, b) for p in prof], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))]); K.fix(o)
    if bevel: K.mod(o, "BEVEL", width=bevel, segments=2, limit_method="ANGLE", angle_limit=.6)
    return o
def sill(a, b, y=-W, z=SILL, h=.24, w=.1): t = .014; return along("sill", [(y + .012, z), (y - w, z), (y - w, z + t), (y - .002, z + t), (y - .002, z + h - t), (y - w, z + h - t), (y - w, z + h), (y + .012, z + h)], a, b)
def chord(a, b, y=-W, z=TOP): return along("chord", [(y - .001, z - .02), (y - .055, z - .02), (y - .085, z + .01), (y - .085, z + .135), (y - .055, z + .165), (y - .001, z + .165)], a, b, .006)
def eave(a, b, y=-W, z=4.292): return along("eave", [(y - .05, z - .03), (y - .062, z - .03), (y - .062, z + .012), (y - .0, z + .022), (y - .0, z + .012), (y - .05, z + .002)], a, b, .002)
def lap(x, f): # a standing lap across the roof
    V = []; ys = [-W - .05, -1.25, -.95, -.65, -.5, -.34]
    for y in ys:
        for dx, dz in ((-.032, 0), (-.022, .026), (.022, .026), (.032, 0)): V.append((x + dx, y, f(y) + dz))
    return facing(K.mesh("lap", V, [(j * 4 + i, j * 4 + 4 + i, j * 4 + 5 + i, j * 4 + 1 + i) for j in range(len(ys) - 1) for i in range(3)] + [(0, 1, 2, 3)]), (0, 0, 1))
def csill(a, b): # the centre sill's near half: a hat with its lips out
    return along("csill", [(.02, 1.13), (-.17, 1.13), (-.17, .765), (-.26, .765), (-.26, .75), (-.155, .75), (-.155, 1.115), (.02, 1.115)], a, b, .005)
def jackpad(x): return K.box("jack", x - .17, x + .17, -W - .07, -W + .1, 1.06, 1.18, None, .008, 2)
def grating(x0, x1, y0, y1, z, gap, long=False):
    """An open walk: bearing bars on edge, rods across."""
    n = max(2, round((y1 - y0) / gap))
    for i in range(n + 1): y = y0 + (y1 - y0) * i / n; e = i in (0, n); box(x0, x1, y - (.004 if e else .0025), y + (.004 if e else .0025), z - (.034 if e else .022), z, "zinc", 0)
    s = .125; k = int((x1 - x0) / s)
    for i in range(k + 1): x = x0 + .01 + i * s; box(x - .005, x + .005, y0, y1, z - .014, z - .003, "zinc", 0)
def chutes(mid):
    """Three bays of two chutes: here one and a half on the near side."""
    c, w = (3.42 + 3.36 * .5, 3.36), 3.36
    for x in (M - w, M):
        zt, zb, hx, ox = 1.2, .47, w / 2, .40; yo, yi, o0, o1 = -W + .012, -.2, -1.16, -.34
        a = [(x - hx, yo, zt), (x + hx, yo, zt), (x + hx, yi, zt), (x - hx, yi, zt)]; b = [(x - ox, o0, zb), (x + ox, o0, zb), (x + ox, o1, zb), (x - ox, o1, zb)]
        for i in range(4):
            j = (i + 1) % 4; A, B, C, D = map(Vector, (a[i], a[j], b[j], b[i])); n = (B - A).cross(D - A).normalized(); n = n if n.dot((A + B) / 2 - Vector((x, -.7, 1))) > 0 else -n; q = R.uniform(-.006, .008)
            grid("chute", lambda u, v: tuple((A + (B - A) * u) * (1 - v) + (D + (C - D) * u) * v - n * q * math.sin(math.pi * u) * math.sin(math.pi * v)), 6, 5, out=n)
            bead(tuple(A), tuple(D), .007)
            if i in (0, 1, 3): # a rib down the middle and, on the broad one, two more
                for t in ((.5,) if i != 0 else (.24, .5, .76)):
                    p, r = (A + (B - A) * t), (D + (C - D) * t); e = (B - A).normalized() * .03; o = n * .055
                    put(facing(K.mesh("rib", [p - e, p - e * .6 + o * .3, p + e * .6 + o * .3, p + e, r - e, r - e * .7 + o, r + e * .7 + o, r + e], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)]), n))
        # the flange, the gate's frame with its rails and slide, the pinion shaft and the capstan one turns with a bar
        box(x - ox - .06, x + ox + .06, o0 - .06, o1 + .06, zb - .018, zb, "under", .003)
        for i in range(5):
            u = x - ox - .02 + i * (2 * ox + .04) / 4; bolt((u, o0 - .035, zb), (0, 0, 1), .014, .014, "iron")
        box(x - ox - .05, x + ox + .05, o0 - .05, o0 + .0, zb - .13, zb - .018, "under", .006); box(x - ox - .05, x + ox + .05, o1, o1 + .05, zb - .13, zb - .018, "under", .006)
        box(x - ox - .05, x - ox, o0, o1, zb - .13, zb - .018, "under", .006); box(x + ox, x + ox + .05, o0, o1, zb - .06, zb - .018, "under", .004)
        box(x - ox, x + ox + .3, o0 + .012, o1 - .012, zb - .085, zb - .07, "iron", .002)
        for q in (o0 + .02, o1 - .05): box(x + ox + .05, x + ox + .52, q, q + .03, zb - .12, zb - .055, "under", .004); rack(x - ox + .3, x + ox + .46, q + .038, q + .072, zb - .066)
        box(x + ox + .5, x + ox + .53, o0 + .01, o1 - .01, zb - .12, zb - .05, "under", .004)
        sx, sz = x + ox + .13, zb - .035; cyl((sx, o0 - .2, sz), (sx, 0, sz), .019)
        for yy in (o0 + .03, o1 - .03): put(K.lathe("pin", [(0, -.02), (.05, -.02), (.05, .02), (0, .02)], None, 12, "y", (sx, yy, sz)), "iron")
        put(K.lathe("cap", [(0, -.09), (.03, -.09), (.052, -.08), (.052, .02), (.066, .03), (.066, .05), (.02, .055)], None, 14, "y", (sx, o0 - .2, sz)), "iron")
        for a_ in range(4): t = a_ * math.pi / 2 + .5; box(sx + .058 * math.cos(t) - .012, sx + .058 * math.cos(t) + .012, o0 - .27, o0 - .2, sz + .058 * math.sin(t) - .012, sz + .058 * math.sin(t) + .012, "iron", .003)
        box(sx - .035, sx + .035, o0 - .1, o0 - .08, sz - .05, zb + .0, "under", .004)

# ---- the box car ----------------------------------------------------------------
def boxcar():
    F, T = 1.22, 4.16; N, B0 = 11, .30 # floor and top; the door is 3.05 m wide in the middle
    D0 = M - 1.62
    xs = [B0 + i * (D0 - .12 - B0) / 6 for i in range(7)]
    for a, b in zip(xs, xs[1:]):
        d = R.uniform(-.006, .016); t = R.uniform(-1, 1)
        grid("sheet", lambda u, v: (a + (b - a) * u, -W + .05 + d * math.sin(math.pi * u) * math.sin(math.pi * v) * (1 + .4 * t * math.sin(6 * v)), F + .1 + (T - F - .08) * v), 8, 10)
    box(D0 - .13, D0 + .03, -W + .02, -W + .07, F, T, bevel=.006)
    for i, x in enumerate(xs):
        if 0 < i < 6 or i == 6: post(x if i < 6 else D0 - .07, F + .2, T - .02, -W + .05, .13, .085, .05)
        for z in (F + .27, F + .8, F + 1.4, F + 2.0, T - .1):
            if 0 < i < 6:
                for s in (-1, 1): bolt((x + s * .092, -W + .041, z), (0, -1, 0), .011, .009)
    bead((B0, -W + .049, 2.7), (D0 - .1, -W + .049, 2.7), .0045)
    # corner post, side sill deep in the middle, top chord
    put(K.box("corner", .13, B0 + .05, -W - .01, -W + .12, F, T + .05, None, .03, 3))
    put(along("sill", [(-W + .06, F - .05), (-W - .05, F - .05), (-W - .05, F - .036), (-W + .03, F - .036), (-W + .03, F + .2), (-W - .05, F + .2), (-W - .05, F + .215), (-W + .06, F + .215)], .1, M + .1))
    plate([(3.9, -W + .012, F - .04), (4.7, -W + .012, F - .3), (M + .1, -W + .012, F - .3), (M + .1, -W + .012, F - .04)], .012); box(4.7, M + .1, -W - .02, -W + .02, F - .315, F - .295, bevel=.004)
    x = 4.95
    while x < M: plate([(x, -W + .01, F - .05), (x, -W - .045, F - .05), (x, -W - .015, F - .29), (x, -W + .01, F - .29)], .01); x += 1.05
    put(along("chord", [(-W + .055, T - .03), (-W - .01, T - .03), (-W - .035, T), (-W - .035, T + .13), (-W - .01, T + .155), (-W + .055, T + .155)], .13, M + .1, .006))
    # the door (its near half here): pressed panels, frame, the rail it hangs in, the one it slides on
    z0, z1, yd = F + .16, T - .04, -W - .035
    levels = [z0 + .06 + i * (z1 - z0 - .12) / 5 for i in range(6)]
    for a, b in zip(levels, levels[1:]):
        def f(u, v, a=a, b=b):
            x = D0 + .1 + (M + .001 - D0 - .1) * u; e = min(1, (1 - abs(v * 2 - 1)) * 4.5); e = e * e * (3 - 2 * e); s = min(1, max(0, (x - D0 - .16) * 9)); s = s * s * (3 - 2 * s)
            c = min(1, max(0, (M - .06 - x) * 9)); c = c * c * (3 - 2 * c); return (x, yd + .034 - .042 * e * s * c, a + (b - a) * v)
        grid("door", f, 26, 14)
    for z in levels[1:-1]: box(D0 + .06, M + .1, yd - .004, yd + .036, z - .035, z + .035, bevel=.006)
    box(D0 + .02, D0 + .13, yd - .022, yd + .05, z0, z1, bevel=.008, seg=2); box(M - .05, M + .05, yd - .015, yd + .05, z0, z1, bevel=.008, seg=2)
    box(D0 + .02, M + .1, yd - .022, yd + .05, z0, z0 + .09, bevel=.008); box(D0 + .02, M + .1, yd - .022, yd + .05, z1 - .1, z1, bevel=.008)
    for x in (D0 + .42, M - .32): # locking rods, their guides, the cams at both ends and the handle
        cyl((x, yd - .06, z0 - .02), (x, yd - .06, z1 + .02), .019)
        for z in levels[1:-1] + [z0 + .045, z1 - .05]: box(x - .045, x + .045, yd - .09, yd - .012, z - .025, z + .025, "body", .006); bolt((x - .033, yd - .09, z), (0, -1, 0), .01, .008, "iron"); bolt((x + .033, yd - .09, z), (0, -1, 0), .01, .008, "iron")
        rod([(x, yd - .07, F + 1.03), (x + .05, yd - .09, F + 1.03), (x + .36, yd - .085, F + 1.0), (x + .42, yd - .085, F + 1.0)], .013); box(x + .3, x + .37, yd - .1, yd, F + .93, F + .98, "iron", .004); box(x - .03, x + .03, yd - .1, yd - .03, F + .99, F + 1.07, "iron", .006)
    x, z = M - .74, F + 1.38 # the crank that draws the rods, its box, and the seal on the latch
    box(x - .11, x + .11, yd - .055, yd + .0, z - .13, z + .13, "body", .012, 2); put(K.lathe("hub", [(0, .055), (.052, .055), (.052, .085), (.03, .1), (.03, .125), (0, .13)][::-1], None, 14, "y", (x, yd, z)) if False else K.tube("hub", [(x, yd - .05, z), (x, yd - .115, z)], .036, None, 12), "iron")
    rod([(x, yd - .105, z), (x + .09, yd - .11, z - .16), (x + .15, yd - .11, z - .27), (x + .15, yd - .2, z - .275)], .014, "iron"); cyl((x + .15, yd - .125, z - .273), (x + .15, yd - .225, z - .275), .02)
    for a, b in ((-.085, -.1), (.085, -.1), (-.085, .1), (.085, .1)): bolt((x + a, yd - .055, z + b), (0, -1, 0), .012, .01, "iron")
    rod([(x - .11, yd - .03, z), (D0 + .42, yd - .055, z)], .013); rod([(x + .11, yd - .03, z), (M - .32, yd - .055, z)], .013)
    x, z = D0 + .77, F + .96; rod([(x, yd - .1, z), (x + .012, yd - .125, z - .03), (x, yd - .118, z - .075), (x - .012, yd - .105, z - .03), (x, yd - .1, z)], .0028, "zinc", 4); box(x - .022, x + .022, yd - .124, yd - .117, z - .135, z - .07, "zinc", .001)
    for x in (D0 + .3, ): # rollers under the door
        put(K.lathe("roll", [(0, -.02), (.05, -.02), (.06, -.012), (.06, .012), (.05, .02), (0, .02)], None, 16, "y", (x, yd - .02, z0 - .01)), "iron"); box(x - .09, x + .09, yd - .05, yd - .035, z0 - .02, z0 + .12, "iron", .004)
    put(along("track", [(yd - .075, F + .075), (yd + .05, F + .075), (yd + .05, F + .087), (yd - .012, F + .087), (yd - .012, F + .12), (yd - .024, F + .12), (yd - .024, F + .087), (yd - .075, F + .087)], 3.7, M + .1, .002))
    put(along("track2", [(yd - .06, z1 - .03), (yd - .05, z1 - .03), (yd - .05, z1 + .065), (yd + .05, z1 + .065), (yd + .05, z1 + .077), (yd - .06, z1 + .077)], 3.7, M + .1, .002))
    x = 3.85
    while x < M: box(x - .02, x + .02, yd - .05, -W + .05, F + .02, F + .076, bevel=.003); x += .78
    # the corrugated end: three broad ribs dished in and out
    ze0, ze1 = F, T + .1
    def end(u, v):
        y = -W + .04 + (W - .04) * u; q = min(1, u * 5.5); q = q * q * (3 - 2 * q); n = 9; s = (v * n) % 1; amp = .052 if v * n < 8.99 else 0
        return (.2 - amp * q * (math.sin(math.pi * s) ** .8 if s > 0 else 0) * (1 if int(v * n) % 1 == 0 else .4), y, ze0 + (ze1 - ze0) * v)
    grid("end", end, 10, 72, out=(-1, 0, 0))
    plate([(.14, -W, T + .12), (.14, .1, T + .12), (.14, .1, 4.44), (.14, -W, 4.295)], .008, 'zinc')
    box(.02, .22, -W, .1, F - .06, F + .1, bevel=.012, seg=2); box(.1, .24, -W, .1, T + .0, T + .14, bevel=.01, seg=2)
    for z in [ze0 + .25 + i * .33 for i in range(8)]: bolt((.2, -W + .08, z), (-1, 0, 0), .013)
    # roof: panels with cross ribs, a low ridge
    rz = lambda y: 4.44 - .14 * abs(y) / 1.5
    n = 7
    for k in range(n):
        a, b = .15 + k * (M - .15) / n, .15 + (k + 1) * (M - .15) / n + (.02 if k == n - 1 else 0)
        def f(u, v, a=a, b=b):
            y = -W - .02 + (W + .02) * v; bx = lambda t: max(0, min(1, (1 - abs((u - t) * 9)) * 2.2)); w = min(1, v * 9) * (1 - max(0, (v - .92) * 12)); e = sum(bx(t) for t in (.27, .5, .73)); e = e * e * (3 - 2 * e) if e < 1 else 1
            return (a + (b - a) * u, y, rz(y) + .022 * e * max(0, w))
        grid("roof", f, 24, 6, "zinc", (0, 0, 1)); put(lap2(a, rz), "zinc")
    put(eave(.13, M + .1, -W + .03, 4.30), "zinc")
    ladder(.1, .54, 1.33, 4.24, -W - .085)
    for z in (1.6, 1.98, 2.36, 2.74, 3.12, 3.5, 3.88): grab((.185, -1.40, z), (.185, -.98, z), (-.085, 0, 0))
    # underneath: sills, cross bearers, stringers, the floor
    put(csill(.02, M + .1), "under"); box(1.62, 2.18, -W + .03, .1, .93, 1.18, "under", .01); box(1.7, 2.1, -.62, .1, .75, .95, "under", .012)
    plate([(.2, -W + .07, F + .01), (M + .1, -W + .07, F + .01), (M + .1, 0, F + .01), (.2, 0, F + .01)][::-1], .02, "under")
    for x in (3.6, 5.2, 6.8, 8.2): plate([(x, -W + .03, F), (x, -W + .03, F - .1), (x, -.17, .8), (x, -.17, F)], .012, "under")
    for y in (-.95, -.5): sweep(K_I(.07, .1, .008), (2.2, y, F - .06), (M + .1, y, F - .06), "under")
    grating(.03, .2, -1.0, .1, F + .125, .05)
    endframe(0); put(jackpad(1.9))
def lap2(x, f):
    V = []; ys = [-W - .02, -.8, .05]
    for y in ys:
        for dx, dz in ((-.03, 0), (-.024, .045), (.024, .045), (.03, 0)): V.append((x + dx, y, f(y) + dz))
    return facing(K.mesh("lap", V, [(j * 4 + i, j * 4 + 4 + i, j * 4 + 5 + i, j * 4 + 1 + i) for j in range(len(ys) - 1) for i in range(3)] + [(0, 1, 2, 3)]), (0, 0, 1))

# ---- the tank car ------------------------------------------------------------
TC, TR, TX = 2.61, 1.42, 1.58 # its middle's height, its half width, where the round end begins
def tank():
    skin = lambda x, q, off=0.0: (x, -(TR + off) * math.sin(q), TC + (TR + off) * math.cos(q)); q0 = lambda y: math.asin(min(1, y / TR))
    P = [(TX - .62 * math.cos(a), TR * math.sin(a)) for a in [i * math.pi / 2 / 9 for i in range(10)]]; x = TX
    while x < M: x += (M + .01 - TX) / 12; P.append((x, TR))
    N = len(P) - 1; W_ = (1.58, 5.02, M + .0)
    def f(u, v):
        x, r = P[round(u * N)]; q = math.pi * v; e = (r > TR - .001) * .007 * noise.noise(Vector((x * 1.1, 4 * math.sin(q), 4 * math.cos(q)))); return (x, -(r + e) * math.sin(q), TC + (r + e) * math.cos(q))
    grid("shell", f, N, 30)
    for x in W_[:2]: rod([skin(x, math.pi * i / 24) for i in range(25)], .009, "body", 6) # the welds round it, and along it
    for a, b, q in ((TX, 5.02, 2.0), (5.02, M + .1, 1.72)): bead(skin(a, q), skin(b, q), .007)
    # where it rests: a pad under its belly, the cradle's plates, the bolster, the stub of a sill
    grid("pad", lambda u, v: skin(1.52 + .96 * u, 2.02 + (math.pi - 2.02) * v, .013), 3, 14); rod([skin(1.52, 2.02 + (math.pi - 2.02) * i / 12, .008) for i in range(13)], .007, "body", 5); rod([skin(2.48, 2.02 + (math.pi - 2.02) * i / 12, .008) for i in range(13)], .007, "body", 5)
    for x in (1.66, 2.0, 2.34): plate([(x, -1.30, 1.12), (x, .1, 1.12), (x, .1, TC - TR - .008)] + [skin(x, math.pi - i * .096, .008) for i in range(1, 11)] + [(x, -1.34, 1.75)], .016)
    box(1.6, 2.4, -1.36, .1, 1.0, 1.13, bevel=.01); box(1.7, 2.1, -.62, .1, .75, 1.0, "under", .012); put(csill(.02, 3.7), "under"); plate([(3.3, -.18, 1.13), (4.1, -.18, 1.13), (4.1, -.18, 1.2), (3.3, -.18, 1.2)], .02, "under"); box(3.7, 4.15, -.2, .1, 1.115, 1.215, "under", .01)
    # the platform at the end, on a channel each side, its rail
    box(.0, .2, -1.55, .1, SILL, SILL + .22, bevel=.012, seg=2); put(sill(.02, 2.42, y=-1.46, z=1.0 + .13, h=.2, w=.08)); grating(.2, .94, -1.42, -.1, 1.385, .06); box(.92, .96, -1.46, .1, 1.3, 1.385, bevel=.004)
    for y in (-.5, -1.0): box(.2, .92, y - .02, y + .02, 1.29, 1.36, "under", .002)
    for x in (.09, .62): rod([(x, -1.50, 1.33), (x, -1.50, 2.42)] if x > .5 else [(x, -1.50, 1.33)] + arc((x, -1.5, 2.34), (x, -1.5, 2.46), (x, -1.38, 2.46), 4) + [(x, -.42, 2.46)] + arc((x, -.36, 2.46), (x, -.24, 2.46), (x, -.24, 2.34), 4) + [(x, -.24, 1.33)], .0175); 
    for x, y in ((.09, -1.5), (.62, -1.5), (.09, -.24)): box(x - .04, x + .04, y - .035, y + .035, 1.33, 1.345, "iron", .003); bolt((x + .028, y - .02, 1.345), (0, 0, 1), .01, .01, "iron"); bolt((x - .028, y + .02, 1.345), (0, 0, 1), .01, .01, "iron")
    rod([(.09, -1.42, 1.92), (.09, -.24, 1.92)], .014)
    for z in (1.58, 1.93): rod([(.09, -1.5, z), (.62, -1.5, z)], .013)
    # the long rail along its side, on feet welded to the shell
    y = -TR - .16; rod([(.62, -1.50, 2.30)] + arc((.7, -1.51, 2.41), (.75, -1.56, 2.42), (.95, y, 2.42), 4) + [(M + .1, y, 2.42)], .0165)
    for x in (2.1, 4.3, 6.6): q = q0(1.405); box(x - .045, x + .045, -TR - .008, -TR + .03, 2.33, 2.51, bevel=.003); rod([(x, -TR, 2.42), (x, y, 2.42)], .013); put(K.tube("cuff", [(x - .025, y, 2.42), (x + .025, y, 2.42)], .025, None, 10), "iron")
    # up the middle: a ladder to the platform round the manway, its rail
    for x in (M - .23,): sweep([(-.005, -.028), (.005, -.028), (.005, .028), (-.005, .028)], (x, y - .01, .98), (x, y - .01, 2.95), up=(0, 1, 0)); sweep([(-.005, -.028), (.005, -.028), (.005, .028), (-.005, .028)], (x, y - .01, 2.95), (x, -.98, 4.16), up=(0, 1, 0))
    for z in [1.06 + i * .305 for i in range(7)]: rod([(M - .245, y - .01, z), (M + .1, y - .01, z)], .0125)
    for t in (.22, .5, .78): a = Vector((0, y - .01, 2.95)).lerp(Vector((0, -.98, 4.16)), t); rod([(M - .245, a.y, a.z), (M + .1, a.y, a.z)], .0125)
    for z in (1.6, 2.8): box(M - .235, M - .225, y - .01, -TR * math.sin(math.acos((z - TC) / TR)) + .01, z - .03, z + .03, bevel=0)
    zt = TC + TR + .15; grating(M - 1.25, M + .1, -1.0, -.42, zt, .075, long=True)
    for x in (M - 1.22, M - .45): plate([(x, -1.0, zt - .034), (x, -.4, zt - .034)] + [skin(x, q0(v)) for v in (.4, .6, .8, 1.0)], .01, "body")
    for x in (M - 1.24, M - .32): rod([(x, -1.0, zt - .02), (x, -1.0, zt + .62)] if x > M - 1 else [(x, -1.0, zt - .02)] + arc((x, -1.0, zt + .5), (x, -1.0, zt + .62), (x + .12, -1.0, zt + .62), 4) + [(M - .32, -1.0, zt + .62)], .0165)
    rod([(M - 1.24, -1.0, zt + .3), (M - .32, -1.0, zt + .3)], .013); rod([(M - 1.24, -1.0, zt + .3), (M - 1.24, .1, zt + .3)], .013); rod([(M - 1.24, -1.0, zt + .58), (M - 1.24, .1, zt + .58)], .0165)
    top = TC + TR; lz = lambda p, n, x, y, z, k="body": put(K.lathe("l", p, None, n, "z", (x, y, z)), k)
    lz([(0, -.12), (.33, -.12), (.33, .16), (.40, .16), (.40, .19), (.40, .20), (.40, .235), (.35, .25), (0, .275)], 28, M, 0, top); lz([(0, .27), (.05, .27), (.05, .33), (0, .34)], 10, M, 0, top, "iron")
    for i in range(6): a = math.pi + (i + .5) * math.pi / 12; bolt((M + .368 * math.cos(a), .368 * math.sin(a), top + .235), (0, 0, 1), .021, .03, "iron")
    lz([(0, -.1), (.17, -.1), (.17, .22), (.185, .22), (.185, .25), (.1, .29), (0, .295)], 20, M - .8, -.04, top); lz([(0, -.1), (.05, -.1), (.05, .12), (.085, .12), (.085, .15), (.045, .16), (.045, .26), (.06, .27), (0, .3)], 14, M - 1.42, -.02, top, "iron")
    # under its lowest point the outlet, its cap on a chain
    lz([(0, -.02), (.20, -.02), (.20, -.06), (.13, -.08), (.13, -.22), (.165, -.225), (.165, -.27), (.10, -.28), (.10, -.36), (.075, -.38), (0, -.38)], 22, M, 0, TC - TR + .02, "under"); chain((M - .1, -.05, .86), (M - .22, -.08, 1.17), 5)
    endframe(0); put(jackpad(1.9))

# ---- what only one end, or one side, has (whole pieces, in the car's frame) -----------------
def gear(kind):
    """The brake: wheel, housing, chain and rods at the back end; cylinder, reservoir and valve under it; pipe along the sill."""
    x = L - (.265 if kind == "hopper" else .13); y, z = -.98 + .3, dict(hopper=2.75, tank=2.18).get(kind, 3.2); f = x + .06
    y = .62 if kind == "hopper" else .5
    box(x - .02, x + .07, y - .15, y + .15, z - .2, z + .2, "iron", .02, 2); box(x - .03, x + .01, y - .2, y + .2, z - .24, z + .24, "body", .006)
    put(K.lathe("hub", [(0, .0), (.055, 0), (.05, .1), (.03, .12), (0, .12)], None, 14, "x", (f, y, z)), "iron")
    rim = [(f + .115, y + .28 * math.cos(a * math.tau / 32), z + .28 * math.sin(a * math.tau / 32)) for a in range(33)]; rod(rim, .014, "iron", 8)
    for k in range(6):
        a = k * math.tau / 6 + .2; c, s = math.cos(a), math.sin(a); rod([(f + .09, y + .03 * c, z + .03 * s), (f + .075, y + .15 * c, z + .15 * s), (f + .115, y + .275 * c, z + .275 * s)], .011, "iron", 6)
    t = min(2.05, z - .25); rod([(x + .03, y - .05, z - .18), (x + .03, y - .05, t)], .012); chain((x + .03, y - .05, t + .02), (x + .03, y - .05, 1.5), 9); rod([(x + .03, y - .05, 1.5), (x + .02, y - .05, 1.42), (x - .25, y - .05, 1.12), (x - 1.0, y - .1, 1.0)], .012)
    box(x + .0, x + .06, y - .1, y + .0, 1.42, 1.52, "iron", .008)
    if kind == "hopper": # (what it is bolted to, over the open end)
        box(x - .06, x - .01, y - .3, y + .3, z - .3, z - .24, "body", .004); box(x - .055, x - .012, -.6, .6, z + .1, z + .16, "body", .004)
        a = (15.05, -.55, 1.62); put(K.lathe("tank", [(0, -.42), (.1, -.42), (.17, -.38), (.19, -.3), (.19, .3), (.17, .38), (.1, .42), (0, .42)], None, 24, "y", (15.5, .15, 1.72)), "under")
        for q in (-.2, .5): box(15.46, 15.54, q - .02, q + .02, 1.38, 1.55, "under", .004); rod([(15.29, q, 1.6)] + [(15.5 + .2 * math.cos(t), q, 1.72 + .2 * math.sin(t)) for t in [math.pi - i * math.pi / 8 for i in range(9)]] + [(15.71, q, 1.6)], .009, "iron", 6)
        put(K.lathe("cyl", [(0, -.2), (.13, -.2), (.13, -.17), (.11, -.16), (.11, .15), (.06, .17), (.035, .18), (.03, .34), (0, .34)], None, 20, "y", (15.95, -.75, 1.6)), "under"); box(15.8, 16.1, -.85, -.6, 1.38, 1.5, "under", .006)
        box(15.0, 15.3, -.75, -.45, 1.4, 1.45, "under", .004); box(14.95, 15.25, .75, 1.0, 1.36, 1.68, "under", .03, 2); box(15.05, 15.18, .98, 1.05, 1.42, 1.6, "under", .015)
        rod([(15.1, .85, 1.5), (15.2, .5, 1.45), (15.45, .3, 1.5), (15.5, .25, 1.56)], .014)
    elif kind == "tank": # (on a post by the rail; the rest hangs from the stub of the sill and the belly)
        sweep(K_I(.1, .1, .009), (x - .06, y, 1.38), (x - .06, y, z + .24), up=(1, 0, 0)); box(x - .11, x - .0, y - .09, y + .09, 1.36, 1.385, "iron", .004)
        put(K.lathe("tank", [(0, -.42), (.1, -.42), (.17, -.38), (.19, -.3), (.19, .3), (.17, .38), (.1, .42), (0, .42)], None, 24, "x", (11.0, .42, .98)), "under"); put(K.lathe("cyl", [(0, -.2), (.13, -.2), (.13, -.17), (.11, -.16), (.11, .15), (.06, .17), (.035, .18), (.03, .5), (0, .5)], None, 20, "x", (12.0, -.42, .98)), "under")
        for q, w in ((10.78, .42), (11.22, .42), (11.9, -.42), (12.1, -.42)): box(q - .02, q + .02, w - .14, w + .14, 1.08, 1.32, "under", .004)
        box(9.7, 10.0, .2, .55, .88, 1.16, "under", .03, 2); box(9.78, 9.92, .25, .5, 1.12, 1.3, "under", .004); rod([(12.5, -.42, .98), (13.6, -.36, .97), (14.6, -.1, .92)], .014); rod([(12.5, -.6, .98), (12.5, .1, .98)], .02)
        for q in (5.0, 7.0, 9.0, 11.6): box(q - .015, q + .015, -.36, -.3, .97, 1.24, "under", .002)
    else:
        put(K.lathe("tank", [(0, -.45), (.1, -.45), (.18, -.4), (.2, -.32), (.2, .32), (.18, .4), (.1, .45), (0, .45)], None, 24, "x", (9.6, .75, .92)), "under")
        for q in (9.3, 9.9): box(q - .02, q + .02, .5, 1.0, .98, 1.2, "under", .004); rod([(q, .54, 1.1)] + [(q, .75 - .212 * math.cos(t), .92 - .212 * math.sin(t)) for t in [i * math.pi / 8 for i in range(9)]] + [(q, .96, 1.1)], .009, "iron", 6)
        put(K.lathe("cyl", [(0, -.2), (.13, -.2), (.13, -.17), (.11, -.16), (.11, .15), (.06, .17), (.035, .18), (.03, .5), (0, .5)], None, 20, "x", (7.2, -.75, .95)), "under"); box(7.05, 7.35, -.85, -.65, 1.0, 1.2, "under", .006)
        box(8.1, 8.4, .5, .85, .85, 1.18, "under", .03, 2); rod([(7.7, -.75, .95), (9.9, -.7, .92), (12.6, -.3, .95)], .014); rod([(7.7, -.98, .95), (7.7, -.2, .95)], .022)
    rod([(.05, -.32, .86), (.3, -.34, .95), (2.4, -.34, 1.0), (4, -.33, 1.0), (13, -.33, 1.0), (14.6, -.34, 1.0), (16.6, -.34, .95), (16.85, -.32, .86)], .021, "under", 8) # the train line
    for s, a in ((-1, .05), (1, L - .05)): # uncoupling levers
        w = -s; e = -.03 if a < 1 else L + .03
        rod([(e, w * 1.42, .98), (e, w * 1.42, 1.13), (e, w * 1.36, 1.16), (e, w * .4, 1.14), (e - .04 * -s, w * .1, 1.08)], .013); 
        for q in (1.3, .45): box(min(e, a) - .0, max(e, a), w * q - .02, w * q + .02, 1.13 - .02, 1.18 + .04, "iron", .004)
    # placards and a route card board on one side of each
    for s, a in () if kind == "tank" else ((-1, 2.9 if kind == "boxcar" else 1.35), (1, L - (2.9 if kind == "boxcar" else 1.35))):
        yy = s * (1.49 + .005); 
        if kind == "hopper": box(a - .16, a + .16, min(yy, yy + s * .02), max(yy, yy + s * .02), 1.62, 1.94, "body", .004); box(a - .02, a + .02, min(yy, yy - s * .08), max(yy, yy - s * .08), 1.36, 1.7, "body", 0)

# ---- together ------------------------------------------------------------------------------
def cut(o, faces=True):
    b = bmesh.new(); b.from_mesh(o.data)
    for co, no in (((M, 0, 0), (1, 0, 0)), ((0, 0, 0), (0, 1, 0))): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, clear_outer=True, dist=1e-5)
    b.to_mesh(o.data); b.free()
def flipped(o, sx, sy, name):
    m = o.data.copy(); c = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", c); c = c.reshape(-1, 3)
    if sx < 0: c[:, 0] = L - c[:, 0]
    if sy < 0: c[:, 1] = -c[:, 1]
    m.vertices.foreach_set("co", c.ravel()); m.update()
    if sx * sy < 0: m.flip_normals()
    n = bpy.data.objects.new(name, m); K.C.scene.collection.objects.link(n); return n
def dent(o, amp=.009):
    """No plate is flat: the whole car a little out of true, more on its sides."""
    for v in o.data.vertices:
        c = v.co; a = noise.noise(Vector((c.x * .55, c.y * .8 + 3, c.z * .6))); b = noise.noise(Vector((c.x * 1.7 + 9, c.y * 1.1, c.z * 1.5)))
        c.y += (amp * a + amp * .7 * b) * (1 if c.z > 1.3 else .3); c.z += amp * .5 * noise.noise(Vector((c.x * .4, 7, c.y)))
def bake(objs, name, size):
    import time; t = time.time(); s = K.C.scene; s.render.engine = "CYCLES"; s.render.bake.margin = 8
    o = objs[0]; pic = {}
    bpy.ops.object.select_all(action="DESELECT")
    for q in objs[:1]: q.select_set(True)
    K.C.view_layer.objects.active = o
    for tag, kind, n in (("c", "EMIT", 24), ("n", "NORMAL", 20)):
        im = bpy.data.images.new(name + tag, size, size, alpha=False, float_buffer=False); im.colorspace_settings.name = "Non-Color"; s.cycles.samples = n
        for g in MODE:
            e, b, out = g.keep; g.t.links.new((e if tag == "c" else b).outputs[0], out.inputs[0]); q = g.t.nodes.get("sheet") or g.t.nodes.new("ShaderNodeTexImage"); q.name = "sheet"; q.image = im; g.t.nodes.active = q
        k = dict(normal_space="TANGENT") if tag == "n" else {}
        bpy.ops.object.bake(type=kind, **k); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); pic[tag] = a.reshape(size, size, 4)[::-1]; print(name, tag, round(time.time() - t), "s", flush=True)
    # which piece is what: painted in from the faces
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("L", (size, size), 255); d = ImageDraw.Draw(im); uv = o.data.uv_layers[0].data; names = [m.name.split(".")[0] for m in o.data.materials]
    for p in o.data.polygons:
        k = KIND[names[p.material_index]]
        if k < 1: q = [(uv[i].uv.x * size, (1 - uv[i].uv.y) * size) for i in p.loop_indices]; d.polygon(q, fill=int(k * 255), outline=int(k * 255), width=5)
    u8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    rgb = u8(pic["c"][..., :3]).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(.8)); rgb.putalpha(im); rgb.save(f"{K.OUT}/{name}.png", compress_level=1); u8(pic["n"][..., :3]).filter(ImageFilter.MedianFilter(3)).save(f"{K.OUT}/{name}-n.png", compress_level=1)

if __name__ == "__main__":
    what = sys.argv[1]
    if what == "save":
        K.start(); L_ = []
        for n in ("hopper", "boxcar", "tank"):
            f = f"{K.OUT}/{n}.blend"
            if os.path.exists(f):
                with bpy.data.libraries.load(f) as (a, b): b.objects = [n]
                K.C.scene.collection.objects.link(b.objects[0]); L_.append(b.objects[0]); b.objects[0].data.name = n
        # (the whole for a computer, a lighter one for the phone, a rough one for what is far off, their facings mended)
        import subprocess; K.save("cars", L_, 1); run = lambda *q: print(subprocess.run(["node", *q], capture_output=True, text=True), flush=True)
        for f, *q in (("cars1", "hopper=.52,boxcar=.42,tank=.85,.5", ".004"), ("carsfar", "hopper=.085,boxcar=.062,tank=.14,.1", ".05", "far")): run(K.HERE + "/lighter.mjs", f"{K.OUT}/cars.glb", f"{K.OUT}/{f}.glb", *q); run(K.HERE + "/mend.mjs", f"{K.OUT}/{f}.glb", f"{K.WORLD}/models/{f}.glb")
        sys.exit()
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; K.start(8); MAT = {k: masks(k) for k in KIND}
    dict(hopper=hopper, boxcar=boxcar, tank=tank)[what](); q = K.join("quarter", P); cut(q)
    P.clear(); gear(what); g = K.join("gear", P)
    others = [flipped(q, a, b, "f") for a, b in ((-1, 1), (1, -1), (-1, -1))]; print("triangles", K.tris(q) * 4 + K.tris(g), "of them gear", K.tris(g), flush=True)
    if "look" in sys.argv:
        m = bpy.data.materials.new("grey"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.36, .33, .29, 1); b.inputs["Roughness"].default_value = .6
        for o in [q, g] + others:
            for i in range(len(o.data.materials)): o.data.materials[i] = m
        from PIL import Image
        V = [((-3.2, -6.4, 2.3), (3.6, 0, 2.2), 30), ((2.6, -4.6, 1.5), (4.6, -1.3, 1.5), 28), ((20.5, -3.2, 2.6), (16.2, 0, 2.3), 38), ((6, -5.5, 7.5), (5, 0, 4), 32)]
        S = Image.new("RGB", (1440, 960))
        for i, (e, a, l) in enumerate(V): K.look(f"{K.OUT}/{what}{i}.png", e, a, l); S.paste(Image.open(f"{K.OUT}/{what}{i}.png").convert("RGB"), (i % 2 * 720, i // 2 * 480))
        S.save(f"{K.OUT}/{what}-look.png"); sys.exit()
    o = bpy.context.scene.objects
    # one unwrap for the quarter and the gear together
    bpy.ops.object.select_all(action="DESELECT"); nq = len(q.data.polygons); one = K.join("one", [q, g], 180); K.unwrap(one, 60, .0008)
    for x in others: bpy.data.objects.remove(x)
    # the quarter and the gear apart again, by which faces came first
    def part(first):
        c = one.copy(); c.data = one.data.copy(); K.C.scene.collection.objects.link(c); b = bmesh.new(); b.from_mesh(c.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[f for f in b.faces if (f.index < nq) != first], context="FACES"); b.to_mesh(c.data); b.free(); return c
    q, g = part(True), part(False); others = [flipped(q, a, b, "f") for a, b in ((-1, 1), (1, -1), (-1, -1))]
    one.hide_render = False; q.hide_render = g.hide_render = True; bake([one], what, size)
    bpy.data.objects.remove(one); whole = K.join(what, [q, g] + others, 35); dent(whole); m = bpy.data.materials.new(what); whole.data.materials.clear(); whole.data.materials.append(m)
    for p in whole.data.polygons: p.material_index = 0
    whole.name = what; bpy.data.libraries.write(f"{K.OUT}/{what}.blend", {whole}); K.pack(what, (size, size // 2)); print(what, K.tris(whole), "triangles", flush=True)
