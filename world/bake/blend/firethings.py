# What one leaves at a fire: the enamel coffee pot, black below, and its mug;
# an iron pot on three feet with its bail; a wool blanket folded over the logs,
# a hatchet bitten into one of them, a tin of matches, wood split small and the
# stick the fire is stirred with. One sheet, one draw.
#   python firethings.py [sheet size, 0: only a look] [samples] -> models/fire-things.glb, textures/built/fire-things.ktx2
# Metres, in the fireside's own frame (fireside.py): origin (4, 0, 19.2) of the place, x along, y towards the house, z up.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, trunks as TR, math, numpy as np, bpy, bmesh
from kit import box, tube, lathe, D, C
from mathutils import Matrix, Vector, noise as N3
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4); PI = math.pi; FIRE = (0, -.8, 0); G = TR.G
h1 = lambda n: (math.sin(n * 127.1 + 11.7) * 43758.5453) % 1
T = lambda x, y, z, ry=0, m=1: Matrix.Translation((x, y, z)) @ Matrix.Rotation(ry, 4, "Z")
L = []
def put(o, at): o.data.transform(at); L.append(o); return o
# ---- what they are made of ----
def edge(g, r, a=.02, b=.3): return g.ramp(g.inv(g.n("VectorMath", {0: g.nrm, 1: g.n("Bevel", {"Radius": r}, samples=4).outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), a, b)
def enamel(name, col, rim, foot, speck=.0, soot=0.0, wear=.5):
    """Glass on steel: chipped to the black at rim and foot with rust in the middle of the chip, crazed, scoured dull, coffee run down it, smoke from below."""
    g = G(name); z = g.math("SUBTRACT", g.sep(g.pos)[2], foot[0]); fine, mid, big = g.noise(.0022, 3, seed=2), g.noise(.012, 4, seed=3), g.noise(.05, 4, seed=5); c = g.mix(g.mul(big, .5), (*col, 1), tuple(k * f for k, f in zip(col, (.80, .74, .62))) + (1,))
    if speck: c = g.mix(g.ramp(g.noise(.0026, 1, seed=11), .70 - speck * .1, .74 - speck * .1), c, (.05, .055, .07, 1))
    if rim: c = g.mix(g.ramp(z, foot[1] - .0065, foot[1] - .0055), c, (*rim, 1))
    e = edge(g, .003); v = g.add(g.mul(e, .55), g.mul(mid, .5), g.mul(fine, .12), g.mul(big, .3)); lim = .92 - .25 * wear; chip = g.ramp(v, lim, lim + .02); ring = g.mul(g.ramp(v, lim - .06, lim), g.inv(chip)); rust = g.ramp(v, lim + .05, lim + .14)
    run = g.ramp(g.noise(.012, 4, (1, 1, .06), seed=8), .56, .72); c = g.mix(g.mul(run, g.ramp(big, .4, .62), .55), c, (.10, .055, .028, 1)); c = g.mix(g.mul(ring, .55), c, (.20, .10, .05, 1)); c = g.mix(chip, c, g.mix(rust, (.022, .021, .022, 1), (.20, .075, .028, 1)))
    if soot: k = g.ramp(g.add(z, g.mul(g.math("SUBTRACT", g.noise(.03, 4, (1, 1, .35), seed=14), .5), .13)), soot, soot * .25); c = g.mix(g.mul(k, .96), c, g.mix(mid, (.012, .011, .010, 1), (.045, .038, .032, 1)))
    else: k = 0.0
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.02), .6))), "MULTIPLY"); r = g.add(.16, g.mul(big, .2), g.mul(g.ramp(mid, .5, .7), .14), g.mul(chip, .5)); r = g.add(r, g.mul(k, .5)); return g.done(c, r, g.add(g.mul(chip, -.00035), g.mul(mid, .00025), g.mul(k, fine, .0003)))
def iron(name, col=(.030, .028, .027), rust=.35, rough=.55, pit=.0004):
    g = G(name); fine, mid, big = g.noise(.0018, 3, seed=2), g.noise(.011, 5, seed=3), g.noise(.06, 4, seed=5); e = edge(g, .003); c = g.mix(fine, tuple(k * .7 for k in col) + (1,), tuple(k * 1.5 for k in col) + (1,)); ru = g.ramp(g.add(g.mul(mid, .7), g.mul(big, .5)), .78 - .35 * rust, .92 - .3 * rust); c = g.mix(g.mul(ru, .85), c, g.mix(fine, (.085, .032, .014, 1), (.25, .105, .042, 1))); c = g.mix(g.mul(e, .55), c, (.16, .15, .14, 1)); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.02), .65))), "MULTIPLY")
    return g.done(c, g.add(rough, g.mul(ru, .3), g.mul(e, -.15)), g.add(g.mul(fine, pit), g.mul(mid, pit * 1.6)))
