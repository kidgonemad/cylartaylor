# The fireplace, the windows and the door from inside, in the room's own metres
# (house.js; here y = -z of the page). One part at a time, then the file:
# Stones, bricks and boards each wear their own patch, turned their own way, of
# two sheets of scans (hearth-stone, hearth-wood) and carry their shade, soot
# and tone at their corners (sqrt(tone / 1.6)); iron and beams wear baked sheets.
#   python hearth.py sheets [size]; stone|wood|sash [0: a picture]; iron|beam <size>; all (all 1: only the shapes)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K; from kit import *
import random
from mathutils import noise as N
from shapely.geometry import Polygon, Point, box as rect
from shapely.ops import unary_union
from shapely.affinity import scale as sscale
from shapely.prepared import prep
PART = sys.argv[1]; SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 0
K.start(3 if SIZE > 2048 else 4); R = random.Random(41); rr = R.uniform; pi = math.pi
fbm = lambda p, s=1.0, o=3: N.fractal(Vector(p) / s, 1.0, 2.0, o)
lerp = lambda a, b, t: a + (b - a) * t

# ---- shapes ----------------------------------------------------------------
def loft(name, loops, m=None, caps=True, closed=True):
    n = len(loops[0]); V = [v for L in loops for v in L]; F = []
    for i in range(len(loops) - 1):
        for j in range(n if closed else n - 1): k = (j + 1) % n; F.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
    if caps: F += [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]
    o = K.mesh(name, V, F, m); K.fix(o); return o
SM_, WM = 2.1, 2.4 # (how many metres the two sheets are across)
CELL = {"rock0": (0, 0, 1.05, 1.05, SM_), "rock1": (1.05, 0, 1.05, 1.05, SM_), "rock2": (0, 1.05, 1.05, 1.05, SM_), "mortar": (1.05, 1.05, .525, 1.05, SM_), "brick": (1.575, 1.05, .525, 1.05, SM_), "board": (0, 0, 1.1, 2.4, WM), "split": (1.1, 0, .55, 1.2, WM), "bark": (1.65, 0, .75, 1.2, WM), "end": (1.1, 1.2, 1.3, .6, WM), "endpale": (1.1, 1.8, 1.3, .6, WM)}
SPEC = dict(old=("board", (1, 1, 1)), trim=("board", (1.06, 1, .95)), inner=("board", (.80, .74, .70)), shelf=("board", (1.0, .97, .93)), split=("split", (1, 1, 1)), straw=("split", (.75, .66, .48)), putty=("mortar", (1, 1, 1)), butt=("end", (1, 1, 1)), pale=("endpale", (1, 1, 1)), bark=("bark", (1, 1, 1)), rock=("rock0", (1, 1, 1)), mortar=("mortar", (1, 1, 1)), brick=("brick", (1, 1, 1)))
def dummy(name): m = D.materials.get(name) or D.materials.new(name); return m
def into(cell, P):
    """Measures in metres (n x 2) set down somewhere within a cell of its sheet."""
    x0, y0, w, h, S = CELL[cell]; P = np.asarray(P, float); lo, hi = P.min(0), P.max(0); k = min(1, (w - .02) / max(hi[0] - lo[0], 1e-6), (h - .02) / max(hi[1] - lo[1], 1e-6)); d = (hi - lo) * k; o = np.array((x0 + .01 + R.random() * (w - .02 - d[0]), y0 + .01 + R.random() * (h - .02 - d[1]))); return (o + (P - lo) * k) / S
def intoend(cell, P):
    """A sawn end, about its heart: onto one of the eight there."""
    x0, y0, w, h, S = CELL[cell]; P = np.asarray(P, float); k = min(1, .146 / max(1e-6, np.abs(P).max())); return (np.array((x0 + .1625 + .325 * R.randrange(4), y0 + .15 + .30 * R.randrange(2))) + P * k) / S
def tone(o, rgb):
    a = o.data.color_attributes.get("Col") or o.data.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.tile(np.array((*rgb, 1), np.float32), len(a.data))); return o
def wearing(o, keys):
    """keys: for each corner (which cell, which way it faces); layer w holds the metres: -> layer uv."""
    m = o.data; W_ = m.uv_layers["w"].data; w = np.empty(len(W_) * 2, np.float32); W_.foreach_get("uv", w); w = w.reshape(-1, 2); U = np.zeros_like(w); by = {}
    for i, k in enumerate(keys): by.setdefault(k, []).append(i)
    for k, I in by.items(): U[I] = (intoend if k[0].startswith("end") else into)(k[0], w[I])
    (m.uv_layers.get("uv") or m.uv_layers.new(name="uv")).data.foreach_set("uv", U.ravel()); m.uv_layers.remove(m.uv_layers["w"]); return o
def boxed(o, cell, rgb=(1, 1, 1)):
    """Any block: each side of it its own patch."""
    m = o.data; L = m.uv_layers.new(name="w"); K_ = [None] * len(L.data)
    for f in m.polygons:
        a = max(range(3), key=lambda i: abs(f.normal[i])); i, j = [q for q in range(3) if q != a]
        for l in f.loop_indices: p = m.vertices[m.loops[l].vertex_index].co; L.data[l].uv = (p[i], p[j]); K_[l] = (cell, a)
    return tone(wearing(o, K_), rgb)
AX = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}
def grain(o, ax, side, end, heart=None, bark=None, isbark=None):
    """Where the wood's own grain runs: a second measure "w" in metres (across, along), the sawn ends apart."""
    a = AX[ax] if isinstance(ax, str) else ax.normalized(); q = Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((1, 0, 0)); e1 = a.cross(q).normalized(); e2 = a.cross(e1)
    m = o.data; m.materials.clear(); [m.materials.append(k) for k in (side, end, bark) if k]; L = m.uv_layers.new(name="w"); du, dv = rr(0, 9), rr(0, 9)
    h = heart if heart is not None else sum((v.co for v in m.vertices), Vector()) / len(m.vertices) + e1 * rr(-.05, .05) + e2 * rr(.05, .14)
    for f in m.polygons:
        n = f.normal
        if abs(n.dot(a)) > .75:
            f.material_index = 1
            for i in f.loop_indices: p = m.vertices[m.loops[i].vertex_index].co - h; L.data[i].uv = (p.dot(e1), p.dot(e2))
            continue
        if isbark and isbark(f): f.material_index = 2
        c = e1 if abs(n.dot(e1)) < abs(n.dot(e2)) else e2; k = du + (0 if c is e1 else .37)
        for i in f.loop_indices: p = m.vertices[m.loops[i].vertex_index].co; L.data[i].uv = (p.dot(c) + k, p.dot(a) + dv)
    mats = [q.name for q in m.materials]; K_ = [None] * len(L.data)
    if mats[0] not in SPEC: return o
    for f in m.polygons:
        n = f.normal; c = abs(n.dot(e1)) < abs(n.dot(e2)); q = SPEC[mats[f.material_index]][0]
        for i in f.loop_indices: K_[i] = (q, c)
    t = SPEC[mats[0]][1]; q = rr(.80, 1.16); h = rr(-.05, .05); return tone(wearing(o, K_), (t[0] * q * (1 + h), t[1] * q, t[2] * q * (1 - h)))
def drop(o, dirs):
    """Faces nobody can see are left out."""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if any(f.normal.dot(Vector(d)) > .9 for d in dirs)], context="FACES"); b.to_mesh(o.data); b.free(); return o
def bd(x0, x1, y0, y1, z0, z1, ax, mats, bev=.004, wob=.0015, step=.16, hide=(), wear=None):
    """A board as it lies there: rounded edges, never quite straight, its grain along ax."""
    lo, hi = (x0, y0, z0), (x1, y1, z1); i = "xyz".index(ax); j, k = [q for q in range(3) if q != i]; n = max(1, round((hi[i] - lo[i]) / step)); s = rr(0, 99); loops = []
    bev = min(bev, .45 * (hi[j] - lo[j]), .45 * (hi[k] - lo[k])); C_ = []
    for (a, b, t0) in ((hi[j] - bev, hi[k] - bev, 0), (lo[j] + bev, hi[k] - bev, .5), (lo[j] + bev, lo[k] + bev, 1), (hi[j] - bev, lo[k] + bev, 1.5)):
        for t in (0, .25, .5): C_.append((a + bev * math.cos((t0 + t) * pi), b + bev * math.sin((t0 + t) * pi), t0))
    for q in range(n + 1):
        t = lerp(lo[i], hi[i], q / n); L = []
        for a, b, c in C_:
            p = [0, 0, 0]; p[i] = t; p[j] = a + wob * fbm((t * 1.0, c * 9 + s, 0), .35); p[k] = b + wob * fbm((t, c * 9 + s, 7), .35)
            if wear: p = wear(p)
            L.append(tuple(p))
        loops.append(L)
    o = loft("bd", loops); grain(o, ax, *mats); return drop(o, hide) if hide else o
def ball(p, r, m, s=(1, 1, 1), seg=10):
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(5, seg * 2 // 3), radius=r); me = D.meshes.new("ball"); b.to_mesh(me); b.free(); me.materials.append(m); o = D.objects.new("ball", me); C.scene.collection.objects.link(o); me.transform(Matrix.Translation(p) @ Matrix.Diagonal((*s, 1))); return o
def ring(p, r, t, m, axis=(1, 0, 0), a=14, b=6):
    q = Vector((0, 0, 1)).rotation_difference(Vector(axis)); L = []
    for i in range(a + 1):
        w = 2 * pi * i / a; L.append([tuple(Vector(p) + q @ Vector(((r + t * math.cos(2 * pi * j / b)) * math.cos(w), (r + t * math.cos(2 * pi * j / b)) * math.sin(w), t * math.sin(2 * pi * j / b)))) for j in range(b)])
    return loft("ring", L, m, caps=False)
def uvm(o, k=1.0):
    """Laid flat, in metres (times k: how finely it is to be drawn)."""
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; m = o.data; m.uv_layers.new(name="uv"); m.uv_layers.active = m.uv_layers["uv"]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0005, correct_aspect=True); bpy.ops.object.mode_set(mode="OBJECT")
    m.calc_loop_triangles(); L = m.uv_layers["uv"].data; a3 = a2 = 0
    for t in m.loop_triangles: p, q, r = [L[i].uv for i in t.loops]; a3 += t.area; a2 += abs((q - p).cross(r - p)) / 2
    k *= math.sqrt(a3 / max(a2, 1e-12)); u = np.empty(len(L) * 2, np.float32); L.foreach_get("uv", u); L.foreach_set("uv", u * k); return o
def finish(name, groups, angle=40, sheet=True):
    """[(objects, fineness)] -> one shape with one sheet."""
    out = []
    for i, (L, k) in enumerate(groups): o = K.join(f"g{i}", L, angle); out.append(uvm(o, k) if k else o)
    if SIZE == 0: return out
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in out]; C.view_layer.objects.active = out[0]
    if len(out) > 1: bpy.ops.object.join()
    o = out[0]; o.name = o.data.name = name; o.data.uv_layers.active = o.data.uv_layers["uv"]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=2.5 / max(SIZE, 2048), margin_method="FRACTION"); bpy.ops.object.mode_set(mode="OBJECT")
    o.data.uv_layers["uv"].active_render = True; L = o.data.uv_layers["uv"].data; o.data.calc_loop_triangles(); a2 = a3 = 0
    for t in o.data.loop_triangles: p, q, r = [L[i].uv for i in t.loops]; a3 += t.area; a2 += abs((q - p).cross(r - p)) / 2
    print(name, "filled %.2f, %.1f m2, %d texels a metre" % (a2, a3, SIZE * math.sqrt(a2 / a3)), flush=True)
    K.sheet(o, name, SIZE)
    for n in [u.name for u in o.data.uv_layers if u.name != "uv"]: o.data.uv_layers.remove(o.data.uv_layers[n])
    return [o]
