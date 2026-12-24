# The woodpile under its lean-to: some hundreds of pieces, each split out of one
# of fourteen (barked and bare, wedge, half and round, torn along the grain,
# sawn ends) turned and tipped its own way; posts and poles in what is left of
# their bark, boards on the slope, two sheets of rusted tin held by stones.
# What is near the walker (block, axe, barrel, tools): yardnear.py.
#   python yard.py [sheet size, 0: only a look] [samples] -> models/yard.glb, textures/built/yard.ktx2
# Metres, the place's own: Blender's (x, y, z) = the page's (x, -z, y). The one
# sheet holds the pieces once; each copy carries its shade, its age and the
# weather's side in its corners (things.js multiplies them, 1.6 to the byte's 255).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, trunks as TR, math, random, numpy as np, bpy, bmesh
from kit import box, lathe, D, C
from mathutils import Matrix, Vector, noise as N3
from mathutils.bvhtree import BVHTree
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4); PI = math.pi; G = TR.G; R = random.Random(11); rr = R.uniform
Rz = lambda a: Matrix.Rotation(a, 4, "Z"); Ry = lambda a: Matrix.Rotation(a, 4, "Y"); Rx = lambda a: Matrix.Rotation(a, 4, "X"); Tr = lambda x, y, z: Matrix.Translation((x, y, z)); h1 = lambda n: (math.sin(n * 127.1 + 11.7) * 43758.5453) % 1
fbm = lambda p, s=1.0, o=3: N3.fractal(Vector(p) / s, 1.0, 2.0, o)
X0, X1, Y0, Y1, H = -6.6, -5.2, 5.6, 9.6, 1.3 # (scene.js WOODPILE)

# ---- the pieces, each once, laid out side by side ------------------------------
barks = [TR.bark("pbark", "pine_bark", .09, 1.15, .6, (1, .95, .88), .3, .008, -9), TR.bark("fbark", "bark_brown_02", .09, 1.25, .55, (1, .94, .85), .4, .008, -9), TR.bark("wbark", "bark_willow_02", .09, 1.0, .75, (1, .95, .88), .3, .008, -9)]
rv, sw = TR.riven(), TR.sawn("sends", 1.75, -9, .10, 15, (1.12, .93, .70)); LIB = [] # (object, wide, tall)
def add(o, i, w, h): o.data.transform(Tr(0, 0, 20 + i)); LIB.append((o, w, h, 20 + i)); return o
for i, (l, r, wd) in enumerate(((.56, .125, PI * .5), (.52, .120, PI * .42), (.58, .130, PI * .36), (.50, .118, PI * .55), (.55, .090, PI * .98), (.57, .085, PI * 1.02), (.53, .125, PI * .46), (.60, .115, PI * .5), (.54, .130, PI * .33), (.51, .110, PI * .6))): add(TR.splitwood(l, r, -wd / 2 + PI / 2, wd, i * 4.7 + 100, (barks[i % 3], rv, sw), nx=9), i, 2 * r * math.sin(min(wd, PI) / 2), r)
for i, (l, r) in enumerate(((.55, .056), (.52, .066), (.58, .048))): add(TR.trunk("round", l, r, 50 + i * 3.3, (barks[(i + 1) % 3], sw), ("bark_brown_02", "bark_willow_02", "pine_bark")[i], na=18, step=.06, thick=.005, bend=.006, bare=-.1, moss=-.8, checks=1, strips=2, block=99), 10 + i, 2 * r, 2 * r)
NW = len(LIB)
def board(l, w, t, seed, mat, cup=.0):
    """A slab board: cupped, split at an end, its edges as the saw left them."""
    nx, ny = 26, 8; V, F, M, U, W, A = [], [], [], [], [], []
    for top in (1, 0):
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, u = (i / nx - .5) * l, j / ny * 2 - 1; e = 1 if abs(u) < .99 else 0; y = u * w / 2 + (.010 * fbm((x * 1.5, u > 0, seed), .4) if abs(u) > .5 else 0); z = cup * w * (u * u - .5) + .004 * fbm((x, seed, 3), .6) + (t / 2 if top else -t / 2) * (1 if e else .55); V.append((x + (.012 * N3.noise(Vector((u * 5, seed, x))) if i in (0, nx) else 0), y, z)); A.append((0, 0, 0))
    n = (nx + 1) * (ny + 1); q = lambda s, i, j: (0 if s else n) + i * (ny + 1) + j
    for i in range(nx):
        for j in range(ny):
            for s in (1, 0): f = (q(s, i, j), q(s, i + 1, j), q(s, i + 1, j + 1), q(s, i, j + 1)); f = f if s else f[::-1]; F.append(f)
        for j, s in ((0, 1), (ny, 0)): f = (q(1, i, j), q(0, i, j), q(0, i + 1, j), q(1, i + 1, j)); F.append(f if s else f[::-1])
    for j in range(ny):
        for i, s in ((0, 0), (nx, 1)): f = (q(1, i, j), q(0, i, j), q(0, i, j + 1), q(1, i, j + 1)); F.append(f if s else f[::-1])
    o = K.mesh("board", V, F, mat); K.fix(o); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([(V[c.vertex_index][1] + (.3 if c.vertex_index >= n else 0), V[c.vertex_index][0], seed) for c in o.data.loops], np.float32).ravel()); o.data.shade_smooth(); return o