def handle():
    """Hickory gone dark in the hands."""
    g = G("hickory"); m = g.attr("m"); w = K.scan("ash_veneer"); P = g.n("CombineXYZ", {0: g.mul(m[1], 2.2), 1: g.mul(m[0], .6)}).outputs[0]; mid = g.noise(.03, 5, seed=3); fine = g.noise(.003, 3, (1, 1, .1), seed=5); c = g.mix(1.0, g.img(w["c"], P), (.62, .45, .30, 1), "MULTIPLY"); c = g.mix(g.ramp(mid, .42, .68), c, g.mix(1.0, c, (.45, .36, .29, 1), "MULTIPLY")); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.02), .7))), "MULTIPLY"); return g.done(c, g.add(.42, g.mul(mid, .25)), g.mul(fine, .0004))
def wool():
    """A camp blanket: grey, two dark bands near its ends, thick yarn, felted, pilled, singed by a spark."""
    g = G("wool"); m = g.attr("m"); mid, big = g.noise(.012, 4, seed=3), g.noise(.09, 4, seed=5); fz = g.noise(.0016, 2, seed=9); tw = g.math("FRACT", g.mul(g.add(m[0], g.mul(m[1], 1.0)), 1 / .0042)); yarn = g.math("ABSOLUTE", g.math("SUBTRACT", tw, .5)); u = g.add(m[1], g.mul(g.math("SUBTRACT", mid, .5), .002))
    c = g.mix(mid, (.135, .132, .118, 1), (.25, .24, .21, 1)); b = g.math("MAXIMUM", g.mul(g.math("GREATER_THAN", u, .055), g.math("LESS_THAN", u, .095)), g.mul(g.math("GREATER_THAN", u, .115), g.math("LESS_THAN", u, .128))); c = g.mix(g.mul(b, .92), c, g.mix(mid, (.085, .020, .016, 1), (.17, .042, .030, 1))); c = g.mix(1.0, c, g.grey(g.add(.62, g.mul(fz, .5), g.mul(yarn, .5))), "MULTIPLY")
    hem = g.ramp(m[2], .55, .6); c = g.mix(g.mul(hem, .8), c, (.045, .04, .036, 1)); c = g.mix(g.mul(g.ramp(big, .58, .72), .5), c, (.09, .07, .05, 1)); s = g.ramp(g.n("TexVoronoi", {"Vector": g.pos, "Scale": 7.0}, feature="F1").outputs[0], .055, .03); c = g.mix(s, c, (.018, .013, .01, 1))
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.03), .7))), "MULTIPLY"); return g.done(c, .97, g.add(g.mul(yarn, .0011), g.mul(fz, .0009), g.mul(mid, .0012)))
def tinplate():
    """The matches: a flat tin, its paint (a pine wood under a sun) nearly rubbed away."""
    g = G("tin"); p = g.attr("m"); u, v = p[0], p[1]; mid, fine = g.noise(.008, 5, seed=3), g.noise(.0012, 3, seed=5); e = edge(g, .002); sun = g.ramp(g.math("SQRT", g.add(g.mul(u, u), g.mul(g.math("SUBTRACT", v, .004), g.math("SUBTRACT", v, .004)))), .0085, .0082)
    hill = g.add(-.004, g.mul(.003, g.math("SINE", g.mul(u, 210)))); trees = g.add(-.008, g.mul(.0065, g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.mul(u, 190)), .5)))); c = g.mix(sun, (.42, .12, .045, 1), (.58, .42, .16, 1)); c = g.mix(g.math("LESS_THAN", v, hill), c, (.12, .13, .08, 1)); c = g.mix(g.math("LESS_THAN", v, trees), c, (.03, .045, .03, 1)); c = g.mix(p[2], c, (.40, .12, .05, 1))
    off = g.ramp(g.add(g.mul(e, .5), g.mul(mid, .75), g.mul(fine, .12)), .60, .66); c = g.mix(off, c, g.mix(g.ramp(mid, .55, .72), (.30, .29, .27, 1), (.19, .085, .035, 1))); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.01), .6))), "MULTIPLY"); return g.done(c, g.add(.30, g.mul(mid, .3)), g.add(g.mul(off, -.0001), g.mul(mid, .0003)))
