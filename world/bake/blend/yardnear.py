# What stands near the walker about the house, each worth a close look: the
# chopping block with the axe in it, what was split there and the chips; the
# rain barrel; a bow saw and a nest box on the wall; the spade, the fuel can, a
# worn tyre, a zinc pail; the iron the porch bulb hangs from. One sheet, one draw.
#   python yardnear.py [sheet size, 0: only a look] [samples] -> models/yardnear.glb, textures/built/yardnear.ktx2
# Metres, the place's own: Blender's (x, y, z) = the page's (x, -z, y). Scans: Poly Haven, CC0.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, trunks as TR, math, numpy as np, bpy, bmesh
from kit import box, tube, lathe, D, C
from mathutils import Matrix, Vector, noise as N3
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4); PI = math.pi; G = TR.G; ONLY = os.environ.get("PART")
h1 = lambda n: (math.sin(n * 127.1 + 11.7) * 43758.5453) % 1; Rz = lambda a: Matrix.Rotation(a, 4, "Z"); Ry = lambda a: Matrix.Rotation(a, 4, "Y"); Rx = lambda a: Matrix.Rotation(a, 4, "X"); Tr = lambda x, y, z: Matrix.Translation((x, y, z))
L = []
def put(o, at=Matrix()): o = K.real(o) if o.modifiers else o; o.data.transform(at); L.append(o); return o
def measured(o, f):
    a = o.data.attributes.get("m") or o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER")
    for p in o.data.polygons:
        for li in p.loop_indices: a.data[li].vector = f(o.data.vertices[o.data.loops[li].vertex_index].co, p)
    return o
def arc(P, n=24):
    P = [Vector(p) for p in P]; Q = []; m = len(P)
    for k in range(n + 1): t = k / n * (m - 1); i = min(m - 2, int(t)); t -= i; a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(m - 1, i + 2)]; Q.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return Q
def pipe(name, P, rad, mat, n=12, flat=1.0, up=(0, 0, 1)):
    V, F = [], []; m = len(P); up = Vector(up)
    for i, p in enumerate(P):
        d = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized(); u = d.cross(up).normalized() if abs(d.dot(up)) < .98 else Vector((1, 0, 0)); v = u.cross(d); r = rad(i / (m - 1)); V += [p + u * math.cos(2 * PI * k / n) * r + v * math.sin(2 * PI * k / n) * r * flat for k in range(n)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)] + [tuple(range(n)), tuple(range((m - 1) * n, m * n))]; o = K.mesh(name, V, F, mat); K.fix(o); o.data.shade_smooth(); return o
# ---- what they are made of ----
def edge(g, r, a=.02, b=.3): return g.ramp(g.inv(g.n("VectorMath", {0: g.nrm, 1: g.n("Bevel", {"Radius": r}, samples=4).outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), a, b)
def iron(name, col=(.030, .028, .027), rust=.4, rough=.55, pit=.0004, size=1.0, runs=0.0):
    g = G(name); fine, mid, big = g.noise(.002 * size, 3, seed=2), g.noise(.014 * size, 5, seed=3), g.noise(.08 * size, 4, seed=5); e = edge(g, .003 * size); c = g.mix(fine, tuple(k * .7 for k in col) + (1,), tuple(k * 1.5 for k in col) + (1,)); ru = g.ramp(g.add(g.mul(mid, .7), g.mul(big, .5)), .70 - .40 * rust, 1.02 - .35 * rust); c = g.mix(g.mul(ru, .9), c, g.mix(fine, (.085, .032, .014, 1), (.27, .115, .045, 1))); c = g.mix(g.mul(e, .5), c, (.17, .16, .15, 1)); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.03), .65))), "MULTIPLY")
    return g.done(c, g.add(rough, g.mul(ru, .3), g.mul(e, -.15)), g.add(g.mul(fine, pit), g.mul(mid, pit * 1.6)))
