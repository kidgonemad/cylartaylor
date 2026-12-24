# The engine: a six-axle road diesel of the eighties and nineties with a wide
# nose, dark faded paint, a worn dull yellow edge, nobody's name on it and a
# number that never was. models/loco.glb: "loco" (sheet "loco"), "glass",
# "lamps". Metres, rail top z = 0, x from the nose (0) back, y across; the
# front platform reaches -0.55, the coupler (running.py) -1.0. The two sides
# mirror each other and share the sheet; what may not be mirrored (numbers,
# what stands on the middle line) is made once.
#   python loco.py [sheet size, 0: only a look] [samples]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, random, bpy, bmesh
from kit import box, tube, lathe, sweep, rounded, inset, plate, D, C
from mathutils import Matrix, Vector
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4); PI = math.pi; random.seed(7)
DK, HW, W, CAB = 1.62, .98, 1.5, 4.42 # the deck; half the hood; half the deck and cab; the cab's eaves
S, U = [], [] # (one side, mirrored; the single things)

def tube(name, pts, r, mat=None, sides=8, smooth=True):
    """As kit's, made straight away (thousands of small rods: each asked the whole scene anew)."""
    P = [Vector(p) for p in pts]; n = len(P); sides = max(4, sides); V, F = [], []; T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    u = T[0].cross(Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))).normalized()
    for i in range(n):
        u = (u - T[i] * u.dot(T[i])).normalized(); v = T[i].cross(u); k = 1.
        if 0 < i < n - 1: k = 1 / max(.6, math.cos((P[i] - P[i - 1]).angle(P[i + 1] - P[i], 0) / 2))
        V += [P[i] + (u * math.cos(2 * PI * j / sides) + v * math.sin(2 * PI * j / sides)) * r * (k ** .5) for j in range(sides)]
    F = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)] + [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
    o = K.mesh(name, V, F, mat); o.data.shade_smooth(); return o
def join(name, L, angle=35):
    """As kit's, all of them made plain in one go."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in L: o.select_set(True)
    C.view_layer.objects.active = L[0]; bpy.ops.object.convert(target="MESH")
    for q in bpy.context.selected_objects: # (what runs the engine's whole length is cut every two metres or so: in one piece it set the scale of the whole sheet)
        if q.dimensions.x > 3.2:
            m = bmesh.new(); m.from_mesh(q.data); m.transform(q.matrix_world); q.matrix_world = Matrix(); xs_ = [v.co.x for v in m.verts]; a, c = min(xs_), max(xs_); n = math.ceil((c - a) / 2.3)
            for i in range(1, n):
                g = bmesh.ops.bisect_plane(m, geom=m.verts[:] + m.edges[:] + m.faces[:], dist=1e-5, plane_co=(a + (c - a) * i / n, 0, 0), plane_no=(1, 0, 0)); bmesh.ops.split_edges(m, edges=[e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
            m.to_mesh(q.data); m.free()
    bpy.ops.object.join(); o = C.view_layer.objects.active; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(angle)); K.mod(o, "WEIGHTED_NORMAL", keep_sharp=True); return K.real(o)
K.join = join

# ---- what it is painted with ----
def picture(name, w, h, draw):
    """White on black, for lettering."""
    from PIL import Image, ImageDraw
    f = f"{K.OUT}/{name}.png"; im = Image.new("L", (w, h), 0); draw(ImageDraw.Draw(im)); im.save(f); i = D.images.load(f, check_existing=False); i.colorspace_settings.name = "Non-Color"; return i
def letters(d, xy, s, size, face="/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"):
    from PIL import ImageFont
    d.text(xy, s, 255, ImageFont.truetype(face, size), anchor="mm")
# Two old colours, the pale one below, a stripe between them; on the nose the stripe comes down to a point.
SLATE, PALE, LINE, OLD, PRIMER = (.050, .100, .128), (.36, .325, .245), (.33, .092, .030), (.155, .052, .040), (.235, .115, .070)
S0, S1 = 2.70, 2.83
# What has run down from where: every hinge, latch, bolt and seam says so as it is made, and it is drawn from the side
# (x -1 to 23, z 0 to 5) and from the front (y -2 to 2) into pictures the paint looks at: rust, oil, bare chips, patches.
PX = 300; RUST, OIL, CHIP, PATCH, FRONT = [], [], [], [], []
SIDE_I, FRONT_I = (D.images.new(n, 8, 8) for n in ("side", "front"))
def draw_marks():
    import numpy as np; from PIL import Image, ImageFilter
    rnd = np.random.default_rng(5); H = 5 * PX
    def runs(a, L, x0):
        for x, z, w, l, k in L:
            for q in range(max(3, int(w * 170))):
                n = int(l * PX * rnd.uniform(.25, 1.1)); c = (x - x0 + rnd.normal(0, w * .33)) * PX; y = int((5 - z) * PX); r = .8 + rnd.pareto(2.2) * 1.6; r = min(r, 8); wob = np.cumsum(rnd.normal(0, .10, max(n, 1)))
                for i in range(n):
                    yy = y + i; 
                    if yy >= H or yy < 0: break
                    t = i / n; v = k * rnd.uniform(.75, 1) * (1 - t) ** 1.4 * (1 if t > .02 else .6); cc = c + wob[i] * min(1, t * 3); i0 = int(cc - r - 1); i1 = int(cc + r + 2)
                    if i0 < 0 or i1 >= a.shape[1]: break
                    xs = np.arange(i0, i1); a[yy, i0:i1] = np.maximum(a[yy, i0:i1], v * np.clip(1.2 - np.abs(xs - cc) / r, 0, 1))
    def blots(a, L, x0):
        for x, z, rx, rz, k in L:
            for q in range(int(10 + 420 * (rx * rz) ** .5)):
                cx, cy = (x - x0 + rnd.normal(0, rx * .5)) * PX, (5 - z + rnd.normal(0, rz * .5)) * PX; r = min(9, 1 + rnd.pareto(1.7) * 1.1) * k; i0, i1, j0, j1 = int(cx - r - 1), int(cx + r + 2), int(cy - r - 1), int(cy + r + 2)
                if i0 < 0 or j0 < 0 or i1 >= a.shape[1] or j1 >= H: continue
                yy, xx = np.mgrid[j0:j1, i0:i1]; e = rnd.uniform(.5, 1.6); a[j0:j1, i0:i1] = np.maximum(a[j0:j1, i0:i1], np.clip(r + .5 - np.hypot((xx - cx) * e, (yy - cy) / e), 0, 1))
    def rects(a, L, x0):
        for x, X, z, Z, k in L:
            i0, i1, j0, j1 = int((x - x0) * PX), int((X - x0) * PX), int((5 - Z) * PX), int((5 - z) * PX); e = lambda n, s: np.convolve(rnd.normal(0, s, n + 40), np.ones(41) / 6.4, "valid")[:n]
            yy, xx = np.mgrid[j0 - 20:j1 + 20, i0 - 20:i1 + 20]; n, m = xx.shape[1], xx.shape[0]; t, bt, l, r = e(n, 2.2), e(n, 3), e(m, 1.6), e(m, 1.6)
            v = (np.clip(yy - j0 - t[None] + .5, 0, 1) * np.clip(j1 - yy + bt[None] + .5, 0, 1) * np.clip(xx - i0 - l[:, None] + .5, 0, 1) * np.clip(i1 - xx + r[:, None] + .5, 0, 1)); a[j0 - 20:j1 + 20, i0 - 20:i1 + 20] = np.maximum(a[j0 - 20:j1 + 20, i0 - 20:i1 + 20], v * k)
    for img, W_, x0, (ru, oi, ch, pa) in ((SIDE_I, 24, -1, (RUST, OIL, CHIP, PATCH)), (FRONT_I, 4, -2, [[q[1:] for q in FRONT if q[0] == k] for k in "rocp"])):
        A = [np.zeros((H, W_ * PX), np.float32) for _ in range(4)]; runs(A[0], ru, x0); runs(A[1], oi, x0); blots(A[2], ch, x0); rects(A[3], pa, x0)
        f = f"{K.OUT}/{img.name}.png"; A[1] = np.asarray(Image.fromarray((A[1] * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
        Image.fromarray(np.dstack([np.clip(a, 0, 1) * 255 for a in A[:3]]).astype("uint8")).save(f); Image.fromarray((A[3] * 255).astype("uint8")).save(f[:-4] + "-p.png")
        for i, g in ((img, f), (D.images[img.name + "-p"], f[:-4] + "-p.png")): i.source = "FILE"; i.filepath = g; i.reload(); i.colorspace_settings.name = "Non-Color"
for n in ("side-p", "front-p"): D.images.new(n, 8, 8)
def marks(g, p, nx):
    """-> rust, oil, chips, patch at this point: from the front where it looks forward at the nose, else from the side."""
    f = g.math("MULTIPLY", g.math("GREATER_THAN", g.math("ABSOLUTE", nx), .55), g.math("LESS_THAN", p[0], 2.1)); v = g.math("DIVIDE", p[2], 5); out = []
    us, uf = g.n("CombineXYZ", {0: g.math("DIVIDE", g.math("ADD", p[0], 1), 24), 1: v}), g.n("CombineXYZ", {0: g.math("DIVIDE", g.math("ADD", p[1], 2), 4), 1: v})
    for a, b_ in (("side", "front"), ("side-p", "front-p")): t = [g.n("TexImage", {"Vector": u}, extension="CLIP") for u in (us, uf)]; t[0].image, t[1].image = D.images[a], D.images[b_]; out.append(g.n("SeparateColor", {0: g.mix(f, t[0].outputs[0], t[1].outputs[0])}).outputs)
    return out[0][0], out[0][1], out[0][2], out[1][0]
def livery(g, p, tone):
    """slate over pale with the stripe between."""
    v = g.math("MULTIPLY", g.math("LESS_THAN", p[0], 1.0), g.math("MULTIPLY", g.math("SUBTRACT", 1.43, g.math("MINIMUM", g.math("ABSOLUTE", p[1]), 1.43)), .52)); z = g.math("ADD", p[2], v)
    return g.mix(g.ramp(z, S1 - .003, S1 + .003), g.mix(g.ramp(z, S0 - .003, S0 + .003), (*PALE, 1), (*LINE, 1)), (*SLATE, 1))
def stencil(img, axis, y0, y1, z0, z1, ink, *_):
    def f(g, c, p):
        u = g.math("DIVIDE", g.math("SUBTRACT", p[axis], y0), y1 - y0); v = g.math("DIVIDE", g.math("SUBTRACT", p[2], z0), z1 - z0)
        t = g.n("TexImage", {"Vector": g.n("CombineXYZ", {0: u, 1: v})}, extension="CLIP"); t.image = img; return g.mix(g.math("MULTIPLY", t.outputs[0], g.math("SUBTRACT", 1, g.math("MULTIPLY", g.ramp(g.noise(.04, 6, seed=31), .55, .68), .85))), c, ink)
    return f
def chevron(g, c, p):
    q = g.math("SUBTRACT", p[2], g.math("ABSOLUTE", p[1])); a = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("DIVIDE", q, .46)), .5)); return g.mix(g.ramp(a, .245, .255), c, (.44, .33, .13, 1))
def M(name, coat=None, seed=0., wear=.36, foot=2.35, rough=.5, edge=.006, dirt=.5, colour=None, soot=1., oil=1., tone=0., panel=.0045, metal_tone=1.):
    """The paint of this engine: coat (None: the livery) over an older red one over primer over scanned iron. Chalked where the
    sun and the rain reach, let go at edges, seams and where marks() says it is worn; rust and oil run down from their sources;
    soot lies fanned out from the stack, the road's dust is thrown up from below; the sheets are a little dented (panel, metres)."""
    g = K.G(name); geo = g.n("NewGeometry"); g.pos = geo.outputs["Position"]; nrm = geo.outputs["Normal"]; p = g.n("SeparateXYZ", {0: g.pos}).outputs; N3 = g.n("SeparateXYZ", {0: nrm}).outputs; u = K.scan("rusty_metal_02"); mul = lambda *a: a[0] if len(a) == 1 else g.math("MULTIPLY", a[0], mul(*a[1:])); add_ = lambda *a: a[0] if len(a) == 1 else g.math("ADD", a[0], add_(*a[1:])); not_ = lambda a: g.math("SUBTRACT", 1., a)
    bev = g.n("Bevel", {"Radius": edge}, samples=4); near = g.ramp(not_(g.n("VectorMath", {0: nrm, 1: bev.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]), .008, .16); shut = not_(g.n("AmbientOcclusion", {"Distance": .22}, samples=5).outputs["AO"])
    big, mid, fine = g.noise(1.3, 5, seed=seed), g.noise(.19, 7, seed=seed + 1), g.noise(.016, 4, seed=seed + 2); run = g.noise(.24, 6, (6, 6, .28), seed=seed + 3); thin = g.noise(.05, 4, (7, 7, .16), seed=seed + 7)
    ru, oi, ch, pa = marks(g, p, N3[0]); up = g.ramp(N3[2], .3, .8)
    pc = livery(g, p, tone) if coat is None else g.mix(0., (*coat, 1), (*coat, 1))
    if tone: pc = g.mix(1., pc, tuple(1 + tone * k for k in (1.0, .8, .45)) + (1,), "MULTIPLY")
    if colour: pc = colour(g, pc, p)
    # a patch rolled on by hand, a shade off and without the years of sun
    pc = g.mix(mul(pa, .86), pc, g.mix(1., pc, (.62, .66, .70, 1), "MULTIPLY") if coat is None else (.08, .1, .105, 1))
    # chalk: the sun has eaten the top of it, more on high and up-facing sheet; rain has drawn clean and dirty runs through it
    g_ = g.n("RGBToBW", {0: pc}).outputs[0]; grey = g.n("CombineColor", {0: add_(mul(g_, 1.18), .030), 1: add_(mul(g_, 1.20), .031), 2: add_(mul(g_, 1.17), .032)}).outputs[0]
    chalk = mul(add_(.10, mul(g.ramp(big, .32, .72), .42), mul(g.ramp(p[2], 2.2, 4.4), .16), mul(up, .2)), not_(mul(pa, .7))); pc = g.mix(chalk, pc, grey)
    tone_ = add_(.34, mul(mid, .42), mul(run, .50), mul(thin, .38)); pc = g.mix(1., pc, g.n("CombineColor", {i: tone_ for i in range(3)}).outputs[0], "MULTIPLY")
    # where it has let go: first to the older coat, then to primer, then to iron
    v = add_(mul(big, .42), mul(mid, .50), mul(run, .22), mul(near, .33), mul(fine, .13), mul(ch, .62), mul(ru, .16), mul(shut, .10)); lim = .945 - .33 * wear
    old, prim, bare = g.ramp(v, lim - .030, lim - .018), g.ramp(v, lim - .004, lim + .008), g.ramp(v, lim + .022, lim + .040); lost = g.ramp(v, lim - .22, lim + .02)
    pc = g.mix(mul(lost, .55), pc, (.33, .20, .12, 1), "MULTIPLY")
    iron = g.mix(.55, g.tri(u["c"], .7), g.mix(g.ramp(add_(mul(mid, .6), mul(fine, .4)), .35, .65), (.052, .024, .013, 1), (.175, .072, .026, 1))); iron = g.mix(mul(ch, g.ramp(fine, .45, .6), .6), iron, (.23, .215, .20, 1)) # (a fresh chip shows metal)
    c = g.mix(old, pc, (*(OLD if coat is None else tuple(.75 * k for k in coat)), 1)); c = g.mix(prim, c, (*PRIMER, 1)); c = g.mix(bare, c, iron)
    # rust that has run, thin and orange at its edge, dark at its root
    ra = g.math("MINIMUM", mul(ru, add_(.55, mul(fine, .9))), 1.); c = g.mix(mul(g.ramp(ra, .02, .45), .86), c, (.150, .058, .020, 1)); c = g.mix(mul(g.ramp(ra, .45, .95), .7), c, (.062, .026, .013, 1))
    weep = mul(g.ramp(thin, .53, .72), g.ramp(big, .40, .60), .9 * max(wear, 0) + .12, not_(up)); c = g.mix(weep, c, (.135, .056, .022, 1))
    # soot: fanned out over the roof behind the stack and down from its edge in runs
    if soot:
        d = g.math("SUBTRACT", p[0], 8.7); fan = mul(g.ramp(d, -1.4, .6), g.ramp(d, 9.5, .5)); high = g.ramp(add_(p[2], mul(g.math("SUBTRACT", run, .5), 2.6)), 3.35, 4.45); k = mul(add_(mul(high, add_(.20, mul(fan, .62))), mul(up, g.ramp(p[2], 3.8, 4.2), add_(.25, mul(fan, .5)))), soot); c = g.mix(g.math("MINIMUM", k, .88), c, (.020, .018, .017, 1))
    # oil, black and wet, dust stuck in it
    if oil: c = g.mix(mul(g.ramp(oi, .05, .6), .84 * oil), c, g.mix(g.ramp(mid, .42, .62), (.016, .012, .009, 1), (.040, .030, .020, 1)))
    # what the wheels throw up, thickest behind them, and what the corners keep
    d = mul(g.ramp(add_(shut, mul(mid, .35)), .3, .85), dirt)
    if foot is not None: d = g.math("MAXIMUM", d, mul(g.ramp(add_(p[2], mul(g.math("SUBTRACT", run, .5), -1.7), mul(g.math("SUBTRACT", mid, .5), -.7)), foot, foot - 1.15), min(1., dirt + .28), add_(.72, mul(fine, .5))))
    c = g.mix(g.math("MINIMUM", d, .94), c, g.mix(g.ramp(big, .4, .65), (.058, .046, .034, 1), (.094, .068, .043, 1)))
    c = g.mix(1., c, g.n("CombineColor", {i: not_(mul(shut, .58)) for i in range(3)}).outputs[0], "MULTIPLY")
    r = add_(rough, mul(mid, .16), mul(chalk, .28), mul(run, .10), mul(bare, .30), mul(d, .34), mul(ra, .22), mul(oi, -.42 * oil)); r = g.math("MINIMUM", g.math("MAXIMUM", r, .2), .97)
    # the film's edge, blisters round what is lost, the pitted iron; the sheet pressed out between its posts, seams welded
    h = add_(mul(not_(old), .0005), mul(not_(prim), .0005), mul(not_(bare), .0008), mul(lost, mid, .0016), mul(fine, bare, .0022), mul(d, fine, .0006), mul(oi, .0003)); low = add_(mul(g.noise(.62, 2, (1, 1, .8), seed=seed + 5), panel * 3.2), mul(g.noise(.21, 2, seed=seed + 6), panel * .5))
    n1 = g.n("Bump", {"Strength": 1., "Distance": 1., "Height": low, "Normal": bev.outputs[0]}); n2 = g.n("Bump", {"Strength": .6, "Distance": 1., "Height": h, "Normal": n1.outputs[0]})
    b_ = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": 0., "Normal": n2.outputs[0]}); g.n("OutputMaterial", {"Surface": b_}); return g.m
def black():
    g = K.G("black"); g.n("OutputMaterial", {"Surface": g.n("BsdfPrincipled", {"Base Color": (.0035, .0035, .004, 1), "Roughness": .95})}); return g.m
body = M("body", seed=1); body2 = M("body2", seed=4, wear=.46, tone=-.13); body3 = M("body3", seed=6, wear=.30, tone=.09); odd = M("odd", (.17, .155, .13), seed=16, wear=.5) # (a door from another engine, in primer grey)
yellow = M("yellow", (.42, .29, .085), seed=2, wear=.62, foot=1.75, rough=.6, panel=0); pilot = M("pilot", (.060, .068, .070), seed=3, wear=.60, foot=1.3, colour=chevron, soot=0, panel=.007)
frame = M("frame", (.070, .072, .070), seed=5, wear=.5, foot=1.6, rough=.66, soot=0, panel=.001); tank = M("tank", (.074, .077, .076), seed=8, wear=.42, foot=1.15, rough=.58, soot=0); roof = M("roof", (.090, .096, .094), seed=7, wear=.5, rough=.72, foot=None)
grille = M("grille", (.055, .06, .058), seed=9, wear=.35, dirt=.75, rough=.7, panel=0); rail = M("rail", (.40, .355, .26), seed=10, wear=.62, edge=.003, soot=.5, panel=0, foot=2.0); steel = M("steel", (.19, .17, .145), seed=11, wear=.5, edge=.003, rough=.45, soot=.4, panel=0); rubber = M("rubber", (.035, .035, .035), seed=12, wear=-.8, rough=.78, soot=0, oil=0, panel=0)
mirror_ = M("mirror", (.62, .60, .55), seed=15, wear=-.6, dirt=.25, foot=None, rough=.22, soot=0, oil=0, panel=0); gauge = M("gauge", (.66, .63, .54), seed=17, wear=-.6, foot=None, rough=.4, soot=0, oil=0, panel=0, dirt=.2); red_ = M("red", (.36, .030, .022), seed=18, wear=.1, foot=None, rough=.35, soot=0, oil=0, panel=0); paper = M("paper", (.55, .53, .46), seed=19, wear=-.6, foot=None, rough=.9, soot=0, oil=0, panel=0); dark_ = black(); burnt = M("burnt", (.030, .024, .020), seed=20, wear=.55, foot=None, rough=.85, oil=0, panel=.002); inside = M("inside", (.24, .27, .215), seed=13, wear=.15, dirt=.35, foot=None, soot=0, oil=0, panel=.001); seat = M("seat", (.085, .055, .040), seed=14, wear=-.2, foot=None, rough=.55, soot=0, oil=0, panel=.004)

# ---- shapes ----
def b(x0, x1, y0, y1, z0, z1, m=body, bev=.008, seg=1, to=S): o = box("b", x0, x1, y0, y1, z0, z1, m, bev, seg); to.append(o); return o
def rod(pts, r, m=rail, s=8, to=S): o = tube("rod", pts, r, m, 12 if s > 5 else s); to.append(o); return o
def add(o, to=S): to.append(o); return o
def bolt(x, y, z, r, h, m, axis="y", to=S): return add(lathe("bolt", [(0, 0), (r, 0), (r, h * .8), (r * .75, h), (0, h)], m, 6, axis, (x, y, z)), to)
def wall(loops, half, x, m, bev=.006, to=S):
    """A plate across the engine: loops in (y, z)."""
    o = plate("wall", loops, half, 0, m, bev); o.matrix_world = Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(PI / 2, 4, "Z") @ o.matrix_world; C.view_layer.update(); to.append(o); return o
R4 = lambda a, b_, c, d, r=.05, n=2: rounded([(a, c), (b_, c), (b_, d), (a, d)], r, n)
def loft(P, x0, x1, m, bev=0):
    """The section P = [(y, z)] from x0 to x1."""
    n = len(P); o = K.mesh("loft", [(x, *p) for x in (x0, x1) for p in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], m); K.fix(o)
    if bev: K.mod(o, "BEVEL", width=bev, segments=1, limit_method="ANGLE")
    return o
def latch(x, y, z):
    RUST.append((x, z - .05, .035, random.uniform(.12, .5), random.uniform(.35, .9))); CHIP.append((x - .02, z, .07, .10, 1.)); b(x - .014, x + .014, y, y + .022, z - .055, z + .055, steel, 0); b(x - .035, x + .009, y + .018, y + .03, z - .016, z + .012, steel, 0)
def door(x0, x1, z0, z1, y, m=None, hinge=0, vents=0, latches=2):
    """A hood door: a pressed leaf standing proud, a gap round it, hinges down one side and latches down the other."""
    m = m or random.choice((body, body, body2, body3, body3, body2, body, odd)); w = x1 - x0; OIL_ = 8 < x0 < 15.2 and z0 < 2
    if OIL_ and random.random() < .7: OIL.append((random.uniform(x0 + .1, x1 - .1), z0 + random.uniform(0, .25), random.uniform(.05, .28), random.uniform(.3, .7), random.uniform(.6, 1)))
    if random.random() < .5: RUST.append((random.uniform(x0 + .1, x1 - .1), z0 + .02, .16, .22, .8))
    CHIP.append((x0 + w / 2, z0, w * .8, .04, .8)); o = b(x0 + .007, x1 - .007, y, y + .026 + random.uniform(-.003, .004), z0, z1, m, .009); o.location = (0, 0, 0)
    xh, xl = (x0 + .02, x1 - .06) if hinge == 0 else (x1 - .02, x0 + .06)
    for k in range(3): z = z0 + (z1 - z0) * (.12 + .38 * k); RUST.append((xh, z - .04, .03, random.uniform(.15, .7) * random.random(), random.uniform(.3, 1))); add(lathe("hinge", [(.011, -.05), (.011, .05)], m, 6, "z", (xh - .02 if hinge == 0 else xh + .02, y + .026, z)))
    if w > .6 and z1 - z0 > 1.2: # (its two pressed ribs)
        for z in (z0 + (z1 - z0) * .14, z0 + (z1 - z0) * .86): b(x0 + .09, x1 - .09, y + .024, y + .033, z - .012, z + .012, m, 0)
    for k in range(4): fine(bolt(x0 + .04 if hinge else x1 - .04, y + .026, z0 + (z1 - z0) * (.06 + .29 * k), .008, .005, m))
    for k in range(latches): latch(xl, y + .024, z0 + (z1 - z0) * ((.28, .72)[k] if latches == 2 else .5))
    for k in range(vents): z = z0 + .1 + k * .05; add(out(K.mesh("vent", [(x0 + .1, y + .028, z), (x1 - .1, y + .028, z), (x1 - .1, y + .05, z - .012), (x0 + .1, y + .05, z - .012), (x0 + .1, y + .028, z - .03), (x1 - .1, y + .028, z - .03)], [(0, 3, 2, 1), (3, 4, 5, 2)], m), (0, 1, .2)))
def slats(x0, x1, z0, z1, y, step=.088, m=grille, lean=.026, posts=1.1, fr=body):
    """A grille: a dark hollow, slats of bent sheet leaning over it, a frame with posts."""
    add(out(K.mesh("hollow", [(x0, y + .004, z0), (x1, y + .004, z0), (x1, y + .004, z1), (x0, y + .004, z1)], [(0, 1, 2, 3)], dark_), (0, 1, 0))); n = int((z1 - z0) / step)
    for k in range(n): z = z0 + (k + .25) * (z1 - z0) / n; o_ = K.mesh("slat", [(x, y + q, z + r) for x in (x0, x1) for q, r in ((.008, lean), (.052, 0), (.056, -.014), (.050, -.002), (.008, lean - .004))], [(0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9)], m); K.fix(o_); add(o_)
    add(plate("fr", [R4(x0 - .05, x1 + .05, z0 - .05, z1 + .05, .03, 1), R4(x0, x1, z0, z1, .02, 1)], .035, y + .03, fr, .008)); k = max(1, round((x1 - x0) / posts))
    for i in range(1, k): x = x0 + (x1 - x0) * i / k; b(x - .022, x + .022, y + .01, y + .062, z0, z1, fr, .006)

import time; T00 = time.time()
def out(o, d):
    """An open sheet that is to be seen from the side d."""
    d = Vector(d) if not callable(d) else d
    for p in o.data.polygons:
        if p.normal.dot(d(p.center) if callable(d) else d) < 0: p.flip()
    o.data.update(); return o
def fine(*L):
    """Only a computer is shown these (small bolts, chains, seams): a phone's copy goes without."""
    for o in L:
        m = o.data if o.type == "MESH" else None
        if m and "fine" not in m.attributes: m.attributes.new("fine", "INT", "FACE").data.foreach_set("value", [1] * len(m.polygons))
    return L[0] if L else None
def seam(pts, r=.0045, to=S): return fine(add(tube("seam", pts, r, body, 4), to)) # (a weld)
def chain(a, z_, to=S, r=.007, link=.045):
    """Links hung through the points a, every other one turned."""
    L = [Vector(p) for p in a]; d = [0]
    for p, q in zip(L, L[1:]): d.append(d[-1] + (q - p).length)
    n = int(d[-1] / link); at = lambda t: next(L[i] + (L[i + 1] - L[i]) * ((t - d[i]) / max(1e-6, d[i + 1] - d[i])) for i in range(len(L) - 1) if t <= d[i + 1] + 1e-6)
    for i in range(n):
        p, q = at(i * link), at((i + 1) * link); c, x = (p + q) / 2, (q - p).normalized(); u = x.cross(Vector((0, 0, 1)) if abs(x.z) < .9 else Vector((1, 0, 0))).normalized(); u = x.cross(u) if i % 2 else u
        add(tube("link", [c + x * (link * .62 * math.cos(t)) + u * (link * .34 * math.sin(t)) for t in [k * PI / 3 for k in range(7)]], r * .55, steel, 4), to)
def grating(x0, x1, y0, y1, z, m=frame, bar=.028, th=.022):
    """A tread of standing bars with two across, so one sees the ground through it."""
    n = max(3, int((y1 - y0) / bar))
    for k in range(n + 1): y = y0 + (y1 - y0) * k / n; b(x0, x1, y - .003, y + .003, z, z + th + (.004 if k in (0, n) else 0), m, 0)
    for x in (x0, (x0 + x1) / 2, x1): b(x - .004, x + .004, y0, y1, z + .002, z + th - .004, m, 0)

# ---- frame, deck, platforms ----
R = 22.45
P = [(1.30, 1.18), (1.46, 1.18), (1.46, 1.205), (1.355, 1.22), (1.355, 1.53), (1.52, 1.545), (1.52, 1.61), (1.30, 1.61)] # (the side sill: web, foot, the deck's edge)
add(sweep("sill", [(-y, z) for y, z in P[:5]] + [(-1.36, 1.6), (-1.30, 1.6)], (.95, 0, 0), (R - .95, 0, 0), frame)); add(sweep("edge", [(-y, z) for y, z in ((1.33, 1.548), (1.522, 1.548), (1.522, 1.612), (1.33, 1.612))], (.55, 0, 0), (R - .55, 0, 0), yellow))
x = 1.7
while x < R - 1.6: b(x - .012, x + .012, 1.35, 1.455, 1.2, 1.54, frame, 0); x += 1.18 + random.uniform(-.02, .02) # stiffeners
b(-.5, R, 0, 1.335, 1.585, DK, roof, 0); b(-.3, R - .2, 0, .42, .98, 1.58, frame, .02); b(1.0, R - 1.0, .3, 1.31, 1.50, 1.58, frame, 0)
for k in range(3): add(sweep("pipe", [(.021 * math.cos(a * PI / 3), .021 * math.sin(a * PI / 3)) for a in range(6)], (1.2, 1.40 + .0 * k, 1.27 + k * .075), (R - 1.2, 1.40, 1.27 + k * .075), frame))
for e, d in ((-.5, 1), (R, -1)): # each end: platform edge, step well with four treads, stringers
    X = lambda q: e + d * q; lo = lambda a, c: (min(X(a), X(c)), max(X(a), X(c)))
    for k, z in enumerate((.42, .72, 1.02, 1.32)): grating(*lo(.12, .74), 1.12 + .02 * k, 1.455 - .02 * k, z, bar=.05); b(*lo(.12, .74), 1.455 - .02 * k, 1.475 - .02 * k, z - .012, z + .034, yellow, .004); CHIP.append((X(.43), z + .01, .5, .03, 1.2)); b(*lo(.12, .74), 1.10, 1.115, z, z + .3, frame, 0)
    b(*lo(.74, .765), 1.0, 1.49, .36, 1.6, frame, .006); b(*lo(.0, .14), 1.336, 1.5, 1.52, DK + .002, roof, .004); b(*lo(.74, 1.1), 1.336, 1.5, 1.5, DK + .002, roof, .004)
    for q in (.10, .80): rod([(X(q), 1.50, .62), (X(q), 1.545, .66), (X(q), 1.545, 2.45), (X(q), 1.50, 2.62), (X(q), 1.44, 2.66)], .017, rail)
    # rails across the platform: two posts and a chain's sag between
    for y in (.48, 1.38): rod([(X(.03), y, 1.5), (X(.03), y, 2.62)], .02, rail)
    rod([(X(.03), .48, 2.62), (X(.03), .95, 2.63), (X(.03), 1.38, 2.62)], .02, rail); rod([(X(.03), .48, 2.12), (X(.03), 1.38, 2.12)], .016, rail); chain([(X(.03), .47, 2.55), (X(.03), .3, 2.46), (X(.03), .12, 2.42), (X(.03), 0, 2.415)], 0); chain([(X(.03), .47, 2.12), (X(.03), .3, 2.04), (X(.03), .12, 2.0), (X(.03), 0, 1.995)], 0)
    # draft pocket either side of the coupler, uncoupling, hoses for the brakes and the engines behind
    for k in range(4): y = .52 + .075 * k; z = 1.16; rod([(X(-.04), y, z), (X(-.10), y, z - .05), (X(-.12), y + .01, z - .3), (X(-.10), y + .015, z - .52 - .03 * (k % 3))], .017, rubber, 6); b(*lo(-.075, -.03), y - .025, y + .025, z - .03, z + .03, steel, .004); zz = z - .53 - .03 * (k % 3); add(lathe('ferr', [(.0, zz + .05), (.024, zz + .05), (.024, zz + .005), (0, zz)], steel, 8, 'z', (X(-.10), y + .015, 0))); add(lathe('glad', [(0, y - .012), (.030, y - .008), (.034, y + .006), (.030, y + .03), (0, y + .034)], steel, 10, 'y', (X(-.115), 0, zz - .025))); fine(b(*lo(-.15, -.085), y - .004, y + .012, zz - .07, zz - .03, steel, .003))
    b(*lo(-.10, .0), .22, .42, 1.42, 1.58, frame, .012); add(lathe("mu", [(0, -.05), (.05, -.05), (.05, .02), (0, .03)], steel, 10, "x", (X(-.10), .32, 1.5)))
# the pilot: plate with the coupler's gate, ribs, a bent plow under it
pl = [(1.5, .42), (1.5, 1.6), (.0, 1.6), (0, 1.22), (.34, 1.22), (.36, .58), (0, .58), (0, .36), (1.35, .36)]
full = lambda q: [p for p in q if p[0] > 0] + [(-y, z) for y, z in q[::-1] if y > 0]
wall([rounded([(1.5, .40), (1.5, 1.6), (-1.5, 1.6), (-1.5, .40)], .06, 2), R4(-.33, .33, .56, 1.2, .05, 2)], .018, -.525, pilot, .006); wall([R4(-.40, .40, .49, 1.27, .06, 2), R4(-.32, .32, .57, 1.19, .05, 2)], .028, -.545, frame, .008)
wall([rounded([(1.5, .55), (1.5, 1.6), (-1.5, 1.6), (-1.5, .55)], .06, 2), R4(-.33, .33, .56, 1.2, .05, 2)], .018, R + .02, frame, .006)
PLOW = [(-.552, .60), (-.575, .46), (-.63, .34), (-.715, .22), (-.83, .115)]
plow = lambda k, f: (PLOW[k][0] - .10 * (1 - f) * (k / 4) ** 1.2, 1.46 * f if k < 3 else (1.46 - .05 * (k - 2)) * f, PLOW[k][1] + .02 * f * (k == 4)) # (its middle runs ahead, its ends lie back)
F_ = [i / 6 for i in range(7)]; add(K.mesh("plow", [plow(k, f) for k in range(5) for f in F_] + [(plow(k, f)[0] + .018, plow(k, f)[1], plow(k, f)[2] + .010) for k in range(5) for f in F_], [(k * 7 + i, k * 7 + i + 1, k * 7 + i + 8, k * 7 + i + 7) for k in range(4) for i in range(6)] + [(35 + k * 7 + i, 35 + k * 7 + i + 7, 35 + k * 7 + i + 8, 35 + k * 7 + i + 1) for k in range(4) for i in range(6)] + [(28 + i, 29 + i, 64 + i, 63 + i) for i in range(6)] + [(6 + k * 7, 41 + k * 7, 48 + k * 7, 13 + k * 7) for k in range(4)] + [(i, 35 + i, 36 + i, i + 1) for i in range(6)], pilot)); K.fix(S[-1]); S[-1].data.shade_smooth()
for i in range(6): a_, c_ = plow(4, F_[i]), plow(4, F_[i + 1]); d_ = lambda p, u, w: (p[0] - .012 + u, p[1], p[2] + w); add(K.mesh("edge", [d_(a_, 0, -.03), d_(c_, 0, -.03), d_(c_, .070, .085), d_(a_, .070, .085), d_(a_, .02, -.035), d_(c_, .02, -.035)], [(0, 1, 2, 3), (0, 4, 5, 1)], steel)); out(S[-1], (-1, 0, .1))
for i in range(7): p_ = plow(4, .07 + i / 7.2); fine(add(lathe("bolt", [(0, -.012), (.016, -.01), (.02, 0)], steel, 6, "x", (p_[0] + .012, p_[1], p_[2] + .035))))
for y in (.45, .95, 1.36): add(K.mesh("rib", [(q[0] + dx, y + dy, q[1]) for dy in (-.008, .008) for q, dx in ((PLOW[0], .02), (PLOW[2], .02), (PLOW[4], -.02))] + [(-.50, y + dy, .2) for dy in (-.008, .008)], [(0, 1, 2, 6), (3, 7, 5, 4)], frame)); out(S[-1], lambda c, y=y: Vector((0, c.y - y, 0)))
b(-.56, -.545, 1.18, 1.34, 1.02, 1.10, steel, .003)
for y in (.75, 1.2): bolt(-.55, y, .50, .02, -.02, steel, "x"); bolt(-.55, y, 1.45, .018, -.018, steel, "x")
for k in range(5): z = 1.44 + k * .036; b(-.62 + .012 * abs(k - 2), -.53, 0, .92, z, z + .018, frame, .004) # the anticlimber's ribs

rod([(-.545, .95, 1.36), (-.60, .95, 1.36), (-.60, 1.38, 1.36), (-.545, 1.38, 1.36)], .012, rail, 8); rod([(R + .04, .95, 1.36), (R + .10, .95, 1.36), (R + .10, 1.38, 1.36), (R + .04, 1.38, 1.36)], .012, rail, 6)
for y, z in ((.42, .62), (.42, 1.2), (.42, .9), (.2, 1.24), (.3, .53), (1.4, .7), (1.4, 1.1), (1.4, 1.5)): bolt(-.545, y, z, .016, -.012, steel, 'x')
FRONT += [("r", s_ * y, z, .05, random.uniform(.2, .6), 1.) for s_ in (-1, 1) for y, z in ((1.4, 1.1), (1.4, 1.5), (.95, 1.34), (1.38, 1.34), (.42, .9), (.6, 1.1), (1.0, .56))]

# ---- the nose ----
def nose():
    o = [(1.95, 1.43), (.34, 1.43), (.0, .84), (.0, -.84), (.34, -1.43), (1.95, -1.43)]; top = lambda x: 3.38 + .05 * x
    v = [(x, y, DK) for x, y in o] + [(x + (.07 if x < 1 else 0), y * .985, top(x)) for x, y in o]; n = 6; q = K.mesh("nose", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], body); K.fix(q); K.mod(q, "BEVEL", width=.06, segments=3, limit_method="ANGLE", angle_limit=.5); return q
add(nose(), U)
q = len(U); b(-.012, .06, -.80, -.24, DK + .06, 3.12, body2, .014, 2, U); U[-1].rotation_euler = (0, 0, 0) # its door, with hinges, latch, a small lamp's grab
wall([R4(-.87, -.17, DK + .015, 3.18, .05, 3), R4(-.812, -.228, DK + .05, 3.13, .04, 3)], .014, -.004, body3, .004, U); wall([R4(-.812, -.228, DK + .05, 3.13, .04, 3), R4(-.80, -.24, DK + .062, 3.118, .035, 3)], .008, -.012, rubber, .002, U)
wall([R4(-.77, -.27, DK + .10, DK + .34, .02, 2)], .006, -.016, steel, .002, U)
for y in (-.75, -.52, -.29):
    for z in (DK + .13, DK + .31): fine(bolt(-.020, y, z, .010, -.006, steel, "x", U))
for y, z in [(q, z) for q in (-.845, -.195) for z in (1.75, 2.1, 2.45, 2.8, 3.1)]: fine(bolt(-.016, y, z, .011, -.007, body, "x", U))
seam([(.005, .02, 1.66), (.005, .02, 3.36)], to=U); seam([(.36, 1.432, 1.7), (.42, 1.42, 3.33)]); seam([(1.15, 1.435, 1.7), (1.18, 1.42, 3.36)]); seam([(.03, .84, 1.66), (.07, .83, 3.3)])
for z in (1.85, 2.4, 2.95): add(lathe("hinge", [(.014, -.06), (.014, .06)], body, 8, "z", (-.004, -.82, z)), U)
b(-.045, -.01, -.33, -.29, 2.28, 2.5, steel, .004, 1, U); rod([(.0, -.18, 1.95), (-.05, -.18, 1.95), (-.05, -.18, 2.75), (.0, -.18, 2.75)], .012, rail, 6, U)
b(-.03, .08, .22, .74, 2.35, 2.75, body3, .01, 1, U) # sand box lid, its clamp; grab irons
b(-.05, -.02, .46, .5, 2.33, 2.4, steel, .003, 1, U)
for k in range(4): z = 1.86 + k * .32; add(tube("rod", [(.1, 1.12, z), (.04, 1.13, z), (.21, 1.40, z), (.27, 1.38, z)], .012, rail, 8), S)
wall([R4(-.33, .33, 2.90, 3.24, .07, 3), *[[(s * .15 + .105 * math.cos(-a * PI / 8), 3.07 + .105 * math.sin(-a * PI / 8)) for a in range(16)] for s in (-1, 1)]], .10, -.02, body3, .012, U) # the lamps' case
for s in (-1, 1): add(lathe("dish", [(0, -.016), (.106, -.016), (.112, -.03), (.112, -.128), (.105, -.128), (.100, -.114), (.094, -.090), (.078, -.055), (.050, -.030), (.0, -.022)], mirror_, 24, "x", (0, s * .15, 3.07)), U); add(lathe("bulb", [(0, -.075), (.010, -.070), (.013, -.055), (.009, -.030), (0, -.030)], mirror_, 8, "x", (0, s * .15, 3.07)), U)
for s in (-1, 1):
    for k in range(6): fine(bolt(-.121, s * .15 + .122 * math.cos(k * PI / 3 + .4), 3.07 + .122 * math.sin(k * PI / 3 + .4), .008, -.006, steel, "x", U))
for s in (0,): pass
b(-.46, -.30, 1.02, 1.24, DK, 1.66, frame, .004); b(-.47, -.29, 1.02, 1.26, 1.66, 1.90, body3, .025, 2); add(lathe("ditch", [(.098, -.018), (.098, -.05), (.112, -.055), (.114, -.04), (.112, .02), (.098, .02), (.098, -.018)], steel, 20, "x", (-.475, 1.14, 1.78))); add(lathe("dish", [(0, .040), (.097, .040), (.097, -.02), (.085, .01), (.05, .03), (0, .035)], mirror_, 16, "x", (-.475, 1.14, 1.78)))
rod([(-.30, 1.14, 1.80), (-.2, 1.14, 1.80), (-.12, 1.10, 1.72), (-.10, 1.05, 1.62)], .011, rubber, 6); b(-.42, -.34, .98, 1.02, 1.66, 1.86, steel, .004) # ditch lights on the deck

# ---- the cab: plates with real windows ----
CX0, CX1 = 1.92, 4.95; side = [R4(2.42, 3.32, 3.28, 4.1, .06), R4(3.46, 4.36, 3.28, 4.1, .06)]
add(plate("cabside", [rounded([(CX0, DK), (CX1, DK), (CX1, CAB), (CX0 + .02, CAB)], .02, 1), *side], .03, W - .03, body, .008)); add(plate("skin", [R4(2.0, 2.3, 1.75, 3.15, .03, 1)], .008, W + .004, body2, .004))
for L in side: add(plate("gasket", [inset(L, -.028), inset(L, .012)], .042, W - .03, rubber, .006))
b(3.37, 3.41, W - .02, W + .02, 3.22, 4.16, steel, .004); b(2.40, 4.40, W - .005, W + .06, 3.19, 3.225, steel, .008) # window track, arm rest
for x0, x1 in ((2.38, 3.36), (3.42, 4.40)): add(K.mesh("shade", [(x0, W, 4.2), (x1, W, 4.2), (x1, W + .3, 4.13), (x0, W + .3, 4.13), (x1, W + .3, 4.10), (x0, W + .3, 4.10), (x1, W, 4.17), (x0, W, 4.17)], [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7), (0, 3, 5, 7), (1, 6, 4, 2)], body3))
wsh = R4(.10, 1.32, 3.56, 4.26, .07); wm = [(-y, z) for y, z in wsh[::-1]]
wall([rounded([(W, DK), (W, CAB), (-W, CAB), (-W, DK)], .02, 1), wsh, wm], .03, CX0, body, .008)
wall([inset(wsh, -.032), inset(wsh, .012)], .045, CX0, rubber, .006); wall([R4(-W, W, DK, CAB, .02, 1), R4(1.08, 1.44, 1.7, 3.7, .04), R4(-1.44, -1.08, 1.7, 3.7, .04)], .03, CX1, body, .006); b(CX1 - .01, CX1 + .025, 1.09, 1.43, 1.71, 3.69, body2, .01); b(CX1 + .02, CX1 + .05, 1.12, 1.16, 2.55, 2.75, steel, .004)
rod([(CX0 - .05, .72, 4.32), (CX0 - .075, .72, 4.30), (CX0 - .075, .50, 3.68)], .008, rubber, 4); b(CX0 - .085, CX0 - .06, .46, .5, 3.62, 4.12, rubber, .004); b(CX0 - .07, CX0 - .02, .68, .76, 4.28, 4.36, steel, .008) # wiper
rf = rounded([(1.54, CAB - .02), (1.54, CAB + .035), (1.0, 4.60), (.0, 4.655)], .05, 2); add(loft([(0, CAB - .02)] + rf[:], CX0 - .10, CX1 + .06, roof, bev=.012)) # roof with a drip edge
rod([(CX0 - .05, 1.02, 3.52), (CX0 - .075, 1.02, 3.54), (CX0 - .075, .86, 4.05)], .007, rubber, 4); b(CX0 - .083, CX0 - .062, .84, .87, 3.72, 4.18, rubber, .004)
for x in [CX0 + .12 + k * .148 for k in range(20)]:
    for z in (DK + .05, 3.10): fine(bolt(x, W + .001, z, .010, .006, body, "y"))
