# What stands on the porch within arm's reach, built new and worn by one rule
# (porchskin.py): the one rocking chair, the railing, the boards, and what
# somebody left there.
#   python porch.py chair|wood|bits [look] [save]   one sheet, a quick picture of it, the packed files
#   python porch.py ship                            the shapes: models/porch.glb, porch1.glb
# In the page's metres (x, y up, z toward the lake); turned for Blender at the end.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, bpy
import numpy as np
from porchskin import *
DECK = .049; ALL = []
def add(*a, **k): p = Piece(*a, **k); ALL.append(p); return p
def frame(P, up=(0, 1, 0)):
    """Along, and two ways across, for every point of a line."""
    d = unit(np.gradient(np.asarray(P, float), axis=0)); u = np.asarray(up, float); s = unit(np.cross(u, d)); return d, s, np.cross(d, s)
def ringed(P, R, sides, up=(0, 1, 0), start=0.0, squash=None):
    """Round about a line: (n, sides, 3), beginning on the side away from up."""
    P = np.asarray(P, float); d, s, u = frame(P, up); a = np.arange(sides) / sides * 2 * math.pi + start; R = np.asarray(R, float); R = R[:, None] if R.ndim == 1 else R; return P[:, None] + R[..., None] * (-np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * s[:, None])