def measured(o, f):
    """The corners' own measures m = f(position)."""
    a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER")
    for p in o.data.polygons:
        for li in p.loop_indices: a.data[li].vector = f(o.data.vertices[o.data.loops[li].vertex_index].co, p)
    return o
def arc(P, n=24): # a smooth line through points
    P = [Vector(p) for p in P]; Q = []; m = len(P)
    for k in range(n + 1): t = k / n * (m - 1); i = min(m - 2, int(t)); t -= i; a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(m - 1, i + 2)]; Q.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return Q
def pipe(name, P, rad, mat, n=12, flat=1.0, up=(0, 0, 1)):
    """A pipe of changing thickness (rad(t)) through points, its section flattened."""
    V, F = [], []; m = len(P); up = Vector(up)
    for i, p in enumerate(P):
        d = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized(); u = d.cross(up).normalized() if abs(d.dot(up)) < .98 else Vector((1, 0, 0)); v = u.cross(d); r = rad(i / (m - 1)); V += [p + u * math.cos(2 * PI * k / n) * r + v * math.sin(2 * PI * k / n) * r * flat for k in range(n)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)] + [tuple(range(n)), tuple(range((m - 1) * n, m * n))]; o = K.mesh(name, V, F, mat); K.fix(o); o.data.shade_smooth(); return o
def dent(o, spots):
    for v in o.data.vertices:
        for c, r, d in spots: e = (v.co - Vector(c)).length; v.co -= Vector((v.co.x, v.co.y, 0)).normalized() * d * math.exp(-(e / r) ** 2)