def planks():
    """Silvered boards: black at the nails, moss in the shade."""
    g = G("planks"); m = g.attr("m"); w = K.scan("rough_wood", "4k"); P = g.n("CombineXYZ", {0: g.add(m[0], g.mul(m[2], .37)), 1: g.add(m[1], g.mul(m[2], .61))}).outputs[0]; mid, fine = g.noise(.03, 5, seed=2), g.noise(.0025, 3, seed=4); H = g.img(w["h"], P); c = g.mix(1.0, g.n("HueSaturation", {"Color": g.img(w["c"], P), "Saturation": .6, "Value": 1.25}).outputs[0], (1, .96, .90, 1), "MULTIPLY"); c = g.mix(1.0, c, g.grey(g.add(.72, g.mul(g.math("FRACT", g.mul(m[2], 3.3)), .5))), "MULTIPLY"); c = g.mix(g.mul(g.ramp(mid, .5, .7), .45), c, g.mix(1.0, c, (.5, .45, .4, 1), "MULTIPLY")); mo = g.ramp(g.noise(.07, 5, seed=12), .60, .68); c = g.mix(g.mul(mo, .7), c, g.mix(fine, (.04, .055, .018, 1), (.14, .17, .06, 1)))
    for x in (-.62, .62): d = g.n("VectorMath", {0: g.n("CombineXYZ", {0: g.math("ABSOLUTE", g.math("SUBTRACT", m[1], x)), 1: g.mul(g.math("SUBTRACT", g.math("ABSOLUTE", m[0]), .045), 1.0)}).outputs[0]}, operation="LENGTH").outputs["Value"]; c = g.mix(g.mul(g.ramp(g.add(d, g.mul(mid, .01)), .030, .006), .8), c, (.045, .035, .028, 1)); c = g.mix(g.ramp(d, .0052, .0045), c, (.13, .065, .035, 1))
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.05), .6))), "MULTIPLY"); return g.done(c, .9, g.add(g.mul(H, .0025), g.mul(mo, fine, .002)))
pk = planks(); B0 = len(LIB)
for i, (w, cup) in enumerate(((.19, .04), (.16, .02), (.21, .05), (.17, -.03), (.23, .03))): add(board(1.88, w, .022, i + 1.0, pk, cup), 20 + i, w, .022)
P0 = len(LIB)
for i, (l, r) in enumerate(((2.05, .056), (1.9, .052), (4.55, .042))): add(TR.trunk("post", l, r, 70 + i * 5.1, (barks[1], sw), "bark_brown_02", na=16 if i < 2 else 12, step=.10, thick=.004, bend=.010, bare=.55, moss=-.55, checks=1, strips=2, block=99), 30 + i, 2 * r, 2 * r)
def tin():
    """Corrugated sheet, its zinc grey where it still holds, rust eating in from the edges and round the nails."""
    g = G("tinsheet"); m = g.attr("m"); mid, fine, big = g.noise(.03, 5, seed=2), g.noise(.003, 3, seed=4), g.noise(.22, 4, seed=5); e = g.math("MAXIMUM", g.ramp(g.math("ABSOLUTE", m[1]), .55, .88), g.ramp(g.math("ABSOLUTE", m[0]), .20, .34)); r = g.ramp(g.add(g.mul(e, .20), g.mul(big, .95), g.mul(mid, .55)), .66, .92); c = g.mix(mid, (.17, .175, .18, 1), (.30, .31, .32, 1)); c = g.mix(r, c, g.mix(fine, (.075, .030, .014, 1), (.25, .105, .042, 1))); c = g.mix(g.mul(g.ramp(r, .1, .4), g.ramp(r, .7, .4), .6), c, (.38, .37, .34, 1)); c = g.mix(1.0, c, g.grey(g.add(.75, g.mul(g.noise(.02, 4, (1, 1, 1), seed=9), .45))), "MULTIPLY"); return g.done(c, g.add(.42, g.mul(r, .45)), g.add(g.mul(r, fine, .0008), g.mul(r, .0004)))