for z in [DK + .16 + k * .19 for k in range(14)]: fine(bolt(CX1 - .035, W + .001, z, .010, .006, body, "y"))
seam([(CX0 + .02, W + .002, 3.15), (CX1 - .02, W + .002, 3.15)]); RUST.extend([(CX0 + .12 + k * .148, 3.09, .012, random.uniform(.05, .4), random.uniform(.2, .9)) for k in range(20)] + [(x_, 3.22, .05, random.uniform(.3, .9), .9) for x_ in (2.44, 3.36, 3.44, 4.36)])
rod([(CX0, W, 4.235), (CX1 - .4, W + .012, 4.235)], .008, body3, 4)
for x, h_ in ((2.75, .42), (4.3, .30)): add(lathe('aerial', [(0, 4.55), (.035, 4.55), (.030, 4.62), (.006, 4.64), (.004, 4.60 + h_), (0, 4.60 + h_)], rubber, 8, 'z', (x, -.62, 0)), U)
for k in range(6): fine(b(2.99, 3.0, .42, 1.08, 4.58 + k * .030, 4.592 + k * .030, grille, 0)); fine(b(3.06, 3.94, 1.145, 1.16, 4.58 + k * .030, 4.592 + k * .030, grille, 0))
b(CX0 - .13, CX0 - .02, .62, 1.24, 4.36, 4.60, body3, .015); rod([(CX0 + .1, 1.50, 4.35), (CX0 + .1, 1.72, 4.3), (CX0 + .1, 1.76, 3.95)], .009, steel, 5); b(CX0 + .08, CX0 + .11, 1.66, 1.86, 3.62, 4.0, rubber, .01) # number board's case, mirror
b(3.0, 4.0, .35, 1.15, 4.55, 4.78, roof, .03, 2); add(lathe("dome", [(.12, 0), (.12, .05), (.08, .1), (0, .12)], roof, 12, "z", (2.5, 0, 4.63)), U)
for y, l, z in ((-.24, .30, 4.80), (-.12, .42, 4.86), (0, .36, 4.80), (.12, .5, 4.86), (.24, .33, 4.80)): add(lathe("horn", [(.0, .05), (.022, .05), (.024, -l * .5), (.045, -l * .85), (.075, -l), (.068, -l), (.02, -l * .6), (0, -l * .6)], steel, 10, "x", (4.6, y, z)), U)
b(4.55, 4.66, -.3, .3, 4.74, 4.79, steel, .01, 1, U); b(4.57, 4.63, -.04, .04, 4.62, 4.75, steel, .005, 1, U)
# in it, made once: floor, lined walls, the engineer's place on the house's side (y > 0), another seat across; nobody in them
X0, X1 = CX0 + .05, CX1 - .06; YI = W - .07
b(X0, X1, -YI, YI, 2.48, 2.52, inside, 0, 1, U); b(X1 - .04, X1, -YI, YI, 2.5, CAB, inside, 0, 1, U); b(X0, X1, -YI, YI, CAB - .05, CAB - .03, inside, 0, 1, U)
for s_ in (-1, 1): b(X0, X1, *sorted((s_ * YI, s_ * (YI - .015))), 2.5, 3.24, inside, 0, 1, U)
b(X0 - .01, X0 + .34, -1.40, 1.40, 2.5, 3.34, inside, .03, 2, U); b(X0 + .30, X0 + .36, -.95, -.25, 2.62, 3.12, inside, .01, 1, U) # (under the windscreen; a heater's grille)
for k in range(7): fine(b(X0 + .355, X0 + .37, -.92, -.28, 2.66 + k * .062, 2.685 + k * .062, steel, .002, 1, U))
# the control stand beside the seat: a sloping face of gauges, three handles on a drum, the brake's two, a radio, switches
cs = K.mesh("stand", [(x, y, z) for y in (.18, .58) for x, z in ((2.36, 2.5), (2.92, 2.5), (2.92, 3.02), (2.80, 3.16), (2.62, 3.66), (2.36, 3.66))], [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)] + [tuple(range(6)), tuple(range(6, 12))], inside); K.fix(cs); K.mod(cs, "BEVEL", width=.012, segments=1, limit_method="ANGLE"); U.append(cs)
face = lambda y, t, o=0.: (2.80 - .18 * t + .94 * o, y, 3.16 + .50 * t + .34 * o) # (a point on its slope, o before it)
for y, t, r_ in ((.27, .74, .040), (.38, .74, .040), (.49, .74, .040), (.32, .47, .034), (.43, .47, .034)):
    for nm, rr, h_, m_ in (("rim", r_ + .008, .012, steel), ("dial", r_, .014, gauge)):
        d_ = lathe(nm, [(0, 0), (rr, 0), (rr, h_), (0, h_)], m_, 14, "x"); d_.matrix_world = Matrix.Translation(face(y, t)) @ Matrix.Rotation(-.345, 4, "Y"); C.view_layer.update(); U.append(d_)
