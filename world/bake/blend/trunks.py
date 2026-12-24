# Logs as they lie in the weather, for the fireside and the yard: the bark in
# plates raised from a scan's own height, gone in places down to the silvered
# wood (its thickness is real), moss that swells, ends sawn a little askew,
# checked by drying, with the bark's ring about them, shelves of fungus. Each
# log is unrolled in strips, and a strip gets as much of the sheet as it is seen.
import kit as K, math, os, numpy as np, bpy
from kit import D, C
from mathutils import Matrix, Vector, noise as N3
from mathutils.bvhtree import BVHTree
PI = math.pi; step_ = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a)))); _H = {}
def height(scan):
    """A scan's height, as fine as the corners of a log lie (512 across), 0 to 1 about its middle."""
    if scan not in _H:
        from PIL import Image
        K.scan(scan, "4k"); im = Image.open(f"{K.DL}/{scan}-h-4k.jpg"); a = np.asarray(im.convert("F") if im.mode[0] in "IF" else im.convert("L"), np.float32); a = np.asarray(Image.fromarray(a).resize((160, 160), Image.BOX)); lo, hi = np.percentile(a, 3), np.percentile(a, 97); _H[scan] = np.clip((a - lo) / (hi - lo), 0, 1)[::-1]
    return _H[scan]
