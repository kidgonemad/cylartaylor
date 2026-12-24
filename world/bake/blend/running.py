# What the train runs on: the three-piece truck of a covered hopper, its
# wheelset, a knuckle coupler with cut lever and air hose, and the engine's
# three-axle truck. models/running.glb, one sheet for all ("running").
# Metres, rail top z = 0, y across. Whatever is the same turned half round is
# made, unwrapped and baked once and then set down twice, for a sharper sheet.
#   python running.py [sheet size] [samples]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh
from kit import box, tube, lathe, sweep, D, C
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
PI = math.pi

# ---- castings: an outline with rounded corners, thin web, thick rims ----
def rounded(P, r, n=3):
    """P = [(x, z)] or [(x, z, own radius)] -> the outline with its corners rounded."""
    out = []; N = len(P)
    for i in range(N):
        a, p, b = P[i - 1], P[i], P[(i + 1) % N]; q = p[2] if len(p) > 2 else r
        da, db = (math.hypot(a[0] - p[0], a[1] - p[1]), math.hypot(b[0] - p[0], b[1] - p[1])); q = min(q, da * .45, db * .45)
        t = abs(math.atan2((p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0]), (p[0] - a[0]) * (b[0] - p[0]) + (p[1] - a[1]) * (b[1] - p[1])))
        if t < .3: out.append((p[0], p[1])); continue # (hardly a corner)
        s = (p[0] + (a[0] - p[0]) / da * q, p[1] + (a[1] - p[1]) / da * q); e = (p[0] + (b[0] - p[0]) / db * q, p[1] + (b[1] - p[1]) / db * q)
        for k in range(n + 1): t = k / n; out.append(tuple((1 - t) ** 2 * s[j] + 2 * t * (1 - t) * p[j] + t * t * e[j] for j in (0, 1)))
    return out
def inset(P, w):
    A = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))); s = 1 if A > 0 else -1; out = []
    for i in range(len(P)):
        a, b = P[i - 1], P[(i + 1) % len(P)]; dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz) or 1; out.append((P[i][0] - dz / l * w * s, P[i][1] + dx / l * w * s))
    return out
