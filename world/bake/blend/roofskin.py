# The three sheets the roof, the porch and the chimney wear, put together from
# scans (Poly Haven, CC0): timber (peeled logs with their drying cracks, sawn
# ends, planks, boards), steel (split shakes, old tin, moss, folded trims), stone. Every
# piece has its own strip, so roof.py can lay it on without a seam; the cracks
# and knots are the same numbers there, cut into the shape as well.
#   python roofskin.py [timber steel stone]
import os, sys, math
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None

# ---- where everything lies: metres on the timber sheet, 4096 dots for 6.8 m ----
TS = 6.8; M = .012
BIG = [(i * .762 + M, M, .75, 3.5) for i in range(5)]; SMALL = [(3.82 + i * .342 + M, M, .33, 3.5) for i in range(5)]; BOARD = [(5.545 + i * .206 + M, M, .195, 3.5) for i in range(6)]
DECK = [(i * .166 + M, 3.54, .152, 1.86) for i in range(26)]; SIDING = [(4.33 + i * .206 + M, 3.54, .195, 1.86) for i in range(11)]
ENDS = [(i * .37 + M, 5.44, .35, .35) for i in range(18)]; STUB = [(i * .762 + M, 5.83, .75, .94) for i in range(8)]
# ... and dots on the second sheet, 800 for a metre: the shakes' faces, 9 across and 5 down, then a strip of other things
FW, FH = 168, 341; TIN, MOSS, LITTER = (4, 1710, 690, 330), (704, 1710, 400, 330), (1112, 1710, 396, 330)
def crack(k, n=1.0):
    """Log strip k's long check: round (0..1), half width and depth (metres) along t (0..1)."""
    r = np.random.default_rng(900 + k); c0, ph, a, b = r.uniform(.2, .8), r.uniform(0, 6, 4), r.uniform(.0, .16), r.uniform(.72, 1.0)
    def f(t):
        t = np.asarray(t, float); c = c0 + .035 * np.sin(t * 5 + ph[0]) + .012 * np.sin(t * 17 + ph[1]) + .004 * np.sin(t * 61 + ph[2]); w = np.clip(np.minimum((t - a) / .18, (b - t) / .22), 0, 1) ** .7 * (.75 + .25 * np.sin(t * 23 + ph[3])); return c, .0052 * w * n, .021 * w * n
    return f
def knots(k, big=True):
    r = np.random.default_rng(500 + k); return [(r.uniform(0, 1), r.uniform(.04, .97), r.uniform(.016, .036) * (1 if big else .55)) for _ in range(9 if big else 8)]