def finish2(name, L, angle=42):
    """Many pieces -> one shape; what each face is stays with it (kind)."""
    kinds = list(SPEC); L = [K.real(o) for o in L]
    for o in L:
        for n in [u.name for u in o.data.uv_layers if u.name != "uv"]: o.data.uv_layers.remove(o.data.uv_layers[n])
        a = o.data.attributes.new("kind", "INT", "FACE"); M_ = [kinds.index(m.name) for m in o.data.materials]; a.data.foreach_set("value", [M_[f.material_index] for f in o.data.polygons])
    o = K.join(name, L, angle); o.data.materials.clear(); o.data.materials.append(dummy("hearth-stone" if name == "stone" else "hearth-wood"))
    for f in o.data.polygons: f.material_index = 0
    o.data.name = name; return o
def keep(objs): D.libraries.write(f"{OUT}/hearth-{PART}.blend", set(objs), fake_user=True)
def pics(V):
    from PIL import Image
    I = []
    for i, (e, a, l) in enumerate(V): f = f"{OUT}/h{PART}{i}.png"; K.look(f, e, a, l, (700, 500), sun=(-.45, -.7, .6) if PART != "sash" else (.3, .8, .5), samples=8); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (1400, 500 * -(-len(I) // 2))); [w.paste(q, (i % 2 * 700, i // 2 * 500)) for i, q in enumerate(I)]; w.save(f"{OUT}/look-{PART}.jpg", quality=86)

# ---- surfaces ----------------------------------------------------------------
def head(name): g = K.G(name); q = g.n("NewGeometry"); g.pos = q.outputs["Position"]; g.nrm = q.outputs["Normal"]; g.isl = q.outputs["Random Per Island"]; return g
def edges(g, r):
    b = g.n("Bevel", {"Radius": r}, samples=6); g.bev = b.outputs[0]; g.near = g.ramp(g.math("SUBTRACT", 1.0, g.n("VectorMath", {0: g.nrm, 1: b.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), .008, .16)
    g.shut = g.math("SUBTRACT", 1.0, g.n("AmbientOcclusion", {"Distance": .16}, samples=8).outputs["AO"])
def dice(g, k): return g.n("TexWhiteNoise", {"W": g.math("ADD", g.math("MULTIPLY", g.isl, 97.0), float(k))}, noise_dimensions="1D").outputs[0]
def grey(g, v): return g.n("CombineColor", {0: v, 1: v, 2: v}).outputs[0]
def end(g, c, r, h, strength=.6, shade=.5):
    c = g.mix(1.0, c, grey(g, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.shut, shade))), "MULTIPLY"); nn = g.n("Bump", {"Strength": strength, "Distance": 1.0, "Height": h, "Normal": g.bev})
    b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": 0.0, "Normal": nn.outputs[0]}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m
def wmap(g, img, sx, sy, off=0.0):
    p = g.n("Mapping", {"Vector": g.n("UVMap", uv_map="w").outputs[0], "Scale": (1 / sx, 1 / sy, 1), "Location": (off, off * 1.7, 0)}); q = g.n("TexImage", {"Vector": p}); q.image = img; return q.outputs[0]
def lum(g, c): return g.n("RGBToBW", {0: c}).outputs[0]
def timber(name, tint, dark, rough=.5, rel=1.0, wear=.5, fresh=False, more=None, size=.75):
    """Wood by its own grain. tint and dark: the wood between and in the grain."""
    g = head(name); edges(g, .005); s, v = K.scan("rough_wood"), K.scan("oak_veneer_01"); a, f = lum(g, wmap(g, s["c"], size, size * 1.3)), lum(g, wmap(g, v["c"], .5, .9, .3)); u = g.n("UVMap", uv_map="w").outputs[0]
    q = g.n("Mapping", {"Vector": u, "Scale": (1, .09, 1)}).outputs[0]; ko = g.n("Mapping", {"Vector": u, "Scale": (3.6, 1.15, 1)}).outputs[0]; vo = g.n("TexVoronoi", {"Vector": ko, "Scale": 1.0, "Randomness": 1.0}); kd = g.math("ADD", vo.outputs["Distance"], g.math("MULTIPLY", g.math("SUBTRACT", g.n("TexNoise", {"Vector": u, "Scale": 45.0, "Detail": 3}).outputs[0], .5), .05)); knot = g.math("MULTIPLY", g.ramp(kd, .062, .035), g.math("GREATER_THAN", g.n("SeparateColor", {0: vo.outputs["Color"]}).outputs[0], .45))
    wa = g.math("ADD", g.math("MULTIPLY", g.n("TexNoise", {"Vector": q, "Scale": 9.0, "Detail": 3}).outputs[0], 34.0), g.math("MULTIPLY", g.ramp(kd, .42, .0), 7.0)); late = g.ramp(g.math("SINE", g.math("MULTIPLY", wa, 6.283)), -.2, .95) # (the year's rings as a board shows them, bent round its knots)
    k = g.ramp(g.math("ADD", g.math("MULTIPLY", a, 1.0), g.math("MULTIPLY", g.math("SUBTRACT", f, .36), 1.3)), .03, .27); c = g.mix(k, (*dark, 1), (*tint, 1)); c = g.mix(g.math("MULTIPLY", late, .5), c, tuple(.62 * x + .38 * y * .6 for x, y in zip(dark, tint)) + (1,)); c = g.mix(1.0, c, grey(g, g.math("ADD", .55, g.math("MULTIPLY", g.math("MINIMUM", a, .32), 2.7))), "MULTIPLY"); c = g.mix(g.math("MULTIPLY", knot, .8), c, tuple(.6 * x for x in dark) + (1,))
    b = g.noise(.55, seed=3); c = g.mix(1.0, c, grey(g, g.math("ADD", .72, g.math("ADD", g.math("MULTIPLY", dice(g, 1), .34), g.math("MULTIPLY", b, .28)))), "MULTIPLY"); m = g.noise(.03, 5, seed=7)
    r = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, k), .2)); r = g.math("ADD", r, g.math("MULTIPLY", g.math("SUBTRACT", b, .5), .3), clamp=True)
    c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.near, g.ramp(g.noise(.12, seed=9), .36, .62)), wear), c, tuple(min(1, 1.25 * q + .02) for q in tint) + (1,)); d = g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", m, .4)), .42, .95), .6); c = g.mix(d, c, tuple(.3 * q for q in dark) + (1,))
    if not fresh: st = g.math("MULTIPLY", g.ramp(g.noise(.16, 7, seed=12), .6, .72), .35); c = g.mix(st, c, tuple(.5 * q for q in dark) + (1,)) # (stains)
    if more: c, r = more(g, c, r)
    return end(g, c, r, g.math("ADD", g.math("MULTIPLY", wmap(g, s["h"], size, size * 1.3), .005 * rel), g.math("MULTIPLY", f, .0006 * rel)), .7, .45)
def butt(name, tint, dark):
    """A sawn end: rings round the heart, checks out from it, the saw's marks."""
    g = head(name); edges(g, .004); u = g.n("UVMap", uv_map="w").outputs[0]; q = g.n("SeparateXYZ", {0: u}); w = g.n("TexNoise", {"Vector": u, "Scale": 14.0, "Detail": 4}).outputs[0]
    l = g.n("VectorMath", {0: u}, operation="LENGTH").outputs["Value"]; yr = g.math("ADD", l, g.math("MULTIPLY", w, .022)); sw = g.math("SINE", g.math("MULTIPLY", g.math("ADD", yr, g.math("MULTIPLY", g.noise(.07, 2, seed=21), .012)), 1500.0)); k = g.math("ADD", g.math("MULTIPLY", g.math("POWER", g.math("MULTIPLY", g.math("ADD", sw, 1.0), .5), 2.4), .62), g.math("MULTIPLY", w, .45)); c = g.mix(k, (*tint, 1), (*dark, 1))
    saw = g.math("SINE", g.math("MULTIPLY", g.math("ADD", q.outputs[0], g.math("ADD", g.math("MULTIPLY", q.outputs[1], .35), g.math("MULTIPLY", w, .006))), 2300.0)); c = g.mix(g.math("MULTIPLY", g.ramp(saw, .1, 1.0), .16), c, (*dark, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(l, .055, .13), .42), c, tuple(.62 * x for x in dark) + (1,)); c = g.mix(g.math("MULTIPLY", g.ramp(l, .012, .002), .7), c, tuple(.5 * x for x in dark) + (1,))
    an = g.math("ARCTAN2", q.outputs[1], q.outputs[0]); v = g.n("CombineXYZ", {0: g.math("MULTIPLY", an, 1.5), 1: g.math("MULTIPLY", l, 3.0), 2: g.math("MULTIPLY", dice(g, 2), 40.0)}).outputs[0]
    n = g.n("TexNoise", {"Vector": v, "Scale": 2.2, "Detail": 3}).outputs[0]; ck = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", n, .5)), .02, .005), g.ramp(l, .008, .03)); c = g.mix(g.math("MULTIPLY", ck, .8), c, (.03, .018, .01, 1)); m = g.noise(.02, 6); c = g.mix(1.0, c, grey(g, g.math("ADD", .5, g.math("MULTIPLY", m, .95))), "MULTIPLY")
    return end(g, c, .85, g.math("SUBTRACT", g.math("MULTIPLY", m, .0025), g.math("MULTIPLY", ck, .004)), .8, .4)
def barky():
    g = head("bark"); edges(g, .003); s = K.scan("pine_bark"); c = g.mix(1.0, wmap(g, s["c"], .5, .55), (.82, .78, .70, 1), "MULTIPLY"); m = g.noise(.05, 6); h = wmap(g, s["h"], .5, .55); c = g.mix(1.0, c, grey(g, g.math("ADD", .55, g.math("MULTIPLY", m, .9))), "MULTIPLY"); c = g.mix(.4, c, g.mix(m, (.10, .062, .038, 1), (.22, .15, .10, 1))); c = g.mix(g.ramp(h, .45, .1), c, (.035, .02, .012, 1))
    return end(g, c, .93, g.math("ADD", g.math("MULTIPLY", h, .009), g.math("MULTIPLY", m, .002)), .9, .45)
def iron(name="forged", c0=(.17, .16, .155), hi=(.46, .43, .40), rust=.45, dull=0.0):
    g = head(name); edges(g, .003); b, m, f = g.noise(.16, seed=1), g.noise(.025, 5, seed=2), g.noise(.006, 3, seed=3); c = g.mix(m, tuple(.6 * q for q in c0) + (1,), tuple(1.35 * q for q in c0) + (1,))
    k = g.math("MULTIPLY", g.ramp(g.math("ADD", g.math("MULTIPLY", b, .6), g.math("MULTIPLY", m, .5)), .56, .72), rust); c = g.mix(k, c, (.24, .10, .045, 1)); e = g.math("MULTIPLY", g.near, g.ramp(m, .3, .6)); c = g.mix(g.math("MULTIPLY", e, .75), c, (*hi, 1)); d = g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", m, .3)), .45, .95), .65); c = g.mix(d, c, (.05, .038, .03, 1))
    r = g.math("SUBTRACT", g.math("ADD", g.math("ADD", .44 + dull, g.math("MULTIPLY", k, .4)), g.math("MULTIPLY", m, .2)), g.math("MULTIPLY", e, .16)); return end(g, c, r, g.math("ADD", g.math("MULTIPLY", g.noise(.022, 2, seed=5), .0022), g.math("MULTIPLY", f, .0005)), .8, .45)