# ---- the coffee pot by the ring ----
A = math.atan2(-1.6, 0) + .55; PX, PY = .74 * math.cos(A), -.8 - .74 * math.sin(A); en = enamel("potenamel", (.035, .058, .105), None, (0, .2), speck=1, soot=.115, wear=1.0); wire = iron("wire", (.05, .048, .045), .3, .42, .0002); at = T(PX, PY, 0, 2.3)
sp = (.030, .032, .036)
o = lathe("pot", [(0, .003), (.066, .003), (.076, .0), (.082, .003), (.0838, .010), (.0835, .028), (.0805, .070), (.0745, .115), (.0655, .152), (.0575, .172), (.0555, .182), (.0575, .188), (.0598, .191), (.0602, .1935), (.0588, .195), (.0565, .1935), (.054, .182), (.055, .170)], en, 64, "z"); dent(o, [((.08, -.03, .05), .022, .006), ((-.05, -.055, .11), .016, .0035)]); put(o, at)
o = lathe("lid", [(.0545, .186), (.0575, .1955), (.0600, .197), (.0595, .1995), (.055, .2015), (.046, .206), (.034, .2125), (.020, .2175), (.010, .219), (.0065, .2205), (.0055, .2255), (.0085, .2295), (.0125, .2335), (.0135, .2385), (.0115, .2435), (.006, .2462), (0, .2467)], en, 56, "z"); o.data.transform(Matrix.Rotation(.035, 4, "X")); put(o, at)
sp = arc([(.070, 0, .066), (.092, 0, .078), (.112, 0, .108), (.124, 0, .140), (.140, 0, .166), (.153, 0, .176)], 26); o = pipe("spout", sp, lambda t: .0205 * (1 - t) ** 1.6 + .0082 + .0012 * (t > .97), en, 18, 1.15); put(o, at); put(lathe("mouth", [(.0, 0), (.0062, 0)], iron("dark", (.008, .007, .006), 0, .9), 14, "z"), at @ Matrix.Translation(sp[-1] + Vector((.0006, 0, .0005))) @ (sp[-1] - sp[-2]).to_track_quat("Z", "X").to_matrix().to_4x4())
o = pipe("grip", arc([(-.054, 0, .176), (-.082, 0, .182), (-.108, 0, .168), (-.117, 0, .134), (-.108, 0, .096), (-.090, 0, .070), (-.0775, 0, .062)], 28), lambda t: .0062 - .0016 * abs(t - .5), en, 12, 1.5, (0, 1, 0)); put(o, at)
for z, x in ((.178, -.0575), (.064, -.080)): put(lathe("rivet", [(.0045, .0), (.0042, .0014), (.0024, .0026), (0, .003)], wire, 10, "x"), at @ Matrix.Translation((x - .001, 0, z)) @ Matrix.Rotation(PI, 4, "Z"))
put(tube("hinge", [(-.012, -.054, .197), (-.012, -.060, .2005), (.012, -.060, .2005), (.012, -.054, .197)], .0014, wire, 8), at @ Matrix.Rotation(-PI / 2, 4, "Z"))
# ---- the mug on the seat, coffee dried in it ----
SEATZ = .4585; at = T(.665, .655, SEATZ, .9); en2 = enamel("cream", (.60, .56, .44), (.030, .055, .13), (SEATZ, SEATZ + .080), wear=.95); en3 = enamel("inside", (.62, .60, .53), None, (SEATZ, SEATZ + .08), wear=.1)
o = lathe("mug", [(0, .0022), (.030, .0022), (.0335, .0), (.037, .001), (.0392, .005), (.0405, .012), (.0412, .040), (.0418, .074), (.0428, .0775), (.0438, .0790), (.0436, .0806), (.0425, .0812), (.0412, .0800)], en2, 56, "z"); dent(o, [((.03, .03, .03), .012, .0025)]); put(o, at)
put(lathe("muginside", [(.0412, .0800), (.0404, .076), (.0398, .040), (.0385, .010), (.035, .0045), (0, .0042)], en3, 48, "z"), at); q = bmesh.new(); q.from_mesh(L[-1].data); bmesh.ops.delete(q, geom=[f for f in q.faces if len(f.verts) > 8], context="FACES"); q.to_mesh(L[-1].data); q.free()
L[-1].data.flip_normals() if sum(p.normal.z * p.area for p in L[-1].data.polygons) < 0 else None; g = G("coffee"); put(lathe("dregs", [(.0378, .0095), (.030, .0088), (0, .0086)], g.done(g.mix(g.noise(.01), (.018, .009, .005, 1), (.035, .018, .009, 1)), .12), 32, "z"), at)
put(pipe("ear", arc([(.0410, 0, .066), (.052, 0, .0705), (.0665, 0, .064), (.0705, 0, .045), (.062, 0, .027), (.0495, 0, .0195), (.0408, 0, .0215)], 24), lambda t: .0040, en2, 12, 1.9, (0, 1, 0)), at)
# ---- the iron pot ----
ci = iron("castiron", (.026, .025, .024), .42, .5, .0007); at = T(.86, -.22, .012, .7) @ Matrix.Rotation(.02, 4, "X")
o = lathe("oven", [(0, .030), (.070, .031), (.098, .036), (.114, .048), (.1215, .066), (.1255, .100), (.1285, .140), (.1305, .149), (.1365, .1505), (.1375, .1555), (.1335, .158), (.129, .1565)], ci, 72, "z"); put(o, at)
o = lathe("cover", [(.1385, .157), (.1395, .166), (.1370, .1685), (.1340, .1655), (.1310, .1635), (.110, .1665), (.075, .1712), (.035, .1738), (0, .1745)], ci, 72, "z"); put(o, at @ Matrix.Rotation(.4, 4, "Z")); put(pipe("ring", arc([(-.026, 0, .1715), (-.022, 0, .183), (-.010, 0, .192), (.010, 0, .192), (.022, 0, .183), (.026, 0, .1715)], 18), lambda t: .0046, ci, 10, 1, (0, 1, 0)), at @ Matrix.Rotation(1.2, 4, "Z"))
for k in range(3): a = 2 * PI * k / 3 + .5; put(pipe("foot", [Vector((r * math.cos(a), r * math.sin(a), z)) for r, z in ((.088, .040), (.094, .018), (.100, -.010))], lambda t: .013 - .005 * t, ci, 10), at)
for s in (-1, 1): put(pipe("lug", arc([(s * .127, -.017, .128), (s * .141, -.013, .131), (s * .147, 0, .132), (s * .141, .013, .131), (s * .127, .017, .128)], 14), lambda t: .0048, ci, 8), at)
put(pipe("bail", arc([(-.146, .003, .124), (-.150, .001, .138), (-.150, -.030, .160), (-.128, -.108, .176), (-.070, -.158, .172), (0, -.174, .168), (.070, -.158, .172), (.128, -.108, .176), (.150, -.030, .160), (.150, .001, .138), (.146, .003, .124)], 60), lambda t: .0031, wire, 8), at)
# ---- the blanket: folded to four, thrown over the left end of the two upper logs ----
def over(y): # (the logs under it, their backs: fireside.py PILE)
    z = 0
    for cy, cz, r in ((.66, .355, .136), (.935, .355, .140)): q = r * r - (y - cy) ** 2; z = max(z, cz + math.sqrt(q)) if q > 0 else z
    return z