for k in range(8): p_ = face(.235 + .042 * k, .22); fine(b(p_[0], p_[0] + .03, p_[1] - .006, p_[1] + .006, p_[2], p_[2] + .022, steel, .002, 1, U))
for y, a_, l_ in ((.25, .5, .22), (.34, .1, .26), (.43, -.3, .22)): q_ = (2.90, y, 3.05); e_ = (2.90 + l_ * math.cos(a_), y, 3.05 + l_ * math.sin(a_) + .05); rod([q_, e_], .009, steel, 8, U); add(lathe("knob", [(0, -.03), (.022, -.02), (.026, 0), (.020, .02), (0, .028)], rubber, 10, "z", e_), U)
for z in (3.24, 3.40): rod([(2.72, .60, z), (2.86, .66, z), (2.98, .70, z + .015)], .010, steel, 8, U)
b(2.40, 2.66, .20, .52, 3.67, 3.80, rubber, .012, 1, U); rod([(2.60, .30, 3.72), (2.72, .30, 3.60), (2.78, .29, 3.42), (2.74, .28, 3.30)], .006, rubber, 5, U) # (radio, its cord)
def chair(x, y, turn):
    L_ = [box("s", -.24, .24, -.25, .25, .42, .53, seat, .045, 3), box("s", .20, .33, -.24, .24, .50, 1.10, seat, .05, 3), box("s", .22, .32, -.14, .14, 1.13, 1.32, seat, .04, 3), box("s", -.14, .22, -.30, -.25, .70, .75, seat, .02, 2), box("s", -.14, .22, .25, .30, .70, .75, seat, .02, 2), lathe("s", [(0, 0), (.22, 0), (.22, .02), (.045, .05), (.04, .42), (0, .42)], steel, 14, "z"), box("s", .24, .28, -.04, .04, .95, 1.2, steel, .004), box("s", .12, .22, -.29, -.26, .45, .72, steel, .004), box("s", .12, .22, .26, .29, .45, .72, steel, .004)]
    for o_ in L_: o_.matrix_world = Matrix.Translation((x, y, 2.5)) @ Matrix.Rotation(turn, 4, "Z") @ o_.matrix_world; U.append(o_)
    C.view_layer.update()