# ---- stones laid in mortar ------------------------------------------------------
def rubble(region, radii, sy=1.38, gap=(.009, .021)):
    """Fieldstones of all sizes, wider than tall, big ones first, none cut square."""
    x0, y0, x1, y1 = region.bounds; P = prep(region.buffer(.02)); S = []
    for r, tries in radii:
        for _ in range(tries):
            x, y = rr(x0, x1), rr(y0, y1); q = r * rr(.82, 1.2)
            if P.contains(Point(x, y)) and all(math.hypot(x - a, (y - b) * sy) > (q + c) * .93 for a, b, c in S): S.append((x, y, q))
    out = []
    for i, (x, y, r) in enumerate(S):
        cell = rect(x - .5, (y - .5) * sy, x + .5, (y + .5) * sy)
        for j, (a, b, c) in enumerate(S):
            dx, dy = a - x, (b - y) * sy; d = math.hypot(dx, dy)
            if j == i or d > .8: continue
            t = (d * d + r * r - c * c) / (2 * d); ux, uy = dx / d, dy / d; m = (x + ux * t, y * sy + uy * t); w = 2.0
            cell = cell.intersection(Polygon([(m[0] - uy * w, m[1] + ux * w), (m[0] + uy * w, m[1] - ux * w), (m[0] + uy * w - ux * w, m[1] - ux * w - uy * w), (m[0] - uy * w - ux * w, m[1] + ux * w - uy * w)]))
            if cell.is_empty: break
        if cell.is_empty: continue
        out.append(sscale(cell, 1, 1 / sy, origin=(0, 0)).intersection(region))
    return [q for q in (soften(c, rr(*gap)) for c in out) if q]
def soften(c, gap, k=None):
    k = R.choice((.02, .035, .05, .08, .12)) if k is None else k
    if c.geom_type != "Polygon": c = max(getattr(c, "geoms", [c]), key=lambda q: q.area)
    c = c.buffer(-gap / 2); r = k * math.sqrt(max(c.area, 0)); c = c.buffer(-r).buffer(r, 4)
    if c.is_empty: return None
    if c.geom_type != "Polygon": c = max(c.geoms, key=lambda q: q.area)
    return c if c.area > .0011 else None
STONES = []
def stone(poly, H, mp, cuts=(), rough=1.0, tilt=.1, deep=-.035, fine=1.0, sides=0):
    """One stone: its outline, how proud it stands, where that is (u, v, height -> the room)."""
    E_ = poly.exterior; n = max(18, min(60, int(E_.length / .017))); c = poly.centroid; cx, cy = c.x, c.y; s = rr(0, 500); B = []
    for i in range(n): p = E_.interpolate(i / n, normalized=True); q = .013 * rough; B.append((p.x + q * fbm((p.x, p.y, s), .06, 4), p.y + q * fbm((p.x, p.y, s + 9), .06, 4)))
    big = min(1.0, math.sqrt(poly.area) / .25); tx, ty = rr(-tilt, tilt), rr(-tilt, tilt); P = [(rr(0, 2 * pi), rr(.3, .85), rr(.35, .8)) for _ in range(4)]; rad = math.sqrt(poly.area / pi)
    prof = [(1.0, deep), *([(1.004, deep * .6), (.995, deep * .25)] if sides else []), (1.0, -.004), (.99, .4), (.962, .74), (.90, .93), (.76, 1), (.52, 1), (.27, 1)]; b = bmesh.new(); uv = b.loops.layers.uv.new("uv"); W_ = []
    def at(t, h, i):
        x, y = lerp(cx, B[i][0], t), lerp(cy, B[i][1], t)
        if h > 0:
            z = H * h + ((x - cx) * tx + (y - cy) * ty) * h
            for a, l, k in P: z = min(z, H * h * 1.06 - max(0, ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) - rad * k) * l * rough) # (faces where it was split)
            z += rough * h * (.013 * big * fbm((x, y, s), .11) + .005 * fbm((x, y, s), .035)); z = max(z, .3 * H * h)
        else: z = h
        return (x, y, z)
    R_ = [[b.verts.new(at(t, h, i)) for i in range(n)] for t, h in prof]; top = b.verts.new(at(0, 1, 0)); D_ = [0.0] * n; UV = {top: (0, 0)}; prev = [top] * n
    N2 = [] # (seen from above as it lies; its sides folded out flat, each away from its own edge)
    for i in range(n): dx, dy = B[(i + 1) % n][0] - B[i - 1][0], B[(i + 1) % n][1] - B[i - 1][1]; l = math.hypot(dx, dy) or 1; k = 1 if (B[i][0] - cx) * dy - (B[i][1] - cy) * dx > 0 else -1; N2.append((k * dy / l, -k * dx / l))
    for L in reversed(R_):
        for i, v in enumerate(L): D_[i] += abs(v.co.z - prev[i].co.z) if prev[0] is not top else 0; UV[v] = ((v.co.x - cx + N2[i][0] * D_[i]) * fine, (v.co.y - cy + N2[i][1] * D_[i]) * fine)
        prev = L
    F = [b.faces.new((A[i], A[(i + 1) % n], B_[(i + 1) % n], B_[i])) for A, B_ in zip(R_, R_[1:]) for i in range(n)] + [b.faces.new((R_[-1][i], R_[-1][(i + 1) % n], top)) for i in range(n)]
    rk = R.choice((0, 0, 1, 1, 2)); th = rr(0, 2 * pi); X0, Y0, W0_, _, S_ = CELL[f"rock{rk}"]; rad2 = max(math.hypot(*q) for q in UV.values()); ks = min(1.0, .515 / rad2); g_ = .52 - rad2 * ks; ox, oy = X0 + .525 + rr(-g_, g_), Y0 + .525 + rr(-g_, g_); ct, st_ = math.cos(th) * ks, math.sin(th) * ks
    for f in F:
        for l in f.loops: q = UV[l.vert]; l[uv].uv = ((ox + q[0] * ct - q[1] * st_) / S_, (oy + q[0] * st_ + q[1] * ct) / S_)
    for u in cuts:
        if min(p[0] for p in B) < u < max(p[0] for p in B): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-5, plane_co=(u, 0, 0), plane_no=(1, 0, 0))
    b.normal_update(); q = Vector((cx, cy, H)); up = Vector(mp(cx, cy, H + .05)) - Vector(mp(cx, cy, H))
    for v in b.verts: v.co = mp(*v.co)
    b.normal_update(); ref = sum((f.normal for f in top.link_faces), Vector())
    if ref.dot(up) < 0: bmesh.ops.reverse_faces(b, faces=b.faces[:])
    m = D.meshes.new("stone"); b.to_mesh(m); b.free(); m.materials.append(ROCK); o = D.objects.new("stone", m); C.scene.collection.objects.link(o); t = R.choice(((1, .96, .90), (1.08, .95, .82), (.88, .90, .93), (.74, .70, .66), (1.18, 1.08, .94), (.98, .84, .72), (.86, .86, .84))); q = rr(.72, 1.2); tone(o, [v * q for v in t]); STONES.append(o); return o
def strip(path, r=.035):
    """A wall going round corners, unrolled: -> (u, v, height) -> the room, where it bends, how long."""
    P = [Vector(p) for p in path]; L = [(b - a).length for a, b in zip(P, P[1:])]; S = [sum(L[:i]) for i in range(len(P))]; T = [(b - a).normalized() for a, b in zip(P, P[1:])]
    def mp(u, v, h):
        i = max(0, min(len(L) - 1, next((k for k in range(len(L)) if u < S[k + 1]), len(L) - 1))); p = P[i] + T[i] * (u - S[i]); t = T[i].copy()
        for k in range(1, len(P) - 1):
            d = (u - S[k]) / r
            if abs(d) < 1: a, b = T[k - 1], T[k]; w = (d + 1) / 2; t = (a * (1 - w) + b * w).normalized(); p = P[k] + (a * -((1 - w) ** 2) + b * w ** 2) * r
        n = Vector((t.y, -t.x)); q = p + n * h; return (q.x, q.y, v) # (left to right as one stands before it: outward is towards the eye)
    return mp, [S[k] + d * r for k in range(1, len(P) - 1) for d in (-1, -.5, 0, .5, 1)], S
def bed(mp, us, vs, holes, amp=.007, k=.45, lay=(0, 0), low=0.0):
    """The mortar between them, only where it shows."""
    import shapely
    whole = unary_union(holes); U = prep(unary_union([p.buffer(-.03) for p in holes])); V, F, I, T = [], [], {}, []
    G2 = shapely.points(*np.meshgrid(us, vs, indexing="ij")); deep = np.where(shapely.contains(whole, G2), shapely.distance(shapely.boundary(whole), G2), 0) # (under a stone it goes down: else its squares lie over the stones' rims)
    def vt(i, j):
        if (i, j) not in I: I[(i, j)] = len(V); u, v = us[i], vs[j]; V.append(mp(u, v, low + amp * fbm((u, v, 3), .06) - min(.034, (.010 + 1.5 * deep[i, j]) if deep[i, j] > 0 else 0))); T.append((u + lay[0], v + lay[1]))
        return I[(i, j)]
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            if not U.contains(rect(us[i], vs[j], us[i + 1], vs[j + 1])): F.append((vt(i, j), vt(i + 1, j), vt(i + 1, j + 1), vt(i, j + 1)))
    o = K.mesh("mortar", V, F, MORTAR); L = o.data.uv_layers.new(name="uv").data
    fold = lambda x, w: abs((x / w) % 2 - 1) * w; X0, Y0, w_, h_, S_ = CELL["mortar"]
    for l in o.data.loops: a, b = T[l.vertex_index]; L[l.index].uv = ((X0 + .01 + fold(a, w_ - .02)) / S_, (Y0 + .01 + fold(b, h_ - .02)) / S_)
    return tone(o, (1, .96, .88))
def steps(a, b, d, must=()): n = max(1, round((b - a) / d)); return sorted(set([round(a + (b - a) * i / n, 5) for i in range(n + 1)] + [round(q, 5) for q in must]))