wl = wool()
def blanket(x0, wide, y0, y1, layers=4, th=.0115):
    ys = np.linspace(y0, y1, 160); zs = [over(y) if .53 < y < 1.065 else 0 for y in ys]
    # (a cloth hangs across the gap between the logs, and falls steep at the front)
    hull = [Vector((y, z)) for y, z in zip(ys, zs)]; H = []
    for p in hull:
        while len(H) > 1 and (H[-1] - H[-2]).cross(p - H[-1]) > 0: H.pop()
        H.append(p)
    hz = np.interp(ys, [p.x for p in H], [p.y for p in H]); z = np.array([max(a, b - .035 * math.sin(PI * min(1, max(0, (y - .60) / .40)))) for y, a, b in zip(ys, zs, hz)]); line = [Vector((y, w)) for y, w in zip(ys, z)]; s = [0]; [s.append(s[-1] + (b - a).length) for a, b in zip(line, line[1:])]; n = 58; S = np.linspace(0, s[-1], n); PY_ = np.interp(S, s, ys); PZ = np.interp(S, s, z); m = 30
    for k in range(layers):
        V, F, M = [], [], []; sh = (.026 * (h1(k) - .5), .022 * (h1(k + 9) - .5)); prof = []
        for i in range(m + 1): t = i / m * 2 - 1; prof.append((t * wide / 2, .5 + .0 * t))
        def pt(i, j, top):
            t = i / m * 2 - 1; e = min(1, (1 - abs(t)) * 9); e2 = min(1, min(j, n - 1 - j) / 3); round_ = math.sqrt(1 - (1 - e) ** 2) * math.sqrt(1 - (1 - e2) ** 2) if min(e, e2) < 1 else 1; j_ = max(0, min(n - 1, j)); nx = Vector((PY_[min(n - 1, j_ + 1)] - PY_[max(0, j_ - 1)], PZ[min(n - 1, j_ + 1)] - PZ[max(0, j_ - 1)])).normalized(); no = Vector((-nx.y, nx.x)); x = x0 + t * wide / 2 + sh[0] + .006 * N3.noise(Vector((S[j_] * 9, k * 3.1, t > 0))); w = N3.noise(Vector((x * 7, S[j_] * 7, k * .7))) * .0045 + N3.noise(Vector((x * 22, S[j_] * 16, 5))) * .0018; h = (k + .5) * th + (th * .5 * round_ if top else -th * .5 * round_) + w * (k + 1) / layers; return Vector((x, PY_[j_] + no.x * h + sh[1] * (j_ < n / 2) * .0, PZ[j_] + no.y * h))
        idx = {}
        for top in (1, 0):
            for j in range(n):
                for i in range(m + 1): idx[(top, i, j)] = len(V); V.append(pt(i, j, top)); M.append((i / m * wide + k * .003, S[j] + .02, 1.0 if (k == layers - 1 and j < 1) else 0.0))
        for j in range(n - 1):
            for i in range(m): F += [(idx[1, i, j], idx[1, i + 1, j], idx[1, i + 1, j + 1], idx[1, i, j + 1]), (idx[0, i, j], idx[0, i, j + 1], idx[0, i + 1, j + 1], idx[0, i + 1, j])]
        for j in range(n - 1): F += [(idx[1, 0, j], idx[1, 0, j + 1], idx[0, 0, j + 1], idx[0, 0, j]), (idx[1, m, j], idx[0, m, j], idx[0, m, j + 1], idx[1, m, j + 1])]
        for i in range(m): F += [(idx[1, i, 0], idx[0, i, 0], idx[0, i + 1, 0], idx[1, i + 1, 0]), (idx[1, i, n - 1], idx[1, i + 1, n - 1], idx[0, i + 1, n - 1], idx[0, i, n - 1])]
        o = K.mesh("blanket", V, F, wl); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([M[l.vertex_index] for l in o.data.loops], np.float32).ravel()); K.fix(o); o.data.shade_smooth(); L.append(o)
