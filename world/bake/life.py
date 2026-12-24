# The skins of what lives round the cabin (life.js): a great horned owl's
# feathers, its spread wing and its face, a rainbow trout's side, a loon's back
# and neck; laid feather by feather on one sheet -> textures/life/life.ktx2 (a:
# the wing's and the tail's outline) and life-n.ktx2 (which way each lies).
# python3 life.py outdir; then basisu as in fallen.py (life-n: -linear instead)
import sys, math
import numpy as np
from PIL import Image
from scipy import ndimage as nd
OUT = sys.argv[1]; N = 1024; rng = np.random.default_rng(7)
rgb = np.zeros((N, N, 3), np.float32); alpha = np.ones((N, N), np.float32); hgt = np.zeros((N, N), np.float32)
def noise(h, w, cells, seed=0):
    r = np.random.default_rng(seed); g = r.random((max(2, int(cells * h / max(h, w))) + 3, max(2, int(cells * w / max(h, w))) + 3)).astype(np.float32)
    return nd.zoom(g, (h / (g.shape[0] - 3) , w / (g.shape[1] - 3)), order=3)[:h, :w]
def mix(a, b, k): k = np.asarray(k)[..., None] if np.ndim(k) else k; return np.asarray(a, np.float32) * (1 - k) + np.asarray(b, np.float32) * k
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def feather(box, x, y, L, W, ang, paint, tip=.5, lift=1., cut=False, wrap=False):
    """one feather from its root at (x, y), L long, W to each side, ang from straight down; paint(s, t) -> its colour"""
    X0, Y0, X1, Y1 = box; R = int(L + W + 3); xs = np.arange(int(x) - R, int(x) + R); ys = np.arange(int(y) - R, int(y) + R)
    gx, gy = np.meshgrid(xs, ys); dx, dy = gx - x, gy - y; c, s_ = math.cos(ang), math.sin(ang)
    s = (dy * c + dx * s_) / L; t = (dx * c - dy * s_) / W
    # narrow at the root, widest two thirds down, a round or a pointed end
    half = np.where(s < 1 - tip, smooth(-.15, .45, s) ** .6, np.sqrt(np.clip(1 - ((s - (1 - tip)) / tip) ** 2, 0, 1)))
    ragged = .05 * np.sin(s * 47 + x) + .04 * np.sin(s * 91 + y); on = (s > 0) & (s < 1) & (np.abs(t) < half * (1 + ragged))
    xx = (gx - X0) % (X1 - X0) + X0 if wrap else gx; on &= (xx >= X0) & (xx < X1) & (gy >= Y0) & (gy < Y1)
    if not on.any(): return
    s, t, px, py = s[on], t[on], xx[on], gy[on]
    col = paint(s, t); barbs = np.sin((np.abs(t) * W * .9 - s * L * .55) * 2.1) * .5 + .5
    col = col * (.86 + .2 * barbs[:, None]) * (1 - .38 * np.exp(-(t * W / 1.1) ** 2) * (s < .93))[:, None]
    edge = np.clip(np.abs(t) / np.maximum(half[on], .05), 0, 1); col = col * (1 - .22 * smooth(.8, 1, edge))[:, None]
    rgb[py, px] = col; hgt[py, px] = lift * (1.6 * s + 1.1 * np.sqrt(np.clip(1 - edge ** 2, 0, 1)) - .25 * barbs + .35 * np.exp(-(t * W / 1.4) ** 2)) + y * 0
    if cut: alpha[py, px] = 1
BUFF, CREAM, DARK, GREY, RUST = [np.array(c, np.float32) for c in ((.52, .40, .27), (.80, .74, .63), (.085, .062, .047), (.36, .32, .28), (.50, .27, .13))]
def shade_under(box, k=.55):
    """the dark under every feather's end"""
    a, b, c, d = box; h = hgt[b:d, a:c]; under = nd.maximum_filter(np.roll(h, 2, 0), 3) - h; rgb[b:d, a:c] *= (1 - k * smooth(.7, 2.2, under))[..., None]