def timber(name, scan="rough_wood", tint=(1, 1, 1), val=1.4, sat=.7, along=1.0, deep=.0022, soil=None, green=.3, old=.4, kind=None):
    """Sawn or shaped wood by its own measures m = (across, along, which) in metres."""
    g = G(name); m = g.attr("m"); w = K.scan(scan, "4k"); P = g.n("CombineXYZ", {0: g.add(g.mul(m[0], 1.0), g.mul(m[2], .37)), 1: g.add(g.mul(m[1], 1.0), g.mul(m[2], .61))}).outputs[0]; big, mid, fine = g.noise(.22, 4, seed=1), g.noise(.03, 5, seed=2), g.noise(.0025, 3, seed=4); H = g.img(w["h"], P); z = g.sep(g.pos)[2]; e = edge(g, .004)
    c = g.mix(1.0, g.n("HueSaturation", {"Color": g.img(w["c"], P), "Saturation": sat, "Value": val}).outputs[0], (*tint, 1), "MULTIPLY"); c = g.mix(1.0, c, g.grey(g.add(.72, g.mul(g.math("FRACT", g.mul(m[2], 7.31)), .5))), "MULTIPLY"); c = g.mix(g.mul(g.ramp(mid, .45, .7), old), c, g.mix(1.0, c, (.45, .43, .40, 1), "MULTIPLY")); c = g.mix(g.mul(e, .35), c, (.36, .32, .27, 1)); h = g.mul(H, deep)
    if kind == "stave": # swollen with rain: black at the hoops, a pale tide line, green from there down on the shaded side, tears of rust under every hoop
        zz = g.math("SUBTRACT", z, .05); tide = g.add(zz, g.mul(g.math("SUBTRACT", mid, .5), .04)); wet = g.ramp(tide, .60, .52); c = g.mix(g.mul(wet, .62), c, g.mix(1.0, c, (.42, .36, .30, 1), "MULTIPLY")); line = g.mul(g.ramp(tide, .56, .575), g.ramp(tide, .605, .585)); c = g.mix(g.mul(line, .55), c, (.42, .40, .34, 1))
        tears = 0.0
        for y0 in (.024, .127, .252, .592, .717, .815): d = g.math("SUBTRACT", y0 - .014, zz); t = g.mul(g.ramp(d, .0, .004), g.ramp(d, .13, .01), g.ramp(g.noise(.008, 4, (1, 1, .05), seed=9), .45, .68)); tears = g.math("MAXIMUM", tears, t)
        c = g.mix(g.mul(tears, .75), c, (.10, .042, .018, 1)); al = g.mul(g.ramp(g.add(g.mul(g.noise(.06, 5, (1, 1, .5), seed=12), 1.0), g.mul(g.math("SUBTRACT", .40, zz), .55), g.mul(g.sep(g.nrm)[0], .10)), .56, .72), wet); c = g.mix(g.mul(al, .85), c, g.mix(fine, (.035, .055, .016, 1), (.12, .16, .05, 1))); h = g.add(h, g.mul(al, fine, .0015))
    elif green: mo = g.ramp(g.add(g.noise(.05, 5, seed=12), g.mul(g.sep(g.nrm)[2], .08), green * .3), .66, .74); c = g.mix(g.mul(mo, .8), c, g.mix(fine, (.04, .055, .018, 1), (.14, .17, .06, 1))); h = g.add(h, g.mul(mo, fine, .002))
    if soil is not None: c = g.mix(g.mul(g.ramp(g.add(z, g.mul(mid, .08)), soil + .06, soil - .02), .8), c, (.06, .048, .036, 1))
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.035), .72))), "MULTIPLY"); return g.done(c, .88, h)
def hickory(name="hickory"):
    g = G(name); m = g.attr("m"); w = K.scan("ash_veneer"); P = g.n("CombineXYZ", {0: g.mul(m[1], 2.0), 1: g.mul(m[0], .6)}).outputs[0]; mid = g.noise(.13, 6, seed=3); fine = g.noise(.003, 3, seed=5); c = g.mix(1.0, g.img(w["c"], P), (.66, .50, .34, 1), "MULTIPLY"); c = g.mix(g.ramp(mid, .36, .86), c, g.mix(1.0, c, (.50, .44, .38, 1), "MULTIPLY")); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.03), .7))), "MULTIPLY"); return g.done(c, g.add(.45, g.mul(mid, .25)), g.mul(fine, .0004))
def painted(name, coat, wear=.5, under=(.30, .13, .05), size=1.0, soil=None):
    """Old paint on steel or wood: faded above, let go at edges and in blisters, primer round the bare place, rust running from it."""
    g = G(name); fine, mid, big = g.noise(.002, 3, seed=2), g.noise(.012 * size, 5, seed=3), g.noise(.09 * size, 4, seed=5); e = edge(g, .004); v = g.add(g.mul(e, .5), g.mul(mid, .5), g.mul(big, .35), g.mul(fine, .08)); lim = .84 - .25 * wear; off = g.ramp(v, lim, lim + .02); pr = g.ramp(v, lim - .035, lim - .02); c = g.mix(g.mul(big, .6), (*coat, 1), tuple(k * .55 + .06 for k in coat) + (1,)); run = g.mul(g.ramp(g.noise(.012, 4, (1, 1, .06), seed=8), .56, .74), g.ramp(big, .4, .6)); c = g.mix(g.mul(run, .65), c, (.13, .055, .022, 1)); c = g.mix(pr, c, (.24, .10, .06, 1)); c = g.mix(off, c, g.mix(fine, tuple(k * .5 for k in under) + (1,), (*under, 1)))
    if soil is not None: c = g.mix(g.mul(g.ramp(g.add(g.sep(g.pos)[2], g.mul(mid, .08)), soil + .06, soil - .02), .8), c, (.06, .048, .036, 1))
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.04), .65))), "MULTIPLY"); return g.done(c, g.add(.42, g.mul(big, .2), g.mul(off, .35)), g.add(g.mul(off, -.0005), g.mul(fine, off, .0005)))
def rubber():
    g = G("rubber"); fine, mid = g.noise(.002, 3, seed=2), g.noise(.03, 5, seed=3); c = g.mix(mid, (.022, .021, .020, 1), (.060, .056, .051, 1)); c = g.mix(g.mul(g.ramp(mid, .5, .7), g.ramp(g.sep(g.nrm)[2], -.2, .6), .6), c, (.10, .11, .06, 1)); cr = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 140.0}, feature="DISTANCE_TO_EDGE").outputs[0]; k = g.ramp(cr, .06, .01); c = g.mix(g.mul(k, .6), c, (.01, .01, .009, 1)); c = g.mix(g.mul(g.ramp(g.add(g.sep(g.pos)[2], g.mul(mid, .06)), .12, .02), .8), c, (.07, .055, .04, 1)); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.04), .7))), "MULTIPLY"); return g.done(c, .82, g.add(g.mul(k, -.0008), g.mul(fine, .0003)))
