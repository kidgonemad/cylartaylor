# What stands about in the room: the armchair and the stool, clock, lantern,
# basket, tea things, books and glasses are photo-scanned (Poly Haven, CC0),
# worn further here and gathered on two sheets; the bench table and the
# lantern over the room are built here, the old leather sofa in sofa.py, the
# cases and what lies by the hearth in made.py (run those two first).
# models/furniture.glb, in the room's own metres.
#   python furniture.py [sheets to bake: sofa,made,seats,things,brass or none] [size]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, json, random, re, numpy as np
from mathutils import Vector, Matrix, Euler
from kit import D, C
WHICH = (sys.argv[1] if len(sys.argv) > 1 else "sofa,made,seats,things,brass").split(","); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
MODELS = os.environ.get("MODELS", "/tmp/models"); PI = math.pi; H = PI / 2; K.start(6); RES = {}
P2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) # (the page's axes -> Blender's)

# ---- the scans, fetched and stood in their places --------------------------
def fetch(asset):
    f = f"{MODELS}/{asset}/{asset}.gltf"
    if not os.path.exists(f):
        q = json.loads(K._get("https://api.polyhaven.com/files/" + asset))["gltf"][RES.get(asset, "2k")]["gltf"]; todo = {asset + ".gltf": q["url"], **{k: v["url"] for k, v in q["include"].items()}}
        for k, u in todo.items(): p = f"{MODELS}/{asset}/{k}"; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(K._get(u))
    return f
CACHE = {}
def load(asset):
    if asset not in CACHE:
        was = set(D.objects); bpy.ops.import_scene.gltf(filepath=fetch(asset)); C.view_layer.update(); L = []
        for o in [o for o in D.objects if o not in was and o.type == "MESH"]:
            o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o.data.uv_layers[0].name = "src"; L.append(o)
        for o in [o for o in D.objects if o not in was and o not in L]: D.objects.remove(o)
        for o in L: C.scene.collection.objects.unlink(o)
        CACHE[asset] = L
    return CACHE[asset]
def scan(name, asset, which, s, at, ry, tip=0, roll=0, keep=None, weight=1.0, cut=1.0):
    """As SCANS in house.js: on its own middle, turned, sized and stood at `at` (the page's axes)."""
    out = []
    for o in load(asset):
        if not re.search(which, o.name): continue
        n = o.copy(); n.data = o.data.copy(); C.scene.collection.objects.link(n); out.append(n)
    P = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in out]); lo, hi = P.min(0), P.max(0); mid = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    M = Matrix.Translation(at) @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(tip, 4, "X") @ Matrix.Diagonal((s, s, s, 1))
    if roll: M = M @ Matrix.Translation((0, (hi[0] - lo[0]) / 2, 0)) @ Matrix.Rotation(roll, 4, "Z") @ Matrix.Translation((0, -(hi[2] - lo[2]) / 2, 0))
    M = P2B @ M @ P2B.inverted() @ mid
    for o in out:
        o.data.transform(M); drop = [i for i, m in enumerate(o.data.materials) if re.search("glass|fringe|flame", m.name) and not (keep and re.search(keep, m.name))]
        if drop: b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in drop], context="FACES"); b.to_mesh(o.data); b.free()
        o["w"] = weight
        if cut < 1: K.mod(o, "DECIMATE", ratio=cut)
        for i, m in enumerate(o.data.materials): o.data.materials[i] = photo(asset, m.name.split(".")[0])
    print(name, sum(K.tris(o) for o in out), "triangles", [round(float(q), 3) for q in hi - lo], flush=True); return [K.real(o) if o.modifiers else o for o in out if len(o.data.polygons)]