# ---- the owl's body: u round it (the middle of the back at the seam, the breast in the middle), v from the neck down
B = (0, 0, 512, 512); rgb[0:512, 0:512] = DARK
rows = 30
for r in range(rows, -2, -1):
    v = r / rows; n = int(26 - 4 * v); 
    for i in range(n):
        u = (i + .5 * (r % 2) + rng.normal(0, .12)) / n; f = math.exp(-((u - .5) / .235) ** 4); side = abs(u - .5) * 2  # f: how much of the breast it is
        L, W = (34 + 20 * v) * rng.uniform(.88, 1.12), 512 / n * .74; g = rng.uniform(.8, 1.18); bib = f * smooth(.20, .05, v) * smooth(.3, .1, side)
        ph = rng.uniform(-.06, .06); white = rng.random()
        def paint(s, t, f=f, g=g, ph=ph, white=white, bib=bib, v=v):
            wob = .05 * np.sin(t * 5 + ph * 40)
            breast = mix(np.broadcast_to(CREAM * .92, (len(s), 3)), BUFF * 1.1, .45 * smooth(.2, .8, np.abs(t))); bars = smooth(.25, .6, np.sin((s + wob + ph) * 2 * math.pi * 2.6)); breast = mix(breast, DARK * 1.5, bars * .9)
            mott = np.sin(s * 23 + t * 7 + ph * 90) * np.sin(t * 13 - s * 9 + ph * 50); back = mix(np.broadcast_to(GREY * .72, (len(s), 3)), DARK, .5 + .5 * np.clip(mott * 1.6, -1, 1)); back = mix(back, BUFF, .55 * smooth(.55, .95, s) * smooth(.9, .3, np.abs(t))); back = mix(back, DARK, np.exp(-(t / .28) ** 2) * .75)
            if white > .8: back = mix(back, CREAM * .9, smooth(.5, .8, np.abs(t)) * smooth(.5, .7, s) * .9)
            c = mix(back, breast, f); return mix(c, CREAM * 1.12, bib * .95) * g
        feather(B, u * 512, v * 512 - 24, L, W, rng.normal(0, .09), paint, tip=.42, wrap=True)
shade_under(B)

# ---- the spread wing, from above: the shoulder at the left, the hand's long feathers to the right; the leading edge is on top
G = (512, 0, 1024, 384); alpha[0:384, 512:1024] = 0; rgb[0:384, 512:1024] = GREY * .6
def flight(k): 
    def paint(s, t, k=k):
        bars = smooth(.1, .5, np.sin(s * 2 * math.pi * 4.6 + .5 * np.abs(t) + k * .5)); c = mix(np.broadcast_to(BUFF * .82, (len(s), 3)), DARK * 1.35, bars * .88); c = mix(c, GREY * .55, .5 * smooth(-.1, .8, -t)); return mix(c, DARK * 1.6, .5 * smooth(.85, 1, s))
    return paint
F = 22
for i in range(F):
    q = i / (F - 1); hand = smooth(.45, 1, q); x = 512 + 26 + 372 * min(1, q * 1.08) ** 1.0; y = 62 + 26 * (1 - q) + 10 * hand
    ang = -.10 + .14 * q + 1.18 * hand ** 1.5; L = 200 + 44 * math.sin(q * 3.0) + 22 * hand; feather(G, x, y, L, 17 + 2 * (1 - hand), ang, flight(i), tip=.24 + .1 * hand, cut=True)
for r, (dy, L, n) in enumerate(((66, 116, 26), (50, 86, 30), (34, 62, 34), (20, 44, 40), (8, 32, 44))):
    for i in range(n):
        q = i / (n - 1); hand = smooth(.5, 1, q); k = rng.uniform(.8, 1.15); ph = rng.uniform(0, 6)
        def paint(s, t, k=k, ph=ph, r=r):
            m = np.sin(s * 14 + ph) * np.sin(t * 6 + ph * 2); c = mix(np.broadcast_to(GREY * .8, (len(s), 3)), DARK * 1.2, .5 + .5 * np.clip(m * 1.5, -1, 1)); return mix(c, BUFF * 1.1, .5 * smooth(.7, .95, s)) * k
        feather(G, 512 + 22 + (400 - 14 * r) * q, 24 + dy * (1 - .45 * hand) + 12 * (1 - q) - 8, L * (1 - .3 * hand), 512 / n * .62, -.08 + .2 * q + .95 * hand ** 1.6 + rng.normal(0, .05), paint, tip=.42, cut=True)