def at(H, u, v): n = H.shape[0]; x, y = u % 1 * n - .5, v % 1 * n - .5; i, j = int(math.floor(x)), int(math.floor(y)); a, b = x - i, y - j; return (H[j % n, i % n] * (1 - a) + H[j % n, (i + 1) % n] * a) * (1 - b) + (H[(j + 1) % n, i % n] * (1 - a) + H[(j + 1) % n, (i + 1) % n] * a) * b
def trunk(name, L, r, seed, mats, scan, place=Matrix(), na=80, step=.024, flat=None, bend=.012, thick=.010, bare=0.0, moss=0.0, checks=2, strips=8, block=18):
    """Along x, its middle at the origin, laid by place. flat: [x0, x1, height] a seat hewn on its back. bare, moss: -1 none .. 1 much. Corners carry f = (bare, moss, seat)."""
    H = height(scan); nx = max(4, int(L / step)); V, A, F, M, U, W = [], [], [], [], [], []; rot = place.to_3x3(); vs = 1 / (2 * PI * r)
    def rad(a, x): p = Vector((x * .9 + seed * 3.7, math.cos(a) * .7, math.sin(a) * .7 + seed)); return r * (1 + .075 * N3.noise(p) + .035 * N3.noise(p * 2.7) + .02 * math.sin(a * 2 + seed))
    mid = lambda x: (bend * math.sin(x * 1.9 + seed), bend * .7 * math.sin(x * 2.6 + seed * 2)); fb = lambda p, o=4: N3.fractal(p, 1.0, 2.0, o)
    def side(x, i, k=1.0, dx=0.0):
        a = 2 * PI * i / na; ca, sa = math.cos(a), math.sin(a); cy, cz = mid(x); h = at(H, i / na + seed * .37, (x + seed) * vs); p = Vector((x, ca * r, sa * r)); q = Vector((x * 2.1 + seed * 5, ca * r * 5, sa * r * 5)); nr = (rot @ Vector((0, ca, sa))).z
        b = fb(q) * 1.5 + fb(q * 4) * .35 + bare - .55 + .22 * step_(abs(x), L / 2 - .16, L / 2); kb = step_(b + (h - .5) * .3, -.09, .09)
        m = fb(p * 7 + Vector((seed, 9, 2))) * 1.1 + fb(p * 28) * .35 + nr * .55 + moss - .75 - .5 * kb; km = step_(m, -.05, .35)
        q = rad(a, x) * k + (1 - kb) * thick * 1.25 * (h - .72) - kb * thick * (.85 - .12 * math.sin(i * 1.7 + 2 * fb(q * 2))) + km * .007 * (.55 + .9 * abs(fb(p * 60))); y, z = cy + q * ca, cz + q * sa; s = 0
        if flat:
            e = min(step_(x, flat[0] - .035, flat[0] + .03), step_(-x, -flat[1] - .035, -flat[1] + .03)); lid = flat[2] + (1 - e) * .1 + .0035 * fb(Vector((x * 6, y * 9, seed))) - .007 * math.exp(-((x - (flat[0] + flat[1]) / 2) / .2) ** 2)
            if z > lid: s = step_(z - lid, 0, .004); z = lid
        return (x + dx, y, z), (b, m * (1 - s) - s, s)
    xs = [-L / 2 + L * i / nx for i in range(nx + 1)]
    for x in xs:
        for i in range(na): v, f = side(x, i); V.append(v); A.append(f)
    for j in range(nx):
        for i in range(na): i2 = (i + 1) % na; F.append((j * na + i, j * na + i2, (j + 1) * na + i2, (j + 1) * na + i)); M.append(0); U.append([(i / na, xs[j], seed), ((i + 1) / na, xs[j], seed), ((i + 1) / na, xs[j + 1], seed), (i / na, xs[j + 1], seed)]); W.append((i * strips // na, j // block))
    rr = lambda n: (math.sin(n * 91.7 + seed * 13.1) * 43758.5453) % 1
    for s in (-1, 1): # the end: the bark's edge, a step down to the wood that stands proud, dried cracks running to the heart
        o0 = 0 if s < 0 else nx * na; x = s * L / 2; cy, cz = mid(x); tilt = ((rr(s) - .5) * .09, (rr(s + 5) - .5) * .09); cr = [(int(rr(s * 3 + q) * na), .006 + .016 * rr(q + s), .15 + .5 * rr(q * 7 + s)) for q in range(checks)]
        P = [o0]; uv = lambda y, z: ((y - cy) / r, (z - cz) / r, 10 + seed + s * .31)
        for k, d in ((.978, .003), (.935, .0035), (.925, .0085), (.75, .009), (.5, .009), (.25, .008)):
            P.append(len(V))
            for i in range(na):
                y0, z0 = V[o0 + i][1], V[o0 + i][2]; y, z = cy + (y0 - cy) * k, cz + (z0 - cz) * k; w = sum(dp * step_(k, ln, 1.0) * math.exp(-(min((i - i0) % na, (i0 - i) % na) / .7) ** 2) for i0, dp, ln in cr); V.append((x + s * (d + .0016 * math.sin(z * 160 + y * 30) * (k < .93) - w) + (y - cy) * tilt[0] + (z - cz) * tilt[1], y, z)); A.append((1, -1, 0))
        for i in range(na): # (the bark's own edge follows the saw)
            q = V[o0 + i]; V[o0 + i] = (q[0] + (q[1] - cy) * tilt[0] + (q[2] - cz) * tilt[1], q[1], q[2])
        c = len(V); V.append((x + s * .008, cy, cz)); A.append((1, -1, 0))
        for q in range(6):
            for i in range(na): i2 = (i + 1) % na; f = (P[q] + i, P[q + 1] + i, P[q + 1] + i2, P[q] + i2); f = f if s < 0 else f[::-1]; F.append(f); M.append(1); U.append([uv(*V[e][1:]) for e in f]); W.append((99, s))
        for i in range(na): f = (P[6] + i, c, P[6] + (i + 1) % na); f = f if s < 0 else f[::-1]; F.append(f); M.append(1); U.append([uv(*V[e][1:]) for e in f]); W.append((99, s))
    return solid(name, V, F, M, U, W, A, mats, place, lambda k, u: (u[0] * 2 * PI * r, u[1]) if k[0] != 99 else (u[0] * r, u[1] * r))
_n = [0]
def solid(name, V, F, M, U, W, A, mats, place, flatuv):
    """A shape with its own measures "m", its corners' "f", and for each patch W its flat map in metres."""
    m = D.meshes.new(name); m.from_pydata([place @ Vector(v) for v in V], [], F); o = D.objects.new(name, m); C.scene.collection.objects.link(o)
    for q in mats: m.materials.append(q)
    if mats: m.polygons.foreach_set("material_index", M)
    ids = {}; own = [ids.setdefault(w, len(ids)) for w in W]; g = m.uv_layers.new(name="uv"); T = []
    for w, u, i in zip(W, U, own): T += [(p + 3.0 * ((_n[0] + i) % 40), q + 3.0 * ((_n[0] + i) // 40)) for p, q in (flatuv(w, e) for e in u)]
    g.data.foreach_set("uv", np.array(T, np.float32).ravel()); a = m.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([e for u in U for e in u], np.float32).ravel()); a = m.attributes.new("f", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.array(A, np.float32).ravel()); a = m.attributes.new("isle", "INT", "FACE"); a.data.foreach_set("value", np.array([_n[0] + i for i in own], np.int32)); _n[0] += len(ids)
    if place.determinant() < 0: m.flip_normals()
    m.shade_smooth(); return o
def fungus(mats, w, d, place, seed=0.0, t=.009):
    """A shelf of bracket fungus: grown half round out of the bark (towards -y), banded, pale and pored below. f = (how far out, band's wander, above or below)."""
    na, nr = 16, 6; V, F, M, U, W, A = [], [], [], [], [], []
    for top in (1, 0):
        o = len(V)
        for i in range(nr + 1):
            for j in range(na + 1): a = PI * j / na; k = i / nr; wv = 1 + .10 * N3.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, seed))) + .03 * math.sin(a * 9 + seed); z = t * (1.1 * (1 - k ** 1.6) + .12 * math.sin(k * 14) * (1 - k)) + .10 * d * k * math.sin(a * 3 + seed) if top else -t * .35 * (1 - k ** 3) + .10 * d * k * math.sin(a * 3 + seed); V.append((math.cos(a) * w * k * wv, .012 - math.sin(a) * (d + .012) * k * wv, z)); A.append((k * wv, 0, top))
        for i in range(nr):
            for j in range(na): f = (o + i * (na + 1) + j, o + (i + 1) * (na + 1) + j, o + (i + 1) * (na + 1) + j + 1, o + i * (na + 1) + j + 1); f = f[::-1] if top else f; F.append(f); M.append(0); U.append([(V[e][0], V[e][1], top) for e in f]); W.append((top, 0))
    return solid("fungus", V, F, M, U, W, A, mats, place, lambda k, u: (u[0], u[1]))
def spread(o, eyes, others=(), low=.25, margin=.0006, at_=2048, cull=True, weigh=None):
    """Each patch of o as large on the sheet as it is seen from the eyes; what nobody sees at all is taken away."""
    import bmesh
    m = o.data; T = BVHTree.FromPolygons([v.co for v in m.vertices] + [v.co for q in others for v in q.data.vertices], [tuple(p.vertices) for p in m.polygons] + [tuple(i + b for i in p.vertices) for q, b in zip(others, np.cumsum([len(m.vertices)] + [len(q.data.vertices) for q in others])[:-1]) for p in q.data.polygons]); E = [Vector(e) for e in eyes]; seen = np.zeros(len(m.polygons), np.int32)
    for p in m.polygons:
        c = p.center + p.normal * .0025
        for e in E:
            d = e - c; l = d.length; d /= l
            if d.dot(p.normal) > .1 and T.ray_cast(c, d, l)[0] is None: seen[p.index] += 1
    isle = np.empty(len(m.polygons), np.int32); m.attributes["isle"].data.foreach_get("value", isle); n = isle.max() + 1; cnt = np.bincount(isle, minlength=n); part = np.bincount(isle, seen > 0, n) / np.maximum(cnt, 1); mean = np.bincount(isle, seen, n) / np.maximum(cnt, 1) / len(E); share = np.where(part < .06, low * .6, np.where((part < .3) | (mean < .02), low * 2, 1.0))
    if weigh: share *= np.array([weigh(i) for i in range(n)])
    per = np.array([p.loop_total for p in m.polygons]); uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * np.repeat(share[isle], per)[:, None]; m.uv_layers[0].data.foreach_set("uv", uv.ravel().astype(np.float32)); area0 = sum(p.area for p in m.polygons)
    if cull:
        b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); keep = {v for f in b.faces if seen[f.index] for v in f.verts}; bmesh.ops.delete(b, geom=[f for f in b.faces if not any(v in keep for v in f.verts)], context="FACES"); b.to_mesh(m); b.free()
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=margin); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get("uv", q); q = q.reshape(-1, 2); isle = np.empty(len(m.polygons), np.int32); m.attributes["isle"].data.foreach_get("value", isle); D_, A_, fill = [], [], 0
    for p in m.polygons:
        s = q[p.loop_start:p.loop_start + p.loop_total]; ua = abs(sum(s[i - 1][0] * s[i][1] - s[i][0] * s[i - 1][1] for i in range(len(s)))) / 2; fill += ua
        if share[isle[p.index]] >= .99 and p.area > 0: D_.append(math.sqrt(ua / p.area) * at_); A_.append(p.area)
    print("spread", o.name, "texels a metre at", at_, int(np.average(D_, weights=A_)), "filled", round(fill, 2), "triangles", K.tris(o), "area", round(area0, 1), "->", round(sum(p.area for p in m.polygons), 1), flush=True)
    for k in ("m", "f", "isle"): pass