chair(3.42, .92, .12); chair(3.30, -.95, -.35)
# back wall: a cabinet's doors with vents, an extinguisher, a coat hook with a cap left on it, papers on a clip
for y0_, y1_ in ((-1.0, -.42), (-.38, .20)): b(X1 - .075, X1 - .035, y0_, y1_, 2.62, 4.10, inside, .008, 1, U); b(X1 - .09, X1 - .07, y1_ - .07, y1_ - .04, 3.3, 3.42, steel, .004, 1, U)
add(lathe("ext", [(0, 2.62), (.07, 2.62), (.075, 2.66), (.075, 2.98), (.05, 3.04), (.02, 3.06), (.02, 3.12), (0, 3.12)], red_, 14, "z", (X1 - .13, .50, 0)), U); b(X1 - .055, X1 - .037, .82, 1.06, 3.45, 3.78, paper, .001, 1, U)
b(3.2, 3.7, -.1, .1, CAB - .075, CAB - .045, inside, .01, 1, U); add(lathe("lamp", [(0, 0), (.07, 0), (.075, .02), (.06, .04), (0, .045)], mirror_, 14, "z", (2.95, .55, CAB - .095)), U)
for y in (-.72, .72): b(X0 + .02, X0 + .05, y - .42, y + .42, 4.10, 4.30, seat, .008, 1, U) # (the visors, folded down a little)