blanket(-.70, .44, .536, 1.035)
# ---- the hatchet, bitten into the front log near its right end ----
steel = iron("axesteel", (.075, .072, .068), .30, .38, .0003); hk = handle(); at = T(.955, .70, .462, -2.0) @ Matrix.Rotation(math.radians(-38), 4, "Y") # (its own frame: the edge down at the origin, the handle along +x)
V, F = [], []; prof = [(.000, .0004, .043), (.012, .0035, .041), (.040, .0075, .032), (.066, .0105, .0275), (.078, .0150, .027), (.100, .0155, .0265), (.114, .0125, .0245), (.1175, .0110, .0232)]; n = 16 # (up from the edge: half thick, half tall)
for h, t, w in prof:
    for k in range(n): a = 2 * PI * k / n; c, s = math.cos(a), math.sin(a); V.append((math.copysign(abs(c) ** .45, c) * w + .006 * (h / .1), math.copysign(abs(s) ** .45, s) * t, h - .014 + .004 * abs(c) ** 4 * (h < .02)))
q = len(prof); F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(q - 1) for k in range(n)] + [tuple(range(n)), tuple(range((q - 1) * n, q * n))]; o = K.mesh("axehead", V, F, steel); K.fix(o); o.data.shade_smooth(); put(o, at)
P_ = arc([(-.034, 0, .078), (.03, 0, .078), (.10, 0, .076), (.19, 0, .070), (.27, 0, .074), (.325, 0, .082), (.345, 0, .080)], 34); o = pipe("helve", P_, lambda t: (.0105 + .0022 * math.sin(t * PI * 1.1) + .0035 * max(0, t - .86) / .14) * (1 if t < .98 else .8), hk, 14, 1.65); measured(o, lambda v, p: (math.atan2(v.y, v.z - .076) / 6.28, v.x, 0)); put(o, at)
# ---- the matches ----
tp = tinplate(); o = box("matches", -.029, .029, -.019, .019, 0, .0125, tp, .0022, 3); o = K.real(o); measured(o, lambda v, p: (v.x, v.y, 0 if p.normal.z > .5 else 1)); put(o, T(.565, .685, SEATZ - .0005, .45)); o = box("lip", -.0296, .0296, -.0196, .0196, .0062, .0072, tp, .0004, 1); o = K.real(o); measured(o, lambda v, p: (v.x, v.y, 1)); put(o, T(.565, .685, SEATZ - .0005, .45))
mw = G("match"); mw = mw.done(mw.mix(mw.noise(.004), (.42, .32, .19, 1), (.58, .46, .30, 1)), .8); mh = G("head"); mh = mh.done(mh.mix(mh.noise(.001), (.20, .03, .02, 1), (.34, .06, .035, 1)), .7); mb = G("burnt"); mb = mb.done((.02, .017, .015, 1), .9)
for x, y, r, burnt in ((.505, .672, .3, 0), (.512, .660, -.5, 1), (.62, .703, 1.9, 1)):
    m = T(x, y, SEATZ + .0008, r); o = box("match", 0, .043, -.0010, .0010, 0, .0020, mw, .0002, 1); put(K.real(o), m); put(lathe("matchhead", [(0, .0405), (.0013, .041), (.0018, .043), (.0014, .0452), (0, .0460)], mb if burnt else mh, 8, "x", (0, 0, .001)), m)
