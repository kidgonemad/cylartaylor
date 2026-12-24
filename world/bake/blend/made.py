# Small things made for the room: by the front window the guitar's own hard case
# and a fiddle's, black covering worn through to the board at the corners, brass
# latches, old stickers; by the hearth a painted milking stool with three books
# and an enamel mug on the floor beside it; the lamps' cords to their sockets.
# Laid out flat in true metres and painted there, as cloth.py and sofa.py do.
#   python made.py [size] [look]  -> OUT/furn-made*.png, made.blend (furniture.py takes it in)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cloth as T, kit as K, bpy, math, random, numpy as np
from mathutils import Vector, Matrix, noise
from PIL import Image, ImageDraw, ImageFont
from kit import D, C
from cloth import st, mix, nz, shade, stitch, samp, spline, TAU
SIZE, LOOK = T.SIZE, T.LOOK; rnd = random.Random(5); rr = rnd.uniform; S = T.Planned("furn-made"); PI = math.pi
N = lambda *p: noise.noise(Vector(p)); Rot = lambda a, x: Matrix.Rotation(a, 4, x); At = Matrix.Translation
def piece(name, P, size, paint, M=Matrix(), out=None, uv=None, at=None, **k):
    """Rows of points, its flat shape and paint; turned so that it looks away from `out` (a point inside)."""
    P = [[M @ Vector(p) for p in r] for r in P]; at = at or S.lay(*size, paint, **k); o = T.cut(name, P, S, at, size, False, uv)
    if out is not None:
        q = M @ Vector(out); s = sum((p.center - q).dot(p.normal) * p.area for p in o.data.polygons)
        if s < 0: o.data.flip_normals()
    S.L.append(o); return o
def run(P):
    l = [0]
    for a, b in zip(P, P[1:]): l.append(l[-1] + (Vector(b) - Vector(a)).length)
    return [q / l[-1] for q in l], l[-1]
def turned(name, prof, paint, M=Matrix(), n=24, at=None, size=None, **k):
    """Lathed: prof [(radius, up)]."""
    t, l = run([(r, z, 0) for r, z in prof]); g = TAU * max(r for r, z in prof); size = size or (g, l); return T.merge(piece(name, [[(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z) for i in range(n + 1)] for r, z in prof], size, paint, M, None, lambda i, j: (i / n, t[j]), at, **k))
def slab(name, x, y, z, paint, M, at, r=.0012):
    """A small plate or block with its edges eased, wearing a patch of its sheet."""
    o = K.real(K.box(name, -x / 2, x / 2, -y / 2, y / 2, -z / 2, z / 2, None, min(r, x / 3, y / 3, z / 3), 1)); o.data.transform(M); l = o.data.uv_layers.new(name="uv") if not o.data.uv_layers else o.data.uv_layers[0]; l.name = "uv"; I = M.inverted(); g, h = rr(0, .02), rr(0, .02)
    for p in o.data.polygons:
        for k in p.loop_indices: q = I @ o.data.vertices[o.data.loops[k].vertex_index].co; l.data[k].uv = ((at[0] + g + (q.x + x / 2) * .9) / S.m, (at[1] + h + (q.y + y / 2 + q.z * .7 + z / 2) * .9) / S.m)
    o.data.shade_smooth(); S.L.append(o); return o
def patches():
    global METAL, LEATHER, CORD, LIP; LIP = S.lay(.02, .32, brass); METAL = S.lay(.10, .10, brass); LEATHER = S.lay(.05, .22, strap); CORD = S.lay(.02, .3, flex)