if __name__ == "__main__":
    import kit as K; from kit import OUT
    RN = np.random.default_rng(4)
    def noise(h, w, cy, cx, octs=4, seed=0, rough=.55):
        r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); a = 1; s = 0
        for i in range(octs):
            ny, nx = max(2, int(cy * 2 ** i)) + 3, max(2, int(cx * 2 ** i)) + 3
            if ny > h * 1.5 or nx > w * 1.5: break
            o += a * np.asarray(Image.fromarray(r.random((ny, nx)).astype(np.float32)).resize((w, h), Image.BICUBIC)); s += a; a *= rough
        return o / s
    sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    lin = lambda a: np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)
    got = {}
    def scan(name, size, px, res="4k"):
        """-> colour (linear), rough, slopes at px dots a metre; size: the scan's width in metres."""
        key = (name, px)
        if key in got: return got[key]
        K.scan(name, res); f = lambda k: f"{K.DL}/{name}-{k}-{res}.jpg"; n = int(round(size * px)); im = lambda k, m: np.asarray(Image.open(f(k)).convert(m).resize((n, n), Image.LANCZOS), np.float32) / 255
        c = lin(im("c", "RGB")).astype(np.float32); r = im("r", "L") if os.path.exists(f("r")) else np.full((n, n), .8, np.float32); q = im("n", "RGB") * 2 - 1; z = np.clip(q[..., 2], .3, 1); got[key] = (c, r, np.dstack([q[..., 0] / z, q[..., 1] / z])); return got[key]
    def cut(S, h, w, seed):
        """A piece h x w dots from anywhere in a scan (which repeats)."""
        r = np.random.default_rng(seed); n = S[0].shape[0]; y, x = r.integers(n, size=2); iy = (np.arange(h) + y) % n; ix = (np.arange(w) + x) % n; return [a[np.ix_(iy, ix)].copy() for a in S]
    def slopes(H, px): gy, gx = np.gradient(H); return np.dstack([-gx * px, gy * px])
    class Sheet:
        def __init__(s, n): s.n = n; s.c = np.full((n, n, 3), .12, np.float32); s.r = np.full((n, n), .85, np.float32); s.s = np.zeros((n, n, 2), np.float32)
        def put(s, y, x, c, r, q):
            y, x = int(y), int(x); h, w = c.shape[:2]; h = min(h, s.n - y); w = min(w, s.n - x); s.c[y:y + h, x:x + w] = c[:h, :w]; s.r[y:y + h, x:x + w] = r[:h, :w]; s.s[y:y + h, x:x + w] = q[:h, :w]
        def save(s, name):
            u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); n = np.dstack([s.s, np.ones((s.n, s.n), np.float32)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
            Image.fromarray(u8(np.dstack([srgb(np.clip(s.c, .004, .9)), s.r]))).save(f"{OUT}/{name}.png", compress_level=1); Image.fromarray(u8(n * .5 + .5)).save(f"{OUT}/{name}-n.png", compress_level=1); print(name, "mean", srgb(s.c.mean((0, 1))).round(2), flush=True)

    def timber(N=4096):
        px = N / TS; S = Sheet(N); P = int(.010 * px)
        rough = scan("rough_wood", 1.3, px); brown = scan("wood_trunk_wall", 2.0, px); old = scan("old_planks_02", 2.0, px); grey = scan("wood_planks_grey", 2.0, px)
        tone = lambda c, t, k: c * (1 - k) + (c.mean(2, keepdims=True) / max(c.mean(), 1e-4)) * np.array(t, np.float32) * k
        def log(rect, k, big, n):
            x, y, w, h = rect; W, H = int(w * px), int(h * px); f = .16 # (its two edges are one place: faded into each other)
            q = cut(rough, H, int(W * (1 + f)), 40 + k); a = np.clip(np.arange(W) / (f * W), 0, 1)[None, :, None]; ex = lambda A: A if A.ndim == 3 else A[..., None]
            q = [ex(A)[:, :W] * a + np.concatenate([ex(A)[:, W:], ex(A)[:, :W]], 1)[:, :W] * (1 - a) for A in q]
            c, r, s = q[0], q[1][..., 0], q[2]; u = (np.arange(W) + .5) / W; t = (np.arange(H) + .5) / H; U, T = np.meshgrid(u, t)
            wrap = lambda cy, cx, o, sd: (lambda A: A[:, :W] * a[..., 0] + np.concatenate([A[:, W:], A], 1)[:, :W] * (1 - a[..., 0]))(noise(H, int(W * (1 + f)), cy, cx, o, sd))
            big_, fib, mid = wrap(1 + .8 * h, 2, 4, k), wrap(5, 26, 3, k + 60), wrap(h / .12, w / .12, 3, k + 90)
            # silver where the weather reached, honey and brown where it did not
            warm = tone(c, (.235, .135, .068), .72); silver = tone(c, (.27, .235, .195), .55); m = (.12 + .8 * sm(big_ + .3 * (fib - .5), .3, .7))[..., None]; c = warm * (1 - m) + silver * m
            c *= (.72 + .56 * fib)[..., None]; ht = .0016 * fib + .0011 * mid
            # adze and drawknife: shallow facets
            fc = np.random.default_rng(k + 7); 
            for _ in range(int(26 * h * (1 if big else .6))):
                cu, ct, lu, lt = fc.uniform(0, 1), fc.uniform(0, 1), fc.uniform(.02, .05) / w, fc.uniform(.06, .16) / h; du = (U - cu + .5) % 1 - .5; d = (du / lu) ** 2 + ((T - ct) / lt) ** 2; g = np.clip(1 - d, 0, 1); ht -= .0012 * g; c *= (1 + .13 * np.minimum(g * 3, 1) * fc.uniform(-.6, 1))[..., None]
            for ku, kt, kr in knots(k, big): # knots, the grain bowed round them
                du = ((U - ku + .5) % 1 - .5) * w; dt = (T - kt) * h; d = np.hypot(du, dt * .72) / kr; ring = .5 + .5 * np.cos(d * 19 + 3 * mid); inn = sm(d, 1.12, .8); halo = sm(d, 2.6, .9); c *= (1 - .3 * halo)[..., None]; c = c * (1 - inn[..., None]) + (np.array([.105, .058, .031]) * (.8 + .35 * ring)[..., None]) * inn[..., None]; ht += .0024 * halo + .0008 * ring * inn - .0035 * sm(d, .3, .1)
            fr = np.random.default_rng(k + 70); dark = np.zeros((H, W), np.float32); deep = np.zeros((H, W), np.float32) # drying cracks: the long one, and hairs
            cc, cw, cd = crack(k, n)(t); L = [(cc, cw + 1e-6, 1.0)]
            for _ in range(int((15 if big else 8) * h / 3.5) + 3):
                c0, t0, l = fr.uniform(0, 1), fr.uniform(0, 1), fr.uniform(.05, .2) * (3.5 / h if h < 2 else 1); ww = np.clip(1 - np.abs((t - t0) / l), 0, 1) ** .6; L.append((c0 + .01 * np.sin(t * 9 + c0 * 9) + .003 * np.sin(t * 70 * h / 3.5 + c0 * 30), fr.uniform(.0007, .0021) * ww + 1e-6, .8))
            for cu, cw, kk in L: d = np.abs((U - cu[:, None] + .5) % 1 - .5) * w; e = d / cw[:, None]; on = np.minimum(cw[:, None] / .0008, 1); g = sm(e, 1.25, .55) * on * kk; dark = np.maximum(dark, g); deep = np.maximum(deep, sm(e, 1.5, .2) * on * np.minimum(cw[:, None] * 1.6, .006)); c *= (1 - .22 * sm(d, .014, 0) * on * kk)[..., None]
            c = c * (1 - .86 * dark[..., None]); ht = ht - deep; S.put(y * px, x * px, c, np.clip(.7 + .25 * r - .1 * (1 - big_), 0, 1), s * .8 + slopes(ht, px))
        for i, q in enumerate(BIG): log(q, i, True, 1.0)
        for i, q in enumerate(SMALL): log(q, 10 + i, False, .5)
        for i, q in enumerate(STUB): log(q, 20 + i, True, .9)
        def plank(rect, k, src, warm, nails, edge=.2):
            x, y, w, h = rect; W, H = int(w * px), int(h * px); c, r, s = cut(src, H, W, 300 + k); u = (np.arange(W) + .5) / px; t = (np.arange(H) + .5) / px; U, T = np.meshgrid(u, t); fib = noise(H, W, h * 1.6, w / .006, 3, k + 11); blot = noise(H, W, h * 4, 2, 4, k + 31)
            c = tone(c, warm, .7) * (.62 + .5 * fib + .3 * blot)[..., None]; ht = .0014 * fib; rr = np.random.default_rng(k); e = np.minimum(U, w - U); c *= (1 - edge * sm(e, .012, .001))[..., None]
            for _ in range(rr.integers(1, 4)): # knots
                ku, kt, kr = rr.uniform(.02, w - .02), rr.uniform(0, h), rr.uniform(.007, .017); d = np.hypot(U - ku, (T - kt) * .7) / kr; inn = sm(d, 1.1, .8)[..., None]; c = c * (1 - .28 * sm(d, 3, 1))[..., None]; c = c * (1 - inn) + np.array([.09, .043, .02]) * (.6 + .5 * np.cos(d * 13))[..., None] * inn; ht += .001 * sm(d, 2, .8)
            for _ in range(rr.integers(3, 7)): # splits, most from an end
                c0, end, l = rr.uniform(.01, w - .01), rr.integers(3), rr.uniform(.12, .6); tt = t if end == 0 else h - t if end == 1 else np.abs(t - rr.uniform(.3, h - .3)); ww = rr.uniform(.0008, .0022) * np.clip(1 - tt / l, 0, 1) ** .7 + 1e-6; d = np.abs(U - c0 - .004 * np.sin(t * 7 + k)[:, None] - .0012 * np.sin(t * 60 + k)[:, None]); g = sm(d / ww[:, None], 1.3, .5) * np.minimum(ww[:, None] / .0008, 1); c *= (1 - .85 * g)[..., None]; ht -= .003 * g
            for nt in nails:
                for nu in (.032 + rr.uniform(-.006, .006), w - .032 + rr.uniform(-.006, .006)):
                    nn = nt + rr.uniform(-.012, .012); d = np.hypot(U - nu, T - nn); st = sm(np.hypot((U - nu) * 1.6, (T - nn) * .55), .032, .004) * .7; c = c * (1 - st[..., None] * np.array([.55, .68, .75])); hd = sm(d, .0056, .0042)[..., None]; c = c * (1 - hd) + np.array([.075, .045, .032]) * hd; ht += .001 * hd[..., 0] - .0016 * (sm(d, .010, .006) - hd[..., 0])
            S.put(y * px, x * px, c, np.clip(.72 + .2 * r, 0, 1), s * .7 + slopes(ht, px))
        for i, q in enumerate(BOARD): plank(q, i, [old, brown][i % 2], (.21, .122, .066), [.0], .35)
        for i, q in enumerate(DECK): plank(q, 40 + i, [rough, old, grey][i % 3], (.215, .178, .138), [.09, .93, 1.77], .45)
        for i, q in enumerate(SIDING): plank(q, 80 + i, [rough, brown, old][i % 3], (.185, .128, .083), [.06, .93, 1.8], .35)
        for i, (x, y, w, h) in enumerate(ENDS): # sawn ends: rings, checks from the heart out, the saw's scratches
            W = int(w * px); u = (np.arange(W) + .5) / W * 2 - 1; X, Y = np.meshgrid(u, u); rr = np.random.default_rng(i); ox, oy = rr.uniform(-.13, .13, 2); d = np.hypot(X - ox, Y - oy); a = np.arctan2(Y - oy, X - ox); n1 = noise(W, W, 5, 5, 4, i + 200); d2 = d * (1 + .07 * np.sin(a * 2 + i) + .04 * np.sin(a * 5 + 2 * i)) + .05 * n1
            ring = .5 + .5 * np.cos(d2 * rr.uniform(70, 110) + 6 * np.sin(d2 * 9)); c = np.array([.25, .185, .125]) * (.62 + .42 * ring + .45 * (n1 - .5))[..., None]; c *= (1 - .35 * sm(np.hypot(X, Y), .8, 1.0))[..., None]; g = np.zeros((W, W))
            for _ in range(rr.integers(4, 9)): a0 = rr.uniform(-3.14, 3.14); l = rr.uniform(.35, 1.1); dd = np.abs((a - a0 - .1 * np.sin(d * 7) + math.pi) % (2 * math.pi) - math.pi) * d; g = np.maximum(g, sm(dd, .02 * d + .004, .002) * sm(d, l, l - .3))
            sc = noise(W, W, 60, 3, 2, i + 260); c = c * (1 - .8 * g[..., None]) * (.86 + .28 * sc)[..., None]; S.put(y * px, x * px, c, np.full((W, W), .86), slopes(.0007 * ring + .0008 * sc - .004 * g, px))
        S.save("roof-timber")

    def steel(N=2048):
        """The shakes' faces (roof.py FW, FH), old tin, moss, litter; on the right the folded trims."""
        S = Sheet(N); A = scan("rusty_metal_sheet", 2.0, 420); B = scan("rusty_metal_04", 1.6, 420); lum = lambda c: c.mean(2) / c.mean(); PX = 800
        rough, grey, old = scan("rough_wood", 1.3, PX), scan("wood_planks_grey", 2.0, PX), scan("old_planks_02", 2.0, PX)
        def shake(k, kind):
            H, W = FH, FW; c, r, s = cut([rough, grey, old][[0, 0, 1, 0, 2][k % 5]], H, W, 1300 + k); rr = np.random.default_rng(1300 + k); u, t = (np.arange(W) + .5) / W, (np.arange(H) + .5) / H; U, T = np.meshgrid(u, t)
            bend = .05 * np.sin(T * rr.uniform(2, 5) + rr.uniform(0, 6)) * rr.uniform(-1, 1) # split along the grain, so it wanders
            f1, f2, mid, blot = noise(H, W, 2.2, 30, 3, k + 1400), noise(H, W, 1.5, 9, 3, k + 1450), noise(H, W, 7, 5, 4, k + 1500), noise(H, W, 3, 2, 4, k + 1550)
            sh = (np.arange(W)[None, :] + (bend * W).astype(int)) % W; f1, f2 = np.take_along_axis(f1, sh, 1), np.take_along_axis(f2, sh, 1); ridges = np.abs(((f2 * 5) % 1) - .5) * 2
            tint = dict(silver=(.335, .325, .31), black=(.085, .08, .072), brown=(.20, .125, .075), rot=(.15, .125, .09), pale=(.47, .34, .21))[kind]; tint = np.array(tint) * (1 + rr.normal(0, .022, 3) + rr.normal(0, .10)); c = (lum(c)[..., None] ** .8) * tint * (.45 + .62 * f1 + .30 * ridges + .42 * (blot - .2))[..., None]; ht = .0012 * f1 + .0016 * ridges + .0008 * mid
            if kind in ("silver", "brown"): m = sm(blot + .25 * (T - .5), .52, .8)[..., None] * .55; c = c * (1 - m) + np.array([.20, .13, .08]) * lum(c)[..., None] * m
            wet = sm(T, .55, .98) * sm(mid + .25 * T, .45, .8); c *= (1 - (.62 if kind != "pale" else .25) * wet)[..., None] # the end drinks
            c *= (1 - .35 * sm(np.minimum(U, 1 - U), .06, 0))[..., None]
            for _ in range(rr.integers(3, 8) if kind != "pale" else 2): # checks, from the butt up
                c0, l, w0 = rr.uniform(.06, .94), rr.uniform(.12, .85), rr.uniform(.006, .017); d = np.abs(U + bend - c0 - .012 * np.sin(T * 9 + c0 * 40)); ww = w0 * np.clip(1 - (1 - t) / l, 0, 1)[:, None] ** .8 + 1e-6; g = sm(d / ww, 1.3, .5) * np.minimum(ww / .004, 1); c *= (1 - .88 * g)[..., None]; ht -= .005 * g
            if rr.random() < .4: ku, kt, kr = rr.uniform(.2, .8), rr.uniform(.2, .8), rr.uniform(.04, .08); d = np.hypot(U - ku, (T - kt) * H / W * .7) / kr; q = sm(d, 1.1, .8)[..., None]; c *= (1 - .35 * sm(d, 2.6, 1))[..., None]; c = c * (1 - q) + np.array([.09, .055, .035]) * (.7 + .4 * np.cos(d * 12))[..., None] * q; ht += .002 * sm(d, 2, .8)
            if kind != "pale": # lichen in rosettes, algae and moss working up from the end
                for _ in range(rr.integers(0, 5 if kind != "black" else 2)):
                    ku, kt, kr = rr.uniform(0, 1), rr.uniform(.1, .95), rr.uniform(.05, .17); a = np.arctan2((T - kt) * H / W, U - ku); d = np.hypot(U - ku, (T - kt) * H / W) / kr * (1 + .07 * np.sin(a * 3 + k) + .05 * np.sin(a * 13 + 2 * k)) + 1.5 * (noise(H, W, 30, 15, 3, k + 1590) - .5) + .5 * (mid - .5); q = (sm(d, 1.0, .82) * (1 - .45 * sm(d, .55, .15)))[..., None] * .85; c = c * (1 - q) + np.array([[.36, .39, .30], [.44, .43, .33], [.40, .30, .09]][rr.choice(3, p=[.5, .35, .15])]) * (.75 + .5 * noise(H, W, 40, 20, 2, k + 1600))[..., None] * q; ht += .0014 * q[..., 0]
                fz = noise(H, W, 60, 30, 3, k + 1650); q = sm(blot * .7 + .5 * T + .25 * fz, *((.62, .82) if kind == "rot" else ((.80, .98), (.92, 1.08), (1.05, 1.2))[k % 3]))[..., None] * .9; c = c * (1 - q) + np.array([.085, .12, .032]) * (.35 + 1.3 * fz)[..., None] * q; ht += .004 * fz * q[..., 0]
            e = sm(T, .955, .965)[..., None]; c = c * (1 - e) + np.array(tint) * .42 * (.5 + f1 * .9)[..., None] * e # the end itself
            S.put(k // 9 * H, k % 9 * W, c, np.clip(.80 + .18 * r - .22 * wet, 0, 1), s * .5 + slopes(ht, PX) * .8)
        for k in range(45): shake(k, "silver" if k < 18 else "black" if k < 27 else "brown" if k < 35 else "rot" if k < 41 else "pale")
        x, y, W, H = TIN; W += 8; H += 10; c2, r2, s2 = cut(B, H, W, 1700); u, t = np.linspace(0, 1, W)[None, :], np.linspace(0, 1, H)[:, None]; big, run, fine = noise(H, W, 4, 6, 5, 1701), noise(H, W, 2, 40, 3, 1702), noise(H, W, 60, 120, 3, 1703)
        zinc = np.array([.20, .205, .20]) * (.65 + .7 * big)[..., None]; rust = c2 / c2.mean() * np.array([.25, .092, .034]); m = sm(.6 * big + .45 * run + .15 * fine + .22 * np.exp(-np.minimum(t, 1 - t) / .06) + .12 * np.exp(-np.minimum(u, 1 - u) / .03), .47, .66)[..., None]; dk = sm(noise(H, W, 5, 9, 4, 1704), .62, .75)[..., None] * m; c = zinc * (1 - m) + rust * m; c = c * (1 - .65 * dk); S.put(y - 2, x - 4, c, .5 + .4 * m[..., 0], s2 * m * .7 + slopes(.001 * fine + .0008 * m[..., 0], 420))
        x, y, W, H = MOSS; W += 6; H += 10; tuft, fz, big = noise(H, W, 16, 20, 2, 1710), noise(H, W, 70, 85, 2, 1711), noise(H, W, 4, 5, 3, 1712); c = (np.array([.105, .150, .034]) * (1 - big[..., None]) + np.array([.21, .20, .055]) * big[..., None]) * (.04 + 1.5 * sm(fz, .22, .8) * (.35 + tuft) + .25 * tuft)[..., None] * 1.32; S.put(y - 2, x - 2, c, np.full((H, W), .97), slopes(.012 * tuft + .0075 * fz, PX))
        x, y, W, H = LITTER; W += 6; H += 10; c = np.array([.055, .038, .024]) * (.6 + .8 * noise(H, W, 40, 50, 3, 1720))[..., None]; ht = np.zeros((H, W), np.float32); im = Image.new("F", (W * 2, H * 2), 0); from PIL import ImageDraw; d = ImageDraw.Draw(im); lay = [np.zeros((H, W))] * 3; rr = np.random.default_rng(5)
        for q in range(3): # fir needles, a hand deep, lying every way
            im = Image.new("L", (W * 2, H * 2), 0); d = ImageDraw.Draw(im)
            for _ in range(1500): a, px_, py_, l = rr.uniform(0, 3.14), rr.uniform(0, W * 2), rr.uniform(0, H * 2), rr.uniform(18, 40); d.line((px_, py_, px_ + l * math.cos(a), py_ + l * math.sin(a)), fill=int(rr.uniform(120, 255)), width=2)
            g = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255; c = c * (1 - np.minimum(g * 1.4, 1)[..., None] * .55); c = c * (1 - g[..., None]) + np.array([(.20, .11, .05), (.27, .155, .07), (.32, .21, .105)][q]) * g[..., None]; ht = np.maximum(ht, g * (.0006 + .0005 * q))
        S.put(y - 2, x - 2, c, np.full((H, W), .92), slopes(ht, PX) * .7)
        def sheet(x, w, k, lap, foot, base, rust=1.0):
            H = N; c, r, s = cut(A, H, w, 600 + k); c2, r2, s2 = cut(B, H, w, 640 + k); u = np.linspace(0, 1, w)[None, :]; t = np.linspace(0, 1, H)[:, None]; big, run, fine = noise(H, w, 14, 1.5, 4, k), noise(H, w, 5, 16, 3, k + 20), noise(H, w, 260, 28, 2, k + 40)
            col = np.array(base) * (.6 + .4 * lum(c))[..., None] * (.68 + .4 * big + .26 * run)[..., None]; col = col * .72 + c * .2 * (np.array(base).mean() / c.mean()) # (chalked and washed)
            v = .62 * big + .36 * run + .16 * fine - .1; near = np.zeros((H, w)) # where it rusts: at the laps, along the foot, weeping down from them
            for q, k2 in ((lap, .55), (foot, .6)):
                if q is not None: d = t - q; near = np.maximum(near, k2 * np.where(d < 0, np.exp(d / .004), np.exp(-d / (.016 + .06 * sm(run, .45, .8)))))
            edge = np.minimum(u, 1 - u); near = near + .16 * sm(edge, .05, 0); m = sm(v * rust + near, .74, .86)[..., None]; st = sm(v * rust + near, .5, .8)[..., None]
            col = col * (1 - .6 * st * np.array([.25, .62, .85])); rc = c2 * np.array([.95, .8, .72]) * .85; col = col * (1 - m) + rc * m; ht = -.0009 * m[..., 0] + .0006 * fine
            if lap is not None: ln = np.abs(t - lap); col = col * (1 - .55 * sm(ln, .0016, .0004))[..., None]
            S.put(0, x, col, np.clip(.46 + .16 * big + .36 * m[..., 0], 0, 1), s * .35 + s2 * m * .7 + slopes(ht, 420) * .8)
        sheet(1512, 170, 10, None, None, (.2, .205, .205), .95); sheet(1682, 126, 11, None, None, (.17, .175, .18), .8); sheet(1808, 126, 12, None, None, (.128, .142, .134), 1.05); sheet(1934, 114, 13, None, None, (.07, .06, .052), 1.35); S.save("roof-steel")

    def stone(N=2048):
        S = Sheet(N); h = N // 2
        for i, (nm, size, t, k, g) in enumerate((("rock_boulder_dry", 1.6, (.3, .275, .24), .35, 1.0), ("rock_face_03", 1.7, (.27, .23, .19), .6, 1.0), ("rock_surface", 1.5, (.25, .245, .235), .75, 1.2), ("plastered_stone_wall", 1.5, (.27, .25, .22), .85, 1.6))):
            c, r, s = cut(scan(nm, size, h), h, h, 700 + i); c = c * (.27 / c.mean()); c = c * (1 - k) + (c.mean(2, keepdims=True) / c.mean()) * np.array(t) * k; f, q = noise(h, h, 9, 9, 5, 710 + i), noise(h, h, 90, 90, 3, 730 + i); lich = sm(noise(h, h, 12, 12, 5, 720 + i), .6, .7)[..., None] * .5 * (i < 3); c = c * (.72 + .56 * f)[..., None]; c = c * (1 - lich) + np.array([.27, .28, .2]) * lich
            S.put(i // 2 * h, i % 2 * h, c, np.clip(.72 + .25 * r, 0, 1), s * g + slopes(.004 * f + .0016 * q, h))
        S.save("roof-stone")
    for w in sys.argv[1:] or ["timber", "steel", "stone"] if "again" not in sys.argv else []: {"timber": timber, "steel": steel, "stone": stone}[w]()
    # -> textures/built: colour and relief each at its own size, the phone's with a 1
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    def pack(name, tail, tag, z, q):
        im = Image.open(f"{OUT}/{name}{tail}.png"); f = f"{OUT}/{name}{tail}{tag}-{z}.png"; Image.merge(im.mode, [c.resize((z, z), Image.LANCZOS) for c in im.split()]).save(f, compress_level=1); o = f"{K.WORLD}/textures/built/{name}{tail}{tag}.ktx2"; B = os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu"
        p = subprocess.run([B, "-ktx2", "-mipmap", "-comp_level", "2", "-q", str(q), "-output_file", o, *(["-linear", "-separate_rg_to_color_alpha"] if tail else ["-mip_srgb"]), "-file", f], capture_output=True, text=True); print(os.path.basename(o), os.path.getsize(o) >> 10 if p.returncode == 0 else "FAILED " + p.stdout[-300:], "KB", flush=True)
    J = {"timber": ((4096, 50), (2048, 180), (2048, 100), (1536, 70)), "steel": ((2048, 80), (1024, 180), (1024, 130), (1024, 80)), "stone": ((2048, 80), (1024, 160), (1024, 130), (512, 200))}
    with ThreadPoolExecutor(4) as T: list(T.map(lambda a: pack(*a), [(f"roof-{w}", tail, tag, *J[w][i]) for w in J if w in sys.argv or not {*J} & {*sys.argv} for i, (tail, tag) in enumerate((("", ""), ("-n", ""), ("", "1"), ("-n", "1")))]))
