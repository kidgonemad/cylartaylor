# What the kitchen and the hearth's things are made with (kitchen.py, mantel.py):
# timber by its own grain, glaze and enamel, old metal; shapes turned, bent and
# planed; what no eye reaches taken away; the unwrap. Scans: Poly Haven (CC0).
import kit as K, math, bpy, bmesh, random, os
import numpy as np
from mathutils import Vector, Matrix, noise
from kit import box, lathe, D, C, rounded
rnd = random.Random(41)
def seed(n): rnd.seed(n)
TAG = "kitchen"
PI = math.pi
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
def metal(name, col, dull, rough=.24, tar=.5, scratch=.5, green=0.0, lime=()):
    g = start(name, .0025, .04); f = g.noise(.004, 3, (1, 1, .12), seed=4); t = g.ramp(g.math("ADD", g.math("MULTIPLY", g.shut, .75), g.math("SUBTRACT", g.math("MULTIPLY", g.mid, .75), g.math("MULTIPLY", g.near, .35))), .62 - .4 * tar, 1.02 - .4 * tar)
    c = g.mix(t, (*col, 1), (*dull, 1)); c = mul(g, c, g.math("ADD", .8, g.math("MULTIPLY", f, .36)))
    if green: c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", g.fine, .4)), .72, 1.05), green), c, (.12, .22, .16, 1))
    for p, r_ in lime: # (hard water dried on it: a grey crust with a green edge)
        d = g.math("ADD", g.n("VectorMath", {0: g.pos, 1: tuple(p)}, operation="DISTANCE").outputs["Value"], g.math("MULTIPLY", g.math("SUBTRACT", g.noise(.007, 4, seed=14), .5), r_ * 1.7)); c = g.mix(g.math("MULTIPLY", g.ramp(d, r_ * 1.35, r_ * .9), .45), c, (.17, .25, .17, 1)); q = g.math("MULTIPLY", g.ramp(d, r_, r_ * .72), .78); c = g.mix(q, c, (.42, .40, .35, 1)); t = g.math("MAXIMUM", t, q)
    return done(g, c, g.math("ADD", g.math("ADD", rough, g.math("MULTIPLY", t, .3)), g.math("MULTIPLY", g.math("SUBTRACT", f, .5), .3 * scratch), clamp=True), g.math("ADD", g.math("MULTIPLY", f, .00008 * scratch), g.math("MULTIPLY", g.mid, .0003)), .8, .55, (.06, .04, .022, 1), .45)

def unseen(L, sees=lambda d: d.x < .3 and d.z > -.55, walls=()):
    """Takes away what no eye in the room can reach (backs, undersides, insides of closed boxes): the sheet is for the rest."""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in [*L, *walls]: n = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [tuple(n + i for i in p.vertices) for p in o.data.polygons]
    tree = BVHTree.FromPolygons(V, F); q = random.Random(5); W = []
    while len(W) < 70:
        d = Vector([q.gauss(0, 1) for _ in range(3)]).normalized()
        if sees(d): W.append(d)
    for o in L:
        P, vs = o.data.polygons, o.data.vertices; gone = set()
        for p in P:
            c, n = p.center, p.normal; I = list(p.vertices); pts = [c] + [c.lerp(vs[i].co, .93) for i in (I if len(I) < 9 else I[::len(I) // 8])] + [c.lerp((vs[I[k - 1]].co + vs[I[k]].co) / 2, .93) for k in range(len(I)) if len(I) < 9 and p.area > 1e-3]
            if not any(d.dot(n) > .03 and tree.ray_cast(a + n * 2e-4, d, .7)[0] is None for a in pts for d in W): gone.add(p.index)
        def f(b): b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in gone], context="FACES")
        if gone: print("unseen", o.name, len(gone), "of", len(P), flush=True); bm(o, f)
def unwrap(o, margin, fresh):
    """As kit's, but the grain's own uv stays until the sheet is baked; kept on disk, since no two unwraps come out alike."""
    f = f"{K.OUT}/{TAG}-uv-{o.name}.npy"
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