tn = tin(); T0 = len(LIB)
nx, ny, l, w = 7, 56, 1.78, .70; V = []
for i in range(nx + 1):
    for j in range(ny + 1): x, y = (i / nx - .5) * l, (j / ny - .5) * w; V.append((x, y, .0085 * math.sin(y / .076 * 2 * PI) + .010 * fbm((x * 1.2, y * 2, 4), .5) + .035 * max(0, (x / l + .5) - .9) * 10 * max(0, y / w + .1) + .02 * math.exp(-((x - .3) ** 2 + (y + .1) ** 2) / .01) * -1))
F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]; n = len(V); V += [(x, y, z - .0012) for x, y, z in V]; F += [tuple(n + q for q in f[::-1]) for f in F]; rim = [j for j in range(ny + 1)] + [i * (ny + 1) + ny for i in range(1, nx + 1)] + [nx * (ny + 1) + j for j in range(ny - 1, -1, -1)] + [i * (ny + 1) for i in range(nx - 1, 0, -1)]; F += [(rim[(i + 1) % len(rim)], rim[i], n + rim[i], n + rim[(i + 1) % len(rim)]) for i in range(len(rim))]
o = K.mesh("tin", V, F, tn); K.fix(o); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([(V[c.vertex_index][1], V[c.vertex_index][0], 0) for c in o.data.loops], np.float32).ravel()); o.data.shade_smooth(); add(o, 40, w, .02)
S0 = len(LIB); g = G("rock"); u = K.scan("rock_08", "4k"); c = g.mix(1.0, g.tri(u["c"], .4), (.75, .74, .72, 1), "MULTIPLY"); li = g.ramp(g.noise(.03, 4, seed=7), .56, .6); fine = g.noise(.003, 3); c = g.mix(g.mul(li, .8), c, g.mix(fine, (.25, .28, .2, 1), (.44, .46, .38, 1))); rk = g.done(c, .92, g.add(g.mul(g.tri(u["h"], .4), .008), g.mul(fine, .0008)))
for k in range(2):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)
    for v in b.verts: d = v.co.normalized(); s = sum(math.exp(-15 * (.7 + .3 * h1(q + k * 40)) / max(.05, d.dot(nn))) for q in range(12) for nn in [Vector((math.cos(q * 2.4 + k), math.sin(q * 2.4 + k), 1 - 2 * (q + .5) / 12)).normalized()] if d.dot(nn) > .05); v.co = d * min(1.2, -math.log(s) / 15) * (1 + .05 * N3.noise(d * 3 + Vector((k, 0, 0))))
    m = D.meshes.new("rock"); b.to_mesh(m); b.free(); m.transform(Matrix.Diagonal((.12, .095, .065, 1))); o = D.objects.new("rock", m); C.scene.collection.objects.link(o); o.data.materials.append(rk); m.shade_smooth(); add(o, 50 + k, .2, .06)

# ---- one sheet for all of them, before they are set out ------------------------
for i, (o, *_) in enumerate(LIB):
    a = o.data.attributes.new("lib", "INT", "FACE"); a.data.foreach_set("value", np.full(len(o.data.polygons), i, np.int32))
    for k in ("uv",):
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
one = K.join("lib", [o for o, *_ in LIB], 40); zof = [z for *_, z in LIB]
def share(c, n):
    i = round(c[2]) if abs(c[2] - round(c[2])) < .3 else 0
    if 20 <= i < 40: return .92 if abs(n[0]) < .7 or i >= 30 else 1.7 # (the ends show most)
    if 40 <= i < 50: return .75 if n[2] > 0 else .55 # (the boards)
    if 50 <= i < 60: return .7 if i < 52 else .5
    return .7 if n[2] > 0 else .3