def plate(name, loops, half, y, m, bev=.006, axis="y"):
    """Loops (the first the outside, the rest holes) as a slab of that half thickness about y (or, axis z, lying at that height)."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = half - bev; c.bevel_depth = bev; c.bevel_resolution = 0; c.offset = -bev
    for L in loops:
        s = c.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, L): p.co = (*q, 0, 1)
    o = D.objects.new(name, c); C.scene.collection.objects.link(o)
    if axis == "y": o.rotation_euler = (PI / 2, 0, 0); o.location = (0, y, 0)
    else: o.location = (0, 0, y)
    C.view_layer.update(); o = K.real(o); o.data.materials.clear(); o.data.materials.append(m); return o
def web(L, half, y, m):
    """The thin plate inside the rims: its edges lie inside them, so it has none."""
    o = plate("web", [inset(L[0], .012)] + [inset(q, -.012) for q in L[1:]], half, y, m, 0); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if abs(f.normal.z) < .5], context="FACES"); b.to_mesh(o.data); b.free(); return o
def rim(L, w): return [L, inset(L, w)]
def coil(at, r, z0, z1, turns, wire, m, step=9, sides=4, left=False):
    n = int(turns * step); s = -1 if left else 1; P = []
    for i in range(n + 1): t = i / n; a = s * 2 * PI * turns * t; P.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a), z0 + wire + (z1 - z0 - 2 * wire) * min(1, max(0, (t * turns - .5) / (turns - 1)))))
    return tube("coil", P, wire, m, sides)
def bolt(x, y, z, r, h, m, axis="y"): return lathe("bolt", [(0, 0), (r, 0), (r, h * .8), (r * .75, h), (0, h)], m, 6, axis, (x, y, z))
def rod(pts, r, m, s=6): return tube("rod", pts, r, m, s)
def rbox(*a, m=None, b=.008, seg=1): return box("b", *a, m, b, seg)
def half(name, L, at):
    """One half (y > 0) joined, its cut faces at y = 0 left out, moved clear of the others for the bake."""
    o = K.join(name, L); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if all(abs(v.co.y) < 1e-4 for v in f.verts)], context="FACES"); b.to_mesh(o.data); b.free()
    o.data.transform(K.Matrix.Translation((at, 0, 0))); return o

# ---- what it is made of ----
W = lambda n, c, **k: K.worn(n, c, **{**dict(size=.7, wear=.55, dirt=.5, runs=.6, edge=.004, rough=.72, relief=.5), **k})
def ring(g, c, bare):
    # a wheel's plate: oil and dust flung out from the hub in rays, a darker ring inside the rim, chalk that turns with it
    p = g.n("VectorMath", {0: g.pos, 1: (AT["wheels"], 0, 0)}, operation="SUBTRACT").outputs[0]; q = g.n("SeparateXYZ", {0: p}); r = g.math("POWER", g.math("ADD", g.math("POWER", q.outputs[0], 2), g.math("POWER", q.outputs[2], 2)), .5)
    a = g.math("ARCTAN2", q.outputs[2], q.outputs[0]); ray = g.n("TexNoise", {"Vector": g.n("CombineXYZ", {0: g.math("MULTIPLY", g.math("COSINE", a), 5), 1: g.math("MULTIPLY", g.math("SINE", a), 5), 2: g.math("MULTIPLY", r, 1.5)}), "Scale": 1.0, "Detail": 5}).outputs[0]
    c = g.mix(g.math("MULTIPLY", g.ramp(ray, .42, .7), g.ramp(r, .42, .15)), c, (.045, .034, .026, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(r, .27, .35), .5), c, (.075, .055, .04, 1))
    chalk = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", a, .7)), .055, .035), g.math("MULTIPLY", g.ramp(r, .2, .21), g.ramp(r, .33, .32))), g.ramp(g.fine_, .35, .6)); return g.mix(g.math("MULTIPLY", chalk, .55), c, (.55, .53, .48, 1))
_n = K.G.noise
def noise(s, size, *a, **k):
    o = _n(s, size, *a, **k)
    if size == .018: s.fine_ = o
    return o
K.G.noise = noise
AT = dict(frame=0, wheels=6, coupler=12, couplerfree=12, locoframe=20, locowheels=30)
cast = W("cast", (.165, .105, .072), foot=.75, seed=1); dark = W("dark", (.085, .07, .058), foot=.7, seed=2, wear=.35, rough=.6); spring = W("spring", (.21, .115, .068), seed=3, edge=.002); shoe = W("shoe", (.12, .105, .092), seed=4, wear=.3, rough=.85)
wheel = W("wheel", (.2, .108, .062), seed=5, wear=.6, colour=ring, rough=.78); cap = W("cap", (.13, .1, .078), seed=6, wear=.45, rough=.55); rubber = W("rubber", (.05, .048, .046), seed=7, wear=0, runs=0, rough=.75, dirt=.75)
black = W("black", (.105, .1, .094), foot=1.0, seed=8, wear=.42, runs=.7, rough=.6); fresh = W("fresh", (.3, .27, .22), seed=9, wear=.35, rough=.55)
def ground():
    # ground bright by the rail: fine scratches run round, a few dull bands
    g = K.G("ground"); g.pos = g.n("NewGeometry").outputs["Position"]; n = g.noise(.05, 4, (.6, 9, .6)); m = g.noise(.22, 4); k = g.math("ADD", .8, g.math("MULTIPLY", n, .35)); c = g.mix(g.ramp(m, .56, .75), g.n("CombineColor", {0: g.math("MULTIPLY", k, .5), 1: g.math("MULTIPLY", k, .485), 2: g.math("MULTIPLY", k, .46)}).outputs[0], (.24, .17, .12, 1))
    b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": g.math("ADD", .2, g.math("MULTIPLY", m, .2)), "Metallic": 0.0}); g.n("OutputMaterial", {"Surface": b}); return g.m
bright = ground()

# ---- the hopper's truck, one side of it ----
def side_frame():
    r = [(0, .80), (.27, .80), (.55, .725), (.74, .675), (1.02, .668), (1.075, .63), (1.08, .36, .02), (1.005, .345, .015), (1.0, .545, .02), (.755, .545, .03), (.75, .30, .02), (.69, .27, .03), (.42, .155), (.28, .135), (0, .135)]
    L = [(x, z, *q) for x, z, *q in r[1:-1]]; out = rounded([(-p[0], *p[1:]) for p in L[::-1]] + L, .045, 2); y = 1.003
    mid = rounded([(-.232, .222), (.232, .222), (.232, .70), (-.232, .70)], .03, 2); tri = rounded([(.325, .245), (.665, .375), (.672, .60), (.60, .648), (.325, .722)], .05, 2); tl = [(-x, z) for x, z in tri[::-1]]
    P = [web([out, mid, tri, tl], .022, y, cast), plate("rim", rim(out, .024), .078, y, cast, .008), plate("col", [inset(mid, -.032), mid], .088, y, cast, .008)]
    for t in (tri, tl): P.append(plate("tri", [inset(t, -.02), t], .062, y, cast, .008))
    P.append(rbox(-.225, .225, y - .11, y + .11, .195, .226, m=cast)) # spring seat
    for s in (-1, 1):
        P += [rbox(s * .875 - .118, s * .875 + .118, y - .085, y + .085, .518, .548, m=dark), rbox(s * .875 - .09, s * .875 + .09, y + .07, y + .092, .497, .56, m=cast)] # adapter
        P.append(lathe("cup", [(.06, y - .1), (.098, y - .1), (.104, y - .085), (.104, y + .075), (.097, y + .09), (.06, y + .09)], dark, 20, "y", (s * .875, 0, .419)))
        q = rbox(-.03, .03, y - .075, y + .075, -.075, .075, m=dark); q.location = (s * .222, 0, .535); q.rotation_euler = (0, s * .22, 0); C.view_layer.update(); P.append(q) # friction wedge
        P += [bolt(s * .285, y + .086, z, .014, .014, dark) for z in (.36, .52)] + [rbox(s * .47 - .06, s * .47 + .06, y + .018, y + .03, .69 - .02, .69 + .022, m=cast, b=.004)]
    return P, y
def frame():
    P, y = side_frame()
    for i, x in enumerate((-.142, 0, .142)): P.append(coil((x, y + .035), .054, .226, .462, 5.2, .0135, spring, 9, 4, i == 1))
    for x in (-.075, .075): P.append(coil((x, y - .055), .05, .226, .462, 4.6, .0135, spring, 7, 4))
    # bolster: deep in the middle, its end a box in the window with two core holes
    b = K.mesh("bol", [(x, q, z) for q, z0, z1, w in ((0, .33, .655, .2), (.35, .34, .655, .2), (.78, .455, .66, .19), (1.115, .465, .66, .185)) for x, z in ((-w, z0), (w, z0), (w, z1), (-w, z1))], [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(3) for i in range(4)] + [(12, 13, 14, 15)], cast); K.fix(b); K.mod(b, "BEVEL", width=.014, segments=1, limit_method="ANGLE"); P.append(b)
    for x in (-.085, .085): P.append(plate("eye", [rounded([(x - .06, .5), (x + .06, .5), (x + .06, .625), (x - .06, .625)], .025, 2), rounded([(x - .042, .517), (x + .042, .517), (x + .042, .608), (x - .042, .608)], .02, 2)], .012, 1.118, cast, .004)); P.append(rbox(x - .043, x + .043, 1.1, 1.1165, .516, .609, m=dark, b=0))
    P.append(rbox(-.12, .12, .57, .70, .655, .695, m=dark)) # side bearing
    P.append(lathe("bowl", [(.17, .64), (.185, .675), (.2, .675), (.205, .64)], dark, 16, "z")) if False else None
    # brakes: beam between the wheels (truss), heads and shoes on the treads, hangers, push rod
    for s in (-1, 1):
        x = s * .37; w = s * .875
        P.append(sweep("beam", [(-.03, -.04), (.03, -.04), (.03, -.028), (-.016, -.028), (-.016, .028), (.03, .028), (.03, .04), (-.03, .04)], (x, 0, .33), (x, .70, .33), dark, caps=False)); P.append(rod([(x, .7, .33), (x - s * .15, .05, .36), (x - s * .15, 0, .36)], .013, dark, 5))
        sh = [(w - s * (.421 + d) * math.cos(a), .419 + (.421 + d) * math.sin(a)) for d, A in ((0, (-.42, -.2, 0, .2, .32)), (.045, (.32, .2, 0, -.2, -.42))) for a in A]; P.append(plate("shoe", [sh], .042, .768, shoe, .005))
        P += [rbox(min(x, x + s * .055), max(x, x + s * .055), .70, .835, .27, .40, m=dark), rod([(x + s * .02, .85, .33), (x - s * .01, .9, .33)], .02, dark), rod([(x, .795, .40), (x - s * .02, .795, .58), (x - s * .1, .795, .62)], .011, dark, 5)]
    P.append(rod([(-.37, .12, .245), (.37, .12, .245)], .016, dark)); P.append(rbox(.355, .385, .10, .14, .22, .60, m=dark, b=.004))
    return half("frame", [p for p in P if p], AT["frame"])
def wheelset(name, R, yj, sides=32, ax=.09):
    k = R - .419; h = [(ax, .655), (.128, .658), (.142, .725), (.24 + k * .5, .732), (.338 + k, .716), (.352 + k, .678)]
    t = [(.436 + k, .678), (.4445 + k, .689), (.4425 + k, .703), (.424 + k, .716), (.419 + k, .73), (.4155 + k, .812), (.406 + k, .823)]; o = [(.406 + k, .823), (.362 + k, .823), (.348 + k, .812), (.334 + k, .768), (.24 + k * .5, .782), (.152, .772), (.135, .836), (ax, .84)]
    P = [lathe("in", [h[-1], t[0]], wheel, sides), lathe("in", h, wheel, sides), lathe("tread", t, bright, sides), lathe("out", o, wheel, sides), lathe("axle", [(ax * .92, 0), (ax * .92, .4), (ax, .5), (ax, .66)], wheel, 16)] # (each its own material, edges meet)
    if yj: # the bearing's end cap turns with the axle: lock plate, three bolts, a grease plug
        P += [lathe("neck", [(ax * .8, .84), (ax * .8, yj + .1)], cap, 8), lathe("cap", [(.062, yj + .085), (.082, yj + .086), (.082, yj + .105), (.074, yj + .115), (.05, yj + .118), (.046, yj + .112), (0, yj + .112)], cap, 24)]
        tri = rounded([(.062 * math.cos(a), .062 * math.sin(a)) for a in (PI / 2, PI * 7 / 6, PI * 11 / 6)], .02, 2); P.append(plate("lock", [tri], .003, yj + .119, fresh, .001))
        for a in (PI / 2, PI * 7 / 6, PI * 11 / 6): P.append(bolt(.047 * math.cos(a), yj + .12, .047 * math.sin(a), .0155, .017, fresh))
    for q in P: # (lathe closes its ends: open them again, they lie inside)
        b = bmesh.new(); b.from_mesh(q.data); bmesh.ops.delete(b, geom=[f for f in b.faces if len(f.verts) >= 12 and not (q.name.startswith('cap') and f.calc_center_median().y > yj + .1)], context="FACES"); b.to_mesh(q.data); b.free()
        q.data.update(); out = {"in": lambda c: (0, -1, 0), "out": lambda c: (0, 1, 0)}.get(q.name.split(".")[0], lambda c: (c.x, 0, c.z)) # (an open skin does not know its outside)
        if not q.name.startswith(("bolt", "lock", "cap")) and sum(f.normal.dot(K.Vector(out(f.center))) * f.area for f in q.data.polygons) < 0: q.data.flip_normals()
    return half(name, P, AT[name])

# ---- the coupler: x = 0 the line where two meet, its car toward +x; the same thing turned half round is its mate ----
def coupler(free):
    z = .88; P = []
    head = rounded([(.5, .068), (.33, .075), (.25, .13), (.12, .225), (0, .262), (-.075, .268), (-.095, .24), (-.02, .214), (.055, .18), (.088, .10), (.098, 0), (.115, -.088), (.055, -.10), (.045, -.17), (.075, -.215), (.16, -.20), (.27, -.12), (.34, -.075), (.5, -.068)], .025, 2)
    kn = rounded([(.10, -.185), (.02, -.206), (-.05, -.172), (-.078, -.10), (-.08, .02), (-.062, .062), (-.02, .066), (-.003, .045), (-.002, -.04), (.02, -.076), (.07, -.092), (.11, -.10)], .022, 2)
    P += [plate("head", [head], .062, z, cast, .012, "z")]
    lug = rounded([(.33, .07), (.25, .125), (.13, .15), (.10, 0), (.115, -.088), (.05, -.095), (.04, -.17), (.075, -.212), (.16, -.196), (.27, -.12), (.33, -.07)], .02, 2)
    for s in (-1, 1): P.append(plate("lug", [lug], .03, z + s * .112, cast, .009, "z"))
    P.append(plate("knuckle", [kn], .138, z, dark, .012, "z")); P.append(plate("guard", [rounded([(.2, .17), (.10, .23), (0, .264), (-.078, .27), (-.09, .243), (-.02, .216), (.055, .182), (.10, .12)], .015, 2)], .10, z, cast, .012, "z"))
    P += [lathe("pin", [(0, -.165), (.018, -.165), (.018, .15), (.03, .152), (.03, .168), (0, .172)], dark, 10, "z", (.085, -.15, z)), rbox(.17, .24, -.04, .03, z + .135, z + .165, m=dark), rbox(.18, .23, -.03, .03, z - .19, z - .13, m=dark)] # pivot pin, lock lifter
    # shank in the striker, its wear plate, the pocket behind
    P += [rbox(.30, 1.0, -.066, .066, z - .075, z + .075, m=cast, b=.012), plate("striker", [rounded([(-.24, z - .19), (.24, z - .19), (.24, z + .17), (-.24, z + .17)], .04, 2), rounded([(-.105, z - .105), (.105, z - .105), (.105, z + .11), (-.105, z + .11)], .03, 2)], .02, 0, cast, .006)]
    st = P[-1]; st.matrix_world = K.Matrix.Translation((.44, 0, 0)) @ K.Matrix.Rotation(PI / 2, 4, "Z") @ st.matrix_world; C.view_layer.update()
    P += [rbox(.40, .60, -.16, .16, z - .135, z - .108, m=dark), rbox(.46, .98, -.175, -.155, z - .16, z + .15, m=cast), rbox(.46, .98, .155, .175, z - .16, z + .15, m=cast), rbox(.62, .98, -.2, .2, z - .175, z - .155, m=dark)]
    P += [bolt(.405, y, zz, .015, .014, dark, "x") for y in (-.2, .2) for zz in (z - .15, z + .13)]
    # cut lever: from the lifter out to the car's corner, a handle hanging; its bracket
    P.append(rod([(.205, .0, z + .15), (.215, .02, z + .20), (.34, .10, z + .215), (.40, .3, z + .10), (.41, 1.10, z + .09), (.41, 1.13, z + .07), (.38, 1.15, z - .16), (.36, 1.15, z - .2)], .0105, dark, 6)); P.append(rbox(.395, .45, 1.0, 1.03, z + .06, z + .13, m=dark, b=.003)); P.append(rbox(.395, .45, .42, .45, z + .06, z + .13, m=dark, b=.003))
    # train line: pipe, angle cock with its handle, hose with clamps, glad hand (held by its mate at x = 0, or hanging)
    P += [rod([(.95, -.33, z - .02), (.5, -.33, z - .02), (.44, -.33, z - .05), (.41, -.33, z - .1)], .021, dark, 8), rbox(.44, .53, -.365, -.295, z - .06, z + .02, m=dark), rod([(.49, -.33, z + .03), (.49, -.33, z + .05), (.49, -.42, z + .055)], .009, fresh, 5)]
    H = [(.41, -.33, z - .1), (.395, -.33, z - .2), (.35, -.29, z - .34), (.25, -.19, z - .45), (.13, -.09, z - .47), (.05, -.04, z - .43)] if not free else [(.41, -.33, z - .1), (.39, -.33, z - .2), (.36, -.325, z - .36), (.335, -.32, z - .52), (.33, -.32, z - .6)]
    B = [H[0]] + [tuple((1 - t) ** 2 * a[j] + 2 * t * (1 - t) * p[j] + t * t * b[j] for j in range(3)) for a, p, b in [(tuple((H[i - 1][j] + H[i][j]) / 2 for j in range(3)), H[i], tuple((H[i][j] + H[i + 1][j]) / 2 for j in range(3))) for i in range(1, len(H) - 1)] for t in (0, .33, .67, 1)] + [H[-1]]
    P.append(rod(B, .0205, rubber, 8)); P.append(rod([B[0], B[1]], .026, dark, 8)); P.append(rod([B[-2], B[-1]], .025, dark, 8))
    e = H[-1]; g = [box("g", -.055, .02, -.02, .02, -.025, .025, dark, .008, 1), lathe("face", [(0, -.026), (.034, -.026), (.036, -.016), (.036, .012), (0, .02)], dark, 12, "y", (-.045, 0, .02)), box("lip", -.095, -.05, -.026, -.014, -.012, .05, dark, .004, 1)]
    for q in g: q.data.transform((K.Matrix.Translation((e[0], e[1] + (.03 if not free else 0), e[2] + .015)) if not free else K.Matrix.Translation((e[0], e[1], e[2] - .03)) @ K.Matrix.Rotation(-PI / 2, 4, "Y"))); P.append(q)
    n = "couplerfree" if free else "coupler"; o = K.join(n, P); o.data.transform(K.Matrix.Translation((AT[n], 0, 0))); return o

# ---- the engine's truck: three axles 2.07 apart, one casting a side, coils over the boxes ----
def locoframe():
    y = 1.03; A = (-2.07, 0, 2.07); up = [(-2.72, .80), (-2.62, .985), (-1.55, 1.0), (-1.25, .93), (-.8, .93), (-.5, 1.03), (.5, 1.03), (.8, .93), (1.25, .93), (1.55, 1.0), (2.62, .985), (2.72, .80)]; dn = []
    for a in A[::-1]: dn += [(a + .60, .72, .06), (a + .40, .74, .03), (a + .245, .74, .02), (a + .24, .40, .015), (a + .165, .385, .01), (a + .16, .72, .03), (a - .16, .72, .03), (a - .165, .385, .01), (a - .24, .40, .015), (a - .245, .74, .02), (a - .40, .74, .03), (a - .60, .72, .06)]
    # (between the axles the casting comes down in a belly)
    b = lambda c: [(c + .36, .56), (c + .22, .43), (c - .22, .43), (c - .36, .56)]; dn = dn[1:12] + b(1.035) + dn[13:23] + b(-1.035) + dn[25:35]
    out = rounded(up + dn, .05, 2); holes = [rounded([(c - .24, .53), (c + .24, .53), (c + .30, .68), (c + .22, .82), (c - .22, .82), (c - .30, .68)], .05, 2) for c in (-1.035, 1.035)]
    P = [web([out] + holes, .05, y, black), plate("rim", rim(out, .028), .10, y, black, .01)] + [plate("hr", [inset(h, -.03), h], .085, y, black, .01) for h in holes]
    for a in A: # box, its cover with bolts, wings, coils between wings and frame, wear plates
        P += [box("box", a - .15, a + .15, y - .1, y + .13, .37, .665, black, .03, 2), lathe("cover", [(0, .165), (.06, .165), (.075, .158), (.115, .152), (.128, .14), (.128, .12)], dark, 20, "y", (a, y, .508)), rbox(a - .37, a + .37, y - .07, y + .07, .43, .475, m=black)]
        P += [bolt(a + .10 * math.cos(t), y + .15, .508 + .10 * math.sin(t), .013, .014, fresh) for t in [PI / 3 * k + .3 for k in range(6)]]
        P += [coil((a + s * .305, y + .01), .052, .475, .74, 4.6, .016, spring, 9, 4, s < 0) for s in (-1, 1)] + [lathe("cupz", [(0, .725), (.075, .725), (.075, .75), (0, .75)], black, 12, "z", (a + s * .305, y + .01, 0)) for s in (-1, 1)]
    # snubber on the middle axle; brake cylinders at the ends with rod, lever and shoe; sand pipes; air pipe along the top
    P += [rod([(.36, y + .13, .46), (.52, y + .15, .74)], .03, dark, 8), rod([(.44, y + .14, .6), (.57, y + .155, .83)], .04, fresh, 10), bolt(.57, y + .10, .85, .03, .1, dark), bolt(.35, y + .06, .455, .025, .1, dark)]
    for s, c in ((1, 1.035), (-1, -1.035)):
        P += [lathe("cyl", [(0, 0), (.05, 0), (.062, .02), (.10, .03), (.105, .045), (.105, .17), (.118, .175), (.118, .195), (.10, .20), (.07, .225), (0, .23)], black, 20, "x", (c - .12, y + .16, .88)), rod([(c - .12, y + .16, .88), (c - .30, y + .16, .88)], .018, fresh, 8), rbox(c - .33, c - .295, y + .13, y + .19, .50, .92, m=black), rod([(c - .31, y + .16, .52), (c - .31, .80, .52)], .022, dark, 6), rbox(c - .06, c + .10, y + .06, y + .12, .80, .96, m=black)]
        P += [bolt(c + .055 , y + .16 + .108 * math.cos(t), .88 + .108 * math.sin(t), .010, .03, fresh, "x") for t in (.5, 1.6, 2.6, 3.7, 4.7, 5.8)]
    for a, s in ((-2.07, -1), (0, 1), (2.07, 1)):
        x = a + s * .60; P += [rod([(x + s * .02, y - .05, 1.03), (x + s * .04, y + .11, .97), (x + s * .04, y + .11, .60), (x, y - .03, .34), (x - s * .1, .80, .17), (x - s * .19, .76, .09)], .016, rubber, 6), rbox(x + s * .04 - .03, x + s * .04 + .03, y + .08, y + .13, .70, .725, m=dark, b=.003)]
        sh = [(a + s * (.51 + d) * math.cos(t), .508 + (.51 + d) * math.sin(t)) for d, T in ((0, (-.36, -.18, 0, .18, .3)), (.05, (.3, .18, 0, -.18, -.36))) for t in T]; P += [plate("shoe", [sh], .045, .77, shoe, .005), rbox(a + s * .555 - .03, a + s * .555 + .03, .72, .93, .42, .60, m=dark)]
    P.append(rod([(-2.5, y + .03, 1.02), (-1.5, y + .03, 1.035), (-1.2, y + .10, .965), (-.8, y + .10, .965), (-.5, y + .06, 1.055), (.5, y + .06, 1.055), (.8, y + .10, .965), (1.2, y + .10, .965), (1.5, y + .03, 1.035), (2.5, y + .03, 1.02)], .012, dark, 6))
    # across: end transoms, the bolster, motor cases on the axles, gear case
    P += [rbox(-2.70, -2.58, 0, y - .05, .74, .95, m=black), rbox(2.58, 2.70, 0, y - .05, .74, .95, m=black), rbox(-.42, .42, 0, y - .03, .80, .98, m=black), box("pad", -.22, .22, y - .12, y + .10, 1.03, 1.10, rubber, .01, 1), box("pad", -.26, .26, y - .14, y + .12, 1.10, 1.125, black, .005, 1)]
    for a in A: P.append(box("motor", a - .62 if a >= 0 else a + .1, a - .1 if a >= 0 else a + .62, 0, .55, .22, .78, dark, .08, 2))
    return half("locoframe", P, AT["locoframe"])

L = dict(frame=frame(), wheels=wheelset("wheels", .419, 1.003), coupler=coupler(False), couplerfree=coupler(True), locoframe=locoframe(), locowheels=wheelset("locowheels", .508, 0, 40, .11))
print({n: K.tris(o) for n, o in L.items()}, flush=True)
def look(tag):
    from PIL import Image
    V = [("frame", (-1.1, 3.4, .75), (0, 0, .42)), ("wheels", (-1.2, 2.2, .5), (0, .3, 0)), ("coupler", (-1.3, -1.6, 1.5), (.2, 0, .8)), ("locoframe", (-2.0, 5.2, 1.0), (0, 0, .6))]; S = []
    for n, e, a in V: f = f"{K.OUT}/look-{n}.png"; K.look(f, [e[0] + AT[n], *e[1:]], [a[0] + AT[n], *a[1:]], 42, (640, 430), sun=(-.35, .6, .7)); S.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (1280, 860)); [w.paste(s, (i % 2 * 640, i // 2 * 430)) for i, s in enumerate(S)]; w.save(f"{K.OUT}/{tag}.jpg", quality=85)
def turned(o, n):
    m = K.copy(o); m.data = o.data.copy(); m.data.transform(K.Matrix.Translation((AT[n], 0, 0)) @ K.Matrix.Rotation(PI, 4, "Z") @ K.Matrix.Translation((-AT[n], 0, 0))); return m
L["couplerfree"].location.x = 40 # (one place each while they shade themselves)
TWICE = ("frame", "wheels", "locoframe", "locowheels")
if SIZE <= 1:
    T = [turned(L[n], n) for n in TWICE]; L["couplerfree"].hide_render = True; look("running-look"); sys.exit()
mates = [turned(L[n], n) for n in TWICE]
for m in mates: m.name = "mate"
V = {n: len(o.data.vertices) for n, o in L.items()}; names = list(L)
bpy.ops.object.select_all(action="DESELECT")
for i, n in enumerate(names):
    a = L[n].data.attributes.new("part", "INT", "FACE"); a.data.foreach_set("value", [i] * len(L[n].data.polygons))
for o in L.values(): o.select_set(True)
C.view_layer.objects.active = L["frame"]; bpy.ops.object.join(); all_ = C.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
AT["couplerfree"] = 52
K.unwrap(all_, 66, .001); K.sheet(all_, "running", SIZE)
for m in mates: D.objects.remove(m)
out = []
for i, n in enumerate(names):
    o = K.copy(all_); o.data = all_.data.copy(); b = bmesh.new(); b.from_mesh(o.data); k = b.faces.layers.int["part"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[k] != i], context="FACES"); b.to_mesh(o.data); b.free()
    o.data.transform(K.Matrix.Translation((-AT[n], 0, 0))); o.data.attributes.remove(o.data.attributes["part"])
    if n in TWICE: AT[n] = 0; m = turned(o, n); o = K.join(n, [o, m]) 
    o.name = o.data.name = n; out.append(o)
D.objects.remove(all_)
K.save("running", out, 1)
import subprocess
for f, *a in (("running1", "wheels=.8,locowheels=.8,frame=.62,.55", ".006"), ("runningfar", ".13", ".04")): print(subprocess.run(["node", K.HERE + "/lighter.mjs", K.OUT + "/running.glb", f"{K.WORLD}/models/{f}.glb", *a], capture_output=True, text=True).stdout.split("\n")[-2]) # (far: what is far off, for both)
K.pack("running", (SIZE, SIZE // 2))