if PART == "stone":
    ROCK, MORTAR, BRICK = dummy("rock"), dummy("mortar"), dummy("brick"); beds = []; bricks = []; other = []
    # the breast, its sides and front in one; the opening under a flat arch
    mp, cuts, S = strip([(-1.05, 9.14), (-1.05, 8.55), (1.05, 8.55), (1.05, 9.14)]); c = S[1] + 1.05; hole = rect(c - .55, 0, c + .55, 1.122)
    arch = []; W0, W1, n = .64, .74, 7
    for i in range(n):
        a, b = [2 * q / n - 1 for q in (i, i + 1)]; t = 1.345 + .05 * (1 - abs(i - 3) / 3) + rr(-.008, .008); arch.append(Polygon([(c + a * W0, 1.124), (c + b * W0, 1.124), (c + b * W1, t), (c + a * W1, t)]))
    body = rect(0, .04, S[-1], 1.985).difference(unary_union([hole, *arch, rect(c - 1.12, 0, c + 1.12, .27)]))
    cells = rubble(body, [(.165, 260), (.125, 500), (.088, 900), (.058, 1500), (.036, 1500)])
    for p in cells: d = p.distance(hole) < .03; stone(p, rr(.022, .052) * (.7 + .5 * min(1, p.area / .04)), mp, cuts, deep=-.12 if d else -.022, fine=1 if S[1] - .06 < p.centroid.x < S[2] + .06 else .8)
    A = [soften(p, .014, .12) for p in arch]
    for p in A: stone(p, rr(.042, .056), mp, cuts, rough=.7, tilt=.04, deep=-.13)
    beds.append(bed(mp, steps(0, S[-1], .022, [c - .55, c + .55, *cuts]), steps(.04, 1.99, .022, [1.122, .27]), cells + A + [hole.buffer(.013, join_style=2)], low=.012))
    # the stack over it, and the flags on its shoulders
    m2, c2, S2 = strip([(-.75, 9.14), (-.75, 8.52), (.75, 8.52), (.75, 9.14)]); top = Polygon([(-.1, 1.9), (S2[-1] + .1, 1.9), (S2[-1] + .1, 3.50), (S2[2] + .02, 4.055), (S2[1] - .02, 4.055), (-.1, 3.50)]); up = rect(0, 2.0, S2[-1], 4.10).intersection(top); cells = rubble(up, [(.15, 260), (.115, 500), (.08, 900), (.052, 1500), (.034, 1200)])
    for p in cells: stone(p, rr(.02, .048), m2, c2, deep=-.022, fine=(.8 if p.centroid.y < 2.8 else .55) * (1 if S2[1] - .05 < p.centroid.x < S2[2] + .05 else .7))
    beds.append(bed(m2, steps(0, S2[-1], .025, c2), steps(1.99, 4.10, .025), cells + [rect(-.2, 1.8, S2[-1] + .2, 4.2).difference(top.buffer(.03))], lay=(4, 0), low=.012))
    flat = lambda z: (lambda u, v, h: (u, v, z + h)); X = [-1.1, -.70, -.22, .19, .66, 1.1]
    for a, b in zip(X, X[1:]): e = [rr(-.03, .03) for _ in range(2)]; stone(soften(Polygon([(a, 8.44), (b, 8.44), (b + e[0], 8.56), (a + e[1], 8.56)]), .012, .1), .02, flat(2.012), rough=.5, tilt=.03, deep=-.05, sides=1)
    for s in (-1, 1):
        for a, b in ((8.56, 8.86), (8.86, 9.14)): stone(soften(rect(*((.72, a, 1.1, b) if s > 0 else (-1.1, a, -.72, b))), .012, .1), .02, flat(2.012), rough=.5, tilt=.03, deep=-.05, sides=1)
    # the raised hearth: a course of small stones, slabs over it
    m3, c3, S3 = strip([(-1.12, 8.6), (-1.12, 8.045), (1.12, 8.045), (1.12, 8.6)]); cells = rubble(rect(0, .045, S3[-1], .232), [(.12, 120), (.09, 200), (.06, 400), (.036, 500)])
    for p in cells: stone(p, rr(.012, .024), m3, c3)
    beds.append(bed(m3, steps(0, S3[-1], .022, c3), steps(.04, .235, .02), cells, lay=(0, 3), low=.006))
    slabs = [soften(Polygon(q), .013, .07) for q in ([(-1.17, 8.0), (-.52, 7.995), (-.60, 8.32), (-.545, 8.62), (-1.17, 8.62)], [(-.52, 7.995), (.24, 8.0), (.31, 8.29), (-.60, 8.32)], [(-.60, 8.32), (.31, 8.29), (.55, 8.30), (.553, 8.64), (-.545, 8.64)], [(.24, 8.0), (1.17, 7.997), (1.17, 8.27), (.55, 8.30), (.31, 8.29)], [(.55, 8.30), (1.17, 8.27), (1.17, 8.62), (.553, 8.62)])]
    for p in slabs: stone(p, .012, flat(.288), rough=.34, tilt=.004, deep=-.066, sides=1, fine=1.1)
    beds.append(bed(flat(.284), steps(-1.15, 1.15, .03), steps(8.02, 8.64, .03), slabs, amp=.004, lay=(4, 3)))
    # two corbels, chiselled
    for s in (-1, 1):
        q = [(8.57, 1.12), (8.50, 1.13), (8.42, 1.18), (8.36, 1.255), (8.335, 1.30), (8.33, 1.396), (8.57, 1.396)]; L = []
        for i in range(9):
            t = i / 8; w = lerp(-.095, .095, t); k = .9 if i in (0, 8) else 1; L.append([(s * .80 + w, 8.57 - (8.57 - y) * k + .006 * fbm((w, y, z), .05), (z - 1.396) * (k if z < 1.39 else 1) + 1.396 + (.004 * fbm((w + 5, y, z), .05) if z < 1.39 else 0)) for y, z in q])
        o = loft("corbel", L, ROCK); K.mod(o, "BEVEL", width=.008, segments=2, limit_method="ANGLE", angle_limit=.4); other.append(boxed(real(o), "rock1", (.95, .9, .82)))
    # the firebox: burnt brick in courses, the floor of it, the throat
    def wall(w, h, place, d=.02):
        y = 0; r = 0
        while y < h - .02:
            x = -.11 * (r % 2) - rr(0, .02)
            while x < w:
                a, b = max(x, 0), min(x + .213, w)
                if b - a > .025: e = rr(-.003, .004); o = K.box("brick", a, b, -d, .008 + e, y, min(y + .064, h), BRICK, .005, 2); [setattr(v, "co", place @ (v.co + Vector((0, .003 * fbm(v.co + Vector((r, x, 0)), .05), 0)))) for v in o.data.vertices]; K.fix(o); drop(o, [place.to_3x3() @ Vector((0, -1, 0))]); o = real(o); q = rr(.75, 1.15); bricks.append(boxed(o, "brick", (q, q * rr(.88, 1.02), q * rr(.8, 1))))
                x += .222
            y += .073; r += 1
        o = K.mesh("bed", [place @ Vector(p) for p in ((0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h))], [(0, 1, 2, 3)], MORTAR); o.data.update(); o.data.flip_normals() if o.data.polygons[0].normal.dot(place.to_3x3() @ Vector((0, 1, 0))) < 0 else 0; other.append(boxed(o, "mortar", (.8, .74, .66)))
    wall(1.14, .87, Matrix.Translation((.57, 9.028, .3)) @ Matrix.Rotation(pi, 4, "Z")); wall(.44, .87, Matrix.Translation((-.558, 9.045, .3)) @ Matrix.Rotation(-pi / 2, 4, "Z")); wall(.44, .87, Matrix.Translation((.558, 8.605, .3)) @ Matrix.Rotation(pi / 2, 4, "Z"))
    wall(1.13, .42, Matrix.Translation((-.565, 8.625, .305)) @ Matrix.Rotation(pi / 2, 4, "X") @ Matrix.Diagonal((1, 1, -1, 1)))
    other += [boxed(real(q), "mortar", (.8, .74, .66)) for q in (K.box("throat", -.6, .6, 8.60, 9.14, 1.165, 1.2, MORTAR), *[K.box("cheek", *sorted((s * .553, s * .62)), 8.545, 8.63, .28, 1.17, MORTAR, .006) for s in (-1, 1)])]
    o = finish2("stone", STONES + beds + other + bricks, 70); print("stone", K.tris(o))
    if SIZE == 9: pics([((.3, 5.6, 1.5), (0, 8.6, 1.1), 30), ((1.9, 6.6, 1.2), (.5, 8.6, 1.1), 34), ((0, 6.8, 1.9), (0, 8.6, 2.6), 32), ((-.9, 7.3, .9), (-.2, 8.5, .5), 32)]); pass
    keep([o] if PART in ("stone", "wood", "sash") else G_)

WARMW = dict(tint=(.40, .195, .078), dark=(.10, .042, .016))
if PART == "wood":
    old, cut, bark, shelf, split, pale, straw = map(dummy, ("old", "butt", "bark", "shelf", "split", "pale", "straw")); OM = (old, cut)
    door, mantel, logs, small = [], [], [], []
    # the door, standing open: five planks, ledges, a brace; nails and hinges are iron
    y = 2.598; W_ = [.27, .235, .262, .222, .255]
    for i, w in enumerate(W_): door.append(bd(-.7425 + rr(-.002, .002), -.6975 + rr(-.002, .002), y + rr(.0022, .0036), y + w - rr(.0022, .0036), .07 + rr(0, .006), 2.268 + rr(-.004, .004), "z", OM, .006, .003, .14)); y += w
    for z in (.45, 1.85): door.append(bd(-.699, -.662, 2.655, 3.80, z - .062, z + .062, "y", OM, .009, .004, .14, hide=[(-1, 0, 0)]))
    a, b = Vector((0, 2.75, .505)), Vector((0, 3.70, 1.795)); l = (b - a).length; o = bd(-.699, -.664, -.055, .055, 0, l, "z", OM, .009, .004, .14, hide=[(-1, 0, 0)]); t = math.atan2(b.y - a.y, b.z - a.z); o.data.transform(Matrix.Translation((0, a.y, a.z)) @ Matrix.Rotation(-t, 4, "X"))
    for v in o.data.vertices: v.co.z = max(.505, min(1.795, v.co.z)) # (cut to lie against the ledges)
    door.append(o)
    # firewood: split billets, let fall into the cradle
    def billet(r, a, l):
        s = rr(0, 99); L = []; n = 13; na, ns = max(5, int(a / .2)), 6; cr = rr(-.02, .02)
        for i in range(n + 1):
            y = lerp(-l / 2, l / 2, i / n); P = []; off = lambda t, q: .007 * fbm((t * 3, y * .5, s + q), .1) + .0045 * fbm((t, y * .12, s + q), .012); bow = cr * (1 - (2 * y / l) ** 2)
            for k in range(ns): t = k / ns; P.append((t * r, off(t * r, 0) * min(1, t * 5)))
            for k in range(na + 1): w = a * k / na; q = r * (1 + .05 * fbm((w * 2, y, s), .5) + .03 * fbm((w * r * 1.0, y * .4, s), .02)); P.append((math.cos(w) * q, math.sin(w) * q))
            for k in range(ns - 1, 0, -1): t = k / ns; d = off(t * r, 5) * min(1, t * 5); P.append((math.cos(a) * t * r + math.sin(a) * d, math.sin(a) * t * r - math.cos(a) * d))
            L.append([(p[0] + bow, y + (.004 * fbm((p[0], p[1], s), .02) if i in (0, n) else 0), p[1]) for p in P])
        o = loft("billet", L); arc = lambda f: math.hypot(f.center.x - cr * (1 - (2 * f.center.y / l) ** 2), f.center.z) > r * .93
        grain(o, "y", split, pale, Vector((0, 0, 0)), bark, arc); c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices); o.data.transform(Matrix.Translation(-c)); return o
    bpy.ops.rigidbody.world_add(); sc = C.scene; sc.rigidbody_world.substeps_per_frame = 20; sc.rigidbody_world.solver_iterations = 30
    def solid(o, kind, shape="CONVEX_HULL"): C.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); o.rigid_body.collision_shape = shape; o.rigid_body.friction = .75; o.rigid_body.use_margin = True; o.rigid_body.collision_margin = .0008; return o
    pen = [solid(K.box("pen", *b), "PASSIVE") for b in ((1.0, 2.0, 8, 9.6, -.1, .088), (1.0, 1.222, 8, 9.6, 0, 3), (1.778, 2.0, 8, 9.6, 0, 3), (1.0, 2.0, 9.035, 9.6, 0, 3), (1.0, 2.0, 8, 8.625, 0, 3))]
    for k in range(15): r, a = R.choice(((.105, 1.57), (.12, 1.35), (.095, 2.0), (.082, 3.1), (.115, 1.1), (.13, 1.0))); o = billet(r * rr(.92, 1.06), a, rr(.33, .375)); o.location = (1.5 + rr(-.13, .13), 8.83 + rr(-.008, .008), .25 + k * .17); o.rotation_euler = (0, rr(0, 6.3), rr(-.05, .05)); solid(o, "ACTIVE"); o.rigid_body.mass = 2; o.rigid_body.angular_damping = .4; logs.append(o)
    sc.frame_end = 260; sc.rigidbody_world.point_cache.frame_end = 260
    for f in range(1, 261): sc.frame_set(f)
    g = C.evaluated_depsgraph_get(); M_ = [o.evaluated_get(g).matrix_world.copy() for o in logs]
    for o in logs + pen: C.view_layer.objects.active = o; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.ops.rigidbody.object_remove()
    [D.objects.remove(o) for o in pen]
    for o, m in zip(logs, M_): o.matrix_world = m
    print("stack: up to %.2f, x %.2f..%.2f" % (max(m.translation.z for m in M_), min(m.translation.x for m in M_), max(m.translation.x for m in M_)))
    # chips and bark on the slabs and the floor
    for k in range(46):
        l, w = rr(.012, .06), rr(.004, .016); h = k < 18; x, y, z = (rr(.35, 1.1), rr(8.08, 8.5), .3015) if h else (rr(1.05, 1.9), rr(8.3, 8.62), .0615); t = rr(0, 6.3)
        L = [[(q * w * s_ * rr(.7, 1.1), p * l, max(0, zz * rr(.6, 1.3))) for q, zz in ((-1, 0), (1, 0), (.6, .0035), (-.6, .003))] for p, s_ in ((-.5, .3), (-.2, 1), (.25, .9), (.5, .15))]; o = loft("chip", L); grain(o, "y", R.choice((split, split, bark)), pale); o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(t, 4, "Z")); small.append(o)
    # the rail with its pegs by the door; the hearth brush: handle and bristles
    small.append(bd(.80, 1.315, 2.546, 2.583, 1.80, 1.898, "x", OM, .008, .003, .1, hide=[(0, -1, 0)]))
    for x in (.84, 1.0, 1.16, 1.275): o = K.lathe("peg", [(0, 0), (.0095, .001), (.008, .03), (.0075, .05), (.013, .058), (.0145, .066), (.011, .074), (0, .077)], None, 12, "y"); grain(o, "y", old, cut); o.data.transform(Matrix.Translation((x, 2.58, 1.845)) @ Matrix.Rotation(.2, 4, "X")); small.append(o)
    BX, BY = -1.42, 8.60; o = K.lathe("handle", [(0, .69), (.008, .688), (.011, .67), (.0085, .62), (.0095, .5), (.0085, .40), (.013, .375), (.019, .36), (.02, .335), (0, .334)], None, 14, "z", (BX + .085, BY, 0)); grain(o, "z", old, cut); small.append(o)
    for k in range(70): a, q = k * 2.4, .017 * math.sqrt((k + .5) / 70); e = 1.9 + rr(-.3, .4); o = K.tube("hair", [(BX + .085 + q * math.cos(a), BY + q * math.sin(a), .345), (BX + .085 + q * e * .8 * math.cos(a), BY + q * e * .8 * math.sin(a), .28), (BX + .085 + q * e * math.cos(a + .2), BY + q * e * math.sin(a + .2), .205 + rr(0, .02))], .0021, None, 4); grain(o, "z", straw, straw); small.append(o)
    o = finish2("timber", door + mantel + logs + small); print("timber", K.tris(o))
    if SIZE == 9: pics([((1.4, 5.0, 1.5), (-.7, 3.2, 1.1), 28), ((.2, 6.9, 1.75), (.1, 8.4, 1.45), 32), ((1.9, 7.5, .9), (1.5, 8.8, .25), 40), ((-1.1, 8.0, 1.62), (-1.0, 8.4, 1.5), 28), ((1.05, 3.4, 1.8), (1.05, 2.55, 1.84), 40), ((-1.9, 7.7, .6), (-1.42, 8.6, .4), 40)]); pass
    keep([o] if PART in ("stone", "wood", "sash") else G_)