def photo(asset, m):
    """A scan's own colour, roughness and relief, its hollows a little darker, on the uv it came with."""
    k = "photo-" + m
    if k in D.materials: return D.materials[k]
    j = json.load(open(f"{MODELS}/{asset}/{asset}.gltf")); q = next(x for x in j["materials"] if x["name"] == m); pic = lambda t: D.images.load(f"{MODELS}/{asset}/" + j["images"][j["textures"][t["index"]]["source"]]["uri"], check_existing=True) if t else None
    p = q.get("pbrMetallicRoughness", {}); c, r, n = pic(p.get("baseColorTexture")), pic(p.get("metallicRoughnessTexture")), pic(q.get("normalTexture")); g = K.G(k); uv = g.n("UVMap", uv_map="src").outputs[0]
    def tex(i, data):
        if data: i.colorspace_settings.name = "Non-Color"
        t = g.n("TexImage", {"Vector": uv}); t.image = i; return t.outputs[0]
    col = tex(c, False); ro = .6
    if r:
        a = g.n("SeparateColor", {0: tex(r, True)}).outputs; ro = a[1]
        if "arm" in r.name: col = g.mix(1.0, col, g.n("CombineColor", {i: g.math("ADD", .45, g.math("MULTIPLY", a[0], .55)) for i in range(3)}).outputs[0], "MULTIPLY")
    nn = g.n("NormalMap", {"Color": tex(n, True)}, uv_map="src").outputs[0]
    for key, touch in WORN.items():
        if re.search(key, m): col, ro, nn = touch(g, col, ro, nn)
    b = g.n("BsdfPrincipled", {"Base Color": col, "Roughness": ro, "Metallic": 0.0, "Normal": nn}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m

# ---- what years did to them: laid over the scans' own colour ----------------
def worked(g):
    """Where things are in the room, how near an edge, how shut in, how far up they look."""
    q = g.n("NewGeometry"); g.pos = q.outputs["Position"]; g.nrm = q.outputs["Normal"]; b = g.n("Bevel", {"Radius": .012}, samples=6).outputs[0]; g.near = g.ramp(g.math("SUBTRACT", 1.0, g.n("VectorMath", {0: g.nrm, 1: b}, operation="DOT_PRODUCT").outputs["Value"]), .01, .22); g.shut = g.math("SUBTRACT", 1.0, g.n("AmbientOcclusion", {"Distance": .07}, samples=10).outputs["AO"]); g.up = g.ramp(g.n("SeparateXYZ", {0: g.nrm}).outputs[2], .3, .9); g.z = g.n("SeparateXYZ", {0: g.pos}).outputs[2]
    return lambda v: g.n("CombineColor", {i: v for i in range(3)}).outputs[0]
def net(g, size, wide, seed=0.0):
    """Cracks: 1 on a line of a wandering net."""
    p = g.n("Mapping", {"Vector": g.n("VectorMath", {0: g.pos, 1: g.n("VectorMath", {0: g.n("TexNoise", {"Vector": g.pos, "Scale": 1 / size / 2.5, "Detail": 3.0}).outputs[1], 3: size * .9}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], "Scale": (1 / size,) * 3, "Location": (seed, seed * 2, seed * 3)}); return g.ramp(g.n("TexVoronoi", {"Vector": p, "Scale": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0], wide, wide * .3)
def old_hide(g, c, r, n):
    """The armchair's seat and back: black once; brown shows where it is sat on, it is cracked and gone at the welts."""
    k = worked(g); l = g.n("RGBToBW", {0: c}).outputs[0]; big, mid, fine = g.noise(.16, seed=3), g.noise(.035, seed=4), g.noise(.006, 3, seed=5); u = g.math("ADD", .55, g.math("MULTIPLY", g.ramp(l, .004, .06), .75))
    c = g.mix(g.ramp(big, .30, .68), (.044, .025, .017, 1), (.098, .049, .028, 1)); c = g.mix(1.0, c, k(g.math("MULTIPLY", u, g.math("ADD", .70, g.math("MULTIPLY", mid, .6)))), "MULTIPLY")
    rub = g.math("ADD", g.math("MULTIPLY", g.near, .75), g.math("ADD", g.math("MULTIPLY", g.up, .22), g.math("ADD", g.math("MULTIPLY", mid, .55), g.math("MULTIPLY", big, .35)))); w = g.ramp(rub, .62, 1.05); c = g.mix(g.math("MULTIPLY", w, .75), c, (.215, .118, .062, 1)); gone = g.math("MULTIPLY", g.ramp(rub, .98, 1.10), g.ramp(fine, .40, .56)); c = g.mix(gone, c, (.36, .24, .15, 1))
    x = g.math("MAXIMUM", g.math("MULTIPLY", net(g, .0065, .10), g.ramp(rub, .60, .85)), g.math("MULTIPLY", net(g, .021, .055, 4.0), g.ramp(rub, .72, .95))); c = g.mix(g.math("MULTIPLY", x, .75), c, (.020, .012, .008, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(g.shut, .35, .85), .6), c, (.055, .042, .031, 1)); h = g.math("MULTIPLY", g.math("ADD", x, gone), -.0010)
    return c, g.math("ADD", g.math("SUBTRACT", .60, g.math("MULTIPLY", w, .16)), g.math("MULTIPLY", g.math("MAXIMUM", x, gone), .28), clamp=True), g.n("Bump", {"Strength": .8, "Distance": 1.0, "Height": h, "Normal": n}).outputs[0]
def handled(g, c, r, n):
    """Its frame: oil gone from the arms where hands lie, dark round them, scuffed at the feet, nicked at the edges."""
    k = worked(g); mid, fine, big = g.noise(.04, seed=6), g.noise(.007, 3, seed=7), g.noise(.2, seed=8); s = g.noise(.05, 5, (1, 1, 1), seed=9); c = g.mix(1.0, c, k(g.math("ADD", .62, g.math("MULTIPLY", big, .7))), "MULTIPLY"); arm = g.math("MULTIPLY", g.up, g.ramp(g.z, .50, .56)); rub = g.math("ADD", g.math("MULTIPLY", arm, .55), g.math("ADD", g.math("MULTIPLY", g.near, .55), g.math("MULTIPLY", mid, .5)))
    c = g.mix(g.math("MULTIPLY", g.ramp(rub, .55, 1.0), .62), c, g.mix(1.0, c, (2.1, 1.9, 1.7, 1), "MULTIPLY")); c = g.mix(g.math("MULTIPLY", g.ramp(g.math("MULTIPLY", g.near, g.math("ADD", fine, .15)), .42, .62), .7), c, (.42, .29, .17, 1)); hand = g.math("MULTIPLY", arm, g.ramp(big, .52, .66)); c = g.mix(g.math("MULTIPLY", hand, .55), c, (.040, .022, .012, 1))
    foot = g.math("MULTIPLY", g.ramp(g.z, .22, .07), g.ramp(mid, .35, .65)); c = g.mix(g.math("MULTIPLY", foot, .55), c, (.24, .185, .13, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(g.shut, .3, .8), .75), c, (.030, .020, .013, 1)); return c, g.math("SUBTRACT", .60, g.math("MULTIPLY", arm, .20)), n
def oiled(g, c, r, n):
    """The stool by the desk: its scan is grey; here it is pine, sat smooth and honey-brown, grey only where nobody touches it."""
    k = worked(g); l = g.n("RGBToBW", {0: c}).outputs[0]; mid, big = g.noise(.04, seed=10), g.noise(.12, seed=11); w = g.mix(g.ramp(l, .05, .42), (.060, .030, .014, 1), (.43, .265, .135, 1)); sat = g.math("MULTIPLY", g.up, g.ramp(g.z, .40, .44)); rung = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.z, .20)), .07, .02), g.near); c = g.mix(g.math("ADD", .62, g.math("MULTIPLY", sat, .3)), c, w); c = g.mix(1.0, c, k(g.math("ADD", .72, g.math("MULTIPLY", big, .55))), "MULTIPLY")
    c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", g.near, g.math("MULTIPLY", mid, .6)), .5, 1.0), .45), c, (.50, .33, .19, 1)); c = g.mix(g.math("MULTIPLY", rung, .4), c, (.48, .32, .18, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(g.z, .2, .07), g.math("MULTIPLY", mid, .9)), c, (.11, .082, .056, 1)); c = g.mix(g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", mid, .2)), .35, .95), c, (.035, .022, .013, 1)); return c, g.math("SUBTRACT", .68, g.math("MULTIPLY", sat, .24)), n