def around(c, dist=(1.1, 2.4), z=(.16, .6, 1.2, 1.65), n=12): return [(c[0] + d * math.cos(2 * PI * k / n + d), c[1] + d * math.sin(2 * PI * k / n + d), h) for d in dist for h in z for k in range(n)]

# ---- what they are made of ----------------------------------------------------
class G(K.G):
    def __init__(s, n): super().__init__(n); s.pos = s.n("NewGeometry").outputs["Position"]; s.nrm = s.n("NewGeometry").outputs["Normal"]
    def sep(s, v): return s.n("SeparateXYZ", {0: v}).outputs
    def grey(s, v): return s.n("CombineColor", {0: v, 1: v, 2: v}).outputs[0]
    def add(s, *a): q = a[0]; [q := s.math("ADD", q, b) for b in a[1:]]; return q
    def mul(s, *a): q = a[0]; [q := s.math("MULTIPLY", q, b) for b in a[1:]]; return q
    def inv(s, a): return s.math("SUBTRACT", 1.0, a)
    def img(s, i, vec, **k): q = s.n("TexImage", {"Vector": vec}, **k); q.image = i; return q.outputs[0]
    def shut(s, d=.12): return s.inv(s.n("AmbientOcclusion", {"Distance": d}, samples=4).outputs["AO"])
    def attr(s, n): return s.sep(s.n("Attribute", attribute_name=n).outputs["Vector"])
    def done(s, c, r, h=None, dist=1.0):
        nn = s.nrm if h is None else s.n("Bump", {"Strength": 1.0, "Distance": dist, "Height": h, "Normal": s.nrm}).outputs[0]; b = s.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": 0.0, "Normal": nn}); s.n("OutputMaterial", {"Surface": b}); return s.m