K.layout(one, share, .0012, 60, 2048)
if SIZE and not os.environ.get("SHAPES"): K.sheet(one, "yard", SIZE)
# (the relief is in the sheet now: the shapes need fewer corners, on the phone fewer still)
def pieces(thin):
    """The library again as plain lists, each piece about its own middle."""
    global PC; PC = []; own = list(range(P0, P0 + 3)); ks = [i for i in range(len(LIB)) if i != T0 and i not in own]
    for keep, k in ((ks, thin), (own, max(thin, .5)), ([T0], 1.0)): # (the posts stay round, the tin keeps its waves)
        o = D.objects.new("thin", one.data.copy()); C.scene.collection.objects.link(o); b = bmesh.new(); b.from_mesh(o.data); la = b.faces.layers.int["lib"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[la] not in keep], context="FACES"); b.to_mesh(o.data); b.free()
        if k < 1: q = o.modifiers.new("thin", "DECIMATE"); q.ratio = k; o = K.real(o)
        print("thinned to", K.tris(o), flush=True); me = o.data; lib = np.empty(len(me.polygons), np.int32); me.attributes["lib"].data.foreach_get("value", lib); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
        for i in keep:
            ps = [p for p in me.polygons if lib[p.index] == i]; vs = sorted({v for p in ps for v in p.vertices}); at = {v: k for k, v in enumerate(vs)}; pts = co[vs] - np.array((0, 0, zof[i])); PC.append((i, (np.c_[pts, np.ones(len(vs))], [tuple(at[v] for v in p.vertices) for p in ps], [uv[p.loop_start:p.loop_start + p.loop_total] for p in ps], [0] * len(ps))))
        D.objects.remove(o)
    PC = dict(PC)

def shade(o, damp, reach=.22):
    """Shade where it is shut in, damp and moss low down, silver on top: into the corners' tones, 1.6 to the byte's 255."""
    m = o.data; n = len(m.vertices); tmp = D.materials.new("plain"); m.materials.clear(); m.materials.append(tmp); m.polygons.foreach_set("material_index", np.zeros(len(m.polygons), np.int32)); a = m.color_attributes.new("ao", "FLOAT_COLOR", "CORNER"); m.color_attributes.active_color = a; g = box("ground", -30, 30, -40, 20, -.2, 0); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
    C.scene.render.bake.target = "VERTEX_COLORS"; C.scene.world.light_settings.distance = reach; C.scene.cycles.samples = 24; bpy.ops.object.bake(type="AO"); C.scene.render.bake.target = "IMAGE_TEXTURES"; nl = len(m.loops); vi = np.empty(nl, np.int32); m.loops.foreach_get("vertex_index", vi); q = np.empty(nl * 4, np.float32); m.color_attributes["ao"].data.foreach_get("color", q); ao = q.reshape(-1, 4)[:, 0]
    m.color_attributes.remove(m.color_attributes["ao"]); D.objects.remove(g); co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3); no = np.empty(nl * 3, np.float32); m.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3); z = co[vi][:, 2]
    f1 = np.array([fbm(p, .16, 4) for p in co], np.float32)[vi]; f2 = np.array([fbm(p, .7, 3) for p in co], np.float32)[vi]; sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    c = np.empty(nl * 4, np.float32); m.color_attributes["Col"].data.foreach_get("color", c); c = c.reshape(-1, 4); t = c[:, :3] * (1 + .16 * f1 + .14 * f2)[:, None]; t *= (1 - .72 * (1 - np.clip(ao * 1.08, 0, 1)) ** 1.1)[:, None]; low = 1 - sm(z + f2 * .15, .02, damp); t *= 1 - low[:, None] * np.array((.45, .48, .53)); up = sm(no[:, 2], .3, .9); t *= 1 + .12 * up[:, None]
    moss = sm(f1 * .55 + f2 * .6 + .22 * low + .10 * up, .40, .70); g_ = t.mean(1, keepdims=True); t = t * (1 - .5 * moss[:, None]) + g_ * np.array((.60, .78, .30)) * .5 * moss[:, None]
    c[:, :3] = np.clip(t / 1.6, .004, 1); c[:, 3] = 1; m.color_attributes["Col"].data.foreach_set("color", c.ravel()); m.color_attributes.active_color = m.color_attributes["Col"]; m.color_attributes.render_color_index = 0; print(o.name, "triangles", K.tris(o), "tone %.2f" % t.mean(), flush=True)