def section(P, W, H, up=(0, 1, 0), r=.004, n=2, flat=2):
    """A bar with broken edges along a line: W wide, H high at each point (numbers or lists). Begins in the middle of its underside."""
    P = np.asarray(P, float); d, s, u = frame(P, up); W = np.broadcast_to(np.asarray(W, float), (len(P),)); H = np.broadcast_to(np.asarray(H, float), (len(P),)); out = []
    for i in range(len(P)):
        w, h = W[i] / 2, H[i] / 2; q = min(r if np.isscalar(r) else r[i], w * .95, h * .95); L = [(0, -h)] + [(x, -h) for x in np.linspace(0, w - q, flat + 1)[1:-1]]
        for cx, cy, a0 in ((w - q, -h + q, -90), (w - q, h - q, 0), (-w + q, h - q, 90), (-w + q, -h + q, 180)):
            L += [(cx + q * math.cos(math.radians(a0 + 90 * k / n)), cy + q * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
            if a0 == 0: L += [(x, h) for x in np.linspace(w - q, -w + q, 2 * flat + 1)[1:-1]]
        L += [(x, -h) for x in np.linspace(-w + q, 0, flat + 1)[1:-1]]; out.append(P[i] + s[i] * np.array(L)[:, :1] + u[i] * np.array(L)[:, 1:])
    return np.array(out)
def endskin(kind="end", seed=0, size=.05, tint=(.21, .16, .11), sheet="wood", zone=0, px=1.0):
    """A sawn or turned end: rings, checks, the saw. Its own small skin, worn by caps."""
    k = np.linspace(-size / 2, size / 2, 3); P = np.array([[(x, 0, z) for x in k] for z in k]) + A(50 + seed, 50, 50)
    def skin(s):
        g = np.random.default_rng(seed); x, z = s.U * 2 - 1, s.T * 2 - 1; ox, oy = g.uniform(-.7, .7, 2) if kind == "end" else g.uniform(-.15, .15, 2); d = np.hypot(x - ox, z - oy); a = np.arctan2(z - oy, x - ox); n = s.noise(size * .5, size * .5, 4, 3); d = d * (1 + .05 * np.sin(a * 2 + seed)) + .06 * n; ring = .5 + .5 * np.cos(d * g.uniform(26, 42) + 4 * np.sin(d * 5)); c = np.array(tint, F32) * (.55 + .55 * ring + .5 * (n - .5))[..., None]; ck = np.zeros_like(d)
        for _ in range(5): a0 = g.uniform(-3.1, 3.1); e = np.abs((a - a0 + math.pi) % (2 * math.pi) - math.pi) * d; ck = np.maximum(ck, sm(e, .05, .015) * sm(d, g.uniform(.4, 1.1), .2))
        c = c * (1 - .85 * ck)[..., None] * (1 - .45 * sm(np.hypot(x, z), .7, 1.0))[..., None]; return c, np.full_like(d, .86), (.0003 * ring + .0002 * n - .0012 * ck).astype(F32), None
    p = Piece(P, skin, closed=False, sheet=sheet, group="none", seed=seed + 5000, zone=zone, px=px, out=(0, 1, 0)); ALL.append(p); return p

# ---- the rocking chair -------------------------------------------------------
CHAIR = dict(at=(-2.35, DECK, -1.5), ry=.35, R=1.02)
ca, sa = math.cos(CHAIR["ry"]), math.sin(CHAIR["ry"]); CAT = np.array(CHAIR["at"])
seat_ = lambda P: np.stack([P[..., 0] * ca + P[..., 2] * sa, P[..., 1], -P[..., 0] * sa + P[..., 2] * ca], -1) + CAT
back_ = lambda P: (lambda Q: np.stack([Q[..., 0] * ca - Q[..., 2] * sa, Q[..., 1], Q[..., 0] * sa + Q[..., 2] * ca], -1))(P - CAT)
def chair():
    g = np.random.default_rng(5); kw = dict(sheet="chair", group="chair"); R = CHAIR["R"]; bottom = lambda z: R - math.sqrt(R * R - z * z)
    src = lambda px: scan("rough_wood", .62, px); src2 = lambda px: scan("wood_table_worn", 1.0, px)
    ends = [endskin("round", 60 + i, .036, sheet="chair", tint=(.24, .165, .095)) for i in range(5)] + [endskin("end", 70 + i, .055, sheet="chair", tint=(.2, .14, .085)) for i in range(2)]
    BLUE, RED = (.098, .150, .158), (.215, .043, .026)
    def painted(touch=lambda q, n: 0 * q[..., 0], worn=.0, knots=0, dust=.55, low=.0, bolt=()):
        def skin(s):
            px = s.px; kn = [(s_.uniform(), s_.uniform(.05, .95) * s.h, s_.uniform(.0035, .007)) for s_ in [np.random.default_rng(s.seed)] for _ in range(knots)]
            c, r, h, q = wood(s, src(px), (.25, .165, .09), .75, kn, checks=2, hairs=3, fibre=.9, relief=.55); Q = back_(s.pos); n = s.nor; n = np.stack([n[..., 0] * ca - n[..., 2] * sa, n[..., 1], n[..., 0] * sa + n[..., 2] * ca], -1); t = cl(touch(Q, n), 0, 1.4)
            wx = s.noise(.12, .05, 4, 21); rain = cl(.35 + .5 * n[..., 1] + .4 * n[..., 2], 0, 1) * (1 - cl(t * 1.5, 0, 1)); grey = cl(rain * 1.1 * (.5 + wx), 0, 1); c = c * (1 - grey[..., None]) + tone(c, (.235, .205, .165), .8) * grey[..., None] * .95
            polish = cl(t * 1.25 - .2, 0, 1); fine, _, _ = s.lay(src2(px), 5); c = c * (1 - .55 * polish[..., None]) + tone(fine, (.30, .165, .075), .75) * .55 * polish[..., None]; h = h * (1 - .7 * polish); q = q * (1 - .75 * polish[..., None]); r = r * (1 - polish) + (.34 + .14 * wx) * polish
            bead = sm(s.kt, 20, 120) * .16; base = worn + .55 * s.edge + bead + .55 * (wx - .5)
            c, r, h, b1 = coat(s, c, r, h, RED, base * .8 + t * 1.15 - .02, .00012, seed=40, chalk=.5, rough=.55); q = q * (.35 + .65 * b1[..., None])
            c, r, h, b2 = coat(s, c, r, h, BLUE, base + t * 1.45 + .20 + .10 * rain, .00018, seed=50, chalk=.75 * rain, rough=.52); q = q * (.5 + .5 * b2[..., None])
            sc = s.noise(.004, .05, 2, 77); c = c * (1 + .5 * sm(sc, .72, .8) * (1 - b2) * .5)[..., None] # (scuffs across)
            for u, y in bolt: c, r, h = nail(s, c, r, h, u, y, .0032, .7)
            return *grime(s, c, r, h, .85, dust * (1 - polish), low=(.02 + DECK, .11 + DECK, low) if low else None), h, q
        return skin
    hand = lambda x, a, b: sm(x, a, b)
    def turned(p0, p1, prof, sides, skin, caps=(None, None), wob=.0015, side=(0, 0, 1), **k):
        p0, p1 = A(*p0), A(*p1); L = np.linalg.norm(p1 - p0); t = np.array([q[0] for q in prof]); r = np.array([q[1] for q in prof]); d = unit(p1 - p0); b = unit(np.cross(d, A(.3, .1, 1))); w = wob * np.sin(t / L * math.pi) * g.uniform(-1, 1); P = p0 + d * t[:, None] + b * w[:, None]; Q = ringed(P, r * (1 + .006 * g.normal(0, 1, len(r))), sides, up=(0, 0, 1) if abs(d[1]) > .7 else (0, 1, 0)); c = [dict(end=0 if i == 0 else -1, skin=ends[int(g.integers(5))], size=2 * r[0 if i == 0 else -1], dome=.0015, light=on if on != True else None) if on else None for i, on in enumerate(caps)]
        return add(seat_(Q), skin, caps=c, seed=len(ALL), **{**kw, **k})
    # a turner's shapes: beads, coves, a long swell
    def swell(r0, rm, n=9, a=0.0, b=1.0): return [(a + (b - a) * t, r0 + (rm - r0) * math.sin(math.pi * t) ** .8) for t in np.linspace(0, 1, n)]
    def vase(L, r0, beads=(), swells=(), foot=None, step=.035):
        """radius along L: r0, with beads (at, half length, extra) and swells (at, half length, extra)."""
        T = set(np.round(np.arange(0, L + 1e-6, step), 4)) | {L}
        for y, w, e in beads:
            for k in (-1.35, -1.0, -.75, -.35, 0, .35, .75, 1.0, 1.35): T.add(round(y + w * k, 5))
        T = sorted(t for t in T if 0 <= t <= L); T = [t for i, t in enumerate(T) if i == 0 or t - T[i - 1] > .0012]; out = []
        for t in T:
            r = r0
            for y, w, e in swells: r += e * math.exp(-((t - y) / w) ** 2)
            for y, w, e in beads: q = (t - y) / w; r += e * math.sqrt(max(0, 1 - q * q)) if abs(q) < 1 else -.0016 * max(0, 1 - (abs(q) - 1) / .45)
            if foot: r *= 1 - foot * max(0, 1 - t / .05) * .5
            out.append((t, max(.004, r)))
        return out
    # runners, sawn out of a plank
    zz = np.linspace(-.415, .400, 30); heel = lambda q, n: 1.1 * sm(q[..., 1] - (R - np.sqrt(R * R - q[..., 2] ** 2)), .010, .001) + .5 * sm(np.abs(q[..., 2] - .30), .1, .02) * sm(n[..., 1], .4, .9)
    for sx in (-1, 1):
        off = lambda z: sx * (.232 + .055 * (z + .2)); hh = np.interp(zz, [-.415, -.40, -.36, -.2, .0, .2, .34, .385, .40], [.016, .026, .036, .044, .047, .045, .036, .026, .015]); P = np.array([(off(z), bottom(z) + h / 2 + (.004 if z < -.4 else 0), z) for z, h in zip(zz, hh)]); add(seat_(section(P, .019, hh, r=.0035)), painted(heel, .08, 1, low=.35, bolt=()), seed=100 + sx, caps=[dict(end=0, skin=ends[5]), dict(end=-1, skin=ends[6])], **kw)
    # front legs, up through the arms; back posts, leaning
    legx = lambda y: .243 + .010 * (y - .05) / .6; zF = .195; T0 = .012; armY = .640
    for sx in (-1, 1):
        L = armY + .0195 - T0; leg = vase(L, .0165, [(.095, .006, .004), (.115, .009, .0065), (.345, .006, .004), (.425, .006, .0045), (.455, .011, .0075), (.590, .006, .005)], [(.24, .09, .0055), (.39, .06, .006), (.52, .045, .004)], step=.03); leg = [(t, min(r, .0125) if t > armY - T0 - .009 else r) for t, r in leg]; leg = [q for q in leg if not armY - T0 - .012 < q[0] < armY - T0 - .009]
        q = bottom(zF); turned((sx * legx(q), q + .010, zF), (sx * legx(armY), armY + .0196, zF - .004), [(t * (L - q) / L, r) for t, r in leg], 14, painted(lambda q, n: .55 * sm(np.abs(q[..., 1] - .40), .05, .01) + .25 * sm(n[..., 2], .3, 1) * sm(np.abs(q[..., 1] - .2), .12, .0), .02, low=.3), caps=(True, .92))
        p0, p1 = (sx * .222, bottom(-.155) + .010, -.155), (sx * .238, 1.105, -.405); L = float(np.linalg.norm(A(*p1) - A(*p0))); post = vase(L, .0175, [(.10, .007, .005), (.235, .006, .004), (.525, .006, .004), (.56, .010, .007), (.70, .006, .004), (.90, .006, .0045), (1.018, .007, .006)], [(.17, .05, .004), (.38, .09, .0045), (.63, .05, .0045), (.80, .08, .003)], step=.03)
        k = L - .055; post = [q for q in post if q[0] < k] + [(k + d, r) for d, r in ((0, .0125), (.004, .0105), (.010, .0125), (.018, .0175), (.027, .0200), (.036, .0185), (.044, .0135), (.050, .0075), (.0545, .003))]
        turned(p0, p1, post, 14, painted(lambda q, n: .9 * sm(q[..., 1], 1.03, 1.09) + .35 * sm(np.abs(q[..., 1] - .70), .08, .02) * sm(n[..., 2], -.2, .8), .03, low=.3), caps=(True, True))
    PB = lambda y: A(0, y, -.155 - .25 * (y - .02) / 1.085) # (a point in the plane of the back)
    # rungs: two in front (heels rest on the lower one), two each side, one behind
    rung = lambda L, r0=.0095, big=.0135: [(0, r0 * .85), (.012, r0 * .95)] + [(t * L, r0 + (big - r0) * math.sin(math.pi * t) ** 1.3) for t in np.linspace(.08, .92, 11)] + [(L - .012, r0 * .95), (L, r0 * .85)]
    foot = lambda y0: (lambda q, n: 1.0 * sm(np.abs(q[..., 0] + .03), .20, .05) * sm(n[..., 1] + .5 * n[..., 2], .1, .9))
    for y, k in ((.150, 1), (.265, .35)):
        x = legx(y); L = 2 * x; b = rung(L, .0098, .0155); m = [(L / 2 + d, .0145 + e) for d, e in ((-.032, 0), (-.026, .006), (-.018, .0), (-.010, .0055), (0, .0075), (.010, .0055), (.018, 0), (.026, .006), (.032, 0))]; b = sorted([q for q in b if abs(q[0] - L / 2) > .04] + m); turned((-x, y, zF), (x, y + g.normal(0, .002), zF), b, 12, painted(lambda q, n, f=foot(y), k=k: k * f(q, n), .04))
    for sx in (-1, 1):
        for y in (.175, .290): zb = PB(y)[2]; a, b = A(sx * legx(y), y, zF), A(sx * .226, y - .008, zb); turned(a, b, rung(float(np.linalg.norm(a - b))), 11, painted(worn=.02))
    y = .215; turned((-.225, y, PB(y)[2]), (.225, y, PB(y)[2]), rung(.45), 11, painted(worn=.0))
    # the seat's frame, hidden but for its corners
    yF, yB = .405, .385; zB = PB(yB)[2]; F0, F1, B0, B1 = A(-legx(yF), yF, zF), A(legx(yF), yF, zF), A(-.230, yB, zB), A(.230, yB, zB); rr = .0125
    for a, b in ((F0, F1), (B0, B1), (F0, B0), (F1, B1)): turned(a, b, [(0, rr * .8), (.02, rr), (.5 * np.linalg.norm(a - b), rr), (np.linalg.norm(a - b) - .02, rr), (np.linalg.norm(a - b), rr * .8)], 8, painted(worn=.1))
    # arms: sawn, their fronts rounded, hollowed by hands, the leg's end wedged through
    for sx in (-1, 1):
        s = np.concatenate([[0, .004, .012, .024, .040, .060], np.linspace(.09, .553, 14)]); L = .553; wd = np.interp(s, [0, .004, .012, .024, .04, .06, .10, .18, .30, .45, .553], [.010, .040, .062, .080, .090, .093, .088, .072, .058, .044, .036]); th = np.interp(s, [0, .004, .012, .03, .3, .553], [.008, .013, .0175, .0195, .0195, .016]); z0 = zF + .062
        P = np.array([(sx * (legx(armY) + .004 + .012 * math.exp(-((q - .07) / .06) ** 2) - .024 * (q / L) ** 2), armY + .010 - .030 * (q / L) ** 1.5 - .004 * math.exp(-((q - .06) / .07) ** 2) - (.004 if q < .003 else 0), z0 - q) for q in s]); Q = section(P, wd, th, r=np.minimum(.0075, th * .45), n=3, flat=3); top = (Q - P[:, None])[..., 1] > .004; hol = np.exp(-(((Q - P[:, None])[..., 0]) / (wd[:, None] * .32)) ** 2) * np.interp(s, [0, .05, .12, .25, .4], [0, .0022, .0030, .0014, 0])[:, None]; Q[..., 1] -= hol * top
        palm = lambda q, n: (1.35 * sm(q[..., 2], -.14, .10) + .45) * sm(n[..., 1], -.1, .7) + .55 * sm(q[..., 2], .17, .25) + .2
        def armskin(s, base=painted(palm, .06, 1, dust=.2)):
            c, r, h, q = base(s); Q = back_(s.pos); d = np.hypot(np.abs(Q[..., 0]) - legx(armY), Q[..., 2] - (zF - .004)); on = sm(s.nor[..., 1], .5, .8); ring = np.exp(-((d - .0128) / .0011) ** 2) * on; inn = sm(d, .0128, .0118) * on; rg = .5 + .5 * np.cos(d * 2600); c = mixc(c, np.array((.20, .115, .055)) , inn * .8) * (1 - inn * .25 * rg)[..., None] * (1 - .8 * ring)[..., None]; w = sm(np.abs(Q[..., 2] - (zF - .004) + .02 * (np.abs(Q[..., 0]) - legx(armY))), .0016, .0007) * inn; c = mixc(c, (.33, .21, .11), w); h = h - .0005 * ring + .0002 * inn
            cr = np.exp(-(np.abs(Q[..., 0] - np.sign(Q[..., 0]) * (legx(armY) + .003 * np.sin(Q[..., 2] * 90))) / .0007) ** 2) * on * sm(Q[..., 2], .05, .10) * (d > .013); return c * (1 - .75 * cr)[..., None], r, (h - .0008 * cr).astype(F32), q
        add(seat_(Q), armskin, seed=200 + sx, caps=[dict(end=0, skin=ends[5]), dict(end=-1, skin=ends[6])], **kw)
        for z, y0 in ((.085, .398), (-.045, .392)): x0, x1 = .249, .247 - .010 * (.2 - z) / .4; h1 = armY - .001 - .030 * ((z0 - z) / L) ** 1.5; Lk = h1 - y0; turned((sx * x0, y0, z), (sx * x1, h1, z), vase(Lk, .0078, [(.03, .004, .003), (Lk * .5, .005, .0045), (Lk * .5 - .014, .003, .002), (Lk * .5 + .014, .003, .002), (Lk - .028, .004, .003)], [(Lk * .28, .035, .0035), (Lk * .74, .035, .0035)], step=.026), 10, painted(worn=.0))
    # the back: a lower rail, five turned spindles, a crest steamed to a bow
    bow = lambda x: -.022 * (1 - (x / .235) ** 2); xs = np.linspace(-.234, .234, 17); lowY, topY = .555, .985
    P = np.array([PB(lowY) + A(x, 0, bow(x) * .8) for x in xs]); add(seat_(section(P, .018, np.interp(np.abs(xs), [0, .19, .234], [.040, .036, .024]), up=(0, 1, -.23), r=.0045)), painted(lambda q, n: .55 * sm(np.abs(q[..., 0]), .17, .05) * sm(n[..., 2], .1, .8), .04), seed=301, **kw)
    crown = lambda x: .092 + .022 * np.exp(-(x / .10) ** 2) - .020 * np.exp(-((np.abs(x) - .175) / .035) ** 2) - .03 * sm(np.abs(x), .205, .234); P = np.array([PB(topY + (crown(x) - .092) / 2) + A(x, 0, bow(x)) for x in xs]); add(seat_(section(P, .0165, crown(xs), up=(0, 1, -.23), r=.006, n=3)), painted(lambda q, n: 1.15 * sm(n[..., 1], .1, .8) * sm(np.abs(q[..., 0]), .2, .1) + .45 * sm(np.abs(q[..., 0]), .15, .02) * sm(n[..., 2], .3, .9), .05, 1), seed=302, **kw)
    for i, x in enumerate(np.linspace(-.158, .158, 5)):
        a = PB(lowY + .016) + A(x * .97, 0, bow(x) * .8); b = PB(topY - .042) + A(x, 0, bow(x)); Lk = float(np.linalg.norm(b - a)); turned(a, b, vase(Lk, .0072, [(.035, .004, .003), (.052, .006, .0045), (Lk * .5 - .022, .004, .0025), (Lk * .5, .009, .0058), (Lk * .5 + .022, .004, .0025), (Lk - .052, .006, .0045), (Lk - .035, .004, .003)], [(Lk * .27, .05, .0042), (Lk * .73, .05, .0042)], step=.026), 10, painted(lambda q, n: .5 * sm(np.abs(q[..., 1] - .72), .14, .03) * sm(n[..., 2], .2, .9), .03))
    # ---- the seat: ash splint woven over two and under two, let down by years of sitting
    N1, N2 = 25, 24; wd = .0168; sagb = lambda a, b: -.024 * np.maximum(0, 1 - a * a / 1.21) ** .8 * np.maximum(0, 1 - b * b / 1.21) ** .8 * (1 + .25 * b)
    def at(a, b): # a: -1..1 across, b: -1 (back) .. 1 (front)
        t = (b / 1.10 + 1) / 2; x = a * (.230 + (legx(yF) - .230) * t) / 1.10; z = zB + (zF - zB) * t; return np.stack(np.broadcast_arrays(x, yB + (yF - yB) * t + rr + .0012 + sagb(a, b), z), -1)
    broken = {("w", 14): (.05, .46), ("w", 15): (.13, .30), ("w", 9): (-.55, -.38), ("p", 17): (-.10, .42), ("p", 8): (.25, .52)}
    pool = {}
    def splint(s, seedcol=0):
        c, r, h, q = wood(s, scan("rough_wood", .42, s.px), (.30, .19, .085), .72, checks=0, hairs=7, fibre=.75, relief=.45); Q = back_(s.pos); rub = np.exp(-(Q[..., 0] / .15) ** 2 - ((Q[..., 2] + .01) / .14) ** 2); n1 = s.noise(.05, .05, 4, 5); g0 = np.random.default_rng(s.seed).uniform(.66, 1.12); c = c * (g0 * (.8 + .4 * n1))[..., None]; c = c * (1 - .38 * rub)[..., None]; ed = np.minimum(s.U, 1 - s.U) * s.w; c = c * (1 - .55 * sm(ed, .0014, .0002))[..., None]
        r = .62 + .2 * n1 - .24 * rub; o = sm(n1, .62, .8) * .5; c = mixc(c, (.085, .055, .03), o); c = c * (1 - .5 * sm(s.shut, .25, .8))[..., None]; return c, r, h * .8, q
    def ribbon(L, seed, w=wd, curl=.0006):
        L = np.asarray(L, float); d = unit(np.gradient(L, axis=0)); up = np.gradient(d, axis=0); s = unit(np.cross(d, A(0, 1, 0) * np.ones_like(L))); return s
    def strand(kind, i):
        n = (N1 if kind == "p" else N2); m = (N2 if kind == "p" else N1); c = -1 + 2 * (i + .5) / n; cross = -1 + 2 * (np.arange(m) + .5) / m; hgt = lambda j: (.0009 if ((i - j) % 4 < 2) == (kind == "p") else -.0009)
        pts, up = [], []; v = np.concatenate([[-1.10], np.repeat(cross, 2) + np.tile([-.55 / m, .55 / m], m), [1.10]]); H = np.concatenate([[0], np.repeat([hgt(j) for j in range(m)], 2), [0]]); body = at(np.full(len(v), c), v) if kind == "p" else at(v, np.full(len(v), c)); body[:, 1] += H; Lk = body
        def wrap(end): # round the rail and under
            e = body[0 if end < 0 else -1]; d = unit(e - body[2 if end < 0 else -3]) * A(1, 0, 1); d = unit(d); return np.array([e + d * (rr + .0014) * math.sin(q) + A(0, (rr + .0014) * (math.cos(q) - 1), 0) for q in np.linspace(.5, math.pi, 6)])
        full = [wrap(-1)[::-1], body, wrap(1)]; gap = broken.get((kind, i)); w = wd * g.uniform(.93, 1.02); runs = []
        if gap:
            a, b = gap; k1 = v < a; k2 = v > b; p = body[k1]; q = body[k2]; d1 = unit(p[-1] - p[-3]); d2 = unit(q[0] - q[2]); s1, s2 = g.uniform(.02, .05), g.uniform(.015, .04); f = np.linspace(0, 1, 6)[1:, None]; e1 = p[-1] + d1 * s1 * f + A(0, 1, 0) * (.020 * f ** 2 * g.uniform(.4, 1.2)); e2 = q[0] + d2 * s2 * f - A(0, 1, 0) * (.022 * f ** 2) if kind == "p" else q[0] + d2 * s2 * f + A(0, 1, 0) * (.013 * f ** 2); runs = [np.concatenate([full[0], p, e1]), np.concatenate([e2[::-1], q, full[2]])]
        else: runs = [np.concatenate(full)]
        for r_, L in enumerate(runs):
            d = unit(np.gradient(L, axis=0)); side = unit(np.cross(A(0, 0, 1) if kind == "w" else A(1, 0, 0), A(0, 1, 0))); side = A(1, 0, 0) if kind == "p" else A(0, 0, 1); side = unit(side - d * (d @ side)[:, None]); nn = unit(np.cross(d, side)); cen = at(np.array(0.), np.array(0.)) - A(0, .05, 0); nn = nn * np.sign(((L - cen) * nn).sum(1) + 1e-9)[:, None]
            wv = np.full(len(L), w); tw = np.zeros(len(L))
            if gap: 
                far_ = slice(-5, None) if r_ == 0 else slice(0, 5); taper = np.linspace(1, .55, 5); wv[far_] *= taper if r_ == 0 else taper[::-1]
            P = np.stack([L + side * (wv * k)[:, None] + nn * h for k, h in ((-.5, -.0004), (-.22, .0002), (.22, .0002), (.5, -.0004))], 1); key = (kind, i % 7) if not gap else None; like = pool.get(key)
            if like is not None and abs(like.h - float(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1).sum())) > .06: like = None
            p = add(seat_(P), splint, closed=False, seed=400 + len(ALL), like=like, turn=bool(i // 7 % 2), mirror=bool(i % 2), tint=np.ones(3) * g.uniform(.86, 1.08), out=None, px=.8, **kw); W_ = p.P - seat_(cen); 
            if (p.N * W_).sum() < 0: p.N = -p.N; p.flip = not p.flip
            if key and like is None: pool[key] = p
    for i in range(N1): strand("p", i)
    for i in range(N2): strand("w", i)
    # its underside: the same weave, seen dark through the gaps
    a, b = np.linspace(-1, 1, 13), np.linspace(-1, 1, 13); P = np.array([[at(np.array(x), np.array(z)) for x in a] for z in b]); P[..., 1] -= 2 * rr + .004; P[..., 1] -= (P[..., 1] - (yB + yF) / 2) * 0
    def under(s): X, Y = s.U * N1, s.T * N2; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); o = (i - j) % 4 < 2; f = np.where(o, np.abs(X - i - .5), np.abs(Y - j - .5)) * 2; n = np.where(o, s.noise(.1, .002, 3, 1), s.noise(.002, .1, 3, 2)); c = np.array((.17, .105, .05), F32) * (.6 + .8 * n)[..., None] * (1 - .8 * sm(f, .8, 1))[..., None]; return c, np.full(X.shape, .85), (.0008 * (1 - f ** 4)).astype(F32), None
    add(seat_(P), under, closed=False, seed=600, px=.45, out=(0, -1, 0), **kw)
    # ---- the blanket: grey wool with a red and a pale stripe at either end, folded over the crest
    cx, bw = .062, .235; ytop = lambda x: PB(topY)[1] + crown(x) / 2 + (crown(x) - .092) / 2; n = 54; zc = PB(1.03)[2] - .014
    s_ = np.linspace(-1, 1, n); front, rear = .43, .36; path = []; 
    for q in s_: # (down the front it lies on the leaning back; behind it hangs straight)
        if q < -.045: d = (-q - .045) / .955 * front; path.append((zc + .017 + .010 * min(1, d / .03) + .235 * d * .97, 1.045 + .006 - .012 - d * .972))
        elif q > .045: d = (q - .045) / .955 * rear; path.append((zc - .015 - .006 * min(1, d / .03) - .02 * d, 1.045 + .006 - .012 - d))
        else: a = q / .045 * math.pi / 2; path.append((zc + .001 - .019 * math.sin(a), 1.045 - .004 + .016 * math.cos(a)))
    path = np.array(path); d = unit(np.gradient(path, axis=0)); nz = np.stack([-d[:, 1], d[:, 0]], 1); nz = nz * np.sign(((path - A(zc, .8)) * nz).sum(1))[:, None]; T_ = .0165
    sec = [(-.5, -.50), (-.25, -.5), (0, -.5), (.25, -.5), (.47, -.5), (.497, -.42), (.503, -.30), (.496, -.20), (.480, -.165), (.496, -.13), (.504, 0), (.496, .13), (.482, .165), (.498, .20), (.506, .32), (.494, .44), (.47, .5), (.36, .5), (.25, .5), (.12, .5), (0, .5), (-.12, .5), (-.25, .5), (-.36, .5), (-.46, .48), (-.497, .36), (-.51, .12), (-.51, -.12), (-.505, -.34)]
    B = np.zeros((n, len(sec), 3)); f1, f2 = g.uniform(0, 6, 2)
    for i in range(n):
        q = s_[i]; down = abs(q); drop = cl((down - .05) / .95, 0, 1)
        for j, (u, v) in enumerate(sec):
            x = cx + u * bw * (1 + .035 * drop * math.sin(3 * q + 1)) + .012 * drop * (1 if q < 0 else -.5) + .004 * math.sin(q * 9 + f1); fold = (.016 * drop ** 1.2 * math.sin(u * 7.5 + f1 + q * 1.3) + .005 * drop * math.sin(u * 15 + f2 + 2 * q)) + .0025 * math.sin(u * 5 + q * 8); thick = T_ * (1 + .30 * drop + .25 * (abs(u) > .4)) ; puff = -.004 * math.exp(-((drop - .02) / .08) ** 2); hem = (.007 * math.sin(u * 6 + f2) if down > .97 else .0) ; h = v * thick + (max(fold, -.001 - .004 * (q > 0)) if q < 0 else fold) + (thick * .5) + puff * 0
            y = path[i, 1] + (ytop(x) - 1.045); B[i, j] = (x, y + nz[i, 1] * h + hem * (1 if q < 0 else -1) * d[i, 1] * 0 + hem * .6, path[i, 0] + nz[i, 0] * h)
    def wool(s):
        along = s.Y / s.h; X, Y = s.X * 1000, s.Y * 1000; tw = .5 + .5 * np.sin((X + Y) * 2 * math.pi / 2.3 + 1.6 * (s.noise(.012, .012, 2, 3) - .5)); th = .5 + .5 * np.sin(Y * 2 * math.pi / 1.15); n1, n2, fz = s.noise(.09, .09, 4, 5), s.noise(.006, .006, 3, 6), s.noise(.0016, .0016, 2, 7); base = np.array((.205, .195, .175), F32) * (.82 + .36 * n1)[..., None]; fleck = sm(s.noise(.0026, .0022, 1, 8), .70, .8); base = mixc(base, (.075, .068, .06), fleck * .5); d = np.minimum(s.Y, s.h - s.Y); w = .0012 * (s.noise(.01, .01, 2, 9) - .5)
        def band(a, b): return sm(d + w, a - .0006, a + .0006) * sm(d + w, b + .0006, b - .0006)
        for a, b, col in ((.055, .095, (.225, .042, .03)), (.103, .109, (.36, .32, .25)), (.117, .123, (.225, .042, .03)), (.0, .012, (.12, .11, .1))): base = mixc(base, col, band(a, b) * .92)
        c = base * (.60 + .34 * tw + .16 * th + .34 * (fz - .5) + .2 * (n2 - .5))[..., None]; pill = sm(s.noise(.0055, .0055, 1, 12), .80, .87); c = c * (1 + .28 * pill)[..., None]; hole = s.far(.63, s.h * .19); e = np.hypot(hole[0], hole[1] * .8) + .003 * (n2 - .5); c = c * (1 - .88 * sm(e, .0065, .005))[..., None]; c = c * (1 + .25 * np.exp(-((e - .0075) / .0015) ** 2))[..., None]
        st = np.zeros_like(d); k = (s.X * 1000 / 9.0) % 1; st = sm(np.abs(k - .5), .10, .05) * sm(d, .0085, .0075) + np.exp(-((d - .008) / .0009) ** 2); c = mixc(c, (.30, .26, .19), cl(st, 0, 1) * .8) # (stitched round its hem)
        damp = sm(d, .03, .0) * .3; c = c * (1 - damp)[..., None]; c = mixc(c, (.2, .17, .13), cl(s.nor[..., 1], 0, 1) * .25 * n1); c = c * (1 - .55 * sm(s.dip + s.shut * .5, .5, 1.2))[..., None]
        return c, np.full(c.shape[:2], .96), (.00035 * tw + .0002 * fz + .0005 * pill + .0010 * n2 + .0006 * cl(st, 0, 1) + .0022 * n1).astype(F32), None
    p = add(seat_(B), wool, seed=700, px=.66, zone=-1, caps=None, **kw)
    # (its two hems, closed)
    for e in (0, -1): r = p.P[e][:-1]; c_ = r.mean(0); r2 = c_ + (r - c_) * .02; add(np.stack([r, r2]) if e == 0 else np.stack([r2, r]), wool, seed=701 + e, px=.5, zone=-1, out=(0, -1, 0), closed=True, **kw)

# ---- to the page ---------------------------------------------------------------
def dress(name):
    """What the baked sheet looks like, for a quick picture."""
    m = bpy.data.materials.get(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); im = t.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(f"{K.OUT}/{name}.png"); im.image.alpha_mode = "CHANNEL_PACKED"; nn = t.nodes.new("ShaderNodeTexImage"); nn.image = bpy.data.images.load(f"{K.OUT}/{name}-n.png"); nn.image.colorspace_settings.name = "Non-Color"; nm = t.nodes.new("ShaderNodeNormalMap"); at = t.nodes.new("ShaderNodeVertexColor"); at.layer_name = "Col"; mx = t.nodes.new("ShaderNodeVectorMath"); mx.operation = "MULTIPLY"; sc = t.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 1.6; b = t.nodes.new("ShaderNodeBsdfPrincipled"); o = t.nodes.new("ShaderNodeOutputMaterial"); L = t.links.new
    L(im.outputs[0], mx.inputs[0]); L(at.outputs[0], mx.inputs[1]); L(mx.outputs[0], sc.inputs[0]); L(sc.outputs[0], b.inputs["Base Color"]); L(im.outputs[1], b.inputs["Roughness"]); L(nn.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"]); L(b.outputs[0], o.inputs[0])
def view(path, views, size=(560, 840), lens=50):
    """Several views in warm lamplight on one picture. Views: (eye, at) in the page's metres."""
    s = K.C.scene; T = lambda p: Vector((p[0], -p[2], p[1])); l = bpy.data.objects.new("bulb", bpy.data.lights.new("bulb", "POINT")); l.data.energy = 55; l.data.shadow_soft_size = .04; l.data.color = (1, .78, .55); l.location = T((0, 2.2, -.9)); s.collection.objects.link(l); l2 = bpy.data.objects.new("sky", bpy.data.lights.new("sky", "SUN")); l2.data.energy = 1.6; l2.data.angle = .6; l2.data.color = (.8, .9, 1); l2.rotation_euler = Vector((-.5, -1, 1.0)).to_track_quat("Z", "Y").to_euler(); s.collection.objects.link(l2); s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (.16, .17, .19, 1); s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = 24; s.cycles.use_denoising = False; fs = []
    for i, (e, a, *z) in enumerate(views): cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.clip_start = .02; cam.data.lens = z[0] if z else lens; cam.location = T(e); cam.rotation_euler = (T(a) - T(e)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(cam); s.camera = cam; f = f"{path}-{i}.png"; s.render.filepath = f; bpy.ops.render.render(write_still=True); fs.append(f)
    I_ = [Image.open(f).convert("RGB") for f in fs]; o = Image.new("RGB", (sum(i.width for i in I_), I_[0].height)); x = 0
    for i in I_: o.paste(i, (x, 0)); x += i.width
    o.save(path + ".jpg", quality=90)
SHEETS = {"chair": ("porch-chair", 4096, 2150, (4096, 2048, 1024))} # name, dots, dots a metre, packed: computer, phone, the phone's relief
BUILD = {"chair": lambda: chair()}
GROUND = [(np.array([(-9, .049, -2.2), (9, .049, -2.2), (9, .049, -.38), (-9, .049, -.38)], float), [(0, 1, 2, 3)]), (np.array([(-4.4, 0, -2.18), (4.4, 0, -2.18), (4.4, 3.2, -2.18), (-4.4, 3.2, -2.18)], float), [(0, 1, 2, 3)]), (np.array([(-4.7, 2.75, -2.2), (4.7, 2.75, -2.2), (4.7, 2.45, -.15), (-4.7, 2.45, -.15)], float), [(0, 1, 2, 3)])]
if __name__ == "__main__":
    import time; t0 = time.time(); K.start(16); ship = "ship" in sys.argv; what = [k for k in SHEETS if k in sys.argv or ship]; tick = lambda w: print(w, round(time.time() - t0), "s", flush=True); small = float(os.environ.get("SMALL", 1))
    for k in what: BUILD[k]()
    real = [p for p in ALL if p.group != "none"]; tick(f"built {len(real)} pieces {sum(p.tris() for p in real)} triangles"); shade(real, GROUND, rays=14); tick("shade")
    for k in what: name, N, px, _ = SHEETS[k]; (place if ship else paint)([p for p in ALL if p.sheet == k], name, int(N * small), px * small, max(3, int(5 * small)))
    tick("painted"); objs = [solid([p for p in real if p.sheet == k and p.group == g], g if g != "still" else k, SHEETS[k][0], int(SHEETS[k][1] * small)) for k in what for g in sorted({p.group for p in real if p.sheet == k})]
    if "save" in sys.argv: K.packs({SHEETS[k][0]: SHEETS[k][3] for k in what}, big=(150, 150), small=(110, 120)); tick("packed")
    if ship: K.savetoned("porch", objs, "pack.mjs", os.environ.get("SHARE", ".6"), ".0006")
    if "look" in sys.argv:
        for k in what: dress(SHEETS[k][0])
        K.mesh("deck", [(-9, 2.2, .049), (9, 2.2, .049), (9, .38, .049), (-9, .38, .049)], [(0, 1, 2, 3)]) if "wood" not in what else None
        view(f"{K.OUT}/look-{what[0]}", eval(os.environ["VIEWS"]) if "VIEWS" in os.environ else [((-1.2, 1.5, .1), (-2.35, .6, -1.5)), ((-3.6, 1.35, -.2), (-2.35, .6, -1.5)), ((-1.75, .95, -.75), (-2.3, .5, -1.45))]); tick("look")