def bark(name, scan, r, val=1.3, sat=.8, tint=(1, 1, 1), grey=.35, deep=.008, soil=.10, soot=None):
    """The skin of a trunk() of that radius."""
    g = G(name); u = K.scan(scan, "4k"); w = K.scan("rough_wood", "4k"); m = g.attr("m"); f = g.attr("f"); vs = 1 / (2 * PI * r); P = g.n("CombineXYZ", {0: g.add(m[0], g.mul(m[2], .37)), 1: g.mul(g.add(m[1], m[2]), vs)}).outputs[0]
    big, mid, fine = g.noise(.5), g.noise(.07, seed=3), g.noise(.005, 3, seed=5); z = g.sep(g.pos)[2]; H = g.img(u["h"], P); bare, moss, seat = f
    c = g.mix(1.0, g.n("HueSaturation", {"Saturation": sat, "Value": val, "Color": g.img(u["c"], P)}).outputs[0], (*tint, 1), "MULTIPLY")
    silver = g.mix(1.0, g.grey(g.add(.22, g.mul(H, .9))), (.44, .43, .40, 1), "MULTIPLY"); c = g.mix(g.mul(g.ramp(big, .4, .7), grey), c, silver); c = g.mix(g.mul(g.ramp(H, .42, .08), .6), c, g.mix(1.0, c, (.34, .30, .27, 1), "MULTIPLY"))
    # where the bark has let go: grey wood with its grain along the log, brown and damp still at the lips, and the beetles' galleries
    Q = g.n("CombineXYZ", {0: g.mul(g.add(m[0], g.mul(m[2], .13)), 2 * PI * r / 1.1), 1: g.mul(g.add(m[1], m[2]), 1 / 1.1)}).outputs[0]; wc = g.n("HueSaturation", {"Saturation": .75, "Value": 1.5, "Color": g.img(w["c"], Q)}).outputs[0]; wh = g.img(w["h"], Q)
    v = g.add(bare, g.mul(g.math("SUBTRACT", H, .5), .3), g.mul(g.math("SUBTRACT", fine, .5), .08)); off = g.ramp(v, -.03, .03); wc = g.mix(g.ramp(v, .5, .06), wc, g.mix(1.0, wc, (.66, .47, .33, 1), "MULTIPLY"))
    gal = g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.noise(.045, 2, (1, 1, 1), seed=31), .5)), .012, .004); gal = g.mul(gal, g.ramp(g.noise(.2, 2, seed=33), .5, .6)); wc = g.mix(g.mul(gal, .6), wc, (.09, .06, .04, 1))
    seatc = g.mix(1.0, wc, (.86, .70, .54, 1), "MULTIPLY"); seatc = g.mix(g.mul(g.ramp(mid, .5, .75), .4), seatc, g.mix(1.0, seatc, (.45, .36, .3, 1), "MULTIPLY")); wc = g.mix(seat, wc, seatc); off = g.math("MAXIMUM", off, seat)
    lip = g.mul(g.ramp(v, -.16, -.03), g.inv(off)); c = g.mix(g.mul(lip, .55), c, (.075, .045, .028, 1)); c = g.mix(off, c, wc); h = g.add(g.mul(H, deep, g.inv(off)), g.mul(off, g.add(g.mul(wh, .004), g.mul(gal, -.0016), -.003)))
    li = g.mul(g.ramp(g.add(g.noise(.03, 3, seed=21), g.mul(fine, .08)), .66, .69), g.ramp(big, .42, .58), g.inv(seat)); c = g.mix(g.mul(li, .8), c, g.mix(fine, (.27, .31, .23, 1), (.45, .48, .40, 1))); h = g.add(h, g.mul(li, .0007))
    mo = g.ramp(g.add(moss, g.mul(g.math("SUBTRACT", fine, .5), .5), g.mul(g.math("SUBTRACT", .5, H), .3)), 0.0, .16); tuft = g.noise(.0028, 2, seed=41); c = g.mix(mo, c, g.mix(g.ramp(g.add(g.mul(tuft, .7), g.mul(mid, .4)), .35, .75), (.035, .05, .012, 1), (.17, .20, .055, 1))); h = g.add(h, g.mul(mo, tuft, .004))
    e = g.ramp(g.add(z, g.mul(mid, .06)), soil + .03, .02); c = g.mix(g.mul(e, .75), c, (.075, .058, .042, 1))
    if soot: d = g.n("VectorMath", {0: g.pos, 1: (*soot[0], .2)}, operation="DISTANCE").outputs["Value"]; k = g.mul(g.ramp(g.add(d, g.mul(mid, .25)), soot[1], soot[1] - .4), .55); c = g.mix(k, c, g.mix(1.0, c, (.3, .27, .25, 1), "MULTIPLY")) # (smoked on the side of the fire)
    c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.09), .6))), "MULTIPLY"); return g.done(c, g.math("SUBTRACT", g.add(.88, g.mul(mo, .08)), g.mul(seat, .40)), h)