steel, black, wire = iron("steel", (.085, .080, .075), .35, .40, .0003), iron("black", (.032, .029, .027), .62, .6, .0006, 1.5), iron("wire", (.05, .047, .044), .5, .5, .0002); hk = hickory()
def axehead(k=1.0):
    V, F = [], []; prof = [(.000, .0005, .060), (.014, .0040, .0585), (.050, .0095, .049), (.090, .0140, .041), (.112, .0190, .0400), (.142, .0200, .0395), (.166, .0170, .0360), (.172, .0145, .0335)]; n = 20
    for h, t, w in prof:
        for q in range(n): a = 2 * PI * q / n; c, s = math.cos(a), math.sin(a); V.append((math.copysign(abs(c) ** .42, c) * w * k + .008 * (h / .1), math.copysign(abs(s) ** .42, s) * t, (h + .005 * abs(c) ** 4 * (h < .02)) * k))
    q = len(prof); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(q - 1) for j in range(n)] + [tuple(range(n)), tuple(range((q - 1) * n, q * n))]; o = K.mesh("axehead", V, F, steel); K.fix(o); o.data.shade_smooth(); return o
want = lambda k: not ONLY or k in ONLY
# ---- the chopping block (page -5.6, -1.8), its top cut and bitten all over ----
if want("block"):
    BX, BY, R0 = -5.6, 1.8, .32; bark = TR.bark("bbark", "pine_bark", R0, 1.0, .42, (1, .95, .86), .25, .013, .06); top = TR.sawn("btop", .82, .02, .25); o = TR.trunk("block", .53, R0, 4.3, (bark, top), "pine_bark", Tr(BX, BY, .235) @ Ry(-PI / 2), na=132, step=.018, bend=.004, thick=.017, bare=-.12, moss=-.12, checks=3, strips=6, block=99)
    for v in o.data.vertices: # (it stands on the roots' flare, and is sunk a little where wood is set on it)
        x, y, z = v.co.x - BX, v.co.y - BY, v.co.z; a = math.atan2(y, x); f = 1 + .13 * max(0, 1 - z / .22) ** 2 * (.6 + .5 * math.sin(a * 4 + .7)); v.co.x, v.co.y = BX + x * f, BY + y * f
        if z > .46: v.co.z -= .016 * math.exp(-((x - .05) ** 2 + (y - .03) ** 2) / .022)
    # the axe's cuts, in the top's own stuff
    t = top.node_tree; b = t.nodes["Principled BSDF"]; g = G.__new__(G); g.m, g.t = top, t; pos = t.nodes.new("ShaderNodeNewGeometry").outputs["Position"]; p = g.sep(pos); g.pos = pos; cut = 0.0
    for i in range(26):
        a = PI * h1(i + 3) * .9 + (.4 if i % 3 else 1.6); cx, cy = BX + (h1(i + 20) - .5) * .42, BY + (h1(i + 40) - .5) * .42; l = .035 + .035 * h1(i + 60); dx, dy = g.math("SUBTRACT", p[0], cx), g.math("SUBTRACT", p[1], cy); u = g.add(g.mul(dx, math.cos(a)), g.mul(dy, math.sin(a))); v = g.math("ABSOLUTE", g.add(g.mul(dx, -math.sin(a)), g.mul(dy, math.cos(a)))); w = .0022 + .0016 * h1(i + 80); cut = g.math("MAXIMUM", cut, g.mul(g.ramp(v, w, w * .2), g.ramp(g.math("ABSOLUTE", u), l, l * .8)))
    old = b.inputs["Base Color"].links[0].from_socket; up = g.ramp(p[2], .44, .47); cut = g.mul(cut, up); t.links.new(g.mix(g.mul(cut, .45), old, (.05, .035, .024, 1)), b.inputs["Base Color"]); bump = [n for n in t.nodes if n.type == "BUMP"][0]; hh = bump.inputs["Height"].links[0].from_socket; t.links.new(g.add(hh, g.mul(cut, -.012)), bump.inputs["Height"]); L.append(o)
    at = Tr(-5.575, 1.83, .455) @ Rz(.55) @ Ry(math.radians(-36)); put(axehead(1.0), at)
    helve = arc([(-.05, 0, .127), (.05, 0, .128), (.16, 0, .126), (.32, 0, .117), (.48, 0, .114), (.62, 0, .124), (.71, 0, .142), (.745, 0, .140)], 44); o = pipe("helve", helve, lambda t: (.0135 + .0025 * math.sin(t * PI * 1.1) + .006 * max(0, t - .88) / .12) * (1 if t < .985 else .8), hk, 16, 1.7); measured(o, lambda v, p: (math.atan2(v.y, v.z - .12) / 6.28, v.x, 0)); put(o, at)
    wood = (TR.bark("sbark", "pine_bark", .085, 1.15, .6, (1, .95, .88), .2, .007, .03), TR.riven(), TR.sawn("sends", 1.0, .0, .08))
    for i, (a, d, ry, l, r, a0, wd) in enumerate(((.4, .62, .7, .36, .095, 0, PI * .5), (1.7, .72, 2.1, .38, .10, .1, PI * .62), (2.9, .60, -.4, .33, .085, 0, PI * .45), (4.6, .80, 1.2, .37, .10, -.05, PI * .52), (5.3, .56, .2, .32, .08, .05, PI * .55), (4.95, .95, 2.4, .35, .09, 0, PI * .5))): L.append(TR.splitwood(l, r, a0, wd, i * 3.1 + 60, wood, Tr(BX + math.cos(a) * d, BY + math.sin(a) * d, .008) @ Rz(ry), nx=20))
    # chips: flakes with a thick end and a feathered one
    pale = TR.riven(); pale.name = "chips"; F_ = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]; V, F = [], []
    for i in range(110):
        a, d = h1(i) * 6.28, R0 + .05 + .85 * h1(i + 200) ** 1.8; l, w, t = .014 + .045 * h1(i + 300) ** 1.5, .006 + .016 * h1(i + 400), .0015 + .005 * h1(i + 500); m = Tr(BX + math.cos(a) * d, BY + math.sin(a) * d, .004 + t * .5) @ Rz(h1(i + 600) * 6.28) @ Ry((h1(i + 700) - .5) * .5) @ Rx((h1(i + 800) - .5) * .6); n = len(V); V += [m @ Vector(p) for p in ((-l, -w, t), (l, -w * .5, t * .2), (l * .8, w * .7, t * .25), (-l * .9, w, t), (-l, -w, -t * .3), (l, -w * .5, -t * .2), (l * .8, w * .7, -t * .2), (-l * .9, w, -t * .3))]; F += [tuple(q + n for q in f) for f in F_]
    o = K.mesh("chips", V, F, pale); K.fix(o); measured(o, lambda v, p: (v.x * .4, v.y * .4, 1)); L.append(o)