# ---- the long hood ----
HT = 4.22; H0, H1 = 4.98, 21.62; sec = lambda w, t, r=.13: [(0, DK), (w, DK)] + rounded([(w + .001, DK + 1), (w, t), (0, t + .035)], r, 3)[1:-1] + [(0, t + .035)]
add(loft(sec(HW, HT), H0, H1, body, bev=.0)); b(H0, H1, HW, HW + .02, DK, DK + .10, body3, .006)
b(5.02, 6.55, HW, HW + .24, DK, DK + .62, body2, .015); b(5.0, 6.57, HW - .01, HW + .27, DK + .62, DK + .66, body3, .012) # battery box, its lids
for x in (5.25, 5.75, 6.25): b(x, x + .08, HW + .24, HW + .27, DK + .5, DK + .64, steel, .004)
door(5.06, 5.80, 2.38, 3.40, HW, vents=0); door(5.80, 6.54, 2.38, 3.40, HW, hinge=1); slats(5.14, 6.46, 3.52, 4.0, HW, .080)
slats(6.78, 8.04, 2.95, 4.0, HW, .088); door(6.72, 7.42, DK + .13, 2.82, HW); door(7.42, 8.10, DK + .13, 2.82, HW, hinge=1)
x = 8.16; k = 0
while x < 15.3: # the engine's doors, pairs of unlike width, some with vents, some replaced by a flat patch
    w = (.70, .70, .62, .84, .84, .70, .66, .74, .74, .62)[k % 10]; door(x, x + w, DK + .13, 3.36 if 9.3 < x < 13.3 else 3.74, HW, hinge=k % 2, vents=(0, 0, 5, 0, 7, 0, 0, 5)[k % 8], latches=2); x += w + (.0 if k % 2 == 0 else .035); k += 1