def steeped(g, c, r, n):
    """The tea things: the glaze crazed, tea in every crack, a brown bloom where it dries."""
    worked(g); mid = g.noise(.03, seed=12); x = g.math("MULTIPLY", net(g, .0085, .055, 2.0), g.ramp(mid, .42, .66)); c = g.mix(g.math("MULTIPLY", x, .42), c, (.20, .11, .05, 1)); t = g.math("MULTIPLY", g.ramp(g.math("ADD", g.shut, g.math("MULTIPLY", mid, .5)), .45, 1.0), .6); return g.mix(t, c, (.22, .125, .055, 1), "MULTIPLY"), r, n
WORN = {"arm_chair_01_pillow": old_hide, "arm_chair_01_legs": handled, "wooden_stool": oiled, "tea_set": steeped}

# ---- the bench table: three old boards in breadboard ends, pegged legs ------
rnd = random.Random(12)
def board(x0, x1, y0, y1, z0, z1, axis, r=.0035, warp=.0014, seg=14):
    """A plank whose faces have moved a little and whose arrises are worn; axis: the way its grain runs."""
    o = K.box("b", x0, x1, y0, y1, z0, z1); b = bmesh.new(); b.from_mesh(o.data); L = [x1 - x0, y1 - y0, z1 - z0][axis]
    e = [k for k in b.edges if abs((k.verts[0].co - k.verts[1].co).normalized()[axis]) > .9]; bmesh.ops.subdivide_edges(b, edges=e, cuts=max(2, int(L / 1.3 * seg)), use_grid_fill=True); s = rnd.uniform(0, 90)
    for v in b.verts:
        t = v.co[axis] * 3.1; near = math.exp(-min(abs(v.co[axis] - (x0, y0, z0)[axis]), abs(v.co[axis] - (x1, y1, z1)[axis])) / .012)
        for a in range(3):
            if a != axis: c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)[a]; v.co[a] += warp * K_noise(t, a * 7 + (3 if v.co[a] > c else 0), s) + (-1 if v.co[a] > c else 1) * near * .0012
    b.to_mesh(o.data); b.free(); K.fix(o); K.mod(o, "BEVEL", width=r * rnd.uniform(.8, 1.3), segments=2, limit_method="ANGLE", angle_limit=.7); o = K.real(o); grain(o, axis); return o