# ---- the rain barrel (page 3.95, .05, -1.72): swollen staves, hoops, a tap ----
if want("barrel"):
    BX, BY, BZ, H0, NS = 3.95, 1.72, .05, .84, 24; rad = lambda h: .283 + .052 * (1 - (2 * h / H0 - 1) ** 2); at = Tr(BX, BY, BZ); st = timber("stave", tint=(1.0, .72, .47), val=1.15, sat=1.0, deep=.0026, kind="stave"); ws = [.75 + .5 * h1(k * 2.3 + 1) for k in range(NS)]; tot = sum(ws); a0 = 0
    for k in range(NS):
        wd = ws[k] / tot * 2 * PI; am = a0 + wd / 2; a0 += wd; out = (h1(k + 7) - .5) * .004; V, F, M = [], [], []; q = [(-.500, -1.0), (-.497, -.05), (-.44, .035), (-.2, .075), (0, .085), (.2, .075), (.44, .035), (.497, -.05), (.500, -1.0)]; n = 22; m = len(q); topz = H0 - .009 * h1(k + 30); low = .004 * h1(k + 31)
        for i in range(n + 1):
            h = low + (topz - low) * i / n; notch = h1(k + 50) < .3 and i == n
            for s, o_ in q: a = am + s * wd; r = rad(h) + out + .022 * o_ + .0012 * N3.noise(Vector((h * 9, k, s * 2))); V.append((math.cos(a) * r, math.sin(a) * r, h - (.006 * N3.noise(Vector((s * 7, k, 3))) if i == n else 0))); M.append((s * wd * .3, h, k + .5))
        F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n) for j in range(m - 1)] + [tuple(n * m + j for j in range(m))] + [((n - 1) * m, n * m, n * m + m - 1, (n - 1) * m + m - 1)]; o = K.mesh("stave", V, F, st); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([M[l.vertex_index] for l in o.data.loops], np.float32).ravel()); K.fix(o); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.9); put(o, at)
    hd = timber("head", tint=(1.0, .80, .58), val=1.3, sat=.85, deep=.0024, green=.55)
    for k in range(6): # its lid of six boards, a gap where the pipe lets the rain in, a wet ring
        r = .262; u0, u1 = (k - 3) * .0874 + .0012, (k - 2) * .0874 - .0012; w = lambda t: math.sqrt(max(0, r * r - t * t)); N_ = 8; P = [(w(u0 + (u1 - u0) * i / N_), u0 + (u1 - u0) * i / N_) for i in range(N_ + 1)] + [(-w(u1 - (u1 - u0) * i / N_), u1 - (u1 - u0) * i / N_) for i in range(N_ + 1)]; P = [p for i, p in enumerate(P) if math.dist(p, P[i - 1]) > .002]; dz = (h1(k) - .5) * .004; o = K.mesh("lid", [(x, y, .806 + dz) for x, y in P] + [(x, y, .786) for x, y in P], [tuple(range(len(P)))] + [(i, (i + 1) % len(P), len(P) + (i + 1) % len(P), len(P) + i) for i in range(len(P))], hd); K.fix(o); K.mod(o, "BEVEL", width=.0025, segments=2, limit_method="ANGLE"); o = K.real(o); measured(o, lambda v, p, k=k: (v.y, v.x + .3, k + 20)); put(o, at)
    for i, (yy, w) in enumerate(((.024, .040), (.127, .030), (.252, .030), (.592, .030), (.717, .030), (.815, .040))): # hoops: flat bar, lapped and riveted, driven on a little askew
        V, F = [], []; n = 96; pr = [(-w / 2, -.001), (-w / 2, .0022), (-w / 2 + .0015, .0032), (w / 2 - .0015, .0032), (w / 2, .0022), (w / 2, -.001)]; m = len(pr); tl = (h1(i) - .5) * .02
        for j in range(n): a = 2 * PI * j / n; V += [((rad(yy + h) + o_ + .0022) * math.cos(a), (rad(yy + h) + o_ + .0022) * math.sin(a), yy + h + tl * math.cos(a + i)) for h, o_ in pr]
        F = [(j * m + q, ((j + 1) % n) * m + q, ((j + 1) % n) * m + q + 1, j * m + q + 1) for j in range(n) for q in range(m - 1)]; o = K.mesh("hoop", V, F, black); K.fix(o); o.data.shade_smooth(); put(o, at); a = -PI / 2 + .7 - i * .5
        for q in range(-5, 6): # (the lap)
            pass
        V = [Vector(((rad(yy + h) + o_) * math.cos(a + d), (rad(yy + h) + o_) * math.sin(a + d), yy + h + tl * math.cos(a + d + i))) for d in np.linspace(-.12, .12, 9) for h, o_ in ((-w / 2, .004), (-w / 2 + .001, .0085), (w / 2 - .001, .0085), (w / 2, .004))]; F = [(j * 4 + q, (j + 1) * 4 + q, (j + 1) * 4 + q + 1, j * 4 + q + 1) for j in range(8) for q in range(3)] + [(0, 1, 2, 3), (35, 34, 33, 32)]; o = K.mesh("lap", V, F, black); K.fix(o); o.data.shade_flat(); put(o, at)
        for d in (-.06, .06): aa = a + d; p = Vector(((rad(yy) + .008) * math.cos(aa), (rad(yy) + .008) * math.sin(aa), yy + tl * math.cos(aa + i))); put(lathe("rivet", [(.0058, 0), (.0054, .0018), (.0032, .0036), (0, .0042)], black, 12, "z"), at @ Tr(*p) @ Vector((math.cos(aa), math.sin(aa), 0)).to_track_quat("Z", "Y").to_matrix().to_4x4())
    ta = -PI / 2 + .20; h = .135 + .05; brass = iron("brass", (.17, .115, .045), .12, .35, .0002); base = at @ Tr((rad(h) - .004) * math.cos(ta), (rad(h) - .004) * math.sin(ta), h) @ Rz(ta) # the tap: +x out of the barrel
    put(lathe("flange", [(0, -.002), (.021, -.002), (.0215, .006), (.0165, .009), (.0115, .011), (.0105, .034), (.0150, .036), (.0155, .050), (.0118, .053), (.0108, .066)], brass, 28, "x"), base); put(pipe("spout", arc([(.060, 0, 0), (.080, 0, -.001), (.092, 0, -.010), (.095, 0, -.026), (.095, 0, -.038)], 18), lambda t: .0112 - .0012 * t + .0016 * (t > .93), brass, 18), base); put(lathe("stem", [(.0085, .012), (.0085, .024), (.0055, .026), (.005, .040), (0, .041)], brass, 18, "z", (.043, 0, 0)), base); put(pipe("wing", arc([(.043, -.026, .043), (.043, -.012, .0385), (.043, 0, .037), (.043, .012, .0385), (.043, .026, .043)], 14), lambda t: .0044 + .002 * abs(t - .5), brass, 12, .7), base)