# ---- the cases ---------------------------------------------------------------
GUITAR = [(0, .004), (.004, .055), (.014, .105), (.036, .150), (.075, .186), (.130, .207), (.190, .213), (.250, .206), (.310, .189), (.370, .169), (.420, .159), (.470, .158), (.520, .166), (.570, .173), (.615, .169), (.655, .148), (.690, .117), (.725, .093), (.765, .081), (.830, .078), (.900, .081), (.955, .088), (1.000, .086), (1.026, .066), (1.038, .035), (1.042, .004)]
FIDDLE = [(0, .004), (.003, .050), (.012, .088), (.034, .110), (.080, .118), (.140, .119), (.200, .112), (.260, .104), (.320, .101), (.370, .098), (.430, .086), (.500, .073), (.570, .064), (.640, .060), (.700, .058), (.745, .052), (.768, .034), (.776, .004)]
def case(shape, deep, thin, neck, M, label, latches, handle, seed):
    """A case after its outline [(along, half width)]: a lid, a box, a seam between them with its brass lip."""
    L = shape[-1][0]; hw = lambda t: float(np.interp(t, [a for a, b in shape], [b for a, b in shape])); n = 84; ts = [L * (.5 - .5 * math.cos(PI * j / n)) for j in range(n + 1)]; dep = lambda t: thin + (deep - thin) * float(st(neck + .06, neck - .06, t)); m = 18; r = .011; hm = max(b for a, b in shape)
    knock = lambda x, z: .0016 * N(x * 9, z * 9, seed) + .0010 * N(x * 31, z * 31, seed)
    for front in (1, 0): # its two broad sides: the lid bellied a little
        P = []
        for t in ts:
            w = max(1e-4, hw(t)); row = []
            for i in range(m + 1):
                q = math.sin((i / m - .5) * PI); z = q * w; e = min(w * (1 - abs(q)), t, L - t); edge = r * (1 - math.sqrt(max(0, 1 - (1 - min(1, e / r)) ** 2))); row.append((t, (dep(t) + .010 * (1 - q * q) * min(1, w / .1) + knock(t, z) - edge) if front else edge * .8, z))
            P.append(row)
        k = 1 if front else .3; piece("lid" if front else "bottom", P, ((L) * k, 2 * hm * k), tolex, M, (L * .4, deep / 2, 0), lambda i, j: (ts[j] / L, .5 + .5 * math.sin((i / m - .5) * PI) * hw(ts[j]) / hm), kind="lid" if front else "bottom", seed=seed, shape=shape, label=label if front else None, by=k)
    ring = [(t, hw(t)) for t in ts] + [(t, -hw(t)) for t in ts[::-1]]; ring.append(ring[0]); s, l = run([(a, b, 0) for a, b in ring]); ys = [0, .3, .56, .585, .60, .612, .8, 1]; c = (L * .4, deep / 2, 0)
    def wall(a, b, f): t = min(L, max(0, a)); o_ = -.0012 if f in (.585, .60) else .0; q = math.hypot(a - L * .4, b) or 1; o_ += .0010 * N(a * 12, b * 12, seed + f); return (a + (a - L * .4) / q * o_, r * .8 + (dep(t) - 1.8 * r) * f, b + b / q * o_)
    for a0 in (0, n + 1): R = ring[a0:a0 + n + 2]; q0, q1 = s[a0], s[min(len(s) - 1, a0 + n + 1)]; piece("wall", [[wall(a, b, f) for a, b in R] for f in ys], (l * (q1 - q0), deep), tolex, M, c, lambda i, j: ((s[a0 + i] - q0) / (q1 - q0), ys[j]), kind="wall", seed=seed + 50 + a0, shape=shape, label=None, by=1)
    sm = lambda a, b: (a, r * .8 + (dep(min(L, max(0, a))) - 1.8 * r) * .592, b); T_ = [Vector(sm(a, b)) for a, b in ring[::2]]; cc = Vector((L * .4, 0, 0))
    S.L.append(T.rope(S, LIP, [M @ (p + (Vector((p.x, 0, p.z)) - cc).normalized() * .0006) for p in T_], .0021, 5, "lip"))
    def side(t, up=1): # (where on the edge, and which way it looks there)
        b = hw(t); d = (hw(t + .01) - hw(t - .01)) / .02; nrm = Vector((-d, 0, 1)).normalized(); nrm.z *= up; p = Vector((t, sm(t, b)[1], b * up)); x = Vector((nrm.z * up, 0, -nrm.x * up)) if up > 0 else Vector((nrm.z, 0, -nrm.x)); F = Matrix((x, Vector((0, 1, 0)), x.cross(Vector((0, 1, 0))))).transposed().to_4x4(); return M @ At(p) @ F
    for t, up in latches: # a plate each side of the seam, the bow, its lever
        F = side(t, up); g = -1 if (F.to_3x3() @ Vector((0, 0, 1))).dot((M.to_3x3() @ Vector((0, 0, up)))) < 0 else 1; F = F @ Rot(rr(-.05, .05), "Z") @ Matrix.Diagonal((1, 1, g, 1)); slab("plate", .030, .024, .0016, brass, F @ At((0, -.017, .0008)), METAL); slab("plate", .026, .014, .0016, brass, F @ At((0, .013, .0008)), METAL); slab("lever", .015, .026, .0026, brass, F @ At((0, -.008, .0042)) @ Rot(rr(.02, .10), "X"), METAL)
        for q in (-1, 1): S.L.append(T.rope(S, METAL, [F @ Vector(v) for v in ((q * .0085, -.016, .0042), (q * .0085, .008, .0048), (q * .006, .0125, .0040), (0, .0135, .0036))], .0011, 5, "bow")); [turnrivet(F @ At((q * .0115, y, .0014))) for y in (-.0245, .0165)]
    if handle: # the grip on its two rings
        F = side(handle, 1); g = -1 if (F.to_3x3() @ Vector((0, 0, 1))).dot(M.to_3x3() @ Vector((0, 0, 1))) < 0 else 1; F = F @ Matrix.Diagonal((1, 1, g, 1)) @ At((0, -.022, 0)); way = [(-.066, 0, .008), (-.060, .004, .019), (-.040, .010, .027), (0, .013, .030), (.040, .010, .0275), (.060, .004, .019), (.066, 0, .008)]; Q = [spline(way, i / 20) for i in range(21)]
        S.L.append(T.rope(S, LEATHER, [F @ Vector(q) for q in Q], .0068, 9, "grip"))
        for q in (-1, 1): slab("staple", .020, .016, .003, brass, F @ At((q * .066, 0, .0015)), METAL); S.L.append(T.rope(S, METAL, [F @ Vector((q * .066 + .0075 * math.cos(TAU * i / 12), 0, .0085 + .0075 * math.sin(TAU * i / 12))) for i in range(13)], .0014, 5, "ring"))
    for t, up in ((.05 * L / 1.04 + .03, -1), (L * .16, -1), (neck * .86, -1)): # the domed feet it stands on
        F = side(t, up); g = 1 if (F.to_3x3() @ Vector((0, 0, 1))).dot(M.to_3x3() @ Vector((0, 0, up))) > 0 else -1; turned("stud", [(.006, -.001), (.006, .001), (.004, .0032), (0, .004)], brass, F @ Matrix.Diagonal((1, 1, g, 1)), 10, METAL, (.03, .02))