a = alpha[0:384, 512:1024]; lead = np.arange(512) / 512; top = 20 + 14 * (1 - lead) + 60 * smooth(.8, 1, lead); 
for x in range(512): a[: int(top[x]), x] = 0
shade_under(G, .45)

# ---- the face: a dish of fine rust-grey feathers in a dark rim, white brows and chin; v 0 at the crown
fb = (0, 512, 256, 768); yy, xx = np.mgrid[0:256, 0:256].astype(np.float32); X, Y = (xx - 127.5) / 128, (yy - 127.5) / 128
face = np.zeros((256, 256, 3), np.float32); ex = np.abs(X) - .36; er = np.hypot(ex, Y + .06); th = np.arctan2(Y + .06, ex); n1 = noise(256, 256, 40, 3); n2 = noise(256, 256, 90, 4)
rays = .5 + .5 * np.sin(th * 46 + 3 * n1); face[:] = mix(np.broadcast_to(RUST * .82, (256, 256, 3)), GREY * 1.05, .35 + .4 * n1); face *= (.72 + .4 * rays * smooth(.12, .4, er))[..., None]
face = mix(face, DARK * 1.2, smooth(.05, .0, np.abs(er - .185)) * .55)                         # a dark ring close round the eye
rim = np.hypot(X / .93, Y / .95); face = mix(face, DARK, smooth(.80, .88, rim) * smooth(1.02, .93, rim) * .95); face = mix(face, mix(np.broadcast_to(GREY * .7, (256, 256, 3)), DARK, n2 * 1.1), smooth(.94, 1.0, rim))
brow = smooth(.10, .03, np.abs((Y + .30) - (-.62 * (np.abs(X) - .16)))) * smooth(.02, .1, np.abs(X)) * smooth(.66, .5, np.abs(X)); face = mix(face, CREAM * 1.1, brow * .92)
lore = smooth(.17, .06, np.abs(np.abs(X) - .09 - .10 * (Y - .0))) * smooth(-.25, .0, Y) * smooth(.46, .3, Y); face = mix(face, CREAM * .95, lore * .8)
chin = smooth(.34, .18, np.hypot(X / 1.5, Y - .66)); face = mix(face, CREAM * 1.12, chin * .9); face *= (.84 + .3 * n2)[..., None]
rgb[512:768, 0:256] = face; hgt[512:768, 0:256] = 1.4 * rays * smooth(.1, .4, er) + 3 * smooth(.8, .9, rim) + 1.2 * n2
# the eye: a yellow iris, a wide pupil (32 px square), beside it horn and claw
yy, xx = np.mgrid[0:64, 0:64].astype(np.float32); r = np.hypot(xx - 31.5, yy - 31.5) / 32; ir = mix(np.broadcast_to(np.array((.95, .60, .05), np.float32), (64, 64, 3)), np.array((.55, .22, .01)), smooth(.6, .95, r)); ir = ir * (.8 + .25 * np.sin(np.arctan2(yy - 31.5, xx - 31.5) * 23)[..., None]); rgb[768:832, 0:64] = mix(ir, np.array((.004, .004, .005)), smooth(.56, .5, r)); rgb[768:832, 0:64] = mix(rgb[768:832, 0:64], DARK * .5, smooth(.9, 1., r))
horn = np.linspace(0, 1, 64)[None, :, None]; rgb[768:832, 64:128] = (np.array((.16, .15, .15)) * (1 - horn) + np.array((.03, .03, .035)) * horn) * (.85 + .3 * noise(64, 64, 20, 9)[..., None])