# ---- on the wall by the woodpile and the porch: a bow saw; a nest box ----
WX = -4.555 # (the outside of the logs on the west side)
if want("saw"):
    at = Tr(float(os.environ.get("SAWX", WX)), 6.72, 1.50) @ Rz(-PI / 2) @ Rx(0) # (its own frame: x along, z up, -y out of the wall)
    red = painted("sawred", (.24, .040, .022), 1.0); put(pipe("bow", arc([(-.37, -.02, -.10), (-.385, -.02, -.02), (-.33, -.02, .075), (-.16, -.02, .125), (.08, -.02, .118), (.29, -.02, .055), (.375, -.02, -.03), (.375, -.02, -.10)], 56), lambda t: .0115, red, 14), at); n = 96; V = []
    for i in range(n): x = -.375 + .75 * i / (n - 1); V += [(x, -.0205, -.078), (x, -.0205, -.100 - (.0055 if i % 2 else 0) - (.003 if i % 8 == 1 else 0)), (x, -.0195, -.078), (x, -.0195, -.100 - (.0055 if i % 2 else 0) - (.003 if i % 8 == 1 else 0))]
    F = [f for i in range(n - 1) for f in ((i * 4, i * 4 + 1, i * 4 + 5, i * 4 + 4), (i * 4 + 2, i * 4 + 6, i * 4 + 7, i * 4 + 3), (i * 4, i * 4 + 4, i * 4 + 6, i * 4 + 2))]; o = K.mesh("blade", V, F, steel); K.fix(o); put(o, at)
    for x in (-.366, .366): put(lathe("bolt", [(0, -.036), (.006, -.035), (.007, -.030), (.007, -.010)], steel, 12, "y", (x, 0, -.087)), at)
    for x in (-.17, .19): put(pipe("nail", arc([(x, .03, .105), (x, -.02, .100), (x, -.045, .102), (x, -.052, .112)], 10), lambda t: .0032, black, 8), at)
if want("nest"):
    at = Tr(float(os.environ.get("NESTX", WX)), 2.50, 2.18) @ Rz(-PI / 2); bw = timber("nestwood", tint=(1, .93, .84), val=1.45, sat=.6, green=.5, deep=.002); d, w, h = .15, .075, .24
    def board(x0, x1, y0, y1, z0, z1, k, m4=Matrix(), al=2):
        o = K.real(box("b", x0, x1, y0, y1, z0, z1, bw, .003, 2)); measured(o, lambda v, p: ((v.x + v.y) if al == 2 else v.z + v.y, v.z if al == 2 else v.x, k)); put(o, at @ m4)
    board(-w, w, -d + .014, -d + .032, 0, h - .01, 41); board(-w - .018, -w, -d + .012, 0, 0, h + .005, 42); board(w, w + .018, -d + .012, 0, 0, h + .005, 43); board(-w, w, -.018, 0, -.07, h + .07, 44); board(-w, w, -d + .032, -.018, .006, .022, 45); board(-w - .035, w + .035, -d - .035, .012, 0, .018, 46, Tr(0, 0, h + .012) @ Rx(.20), 1)
    hole = G("hole"); hole = hole.done((.006, .005, .004, 1), .95); put(lathe("hole", [(0, 0), (.0165, 0)], hole, 28, "y"), at @ Tr(0, -d + .0136, .165)); put(lathe("lipring", [(.0165, .001), (.0195, -.0012), (.0225, -.0005), (.024, .001)], bw, 28, "y"), at @ Tr(0, -d + .0140, .165)); measured(L[-1], lambda v, p: (v.x, v.z, 47)); put(tube("perch", [(0, -d + .02, .105), (0, -d - .045, .108)], .0042, hk, 10), at); measured(L[-1], lambda v, p: (0, v.x, 0))
    for x, z in ((-.06, .02), (.06, .02), (-.06, .21), (.06, .21)): put(lathe("nail", [(.0032, 0), (.003, .001), (0, .0014)], black, 8, "y", (0, 0, 0)), at @ Tr(x, -d + .014, z) @ Rx(PI))