def turnrivet(M): turned("rivet", [(.0019, 0), (.0015, .0009), (0, .0013)], brass, M, 6, METAL, (.02, .01))
def cases():
    M = At((-3.10, 2.548, 0)); tilt = Rot(math.atan2(.040, .38), "Y"); low = min((tilt @ Vector((a, 0, -b))).z for a, b in GUITAR); case(GUITAR, .118, .086, .68, M @ At((0, 0, .0615 - low + .003)) @ tilt, 1, [(.055, 1), (.30, 1), (.60, 1), (.90, 1)], .435, 1)
    # the fiddle's stands on its broad end and leans on the logs
    M = At((-1.80, 2.690, .0625)) @ Rot(.09, "Z") @ Rot(.150, "X") @ At((0, 0, .001)) @ Rot(-PI / 2 + .035, "Y") @ At((0, -.052, 0)); case(FIDDLE, .100, .078, .44, M, 2, [(.12, 1), (.40, 1)], .27, 2)

# ---- by the hearth -------------------------------------------------------------
STOOL = (-1.98, 7.72)
def stool():
    X, Y = STOOL; B = At((X, Y, .0605)); r, h = .158, .335; pr = [(0, .026), (.05, .0262), (.10, .0278), (.135, .031), (.149, .0322), (.156, .030), (.1595, .023), (.1590, .012), (.154, .003), (.146, 0), (.08, 0), (0, 0)]; Q = [spline(pr, i / 40) for i in range(41)]; n = 56
    def seat(q, i): a = TAU * i / n; k = 1 + (.010 * N(math.cos(a) * 1.4, math.sin(a) * 1.4, 1) + .006 * N(math.cos(a) * 6, math.sin(a) * 6, 2)) * (q[0] / r) ** 2 - .028 * math.exp(-((a - 1.1) / .10) ** 2) * (q[0] / r) ** 6; return (q[0] * k * math.cos(a), q[0] * k * math.sin(a), h + q[1] + .0012 * N(q[0] * k * math.cos(a) * 9, q[0] * math.sin(a) * 9, 5))
    top = next(j for j, q in enumerate(Q) if q[1] < .010 and q[0] > .1); pl = lambda P: (lambda i, j: (.5 + P[j][i][0] / .33, .5 + P[j][i][1] / .33)); P = [[seat(q, i) for i in range(n + 1)] for q in Q[:top + 1]]
    T.merge(piece("seat", P, (.33, .33), painted, B, (0, 0, h), pl(P), kind="seat")); P = [[seat(q, i) for i in range(n + 1)] for q in Q[top:]]; T.merge(piece("under", P, (.12, .12), painted, B, (0, 0, h + .01), pl(P), kind="under"))
    for k in range(3):
        a = TAU * k / 3 + .5; d = Vector((math.cos(a), math.sin(a), 0)); hi, lo = d * .092 + Vector((0, 0, h + .005)), d * .168 + Vector((0, 0, -.001)); ax = (hi - lo).normalized(); u = ax.orthogonal().normalized(); v = ax.cross(u); prof = [(0, 0), (.0095, 0), (.0115, .004), (.0125, .03), (.0150, .10), (.0170, .17), (.0162, .24), (.0140, .31), (.0125, .345)]
        l = (hi - lo).length; m = 14; R = [spline(prof, j / 30) for j in range(31)]; t = [z / .345 for q, z in R]
        def leg(j, i): q, z = R[j]; f = TAU * i / m; p = lo + ax * (z / .345 * l) + (u * math.cos(f) + v * math.sin(f)) * q * (1 + .05 * N(f, z * 20, k)); p.z = max(p.z, 0); return p
        T.merge(piece("leg", [[leg(j, i) for i in range(m + 1)] for j in range(31)], (.10, .36), painted, B, None, lambda i, j: (i / m, t[j]), kind="leg", seed=k))
    # three books, read and put down
    z = h + .0605 + .0278
    for w, d, t, a, tone in ((.158, .232, .034, .35, (.115, .030, .022)), (.138, .206, .026, .02, (.040, .058, .050)), (.118, .182, .021, .62, (.155, .092, .036))): book(X + rr(-.012, .012), Y + rr(-.01, .01), z, w, d, t, a, tone); z += t + .0006
def book(x, y, z, w, d, t, a, tone):
    """Lying: cloth boards with their corners gone soft, a round back, leaves a little uneven."""
    M = At((x, y, z)) @ Rot(a, "Z"); b = .0028; sp = lambda q: .5 * t * math.sin(PI * q) * .42; sd = rr(0, 90)
    way = [(w / 2, 0)] + [(w / 2 - w * i / 8, .0006 * math.sin(i)) for i in range(1, 8)] + [(-w / 2 - sp(i / 10), t * i / 10) for i in range(11)] + [(w / 2 - w * i / 8, t + .0010 * math.sin(i * 1.3 + 1) * (i < 5)) for i in range(7, -1, -1)]; s, l = run([(p, q, 0) for p, q in way]); m = 16
    dog = lambda px, j, zz: (.0035 if zz > t / 2 else 0) * max(0, (abs(px) / (w / 2)) - .82) / .18 * max(0, abs(j / m - .5) * 2 - .82) / .18 * (px > 0)
    P = [[(px, (j / m - .5) * d, zz + dog(px, j, zz)) for px, zz in way] for j in range(m + 1)]; piece("cover", P, (l, d), bookcloth, M, (0, 0, t / 2), lambda i, j: (s[i], j / m), tone=tone, seed=sd, spine=(s[8], s[18]))
    inn = [((w / 2 - .0002 if q[0] > w / 2 - .001 else q[0]), q[1] + (b if q[1] < t / 2 else -b)) for q in way]; piece("inside", [[(px, (j / m - .5) * d, zz + dog(px, j, zz)) for px, zz in inn] for j in (0, m)], (.05, .03), bookcloth, M, None, tone=tone, seed=sd + 1, spine=(2, 3))
    for e in (0, m): piece("edge", [[(p[0], (e / m - .5) * d, p[1] + (dog(p[0], e, p[1]) if p[1] > t / 2 else 0)) for p in r] for r in (way, inn)], (l, .004), bookcloth, M, None, tone=tone, seed=sd + 2, spine=(2, 3))
    fx, fy = w / 2 - .004, d / 2 - .0035; q = 8; bow = lambda zz: -.0024 * math.sin(PI * zz)
    R = [(-w / 2, -fy), (fx, -fy), (fx, fy), (-w / 2, fy)]; ln = [w, d, w]; T0 = sum(ln); cum = [0, w / T0, (w + d) / T0, 1]; piece("leaves", [[(px + (bow(j / q) if px > 0 else 0), py, b + (t - 2 * b) * j / q) for px, py in R] for j in range(q + 1)], (T0 * .7, t), leaves, M, (0, 0, t / 2), lambda i, j: (cum[i], j / q))