# ---- the windows: (from, to, bottom, top, turn into the room, whether its u runs backwards, bars) ----
def turned(wall): return {"front": Matrix.Translation((0, 2.2, 0)), "back": Matrix.Translation((0, 9.4, 0)) @ Matrix.Rotation(pi, 4, "Z"), "left": Matrix.Translation((-4.4, 0, 0)) @ Matrix.Rotation(-pi / 2, 4, "Z"), "right": Matrix.Translation((4.4, 0, 0)) @ Matrix.Rotation(pi / 2, 4, "Z")}[wall]
WIN = [("front", 1.45, 3.35, .8625, 2.2875), ("back", 1.7, 3.1, 1.1475, 2.2875), ("left", -5.2, -3.6, 1.005, 2.145), ("right", -4.6, -3.2, 1.29, 2.145)]
def spans(): # (u runs to the right as one stands outside)
    for w, a, b, y0, y1 in WIN: a, b = (a, b) if w in ("front", "left") else (-b, -a); yield w, a, b, y0, y1, max(2, round((b - a) / .62)), turned(w)
if PART == "sash":
    trim, cut, inner, putty = map(dummy, ("trim", "butt", "inner", "putty")); TM, SM = (trim, cut), (inner, cut); walls = []
    for w, a0, a1, y0, y1, nu, M in spans():
        L = []; c, m, W_, hh = (a0 + a1) / 2, (y0 + y1) / 2, a1 - a0, y1 - y0; add = lambda *a, **k: L.append(bd(*a, **k))
        # the lining: the logs' cut ends boarded over, two boards deep
        for s, e in ((-1, a0), (1, a1)):
            x = sorted((e + s * .012, e - s * .025)); add(*x, -.03, .186, y0, y1, "z", TM, .005, .002, hide=[(s, 0, 0)]); add(*x, .188, .41, y0, y1, "z", TM, .005, .002, hide=[(s, 0, 0)])
            add(*sorted((e - s * .02, e - s * .04)), .176, .198, y0 + .043, y1 - .047, "z", SM, .006, .001) # the bead the sash shuts on
            x = sorted((e + s * .115, e - s * .015)); add(*x, .355, .392, y0 + .003, y1 + .004, "z", TM, .006, .004, hide=[(0, -1, 0)])
        for z0, z1, h in ((y1 - .047, y1 + .012, 1), (y0 - .012, y0 + .043, -1)): add(a0 - .02, a1 + .02, -.03, .186, z0, z1, "x", TM, .005, .002, hide=[(0, 0, h)]); add(a0 - .02, a1 + .02, .188, .41 if h > 0 else .335, z0, z1, "x", TM, .005, .002, hide=[(0, 0, h)])
        add(a0 + .02, a1 - .02, .176, .198, y1 - .067, y1 - .045, "x", SM, .006, .001)
        add(a0 - .15, a1 + .15, .355, .398, y1 + .005, y1 + .142, "x", TM, .006, .004, hide=[(0, -1, 0)]); add(a0 - .165, a1 + .165, .355, .424, y1 + .143, y1 + .165, "x", TM, .008, .003, hide=[(0, -1, 0)])
        worn = lambda p: (p[0], p[1], p[2] - (.004 * math.exp(-((p[0] - c - .1) / .3) ** 2) if p[2] > y0 - .02 and p[1] > .45 else 0)) # (elbows)
        add(a0 - .17, a1 + .17, .33, .53, y0 - .0425, y0 + .0025, "x", TM, .012, .003, .1, wear=worn); add(a0 - .10, a1 + .10, .355, .384, y0 - .13, y0 - .043, "x", TM, .006, .003, hide=[(0, -1, 0)])
        # the sash: stiles, rails, and bars moulded within, puttied without
        for s, e in ((1, a0 + .026), (-1, a1 - .026)): add(*sorted((e, e + s * .045)), .127, .174, y0 + .045, y1 - .049, "z", SM, .005, .001)
        ins = ((a0 + .071, a1 - .071)); add(*ins, .127, .174, y0 + .045, y0 + .108, "x", SM, .005, .001); add(*ins, .127, .174, y1 - .097, y1 - .049, "x", SM, .005, .001)
        prof = [(-.014, .001), (-.0125, .008), (-.007, .011), (-.0045, .019), (.0045, .019), (.007, .011), (.0125, .008), (.014, .001), (.013, -.004), (.004, -.018), (-.004, -.018), (-.013, -.004)]
        def bar(p, q, ax, k=0):
            o = loft("bar", [[(a[0] + u, .15 + v + k, a[1]) if ax == "z" else (a[0], .15 + v + k, a[1] + u) for u, v in prof] for a in (p, lerp2(p, q, .33), lerp2(p, q, .67), q)]); grain(o, ax, *SM); L.append(o)
        lerp2 = lambda p, q, t: (lerp(p[0], q[0], t), lerp(p[1], q[1], t)); hz = m + hh * .16; z0, z1 = y0 + .104, y1 - .093; stops = [a0 + .068]
        for i in range(1, nu):
            u = a0 + W_ * i / nu
            if i * 2 == nu: # two leaves meeting
                for s in (-1, 1): add(*sorted((u + s * .001, u + s * .031)), .127, .174, z0, z1, "z", SM, .004, .001)
                add(u - .012, u + .012, .172, .184, z0, z1, "z", SM, .004, .001); stops += [u - .03, None, u + .03]
            else: bar((u, z0), (u, z1), "z"); stops += [u - .012, None, u + .012]
        stops.append(a1 - .068); P = [q for q in stops if q is not None]
        for a, b in zip(P[::2], P[1::2]): bar((a - .002, hz), (b + .002, hz), "x")
        for a, b in zip(P[::2], P[1::2]): # putty round every pane, outside
            for c0, c1 in ((z0 + .002, hz - .012), (hz + .012, z1 - .002)):
                for p, q, n in (((a, c0), (b, c0), (0, 1)), ((a, c1), (b, c1), (0, -1)), ((a, c0), (a, c1), (1, 0)), ((b, c0), (b, c1), (-1, 0))):
                    N_ = max(2, int(math.dist(p, q) / .07)); L.append(boxed(loft("putty", [[(lerp(p[0], q[0], i / N_) + n[0] * u * w_, .1495 - v, lerp(p[1], q[1], i / N_) + n[1] * u * w_) for u, v in ((0, 0), (.0105, 0), (.0085, .0015), (0, .0115))] for i in range(N_ + 1) for w_ in (1 + .22 * fbm((i * .9, p[0], p[1]), 1),)], putty), "mortar"))
        o = finish2("win", L); o.data.transform(M); walls.append(o)
    # the doorway: jambs, the strip it shuts on, casings, a sill walked hollow
    L = []; add = lambda *a, **k: L.append(bd(*a, **k)); Y = 2.2875
    for s in (-1, 1):
        add(*sorted((s * .608, s * .627)), 2.21, 2.61, .055, Y - .022, "z", TM, .004, .001, hide=[(s, 0, 0)]); add(*sorted((s * .59, s * .609)), 2.322, 2.358, .07, Y - .04, "z", SM, .005, .001); add(*sorted((s * .632, s * .775)), 2.555, 2.594, .06, Y + .005, "z", TM, .006, .004, hide=[(0, -1, 0)])
    add(-.625, .625, 2.21, 2.61, Y - .042, Y - .023, "x", TM, .004, .001, hide=[(0, 0, 1)]); add(-.60, .60, 2.322, 2.358, Y - .06, Y - .041, "x", SM, .005, .001); add(-.83, .83, 2.555, 2.600, Y + .006, Y + .155, "x", TM, .006, .004, hide=[(0, -1, 0)]); add(-.845, .845, 2.555, 2.624, Y + .156, Y + .178, "x", TM, .008, .003, hide=[(0, -1, 0)])
    add(-.622, .622, 2.22, 2.52, .05, .078, "x", TM, .008, .002, .06, hide=[(0, 0, -1)], wear=lambda p: (p[0], p[1], p[2] - (.014 * math.exp(-((p[0] - .06) / .27) ** 2) if p[2] > .065 else 0)))
    walls.append(finish2("door", L)); o = K.join("sash", walls, 42); o.data.name = "sash"; print("sash", K.tris(o))
    if SIZE == 9: pics([((1.6, 5.4, 1.6), (1.6, 2.4, 1.5), 28), ((2.0, 3.3, 1.5), (1.5, 2.4, 1.0), 30), ((2.7, 3.2, 1.75), (2.4, 2.35, 1.75), 45), ((-2.4, 4.4, 1.6), (-4.2, 4.4, 1.5), 32)]); pass
    keep([o] if PART in ("stone", "wood", "sash") else G_)