# ---- the spade, leaning by the pile (page -5.02, -5.42) ----
if want("spade"):
    at = Tr(-5.48, 5.46, .02) @ Rx(-.15) @ Rz(.1); n, m = 14, 16; V = []
    for s in (1, 0):
        for j in range(m + 1):
            z = -.05 + .33 * j / m; hw = .098 * (1 - .10 * (1 - j / m)) * (1 if j > 1 else (.90 if j == 0 else .97))
            for i in range(n + 1): u = i / n * 2 - 1; V.append((u * hw, -.020 * (1 - u * u) + .012 * math.exp(-(u / .16) ** 2) * (j / m) ** 1.3 * -1 - (.0022 if s else 0) + .03 * (1 - j / m) ** 2, z + (.012 * N3.noise(Vector((u * 3, 1, 1))) - .012 * (1 - u * u) if j == 0 else 0)))
    q = (n + 1) * (m + 1); F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; F += [tuple(q + e for e in f[::-1]) for f in F]; rim = [i for i in range(n + 1)] + [(j + 1) * (n + 1) - 1 for j in range(1, m + 1)] + [m * (n + 1) + i for i in range(n - 1, -1, -1)] + [j * (n + 1) for j in range(m - 1, 0, -1)]; F += [(rim[i], rim[(i + 1) % len(rim)], q + rim[(i + 1) % len(rim)], q + rim[i]) for i in range(len(rim))]; o = K.mesh("spadeblade", V, F, iron("spade", (.075, .068, .062), .7, .45, .0005, 2)); K.fix(o); o.data.shade_smooth(); put(o, at)
    put(pipe("socket", arc([(0, -.035, .16), (0, -.030, .24), (0, -.012, .33), (0, .0, .44), (0, .002, .52)], 20), lambda t: .012 + .0085 * min(1, t * 1.6), L[-1].data.materials[0], 16), at); o = pipe("shaft", arc([(0, .002, .50), (0, .004, .75), (0, .000, .98), (0, .002, 1.12)], 30), lambda t: .0178 - .002 * math.sin(t * PI), hk, 16); measured(o, lambda v, p: (math.atan2(v.y, v.x) / 6.28, v.z, 0)); put(o, at); o = pipe("grip", arc([(-.068, 0, 1.128), (-.03, 0, 1.131), (0, 0, 1.132), (.03, 0, 1.131), (.068, 0, 1.128)], 16), lambda t: .0155 + .003 * math.sin(t * PI), hk, 14, 1.15); measured(o, lambda v, p: (math.atan2(v.y, v.z - 1.13) / 6.28, v.x, 0)); put(o, at)
    for z, y in ((.47, -.021), (.40, -.026)): put(lathe("rivet", [(.005, 0), (.0045, .0016), (0, .003)], steel, 10, "y"), at @ Tr(0, y, z) @ Rx(PI))
# ---- the fuel can (page 6.42, -.62) and the tyre against the wall (5.16, -3.5) ----
if want("can"):
    at = Tr(6.42, .62, 0) @ Rz(.5); pt = painted("olive", (.060, .072, .034), 1.05, soil=.0); V, F = [], []; ring = []; hx, hy, rc = .172, .082, .028 # (pressed sheet: round every way, an X in its sides, dents)
    for cx, cy, a0 in ((hx - rc, -hy + rc, -PI / 2), (hx - rc, hy - rc, 0), (-hx + rc, hy - rc, PI / 2), (-hx + rc, -hy + rc, PI)):
        ring += [(cx + rc * math.cos(a0 + PI / 2 * k / 6), cy + rc * math.sin(a0 + PI / 2 * k / 6)) for k in range(7)]; n1 = 26 if abs(cy) > 0 and cx * (1 if a0 in (0,) else -1 if a0 == PI else 0) else 6
        e = ring[-1]; nxt = {(-PI / 2): (hx, hy - rc), 0: (-hx + rc, hy), PI / 2: (-hx, -hy + rc), PI: (hx - rc, -hy)}[a0]; n1 = 26 if a0 in (0, PI) else 8; ring += [(e[0] + (nxt[0] - e[0]) * k / n1, e[1] + (nxt[1] - e[1]) * k / n1) for k in range(1, n1)]
    nr = len(ring); zs = [(.006 + .024 * (1 - math.cos(PI / 2 * k / 5)), .024 * (1 - math.sin(PI / 2 * k / 5))) for k in range(6)] + [(.03 + .37 * k / 30, 0) for k in range(1, 30)] + [(.40 + .024 * math.sin(PI / 2 * k / 5), .024 * (1 - math.cos(PI / 2 * k / 5))) for k in range(6)]
    for z, d in zs:
        for x, y in ring:
            fx, fy = (hx - d) / hx, (hy - d) / hy; q = Vector((x * fx, y * fy, z))
            if abs(y) > .078: u, w = x / .125, (z - .215) / .145; dd = min(abs(u - w), abs(u + w)) if max(abs(u), abs(w)) < 1.1 else 9; q.y -= math.copysign(.0085 * math.exp(-(dd / .13) ** 2) + (.012 * math.exp(-((x - .08) ** 2 + (z - .12) ** 2) / .0012) if y < 0 else 0), y)
            V.append(q)
    F = [(i * nr + k, i * nr + (k + 1) % nr, (i + 1) * nr + (k + 1) % nr, (i + 1) * nr + k) for i in range(len(zs) - 1) for k in range(nr)] + [tuple(range(nr)), tuple(range((len(zs) - 1) * nr, len(zs) * nr))]; o = K.mesh("can", V, F, pt); K.fix(o)
    o.data.shade_smooth(); put(o, at); put(K.real(box("seam", -.175, .175, -.0035, .0035, .004, .428, pt, .002, 1)), at)
    for y in (-.045, 0, .045): put(pipe("handle", arc([(-.10, y, .420), (-.085, y, .452), (-.05, y, .462), (.0, y, .464), (.035, y, .455), (.05, y, .420)], 16), lambda t: .0088, pt, 10), at)
    put(lathe("neck", [(.030, .0), (.030, .030), (.034, .032), (.035, .046), (.030, .050), (0, .051)], pt, 24, "z"), at @ Tr(.125, 0, .402) @ Ry(.5)); put(pipe("clasp", arc([(.165, -.03, .425), (.172, 0, .462), (.165, .03, .425)], 12), lambda t: .003, wire, 8), at)
