# The pair of small studio monitors on the desk under the left window, either
# side of the laptop, on wedges of grey foam and turned in to where he sits.
# No maker's name, no mark. models/monitors.glb: one sheet (monitors), one
# shape; their lit rings are house.js's (EMBLEM there: the same numbers).
#   python monitors.py [sheet size, 0: only look] [samples]
# Written in the PAGE's axes. One monitor's own axes: x to the front (0 is the
# baffle, -.222 the back), y up from its foot, z to its side.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh
import numpy as np
from kit import D, C, Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pieces import *
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
W, H, DEEP = .170, .285, .222; WOOF, TWEET, MARK = .0905, .2315, .1765; DESK = .7868
TILT = math.radians(4); SEAT = (-2.7, -4.35); AT = [(-3.712, -4.030), (-3.710, -4.655)]
def stand(i):
    x, z = AT[i]; return T((x, DESK + .0275, z)) @ Matrix.Rotation(-math.atan2(SEAT[1] - z, SEAT[0] - x), 4, "Y") @ Matrix.Rotation(TILT, 4, "Z") @ T((DEEP / 2, 0, 0))
M = [stand(0), stand(1)]

# ---- drawn faces: what lies on the top, what happened to the front, the print on the back ----
MM = 6; rs = np.random.RandomState(11)
def soft(h, w, n, seed): q = np.random.RandomState(seed).rand(max(2, h // n + 2), max(2, w // n + 2)); return np.asarray(Image.fromarray((q * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
def cloud(h, w, n, seed): return .5 * soft(h, w, n, seed) + .3 * soft(h, w, max(2, n // 3), seed + 1) + .2 * soft(h, w, max(2, n // 9), seed + 2)
def drawn(w, h, f, blur=0): im = Image.new("L", (w, h), 0); f(ImageDraw.Draw(im)); return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, np.float32) / 255
def keep(name, r, g, b): f = f"{K.OUT}/mon-{name}.png"; Image.fromarray((np.clip(np.dstack([r, g, b]), 0, 1) * 255 + .5).astype(np.uint8)).save(f); im = D.images.load(f); im.colorspace_settings.name = "Non-Color"; return im
def hairs(d, w, h, n, q):
    for _ in range(n):
        x, y, a, l, b = q.rand() * w, q.rand() * h, q.rand() * 7, (15 + 90 * q.rand() ** 2), q.normal(0, 1.1); P = [(x, y)]
        for k in range(14): a += b / 14; P.append((P[-1][0] + l / 14 * math.cos(a), P[-1][1] + l / 14 * math.sin(a)))
        d.line(P, fill=int(110 + 120 * q.rand()), width=1)
def top_art(i): # (picture's right: the front; up: +z)
    w, h = int(DEEP * 1000 * MM), int(W * 1000 * MM); q = np.random.RandomState(20 + i); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X /= MM; Y /= MM
    dust = .42 + .75 * cloud(h, w, 260, 31 + i) - .12 * (X / 222) ** 3; dust += .35 * np.clip(np.minimum(Y, 170 - Y) * -.14 + 1, 0, 1)
    grit = (np.random.RandomState(40 + i).rand(h // 2, w // 2) > .9965) * 255; grit = np.asarray(Image.fromarray(grit.astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255
    # fingers drawn through it: four abreast where it was pushed back into its place; one that tried how thick it lay
    P = []
    if i == 0:
        for k, (o, l) in enumerate(((0, 62), (17, 78), (34, 74), (50, 55))): P.append(([(214 - l * t, 52 + o + 9 * t * t + 2.2 * math.sin(t * 5 + k)) for t in np.linspace(0, 1, 14)], 11.5))
        P.append(([(58 + 46 * t, 26 + 7 * t + 3 * math.sin(t * 2.6)) for t in np.linspace(0, 1, 16)], 9))
    else:
        P.append(([(196 - 92 * t, 118 - 38 * t + 20 * math.sin(t * 2.6)) for t in np.linspace(0, 1, 20)], 12)); P += [([(204 + dx, y), (201 + dx, y + 1.5)], 12.5) for dx, y in ((0, 34), (-5, 52), (-2, 70))]
    def line(k):
        def f(d):
            for L, z in P:
                N = max(24, 6 * len(L))
                for j in range(N + 1): # (the finger set down, pressed, lifted off)
                    t = j / N; u = t * (len(L) - 1); m = min(len(L) - 2, int(u)); x, y = (L[m][c] + (L[m + 1][c] - L[m][c]) * (u - m) for c in (0, 1)); e = z * k / 2 * (.80 + .20 * math.sin(PI * min(1, t * 1.5)) - .38 * max(0, t - .7) / .3) * (1 + .07 * math.sin(t * 21 + z)); d.ellipse([(x - e) * MM, (y - e) * MM, (x + e) * MM, (y + e) * MM], fill=int(255 * (1 - .55 * max(0, t - .62) / .38)))
        return f
    a, b = drawn(w, h, line(1), 8), drawn(w, h, line(1.22), 7); clean = np.clip(a * 1.5 - .55 * cloud(h, w, 7, 55 + i) - .12, 0, 1) * (.35 + .95 * cloud(h, w, 34, 51 + i)); dust = dust * (1 - .93 * np.clip(clean, 0, 1)) + .30 * np.clip(b - a, 0, 1)
    hair = drawn(w, h, lambda d: hairs(d, w, h, 26, q), .6); scratch = drawn(w, h, lambda d: [d.line([(x, y), (x + 200 * q.normal(), y + 60 * q.normal())], fill=int(90 + 120 * q.rand()), width=2) for x, y in zip(q.rand(9) * w, q.rand(9) * h)], .8)
    ring = np.exp(-((np.hypot(X - 88, Y - 96) - 37) / 1.1) ** 2) * (cloud(h, w, 60, 61) > .43) if i else 0 * X
    return keep(f"top{i}", dust + .9 * grit * (1 - clean) + hair * .8, scratch, ring)
def front_art(i): # (up: up, right: what is right for one who stands before it)
    w, h = int(W * 1000 * MM), int(H * 1000 * MM); q = np.random.RandomState(70 + i); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X /= MM; Y /= MM
    film = np.clip(cloud(h, w, 200, 71 + i) * 1.5 - .55, 0, 1) * .7 + .35 * np.clip((Y - 235) / 50, 0, 1) * cloud(h, w, 60, 81 + i)
    def marks(d):
        for _ in range(22):
            e = q.rand() < .7; x = (q.rand() ** 3 * 22 if q.rand() < .5 else 170 - q.rand() ** 3 * 22) if e else q.rand() * 170; y = q.rand() * 285; a = q.normal(1.4, .5); l = 3 + 26 * q.rand() ** 2; d.line([(x * MM, y * MM), ((x + l * math.cos(a)) * MM, (y + l * math.sin(a)) * MM)], fill=int(70 + 150 * q.rand()), width=int(1 + 2.4 * q.rand()))
    grease = sum(np.exp(-(((X - x) / 6) ** 2 + ((Y - y) / 9) ** 2)) for x, y in ((12, 150), (158, 128), (161, 149), (9, 171))) * cloud(h, w, 24, 91 + i) * 1.5
    return keep(f"front{i}", film, drawn(w, h, marks, .7), np.clip(grease, 0, 1))
def back_art(): # (seen from behind: right is +z)
    w, h = int(W * 1000 * MM), int(H * 1000 * MM); f = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", int(s * MM)); q = np.random.RandomState(9)
    def ink(d):
        t = lambda x, y, s, z=2.6: d.text((x * MM, (285 - y) * MM), s, font=f(z), fill=230, anchor="mm")
        t(52, 178, "LEVEL"); t(52, 143.5, "0", 2.2); t(38, 150, "MIN", 2); t(66, 150, "MAX", 2); t(103, 178, "ROOM"); t(131, 178, "HIGH"); t(52, 131, "INPUT"); t(52, 71, "BALANCED", 2.1); t(118, 71, "POWER"); t(118, 23, "~", 4)
        for k in range(11): a = math.radians(225 - k * 27); d.line([((52 + r * math.cos(a)) * MM, (285 - 161 - r * math.sin(a)) * MM) for r in (10.6, 12.6)], fill=230, width=3)
        for x in (103, 131): [t(x + 8.5, 161 + 5 * (1 - k), s, 2) for k, s in enumerate(("0", "-2", "-4"))]
        for y in (127, 74.5): d.line([(26 * MM, (285 - y) * MM), (78 * MM, (285 - y) * MM)], fill=150, width=2)
    label = drawn(w, h, lambda d: d.rounded_rectangle([100 * MM, (285 - 132) * MM, 152 * MM, (285 - 90) * MM], 1.5 * MM, fill=255), .5)
    def words(d): # (small print nobody can read)
        for k in range(8):
            x, y = 103, 285 - 128 + k * 4.3
            while x < (147 if k % 3 else 132): l = 1.5 + 6 * q.rand(); d.rectangle([x * MM, y * MM, min(x + l, 149) * MM, (y + (2.2 if k == 0 else 1.2)) * MM], fill=255); x += l + 1.1
        d.rectangle([103 * MM, (285 - 95.6) * MM, 124 * MM, (285 - 92) * MM], outline=255, width=2); [d.line([(x * MM, (285 - 97) * MM), (x * MM, (285 - 92.5) * MM)], fill=255, width=int(1 + 3 * q.rand())) for x in np.arange(128, 149, .9)]
    return keep("back", np.maximum(drawn(w, h, ink) * np.clip(.5 + cloud(h, w, 60, 5), 0, 1), .0), label, drawn(w, h, words))
TOPS, FRONTS, BACK = [top_art(0), top_art(1)], [front_art(0), front_art(1)], back_art()

# ---- what they are made of (st: a corner's place on its own monitor, z + 10 for the second) ----
def own(g): x, y, q = g.sep(g.st); i = g.math("FLOOR", g.math("ADD", g.math("DIVIDE", q, 10), .5)); return x, y, g.math("SUBTRACT", q, g.math("MULTIPLY", i, 10)), i
def pic(g, im, u, v): q = g.n("TexImage", {"Vector": g.n("CombineXYZ", {0: u, 1: v})}, extension="EXTEND"); q.image = im; return g.sep(q.outputs[0])
def two(g, ims, i, u, v): a, b = (pic(g, im, u, v) for im in ims); return [g.math("ADD", g.math("MULTIPLY", p, g.math("SUBTRACT", 1.0, i)), g.math("MULTIPLY", q, i)) for p, q in zip(a, b)]
DUST = (.24, .215, .185, 1)
def mix(g, f, c, to): return g.mix(f, c, to if hasattr(to, "is_output") else (*to[:3], 1))
def skin(g, c, r, h):
    """Black vinyl with a leather's grain over thick board: a grey bloom, dust with fingers drawn through it, a corner knocked down to the board."""
    x, y, z, i = own(g); far = g.n("VectorMath", {0: g.pos, 1: g.n("VectorMath", {0: g.n("TexNoise", {"Vector": g.pos, "Scale": 420.0, "Detail": 2.0}).outputs["Color"], 1: (.0011,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    v = g.n("TexVoronoi", {"Vector": far, "Scale": 640.0}, feature="DISTANCE_TO_EDGE").outputs[0]; seam = g.ramp(v, .16, .0); c = mix(g, g.math("MULTIPLY", seam, .45), c, (.008, .008, .008)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", seam, .00016)); r = g.math("ADD", r, g.math("MULTIPLY", seam, .12))
    bloom = g.math("MULTIPLY", g.ramp(g.math("ADD", g.math("MULTIPLY", g.big, .5), g.math("MULTIPLY", g.mid, .55)), .48, .72), .30); c = mix(g, bloom, c, (.080, .077, .073)); r = g.math("ADD", r, g.math("MULTIPLY", bloom, .3))
    s = g.noise(.006, 2, (.12, 1, .22), seed=7); s = g.math("MULTIPLY", g.ramp(s, .70, .735), g.ramp(g.big, .42, .6)); c = mix(g, g.math("MULTIPLY", s, .4), c, (.17, .165, .155)) # (rubbed in passing)
    f = g.ramp(x, -.0045, -.0015); d, m, o = two(g, FRONTS, i, g.math("DIVIDE", g.math("SUBTRACT", W / 2, z), W), g.math("DIVIDE", y, H)); c = mix(g, g.math("MULTIPLY", g.math("MULTIPLY", d, f), .30), c, (.11, .102, .094)); c = mix(g, g.math("MULTIPLY", g.math("MULTIPLY", m, f), .7), c, (.24, .225, .20)); r = g.math("SUBTRACT", g.math("ADD", r, g.math("MULTIPLY", g.math("MULTIPLY", d, f), .15)), g.math("MULTIPLY", g.math("MULTIPLY", o, f), .24))
    def knock(p, k, big): # (a corner that met a door frame)
        d = g.n("VectorMath", {0: g.st, 1: p}, operation="DISTANCE").outputs["Value"]; d = g.math("ADD", d, g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .030), g.math("MULTIPLY", g.math("SUBTRACT", g.fine, .5), .010))); return g.math("MULTIPLY", g.ramp(d, big, big * .86), k), g.math("MULTIPLY", g.ramp(d, big * 1.35, big), k)
    for p, k, big in (((0, H, W / 2), 1, .0215), ((0, 0, 10 - W / 2), 1, .017), ((0, H, 10 - W / 2), .9, .0095), ((0, 0, -W / 2), .9, .010), ((-DEEP, H, -W / 2), 1, .012)):
        a, b = knock(p, k, big); c = mix(g, g.math("MULTIPLY", b, .6), c, (.20, .19, .17)); c = mix(g, a, c, mix(g, g.ramp(g.fine, .4, .62), (.21, .135, .075, 1), (.34, .235, .14))); r = g.math("ADD", r, g.math("MULTIPLY", a, .4)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", a, .0009))
    d, m, o = two(g, TOPS, i, g.math("ADD", g.math("DIVIDE", x, DEEP), 1), g.math("ADD", g.math("DIVIDE", z, W), .5)); up = g.ramp(y, H - .0032, H - .0008); c = mix(g, g.math("MULTIPLY", g.math("MULTIPLY", m, up), .5), c, (.16, .15, .14)); c = mix(g, g.math("MULTIPLY", g.math("MULTIPLY", o, up), .35), c, (.10, .08, .06)); d = g.math("MULTIPLY", g.math("MULTIPLY", d, up), .80, clamp=True); return mix(g, d, c, DUST), g.math("ADD", r, g.math("MULTIPLY", d, .45)), g.math("ADD", h, g.math("MULTIPLY", d, .00007))
def panel(g, c, r, h):
    """The plate at the back: black lacquer, white print, a type label gone yellow at its edge."""
    x, y, z, i = own(g); a, b, w = pic(g, BACK, g.math("ADD", g.math("DIVIDE", z, W), .5), g.math("DIVIDE", y, H));
    c = mix(g, g.math("MULTIPLY", b, .95), c, mix(g, g.ramp(g.mid, .4, .7), (.42, .40, .35, 1), (.34, .29, .20))); c = mix(g, g.math("MULTIPLY", w, .85), c, (.05, .05, .055)); return mix(g, g.math("MULTIPLY", a, .8), c, (.55, .54, .5)), r, h
def cone(g, c, r, h):
    """White, a little gone to cream; grey where the dust stays on its lower half and in the joint to the rubber."""
    x, y, z, i = own(g); dy = g.math("SUBTRACT", y, WOOF); q = g.math("POWER", g.math("ADD", g.math("POWER", dy, 2), g.math("POWER", z, 2)), .5); c = mix(g, g.math("MULTIPLY", g.ramp(g.math("ADD", g.math("MULTIPLY", g.big, .6), g.math("MULTIPLY", g.mid, .4)), .40, .66), .5), c, (.56, .50, .39))
    f = g.math("MULTIPLY", g.ramp(g.math("ADD", q, g.math("MULTIPLY", g.math("SUBTRACT", g.mid, .5), .012)), .044, .0515), .55); f = g.math("MAXIMUM", f, g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", q, .0183)), .0024, .0002), g.ramp(dy, .012, -.012)), .6)); c = mix(g, f, c, (.21, .185, .15))
    f = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(dy, -.006, -.042), g.ramp(g.math("ADD", g.mid, g.math("MULTIPLY", g.fine, .5)), .55, .95)), .55); c = mix(g, f, c, (.27, .24, .20)); r = g.math("ADD", r, g.math("MULTIPLY", f, .5))
    k = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 95.0}).outputs[0]; k = g.math("MULTIPLY", g.ramp(k, .062, .04), g.ramp(g.mid, .5, .56)); c = mix(g, g.math("MULTIPLY", k, .75), c, (.10, .07, .04)); return c, r, g.math("ADD", h, g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", q, 1900)), .000012))
def foam(g, c, r, h):
    v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 760.0}).outputs[0]; f = g.math("MULTIPLY", g.ramp(v, .55, .05), g.ramp(g.fine, .25, .6)); y = g.sep(g.pos)[2]; c = mix(g, g.math("MULTIPLY", f, .5), c, (.018, .018, .018)); return mix(g, g.math("MULTIPLY", g.ramp(y, DESK + .009, DESK), .35), c, (.17, .14, .10)), r, g.math("SUBTRACT", h, g.math("MULTIPLY", f, .0005))
skin_ = stuff("skin", None, rough=.52, rvar=.16, wear=.55, bare=(.115, .11, .10), edge=.0022, dirt=.35, hook=skin); panel_ = stuff("panel", None, rough=.45, wear=.5, bare=(.30, .29, .27), edge=.0012, dirt=.6, hook=panel); cone_ = stuff("cone", None, rough=.36, rvar=.1, wear=0, dirt=.25, edge=.0006, hook=cone)
black_ = stuff("black", None, rough=.46, wear=.45, bare=(.12, .115, .105), edge=.0011, dirt=.4, dust=.5); rubber_ = stuff("rubber", None, rough=.62, wear=.2, bare=(.09, .085, .08), edge=.001, dirt=.3, dust=.55); steel_ = stuff("steel", None, rough=.34, rvar=.3, wear=.6, bare=(.40, .38, .34), edge=.0008, dirt=.8, dust=.2); foam_ = stuff("foam", None, rough=.95, wear=.15, bare=(.14, .14, .135), edge=.004, dirt=.3, dust=.45, hook=foam); hole_ = stuff("hole", None, rough=.95, wear=0, dirt=0); cable_ = stuff("cable", None, rough=.55, wear=.15, bare=(.08, .08, .08), edge=.001, dirt=.4, dust=.5)
BLK, INKY, NICKEL = (.026, .0255, .025), (.006, .006, .006), (.36, .35, .33); things = []

def turn(prof, n=56, to=1): # (as K.lathe about x, but left open where the outline is open, its face to the front, or to the back)
    V = [(h, r * math.cos(2 * PI * k / n), r * math.sin(2 * PI * k / n)) for k in range(n) for r, h in prof]; m = len(prof); o = K.mesh("l", V, [(k * m + i, k * m + i + 1, (k + 1) % n * m + i + 1, (k + 1) % n * m + i) for k in range(n) for i in range(m - 1)])
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-7); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if sum(p.normal.x * p.calc_area() for p in b.faces) * to < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(o.data); b.free(); return o
# ---- one of them ----
def mon(i):
    st = lambda v, n: (v.x, v.y, v.z + 10 * i); w0, t0 = (0, WOOF, 0), (0, TWEET, 0)
    def add(o, m, tint=BLK, a=2): o = put(o, m, tint, a, None, st=st); o.data.transform(M[i]); things.append(o)
    def ln(prof, at, m, tint=BLK, n=56): o = turn(prof, n, 1 if at[0] > -.1 else -1); o.data.transform(T(at)); add(o, m, tint, 0)
    def bl(c, s, m, tint=BLK, b=.0008, seg=2, r=(0, 0, 0)): o = K.box("b", *(q for k in range(3) for q in (-s[k] / 2, s[k] / 2)), None, b, seg); o = K.real(o); o.data.transform(T(c) @ rot(*r)); add(o, m, tint)
    # the cabinet, soft at its front edges, holes for what sits in it
    o = K.box("cab", -DEEP, 0, 0, H, -W / 2, W / 2); b = bmesh.new(); b.from_mesh(o.data); at = lambda e, x: all(abs(v.co.x - x) < .001 for v in e.verts)
    L = b.edges.layers.float.new("bevel_weight_edge")
    for e in b.edges: e[L] = 1.0 if at(e, 0) else .30
    b.to_mesh(o.data); b.free(); K.mod(o, "BEVEL", width=.0075, segments=4, limit_method="WEIGHT"); o = K.real(o)
    for r, y, a, e in ((.0612, WOOF, -.034, .01), (.0432, TWEET, -.011, .01), (.0205, .238, -DEEP - .01, -DEEP + .075)):
        q = K.lathe("cut", [(0, a), (r, a), (r, e), (0, e)], None, 64, "x"); q.data.transform(T((0, y, 0))); K.mod(o, "BOOLEAN", object=q, operation="DIFFERENCE", solver="EXACT"); o = K.real(o); D.objects.remove(q)
    add(o, skin_, (.024, .0238, .0235))
    # the woofer: ring and screws, a half roll of rubber, the white cone, its cap
    ln([(.0608, -.004), (.0608, .0022), (.0614, .0034), (.0628, .0040), (.0690, .0040), (.0703, .0034), (.0708, .0020), (.0708, -.0004)], w0, black_, BLK, 72)
    ln([(.0612, .0012), (.0600, .0014)] + [(.0555 + .0044 * math.cos(a), .0010 + .0050 * math.sin(a)) for a in [PI * k / 8 for k in range(9)]] + [(.0500, .0006), (.0496, -.0008)], w0, rubber_, (.020, .0195, .019), 72)
    ln([(.0512, .0002), (.0506, .0006), (.0497, .0002)] + [(.0497 - .0335 * t, .0002 - .0215 * t ** .82) for t in [k / 8 for k in range(1, 9)]] + [(.0150, -.0225)], w0, cone_, (.64, .63, .60), 72)
    o = turn([(.0190, -.0205), (.0186, -.0196)] + [(.0182 * math.cos(a), -.0192 + .0088 * math.sin(a)) for a in [PI / 2 * k / 16 for k in range(1, 16)]] + [(0, -.0104)])
    if i: # (somebody's thumb: it was drawn out again, nearly)
        for v in o.data.vertices: d = math.hypot((v.co.y - .0038) * 1.1, (v.co.z - .0042) * .85); q = max(0, 1 - (d / .0105) ** 2); v.co.x -= .0036 * q * q * (3 - 2 * q) - .0005 * math.exp(-((d - .0098) / .0016) ** 2)
    o.data.transform(T(w0)); add(o, cone_, (.66, .65, .62), 0)
    for k in range(6):
        a = PI / 6 + k * PI / 3; p = (.0038, WOOF + .0665 * math.sin(a), .0665 * math.cos(a)); ln([(.0011, .0016), (.0011, .0004), (.0009, .0002)], p, hole_, INKY, 6); ln([(.0025, 0), (.0025, .0012), (.0021, .0017), (.0012, .0017), (.0011, .0008), (0, .0008)], p, steel_, (.05, .05, .05), 14)
    # the tweeter in its shallow round wave, a grey ring about the dome
    ln([(.0428, -.006), (.0444, -.0002), (.0446, .0010), (.0440, .0017), (.0430, .0017), (.0415, .0010)] + [(.0415 - .0238 * t, .0010 - .0092 * (1 - (1 - t) ** 2.1)) for t in [k / 9 for k in range(1, 10)]], t0, black_, (.030, .0295, .029), 72)
    ln([(.0180, -.0084), (.0178, -.0072), (.0170, -.0066), (.0150, -.0066), (.0142, -.0072), (.0140, -.0086)], t0, steel_, (.24, .24, .24), 56); ln([(.0142, -.0084), (.0136, -.0076), (.0130, -.0080)], t0, rubber_, BLK, 48); ln([(.0129 * math.cos(a), -.0080 + .0062 * math.sin(a)) for a in [PI / 2 * k / 7 for k in range(7)]] + [(0, -.0018)], t0, black_, (.045, .045, .046), 48)
    # the little window its ring shines in (the light itself: house.js)
    ln([(.0070, -.0004), (.0070, .0006), (.0065, .0010), (.0060, .0010), (.0058, .0006), (0, .0006)], (0, MARK, 0), black_, (.02, .02, .02), 40)
    # the back: a plate with its screws, ribs that keep it cool, and all that is plugged and turned
    B = -DEEP; f = B - .0022; back = lambda p: [(r, -x) for r, x in p]
    o = K.plate("plate", [K.rounded([(-.074, .012), (.074, .012), (.074, .190), (-.074, .190)], .004, 4)], .0013, 0, None, .0005, "z"); o.data.transform(Matrix(((0, 0, -1, B - .0009), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))); add(o, panel_, (.020, .020, .0205), 1)
    for y in (.017, .185, .101):
        for z in (-.069, .069): ln(back([(0, -.001), (.0028, -.001), (.0026, .0008), (.0014, .0014), (0, .0014)]), (f, y, z), steel_, (.06, .06, .06), 12); bl((f - .0014, y, z), (.0004, .0034, .0006), hole_, INKY, 0, 1, (rnd(0, 3), 0, 0)); bl((f - .0014, y, z), (.0004, .0006, .0034), hole_, INKY, 0, 1)
    ln(back([(.0202, -.030), (.0204, -.008), (.0216, -.002), (.0238, .0016), (.0262, .0020), (.0272, .0010), (.0272, -.001)]), (B, .238, 0), black_, BLK, 56); ln(back([(0, -.072), (.0206, -.072), (.0204, -.030)]), (B, .238, 0), hole_, INKY, 40)
    for k in range(9): bl((f - .0045, .104, -.0165 + k * .0032), (.0100, .052, .0012), panel_, (.020, .020, .0205), .0003, 1)
    z = -.033; ln(back([(0, 0), (.0082, 0), (.0082, .0020), (.0070, .0026), (.0066, .0110), (.0058, .0120), (0, .0120)]), (f, .161, z), black_, BLK, 28); bl((f - .0122, .1645, z), (.0005, .0050, .0010), cone_, (.6, .6, .58), 0, 1) # the level
    for z in (.018, .046): bl((f - .0003, .161, z), (.0010, .0150, .0064), hole_, INKY, .0002, 1); bl((f - .0026, .161 + (.0040 if z < .03 else 0), z), (.0044, .0046, .0052), black_, (.04, .04, .04), .0004, 1)
    ln(back([(.0130, 0), (.0130, .0010), (.0118, .0016), (.0100, .0016), (.0098, -.004)]), (f, .112, -.033), steel_, NICKEL, 36); ln(back([(0, -.004), (.0100, -.004)]), (f, .112, -.033), hole_, INKY, 28) # XLR: its lead goes in here
    ln(back([(.0032, -.006), (.0032, .0030), (.0044, .0034), (.0058, .0030), (.0064, .0012), (.0064, 0)]), (f, .084, -.033), steel_, NICKEL, 24); ln(back([(0, -.006), (.0034, -.006)]), (f, .084, -.033), hole_, INKY, 14) # jack
    bl((f - .0016, .046, .033), (.0034, .0290, .0360), black_, BLK, .0012); bl((f - .0034, .046, .033), (.0006, .0215, .0285), hole_, INKY, .0002, 1); bl((f - .0014, .046, -.012), (.0032, .0230, .0150), black_, BLK, .0010); bl((f - .0040, .046, -.012), (.0060, .0186, .0110), black_, (.035, .035, .036), .0012, 2, (0, 0, .16)); bl((f - .0068, .0505, -.012), (.0006, .0050, .0009), cone_, (.55, .55, .52), 0, 1, (0, 0, .16))
    # plugs that turn down at once: there is not much room to the wall
    bl((f - .0110, .046, .033), (.0170, .0205, .0272), cable_, (.020, .020, .020), .0032, 3)
    ln(back([(0, 0), (.0094, 0), (.0096, .0020), (.0096, .0130), (.0088, .0160), (.0060, .0175), (0, .0175)]), (f, .112, -.033), steel_, (.05, .05, .05), 28)
    out = []
    for p, r0 in (((f - .0115, .0365, .033), .0046), ((f - .0100, .1035, -.033), .0050)): # (the boots, ribbed)
        o = K.lathe("boot", [(0, .002), (r0, .002)] + [(r0 * (1 - .035 * k) - (.0008 if k % 2 else 0), -.0022 * k) for k in range(8)] + [(.0026, -.0176), (0, -.0176)], None, 16, "y"); o.data.transform(T(p)); add(o, cable_, (.020, .020, .020), 1); out.append(M[i] @ Vector((p[0], p[1] - .016, p[2])))
    # the foam under it, a little pressed in where it carries
    x, z = AT[i]; F = T((x, 0, z)) @ Matrix.Rotation(-math.atan2(SEAT[1] - z, SEAT[0] - x), 4, "Y"); o = K.box("foam", -.101, .102, 0, 1, -.081, .081); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < .1], cuts=9, use_grid_fill=True); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    for v in o.data.vertices:
        t = v.co.y; e = max(0, max(abs(v.co.x) - .088, abs(v.co.z) - .068) / .013); wob = .0010 * math.sin(v.co.x * 71 + i * 2) * math.sin(v.co.z * 83 + 1); y = DESK + .0002 if t < .5 else DESK + .0275 + v.co.x * math.tan(TILT) + .0002 - .0020 * e ** 2 * (1 if t > .5 else 0) + wob * e; k = 1 + (.008 * math.sin(v.co.z * 40 + i) if t > .5 else 0); v.co = (v.co.x * k, y, v.co.z * k)
    o = K.real(o); K.mod(o, "BEVEL", width=.0022, segments=2, limit_method="ANGLE"); o = put(o, foam_, (.060, .060, .062), 0, F, st=st); things.append(o)
    return out

ends = [mon(0), mon(1)]
def lead(P, r=.0029, n=5, m=None, tint=(.020, .0198, .0195)): things.append(tu(curve(P, n), r, m or cable_, tint, 8))
# ---- the leads: over the desk's back edge and down; the mains to a strip on the floor, the sound to one plug at the laptop ----
E = -4.0465; yb = .0765; S = (-3.965, -4.36) # (just behind the desk, a finger wide before the logs; the strip's middle)
def leads():
    for i, (p, q) in enumerate(ends):
        d = 1 if i == 0 else -1; z = p.z - d * .012
        lead([p, (p.x - .003, p.y - .012, p.z), (p.x - .018, DESK + .010, p.z), (p.x - .045, DESK + .0036, p.z * .8 + z * .2), ((p.x + E) / 2 - .01, DESK + .0036, (p.z + z) / 2 + d * .008), (E + .010, DESK + .0040, z), (E, DESK - .012, z), (E - .001, .60, z - d * .02), (E + .002, .36, z - d * .05), (E + .010, .20, z - d * .08), (E + .032, .085, z - d * .10), (E + .045, .0650, z - d * .125), (E + .060, .0648, (z - d * .13) * .6 + S[1] * .4), (S[0] + .056, .066, S[1] + d * .078), (S[0] + .046, .098, S[1] + d * .052), (S[0] + .026, .122, S[1] + d * .050), (S[0], .1215, S[1] + d * .050), (S[0], .110, S[1] + d * .050)], .0034)
        things.append(la([(0, 0), (.0135, 0), (.0145, .0015), (.0145, .017), (.0115, .024), (.0050, .028), (0, .028)], (S[0], .0925, S[1] + d * .050), cable_, (.021, .021, .021), 20))
        z = q.z - d * .004; lead([q, (q.x - .003, q.y - .012, q.z), (q.x - .012, DESK + .040, q.z), (q.x - .034, DESK + .010, q.z), (q.x - .062, DESK + .0028, q.z - d * .004), ((q.x + E) / 2 - .02, DESK + .0028, q.z + d * .010), (E + .010, DESK + .0034, z), (E, DESK - .010, z), (E, .70, z - d * .01), (E + .002, .56, z - d * .05), (E + .001, .40, z - d * .11), (E + .004, .31, z - d * .17), (E + .004, .272, -4.215 + d * .035), (E + .003, .262, -4.215 + d * .004)], .0026)
    z = -4.215; things.append(la([(0, 0), (.0040, .001), (.0050, .006), (.0050, .024), (.0036, .031), (0, .032)], (E + .003, .258, z), cable_, (.018, .018, .018), 12, None))
    lead([(E + .003, .288, z), (E, .42, z + .004), (E - .001, .62, z + .012), (E, DESK - .02, z + .022), (E + .001, DESK - .004, z + .023), (E + .012, DESK + .0028, z + .025), (-3.98, DESK + .0021, -4.176), (-3.90, DESK + .0021, -4.160), (-3.80, DESK + .0021, -4.158), (-3.72, DESK + .0021, -4.1535), (-3.686, DESK + .0030, -4.1505), (-3.669, .7930, -4.1545), (-3.664, .7945, -4.1625), (-3.664, .7945, -4.1665)], .0019)
    things.append(la([(0, .013), (.0020, .013), (.0034, .011), (.0038, .004), (.0036, .001), (.0019, .0006), (.0017, .0002), (0, 0)], (-3.664, .7945, -4.1795), cable_, (.020, .020, .020), 16, Matrix.Rotation(PI / 2, 4, "X")))
    # the strip: five holes, and its own lead along the wall and into the foot of the logs
    things.append(bx((S[0], yb, S[1]), (.052, .031, .262), black_, (.23, .215, .18), 2, .005, seg=3))
    for k in range(5):
        c = (S[0], yb + .0156, S[1] - .100 + k * .050); things.append(la([(.0200, 0), (.0200, .0012), (.0188, .0014), (.0184, .0002), (0, .0002)], c, black_, (.17, .16, .13), 24)); [things.append(la([(.0024, 0), (0, .0001)], (c[0], c[1] + .0003, c[2] + s * .0095), hole_, INKY, 8)) for s in (-1, 1)]
    lead([(S[0], yb, S[1] - .128), (S[0], yb - .002, S[1] - .145), (S[0] - .004, .0660, S[1] - .175), (S[0] - .014, .0648, S[1] - .22), (-3.997, .0648, S[1] - .36), (-4.004, .0648, S[1] - .55), (-4.006, .0650, S[1] - .80), (-4.018, .072, S[1] - .94), (-4.06, .078, S[1] - .985)], .0036)
leads()
o = K.join("monitors", things, 40); o.data.transform(TURNED); o.name = o.data.name = "monitors"; print("monitors", K.tris(o), "triangles", flush=True)
for i in (0, 1): print("emblem", i, [round(k, 5) for k in (M[i] @ Vector((.0008, MARK, 0)))], [round(k, 5) for k in M[i].to_3x3() @ Vector((1, 0, 0))])
if SIZE == 0:
    V = [((-3.0, 4.35, 1.25), (-3.85, 4.35, .90), 38), ((-3.35, 4.45, 1.12), (-3.85, 4.72, .92), 45), ((-3.35, 4.25, 1.22), (-3.88, 3.96, .96), 45), ((-4.42, 4.45, 1.12), (-3.95, 4.74, .92), 40), ((-3.55, 3.70, 1.30), (-3.90, 3.96, 1.02), 50), ((-3.2, 4.9, .45), (-4.0, 4.35, .20), 35)]; I = []
    for i in [int(k) for k in os.environ.get("V", "012345")]: e, a, l = V[i]; f = f"{K.OUT}/mo{i}.png"; K.look(f, e, a, l, (760, 620), sun=(-.6, -.35, .75) if i == 3 else (.6, -.25, .75), samples=8); I.append(Image.open(f).convert("RGB"))
    n = min(3, len(I)); w = Image.new("RGB", (760 * n, 620 * -(-len(I) // n))); [w.paste(q, (i % n * 760, i // n * 620)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/mon-look.jpg", quality=86); sys.exit()
def seen(p, n):
    """Undersides, backs and what hangs behind the desk get little of the sheet."""
    if p[2] < .77: return .3
    if n[0] < -.8: return .42 if p[2] < 1.2 else .5
    if n[2] < -.7: return .25
    return 1.0
K.layout(o, seen, at=SIZE); K.sheet(o, "monitors", SIZE)
for a in ("g", "st", "t", "metal"): o.data.attributes.remove(o.data.attributes[a])
K.save("monitors", [o], float(os.environ.get("PHONE", ".48"))); K.packs({"monitors": (min(SIZE, 3072), min(SIZE, 1536), 768)}, (110, 100), (110, 120))