# ---- split wood, a small heap within reach of the seat, and the stick ----
def splitwood(l, r, a0, wide, seed, mats, at):
    """A quarter of a round: bark outside, two faces torn along the grain, its ends sawn."""
    nx = 26; V, A, F, M, U = [], [], [], [], []; nb, ns = 8, 7; sec = []
    for k in range(nb + 1): t = k / nb; a = a0 + wide * t; sec.append((a, 1.0, 0))
    for f in (1, 0):
        for k in range(1, ns if f else ns): t = k / ns; a = a0 + wide * f; q = (1 - t) if f else t; sec.append((a, max(q, .03), 1))
    sec.insert(nb + ns, (a0 + wide / 2, .02, 1)) ; m = len(sec); per = []
    for i in range(nx + 1):
        x = (i / nx - .5) * l
        for k, (a, q, f) in enumerate(sec):
            bend = .010 * math.sin(x * 7 + seed); w = N3.fractal(Vector((x * 3, q * 6 + a, seed)), 1.0, 2.0, 4) * .010 + N3.noise(Vector((x * 1.4, q * 90 + a * 20, seed))) * .004 if f else N3.fractal(Vector((x * 8, a * 5, seed)), 1.0, 2.0, 4) * .006; y, z = math.cos(a) * r * q, math.sin(a) * r * q; nr = Vector((math.cos(a), math.sin(a))) if not f else Vector((-math.sin(a), math.cos(a))) * (1 if a > a0 + wide / 2 else -1); V.append((x + (.003 * N3.noise(Vector((y * 40, z * 40, seed))) if i in (0, nx) else 0), y + nr.x * w + bend, z + nr.y * w)); A.append((1 if f else -.2 + N3.noise(Vector((x * 5, a * 3, seed))) * .9, -1, 0))
    for i in range(nx):
        for k in range(m): k2 = (k + 1) % m; F.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k)); f = sec[k][2] or sec[k2][2]; M.append(1 if f else 0); u = lambda q: (sec[q][0] / 6.283 if not f else (k + (q != k)) * .021 + seed, 0); U.append([(u(k)[0], V[i * m][0] + i / nx * l, seed), (u(k2)[0], V[i * m][0] + i / nx * l, seed), (u(k2)[0], V[0][0] + (i + 1) / nx * l, seed), (u(k)[0], V[0][0] + (i + 1) / nx * l, seed)])
    for i, s in ((0, -1), (nx, 1)): f = [i * m + k for k in range(m)]; f = f[::-1] if s < 0 else f; F.append(tuple(f)); M.append(2); U.append([(V[q][1] / r * .92, V[q][2] / r * .92, 10 + seed * 1.7 + s * .31) for q in f])
    o = K.mesh("split", V, F); [o.data.materials.append(q) for q in mats]; o.data.polygons.foreach_set("material_index", M); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([e for u in U for e in u], np.float32).ravel()); a = o.data.attributes.new("f", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.array(A, np.float32).ravel()); o.data.shade_smooth(); put(o, at); return o
def riven():
    """Wood torn along its grain, a year old: pale, a little grey, the heart redder."""
    g = G("riven"); m = g.attr("m"); w = K.scan("ash_veneer"); r = K.scan("rough_wood"); P = g.n("CombineXYZ", {0: g.mul(m[1], 1.6), 1: g.mul(m[0], 4.0)}).outputs[0]; P2 = g.n("CombineXYZ", {0: g.mul(m[0], 2.4), 1: g.mul(m[1], 1.6)}).outputs[0]; mid = g.noise(.05, 5, seed=3); fine = g.noise(.0025, 3, seed=6); c = g.mix(1.0, g.img(w["c"], P), (1.0, .76, .50, 1), "MULTIPLY"); H = g.img(r["h"], P2); c = g.mix(1.0, c, g.grey(g.add(.45, g.mul(H, .8))), "MULTIPLY"); c = g.mix(g.mul(g.ramp(mid, .45, .7), .5), c, g.mix(1.0, c, (.55, .53, .50, 1), "MULTIPLY")); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.06), .7))), "MULTIPLY"); return g.done(c, .88, g.add(g.mul(H, .006), g.mul(fine, .0005)))