# ---- the trout: u from the nose to the tail's root, v from the back's ridge to the belly
H, W = 192, 512; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = xx / W, yy / H; n1, n2 = noise(H, W, 26, 11), noise(H, W, 120, 12)
c = mix(np.broadcast_to(np.array((.060, .085, .050), np.float32), (H, W, 3)), np.array((.33, .36, .27)), smooth(.12, .46, v + .08 * (n1 - .5))); c = mix(c, np.array((.46, .50, .50)), smooth(.4, .66, v)); c = mix(c, np.array((.70, .73, .74)), smooth(.68, .92, v))
band = np.exp(-((v - .47 - .02 * np.sin(u * 9)) / .085) ** 2) * smooth(.02, .2, u); c = mix(c, np.array((.44, .20, .19)), band * (.30 + .3 * n1))
sx, sy = xx / 6.2, yy / 4.6; row = np.floor(sy); fx = (sx + .5 * (row % 2)) % 1 - .5; fy = sy % 1; sc = np.hypot(fx * 1.05, fy - .1); body = smooth(.22, .27, u); c = c * (1 - .20 * smooth(.42, .62, sc) * body)[..., None] * (.9 + .22 * noise(H, W, 170, 5) * body)[..., None]
spots = np.zeros((H, W), np.float32)
for k in range(420):
    su, sv = rng.random(), rng.random() ** 1.5 * .78; 
    if su < .13 and rng.random() < .5: continue
    spots = np.maximum(spots, smooth(1.25, .75, np.hypot((u - su) * W, (v - sv) * H * 1.1) / rng.uniform(1.7, 3.3)) * (1 - .55 * sv))
c = mix(c, np.array((.018, .020, .016)), spots * .92)
gill = np.exp(-((u - .215 - .055 * (1 - (2 * v - 1) ** 2)) / .0055) ** 2) * smooth(.2, .3, v) * smooth(.96, .85, v); c = mix(c, np.array((.05, .03, .03)), gill * .85); cheek = np.exp(-(((u - .17) / .05) ** 2 + ((v - .52) / .16) ** 2)); c = mix(c, np.array((.66, .26, .20)), cheek * .3)
e = np.hypot((u - .088) * W, (v - .36) * H) / 9.5; c = mix(c, np.array((.52, .42, .16)), smooth(1.05, .92, e)); c = mix(c, np.array((.004, .004, .004)), smooth(.66, .56, e)); jaw = np.exp(-((v - .60 - .5 * u) / .016) ** 2) * smooth(.115, .085, u); c = mix(c, np.array((.03, .03, .02)), jaw * .85)
rgb[512:704, 256:768] = c; hgt[512:704, 256:768] = 1.1 * (1 - smooth(.3, .62, sc)) * body - 2.2 * gill + 1.6 * smooth(1.3, .6, e) - 1.5 * jaw
# fins: rays that fork, spotted near the root
yy, xx = np.mgrid[0:192, 0:256].astype(np.float32); u, v = xx / 256, yy / 192; ray = .5 + .5 * np.sin((v * 13 + .8 * u * np.sin(v * 9)) * 2 * math.pi * 1.4); c = mix(np.broadcast_to(np.array((.24, .22, .15), np.float32), (192, 256, 3)), np.array((.11, .11, .08)), ray); c = mix(c, np.array((.46, .20, .12)), .35 * smooth(.5, 1, u))
for k in range(60): c = mix(c, np.array((.02, .02, .02)), .85 * smooth(1.2, .8, np.hypot((u - rng.random() * .8) * 256, (v - rng.random()) * 192) / rng.uniform(2.5, 4.5)))
rgb[512:704, 768:1024] = c; hgt[512:704, 768:1024] = ray * 1.6