from mathutils import noise as MN
def K_noise(*p): return MN.noise(Vector(p))
def grain(o, axis):
    l = o.data.uv_layers.new(name="src"); a, b, c = axis, (axis + 1) % 3, (axis + 2) % 3; du, dv = rnd.uniform(0, 9), rnd.uniform(0, 9); at = o.data.attributes.new("one", "FLOAT", "POINT"); at.data.foreach_set("value", [rnd.random()] * len(o.data.vertices))
    for p in o.data.polygons:
        n = p.normal; end = abs(n[a]) > .8; k = b if abs(n[b]) > abs(n[c]) else c; side = c if k == b else b
        for j in p.loop_indices: q = o.data.vertices[o.data.loops[j].vertex_index].co; l.data[j].uv = (q[b] * .25 + dv, q[c] + 100) if end else (q[side] + dv + (0 if k == c else .31), q[a] + du)
def table(x, z, m):
    """1.33 m along the page's z, 0.49 across, its top 0.481 above the ground line."""
    y, L, W, T = -z, .666, .2435, .481; out = []; T0 = T - .026; F = .062 # (its feet: on the boards)
    w = [.158, .171, .154]; k = W * 2 / sum(w); u = x - W
    for q in w: out.append(board(u + .0012, u + q * k - .0012, y - L + .082, y + L - .082, T0 + rnd.uniform(-.0006, .0006), T + rnd.uniform(-.0012, .0004), 1)); u += q * k
    for s in (-1, 1): a, b = y + s * L, y + s * (L - .0805); out.append(board(x - W - .002, x + W + .002, min(a, b), max(a, b), T0 - .001, T + .0006, 0))
    lx, ly = W - .042, L - .07
    for sx in (-1, 1):
        for sy in (-1, 1): # a leg: square above, tapered on its two inner sides below, its corners stopped-chamfered
            cx, cy, h = x + sx * lx, y + sy * ly, .026; o = board(cx - h, cx + h, cy - h, cy + h, F, T0, 2, .005, .0008, 40)
            for v in o.data.vertices:
                t = max(0, min(1, (T0 - .11 - v.co.z) / (T0 - .11 - F))); r = .017 * t; v.co.x = cx + (v.co.x - cx) * (1 - r / h / 2) + sx * r * .5 + sx * .012 * t; v.co.y = cy + (v.co.y - cy) * (1 - r / h / 2) + sy * r * .5 + sy * .012 * t
            out.append(o)
            for d, a, z0 in ((sx, 0, T0 - .028), (sx, 0, T0 - .055), (sy, 1, T0 - .034)): # the pegs through its tenons
                p = K.lathe("p", [(0, 0), (.0048, 0), (.0052, .0125), (.0035, .0145), (0, .0148)], sides=10); q = Vector((cx, cy, z0)); q[a] += d * .0135; p.data.transform(Matrix.Translation(q) @ (Matrix.Rotation(-d * H, 4, "Z") if a == 0 else Matrix.Rotation(0 if d > 0 else PI, 4, "Z"))); K.fix(p); grain(p, 1 if a else 0); out.append(p)
    for s in (-1, 1): # the aprons, a soft arch cut from their lower edge
        for a in (0, 1):
            o = board(*((x + s * lx - .011, x + s * lx + .011, y - ly + .02, y + ly - .02) if a else (x - lx + .02, x + lx - .02, y + s * ly - .011, y + s * ly + .011)), T0 - .075, T0, a, .002, .001, 26); half = (ly if a else lx) - .03
            for v in o.data.vertices:
                if v.co.z < T0 - .04: t = min(1, abs(v.co[a] - (y if a else x)) / half); v.co.z += .024 * (1 - t ** 4)
            out.append(o)
    for s in (-1, 1): out.append(board(x - lx, x + lx, y + s * (ly + .006) - .012, y + s * (ly + .006) + .012, F + .062, F + .098, 0, .003))
    out.append(board(x - .02, x + .02, y - ly, y + ly, F + .066, F + .092, 1, .004, .002)); 
    for o in out: o.data.materials.clear(); o.data.materials.append(m); o["w"] = 1.0
    return out