for x in (8.5, 9.0, 13.8, 14.6): b(x, x + .34, HW - .01, HW + .012, 3.86, 4.0, body2, .006)
# the dynamic brake's blister: wider, a grille in its side, a hatch over it
add(loft([(0, 3.42), (HW - .02, 3.42), (1.17, 3.56)] + rounded([(1.17, 3.6), (1.17, 4.38), (0, 4.45)], .12, 3)[1:-1] + [(0, 4.45)], 9.35, 13.25, body2, bev=.015)); slats(9.62, 11.2, 3.68, 4.16, 1.17, .080); slats(11.42, 13.0, 3.68, 4.16, 1.17, .080)
for x in (9.5, 11.31, 13.1): b(x - .03, x + .03, .2, 1.19, 4.36, 4.47, body, .01)
# the radiators: wings that reach out, screens leaning under them, doors below, three fans on top
x0, x1 = 15.62, 21.35; add(loft([(0, 3.28), (HW - .02, 3.28), (1.43, 3.62), (1.46, 3.68), (1.46, 4.18), (1.38, 4.27), (0, 4.36)], x0, x1, body, bev=.014)); slats(x0 + .16, x1 - .16, 3.72, 4.12, 1.46, .080, posts=.92)
for i in range(7): xx = x0 + .1 + i * (x1 - x0 - .2) / 6; add(K.mesh("rib", [(xx - .012, HW - .02, 3.26), (xx - .012, 1.44, 3.615), (xx - .012, 1.40, 3.58), (xx - .012, HW, 2.98), (xx + .012, HW - .02, 3.26), (xx + .012, 1.44, 3.615), (xx + .012, 1.40, 3.58), (xx + .012, HW, 2.98)], [(0, 1, 2, 3), (4, 7, 6, 5), (3, 2, 6, 7), (2, 1, 5, 6)], body3)); K.fix(S[-1])
x = x0 + .06; k = 0
while x < x1 - .5: w = (.92, .92, .66, .80, .80, .98)[k % 6]; w = min(w, x1 - x); door(x, x + w, DK + .13, 3.0, HW, hinge=k % 2, vents=(0, 6, 0, 0, 9)[k % 5]); x += w + .01; k += 1
for x in (16.7, 18.45, 20.2):
    add(lathe("fan", [(.74, 4.28), (.74, 4.50), (.71, 4.53), (.655, 4.53), (.64, 4.50), (.64, 4.28), (.74, 4.28)], roof, 28, "z", (x, 0, 0)), U); add(K.mesh("pit", [(x + .645 * math.cos(a * PI / 10), .645 * math.sin(a * PI / 10), 4.372) for a in range(20)], [tuple(range(20))], grille), U)
    add(lathe("hub", [(0, 4.47), (.10, 4.465), (.13, 4.43), (.13, 4.35)], steel, 12, "z", (x, 0, 0)), U)
    for k in range(7):
        t = k * 2 * PI / 7 + x; c_, s_ = math.cos(t), math.sin(t); P_ = lambda r, w, z: (x + r * c_ - w * s_, r * s_ + w * c_, z); add(out(K.mesh("blade", [P_(.12, -.05, 4.44), P_(.12, .05, 4.40), P_(.62, .13, 4.392), P_(.62, -.13, 4.46)], [(0, 1, 2, 3)], steel), (0, 0, 1)), U)
    for rr in (.18, .34, .50): fine(add(tube("wire", [(x + rr * math.cos(a * PI / 10), rr * math.sin(a * PI / 10), 4.515) for a in range(21)], .005, steel, 4), U))
    for a in range(6): t = a * PI / 6 + .2; add(tube("rod", [(x - .66 * math.cos(t), -.66 * math.sin(t), 4.52), (x + .66 * math.cos(t), .66 * math.sin(t), 4.52)], .007, steel, 4), U)
    RUST.append((x, 4.25, .5, .5, .7))
# roof hatches between, hinged and clamped; the stack: a flanged throat, burnt, a rain flap open
for x0_, x1_ in ((5.3, 6.5), (6.7, 7.1), (9.45, 11.2), (11.4, 13.1), (13.5, 15.3)):
    z_ = 4.455 if 9 < x0_ < 13.2 else 4.245; b(x0_, x1_, -.52, .52, z_ - .02, z_ + .025, roof, .008, 1, U)
    for x in (x0_ + .12, x1_ - .12):
        for y in (-.53, .53): fine(b(x - .04, x + .04, y - .03, y + .03, z_, z_ + .045, steel, .005, 1, U))
    fine(rod([(x0_ + .3, -.1, z_ + .02), (x0_ + .3, -.1, z_ + .07), (x0_ + .3, .1, z_ + .07), (x0_ + .3, .1, z_ + .02)], .008, steel, 4, U))
b(8.28, 9.12, -.30, .30, 4.2, 4.30, burnt, .01, 1, U); wall_ = [R4(8.36, 9.04, -.23, .23, .05, 3), R4(8.40, 9.00, -.19, .19, .04, 3)]; add(plate("stack", wall_, .14, 4.42, burnt, .008, "z"), U); b(8.40, 9.00, -.19, .19, 4.30, 4.36, rubber, 0, 1, U)
for x in (8.32, 8.7, 9.08):
    for y in (-.27, .27): fine(bolt(x, y, 4.30, .016, .014, steel, "z", U)); add(lathe("bell", [(.0, .20), (.05, .20), (.07, .14), (.09, .05), (.13, 0), (.12, 0), (.0, .1)], steel, 14, "z", (7.4, .55, 4.3)), U); rod([(7.4, .36, 4.24), (7.4, .36, 4.52), (7.4, .55, 4.55), (7.4, .74, 4.52), (7.4, .74, 4.24)], .016, steel, 5, U)
for x in (6.2, 8.0, 14.2, 15.2): b(x - .05, x + .05, .60, .72, 4.24, 4.30, steel, .01) # lifting eyes
x = 5.0
rod([(5.0, HW + .05, DK + .06), (15.4, HW + .05, DK + .06)], .016, frame, 6) # conduit along the foot, boxes on it
for x in (7.6, 10.2, 12.9, 15.45): b(x, x + .16, HW + .02, HW + .11, DK + .02, DK + .20, body3, .008); fine(bolt(x + .08, HW + .11, DK + .16, .010, .006, steel)); RUST.append((x + .08, DK + .1, .1, .2, .7))
for x in (8.3, 9.2, 14.0, 15.1): fine(b(x, x + .30, HW + .001, HW + .03, 3.93, 3.955, body2, .004)) # rain ledges
for k in range(13): x = H0 + .3 + k * 1.28; fine(rod([(x, HW + .001, 3.80), (x, HW + .001, 4.10)], .004, body, 4)) # (welds between the roof's sheets)
# its back end: door, grab irons, lamps' case, sand box
b(H1 - .01, H1 + .03, .18, .80, DK + .1, 3.3, body2, .014); b(H1 + .0, H1 + .10, 0, .34, 3.5, 3.8, body3, .02, 2); b(H1, H1 + .3, .55, .95, DK, 2.3, body3, .02)
for k in range(5): z = 1.95 + k * .38; rod([(H1 - .02, .86, z), (H1 + .06, .86, z), (H1 + .06, .95, z), (H1 - .02, .95, z)], .011, rail, 4)

# ---- handrails ----
Y = 1.47; zs = DK + 1.05; xs = [5.35 + i * 1.375 for i in range(12)]
rod([(5.05, 1.40, zs + .02), (5.2, Y, zs)] + [(x + .7, Y, zs - .006) for x in xs[:-1]] + [(21.0, Y, zs), (R - .77, Y, zs - .02), (R - .5, Y + .03, zs - .04)], .02, rail, 8); rod([(5.2, Y, DK + .55), (R - .8, Y, DK + .55)], .013, rail, 8)
for x in xs + [21.1]: rod([(x, Y, 1.52), (x, Y, zs - .01)], .019, rail, 8); b(x - .035, x + .035, 1.45, 1.53, 1.48, 1.545, steel, .006); add(lathe("ball", [(0, -.03), (.03, -.02), (.034, 0), (.03, .02), (0, .03)], rail, 8, "z", (x, Y, zs - .004)))
rod([(.35, 1.47, zs - .06), (1.2, 1.47, zs), (1.86, 1.47, zs)], .02, rail, 8); rod([(1.25, 1.47, 1.55), (1.25, 1.47, zs)], .019, rail, 8)
for x in (CX0 + .08, CX1 - .08): rod([(x, W, 1.9), (x, W + .06, 1.92), (x, W + .06, 3.3), (x, W, 3.32)], .014, rail, 8)

