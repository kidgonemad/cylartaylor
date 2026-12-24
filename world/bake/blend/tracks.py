# The railway's track: hewn sleepers with real cracks, rolled rail and its
# iron, broken stone, the crossing's planks, and the bed the loose stones lie on.
#   python tracks.py iron|timber|stone|bed|save [size]   (stone before bed; save last, it joins them all)
# -> models/tracks.glb, tracks1.glb, stones.bin; textures/built/{track-iron,track-timber,track-stone,track-bed}
# Scans: Poly Haven (CC0): rough_wood, rust_coarse_01, rock_boulder_dry.
import kit as K, sys, os, math, numpy as np, bpy, bmesh
from mathutils import Matrix, Vector, Quaternion, noise as MN
D, C = bpy.data, bpy.context; what = sys.argv[1]; SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
R = np.random.default_rng(7); PITCH = 0.62; HALF = 0.7535; SEG = PITCH * 9.5
no = lambda *p: MN.noise(Vector(p)) # (-1..1, smooth)

def grid(name, P, UV, M, rows, cols, cut=None):
    """Points (rows x cols), their place on the sheet and on the scan, in metres; the sheet is cut after every `cut` rows."""
    F = [(i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j) for i in range(rows - 1) for j in range(cols - 1)]; caps = [tuple(range(cols))[::-1], tuple((rows - 1) * cols + j for j in range(cols))]
    o = K.mesh(name, P, F + caps); a = o.data.uv_layers.new(name="uv"); b = o.data.uv_layers.new(name="m"); k = 0
    for q, f in enumerate(F + caps):
        for v in f:
            if q < len(F): a.data[k].uv = (UV[v][0] + 9 * ((q // (cols - 1)) // (cut or rows)), UV[v][1]); b.data[k].uv = M[v]
            else: a.data[k].uv = (P[v][CAP] + 90 + 9 * (q - len(F)), P[v][2]); b.data[k].uv = (P[v][CAP] * .3 + .13, P[v][2] * .3)
            k += 1
    return o
CAP = 0
def timber(name, L, W, H, seed, rows, plank=False):
    """One hewn or sawn timber along y, its top at z 0, no underside: checks and splits cut into it, corners broken."""
    r = np.random.default_rng(seed); s = seed * 7.31; n = 2 if plank else 3; base = np.linspace(-W * .3, W * .3, n) + r.uniform(-.015, .015, n); cracks = []
    for c in base:
        kind = r.integers(0, 4); a, b = [(-1.02, r.uniform(-.55, -.1)), (r.uniform(.1, .55), 1.02), (r.uniform(-.8, -.2), r.uniform(.2, .8)), (-1.02, 1.02)][kind]
        cracks.append((c, a, b, r.uniform(.0016, .0045) * (.75 if plank else 1), r.uniform(-.02, .02)))
    chips = [(r.uniform(-1, 1) * L / 2, r.choice((-1, 1)), r.uniform(.012, .038), r.uniform(.03, .1)) for _ in range(5)] + [(e * L / 2, r.choice((-1, 1)), r.uniform(.015, .05), .07) for e in (-1, 1)]
    ys = np.linspace(-1, 1, rows); ys[1:-1] += r.uniform(-.3, .3, rows - 2) * 2 / rows; ys = np.sign(ys) * np.abs(ys) ** .92 * L / 2; P, UV, M = [], [], []
    for i, y in enumerate(ys):
        end = i in (0, rows - 1); w = W / 2 * (1 + (.02 if plank else .05) * no(y * 1.3, s, 0)); line = []; bow = (.004 if plank else .012) * no(y * .8, s, 5); near = L / 2 - abs(y)
        dip = -(.034 * max(0, 1 - near / .13) ** 2 if plank else .012 * max(0, 1 - near / .1) ** 2); seat = 0 if plank else max(0, min(1, (.155 - abs(abs(y) - HALF)) / .02))
        def rad(sd): return (.007 if plank else .008) + (.006 if plank else .014) * max(0, no(y * 3.1, s + sd * 9, 2)) + (.012 * max(0, 1 - near / .1) if plank else 0) + sum(d * max(0, 1 - ((y - c) / l) ** 2) for c, q, d, l in chips if q == sd)
        def top(x): return dip + (1 - seat) * ((.0012 if plank else .0035) * no(x * 9, y * 2.2, s) - (.0 if plank else .004) * (x / w) ** 2 - .001) - .004 * seat
        rl, rr = rad(-1), rad(1); side = [-H, -H * .5]
        for z in side: line.append((-w + .003 * no(y * 3, z * 9, s + 3), z))
        line += [(-w, -rl + dip), (-w + rl * .3, -rl * .3 + dip), (-w + rl, top(-w + rl))]
        for c, a, b, wd, lean in cracks:
            t = (2 * y / L - a) / (b - a); c = c + lean * 2 * y / L + .007 * no(y * 2.6, c * 40, s); open_ = 0 if t <= 0 or t >= 1 else (min(1, 6 * t if a > -1 else 1, 6 * (1 - t) if b < 1 else 1)); open_ *= .55 + .45 * no(y * 4, c * 30, s + 8); q = max(.0007, wd * open_); dp = min(.05, 9 * wd) * open_
            c = max(-w + rl + .012, min(w - rr - .012, c)); line += [(c - q - .009, top(c)), (c - q, top(c) - .0008), (c, top(c) - dp), (c + q, top(c) - .0008), (c + q + .009, top(c))]
        line += [(w - rr, top(w - rr)), (w - rr * .3, -rr * .3 + dip), (w, -rr + dip)] + [(w + .003 * no(y * 3, z * 9, s + 4), z) for z in side[::-1]]
        v = 0; before = None
        for x, z in line:
            if before: v += math.hypot(x - before[0], min(.006, abs(z - before[1])) if abs(x) < w * .7 else (z - before[1]) * (.4 if min(z, before[1]) < -.045 else 1))
            before = (x, z); yy = y - (np.sign(y) * abs(.012 * no(x * 25, z * 25, s + 6)) if end else 0); P.append((x + bow, yy, z)); UV.append((y, v)); M.append((v + seed * .37, y + seed * .61))
    global CAP; CAP = 0; return grid(name, P, UV, M, rows, len(line), math.ceil((rows - 1) / 3))
def low(o, name, rows, cols, keep):
    """The same timber from afar: fewer rows and only the corners, on the same sheet."""
    m = o.data; b = bmesh.new(); b.from_mesh(m); b.free(); n = K.copy(o); n.data = m.copy(); n.name = name; K.mod(n, "DECIMATE", ratio=keep); return K.real(n)

def lay(L, gap=(0, 0, 0)):
    """All of them side by side in one mesh, for one sheet; apart() takes them out again."""
    P = []
    for i, o in enumerate(L):
        o = K.real(o); o.location = tuple(g * i for g in gap); a = o.data.attributes.new("part", "INT", "FACE"); a.data.foreach_set("value", [i] * len(o.data.polygons)); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(38)); P.append(o)
    names = [o.name for o in P]; bpy.ops.object.select_all(action="DESELECT")
    for o in P: o.select_set(True)
    C.view_layer.objects.active = P[0]; bpy.ops.object.join(); o = P[0]; bpy.ops.object.transform_apply(location=True); o.name = "sheet"; o["names"] = names; o["gap"] = gap; return o
def apart(o):
    out = []
    for i, n in enumerate(o["names"]):
        b = bmesh.new(); b.from_mesh(o.data); l = b.faces.layers.int["part"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[l] != i], context="FACES"); bmesh.ops.translate(b, verts=b.verts, vec=[-g * i for g in o["gap"]])
        b.faces.layers.int.remove(l); m = D.meshes.new(n); b.to_mesh(m); b.free(); m.materials.append(o.data.materials[0]); q = D.objects.new(n, m); C.scene.collection.objects.link(q); out.append(q)
    D.objects.remove(o); return out
def packuv(o, project=None, margin=.0012):
    """Lay the islands (in metres) close; project: these faces are first unfolded by themselves."""
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; bpy.ops.object.mode_set(mode="EDIT")
    if project: bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT"); a = o.data.attributes["part"].data; [setattr(p, "select", a[p.index].value in project) for p in o.data.polygons]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002)
    bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
def keep(name, L):
    """Shapes put by for `save` (each sheet is a run of its own, side by side on the cores)."""
    for o in L:
        for u in [u.name for u in o.data.uv_layers][1:]: o.data.uv_layers.remove(o.data.uv_layers[u])
    D.libraries.write(f"{K.OUT}/{name}.blend", set(L), fake_user=True); print(name, {o.name: K.tris(o) for o in L}, flush=True)
def fetch(name):
    with D.libraries.load(f"{K.OUT}/{name}.blend") as (a, b): b.objects = a.objects
    for o in b.objects: C.scene.collection.objects.link(o)
    return list(b.objects)
def grey(g, c, f): return g.n("HueSaturation", {"Saturation": f, "Color": c}).outputs[0]
def rgb(g, v): return g.n("CombineColor", {i: v for i in range(3)}).outputs[0]
def finish(g, c, r, h, edge, strength=1.0):
    nn = g.n("Bump", {"Strength": strength, "Distance": 1.0, "Height": h, "Normal": g.n("Bevel", {"Radius": edge}, samples=6).outputs[0]}); b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Normal": nn.outputs[0]}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m

def wood(name, plank):
    """Creosote and weather: black where it is shut in, silver where sun and rain reach, rust under the iron, oil down the middle."""
    g = K.G(name); g.pos = g.n("NewGeometry").outputs["Position"]; u = K.scan("rough_wood", "4k" if SIZE > 1024 else "2k"); uv = g.n("UVMap", uv_map="m").outputs[0]; S = g.n("SeparateXYZ", {0: g.pos}); x, y, z = S.outputs[0], S.outputs[1], S.outputs[2]
    p = g.n("Mapping", {"Vector": uv, "Scale": (1.35, 1.1, 1)}); tex = lambda k: g.n("TexImage", {"Vector": p}, image=u[k]).outputs[0]
    long = lambda w, l, d=4, seed=0.: g.n("TexNoise", {"Vector": g.n("Mapping", {"Vector": uv, "Scale": (1 / w, 1 / l, 1), "Location": (seed, seed * 3, seed)}), "Scale": 1., "Detail": d, "Roughness": .6}).outputs[0]
    up = g.n("SeparateXYZ", {0: g.n("NewGeometry").outputs["Normal"]}).outputs[2]; big, mid, fine = g.noise(.5), g.noise(.09, seed=1), g.noise(.012, 3, seed=2)
    shut = g.math("SUBTRACT", 1., g.n("AmbientOcclusion", {"Distance": .035}, samples=12).outputs["AO"]); fib = long(.0035, .16); chk = long(.011, .55, 3, 4.); chk = g.math("MULTIPLY", g.ramp(chk, .625, .66), g.ramp(big, .3, .5)) # (fibre standing proud; hair cracks)
    bev = g.n("Bevel", {"Radius": .008}, samples=6); near = g.ramp(g.math("SUBTRACT", 1., g.n("VectorMath", {0: g.n("NewGeometry").outputs["Normal"], 1: bev.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), .01, .2)
    c = tex("c"); lum = g.n("RGBToBW", {0: c}).outputs[0]; old = grey(g, c, .45); old = g.mix(1., old, rgb(g, g.math("ADD", .82 if plank else .7, g.math("MULTIPLY", g.math("ADD", big, fib), .62 if plank else .7))), "MULTIPLY")
    tar = g.mix(1., g.mix(.55, c, (.09, .066, .05, 1)), (.36, .3, .26, 1), "MULTIPLY")
    top = g.ramp(g.math("ADD", g.math("MULTIPLY", up, .55), g.math("ADD", g.math("MULTIPLY", mid, .5), g.math("MULTIPLY", big, .55))), .62 if plank else .78, 1.0 if plank else 1.12); c = g.mix(top, tar, old); c = g.mix(g.math("MULTIPLY", near, .5), c, (.26, .235, .2, 1))
    ay = g.math("ABSOLUTE", y)
    if plank:
        mud = g.ramp(g.math("ADD", g.math("MULTIPLY", big, .8), g.math("ADD", g.math("MULTIPLY", mid, .5), g.math("MULTIPLY", lum, -.5))), .5, .72); c = g.mix(g.math("MULTIPLY", mud, .8), c, (.105, .078, .052, 1)); wet = g.ramp(long(.16, .9, 5, 9.), .5, .66); c = g.mix(g.math("MULTIPLY", wet, .5), c, (.32, .29, .27, 1), "MULTIPLY")
        for sy in (-.86, -.24, .38, 1.0): d = g.math("ABSOLUTE", g.math("SUBTRACT", y, sy)); c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", d, g.math("MULTIPLY", mid, .12)), .13, .05), .55), c, (.095, .042, .02, 1))
    else:
        d = g.math("ABSOLUTE", g.math("SUBTRACT", ay, HALF)); rust = g.ramp(g.math("ADD", d, g.math("MULTIPLY", mid, .28)), .38, .22); c = g.mix(g.math("MULTIPLY", rust, .72), c, (.085, .043, .024, 1)); oil = g.ramp(g.math("ADD", ay, g.math("MULTIPLY", big, .9)), .8, .45); c = g.mix(g.math("MULTIPLY", oil, .6), c, (.045, .037, .031, 1))
        dust = g.ramp(g.math("ADD", mid, g.math("MULTIPLY", shut, .5)), .55, .8); c = g.mix(g.math("MULTIPLY", dust, .3), c, (.16, .14, .115, 1))
    c = g.mix(g.math("MULTIPLY", chk, .85), c, (.018, .014, .011, 1)); c = g.mix(g.ramp(shut, .12, .75), c, (.016, .013, .011, 1))
    h = g.math("ADD", g.math("MULTIPLY", tex("h"), .009), g.math("ADD", g.math("MULTIPLY", fib, .0022), g.math("ADD", g.math("MULTIPLY", chk, -.004), g.math("MULTIPLY", fine, .0007))))
    return finish(g, c, g.math("ADD", .72, g.math("MULTIPLY", fib, .3), clamp=True), h, .003, .8)

def rock(name, dark):
    """Broken granite (speckled, a little warm) or basalt."""
    g = K.G(name); g.pos = g.n("NewGeometry").outputs["Position"]; u = K.scan("rock_boulder_dry"); t = g.n("Attribute", attribute_name="tone").outputs["Fac"]; m1, m2, m3 = g.noise(.03, 5), g.noise(.0021, 3, seed=1), g.noise(.0012, 2, seed=2)
    c = grey(g, g.tri(u["c"], .3), .3); c = g.mix(1., c, (.16, .165, .17, 1) if dark else (.62, .61, .6, 1), "MULTIPLY"); c = g.mix(.5, c, (.075, .077, .08, 1) if dark else (.235, .228, .218, 1))
    if not dark: c = g.mix(g.math("MULTIPLY", g.ramp(m2, .55, .68), .55), c, (.05, .049, .05, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(m3, .56, .7), .4), c, (.42, .4, .38, 1))
    c = g.mix(g.math("MULTIPLY", g.ramp(m1, .52, .72), .4), c, (.13, .1, .072, 1)) # (earth and old rust in its hollows)
    bev = g.n("Bevel", {"Radius": .0016}, samples=6); near = g.ramp(g.math("SUBTRACT", 1., g.n("VectorMath", {0: g.n("NewGeometry").outputs["Normal"], 1: bev.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), .01, .12); c = g.mix(g.math("MULTIPLY", near, .3), c, (.34, .33, .32, 1))
    if name.startswith("bed"): # (lying in the bed: each its own tone, dark between)
        c = g.mix(1., c, rgb(g, g.math("ADD", .4, g.math("MULTIPLY", t, 1.2))), "MULTIPLY"); ao = g.n("AmbientOcclusion", {"Distance": .05}, samples=16).outputs["AO"]; c = g.mix(1., c, rgb(g, g.math("ADD", .06, g.math("MULTIPLY", g.math("POWER", ao, 1.3), .94))), "MULTIPLY")
    h = g.math("ADD", g.math("MULTIPLY", g.tri(u["h"], .12), .0035), g.math("ADD", g.math("MULTIPLY", m1, .0035), g.math("MULTIPLY", m2, .0007))); return finish(g, c, .88, h, .0009, .8)
NS = 10
def stones(sub):
    """Broken, not rolled: a lump cut by planes, about 5 cm across. The same ten at any fineness."""
    out = []
    for i in range(NS):
        r = np.random.default_rng(100 + i); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = C.object; o.name = f"stone{i}"; V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); V /= np.linalg.norm(V, axis=1)[:, None]
        N = r.normal(size=(int(r.integers(6, 10)), 3)); N = np.vstack([N, -N[:4] + r.normal(size=(4, 3)) * .25]); N /= np.linalg.norm(N, axis=1)[:, None]; k = r.uniform(.5, .95, len(N)); q = V @ N.T; rr = np.where(q > .05, k / np.maximum(q, .05), 9).min(1); rr = np.minimum(rr, 1.5)
        P = V * rr[:, None]; P *= np.array([1, r.uniform(.6, .9), r.uniform(.42, .75)]); P *= .05 / np.ptp(P, axis=0).max(); P += V * np.array([[.0009 * no(*(p * 90 + i * 5)) + .0005 * no(*(p * 260 + i * 5))] for p in P]); P -= (P.max(0) + P.min(0)) / 2
        o.data.vertices.foreach_set("co", P.ravel()); o.data.update(); out.append(o)
    return out

# ---- how stones come to lie: each let down on what lies there already -------
class Heap:
    def __init__(s, x0, x1, z0, z1, wrap=False, cell=.004):
        s.x0, s.z0, s.c, s.wrap = x0, z0, cell, wrap; s.nx, s.nz = round((x1 - x0) / cell), round((z1 - z0) / cell); s.H = np.zeros((s.nx, s.nz), np.float32); s.P = [np.array([v.co for v in o.data.vertices]) for o in stones(4)]
    def grid(s): return s.x0 + (np.arange(s.nx) + .5) * s.c, s.z0 + (np.arange(s.nz) + .5) * s.c
    def pose(s, r, size):
        k = int(r.integers(NS)); f = Quaternion((0, 0, 1), r.uniform(0, 6.283)) @ Quaternion((1, 0, 0), r.normal() * .35 + (math.pi if r.random() < .5 else 0)) @ Quaternion((0, 1, 0), r.normal() * .35); V = s.P[k] @ np.array(f.to_matrix()).T * size; return k, f, V
    def spot(s, V, x, z, soft):
        """Where it stops when let down at (x, z), and the cells it covers."""
        i, j = np.floor((V[:, 0] + x - s.x0) / s.c).astype(int), np.floor((V[:, 1] + z - s.z0) / s.c).astype(int)
        if s.wrap: i %= s.nx; j %= s.nz
        else: i = i.clip(0, s.nx - 1); j = j.clip(0, s.nz - 1)
        key, inv = np.unique(i * s.nz + j, return_inverse=True); lo = np.full(len(key), 9., np.float32); hi = np.full(len(key), -9., np.float32); np.minimum.at(lo, inv, V[:, 2]); np.maximum.at(hi, inv, V[:, 2]); h = s.H.ravel()[key]; return float(np.quantile(h - lo, soft)), key, hi
    def drop(s, r, size, at, tries=4, soft=.8):
        k, f, V = s.pose(r, size); best = None
        for _ in range(tries):
            x, z = at()
            if x is None: continue
            y, key, hi = s.spot(V, x, z, soft)
            if best is None or y < best[0]: best = (y, x, z, key, hi)
        if best is None: return None
        y, x, z, key, hi = best; h = s.H.ravel(); h[key] = np.maximum(h[key], hi + y); return k, f, x, y, z

def bedY(x, z):
    """The bed's own top (z across the track): level between the sleepers, a shoulder, a ragged foot, and a ramp up to the crossing's planks."""
    e = abs(z); n = no(x * 1.9, z * 2.4, 3); w = .3 * no(x * .7, math.copysign(5, z), 1); f = max(0, min(1, (2.3 + w - e) / (.98 + w))); y = (.122 + .012 * n) * (f * f * (3 - 2 * f)) ** .8
    k = max(0, min(1, (min(x + .25, 2.85 - x)) / .25)); ramp = max(0, min(1, (2.35 - e) / 1.0)); ramp = (.262 + .01 * n) * ramp ** 1.15 if e > 1.3 else 0; return max(y, y + (ramp - y) * k)

if what == "timber":
    K.start(8 if SIZE <= 1024 else 10); T = [timber(f"sleeper{i}", 2.6, .23, .13, i + 1, 24) for i in range(6)] + [timber(f"plank{i}", 2.6, .25, .142, i + 21, 19, True) for i in range(6)]
    a, b = wood("tie", False), wood("plank", True); [o.data.materials.append(b if o.name.startswith("plank") else a) for o in T]; o = lay(T, (.6, 0, 0)); packuv(o); K.sheet(o, "track-timber", SIZE); L = apart(o)
    for q in L[:6]: # (the same from afar)
        n = K.copy(q); n.data = q.data.copy(); n.name = q.name.replace("sleeper", "far"); K.mod(n, "DECIMATE", ratio=.08); L.append(K.real(n))
    keep("timber", [q for q in L if not q.name.startswith("plank")]); K.pack("track-timber", (min(SIZE, 4096), min(SIZE, 4096) // 2))
if what == "iron":
    K.start(8 if SIZE <= 1024 else 10)
    half = [(.0685, 0), (.0685, .007), (.066, .0095), (.03, .0155), (.014, .022), (.0085, .032), (.0075, .055), (.0085, .078), (.014, .088), (.033, .0955), (.0355, .099), (.036, .122), (.034, .130), (.028, .1345), (.015, .1365)]; ring = half + [(0, .137)] + [(-a, b) for a, b in half[::-1]]; CAP = 1
    vs = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(ring), axis=0).T))]; xs = np.linspace(0, SEG, 7); P = [(x, y, z) for x in xs for y, z in ring]; UV = [(x, v) for x in xs for v in vs]; rail = grid("rail", P, UV, UV, 7, len(ring), 1); K.fix(rail)
    hp = [(.0705, .012), (.0725, .021), (.088, .021), (.095, .0135), (.165, .008), (.165, 0)]; plate = K.sweep("plate", [(-a, b) for a, b in hp[::-1]] + hp, (-.095, 0, 0), (.095, 0, 0))
    holes = [K.box("h", x - .0095, x + .0095, y - .0095, y + .0095, -.01, .04) for x in (-.05, .05) for y in (-.134, -.0785, .0785, .134)]; hole = K.join("h", holes); K.mod(plate, "BOOLEAN", object=hole, operation="DIFFERENCE", solver="EXACT"); plate = K.real(plate); D.objects.remove(hole)
    # a cut spike: a square shank, its oval head leaning out over the rail's foot (towards -y)
    def ov(k, z, dy=0): return [(.0165 * k * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), -.0085 + dy + .0205 * k * math.copysign(abs(math.sin(a)) ** .8, math.sin(a)), z) for a in [math.pi / 4 * i + .39 for i in range(8)]]
    V = [(a * .008, b * .008, z) for z in (-.032, .002) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + ov(.9, 0) + ov(1.03, .004) + ov(.93, .0095) + ov(.5, .0135); q = lambda a, n: [(a + i, a + (i + 1) % n, a + n + (i + 1) % n, a + n + i) for i in range(n)]
    spike = K.mesh("spike", V, q(0, 4) + [tuple(range(8, 16))[::-1]] + q(8, 8) + q(16, 8) + q(24, 8) + [tuple(range(32, 40))]); K.fix(spike)
    bar = [(.0125, .0235), (.030, .0172), (.037, .020), (.036, .026), (.025, .036), (.0235, .074), (.031, .087), (.030, .0925), (.0125, .0862)]; J = []
    for s in (-1, 1): b = K.sweep("bar", [(-s * a, z) for a, z in bar], (-.455, 0, 0), (.455, 0, 0)); K.mod(b, "BEVEL", width=.0015, segments=1, limit_method="ANGLE", angle_limit=.6); J.append(b)
    for i, x in enumerate((-.35, -.21, -.07, .07, .21, .35)):
        s = 1 if i % 2 else -1; at = (x, 0, .0555); r = R.uniform(0, 1)
        head = K.lathe("b", [(.0, .023), (.0165, .0235), (.0165, .027), (.012, .033), (0, .0345)], sides=8, at=at); nut = K.lathe("n", [(0, .024), (.0195, .0242), (.0195, .0275), (.0165, .0276), (.0165, .045), (.0145, .0475), (.0095, .0476), (.0095, .058), (.008, .0595), (0, .0595)], sides=6, at=at)
        for o, d in ((head, -s), (nut, s)): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(r, 4, "Y") @ Matrix.Diagonal((1, d, 1, 1)) @ Matrix.Translation([-k for k in at])); K.fix(o); J.append(o)
    joint = K.join("joint", J)
    A = [(-.053, .0215), (-.080, .0195), (-.085, .012), (-.083, -.009), (-.075, -.0145), (.078, -.0145), (.085, -.006), (.083, .006), (.0725, .0125), (.0705, .0), (-.0705, -.0005), (-.0705, .0105), (-.053, .0128)]; anchor = K.sweep("anchor", A, (-.012, 0, 0), (.012, 0, 0)); K.mod(anchor, "BEVEL", width=.0018, segments=1, limit_method="ANGLE")
    m = K.worn("iron", coat=(.082, .05, .036), under="rust_coarse_01", size=.45, wear=.95, dirt=.55, runs=.7, edge=.0025, rough=.72, relief=.5); T = [rail, plate, spike, joint, anchor]
    for o in T: o.data.materials.clear(); o.data.materials.append(m)
    for o in T[1:]:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="uv")
    rail.data.uv_layers.remove(rail.data.uv_layers["m"]); o = lay(T, (0, .5, 0)); packuv(o, {1, 2, 3, 4}); K.sheet(o, "track-iron", SIZE); keep("iron", apart(o)); K.pack("track-iron", (SIZE, SIZE // 2))
if what == "stone":
    K.start(8); a, b = rock("granite", False), rock("basalt", True); H = stones(5); L = []
    for i, o in enumerate(H):
        o.data.shade_smooth(); o.data.materials.append(b if i % 3 == 2 else a); q = K.copy(o); q.data = o.data.copy(); q.name = f"stone{i}"; q.data.materials.clear(); K.mod(q, "DECIMATE", ratio=48 / len(o.data.polygons)); L.append(q); o.location = (0, .2 * i, 0)
    o = lay(L, (0, .2, 0)); C.view_layer.update(); o.data.materials.clear(); K.unwrap(o, 50, .006); K.sheet(o, "track-stone", SIZE, high=H, ray=.004); keep("stone", apart(o)); K.pack("track-stone", (SIZE, SIZE // 2))
if what == "bed":
    K.start(6); T = 1.24; h = Heap(0, T, 0, T, wrap=True); N = 4600; r = np.random.default_rng(3); S = stones(3); MV = [np.array([v.co for v in o.data.vertices]) for o in S]; MF = [np.array([p.vertices for p in o.data.polygons]) for o in S]; V, F, TO, MI = [], [], [], []; n = 0
    def put(p, sz, x, z): # (and again over each edge it hangs across)
        global n
        k, f, _, y, _ = p; q = MV[k] @ np.array(f.to_matrix()).T * sz + (x, z, y); V.append(q); F.append(MF[k] + n); n += len(q); TO.append(np.full(len(q), t)); MI.append(np.full(len(MF[k]), k % 3 == 2))
    for i in range(N):
        sz = r.uniform(.55, 1.15) * (1 if i < N * .75 else .75); t = r.uniform(0, 1); p = h.drop(r, sz, lambda: (r.uniform(0, T), r.uniform(0, T)), 3, .75); x, z = p[2], p[4]
        for dx in (0, T, -T):
            for dz in (0, T, -T):
                if -.04 < x + dx < T + .04 and -.04 < z + dz < T + .04: put(p, sz, x + dx, z + dz)
    print("heap", h.H.min(), h.H.mean(), h.H.max(), n, flush=True); top = float(h.H.max()) + .01; m = D.meshes.new("heap"); F = np.vstack(F); V = np.vstack(V); m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); m.update(calc_edges=True); m.validate()
    a = m.attributes.new("tone", "FLOAT", "POINT"); a.data.foreach_set("value", np.concatenate(TO).astype(np.float32)); m.materials.append(rock("bed-granite", False)); m.materials.append(rock("bed-basalt", True)); m.polygons.foreach_set("material_index", np.concatenate(MI).astype(np.int32)); m.shade_smooth(); hi = D.objects.new("heap", m); C.scene.collection.objects.link(hi)
    p = K.mesh("tile", [(0, 0, 0), (T, 0, 0), (T, T, 0), (0, T, 0)], [(0, 1, 2, 3)]); p.location.z = top; u = p.data.uv_layers.new(name="uv"); [setattr(u.data[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; C.view_layer.update(); C.scene.render.bake.margin = 0
    C.scene.render.bake.max_ray_distance = .3; K.sheet(p, "track-bed", SIZE, high=[hi], ray=.001); K.pack("track-bed", (SIZE, SIZE // 2))
if what == "save":
    K.start(); L = fetch("timber") + fetch("iron") + fetch("stone")
    for o in L: o.name = o.name.split(".")[0]
    for o in L:
        for m in o.data.materials: m.name = m.name.split(".")[0]
    # the bed itself, fine where the walk comes near
    xs = np.r_[np.arange(-60, -16, 1.0), np.arange(-16, 18, .155), np.arange(18, 60.1, 1.0)]; zs = np.array([-2.75, -2.45, -2.2, -2, -1.8, -1.6, -1.45, -1.31, -1.295, -1, -.5, 0, .5, 1, 1.295, 1.31, 1.45, 1.6, 1.8, 2, 2.2, 2.45, 2.75]); n = len(zs)
    b = K.mesh("bed", [(x, -z, bedY(x, z)) for x in xs for z in zs], [((i + 1) * n + j, i * n + j, i * n + j + 1, (i + 1) * n + j + 1) for i in range(len(xs) - 1) for j in range(n - 1)]); b.data.shade_smooth(); b.data.flip_normals() if b.data.polygons[0].normal.z < 0 else None; m = D.materials.new("track-bed"); b.data.materials.append(m); K.save("tracks", L + [b])
    # the loose stones: (each run of the first n of them lies well without the rest: the phone takes fewer)
    h = Heap(-13.5, 16.5, -3.2, 3.2); X, Z = h.grid(); step = 8; h.H[:] = np.kron(np.array([[bedY(x, -z) for z in Z[::step]] for x in X[::step]]), np.ones((step, step)))[:h.nx, :h.nz]; r = np.random.default_rng(5); out = []
    def free(sz):
        def at():
            x = 1.3 + r.choice((-1, 1)) * (r.random() ** 1.6) * 14.2; z = r.uniform(-1.9, 1.9) if r.random() < .9 else r.choice((-1, 1)) * (1.9 + abs(r.normal()) * .38); e = abs(z); rad = .021 * sz; pile = abs(((x + 59.7) / PITCH + .5) % 1 - .5) * PITCH
            if e > 3.1 or not -13.4 < x < 16.4 or (-.02 - rad < x < 2.62 + rad and e < 1.33 + rad): return None, None
            if e < 1.31 + rad * .5 and pile < .116 + rad * .75 and r.random() > .035: return None, None
            if e < 1.31 and pile < .15 and abs(e - HALF) < .2: return None, None
            if abs(e - HALF) < .069 + rad * .7: return None, None
            return x, z
        return at
    for i in range(3600):
        sz = min(1.3, max(.5, r.normal(.95, .22))); sink = .006 * sz; p = None
        for _ in range(12):
            p = h.drop(r, sz, free(sz), 3, .72)
            if p: break
        if not p: continue
        k, f, x, y, z = p; e = abs(z); onTie = e < 1.29 and abs(((x + 59.7) / PITCH + .5) % 1 - .5) * PITCH < .11; near = math.exp(-((e - HALF) / .2) ** 2); fresh = h.H is not None and y - bedY(x, -z) < .02 * sz + .008; sink = .011 * sz if e > 1.95 else sink; y = max(y, .152 + .012 * sz) if onTie else y - (sink if fresh else .002)
        # Blender (x, back, up) -> the page (x, up, -back): the heap was built on (x, z), so its second axis is the page's -z
        out.append((x, y, z, f, sz, k, r.uniform(0, 1), near * r.uniform(.4, 1)))
    n = len(out); I = np.zeros((n, 7), "<i2"); B = np.zeros((n, 4), "u1")
    for i, (x, y, z, f, sz, k, t, ru) in enumerate(out): I[i] = (round(x * 1900), round(y * 1e4), round(-z * 1e4), *(round(c * 32767) for c in (f.x, f.z, -f.y, f.w))); B[i] = (k, round(sz * 150), round(t * 255), round(ru * 255))
    open(K.WORLD + "/models/stones.bin", "wb").write(np.array([n], "<u4").tobytes() + I.tobytes() + B.tobytes()); print("stones", n, os.path.getsize(K.WORLD + "/models/stones.bin") >> 10, "KB")