def oak(x, z):
    """Oiled oak gone brown, rubbed pale where feet and hands go, cups' rings on top, dark in the joints."""
    g = K.G("bench"); N = g.n("NewGeometry"); g.pos = N.outputs["Position"]; uv = g.n("UVMap", uv_map="src").outputs[0]; A, B = K.scan("oak_veneer_01", "4k"), K.scan("rough_wood", "4k"); one = g.n("Attribute", attribute_name="one").outputs["Fac"]
    def tex(i, s): t = g.n("TexImage", {"Vector": g.n("Mapping", {"Vector": uv, "Scale": (1 / s, 1 / s, 1)})}); t.image = i; return t.outputs[0]
    a, b, bh = tex(A["c"], .7), tex(B["c"], .75), tex(B["h"], .75); aw, bw = g.n("RGBToBW", {0: a}).outputs[0], g.n("RGBToBW", {0: b}).outputs[0]; big, mid, fine = g.noise(.4), g.noise(.05, seed=1), g.noise(.005, 3, seed=2)
    bev = g.n("Bevel", {"Radius": .004}, samples=6).outputs[0]; near = g.ramp(g.math("SUBTRACT", 1.0, g.n("VectorMath", {0: N.outputs["Normal"], 1: bev}, operation="DOT_PRODUCT").outputs["Value"]), .01, .16); shut = g.math("SUBTRACT", 1.0, g.n("AmbientOcclusion", {"Distance": .06}, samples=10).outputs["AO"])
    k = lambda v: g.n("CombineColor", {i: v for i in range(3)}).outputs[0]; up = g.ramp(g.n("SeparateXYZ", {0: N.outputs["Normal"]}).outputs[2], .5, .95); S = g.n("SeparateXYZ", {0: g.pos}).outputs
    c = g.mix(g.ramp(aw, .1, .5), (.15, .068, .024, 1), (.46, .235, .088, 1)); c = g.mix(1.0, c, k(g.math("ADD", .5, g.math("MULTIPLY", g.ramp(bw, .02, .3), .62))), "MULTIPLY"); c = g.mix(1.0, c, k(g.math("ADD", .72, g.math("MULTIPLY", one, .5))), "MULTIPLY")
    c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", up, g.ramp(big, .4, .65)), .4), c, (.48, .27, .12, 1)); c = g.mix(g.math("MULTIPLY", near, .5), c, (.5, .33, .18, 1)); ro = g.math("ADD", .42, g.math("MULTIPLY", mid, .3)); cup = 0.0
    for px, pz, r in ((.09, -.36, .036), (.13, .12, .034), (-.12, .3, .041), (.02, -.06, .037), (-.05, .52, .036), (.06, .56, .036)): # (page: beside the pot, where a cup is put down)
        d = g.n("VectorMath", {0: g.pos, 1: (x + px, -(z + pz), .481)}, operation="DISTANCE").outputs["Value"]; cup = g.math("MAXIMUM", cup, g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", d, r)), .0035, .001), g.ramp(g.noise(.045, 2, seed=px * 9), .4, .6)))
    c = g.mix(g.math("MULTIPLY", cup, .72), c, (.05, .024, .011, 1)); top = g.math("MULTIPLY", up, g.ramp(S[2], .470, .4765)); white = 0.0
    for px, pz, r in ((.055, -.30, .039), (-.02, .44, .036)): d = g.n("VectorMath", {0: g.pos, 1: (x + px, -(z + pz), .481)}, operation="DISTANCE").outputs["Value"]; white = g.math("MAXIMUM", white, g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", d, r)), .0055, .001), g.ramp(g.noise(.03, 3, seed=pz * 7), .38, .60)))
    c = g.mix(g.math("MULTIPLY", white, .42), c, (.62, .48, .34, 1)) # (hot and wet: white in the wax)
    # a pan set down without thinking; the knife's cuts beside it, clean ones pale and old ones black; dents
    d = g.math("ADD", g.n("VectorMath", {0: g.pos, 1: (x - .10, -(z + .06), .481)}, operation="DISTANCE").outputs["Value"], g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .020)); burn = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(d, .074, .058), g.math("ADD", g.math("MULTIPLY", g.ramp(mid, .25, .70), .85), g.math("MULTIPLY", g.ramp(d, .048, .064), .30))), top); c = g.mix(g.math("MULTIPLY", burn, .80), c, (.018, .011, .007, 1)); cut = old = 0.0; q = random.Random(8)
    for i in range(26):
        a = q.gauss(.35, .38) + (PI if q.random() < .3 else 0); cx, cy, l = x + q.gauss(-.02, .10), -(z + q.gauss(.12, .20)), q.uniform(.012, .055); u_ = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", S[0], cx), math.cos(a)), g.math("MULTIPLY", g.math("SUBTRACT", S[1], cy), math.sin(a))); v_ = g.math("SUBTRACT", g.math("MULTIPLY", g.math("SUBTRACT", S[1], cy), math.cos(a)), g.math("MULTIPLY", g.math("SUBTRACT", S[0], cx), math.sin(a)))
        k_ = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", v_), .0010, .0003), g.ramp(g.math("ABSOLUTE", u_), l, l * .7)); cut, old = (g.math("MAXIMUM", cut, k_), old) if i % 3 == 0 else (cut, g.math("MAXIMUM", old, k_))
    c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", cut, top), .6), c, (.56, .40, .24, 1)); c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", old, top), .75), c, (.030, .017, .010, 1)); dent = g.math("MULTIPLY", g.ramp(g.noise(.030, 2, seed=21), .68, .76), up); c = g.mix(g.math("MULTIPLY", dent, .45), c, (.08, .042, .02, 1)); grimy = g.math("MULTIPLY", g.ramp(g.noise(.22, 5, seed=22), .48, .70), top); c = g.mix(g.math("MULTIPLY", grimy, .38), c, (.075, .040, .020, 1))
    edge = g.math("MULTIPLY", g.ramp(g.math("MULTIPLY", near, g.math("ADD", g.noise(.03, 4, seed=23), .1)), .45, .60), 1.0); c = g.mix(g.math("MULTIPLY", edge, .55), c, (.55, .38, .22, 1)); foot = g.ramp(S[2], .2, .07); c = g.mix(g.math("MULTIPLY", foot, g.math("MULTIPLY", mid, .8)), c, (.1, .075, .05, 1)); c = g.mix(g.ramp(g.math("ADD", shut, g.math("MULTIPLY", mid, .25)), .3, .95), c, (.035, .02, .011, 1))
    h = g.math("ADD", g.math("MULTIPLY", bh, .0022), g.math("ADD", g.math("MULTIPLY", aw, .0007), g.math("SUBTRACT", g.math("MULTIPLY", fine, .00025), g.math("ADD", g.math("MULTIPLY", g.math("MAXIMUM", cut, old), g.math("MULTIPLY", up, .0008)), g.math("MULTIPLY", dent, .0010))))); nn = g.n("Bump", {"Strength": .8, "Distance": 1.0, "Height": h, "Normal": bev}).outputs[0]
    b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": g.math("ADD", ro, g.math("MULTIPLY", shut, .3), clamp=True), "Metallic": 0.0, "Normal": nn}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m