# ---- under it: the tank, reservoirs, boxes ----
T0, T1 = 7.05, 14.75; prof = [(0, .24)] + rounded([(0, .24), (1.02, .24), (1.45, .52), (1.45, .93), (1.10, 1.0), (0, 1.0)], .13, 3)[1:-2] + [(0, 1.0)]
add(loft(prof, T0, T1, tank, bev=.02)); ring = [(y + (.012 if y > .1 else 0), z + (-.012 if z < .3 else .012 if z > .95 else 0)) for y, z in prof]
for x in (T0 + .02, 9.3, 9.42, 12.4, T1 - .06): add(loft(ring, x, x + .035, tank))
for x in (8.0, 13.6): add(lathe("filler", [(.0, 1.60), (.055, 1.60), (.06, 1.585), (.06, 1.56), (.045, 1.555), (.045, 1.44), (0, 1.44)], steel, 12, "y", (x, 0, .84))); b(x - .09, x + .09, 1.44, 1.455, .72, .96, frame, .004); add(lathe("gauge", [(0, 1.472), (.05, 1.472), (.058, 1.465), (.058, 1.44)], steel, 14, "y", (x + .42, 0, .72))); rod([(x + .22, 1.40, .97), (x + .22, 1.44, 1.05), (x + .22, 1.44, 1.16)], .02, frame, 6)
add(lathe("air", [(0, 7.7), (.10, 7.73), (.155, 7.80), (.17, 7.9), (.17, 10.6), (.155, 10.7), (.10, 10.77), (0, 10.8)], tank, 18, "x", (0, 1.24, 1.18))); add(lathe("air", [(0, 11.0), (.10, 11.03), (.155, 11.1), (.17, 11.2), (.17, 13.9), (.155, 14.0), (.10, 14.07), (0, 14.1)], tank, 18, "x", (0, 1.24, 1.18)))
for x in (8.2, 10.3, 11.5, 13.6): add(lathe("strap", [(.176, x), (.176, x + .05)], steel, 18, "x", (0, 1.24, 1.18)))
rod([(10.75, 1.24, 1.18), (10.9, 1.28, 1.18), (11.05, 1.24, 1.18)], .02, frame); b(14.9, 15.12, 1.0, 1.36, .72, 1.18, frame, .02); b(6.62, 6.95, 1.05, 1.38, .70, 1.15, frame, .02); rod([(14.4, 1.36, 1.1), (14.7, 1.36, 1.0), (15.0, 1.34, .74), (15.0, 1.3, .5)], .016, frame)
# a sight glass in its iron guard, a drain, a vent with its flame trap, brackets that hang it from the frame
for x in (9.0, 12.1): b(x - .035, x + .035, 1.446, 1.462, .50, .92, steel, .004); add(lathe('glass', [(0, .52), (.012, .52), (.012, .90), (0, .90)], gauge, 8, 'z', (x, 1.472, 0))); [fine(rod([(x + q, 1.462, .50), (x + q, 1.488, .52), (x + q, 1.488, .90), (x + q, 1.462, .92)], .005, steel, 4)) for q in (-.022, .022)]
for x in (7.5, 10.9, 14.3): b(x - .05, x + .05, 1.0, 1.36, .98, 1.22, frame, .008); [fine(bolt(x + q, 1.36, 1.05 + w, .013, .01, steel)) for q in (-.025, .025) for w in (0, .1)]
add(lathe('drain', [(0, .17), (.03, .17), (.035, .20), (.035, .25), (0, .25)], steel, 8, 'z', (10.9, .7, 0)))
for x, w in ((8.0, .16), (13.6, .22)): OIL.extend([(x, .82, w, .55, 1.), (x + .05, .95, .05, .7, 1.), (x - .1, .60, .4, .3, .6)]); CHIP.append((x, .80, .25, .2, 1.2))
RUST.extend([(random.uniform(7.2, 14.6), random.uniform(.6, .98), random.uniform(.03, .2), random.uniform(.15, .5), random.uniform(.4, 1)) for k in range(34)]); CHIP.extend([(random.uniform(7.2, 14.6), .32, .8, .12, 1.1) for k in range(6)])
# from the body to each truck: sand hoses out of the boxes, the brakes' hose, a cable to the axle, two safety chains; the boxes' lids
for m_ in (3.75, 17.95):
    for e in (-1, 1):
        x = m_ + e * 2.62; rod([(x, 1.30, 1.52), (x, 1.24, 1.36), (x - e * .04, 1.16, 1.20), (x - e * .04, 1.10, 1.06), (x - e * .03, 1.06, .99)], .017, rubber, 6)
        x = m_ + e * 1.42; chain([(x, 1.28, 1.50), (x + .03, 1.24, 1.30), (x + .02, 1.19, 1.16), (x, 1.13, 1.12), (x - .02, 1.09, 1.10), (x - .02, 1.06, 1.01)], 0, r=.013, link=.058); b(x - .035, x + .035, 1.24, 1.32, 1.48, 1.545, steel, .006)
    rod([(m_ + .85, 1.26, 1.50), (m_ + .84, 1.24, 1.32), (m_ + .74, 1.22, 1.17), (m_ + .60, 1.18, 1.09), (m_ + .45, 1.13, 1.08)], .021, rubber, 8); add(lathe('ferr', [(0, -.03), (.028, -.03), (.028, .02), (0, .02)], steel, 8, 'z', (m_ + .85, 1.26, 1.50)))
    fine(rod([(m_ - .75, 1.24, 1.50), (m_ - .9, 1.24, 1.2), (m_ - 1.3, 1.26, 1.02), (m_ - 1.75, 1.24, .92), (m_ - 2.0, 1.2, .66)], .008, rubber, 5))
    for k in range(9): RUST.append((m_ + random.uniform(-2.4, 2.4), 1.5, random.uniform(.1, .5), .3, .8)) # (brake dust under the sill)
for x in (1.45, 20.9): b(x - .16, x + .16, 1.10, 1.40, 1.0, 1.50, body3 if x < 5 else body2, .02, 2); add(lathe('lid', [(0, 1.425), (.075, 1.425), (.08, 1.415), (.08, 1.40), (0, 1.40)], steel, 14, 'y', (x, 0, 1.36))); b(x - .10, x + .10, 1.42, 1.435, 1.35, 1.37, steel, .003)
for x in (T0 + .5, 10.4, 13.9): b(x, x + .3, 1.448, 1.46, .55, .75, frame, .003)

# ---- the numbers (each its own way round) ----
num = picture("num", 1024, 512, lambda d: letters(d, (512, 262), "4417", 500)); bd = picture("board", 1024, 384, lambda d: letters(d, (512, 200), "4417", 390)); 
def sheet_(e, z0, z1, m, n):
    """A mere film of paint: no edge to it."""
    o = K.mesh("film", [(*e[0], z0), (*e[1], z0), (*e[1], z1), (*e[0], z1)], [(0, 1, 2, 3)], m)
    if o.data.polygons[0].normal.dot(Vector(n)) < 0: o.data.flip_normals()
    U.append(o)
for s in (-1, 1):
    a, c = (2.62, 4.02) if s < 0 else (4.02, 2.62); m = M(f"num{s}", None, seed=1, colour=stencil(num, 0, a, c, 1.82, 2.52, (.05, .075, .083, 1))); sheet_(((2.60, s * (W + .002)), (4.04, s * (W + .002))), 1.83, 2.51, m, (0, s, 0))
    y0, y1 = (1.22, .64) if s > 0 else (-.64, -1.22); m = M(f"board{s}", (.60, .57, .47), seed=3, wear=-.3, foot=None, soot=0, oil=0, panel=0, colour=stencil(bd, 1, y0, y1, 4.38, 4.58, (.012, .012, .012, 1))); sheet_(((CX0 - .132, y0), (CX0 - .132, y1)), 4.38, 4.58, m, (-1, 0, 0))

# ---- put together ----
def cut(o):
    """The side of y > 0 only, open at the middle."""
    m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.bisect_plane(m, geom=m.verts[:] + m.edges[:] + m.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True); bmesh.ops.delete(m, geom=[f for f in m.faces if all(abs(v.co.y) < 1e-4 for v in f.verts)], context="FACES"); m.to_mesh(o.data); m.free(); return o
def mirror(o):
    n = K.copy(o); n.data = o.data.copy(); n.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); n.data.flip_normals(); return n
for k in range(150): x = random.uniform(CX0 - 1.4, 21.2); RUST.append((x, random.choice((1.75, 2.72, 3.3, 3.75, 4.12)) if x > 5 else random.choice((3.2, 4.38, 4.38, 2.7)), random.uniform(.02, .12), random.uniform(.2, 1.1), random.uniform(.3, .9)))
for k in range(40): RUST.append((random.uniform(1.2, 21), 1.53, random.uniform(.03, .2), .3, .8))
for k in range(26): x = random.uniform(CX0, 21); CHIP.append((x, random.uniform(1.7, 3.9), random.uniform(.1, .5), random.uniform(.04, .25), random.uniform(.6, 1)))
for k in range(9): OIL.append((random.uniform(8, 15.3), random.choice((1.62, 1.75, 2.9, 3.4)), random.uniform(.05, .3), random.uniform(.5, 1.3), random.uniform(.6, 1)))
PATCH += [(10.06, 11.9, 1.86, 2.46, .9), (17.0, 17.9, 1.9, 2.3, .8), (2.5, 4.2, 1.74, 2.6, .55), (13.4, 13.9, 2.9, 3.4, .8)]
FRONT += [("r", y, z, .06, random.uniform(.3, .9), .9) for y, z in ((-.82, 2.9), (-.82, 2.35), (-.82, 1.8), (.48, 2.35), (.22, 2.92), (-.2, 2.92), (.3, 2.95), (1.1, 2.75), (1.1, 2.4), (-1.1, 2.75), (-1.1, 2.1), (-.3, 2.3), (0, 2.95), (.7, 1.44), (-.8, 1.44), (1.2, .5), (-1.2, .5))]
FRONT += [("c", y, z, a, h, k) for y, z, a, h, k in ((0, .2, 2.2, .25, 1.4), (-.8, .28, 1.2, .3, 1.2), (.9, .26, 1.0, .3, 1.2), (0, .55, .9, .2, 1), (.36, .9, .12, .7, 1), (-.36, .9, .12, .7, 1), (0, 1.5, 2.6, .12, 1), (-.31, 2.3, .16, .4, 1), (1.1, 2.2, .3, 1.2, .7), (-1.1, 2.2, .3, 1.2, .7), (-.5, 1.72, .7, .1, 1))]
print('shapes', round(time.time() - T00), 's', len(S), len(U), flush=True); draw_marks(); print('marks', round(time.time() - T00), flush=True)
from mathutils import noise as NZ
PK = K.G("packed").m
def pack_(P, n, m, thick, thr, seed_):
    """Snow driven on and frozen: P(u, v) -> place and which way out; lumps where the noise will have them, thin at their edge."""
    V, H_ = [], []
    for i in range(n + 1):
        for j in range(m + 1):
            u, v = i / n, j / m; p, out = P(u, v); p = Vector(p); q = p * 5.5 + Vector((seed_, 0, 0)); h = NZ.noise(q) * .6 + NZ.noise(q * 2.7) * .3 + NZ.noise(q * 7) * .16 - thr(u, v); H_.append(h); V.append(p + Vector(out).normalized() * (thick * min(1, max(h, -.05) * 2.2) + .012 * NZ.noise(p * 31) * (h > .1)))
    F = [(a, a + 1, a + m + 2, a + m + 1) for i in range(n) for j in range(m) for a in [i * (m + 1) + j] if max(H_[a], H_[a + 1], H_[a + m + 2], H_[a + m + 1]) > -.10]
    o = K.mesh("pk", V, F, PK); K.fix(o); uv = o.data.uv_layers.new(name="uv").data # (u: how thick it lies; its edge is broken off by that on the page)
    for l in o.data.loops: uv[l.index].uv = (min(1, max(0, .25 + H_[l.vertex_index] * .5)), .5)
    return o
SN = []
def on_plow(u, v):
    f = abs(u * 2 - 1); k = v * 3.9; i_ = min(3, int(k)); t = k - i_; a_, c_ = plow(i_, f), plow(i_ + 1, f); return ((a_[0] + (c_[0] - a_[0]) * t, (1 if u > .5 else -1) * (a_[1] + (c_[1] - a_[1]) * t), a_[2] + (c_[2] - a_[2]) * t), (-.7, 0, .75))
SN.append(pack_(on_plow, 64, 14, .085, lambda u, v: .04 + .34 * abs(v - .55) + .10 * math.cos(u * 6.28), 3))
for e, d in ((-.5, 1), (R, -1)):
    for s_ in (-1, 1):
        for k, z in enumerate((.42, .72, 1.02, 1.32)): SN.append(pack_(lambda u, v, z=z, k=k: ((e + d * (.13 + .60 * u), s_ * (1.13 + .31 * v), z + .022), (0, 0, 1)), 14, 8, .06, lambda u, v: -.12 + .75 * v * v - .25 * abs(u * 2 - 1) ** 3, 7 + k + e + s_)) # (deep at the back and in the corners, trodden off in the middle and at the edge)
        SN.append(pack_(lambda u, v: ((e + d * (.05 + .42 * u), s_ * (.16 + 1.15 * v), DK + .002), (0, 0, 1)), 12, 26, .07, lambda u, v: .22 - .5 * u, 21 + e + s_))