if want("tyre"):
    at = Tr(4.90, 3.5, .322) @ Rz(PI / 2) @ Rx(-.30); nu = 180; half = [(.198, .054), (.200, .064), (.208, .068), (.214, .066), (.222, .073), (.226, .0765), (.230, .0755), (.250, .0845), (.268, .0875), (.271, .0895), (.275, .0875), (.294, .0835), (.308, .0765), (.316, .068), (.3215, .056), (.3235, .034), (.3150, .032), (.3150, .024), (.3245, .022), (.3255, .006), (.3165, .004)] # (radius, along the axle: bead, ribs, wall, shoulder, two grooves)
    prof = half + [(r, -y) for r, y in half[::-1]] + [(.192, -.050), (.205, -.056), (.250, -.074), (.295, -.066), (.308, -.030), (.308, .030), (.295, .066), (.250, .074), (.205, .056), (.192, .050)]; nv = len(prof); V = [] # (its axle along y; hollow)
    for i in range(nu):
        a = 2 * PI * i / nu; sag = 1 - .035 * math.exp(-((a - 1.5 * PI) / .28) ** 2)
        for j, (r, y) in enumerate(prof):
            if j < 2 * len(half):
                e = abs(y); left = (i + (2 if y > 0 else 0)) % 5
                if r > .300 and e > .034: r -= .0075 * (left == 0) * min(1, (r - .300) / .012) # (blocks at the shoulder, worn round)
                elif r > .32: r -= .0035 * (left == 2)
                y *= 1 + .012 * math.sin(a * 2 + 1)
            V.append((r * math.cos(a), y, r * math.sin(a) * (sag if math.sin(a) < 0 else 1)))
    F = [(i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv) for i in range(nu) for j in range(nv)]; o = K.mesh("tyre", V, F, rubber()); K.fix(o); o.data.shade_smooth(); put(o, at)