# ---- the lantern over the room: forged and riveted, on a chain --------------
def ceiling():
    m = K.worn("lantern-iron", coat=(.075, .068, .062), under="rust_coarse_01", size=.3, wear=.45, dirt=.3, runs=.2, edge=.0025, rough=.5, relief=.5); y = 5.3; out = []; put = lambda o: (out.append(o), o)[1]
    L = lambda prof, sides: K.lathe("l", prof, m, sides, "z", (0, y, 0))
    put(L([(.136, 2.52), (.172, 2.52), (.1745, 2.5225), (.1745, 2.5425), (.172, 2.545), (.136, 2.545), (.134, 2.5425), (.134, 2.5225), (.136, 2.52)], 40)) # the floor's ring
    put(L([(.186, 2.862), (.194, 2.862), (.196, 2.866), (.193, 2.871), (.15, 2.892), (.1, 2.93), (.062, 2.958), (.05, 2.962), (.05, 2.99), (.056, 2.993), (.056, 2.999), (.03, 3.008), (.012, 3.012), (0, 3.012)][::-1] + [(.184, 2.863), (.146, 2.885), (.096, 2.923), (.05, 2.95), (0, 2.95)], 40)) # the hood and its chimney
    put(L([(.155, 2.855), (.176, 2.855), (.178, 2.858), (.178, 2.872), (.155, 2.872), (.153, 2.868), (.153, 2.858), (.155, 2.855)], 40))
    for i in range(6):
        a = i * PI / 3; o = K.box("s", .168, .1725, -.0075, .0075, 2.522, 2.872, m, .0014, 1); o = K.real(o); R = Matrix.Translation((0, y, 0)) @ Matrix.Rotation(a, 4, "Z"); o.data.transform(R); put(o)
        for z in (2.5325, 2.8635): r = K.lathe("r", [(0, .1772), (.003, .1768), (.0046, .1745), (.0048, .172)], m, 8, "x", (0, 0, z)); r.data.transform(R); put(r)
    put(L([(.1705, 2.694), (.1755, 2.694), (.1765, 2.696), (.1765, 2.706), (.1755, 2.708), (.1705, 2.708), (.1695, 2.706), (.1695, 2.696), (.1705, 2.694)], 40)) # a hoop round the bars
    ring = lambda z, r, l, t, a: K.tube("c", [Vector((math.cos(a) * r * math.cos(q), y + math.sin(a) * r * math.cos(q), z + l * math.sin(q) + (0))) for q in [2 * PI * k / 12 for k in range(13)]], t, m, 4)
    put(ring(3.026, .014, .02, .0032, 0)); z = 3.062
    while z < 5.1: put(ring(z, .0085, .0195, .0026, H * (1 + int(round((z - 3.062) / .0325)) % 2) + .2)); z += .0325
    for o in out: o["w"] = 1.6
    return out