ENDS = os.environ.get("ENDS", "/tmp/ends") # (four sawn ends, ../ends.py: end0.png to end3.png)
def sawn(name="sawn", val=.7, soil=.10, green=.45, rings=0, warm=None):
    g = G(name); q = g.attr("m"); w = g.mul(q[2], 5.3); which = g.math("FLOOR", g.mul(g.math("FRACT", g.mul(q[2], .7317)), 4.0)); ca, sa = g.math("COSINE", w), g.math("SINE", w)
    P = g.n("CombineXYZ", {0: g.add(.5, g.mul(.49, g.math("SUBTRACT", g.mul(q[0], ca), g.mul(q[1], sa)))), 1: g.add(.5, g.mul(.49, g.add(g.mul(q[0], sa), g.mul(q[1], ca))))}).outputs[0]; c = hh = None
    for i in range(4):
        im = D.images.load(f"{ENDS}/end{i}.png", check_existing=True); im.alpha_mode = "CHANNEL_PACKED"; t = g.n("TexImage", {"Vector": P}, extension="EXTEND"); t.image = im; k, a = t.outputs
        if c is None: c, hh = k, a
        else: b = g.math("GREATER_THAN", which, i - .5); c = g.mix(b, c, k); hh = g.add(g.mul(hh, g.inv(b)), g.mul(a, b))
    mid, fine = g.noise(.05, 5, seed=3), g.noise(.004, 3, seed=6); R = g.math("SQRT", g.add(g.mul(q[0], q[0]), g.mul(q[1], q[1]))); c = g.n("HueSaturation", {"Color": c, "Saturation": 1.05, "Value": val}).outputs[0]; c = g.mix(g.mul(g.ramp(mid, .4, .66), .65), c, g.mix(1.0, c, (.50, .51, .50, 1), "MULTIPLY"))
    if warm: c = g.mix(1.0, c, (*warm, 1), "MULTIPLY")
    if rings: t = g.math("FRACT", g.add(g.mul(R, rings), g.mul(g.noise(.035, 3, seed=8), 2.2))); late = g.mul(g.ramp(t, .35, .92), g.ramp(t, 1.0, .95)); c = g.mix(g.mul(late, .55), c, g.mix(1.0, c, (.50, .40, .30, 1), "MULTIPLY")) # (summer wood dark at each year's end)
    saw = g.n("TexWave", {"Vector": g.n("CombineXYZ", {0: g.add(q[0], g.mul(q[1], .3)), 1: 0.0}), "Scale": 9.0, "Distortion": .6}).outputs[1]; c = g.mix(g.mul(saw, .14), c, g.mix(1.0, c, (.45, .43, .4, 1), "MULTIPLY"))
    rim = g.ramp(g.add(R, g.mul(g.math("SUBTRACT", mid, .5), .03)), .915, .935); c = g.mix(rim, c, g.mix(fine, (.055, .036, .026, 1), (.20, .13, .085, 1))); alg = g.mul(g.ramp(g.add(mid, g.mul(q[1], .16)), .5, .7), green); c = g.mix(alg, c, (.12, .14, .07, 1))
    c = g.mix(g.mul(g.ramp(g.add(g.sep(g.pos)[2], g.mul(mid, .05)), soil + .03, .02), .7), c, (.075, .058, .042, 1)); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.09), .55))), "MULTIPLY"); return g.done(c, .9, g.add(g.mul(hh, .0065), g.mul(saw, .0005), g.mul(fine, .0004)))