# ---- a zinc pail on the porch (page -3.86, -1.86), what rained into it frozen ----
if want("bucket"):
    at = Tr(-3.86, 1.86, .1) @ Rz(.5); zinc = iron("zinc", (.150, .155, .158), .30, .52, .0002, 1.6); wall = lambda z: .102 + .150 * z; prof = [(0, .010), (.094, .010), (.099, .002), (.103, .000), (.105, .004), (.1045, .014)]
    prof += [(wall(z) + .0035 * sum(math.exp(-((z - q) / .0045) ** 2) for q in (.075, .085, .200)), z) for z in np.linspace(.018, .252, 60)] + [(wall(.258) + .0052 * math.cos(q), .262 + .0052 * math.sin(q)) for q in np.linspace(-1.2, 3.6, 12)] + [(wall(z) - .0016, z) for z in np.linspace(.250, .020, 12)] + [(0, .016)]
    o = lathe("pail", prof, zinc, 84, "z"); K.fix(o)
    for v in o.data.vertices: # (dented by years of use, never quite round)
        r = math.hypot(v.co.x, v.co.y)
        if r > .05: w = math.atan2(v.co.y, v.co.x); k = 1 + .012 * math.cos(2 * w + .6) * v.co.z / .26 - .075 * math.exp(-((w + 1.15) / .17) ** 2 - ((v.co.z - .13) / .034) ** 2) - .05 * math.exp(-((w + 2.3) / .13) ** 2 - ((v.co.z - .045) / .022) ** 2) - .035 * math.exp(-((w - .3) / .2) ** 2 - ((v.co.z - .262) / .03) ** 2); v.co.x *= k; v.co.y *= k
    put(o, at); seam = [Vector((-(wall(z) + .0012), 0, z)) for z in np.linspace(.016, .254, 16)]; put(pipe("seam", seam, lambda t: .0026, zinc, 8), at)
    ice = G("ice"); mi, fi = ice.noise(.05, 5, seed=2), ice.noise(.006, 3, seed=4); c = ice.mix(mi, (.020, .024, .026, 1), (.085, .10, .108, 1)); cr = ice.n("TexVoronoi", {"Vector": ice.n("VectorMath", {0: ice.pos, 1: ice.n("VectorMath", {0: ice.n("TexNoise", {"Vector": ice.pos, "Scale": 22.0}).outputs[1], 1: (.05, .05, .05)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0], "Scale": 7.0}, feature="DISTANCE_TO_EDGE").outputs[0]; c = ice.mix(ice.mul(ice.ramp(cr, .014, .0), ice.ramp(mi, .35, .7), .6), c, (.34, .37, .38, 1)); put(lathe("ice", [(0, .192), (.06, .1915), (.115, .190), (wall(.189) - .001, .188)], ice.done(c, .16, ice.mul(fi, .0004)), 48, "z"), at)
    for sg in (-1, 1): # the ears and the bail, fallen to one side, its wooden grip
        put(K.real(box("ear", -.017, .017, -.0022, .0022, .222, .272, zinc, .0018, 2)), at @ Rz(PI / 2 * sg - PI / 2 * 0) @ Tr(0, -wall(.247) - .0035, .247) @ Rx(.149) @ Tr(0, 0, -.247))
        put(lathe("rivet", [(.0052, 0), (.0046, .0018), (0, .0032)], zinc, 10, "y"), at @ Rz(PI / 2 * sg) @ Tr(0, -wall(.236) - .0060, .236) @ Rx(PI))
    ra = wall(.258) + .010; bail = arc([(ra - .012, 0, .262), (ra + .006, 0, .262), (ra + .004, -.018, .268), (ra - .030, -.092, .278), (.055, -.165, .284), (0, -.178, .285), (-.055, -.165, .284), (-ra + .030, -.092, .278), (-ra - .004, -.018, .268), (-ra - .006, 0, .262), (-ra + .012, 0, .262)], 64)
    fall = at @ Tr(0, 0, .262) @ Rx(.73) @ Tr(0, 0, -.262); put(pipe("bail", bail, lambda t: .0025, black, 10), fall); gw = timber("grip", tint=(1, .90, .78), val=1.1, sat=.7, green=.1, deep=.001); put(pipe("gripwood", arc([(.050, -.1665, .284), (.025, -.1755, .285), (0, -.178, .285), (-.025, -.1755, .285), (-.050, -.1665, .284)], 18), lambda t: .0105 + .0022 * math.sin(PI * t), gw, 18), fall)
# ---- the iron the porch bulb hangs from ----
if want("lamp"):
    P = lambda x, y, z: Vector((x, -z, y)); a = P(0, 2.75, -2.2); e = P(0, 2.30, -1.9); pts = arc([a, a + (e - a) * .3 + Vector((0, -.03, .02)), a + (e - a) * .65 + Vector((0, -.02, .03)), e], 24); put(pipe("arm", pts, lambda t: .009, black, 12)); cord = [p + Vector((.0125 * math.cos(i * 1.1), 0, .0125 * math.sin(i * 1.1))) for i, p in enumerate(pts)]; put(pipe("cord", arc(cord, 60), lambda t: .003, G("cord").done((.05, .045, .038, 1), .9), 8)); c = P(0, 2.235, -1.9); put(lathe("rose", [(.0245, 0), (.0345, .001), (.0345, .010), (.030, .030), (.0245, .055), (.024, .070), (.018, .082), (.008, .088), (0, .089)], black, 32, "z"), Tr(*c)); put(lathe("plate", [(.045, 0), (.045, .003), (.040, .008), (.018, .012), (0, .0125)], black, 28, "y"), Tr(a.x, a.y - .0, a.z) @ Rx(PI))
if SIZE == 0:
    from PIL import Image
    gm = G("clay"); gm = gm.done((.13, .10, .075, 1), .95); box("ground", -10, 9, -3, 9, -.1, 0, gm); wl = G("w"); wl = wl.done((.2, .17, .13, 1), .9); box("wall", -4.55, 4.55, 2.35, 9, 0, 2.6, wl)
    VW = dict(bucket=[((-3.55, 1.35, .75), (-3.86, 1.86, .24), 42), ((-4.1, 1.3, .42), (-3.86, 1.86, .24), 42)], block=[((-4.75, .75, 1.35), (-5.55, 1.75, .35), 42), ((-5.9, 1.15, .95), (-5.58, 1.8, .48), 45)], barrel=[((2.9, .15, 1.35), (3.95, 1.65, .5), 45), ((3.75, .85, .65), (3.95, 1.45, .3), 45)], saw=[((-5.6, 6.4, 1.6), (-4.6, 6.72, 1.52), 40)], nest=[((-5.4, 2.2, 1.8), (-4.6, 2.5, 2.25), 60)], spade=[((-5.0, 4.4, 1.2), (-5.48, 5.4, .5), 40)], can=[((5.8, -.3, .9), (6.4, .6, .2), 55)], tyre=[((6.1, 2.6, .9), (4.86, 3.5, .3), 55)], lamp=[((.5, 1.0, 2.0), (0, 2.05, 2.5), 50)])
    S = [v for k in (ONLY.split(",") if ONLY else VW) for v in VW[k]]; I = []
    for i, (e, a, l) in enumerate(S): f = f"{K.OUT}/yn{i}.png"; K.look(f, e, a, l, (560, 560), sun=(-.5, -.6, .7), samples=6); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (560 * min(4, len(I)), 560 * ((len(I) + 3) // 4))); [w.paste(q, (i % 4 * 560, i // 4 * 560)) for i, q in enumerate(I)]; w.save(K.OUT + "/yardnear.jpg", quality=88); sys.exit()
o = K.join("near", L, 42); o.name = o.data.name = "near"; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if max(v.co.z for v in f.verts) < -.004], context="FACES"); b.to_mesh(o.data); b.free()
def share(c, n):
    if n[2] < -.6 or c[2] < .006 and n[2] < 0: return .25
    if (Vector(c) - Vector((3.95, 1.72, c[2]))).length < .4: return .30 if c[1] > 1.86 else 1.0 # (its back stands to the wall)
    if abs(c[0] - 4.86) < .3 and abs(c[1] - 3.5) < .4: return .45
    return 1.0
K.layout(o, share, .0007, 66, SIZE); K.sheet(o, "yardnear", SIZE)
for k in ("m", "f", "isle"):
    if k in o.data.attributes: o.data.attributes.remove(o.data.attributes[k])
K.save("yardnear", [o], .18, .003); K.packs({"yardnear": (SIZE, 2816, 1280)}, (185, 200), (80, 90))