def mug():
    X, Y = -1.70, 7.56; r, h = .043, .080; pr = [(0, .0012), (r - .008, .0012), (r - .0045, .0002), (r - .0025, .001), (r - .0008, .004), (r, .009), (r, h - .004), (r + .0011, h - .0022), (r + .0014, h - .0006), (r + .0008, h), (r - .0004, h - .001), (r - .0009, h - .004), (r - .0011, .009), (r - .004, .0035), (0, .0030)]
    M = At((X, Y, .0607)) @ Rot(-.8, "Z"); t, l = run([(a, b, 0) for a, b in pr]); n = 40; fl = lambda a, b, i: .0010 * b / h * math.sin(2 * TAU * i / n + 1); T.merge(piece("mug", [[((a + fl(a, b, i) * (a > .03)) * math.cos(TAU * i / n), (a - fl(a, b, i) * (a > .03)) * math.sin(TAU * i / n), b) for i in range(n + 1)] for a, b in pr], (TAU * r, l), enamel, M, None, lambda i, j: (i / n, t[j])))
    way = [(r - .001, .066), (r + .010, .070), (r + .021, .066), (r + .0265, .054), (r + .0255, .039), (r + .018, .025), (r + .008, .019), (r - .001, .0195)]; W = [spline(way, i / 22) for i in range(23)]; R = []
    for j, (a, b) in enumerate(W): p, q = W[max(j - 1, 0)], W[min(j + 1, 22)]; d = Vector((q[0] - p[0], 0, q[1] - p[1])).normalized(); u = Vector((-d.z, 0, d.x)); wd = .0062 + .0022 * abs(j / 11 - 1) ** 2; R.append([Vector((a, 0, b)) + Vector((0, 1, 0)) * wd * math.cos(TAU * i / 10) + u * .0017 * math.sin(TAU * i / 10) for i in range(11)])
    piece("handle", R, (.03, .10), enamel, M, handle=True)
def cords():
    """From where each lamp's cord ends on the floor to a brown socket on the logs."""
    # (page: right lamp's cord ends at (3.56, .064, -8.9), left at (-3.69, .064, -8.55))
    for (x, z), (sx, sy, sz), via in (((3.56, -8.90), (3.68, .27, -9.082), [(3.60, -8.955), (3.655, -8.995), (3.69, -9.01)]), ((-3.69, -8.55), (-3.80, .27, -9.090), [(-3.70, -8.62), (-3.75, -8.78), (-3.83, -8.93), (-3.82, -9.0)])):
        F = At((sx, -sz, sy)) @ Rot(PI / 2, "X") # (local z: out of the wall into the room, i.e. -y)
        turned("plate", [(0, -.012), (.031, -.012), (.0325, .004), (.031, .008), (.027, .0105), (.024, .011), (.0235, .0085), (0, .0085)], bakelite, F, 28); turned("plug", [(.0165, .009), (.0175, .012), (.0175, .020), (.0150, .027), (.0085, .033), (.006, .042), (.0032, .044), (0, .044)], bakelite, F @ At((0, -.002, 0)), 20)
        P = [(x + (.0), -z, .0645)] + [(a, -b, .0642) for a, b in via] + [(sx + .012, -sz - .045, .090), (sx + .006, -sz - .070, .16), (sx + .001, -sz - .068, .235), (sx, -sz - .054, sy + .0), (sx, -sz - .043, sy - .002)]; Q = [spline(P, i / 60) for i in range(61)]; S.L.append(T.rope(S, CORD, Q, .0026, 7, "cord"))
def wedge():
    """Under the bench table's near leg, which has always been a little short: a cedar shim and a folded card."""
    x, y = 2.12 - .2435 + .042, 6.75 - .666 + .07; M = At((x - .020, y - .010, .0605)) @ Rot(.35, "Z"); V = [(-.045, -.013, 0), (.030, -.012, 0), (.030, .012, 0), (-.045, .013, 0), (-.045, -.013, .0125), (.030, -.012, .0014), (.030, .012, .0014), (-.045, .013, .0125)]
    at = S.lay(.09, .05, shim); o = K.mesh("shim", [M @ Vector(v) for v in V], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); l = o.data.uv_layers.new(name="uv")
    for p in o.data.polygons:
        for k in p.loop_indices: v = V[o.data.loops[k].vertex_index]; l.data[k].uv = ((at[0] + .045 + v[0]) / S.m, (at[1] + .014 + v[1] + v[2]) / S.m)
    S.L.append(o)