# ---- the loon: u from the breast to the tail, v from the ridge of the back to the water
H, W = 192, 512; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = xx / W, yy / H; ink = np.array((.012, .014, .017), np.float32); white = np.array((.84, .85, .83), np.float32); c = np.broadcast_to(ink, (H, W, 3)).copy(); hh = np.zeros((H, W), np.float32)
size = 15.; cx, cy = xx / size, yy / size * 1.25; chk = (np.abs((cx % 1) - .5) < .30) & (np.abs((cy % 1) - .5) < .30); saddle = smooth(.20, .26, u + .05 * v) * smooth(.80, .70, u) * smooth(.60, .52, v); c = mix(c, white, (nd.gaussian_filter(chk.astype(np.float32), .8) * saddle))
dots = np.hypot(((xx + 6 * (np.floor(yy / 9) % 2)) % 13) - 6.5, (yy % 9) - 4.5) < 1.7; c = mix(c, white * .9, nd.gaussian_filter(dots.astype(np.float32), .6) * (1 - saddle) * smooth(.16, .22, u) * smooth(.94, .88, u) * smooth(.80, .72, v)); belly = .8 * smooth(.86, .94, v + .10 * smooth(.3, .0, u)); c = mix(c, white, belly)
streak = (np.sin((v * 34 + 3 * u) * 2 * math.pi) > .1) * smooth(.21, .15, u) * smooth(.35, .5, v); c = mix(c, white, nd.gaussian_filter(streak.astype(np.float32), .7) * .9); c *= (.86 + .25 * noise(H, W, 150, 21))[..., None]
rgb[704:896, 256:768] = c; hgt[704:896, 256:768] = 1.2 * noise(H, W, 90, 22) + .8 * (.5 + .5 * np.sin(xx * .8 + yy * .35))
# its neck and head: v from the crown down to the breast; black with a green gloss, two collars of white strokes
H, W = 192, 256; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = xx / W, yy / H; c = np.broadcast_to(np.array((.010, .017, .016), np.float32), (H, W, 3)).copy(); bars = (np.sin(u * 2 * math.pi * 26) > -.05).astype(np.float32)
for a, b, k in ((.50, .565, .86), (.66, .79, .92)): c = mix(c, white, nd.gaussian_filter(bars, .7) * smooth(a - .012, a, v) * smooth(b, b - .012, v) * k * (np.abs(u - .5) < .43 if a < .6 else np.abs(u - .5) > -.1))
c = mix(c, white * .95, smooth(.90, .98, v)); rgb[704:896, 768:1024] = c; hgt[704:896, 768:1024] = noise(H, W, 80, 23)
# tail feathers of the owl, hung side by side
T = (0, 832, 256, 1024); alpha[832:1024, 0:256] = 0
for k in (0, 5, 1, 4, 2, 3): feather(T, 40 + k * 35, 836, 182, 27, (2.5 - k) * -.035, flight(k), tip=.16, cut=True)
rgb[832:1024, 0:256] = np.where(alpha[832:1024, 0:256, None] > .5, rgb[832:1024, 0:256], BUFF * .5)

d = nd.distance_transform_edt(alpha < .5, return_indices=True)[1]; bled = rgb[d[0], d[1]]; full = np.where((alpha < .5)[..., None], bled, rgb)
img = np.clip(full, 0, 1); img = np.where(img < .0031308, img * 12.92, 1.055 * img ** (1 / 2.4) - .055); al = nd.gaussian_filter(alpha, .6)
gy, gx = np.gradient(nd.gaussian_filter(hgt, .7)); k = .55; nz = 1 / np.sqrt(1 + (gx * k) ** 2 + (gy * k) ** 2); nn = np.stack([-gx * k * nz * .5 + .5, -gy * k * nz * .5 + .5, nz * .5 + .5], -1)
A = Image.fromarray((np.dstack([img, al]) * 255 + .5).astype(np.uint8)); M = Image.fromarray((np.dstack([nn[..., 0]] * 3 + [nn[..., 1]]) * 255 + .5).astype(np.uint8)) # (as tex.js slopes reads them)
A.save(f"{OUT}/life.png"); M.save(f"{OUT}/life-n.png"); A.resize((512, 512), Image.LANCZOS).save(f"{OUT}/life1.png"); M.resize((512, 512), Image.LANCZOS).save(f"{OUT}/life1-n.png")