if PART == "iron":
    I = iron(); used = iron("used", (.22, .205, .195), (.62, .58, .53), .3); burnt = iron("burnt", (.062, .052, .046), (.13, .105, .088), .85, .30); brass = iron("brass", (.50, .33, .13), (.80, .60, .30), .1); A, S_ = [], []; rod = lambda P, r, m=I, s=12, L=A: L.append(K.tube("rod", P, r, m, s))
    def bez(P, n=8): return [tuple(sum((Vector(p) * math.comb(len(P) - 1, i) * (1 - t) ** (len(P) - 1 - i) * t ** i for i, p in enumerate(P)), Vector())) for t in [k / n for k in range(n + 1)]]
    def flatbar(P, w, t, m=I, up=(0, 1, 0), L=A):
        """Bar iron bent along points: w wide along up, t thick."""
        P = [Vector(p) for p in P]; u = Vector(up); O = []
        for i, p in enumerate(P): d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); v = d.cross(u).normalized(); W_ = w[i] if isinstance(w, (list, tuple)) else w; b = min(t, W_) * .3; O.append([tuple(p + u * x + v * y) for x, y in ((W_ / 2, -t / 2 + b), (W_ / 2, t / 2 - b), (W_ / 2 - b, t / 2), (-W_ / 2 + b, t / 2), (-W_ / 2, t / 2 - b), (-W_ / 2, -t / 2 + b), (-W_ / 2 + b, -t / 2), (W_ / 2 - b, -t / 2))])
        L.append(loft("flat", O, m))
    nail = lambda p, r, s, m=used, L=S_: L.append(ball(p, r, m, s, 7))
    # fire dogs, the grate, the bar the arch rests on
    for s in (-1, 1):
        x = s * .33; flatbar([(x, 8.60, .352), (x + s * .002, 8.606, .42), (x + s * .003, 8.604, .50), (x + s * .001, 8.601, .57), (x, 8.60, .628)], [.036, .030, .027, .025, .022], .024, burnt, (1, 0, 0)); A.append(K.lathe("knob", [(0, .62), (.020, .622), (.0215, .630), (.016, .640), (.024, .650), (.033, .664), (.035, .676), (.030, .692), (.018, .704), (.008, .709), (0, .711)], burnt, 18, "z", (x, 8.60, 0))); A.append(K.lathe("collar", [(.012, .470), (.0225, .471), (.0245, .478), (.0225, .485), (.012, .486)], burnt, 12, "z", (x, 8.604, 0)))
        flatbar(bez([(x - .115, 8.575, .303), (x - .09, 8.585, .30), (x - .06, 8.60, .375), (x, 8.60, .365), (x + .06, 8.60, .375), (x + .09, 8.585, .30), (x + .115, 8.575, .303)], 14), .030, .017, burnt, (0, 1, 0)); flatbar([(x, 8.60, .362), (x, 8.75, .36), (x, 8.95, .357), (x, 8.985, .345), (x, 8.99, .318)], .02, .016, burnt, (1, 0, 0)); A.append(ring((x, 8.578, .53), .017, .0032, used, (0, 1, 0)))
    for z in (.395, .445): rod([(-.33, 8.60, z), (-.17, 8.599, z - .003), (.03, 8.597, z - .0085), (.2, 8.599, z - .004), (.33, 8.60, z)], .0098, burnt)
    for i in range(7): x = lerp(-.27, .27, i / 6); rod([(x, 8.60, .447), (x, 8.602, .35), (x * 1.02, 8.64, .338), (x * 1.02, 8.80, .331 - .004 * rr(0, 1)), (x * 1.02, 8.96, .336)], .0088 * rr(.88, 1.08), burnt, 8)
    A.append(K.box("lintel", -.62, .62, 8.545, 8.66, 1.108, 1.124, burnt, .003))
    # the cradle the wood lies in
    for y in (8.70, 8.96): flatbar([(1.205, y, .54), (1.206, y, .3), (1.21, y, .115), (1.222, y, .09), (1.245, y, .081), (1.5, y, .078), (1.755, y, .081), (1.778, y, .09), (1.79, y, .115), (1.794, y, .3), (1.795, y, .54)], .024, .007, I, (0, 1, 0))
    for x, q in ((1.205, -1), (1.795, 1)):
        for y in (8.70, 8.96): A.append(ball((x, y, .548), .0125, used)); flatbar([(x, y, .108), (x + q * .012, y, .085), (x + q * .025, y, .064)], .022, .007, I, (0, 1, 0))
        rod([(x, 8.70, .52), (x, 8.83, .524), (x, 8.96, .52)], .006)
    # poker, shovel and brush on their stand
    X, Y = -1.42, 8.60; A.append(K.lathe("foot", [(0, .062), (.112, .062), (.118, .068), (.115, .078), (.09, .084), (.045, .09), (.02, .10), (.014, .12), (0, .12)], I, 30, "z", (X, Y, 0)))
    P = [[(X + .0075 * math.cos(a + z * 26 * (0 if z < .2 or z > .62 else 1)) , Y + .0075 * math.sin(a + z * 26 * (0 if z < .2 or z > .62 else 1)), z) for a in (0, pi / 2, pi, 1.5 * pi)] for z in [.1 + i * .0135 for i in range(51)]]; A.append(loft("post", P, I)); A.append(ball((X, Y, .795), .019, used, (1, 1, 1.15), 12)); A.append(ring((X, Y, .832), .021, .004, used, (0, 1, 0)))
    for k in range(3): a = (0, 2.2, 4.1)[k]; q = Vector((math.cos(a), math.sin(a), 0)); o = Vector((X, Y, .70)); rod([tuple(o + q * t + Vector((0, 0, z))) for t, z in ((0, 0), (.04, .008), (.075, 0), (.09, -.018), (.100, -.014), (.104, .002))], .0045)
    q = Vector((math.cos(2.2), math.sin(2.2), 0)) * .092 + Vector((X, Y, 0)); rod([(q.x, q.y, .66), (q.x + .001, q.y, .4), (q.x, q.y, .16)], .006, used); rod(bez([(q.x, q.y, .17), (q.x, q.y, .13), (q.x - .004, q.y + .004, .115)], 4), .0065, used); rod(bez([(q.x, q.y, .19), (q.x - .03, q.y + .01, .18), (q.x - .035, q.y + .012, .215)], 5), .005, used); A.append(ring((q.x, q.y, .682), .020, .0045, used, (.3, 1, 0)))
    q = Vector((math.cos(4.1), math.sin(4.1), 0)) * .092 + Vector((X, Y, 0)); rod([(q.x, q.y, .66), (q.x, q.y - .001, .45), (q.x, q.y, .285)], .006, used); A.append(ring((q.x, q.y, .682), .020, .0045, used, (.3, 1, 0)))
    pan = [[(q.x + u * w, q.y - .004 + .022 * (abs(u) ** 3) * k + d, z) for u in [-1 + j / 5 for j in range(11)]] for z, w, k, d in ((.30, .012, 0, .004), (.275, .040, .8, .002), (.24, .053, 1, 0), (.17, .056, 1, 0), (.12, .055, .7, .002), (.112, .053, .5, .003))]; o = K.mesh("pan", [v for L in pan for v in L], [(i * 11 + j, i * 11 + j + 1, i * 11 + j + 12, i * 11 + j + 11) for i in range(5) for j in range(10)], burnt); K.mod(o, "SOLIDIFY", thickness=.0022); A.append(o); S_.append(ring((X + .092, Y, .70), .012, .0022, used, (0, 1, 0)))
    # rods and rings over the windows, a turn-button and hinges on each sash
    for w, a0, a1, y0, y1, nu, M in spans():
        L = []
        if w != "right":
            z = y1 + .2; rod([(a0 - .34, .55, z), ((a0 + a1) / 2, .55, z - .004), (a1 + .34, .55, z)], .0125, I, 16, L)
            for s, e in ((-1, a0 - .34), (1, a1 + .34)): L.append(K.lathe("finial", [(0, 0), (.015, 0), (.016, .008), (.010, .014), (.012, .022), (.022, .036), (.024, .048), (.017, .064), (.006, .078), (0, .082)], I, 14, "x", (0, 0, 0))); L[-1].data.transform(Matrix.Translation((e, .55, z)) @ Matrix.Diagonal((s, 1, 1, 1))); L[-1].data.flip_normals() if s < 0 else 0
            for e in (a0 - .27, a1 + .27): rod(bez([(e, .36, z - .055), (e, .47, z - .075), (e, .55, z - .05), (e, .55, z - .012)], 8), .0065, I, 12, L); rod([(e, .55 + .018 * math.cos(t), z - .001 + .018 * math.sin(t)) for t in [pi + i * pi / 6 for i in range(7)]], .005, I, 6, L); L.append(K.box("plate", e - .014, e + .014, .345, .362, z - .10, z - .012, I, .003)); [L.append(ball((e, .364, z - .056 + d), .006, used, (1, .5, 1), 7)) for d in (-.03, .03)]
            for s, e in ((-1, a0 - .15), (1, a1 + .15)):
                for i in range(8): u = e + lerp(-.18, .18, (i + rr(.2, .8)) / 8); t = rr(-.25, .25); L.append(ring((u, .55, z - .0095), .0225, .0028, I, (math.cos(t), math.sin(t), 0), 12, 5))
        e = (a0 + a1) / 2 if nu % 2 == 0 else a1 - .048; z = (y0 + y1) / 2 - .06; f = .185 if nu % 2 == 0 else .175; L += [K.box("catch", e - .011, e + .011, f - .002, f + .003, z - .035, z + .035, used, .002), ball((e, f + .005, z), .008, used, (1, .8, 1), 9)]; rod(bez([(e, f + .008, z), (e - .025, f + .012, z + .004), (e - .05, f + .018, z - .008)], 6), .0045, used, 8, L); L.append(ball((e - .052, f + .018, z - .009), .0075, used, seg=9)); [nail((e, f + .003, z + d), .0036, (1, .5, 1), L=L) for d in (-.026, .026)]
        for z in (y0 + .22, y1 - .22): rod([(a0 + .026, .178, z - .035), (a0 + .026, .178, z + .035)], .0055, used, 8, L); L.append(K.box("leaf", a0 + .028, a0 + .062, .172, .1765, z - .03, z + .03, used, .0015)); [nail((a0 + .048, .1765, z + d), .0035, (1, .5, 1), L=L) for d in (-.02, .02)]
        o = K.join("fittings", L, 45); o.data.transform(M); A.append(o)
    # the door's: long straps, nails clenched through the ledges, latch and handle on both sides
    for z in (.45, 1.85):
        x = -.6575; T = [(2.612, .030), (2.64, .046), (2.75, .044), (3.0, .038), (3.25, .031), (3.42, .024), (3.455, .019), (3.475, .032), (3.50, .043), (3.525, .036), (3.55, .016), (3.565, .004)]; flatbar([(x + .0012 * fbm((y, z, 0), .1), y, z + .0015 * fbm((y, z, 5), .15)) for y, w in T], [w for y, w in T], .0065, I, (0, 0, 1))
        rod([(-.655, 2.602, z - .034), (-.655, 2.602, z + .034)], .0125, used, 12); rod([(-.655, 2.602, z + .034), (-.655, 2.602, z + .052)], .0075, used, 8); flatbar([(-.655, 2.600, z - .05), (-.690, 2.599, z - .05), (-.76, 2.599, z - .05)], .034, .007, I, (0, 0, 1)); [nail((q, 2.605, z - .05), .0065, (1, .5, 1)) for q in (-.70, -.74)]
        for y in (2.67, 2.80, 2.96, 3.13, 3.30, 3.50): nail((x + .003, y + rr(-.006, .006), z + rr(-.004, .004)), .0085, (.5, 1, 1))
        for y in (2.70, 2.91, 3.05, 3.18, 3.32, 3.42, 3.56, 3.66, 3.77): [nail((-.662, y + rr(-.01, .01), z + d + rr(-.006, .006)), .0052, (.45, 1, 1)) for d in (-.044, .044)]
        for y in (2.70, 2.93, 3.17, 3.41, 3.72): [nail((-.7435, y + rr(-.02, .02), z + d + rr(-.006, .006)), .0065, (.45, 1, 1), I) for d in (-.035, .035)]
    for t in (.15, .38, .62, .85): nail((-.664, lerp(2.75, 3.70, t), lerp(.505, 1.795, t)), .006, (.45, 1, 1))
    for s, x in ((1, -.6975), (-1, -.7425)):
        y, z = 3.775, 1.06; T = [(-.135, .006), (-.125, .030), (-.105, .044), (-.085, .026), (-.07, .022), (.07, .022), (.085, .028), (.105, .046), (.125, .03), (.137, .006)]; flatbar([(x + s * .002, y, z + a) for a, w in T], [w for a, w in T], .005, I, (0, 1, 0)); rod(bez([(x + s * .004, y, z - .08), (x + s * .055, y, z - .085), (x + s * .062, y, z), (x + s * .055, y, z + .085), (x + s * .004, y, z + .08)], 12), .0075, used, 10); [nail((x + s * .005, y, z + a), .0055, (.5, 1, 1)) for a in (-.108, .108)]
        if s > 0: flatbar([(x + .008, 3.60, z + .145), (x + .008, 3.72, z + .146), (x + .008, 3.862, z + .145)], [.016, .02, .018], .007, used, (0, 0, 1)); flatbar([(x + .003, 3.69, z + .118), (x + .016, 3.69, z + .122), (x + .017, 3.69, z + .17), (x + .003, 3.69, z + .176)], .012, .004, I, (0, 1, 0)); nail((x + .013, 3.60, z + .145), .008, (.6, 1, 1))
        else: flatbar(bez([(x - .003, y, z + .15), (x - .03, y, z + .152), (x - .045, y, z + .135)], 5), [.012, .02, .026, .028, .026, .018], .004, used, (0, 1, 0))
    # keys on the rail
    for x, n in ((1.16, 3), (1.275, 1)):
        z = 1.83; S_.append(ring((x, 2.625, z), .017, .0013, used, (0, 1, .15), 18, 5))
        for k in range(n): t = (k - (n - 1) / 2) * .28 + rr(-.05, .05); l = rr(.05, .075); m = brass if k == 1 else used; o = K.join("key", [ring((0, 0, -.012), .0095, .0022, m, (0, 1, 0), 12, 5), K.tube("s", [(0, 0, -.021), (0, 0, -.021 - l)], .0026, m, 8), K.box("bit", .001, .013, -.0013, .0013, -.021 - l, -.021 - l + .014, m, .0004)], 45); o.data.transform(Matrix.Translation((x + .003 * k, 2.625 + .004 * k, z - .012)) @ Matrix.Rotation(t, 4, "Y")); S_.append(o)
    G_ = finish("metal-iron", [(A, 1), (S_, 1.4)], 45)
    if SIZE == 9: pics([((.4, 7.5, .8), (0, 8.6, .5), 45), ((-1.1, 7.7, .7), (-1.42, 8.6, .45), 45), ((.3, 3.9, 1.3), (-.7, 3.2, 1.1), 40), ((2.9, 3.4, 2.3), (3.2, 2.6, 2.4), 40)]); pass
    keep([o] if PART in ("stone", "wood", "sash") else G_)