# ---- together ---------------------------------------------------------------
def ready(file):
    """What sofa.py and made.py left: laid out and painted already."""
    with D.libraries.load(f"{K.OUT}/{file}.blend") as (src, to): to.objects = [n for n in src.objects if n.startswith("furn ")]
    o = to.objects[0]; o.name = "furn " + file; C.scene.collection.objects.link(o); print(file, K.tris(o), "triangles", flush=True); return [o]
OWN = ("sofa", "made")
BIN = dict(sofa=ready("sofa"), made=ready("made"),
  seats=scan("armchair", "modern_arm_chair_01", ".", .95, (-3.28, .06, -7.2), 1.95, weight=1.15) + scan("stool", "wooden_stool_01", ".", 1.05, (-3.0, .06, -4.45), .5, weight=1.2) + table(2.12, -6.75, oak(2.12, -6.75)),
  things=scan("clock", "mantel_clock_01", ".", .95, (0, 1.565, -8.44), 0, weight=2.2, cut=.38) + scan("lantern", "wooden_lantern_01", ".", .8, (-.92, .3, -8.24), .4, weight=1.3)
    + scan("teapot", "tea_set_01", "teapot", 1, (2.06, .482, -6.42), .7, weight=2.4, cut=.6) + scan("saucer", "tea_set_01", "saucer_circular_03$", 1, (2.27, .482, -6.86), 0, weight=2) + scan("cup", "tea_set_01", "cup_small_01$", 1, (2.27, .49, -6.86), 2.2, weight=2.4, cut=.7)
    + scan("book", "book_encyclopedia_set_01", "book03$", 1, (2.02, .482, -7.08), .35, roll=H, weight=2, cut=.35) + scan("book", "book_encyclopedia_set_01", "book07$", .97, (2.03, .52, -7.07), .62, roll=H, weight=2, cut=.35) + scan("books", "book_encyclopedia_set_01", "book(0[1-9]|10)$", 1, (-2.42, .878, -8.86), 0, weight=1.4, cut=.22)
    + scan("basket", "wicker_basket_01", ".", 1.15, (1.42, .06, -8.5), .3, weight=.8, cut=.62) + scan("binocular", "vintage_binocular", ".", 1, (-3.56, .786, -3.82), .9, weight=2.4, cut=.45) + ceiling(),
  brass=scan("brasspot", "brass_pot_01", ".", .72, (.98, .3, -8.28), .8))