SN = K.join("packed", SN, 80); print("packed", K.tris(SN), flush=True); SN.name = SN.data.name = "packed"; K.save("locosnow", [SN], .7)
if os.environ.get("SNOW"): sys.exit()
half = cut(K.join("half", S, 50)); one = K.join("one", U, 50); print("side", K.tris(half), "single", K.tris(one), flush=True)
gm = K.G("glass").m; lm = K.G("lamps").m; g = [] # glass: panes set in the gaskets
for s in (-1, 1):
    for L in side: g.append(K.mesh("pane", [(x, s * (W - .03), z) for x, z in L], [tuple(range(len(L)))], gm))
    L = [(s * y, z) for y, z in wsh]; g.append(K.mesh("pane", [(CX0, y, z) for y, z in L], [tuple(range(len(L)))], gm))
lens = lambda x, y, z, r: lathe("lens", [(0, x - r * .16), (r * .5, x - r * .12), (r, x)], lm, 16, "x", (0, y, z))
L = [lens(-.098, s * .15, 3.07, .10) for s in (-1, 1)] + [lens(-.49, s * 1.14, 1.78, .092) for s in (-1, 1)]
glass = K.join("glass", g); lamps = K.join("lamps", L)
for o in (glass, lamps): b_ = bmesh.new(); b_.from_mesh(o.data); [b_.faces.remove(f) for f in b_.faces[:] if o is lamps and len(f.verts) > 6]; b_.to_mesh(o.data); b_.free()
if SIZE == 0:
    from PIL import Image
    mirror(half); lm.node_tree.nodes.clear()
    if os.environ.get('PLAIN'): q_ = K.G('plain'); q_.n('OutputMaterial', {'Surface': q_.n('BsdfPrincipled', {'Base Color': (.5, .5, .5, 1), 'Roughness': .7})}); C.view_layer.material_override = q_.m; glass.hide_render = True
    V = [((-4.2, -5.6, 2.3), (1.6, 0, 2.3), 34), ((5.5, -7.5, 1.9), (9, 0, 2.2), 26), ((9.5, -4.6, 1.9), (11.2, 0, 2.6), 26), ((-1.2, -3.4, 1.7), (1.2, -.8, 1.9), 28), ((-3.2, 1.6, 2.2), (0, 0, 1.75), 34), ((3.2, 5.6, 3.9), (3.4, 0, 3.3), 34), ((14, -4, 7.5), (17.5, 0, 4.3), 30), ((8.5, 3.6, 6.2), (9.6, 0, 4.0), 28), ((5.0, 6, 1.0), (4.0, 1, .9), 26)]; I = []
    for i, (e, a, l) in enumerate(V[int(q)] for q in os.environ.get("LOOK", "0,1,2,3").split(",")): f = f"{K.OUT}/ll{i}.png"; K.look(f, e, a, l, (760, 500), sun=(-.5, -.6, .7), samples=4); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (1600, 1040)); [w.paste(q, (i % 2 * 800, i // 2 * 520)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/loco-look.jpg", quality=86); sys.exit()
mate = mirror(half); n = len(half.data.polygons)
for i, o in enumerate((half, one)): o.data.attributes.new("part", "INT", "FACE").data.foreach_set("value", [i] * len(o.data.polygons))
bpy.ops.object.select_all(action="DESELECT"); half.select_set(True); one.select_set(True); C.view_layer.objects.active = half; bpy.ops.object.join()
# what no eye outside can get at goes: rays from many points of each face, out past everything
from mathutils.bvhtree import BVHTree
WRONG = {}
def unseen(o, others):
    t0 = time.time(); V, F = [], []
    for q in [o] + others: k = len(V); V += [v.co.copy() for v in q.data.vertices]; F += [[k + i for i in p.vertices] for p in q.data.polygons]
    T = BVHTree.FromPolygons(V, F); R_ = random.Random(1); dirs = []
    while len(dirs) < 60:
        d = Vector([R_.gauss(0, 1) for _ in range(3)]).normalized()
        if d.z > -.6: dirs.append(d)
    see = np.zeros(len(o.data.polygons), np.float32)
    for p in o.data.polygons:
        vs = [o.data.vertices[i].co for i in p.vertices]; c = p.center; P = [c] + [c.lerp(v, k) for v in vs[:12] for k in (.5, .93)]
        for _ in range(min(260, int(p.area * 700))): w = [R_.random() ** 3 for _ in vs]; t = sum(w); P.append(sum((v * a for v, a in zip(vs, w)), Vector()) / t)
        hit = 0; D_ = [d for d in dirs if d.dot(p.normal) > .06]
        for x in P:
            for d in R_.sample(D_, min(len(D_), 20)):
                if T.ray_cast(x + p.normal * .0015, d)[0] is None: hit += 1; break
        see[p.index] = hit / len(P)
        if not hit and p.area > 4e-4 and any(T.ray_cast(x - p.normal * .0015, d)[0] is None for x in P[:12] for d in dirs[:24] if d.dot(p.normal) < -.1): k = o.data.materials[p.material_index].name; WRONG[k] = WRONG.get(k, 0) + p.area; (p.flip(), see.__setitem__(p.index, .5))
    print("seen:", round(float((see > 0).mean()), 2), "of the faces", round(time.time() - t0), "s; looked inwards:", {k: round(v, 3) for k, v in WRONG.items()}, flush=True); o.data.update(); return see
import numpy as np
see = unseen(half, [mate]); ar = np.array([p.area for p in half.data.polygons]); print("area", ar.sum().round(), "seen", ar[see > 0].sum().round(), flush=True)
half.data.attributes.new("see", "FLOAT", "FACE").data.foreach_set("value", see); q = bmesh.new(); q.from_mesh(half.data); k = q.faces.layers.float["see"]; bmesh.ops.delete(q, geom=[f for f in q.faces if f[k] <= 0], context="FACES"); q.to_mesh(half.data); q.free(); see = np.empty(len(half.data.polygons), np.float32); half.data.attributes["see"].data.foreach_get("value", see)
from mathutils.kdtree import KDTree
KD = KDTree(len(see)); [KD.insert(p.center, p.index) for p in half.data.polygons]; KD.balance()
def share(c, n): # (as sharp as it is looked at)
    return share_(c, n) * (.35 if see[KD.find(c)[1]] < .22 else 1)
def share_(c, n):
    x, y, z = map(float, c); 
    if 1.96 < x < 4.92 and 2.45 < z < 4.4 and abs(y) < 1.44: return .5 # in the cab
    if n[2] < -.6: return .3
    if n[2] > .6: return .35 if z > 4 else .6
    if z < 1.55 and abs(y) < 1.0 and x > .1: return .3
    return 1.3 if x < 5 and z > 1.5 else 1.15 if x < .1 else .75 if x > 21.7 or z < 1.6 else 1.
_pack = bpy.ops.uv.pack_islands
K.layout(half, share, .0006, 62, SIZE)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY" if os.environ.get("ANY") else "CARDINAL", margin_method="FRACTION", margin=float(os.environ.get("MARG", .0004)), shape_method="CONCAVE", scale=True); bpy.ops.object.mode_set(mode="OBJECT")
def dens():
    m = half.data; uv = m.uv_layers[0].data; A = B = 0.; w = []
    for p in m.polygons:
        q = [uv[i].uv for i in p.loop_indices]; a = abs(sum(q[i - 1][0] * q[i][1] - q[i][0] * q[i - 1][1] for i in range(len(q)))) / 2; B += a; w.append((math.sqrt(a / max(p.area, 1e-9)) * SIZE, p.area, p.center.x))
    for n, f in (("cab", lambda x: x < 5), ("hood", lambda x: x > 5)): h = [k for k in w if f(k[2]) and k[0] > 0]; t = sum(k[1] for k in h) / 2; h.sort(reverse=True); c = 0; print(n, "texels/m of the sharper half:", next((round(k[0]) for k in h if (c := c + k[1]) > t * .4), 0))
    print("filled", round(B, 2), flush=True)
dens()
if os.environ.get('LAY'):
    uvl = half.data.uv_layers[0].data; A_ = {}
    for p in half.data.polygons:
        q = [uvl[i].uv for i in p.loop_indices]; a = abs(sum(q[i - 1][0] * q[i][1] - q[i][0] * q[i - 1][1] for i in range(len(q)))) / 2; k = (half.data.materials[p.material_index].name, "hid" if see[p.index] < .22 else "", "up" if p.normal.z > .6 else "dn" if p.normal.z < -.6 else "side" if abs(p.normal.y) > .6 else "end"); v = A_.setdefault(k, [0, 0]); v[0] += p.area; v[1] += a
    for k, v in sorted(A_.items(), key=lambda t: -t[1][1])[:26]: print(*k, "%.1f m2 %.1f%%" % (v[0], v[1] * 100))
    sys.exit()
K.sheet(half, "loco", SIZE); D.objects.remove(mate)
m2 = K.copy(half); m2.data = half.data.copy(); q = bmesh.new(); q.from_mesh(m2.data); k = q.faces.layers.int["part"]; bmesh.ops.delete(q, geom=[f for f in q.faces if f[k] == 1], context="FACES"); q.to_mesh(m2.data); q.free(); m2.data.transform(Matrix.Scale(-1, 4, (0, 1, 0))); m2.data.flip_normals()
loco = K.join("loco", [half, m2], 50); loco.data.attributes.remove(loco.data.attributes["part"]); phone = K.copy(loco); phone.data = loco.data.copy(); q = bmesh.new(); q.from_mesh(phone.data); k = q.faces.layers.int.get("fine")
if k: bmesh.ops.delete(q, geom=[f for f in q.faces if f[k] == 1], context="FACES")
q.to_mesh(phone.data); q.free(); loco.name = "whole"
for t, o in (("loco1x", phone), ("loco", loco)): # (what a phone goes without is taken out by name: thinned out by half, its rails and hinges fell apart)
    if t == "loco": phone.name = phone.data.name = "phone"
    for o_, n in ((o, "loco"), (glass, "glass"), (lamps, "lamps")): o_.name = o_.data.name = n
    K.save(t, [o, glass, lamps], 1)
import shutil, subprocess; MD = K.WORLD + "/models/"; os.remove(MD + "loco1x.glb"); os.remove(MD + "loco1x1.glb")
print(subprocess.run(["node", K.HERE + "/lighter.mjs", K.OUT + "/loco1x.glb", MD + "loco1.glb", "loco=.9,1", ".0015"], capture_output=True, text=True).stdout)
print(subprocess.run(["node", K.HERE + "/lighter.mjs", K.OUT + "/loco1x.glb", MD + "locofar.glb", ".1", ".03", "far"], capture_output=True, text=True).stdout)
K.packs(dict(loco=(SIZE, 2432, 1280)), big=(140, 160), small=(64, 110))
from PIL import Image, ImageFilter
im = Image.open(f"{K.OUT}/loco.png").split(); Z = 2304; im = [c.resize((Z, Z), Image.LANCZOS) for c in im]; im[3] = im[3].filter(ImageFilter.GaussianBlur(2.2)); Image.merge("RGBA", im).save(f"{K.OUT}/loco1.png", compress_level=1)
print(subprocess.run([os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu", "-ktx2", "-mipmap", "-comp_level", "2", "-q", os.environ.get("Q1", "108"), "-output_file", K.WORLD + "/textures/built/loco1.ktx2", "-mip_srgb", "-file", f"{K.OUT}/loco1.png"], capture_output=True, text=True).returncode, os.path.getsize(K.WORLD + "/textures/built/loco1.ktx2") >> 10, "KB")