# ---- the roof's timbers: peeled logs, two trusses pegged and strapped ----
if PART == "beam":
    pole = timber("pole", (.42, .225, .10), (.13, .058, .024), .6, 1.5, .25, size=.9); cut = butt("butt", (.34, .20, .10), (.17, .085, .036)); strap = iron("strap", (.10, .09, .085), (.24, .22, .20), .5); P_ = []
    def log(a, b, r, r1=None, n=12, step=.24, flat=(), part=0):
        """A peeled log from a to b: tapering, a little crooked, the drawknife's facets and its knots on it. flat: [(way, how deep)] where it is hewn."""
        a, b = Vector(a), Vector(b); l = (b - a).length; s = rr(0, 200); N_ = max(4, int(l / step)); L = []; r1 = r1 or r * .9; kn = [(rr(0, l), rr(0, 2 * pi)) for _ in range(int(l * 2.2))]
        for i in range(N_ + 1):
            z = l * i / N_; q = lerp(r, r1, i / N_); bow = Vector((fbm((z, s, 0), 1.6), fbm((z, s, 9), 1.6))) * r * .22 * math.sin(pi * i / N_); O = []
            for j in range(n): w = 2 * pi * j / n; d = q * (1 + .05 * fbm((math.cos(w), math.sin(w), z * .8 + s), .8)); d += sum(.16 * r * math.exp(-((z - kz) / .06) ** 2 - ((math.cos(w - kw) - 1) * 6) ** 2) for kz, kw in kn); O.append((bow.x + d * math.cos(w), bow.y + d * math.sin(w), z))
            L.append(O)
        o = loft("log", L); m = o.data; [m.materials.append(k) for k in (pole, cut)]; U = m.uv_layers.new(name="w"); u0, v0 = rr(0, 9), rr(0, 9)
        for f in m.polygons:
            if abs(f.normal.z) > .8:
                f.material_index = 1
                for i in f.loop_indices: U.data[i].uv = m.vertices[m.loops[i].vertex_index].co.xy
                continue
            c = math.atan2(f.center.y, f.center.x)
            for i in f.loop_indices: p = m.vertices[m.loops[i].vertex_index].co; w = math.atan2(p.y, p.x); w += 2 * pi * round((c - w) / (2 * pi)); U.data[i].uv = (w * r + u0, p.z + v0)
        m.transform(Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rr(0, 6), 4, "Z")); return tag(o, part)
    def tag(o, part): o.data.attributes.new("part", "INT", "FACE").data.foreach_set("value", [part] * len(o.data.polygons)); P_.append(o); return o
    CY, T = 5.8, 3 / 3.6; X = [-3.8 + .95 * i for i in range(9)]
    for k in range(3): log((X[k], CY + 3.5, 6.1 - 3.5 * T), (X[k], CY - .03, 6.1 + .025), .066, .056, part=1 + k)
    log((-4.1, CY, 6.02), (4.1, CY, 6.02), .148, .132, 16, .26, part=9)
    x = -2.2; log((x, 2.5, 3.35), (x, 9.1, 3.35), .138, .124, 16, .22, part=8); log((x, CY, 3.42), (x, CY, 5.96), .098, .09, 14, .2, part=8)
    for s in (-1, 1): log((x, CY + s * 3.22, 3.40), (x, CY + s * .02, 5.93), .088, .078, 12, .24, part=8); log((x, CY + s * .05, 3.62), (x, CY + s * 1.42, 4.74), .062, .056, 12, .2, part=8)
    def bar(P, w, t, up):
        P = [Vector(p) for p in P]; u = Vector(up); O = []
        for i, p in enumerate(P): v = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized().cross(u).normalized(); O.append([tuple(p + u * a + v * b) for a, b in ((w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2), (-w / 2, -t / 2))])
        o = loft("strap", O, strap); K.mod(o, "BEVEL", width=.0015, segments=1, limit_method="ANGLE"); tag(real(o), 8)
    for q in (-1, 1): # straps: a stirrup from the post round the tie, a heel strap over each foot
        bar([(x + q * .101, CY, 3.92), (x + q * .104, CY, 3.60), (x + q * .143, CY, 3.42), (x + q * .143, CY, 3.30), (x + q * .11, CY, 3.225), (x, CY, 3.203)], .055, .007, (0, 1, 0))
        for z in (3.88, 3.70): tag(ball((x + q * .106, CY, z), .015, strap, (.7, 1, 1), 8), 8)
        for s in (-1, 1):
            d = Vector((0, -s * 3.2, 2.53)).normalized(); c = Vector((x, CY + s * 2.93, 3.52)); bar([tuple(c + d.cross(Vector((1, 0, 0))) * (.10 * a) + Vector((q * b, 0, 0)) - Vector((0, 0, e))) for a, b, e in ((s, 0, 0), (s * .9, .06, 0), (s * .4, .096, 0), (0, .10, .03), (0, .132, .14), (0, .142, .22), (0, .10, .30), (0, 0, .315))], .05, .006, (0, 1, 0)); tag(ball((x + q * .15, CY + s * 2.93, 3.36), .014, strap, (.7, 1, 1), 8), 8)
    G_ = finish("beam", [(P_, 1)], 45)
    if SIZE == 0: pics([((.6, 5.2, 1.7), (-2.6, 6.4, 3.9), 26), ((-1.0, 6.6, 3.0), (-2.2, 5.8, 3.6), 32), ((-1.1, 7.6, 2.9), (-2.2, 8.75, 3.45), 34), ((-.4, 5.0, 4.2), (-3.4, 6.6, 5.2), 34)]); sys.exit()
    o = G_[0]; L = [o]; turn = Matrix.Translation((0, 2 * CY, 0)) @ Matrix.Rotation(pi, 4, "Z")
    def again(part, M):
        b = bmesh.new(); b.from_mesh(o.data); k = b.faces.layers.int["part"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[k] != part], context="FACES"); me = D.meshes.new("again"); b.to_mesh(me); b.free(); me.materials.append(o.data.materials[0]); me.transform(M); n = D.objects.new("again", me); C.scene.collection.objects.link(n); L.append(n)
    again(8, turn)
    for i in range(3, 9): k = (i * 2 + i // 3) % 3; again(1 + k, Matrix.Translation((X[i] - X[k], 0, 0)))
    for i in range(9): k = (i + 1) % 3; again(1 + k, Matrix.Translation((X[i] + X[k], 0, 0)) @ turn)
    q = K.join("beam", L, 45); q.name = q.data.name = "beam"; q.data.attributes.remove(q.data.attributes["part"]); keep([q])

# ---- the two sheets of scans ----
if PART == "sheets":
    from PIL import Image
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 4096; H_ = T // 2; lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, 1) ** (1 / 2.4) - .055)
    pic = lambda n, k, z: np.asarray(Image.open(f"{K.DL}/{n}-{k}-2k.jpg").convert("RGB" if k in "cn" else "L").resize(z, Image.LANCZOS), np.float32) / 255
    def cell(n, mean, sat=1.0, w=H_, warm=(1, 1, 1), big=1.0):
        K.scan(n); z = int(H_ * big); c = lin(pic(n, "c", (z, z)))[:H_, :w]; g = c.mean(2, keepdims=True); c = g + (c - g) * sat; c = c * mean / c.mean() * np.array(warm); q = pic(n, "r", (z, z))[:H_, :w] if os.path.exists(f"{K.DL}/{n}-r-2k.jpg") else np.full((H_, w), .85); return srgb(np.minimum(c, .9)), q, pic(n, "n", (z, z))[:H_, :w]
    W2 = H_ // 2; A = [[cell("rock_face_03", .27, .75), cell("rock_boulder_dry", .27, 1.1)], [cell("rock_04", .25, .7), tuple(np.concatenate(p, 1) for p in zip(cell("rough_concrete", .33, .2, W2, (1.10, 1.0, .85)), cell("rock_05", .23, .9, W2, (1.25, .93, .70))))]]
    full = [np.concatenate([np.concatenate([q[i] for q in row], 1) for row in A[::-1]], 0) for i in range(3)]; u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(np.dstack([u8(full[0]), u8(np.clip(full[1] * .5 + .5, .55, 1))])).save(f"{OUT}/hearth-stone.png", compress_level=1); Image.fromarray(u8(full[2])).save(f"{OUT}/hearth-stone-n.png", compress_level=1); print("stones", flush=True)
    # the woods, a wide plank of each, and sawn ends
    Q = [(0, 0, 1.1, 2.4, timber("board", (.40, .235, .115), (.12, .056, .024), .5, 1.3, 0)), (1.1, 0, .55, 1.2, timber("split", (.56, .385, .22), (.33, .19, .09), .8, 1.8, 0, True, size=.45)), (1.65, 0, .75, 1.2, barky())]
    e1, e2 = butt("end", (.33, .20, .10), (.17, .09, .04)), butt("endpale", (.55, .385, .225), (.36, .22, .11)); P = []
    for x, y, w, h, m in Q: P.append((x, y, w, h, m, (x, y)))
    for k in range(16): x, y = 1.1 + .325 * (k % 4), 1.2 + .30 * (k // 4); P.append((x, y, .325, .30, e1 if k < 8 else e2, (x + .1625, y + .15)))
    L = []
    for x, y, w, h, m, c in P:
        o = K.mesh("plane", [(x, y, 0), (x + w, y, 0), (x + w, y + h, 0), (x, y + h, 0)], [(0, 1, 2, 3)], m); a = o.data.uv_layers.new(name="uv"); b = o.data.uv_layers.new(name="w")
        for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; a.data[l.index].uv = (v.x / WM, v.y / WM); b.data[l.index].uv = (v.x - c[0], v.y - c[1])
        L.append(o)
    o = K.join("hearth-wood", L); o.data.uv_layers.active = o.data.uv_layers["uv"]; o.data.uv_layers["uv"].active_render = True; K.sheet(o, "hearth-wood", T)

# ---- shade, soot and tone at the corners; then the file ----
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noises(P, s, o=4, seed=0): return np.array([N.fractal(Vector(p) / s + Vector((seed, 0, 0)), 1.0, 2.0, o) for p in P], np.float32)
def shade(o, reach=.14):
    m = o.data; n = len(m.vertices); a = m.color_attributes.new("ao", "FLOAT_COLOR", "CORNER"); m.color_attributes.active_color = a; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
    C.scene.render.bake.target = "VERTEX_COLORS"; C.scene.world.light_settings.distance = reach; C.scene.cycles.samples = 24; bpy.ops.object.bake(type="AO"); nl = len(m.loops); vi = np.empty(nl, np.int32); m.loops.foreach_get("vertex_index", vi); q = np.empty(nl * 4, np.float32); m.color_attributes["ao"].data.foreach_get("color", q); q = q.reshape(-1, 4)[:, 0]
    ao = np.bincount(vi, q, n) / np.maximum(np.bincount(vi, minlength=n), 1); m.color_attributes.remove(m.color_attributes["ao"]); co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); no = np.empty(n * 3, np.float32); m.vertices.foreach_get("normal", no); no = no.reshape(-1, 3)
    e = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); d = co[e[:, 0]] - co[e[:, 1]]; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); cv = np.bincount(e[:, 0], (no[e[:, 0]] * d).sum(1), n) - np.bincount(e[:, 1], (no[e[:, 1]] * d).sum(1), n); cv /= np.maximum(np.bincount(e.ravel(), minlength=n), 1) # (how sharp an edge it stands on)
    return vi, ao, co, no, cv