def shelf(name="shelf", warm=(.30, .19, .10)):
    g = G(name); f = g.attr("f"); fine, mid = g.noise(.002, 3, seed=2), g.noise(.02, 4, seed=4); k = g.add(f[0], g.mul(g.math("SUBTRACT", mid, .5), .12)); band = g.math("FRACT", g.mul(k, 5.5)); c = g.mix(g.ramp(band, .1, .75), (.10, .065, .045, 1), (*warm, 1)); c = g.mix(g.ramp(band, .72, .95), c, (.36, .33, .28, 1)); c = g.mix(g.ramp(k, .86, .97), c, (.58, .52, .41, 1)); c = g.mix(f[2], (.50, .44, .33, 1), c)
    c = g.mix(1.0, c, g.grey(g.add(.72, g.mul(fine, .55))), "MULTIPLY"); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.03), .6))), "MULTIPLY"); return g.done(c, .8, g.add(g.mul(band, .0009), g.mul(fine, .0004)))
def splitwood(l, r, a0, wide, seed, mats, at=Matrix(), nx=26):
    """A quarter of a round: bark outside, two faces torn along the grain, its ends sawn."""
    V, A, F, M, U = [], [], [], [], []; nb, ns = 8, 7; sec = []
    for k in range(nb + 1): t = k / nb; a = a0 + wide * t; sec.append((a, 1.0, 0))
    for f in (1, 0):
        for k in range(1, ns if f else ns): t = k / ns; a = a0 + wide * f; q = (1 - t) if f else t; sec.append((a, max(q, .03), 1))
    sec.insert(nb + ns, (a0 + wide / 2, .02, 1)) ; m = len(sec); per = []
    for i in range(nx + 1):
        x = (i / nx - .5) * l
        for k, (a, q, f) in enumerate(sec):
            bend = .010 * math.sin(x * 7 + seed); w = N3.fractal(Vector((x * 3, q * 6 + a, seed)), 1.0, 2.0, 4) * .010 + N3.noise(Vector((x * 1.4, q * 90 + a * 20, seed))) * .004 if f else N3.fractal(Vector((x * 8, a * 5, seed)), 1.0, 2.0, 4) * .006; y, z = math.cos(a) * r * q, math.sin(a) * r * q; nr = Vector((math.cos(a), math.sin(a))) if not f else Vector((-math.sin(a), math.cos(a))) * (1 if a > a0 + wide / 2 else -1); V.append((x + (.003 * N3.noise(Vector((y * 40, z * 40, seed))) if i in (0, nx) else 0), y + nr.x * w + bend, z + nr.y * w)); A.append((1 if f else -.2 + N3.noise(Vector((x * 5, a * 3, seed))) * .9, -1, 0))
    for i in range(nx):
        for k in range(m): k2 = (k + 1) % m; F.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k)); f = sec[k][2] or sec[k2][2]; M.append(1 if f else 0); u = lambda q: (sec[q][0] / 6.283 if not f else (k + (q != k)) * .021 + seed, 0); U.append([(u(k)[0], V[0][0] + i / nx * l, seed), (u(k2)[0], V[0][0] + i / nx * l, seed), (u(k2)[0], V[0][0] + (i + 1) / nx * l, seed), (u(k)[0], V[0][0] + (i + 1) / nx * l, seed)])
    for i, s in ((0, -1), (nx, 1)): f = [i * m + k for k in range(m)]; f = f[::-1] if s < 0 else f; F.append(tuple(f)); M.append(2); U.append([(V[q][1] / r * .92, V[q][2] / r * .92, 10 + seed * 1.7 + s * .31) for q in f])
    o = K.mesh("split", V, F); [o.data.materials.append(q) for q in mats]; o.data.polygons.foreach_set("material_index", M); a = o.data.attributes.new("m", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", np.array([e for u in U for e in u], np.float32).ravel()); a = o.data.attributes.new("f", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.array(A, np.float32).ravel()); o.data.shade_smooth(); o.data.transform(at); return o
def riven():
    """Wood torn along its grain, a year old: pale, a little grey, the heart redder."""
    g = G("riven"); m = g.attr("m"); w = K.scan("ash_veneer"); r = K.scan("rough_wood"); P = g.n("CombineXYZ", {0: g.mul(m[1], 1.6), 1: g.mul(m[0], 4.0)}).outputs[0]; P2 = g.n("CombineXYZ", {0: g.mul(m[0], 2.4), 1: g.mul(m[1], 1.6)}).outputs[0]; mid = g.noise(.05, 5, seed=3); fine = g.noise(.0025, 3, seed=6); c = g.mix(1.0, g.img(w["c"], P), (1.0, .76, .50, 1), "MULTIPLY"); H = g.img(r["h"], P2); c = g.mix(1.0, c, g.grey(g.add(.45, g.mul(H, .8))), "MULTIPLY"); c = g.mix(g.mul(g.ramp(mid, .45, .7), .5), c, g.mix(1.0, c, (.55, .53, .50, 1), "MULTIPLY")); c = g.mix(1.0, c, g.grey(g.inv(g.mul(g.shut(.06), .7))), "MULTIPLY"); return g.done(c, .88, g.add(g.mul(H, .006), g.mul(fine, .0005)))