SHARE = ("furn-sofa=.235", "furn-made=.27", "furn-seats=.36", "furn-things=.27", "metal-pot=.35", *("at:furn-things," + q for q in ("2.06,-6.42,.2,.38", "2.27,-6.86,.12,.30", "2.02,-7.08,.2,.6", "-2.42,-8.86,.4,.34", "1.42,-8.5,.4,.30", "-3.56,-3.82,.2,.28", "0,-8.44,.4,.17", "-.92,-8.24,.3,.25", "0,-5.3,.4,.30"))) # (of the triangles, on the phone; what is seen near by has its own)
NAME = dict(sofa="furn-sofa", made="furn-made", seats="furn-seats", things="furn-things", brass="metal-pot"); OUT = {}
if True:
    for k, L in BIN.items():
        if k in OWN: OUT[k] = L[0]; continue
        L = [K.real(o) if o.modifiers else o for o in L]
        for o in L:
            o.data.shade_smooth() if not o.data.has_custom_normals else None
            if not o.data.has_custom_normals: o.data.set_sharp_from_angle(angle=math.radians(35))
            if "src" not in o.data.uv_layers: o.data.uv_layers.new(name="src")
            for u in [u.name for u in o.data.uv_layers if u.name != "src"]: o.data.uv_layers.remove(o.data.uv_layers[u])
            f = o.data.attributes.new("weight", "FLOAT", "FACE"); pale = [.4 if "paper" in m.name else 1 for m in o.data.materials]; f.data.foreach_set("value", [o.get("w", 1.0) * pale[p.material_index] for p in o.data.polygons]); f = o.data.attributes.new("own", "INT", "FACE"); f.data.foreach_set("value", [int(o.data.materials[0].name in ("bench", "lantern-iron"))] * len(o.data.polygons))
        bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in L]; C.view_layer.objects.active = L[0]; bpy.ops.object.join() if len(L) > 1 else None; o = L[0]; o.name = ("metal" if k == "brass" else "") + "furn " + k; OUT[k] = o; print(k, K.tris(o), "triangles", flush=True)
        
        f = f"{K.OUT}/furn-uv-{k}.npy"; l = o.data.uv_layers.new(name="uv"); o.data.uv_layers.active = l; l.active_render = True
        if k not in WHICH and os.path.exists(f): a = np.load(f); assert len(a) == 2 * len(o.data.loops), k + " has changed: bake it again"; l.data.foreach_set("uv", a); continue
        a = np.empty(2 * len(o.data.loops), np.float32); o.data.uv_layers["src"].data.foreach_get("uv", a); l.data.foreach_set("uv", a)
        own = np.array([q.value for q in o.data.attributes["own"].data], bool)
        if own.any():
            for p in o.data.polygons: p.select = bool(own[p.index])
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT"); l = o.data.uv_layers["uv"]; l.data.foreach_get("uv", a); w = np.empty(len(o.data.polygons)); o.data.attributes["weight"].data.foreach_get("value", w); n = np.empty(len(o.data.polygons), int); o.data.polygons.foreach_get("loop_total", n)
        a *= np.repeat(np.repeat(w, n), 2).astype(np.float32); l.data.foreach_set("uv", a); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=.0006 if k == 'things' else .0012, shape_method="CONVEX"); bpy.ops.object.mode_set(mode="OBJECT"); l = o.data.uv_layers["uv"]; l.data.foreach_get("uv", a); np.save(f, a)
if __name__ == "__main__":
    from PIL import Image
    for k, o in OUT.items():
        if k in OWN: continue
        if k in WHICH: K.sheet(o, NAME[k], {"brass": SIZE // 2}.get(k, SIZE))
        [setattr(q, 'name', 'old') for q in D.materials if q.name == NAME[k]]; m = D.materials.new(NAME[k]); o.data.materials.clear(); o.data.materials.append(m); [setattr(p, "material_index", 0) for p in o.data.polygons]; m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.1 + .2 * list(OUT).index(k), .3, .5, 1)
        for q in [q.name for q in o.data.uv_layers if q.name != "uv"]: o.data.uv_layers.remove(o.data.uv_layers[q])
        for q in ("weight", "own", "one"):
            if o.data.attributes.get(q): o.data.attributes.remove(o.data.attributes[q])
    K.packs({NAME[k]: {"sofa": (4096, 2048), "made": (2048, 1024), "seats": (SIZE, min(2048, SIZE)), "things": (SIZE, min(2048, SIZE)), "brass": (SIZE // 2, 256)}[k] for k in OUT if k in WHICH}, (130, 130), (165, 110))
    for k in OUT: # (the phone's relief at half the size of its colour)
        if k in WHICH:
            import subprocess; n = f"{K.OUT}/{NAME[k]}-n"; z = {"sofa": 1024, "made": 512, "seats": 1024, "things": 1024, "brass": 128}[k]; Image.merge("RGB", [c.resize((z, z), Image.LANCZOS) for c in Image.open(n + ".png").split()]).save(n + "p.png")
            subprocess.run([os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu", "-ktx2", "-mipmap", "-comp_level", "1", "-q", "170", "-output_file", f"{K.WORLD}/textures/built/{NAME[k]}-n1.ktx2", "-linear", "-separate_rg_to_color_alpha", "-file", n + "p.png"], capture_output=True, check=True)
    import subprocess; bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in OUT.values()]; f = K.OUT + "/furniture.glb"
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_materials="EXPORT", export_image_format="NONE")
    print(subprocess.run(["node", K.HERE + "/shares.mjs", f, K.WORLD + "/models/furniture", *SHARE], capture_output=True, text=True))