def tones(o):
    vi, ao, co, no, cv = shade(o); m = o.data; x, y, z = co.T; f1 = noises(co, .11, 5); f2 = noises(co, .5, 3, 7); T = np.ones((len(co), 3), np.float32); ax = np.abs(x)
    ls = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get("loop_total", ls); kd = np.empty(len(m.polygons), np.int32); m.attributes["kind"].data.foreach_get("value", kd); kd = np.repeat(kd, ls); kinds = list(SPEC); is_ = lambda *k: np.isin(kd, [kinds.index(q) for q in k])
    c = np.empty(len(vi) * 4, np.float32); m.color_attributes["Col"].data.foreach_get("color", c); c = c.reshape(-1, 4)
    if o.name.startswith("stone"):
        up = z - 1.1; dx = np.maximum(ax - (.5 - .3 * np.clip(up, 0, 1)), 0); dz = np.maximum(up, 0) * .7; s = smooth(-(np.hypot(dx, dz) + f1 * .10 + f2 * .07), -.46, -.02) * smooth(z, .36, .85) * (y < 8.66) * .8
        box = (ax < .60) & (y > 8.585) & (y < 9.12) & (z > .29) & (z < 1.21); burnt = smooth(-(np.hypot(x * .9, (z - .56) * 1.3) + f1 * .16 + f2 * .1), -.40, -.10); s = np.where(box, .985 - .10 * burnt - .05 * np.clip(f1, 0, 1), s)
        T *= 1 + s[:, None] * (np.array((.05, .040, .033)) - 1)
        flat = (no[:, 2] > .7) & (z > .25) & (z < .32) & (y < 8.68); near = smooth(-(ax * .6 + (8.6 - y) + f1 * .22), -.55, -.05) * flat; T *= 1 + (near * .55)[:, None] * (np.array((.50, .47, .44)) - 1); T *= np.where(flat, .56, 1)[:, None] # (black dust trodden out of the fire)
    else:
        hand = np.exp(-(((x + .7) / .2) ** 2 + ((y - 3.74) / .13) ** 2 + ((z - 1.06) / .2) ** 2)) + .8 * np.exp(-(((y - 3.86) / .05) ** 2 + ((z - 1.1) / .5) ** 2 + ((x + .72) / .1) ** 2)); T *= 1 - (.45 * np.clip(hand + .3 * hand * f1, 0, 1))[:, None]
        T *= (1 + .30 * f2 * .5 + .22 * f1 * .5)[:, None]; low = smooth(-(z + f1 * .06), -.24, -.07) * ((y < 4) & (ax < .8)); T *= 1 - (.4 * low)[:, None] # (boots)
        wn = np.clip(cv * 1.4 - .12, 0, 1) * np.clip(.6 + 1.2 * f1, 0, 1.3); T *= 1 + (.42 * wn)[:, None] * np.array((1, .93, .84))
        tr = np.exp(-((x - .06) / .3) ** 2) * ((z < .09) & (ax < .63) & (y < 2.56)); T *= 1 + (.75 * tr * np.clip(1 + .8 * f1, .4, 1.4))[:, None] * np.array((1, .96, .88))
        E_ = 2.598 + np.cumsum([0, .27, .235, .262, .222, .255]); leaf = (x < -.6855) & (x > -.75) & (y > 2.59) & (y < 3.85); ao = np.where(leaf, np.maximum(ao, .8), ao); e = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); lb = np.arange(len(co))
        while True: # (each plank whole: its corners wander over the joints)
            q = np.minimum(lb[e[:, 0]], lb[e[:, 1]]); n_ = lb.copy(); np.minimum.at(n_, e[:, 0], q); np.minimum.at(n_, e[:, 1], q); n_ = n_[n_]
            if (n_ == lb).all(): break
            lb = n_
        k = np.clip(np.searchsorted(E_, (np.bincount(lb, y, len(y)) / np.maximum(np.bincount(lb, minlength=len(y)), 1))[lb]) - 1, 0, 4) # (five planks from five trees, black in the joints)
        T *= np.where(leaf, np.array((1.04, .74, 1.2, .86, 1.1))[k] * (1 - .55 * np.exp(-np.minimum(y - E_[k], E_[k + 1] - y).clip(0) / .005)), 1)[:, None]
    dark = np.where(is_("mortar", "putty"), .45, .62); out = c[:, :3] * T[vi] * (1 - dark * (1 - np.clip(ao[vi] * 1.12, 0, 1)) ** 1.1)[:, None]
    c[:, :3] = np.sqrt(np.clip(out / 1.6, .0004, 1)); m.color_attributes["Col"].data.foreach_set("color", c.ravel()); m.color_attributes.active_color = m.color_attributes["Col"]; m.color_attributes.render_color_index = 0; m.attributes.remove(m.attributes["kind"]); print("tones", o.name, "%.2f" % float(out.mean()), flush=True)

if PART == "all":
    if SIZE != 1: K.packs({"hearth-stone": (3072, 1408, 1024), "hearth-wood": (3072, 1536, 1024), "metal-iron": (2048, 768)}, small=(150, 110))
    L = []; got = {}; mats = {}
    for p in ("stone", "wood", "sash", "iron"):
        f = f"{OUT}/hearth-{p}.blend"
        with D.libraries.load(f) as (a, b): b.objects = list(a.objects)
        for o in b.objects:
            sheet_ = o.data.materials[0].name.split(".")[0]; C.scene.collection.objects.link(o); got[p] = o
            if sheet_ not in mats: mats[sheet_] = dummy("of " + sheet_); mats[sheet_].use_nodes = True
            o.data.materials[0] = mats[sheet_]
    for p in ("stone", "wood", "sash"): tones(got[p])
    for m in list(D.materials):
        if m.name.startswith("of "): continue
        m.name = "was"
    for k, m in mats.items(): m.name = k
    for p in ("sash", "iron"): # the second front window, the first one's mirror image
        o = got[p]; bm = bmesh.new(); bm.from_mesh(o.data); inw = lambda c: 1.0 < c.x < 3.85 and 2.1 < c.y < 2.85 and not (p == "iron" and c.x < 1.32 and c.z < 1.9) and not (p == "sash" and c.x < 1.2)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not inw(f.calc_center_median())], context="FACES"); me = D.meshes.new("two"); bm.to_mesh(me); bm.free(); me.materials.append(o.data.materials[0]); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals(); t = D.objects.new("two", me); C.scene.collection.objects.link(t); got[p] = K.join(p, [o, t], 45)
    o = got["stone"]; t = K.copy(o); t.data = o.data.copy(); inb = lambda c: abs(c.x) < .60 and 8.596 < c.y < 9.12 and .29 < c.z < 1.21
    for q, want in ((o, False), (t, True)): b = bmesh.new(); b.from_mesh(q.data); bmesh.ops.delete(b, geom=[f for f in b.faces if inb(f.calc_center_median()) != want], context="FACES"); b.to_mesh(q.data); b.free() # (the bricks apart: thinned with the stones they lose their faces)
    L = [(o, "stone"), (t, "firebox"), (K.join("wood", [got["wood"], got["sash"]], 42), "wood"), (got["iron"], "metal-iron")] # (the roof's timbers: room.py)
    for o, n in L: o.name = o.data.name = n; print(n, K.tris(o), [a.name for a in o.data.color_attributes])
    L = [o for o, _ in L]; K.savetoned("hearth", L, "pack.mjs", 1)
    print(subprocess.run(["node", f"{HERE}/thin.mjs", f"{OUT}/hearth.glb", f"{K.WORLD}/models/hearth1.glb", json.dumps({"stone": .30, "metal-iron": .45, "wood": .68})], capture_output=True, text=True).stdout)