# ---- set out -------------------------------------------------------------------
def lay(i, m, tone=(1, 1, 1)):
    P, f, u, q = PC[i]; b = sum(len(v) for v in V); V.append((P @ np.array(m).T)[:, :3]); F.extend(tuple(b + e for e in x) for x in f); U.extend(u); T.extend([tone] * len(f)); MI.extend(q)
def tone(v, warm=0.0, j=.15): q = v * rr(1 - j, 1 + j); return (q * (1 + warm), q, q * (1 - warm))
def cord(xc, end):
    """One row of the pile, pieces along x, their ends flush only roughly."""
    z = .17; j = 0
    while z < H - .05:
        y = Y0 + .06 + rr(0, .05); hs = []
        while y < Y1 - .08:
            i = R.randrange(NW); _, w, h, _z = LIB[i]; k = rr(.90, 1.12); w, h = w * k, h * k; round_ = i >= 10; flip = R.random() < .5
            if z + h > H + .02 - .13 * abs(math.sin(y * 2.3 + xc)) * (1 if z > H - .35 else 0): y += w * .8; continue
            roll = rr(0, 6.28) if round_ else (PI if flip else 0) + rr(-.22, .22); c = h / 2 if round_ else (0 if not flip else h); c = z + (c if round_ else (h + .004 if flip else -.004) if True else 0); d = rr(-.055, .055); pitch = rr(-.018, .018); old = rr(.72, 1.12) * (1.0 if R.random() > .15 else .7)
            lay(i, Tr(xc + d, y + w / 2, c + rr(-.004, .004)) @ Rz(rr(-.04, .04) + (PI if R.random() < .5 else 0)) @ Ry(pitch) @ Rx(roll) @ Matrix.Scale(k, 4, (0, 1, 0)) @ Matrix.Scale(k, 4, (0, 0, 1)), tone(old, rr(-.02, .05))); hs.append(h)
            y += w * (.80 if not round_ else .93)
        z += (sum(hs) / max(1, len(hs))) * .86 if hs else .09; j += 1
def pile(thin):
    """All of it as one shape; what nobody sees left out."""
    global R, rr, V, F, U, T, MI; pieces(thin); R = random.Random(23); rr = R.uniform; V, F, U, T, MI = [], [], [], [], []
    for x in (X0 + .33, X1 - .33): cord(x, 0)
    for x in (X0 + .33, X1 - .33): # what it lies on
        for s in (-.18, .18): lay(P0 + 2, Tr(x + s, (Y0 + Y1) / 2, .125) @ Rz(PI / 2) @ Rx(rr(0, 6)) @ Matrix.Scale(.93, 4, (1, 0, 0)), tone(.6))
    for x, top in ((X0 + .05, H + .08), (X1 - .05, H + .32)):
        for k, y in enumerate((Y0 - .10, Y1 + .10)): lay(P0 + k, Tr(x + rr(-.02, .02), y, top - (1.02 if not k else .95)) @ Ry(-PI / 2) @ Rx(rr(0, 6)), tone(1.0, 0, .1))
        lay(P0 + 2, Tr(x, (Y0 + Y1) / 2, top + .03) @ Rz(PI / 2) @ Rx(rr(0, 6)), tone(.95, 0, .1))
    ang = .17; cx = (X0 + X1) / 2; slope = lambda y, lift, x=0: Tr(cx + x * math.cos(ang), y, H + .262 + lift + x * math.sin(ang)) @ Ry(-ang)
    y = Y0 - .34; k = 0
    while y < Y1 + .30:
        i = B0 + (k * 3 + k // 5) % 5; w = LIB[i][1]; lay(i, slope(y + w / 2, .012 if k % 2 else .036, rr(-.03, .03)) @ Rz(rr(-.008, .008) + (PI if R.random() < .5 else 0)) @ Rx(PI if R.random() < .4 else 0), tone(1.0, .01, .2)); y += w * (.98 if k % 2 else .90); k += 1
    for q, (yy, tw, xx) in enumerate(((Y0 - .06, .03, .05), (Y0 + .56, -.05, -.04), (Y0 + 1.95, .02, .08), (Y0 + 3.3, -.03, .0))): lay(T0, slope(yy, .064 + .012 * (q % 2), xx) @ Rz(tw + (PI if q % 2 else 0)), tone(1.0, 0, .12))
    for q in range(9): xx, yy = rr(-.75, .65), (Y0 + .25, Y0 + .05, Y0 + .75, Y0 + 2.0, Y0 + 1.8, Y0 + 3.3, Y0 + 3.45, Y0 + 2.9, Y0 + .55)[q]; s = rr(.7, 1.15); lay(S0 + q % 2, slope(yy, .078 + .055 * s, xx) @ Rz(rr(0, 6)) @ Matrix.Scale(s, 4), tone(1.0, 0, .15))
    V = np.concatenate(V); o = K.mesh("pile", V.tolist(), F); m = o.data; L_ = m.uv_layers.new(name="uv"); L_.data.foreach_set("uv", np.concatenate(U).astype(np.float32).ravel()); a = m.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.array([(*t, 1) for f, t in zip(F, T) for _ in f], np.float32).ravel())
    print("set out", len(m.polygons), "faces,", K.tris(o), "triangles", flush=True)
    # what nobody sees goes: from all round, near and far, and from below the roof
    eyes = [((X0 + X1) / 2 + r_ * math.cos(a_ + r_), (Y0 + Y1) / 2 + (r_ + 1.3) * math.sin(a_ + r_), z) for r_ in (1.35, 2.2, 4.0) for z in (.25, 1.0, 1.65, 2.4) for a_ in np.linspace(0, 2 * PI, 13)[:-1]]; tree = BVHTree.FromPolygons([v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); seen = np.zeros(len(m.polygons), bool)
    for p in m.polygons:
        vs = [m.vertices[i].co for i in p.vertices]; pts = [p.center] + [p.center.lerp(v, .8) for v in vs]
        for e in eyes:
            if (Vector(e) - p.center).dot(p.normal) < .02: continue
            for c in pts:
                c = c + p.normal * .002; d = Vector(e) - c; l = d.length
                if tree.ray_cast(c, d / l, l)[0] is None: seen[p.index] = True; break
            if seen[p.index]: break
    b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[f for f in b.faces if not seen[f.index]], context="FACES"); b.to_mesh(m); b.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=.75 if thin > .2 else 1.05); K.mod(o, "WEIGHTED_NORMAL", keep_sharp=True); o = K.real(o); m = o.data; o.name = m.name = "things"; print("seen", K.tris(o), "triangles", flush=True)
    shade(o, .5); return o