wood = (TR.bark("wbark", "bark_brown_02", .075, 1.25, .6, (1, .93, .84), .2, .006, .03), riven(), TR.sawn("wends", 1.05, .0, .08)); wood2 = (TR.bark("wbark2", "pine_bark", .075, 1.2, .6, (1, .95, .88), .2, .006, .03), wood[1], wood[2]); hx, hy, ht = -1.36, -.62, 1.9
for i, (dx, dz, a0, wd, l, r, tn) in enumerate(((-.09, .0, 0, PI * .5, .36, .10, .06), (.05, .0, PI * .05, PI * .62, .34, .092, -.05), (.17, .0, .1, PI * .5, .37, .085, .12), (-.045, .092, -.35, PI * .55, .35, .085, .16), (.075, .090, PI * .2, PI * .5, .33, .088, -.10), (.02, .172, -.1, PI * .5, .36, .075, .3))): splitwood(l, r, a0, wd, i * 2.3 + 1, wood if i % 2 else wood2, T(hx, hy, 0, ht) @ Matrix.Translation((.02 * (h1(i) - .5), dx, dz + .006)) @ Matrix.Rotation(tn, 4, "Z") @ Matrix.Rotation(.04 * (h1(i + 5) - .5), 4, "Y"))
splitwood(.31, .07, .15, PI * .48, 31, wood, T(-1.05, -.93, .004, .5)); splitwood(.27, .05, -.1, PI * .45, 37, wood2, T(-1.15, -.33, .004, 2.7))
ch = G("singed"); m_ = ch.attr("m"); q = ch.ramp(ch.add(m_[1], ch.mul(ch.noise(.03, 4), .16)), -.36, -.52); c_ = ch.mix(ch.noise(.01, 5, (1, 1, 1)), (.10, .075, .052, 1), (.24, .19, .14, 1)); c_ = ch.mix(ch.ramp(ch.noise(.05, 4, seed=4), .5, .56), c_, (.33, .26, .18, 1)); c_ = ch.mix(q, c_, ch.mix(ch.noise(.006, 3), (.014, .012, .011, 1), (.05, .045, .042, 1))); stick = ch.done(c_, .9, ch.mul(ch.noise(.004, 4), .002)); SP = arc([(-.60, 0, .0), (-.35, .012, .004), (-.1, -.008, -.004), (.15, .010, .004), (.4, -.006, .0), (.62, .008, .004)], 34); o = pipe("poker", SP, lambda t: (.0105 + .004 * t + .0014 * math.sin(t * 31)) * (.55 + .45 * min(1, t * 9)), stick, 10); measured(o, lambda v, p: (math.atan2(v.y, v.z) / 6.28, v.x, 0)); a_, b_ = Vector((-.30, -.60, .175)), Vector((-.98, .02, .012)); d_ = (b_ - a_).normalized(); put(o, Matrix.Translation(a_ + d_ * .42) @ d_.to_track_quat("X", "Z").to_matrix().to_4x4())
if SIZE == 0:
    from PIL import Image
    g = G("clay"); gm = g.done((.16, .12, .085, 1), .95); box("ground", -4, 4, -4, 4, -.1, 0, gm); lg = G("grey"); lg = lg.done((.2, .16, .12, 1), .9)
    for y, z, r in ((.52, .13, .14), (1.07, .13, .14), (.935, .355, .132), (.66, .355, .128)): o = lathe("l", [(0, -1.1), (r, -1.1), (r, 1.1), (0, 1.1)], lg, 40, "x", (0, y, z)); [setattr(v.co, "z", min(v.co.z, .4585)) for v in o.data.vertices if False]
    box("seat", -.05, .75, .60, .73, .44, SEATZ, lg)
    S = [((.95, -.9, .75), (.42, -.2, .1), 60), ((.85, .30, .80), (.61, .67, .47), 60), ((-.45, .02, .75), (-.68, .68, .42), 50), ((-.6, -1.6, .75), (-1.3, -.6, .08), 45), ((1.35, .0, .85), (.95, .72, .52), 65), ((.5, -.9, .28), (.42, -.2, .1), 60)]; only = os.environ.get("ONLY"); S = [S[int(k)] for k in only] if only else S; I = []
    for i, (e, a, l) in enumerate(S): f = f"{K.OUT}/ft{i}.png"; K.look(f, e, a, l, (560, 560), sun=(-.4, -.55, .75), samples=6); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (560 * min(3, len(I)), 560 * ((len(I) + 2) // 3))); [w.paste(q, (i % 3 * 560, i // 3 * 560)) for i, q in enumerate(I)]; w.save(K.OUT + "/things.jpg", quality=88); sys.exit()
o = K.join("things", L, 42); o.name = o.data.name = "things"; K.layout(o, lambda c, n: 1.8 if (Vector(c) - Vector((.62, .67, .48))).length < .13 else .35 if n[2] < -.5 or c[2] < .008 else 1.35 if c[0] > .2 and c[1] < .1 else 1, .0010, 66, 2048); K.sheet(o, "fire-things", SIZE)
for k in ("m", "f"): o.data.attributes.remove(o.data.attributes[k])
K.save("fire-things", [o], .42); K.packs({"fire-things": (SIZE, 2048, 1024)}, (185, 200), (120, 115))