# ---- paint ---------------------------------------------------------------------
PPM = 1600
def stickers():
    """Drawn once at 1600 dots a metre: [(across, up, turn, picture)] for either case. Pictures and plain words, nobody's name."""
    f = lambda n, b=True: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", n); out = {}; Q = 3
    def pic(w, h): im = Image.new("RGBA", (int(w * PPM * Q), int(h * PPM * Q)), (0, 0, 0, 0)); return im, ImageDraw.Draw(im), lambda *a: tuple(int(v * PPM * Q) for v in a)
    def done(im): return im.resize((im.width // Q, im.height // Q), Image.LANCZOS)
    # hills under a moon, round
    im, d, m = pic(.092, .092); d.ellipse(m(.001, .001, .091, .091), (214, 200, 164, 255)); d.ellipse(m(.005, .005, .087, .087), (38, 66, 88, 255)); d.ellipse(m(.050, .016, .068, .034), (226, 206, 150, 255)); mk = Image.new("L", im.size, 0); ImageDraw.Draw(mk).ellipse(m(.005, .005, .087, .087), 255); g = Image.new("RGBA", im.size, (0, 0, 0, 0)); e = ImageDraw.Draw(g); e.polygon(m(0, .062, .018, .040, .028, .050, .045, .026, .060, .048, .068, .040, .092, .064, .092, .092, 0, .092), (92, 116, 124, 255)); e.polygon(m(.045, .026, .0385, .0345, .043, .0375, .046, .034, .050, .039, .0535, .0385), (222, 214, 190, 255)); e.polygon(m(0, .070, .03, .060, .055, .068, .092, .058, .092, .092, 0, .092), (34, 58, 46, 255)); im.paste(g, (0, 0), Image.composite(g.split()[3], Image.new("L", im.size, 0), mk)); a = done(im)
    # fragile, red on cream
    im, d, m = pic(.128, .058); d.rounded_rectangle(m(.0005, .0005, .1275, .0575), int(.003 * PPM * Q), (212, 196, 160, 255)); d.rectangle(m(.004, .004, .124, .054), outline=(150, 34, 24, 255), width=int(.0016 * PPM * Q)); d.text(m(.064, .029), "FRAGILE", (150, 34, 24, 255), f(int(.0235 * PPM * Q)), anchor="mm"); b = done(im)
    # a pennant with a pine
    im, d, m = pic(.150, .070); d.polygon(m(.001, .001, .149, .035, .001, .069), (118, 36, 26, 255)); d.polygon(m(.001, .001, .012, .0035, .012, .0665, .001, .069), (206, 176, 104, 255))
    for k in range(4): d.polygon(m(.042, .012 + .009 * k, .042 + .008 + .003 * k, .026 + .009 * k, .042 - .008 - .003 * k, .026 + .009 * k), (206, 176, 104, 255))
    d.rectangle(m(.0405, .052, .0435, .058), (206, 176, 104, 255)); c = done(im)
    # a trout in an oval
    im, d, m = pic(.112, .068); d.ellipse(m(.0005, .0005, .1115, .0675), (196, 178, 128, 255)); d.ellipse(m(.004, .004, .108, .064), outline=(52, 72, 58, 255), width=int(.0016 * PPM * Q)); P = [(.020 + .062 * i / 30, .034 - .0118 * math.sin(PI * (i / 30) ** .75)) for i in range(31)] + [(.094, .023), (.089, .034), (.094, .045)] + [(.082 - .062 * i / 30, .034 + .0110 * math.sin(PI * (1 - i / 30) ** .75)) for i in range(31)]; d.polygon([m(*p) for p in P], (74, 88, 66, 255)); d.polygon(m(.046, .0235, .058, .0165, .062, .0245), (60, 74, 56, 255)); rg = random.Random(2); [d.ellipse(m(x - .0009, y - .0009, x + .0009, y + .0009), (150, 52, 34, 255) if rg.random() < .4 else (28, 34, 26, 255)) for x, y in [(rg.uniform(.036, .080), rg.uniform(.027, .038)) for _ in range(34)]]; d.ellipse(m(.0265, .0305, .0290, .0330), (20, 20, 18, 255)); e_ = done(im)
    # a baggage check, a plain star
    im, d, m = pic(.060, .104); d.rounded_rectangle(m(.0005, .0005, .0595, .1035), int(.002 * PPM * Q), (190, 164, 112, 255)); d.text(m(.030, .014), "BAGGAGE", (44, 36, 28, 255), f(int(.0092 * PPM * Q)), anchor="mm"); d.text(m(.030, .052), "47", (44, 36, 28, 255), f(int(.036 * PPM * Q), False), anchor="mm"); d.line(m(.006, .024, .054, .024), (44, 36, 28, 255), 9); d.line(m(.006, .080, .054, .080), (44, 36, 28, 255), 9); d.text(m(.030, .091), "KEEP DRY", (44, 36, 28, 255), f(int(.0082 * PPM * Q)), anchor="mm"); g_ = done(im)
    im, d, m = pic(.060, .060); d.polygon([m(.030 + .0295 * (1 if k % 2 == 0 else .40) * math.sin(PI * k / 5), .031 - .0295 * (1 if k % 2 == 0 else .40) * math.cos(PI * k / 5)) for k in range(10)], (196, 150, 58, 255)); s_ = done(im)
    out[1] = [(.150, .300, .22, a), (.262, .150, -.14, b), (.130, .120, .10, e_), (.475, .235, .55, g_), (.330, .330, -.30, s_)]; out[2] = [(.115, .150, 1.45, c), (.250, .092, 1.70, s_)]; return out
STICK = {}
def tolex(u, v, w, h, g, kind, seed, shape, label, by=1.0):
    """Covered card and ply: pebbled black, rubbed grey, gone at corners to cloth and board."""
    U, V = u / by, v / by; w, h = w / by, h / by; low, mid, fine = nz(U, V, .22, seed), nz(U, V, .05, seed + 1), nz(U, V, .006, seed + 2, 3); s, hh = shade("brown_leather", U, V, .22)
    if kind in ("lid", "bottom"): hw = np.interp(U, [a for a, b in shape], [b for a, b in shape]); hm = max(b for a, b in shape); e = np.minimum(np.minimum((hw - np.abs(V - hm)), U), shape[-1][0] - U); up = V / h
    else: e = np.minimum(V, h - V); up = .5 + 0 * U
    c = np.float32([.040, .033, .029]) * ((.35 + .75 * s) * (.62 + .8 * low))[..., None]; c = mix(c, (.105, .088, .074), .40 * st(.45, .8, nz(U, V, .10, seed + 3)) * (.4 + .9 * fine)) # (gone grey)
    wear = st(.030, .0, e) * .62 + .55 * nz(U, V, .045, seed + 4) + .16 * (fine - .5) + (.12 * st(.7, 1, np.abs(U / w - .5) * 2)); weave = st(.80, .90, wear); board = st(.93, 1.0, wear); thr = .5 + .5 * np.sin(U * TAU / .0011) * np.sin(V * TAU / .0011)
    c = mix(c, np.float32([.215, .175, .125]) * (.55 + .6 * thr)[..., None], weave * .9); c = mix(c, np.float32([.30, .20, .115]) * (.6 + .6 * fine)[..., None], board * .9); ht = .00030 * hh - .0004 * weave - .0006 * board
    from sofa import scars
    sc = scars(U, V, w, h, 26 if kind == "lid" else 40, seed + 7, .13, .0006); c = mix(c, (.20, .165, .13), .55 * sc); ht = ht - .0002 * sc
    if kind == "wall": y = V / h; grove = np.exp(-((y - .592) * h / .0022) ** 2); c = c * (1 - .7 * grove)[..., None]; t, p = stitch(V - .008, U, .0042, .0006); t2, p2 = stitch(h - V - .008, U, .0042, .0006); t, p = np.maximum(t, t2), np.maximum(p, p2); c = mix(c * (1 - .3 * p)[..., None], (.21, .17, .115), t * .7); ht = ht - .0006 * p
    if kind == "lid":
        t, p = stitch(e - .011, np.arctan2(V - h / 2, U - w * .4) * .30, .0042, .0006); c = mix(c * (1 - .35 * p)[..., None], (.23, .185, .125), t * .7); ht = ht - .0007 * p + .0003 * t
        if label:
            STICK.update(stickers()) if not STICK else None
            for k, (cx, cy, a, im) in enumerate(STICK[label]):
                A = np.asarray(im, np.float32) / 255; A = np.dstack([np.where(A[..., :3] <= .04045, A[..., :3] / 12.92, ((A[..., :3] + .055) / 1.055) ** 2.4), A[..., 3]]); H_, W_ = A.shape[:2]; x, y = (U - cx) * math.cos(a) + (V - cy) * math.sin(a), -(U - cx) * math.sin(a) + (V - cy) * math.cos(a); i, j = W_ / 2 - x * PPM, H_ / 2 - y * PPM; ok = (i > 1) & (i < W_ - 2) & (j > 1) & (j < H_ - 2)
                t = samp(A, np.clip(i + .5, 0, W_ - 1) / W_, np.clip(j + .5, 0, H_ - 1) / H_); al = t[..., 3] * ok; ed = np.minimum(np.minimum(i, W_ - i), np.minimum(j, H_ - j)) / PPM; rip = st(.68, .66, nz(U, V, .040, seed + 60 + k, 5) + .20 * st(.012, 0, ed)) ; scr = st(.60, .72, nz(U + V * .3, V * 3, .012, seed + 80 + k, 3)) * .8
                p = t[..., :3] * (.62 + .30 * mid + .15 * fine)[..., None]; p = mix(p, p.mean(2, keepdims=True) * np.float32([1.12, .98, .76]), .38 + 0 * U); crease = np.exp(-(np.abs(2 * nz(U, V, .03, seed + 90 + k, 3) - 1) / .03) ** 2) * .5; p = mix(p, (.50, .43, .31), np.maximum(crease, .75 * sc)); glue = al * (1 - rip); c = mix(c, c * .6 + np.float32([.085, .068, .046]), .75 * glue); m = al * rip * (1 - .55 * scr); c = mix(c, p, m); c = c * (1 - .35 * np.exp(-((al * rip - .5) / .3) ** 2) * (al < .9))[..., None]; ht = ht * (1 - .7 * m) + .0004 * m
    dust = st(.45, .15, g["ao"]); c = mix(c, (.12, .095, .07), .4 * dust * mid * 1.5); z = g["pos"][..., 2] - .06; c = mix(c, (.21, .165, .115), .45 * st(.10, 0, z + .05 * (mid - .5)) * (.4 + .8 * fine)); top = st(.36, .44, z) * (kind == "wall"); c = mix(c, (.17, .145, .115), .35 * top * mid * 1.6)
    return c, np.clip(.62 - .12 * low + .22 * weave + .2 * dust, .3, .95), ht
def brass(u, v, w, h, g): m, f = nz(u, v, .014, 700), nz(u, v, .003, 701, 2); c = np.float32([.37, .245, .098]) * (.42 + .85 * m)[..., None]; k = st(.52, .74, nz(u, v, .008, 702)); c = mix(c, (.085, .058, .032), .8 * k); return mix(c, (.07, .11, .085), .5 * st(.72, .82, nz(u, v, .005, 703))), .32 + .4 * k + .1 * f, .00008 * f
def strap(u, v, w, h, g): s, hh = shade("brown_leather", u, v, .2); m = nz(u, v, .02, 710); c = np.float32([.085, .045, .024]) * ((.4 + .7 * s) * (.6 + .8 * m))[..., None]; k = np.exp(-((v / h - .5) / .28) ** 2) * (.4 + .8 * m); t, p = stitch(u - w * .5, v, .004, .0006); c = mix(c, (.26, .15, .075), .6 * k); return mix(c, (.42, .33, .2), .7 * t), .5 - .12 * k, .0002 * hh - .0004 * p
def flex(u, v, w, h, g): tw = .5 + .5 * np.sin((v + u * 1.2) * TAU / .0042); t2 = .5 + .5 * np.sin((v - u * 1.2) * TAU / .0042); c = np.float32([.15, .095, .048]) * ((.55 + .3 * tw + .3 * t2) * (.7 + .5 * nz(u, v, .03, 720)))[..., None]; return c, .9 + 0 * u, .0003 * tw * t2
def bakelite(u, v, w, h, g): m = nz(u, v, .012, 730); c = np.float32([.075, .034, .018]) * (.6 + .8 * m)[..., None]; d = st(.5, .2, g["ao"]); return mix(c, (.16, .125, .09), .5 * d), .34 + .25 * m + .2 * d, 0 * u
def shim(u, v, w, h, g): s, hh = shade("rough_wood", v, u, .25); return np.float32([.33, .165, .080]) * ((.4 + .6 * s) * (.8 + .4 * nz(u, v, .02, 740)))[..., None], .85 + 0 * u, .0003 * hh
def painted(u, v, w, h, g, kind, seed=0):
    """Milk paint, blue-grey over an older red, on pine: worn by sitting, by boots on the legs, chipped at the edge."""
    sd = 750 + 9 * seed; s, hh = shade("rough_wood", (v if kind != "leg" else u) + seed * .13, (u if kind != "leg" else v), .42); low, mid, fine = nz(u, v, .12, sd), nz(u, v, .03, sd + 1), nz(u, v, .005, sd + 2, 3); wood = np.float32([.42, .255, .125]) * ((.28 + .75 * s) * (.75 + .4 * low))[..., None]
    if kind == "leg": f = v / h; wear = .75 * np.exp(-(f / .10) ** 2) + .42 * np.exp(-((f - .45) / .16) ** 2) + .30
    elif kind == "seat": r = np.hypot(u - w / 2, v - h / 2); wear = .80 * np.exp(-(np.hypot(u - w * .52, (v - h * .47) * 1.2) / .085) ** 2) + .72 * np.exp(-((r - .153) / .010) ** 2) + .26
    else: wear = .15 + 0 * u
    k = wear + .62 * (nz(u, v, .035, sd + 3) - .5) + .30 * (fine - .5) + .16 * (s - 1); red = st(.56, .60, k); bare = st(.70, .75, k); crk = np.exp(-(np.abs(2 * nz(u * (.25 if kind != "leg" else 3), v * (3 if kind != "leg" else .25), .012, sd + 4, 2) - 1) / .05) ** 2) * st(.5, .7, mid)
    c = np.float32([.155, .215, .225]) * ((.74 + .30 * low + .22 * mid) * (.80 + .22 * s))[..., None]; c = mix(c, np.float32([.205, .052, .032]) * (.7 + .5 * mid)[..., None], red); c = mix(c, wood, bare); c = mix(c, (.045, .030, .020), .7 * crk); polish = bare * np.exp(-(wear - .8) ** 2 / .1); c = mix(c, wood * np.float32([.80, .66, .52]), .6 * polish)
    if kind == "seat": # the ends of the legs come through, each split by its wedge; the crack along the grain; a mug's ring
        for q in range(3): a = TAU * q / 3 + .5; x, y = u - w / 2 - .090 * math.cos(a), v - h / 2 - .090 * math.sin(a); d = np.hypot(x, y); c = mix(c, c * np.float32([.62, .52, .44]), st(.0135, .0125, d) * .75); ln = st(.0011, .0005, np.abs(d - .0130)); c = mix(c, (.03, .02, .013), ln * .85); wd = st(.0011, .0006, np.abs(x)) * st(.012, .011, d); c = mix(c, (.30, .20, .11), wd * .8); hh = hh - 3 * ln
        d = np.abs(v - h * .36 - .004 * np.sin(u * 30)); sp = st(.0011, .0003, d) * st(.17, .10, u); c = mix(c, (.018, .012, .008), sp); hh = hh - 5 * sp; d = np.hypot(u - w * .66, v - h * .64); c = mix(c, (.055, .038, .026), .5 * st(.0030, .0008, np.abs(d - .039)) * st(.35, .6, nz(u, v, .04, sd + 6)))
    if kind == "leg": c = mix(c, (.105, .080, .055), .6 * st(.10, .0, v / h) * (.4 + .8 * mid))
    dirt = st(.5, .15, g["ao"]); c = mix(c, (.045, .034, .025), .6 * dirt); return c, np.clip(.80 - .30 * polish + .1 * bare, .3, .95), .00028 * hh * (.3 + .7 * bare) + .00040 * (1 - red) + .00022 * (1 - bare) - .0008 * crk
def bookcloth(u, v, w, h, g, tone, seed, spine):
    s, hh = shade("rough_linen", u, v, .16); sd = int(seed) + 800; m = nz(u, v, .04, sd); f = nz(u, v, .005, sd + 1, 3); c = np.float32(tone) * ((.35 + .7 * s) * (.60 + .8 * m))[..., None]; a = u / w; e = np.minimum(np.minimum(u, w - u), np.minimum(v, h - v)); ed = np.minimum(e, np.minimum(np.abs(a - spine[0]), np.abs(a - spine[1])) * w)
    rub = st(.62, .80, .85 * st(.0075, 0, ed) + .5 * nz(u, v, .012, sd + 2) + .2 * (f - .5)); fade = np.exp(-(((a - (spine[0] + spine[1]) / 2) * w) / .02) ** 2); c = mix(c, c * 1.3 + np.float32([.03, .022, .012]), .5 * fade); inn = (a > spine[0]) & (a < spine[1]); rule = np.zeros_like(u)
    for q in (.10, .125, .30, .80, .88): rule = np.maximum(rule, st(.0009, .0004, np.abs(v - h * q)))
    c = mix(c, (.42, .29, .11), .8 * rule * inn * st(.35, .5, nz(u, v, .010, sd + 3))); bl = np.maximum(np.abs(v - h * .60) - .017, np.abs((a - (spine[0] + spine[1]) / 2) * w) - .010); c = mix(c, c * .45, st(.0005, 0, bl) * inn * .7); groove = np.exp(-((np.minimum(np.abs(a - spine[0]), np.abs(a - spine[1])) * w - .007) / .0025) ** 2) * (~inn); c = c * (1 - .4 * groove)[..., None]
    c = mix(c, np.float32([.42, .34, .23]) * (.6 + .6 * f)[..., None], .85 * rub); d = np.hypot(u - w * .82, v - h * .45); c = mix(c, c * .55, .5 * st(.003, .0008, np.abs(d - .037))) if tone[0] > .12 else c; return c, .84 + 0 * u, .00025 * hh - .0008 * groove - .0002 * rub
def leaves(u, v, w, h, g): ln = nz(u * .10, v, .0011, 850, 2); c = np.float32([.56, .455, .29]) * ((.45 + .65 * ln) * (.75 + .4 * nz(u, v, .03, 851)))[..., None]; fox = st(.62, .8, nz(u, v, .015, 852)); return mix(c, (.30, .19, .095), .4 * fox), .92 + 0 * u, .0004 * ln
def enamel(u, v, w, h, g, handle=False):
    m, f = nz(u, v, .03, 860), nz(u, v, .004, 861, 3); c = np.float32([.60, .565, .475]) * (.86 + .22 * m)[..., None]; y = v / h; rim = st(.012, .008, np.abs(v - .125)) if not handle else 0 * u; c = mix(c, (.030, .050, .105), rim)
    inner = st(.137, .140, v) if not handle else 0 * u; tea = inner * (.35 + .5 * st(.158, .165, v)); c = mix(c, (.22, .125, .055), .75 * tea * (.6 + .7 * nz(u, v * 4, .03, 862))); chip = st(.70, .73, nz(u, v, .016, 863, 5) + (.13 * np.exp(-((v - .128) / .006) ** 2) if not handle else .06)); rust = st(.63, .72, nz(u, v, .016, 863, 5) + (.13 * np.exp(-((v - .128) / .006) ** 2) if not handle else .06)); c = mix(c, (.26, .115, .040), .55 * rust); c = mix(c, (.030, .024, .022), chip * .95); drip = st(.62, .8, nz(u, v * .12, .008, 864, 2)) * st(.05, .12, v) * (1 - inner); c = mix(c, (.34, .21, .10), .30 * drip); soot = st(.055, .035, v) * nz(u, v, .02, 865) if not handle else 0 * u; c = mix(c, (.06, .05, .042), .7 * soot)
    return c, np.clip(.16 + .45 * chip + .2 * rust + .15 * f, .1, .9), -.0006 * chip

if __name__ == "__main__":
    for turn in (0, 1):
        rnd.seed(5); patches(); cases(); stool(); mug(); cords(); wedge()
        if not turn: [D.objects.remove(o) for o in list(D.objects)]; S.plan()
    o = K.join("furn made", S.L, 40); print("made", K.tris(o), "triangles", flush=True)
    fl = K.mesh("floor", [(-5, 1, .0605), (5, 1, .0605), (5, 9.5, .0605), (-5, 9.5, .0605)], [(0, 1, 2, 3)]); wl = K.mesh("wall", [(-5, 2.52, 0), (5, 2.52, 0), (5, 2.52, 3), (-5, 2.52, 3)], [(3, 2, 1, 0)])
    if "shape" not in sys.argv: T.paint(S, o, SIZE)
    m = D.materials.new("furn-made"); m.use_nodes = True; o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
    bpy.ops.wm.save_as_mainfile(filepath=K.OUT + "/made.blend")
    if LOOK:
        import lookat; lookat.wear(o, "furn-made"); lookat.board("made", [((-2.3, 3.9, .95), (-2.45, 2.6, .28), 40), ((-1.9, 3.4, .75), (-1.8, 2.6, .42), 45), ((-1.55, 6.95, .95), (-1.90, 7.70, .28), 45), ((-1.75, 7.2, .32), (-1.72, 7.56, .10), 45)], (-1.0, 5.2, 2.4))