if SIZE == 0:
    o = pile(.4) # (the shapes only, in clay with their tones)
    from PIL import Image
    g = G("clay"); vc = g.n("VertexColor", layer_name="Col").outputs[0]; q = g.mix(1.0, vc, (.8, .6, .42, 1), "MULTIPLY"); o.data.materials.clear(); o.data.materials.append(g.done(q, .9)); gm = G("gr"); box("ground", -30, 30, -10, 30, -.1, 0, gm.done((.1, .08, .06, 1), .95)); I = []
    for i, (e, a, l) in enumerate((((-4.9, 3.4, 1.5), (-5.9, 6.2, .8), 35), ((-8.6, 5.0, 1.7), (-6.4, 7.2, .8), 35), ((-4.75, 6.5, 1.3), (-5.4, 7.0, .8), 28), ((-7.6, 5.4, 2.6), (-6.0, 6.2, 1.6), 40))): f = f"{K.OUT}/yp{i}.png"; K.look(f, e, a, l, (640, 640), sun=(-.5, -.6, .7), samples=6); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (640 * 4, 640)); [w.paste(q, (i * 640, 0)) for i, q in enumerate(I)]; w.save(K.OUT + "/yard.jpg", quality=88); sys.exit()
mat = D.materials.get("yard") or D.materials.new("yard")
import shutil
for tag, thin in (("", .4), ("1", float(os.environ.get("PHONE", ".08")))): #  # (packed one by one: the phone's is set out from pieces of its own)
    if not tag and os.environ.get("SHAPES") == "1": continue
    o = pile(thin); o.data.materials.clear(); o.data.materials.append(mat); K.savetoned("yard-" + (tag or "0"), [o], "pack.mjs", .84, .003); q = f"{K.WORLD}/models/yard-{tag or 0}"; shutil.move(f"{q}{tag}.glb", f"{K.WORLD}/models/yard{tag}.glb"); os.remove(q + ("" if tag else "1") + ".glb"); D.objects.remove(o)
if not os.environ.get("SHAPES"): K.packs({"yard": (SIZE, 2048, 1024)}, (185, 200), (88, 95))
