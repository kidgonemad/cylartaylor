# The skins of the insects round the cabin (insects.js): the wings of a big
# brown silk moth with its four eyes, of small grey owlet moths, of a
# dragonfly; fur, a dragonfly's body, a cricket's; all on one sheet ->
# textures/life/insects.ktx2 (a: the wings' outline) and insects-n.ktx2 (which
# way each lies). python3 insects.py outdir; then basisu (insects-n: -linear)
import sys, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
OUT = sys.argv[1]; N = 1024; rng = np.random.default_rng(5)
rgb = np.zeros((N, N, 3), np.float32); alpha = np.ones((N, N), np.float32); hgt = np.zeros((N, N), np.float32)
def noise(h, w, a, b, seed=0): # a cells across, b down
    g = np.random.default_rng(seed).random((b + 4, a + 4)).astype(np.float32); return nd.zoom(g, (h / b, w / a), order=3)[:h, :w]
def mix(a, b, k): k = np.asarray(k)[..., None] if np.ndim(k) else k; return np.asarray(a, np.float32) * (1 - k) + np.asarray(b, np.float32) * k
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def grid(W, H): y, x = np.mgrid[0:H, 0:W].astype(np.float32); return (x + .5) / W, (y + .5) / H
def outline(P, W, H):
    P = np.array(P, float); n = len(P); pts = []
    for i in range(n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for t in np.linspace(0, 1, 14, endpoint=False): pts.append(tuple((.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)) * (W * 4, H * 4)))
    m = Image.new("L", (W * 4, H * 4), 0); ImageDraw.Draw(m).polygon(pts, fill=255); return np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255
def veins(W, H, lines, w=.9):
    m = Image.new("L", (W * 3, H * 3), 0); d = ImageDraw.Draw(m)
    for L in lines: d.line([(x * W * 3, y * H * 3) for x, y in L], fill=255, width=max(1, int(w * 3)), joint="curve")
    return nd.gaussian_filter(np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255, .5)
def put(x, y, c, a, h): H, W = a.shape; rgb[y:y + H, x:x + W] = c; alpha[y:y + H, x:x + W] = a; hgt[y:y + H, x:x + W] = h
def scales(W, H, seed): # rows of tiny scales, and powder rubbed off
    u, v = grid(W, H); r = np.random.default_rng(seed).random((H, W)).astype(np.float32); return .82 + .22 * nd.gaussian_filter(r, (.4, 1.1)) + .13 * noise(H, W, 26, 18, seed + 1)
def fan(root, tips, bend=.05): return [[(root[0] + (x - root[0]) * t, root[1] + (y - root[1]) * t + bend * math.sin(math.pi * t) * k) for t in np.linspace(0, 1, 12)] for (x, y), k in zip(tips, np.linspace(-1, 1, len(tips)))]

# ---- the silk moth's fore wing: u from the root to the tip, v from the leading edge
W, H = 480, 320; u, v = grid(W, H); a = outline([(0, .60), (.10, .50), (.28, .30), (.52, .15), (.76, .06), (.93, .04), (1.0, .10), (.985, .26), (.93, .46), (.875, .68), (.80, .90), (.62, .955), (.36, .94), (.14, .90), (0, .82)], W, H)
out = nd.distance_transform_edt(a > .5) / 320; q = u + .20 * (v - .5); wav = .006 * np.sin(v * 40) + .012 * (noise(H, W, 6, 9, 3) - .5)
c = mix((.40, .245, .125), (.56, .40, .235), smooth(.25, .75, q + .35 * (noise(H, W, 7, 5, 1) - .5))); c = mix(c, (.33, .175, .09), .55 * smooth(.42, .30, q) * smooth(.16, .24, q))
k = np.exp(-((q - .235 - wav) / .013) ** 2); c = mix(c, (.72, .52, .46), .85 * k); c = mix(c, (.10, .035, .03), .8 * np.exp(-((q - .262 - wav) / .009) ** 2)) # (its inner line: rose beside black)
k = np.exp(-((q - .765 - wav) / .010) ** 2); c = mix(c, (.045, .03, .03), .9 * k); c = mix(c, (.80, .62, .56), .8 * np.exp(-((q - .787 - wav) / .013) ** 2)); c = mix(c, (.55, .44, .30), .6 * smooth(.80, .86, q))
c = mix(c, (.46, .43, .42), .75 * smooth(.055, .02, v - (.60 - .60 * u ** .62) * (u < .93)) * (u < .93)) # (frosted along the leading edge)
tip = np.hypot((u - .945) * 1.5, v - .15); c = mix(c, (.06, .045, .05), .8 * smooth(.045, .02, tip)); c = mix(c, (.72, .50, .50), .6 * smooth(.02, .0, np.abs(tip - .055) - .01))
def eye(c, x, y, r, W, H, big=0):
    d = np.hypot((u - x) * W, (v - y) * H * (1.25 if not big else 1.0)) / r
    if big: c = mix(c, (.018, .018, .026), smooth(2.75, 2.0, np.hypot((u - x) * W, (v - y - .055) * H) / r)); c = mix(c, (.16, .24, .40), .75 * smooth(2.0, 1.45, d) * smooth(-.4, .8, -(v - y) * H / r + .3))
    c = mix(c, (.012, .010, .012), smooth(1.62 if not big else 1.42, 1.38 if not big else 1.24, d)); c = mix(c, (.78, .56, .16), smooth(1.30 if not big else 1.2, 1.12 if not big else 1.05, d)); return mix(c, (.36, .33, .27), .9 * smooth(.82, .66, d))
c = eye(c, .545, .46, 17, W, H)
vn = veins(W, H, fan((0, .70), [(.98, .16), (.95, .34), (.91, .50), (.87, .66), (.83, .82), (.70, .94), (.48, .94)], .05)); c = c * (1 - .16 * vn[..., None]); sc = scales(W, H, 11); c = c * sc[..., None]
put(0, 0, c, a, 1.2 * vn + .5 * sc)
# ---- its hind wing
W, H = 320, 320; u, v = grid(W, H); a = outline([(0, .06), (.18, .01), (.46, .015), (.74, .08), (.94, .24), (.985, .44), (.94, .64), (.80, .82), (.60, .94), (.38, .97), (.20, .86), (.08, .60), (0, .30)], W, H)
r_ = np.hypot(u + .02, (v - .12) * 1.02); wav = .012 * (noise(H, W, 9, 9, 5) - .5); c = mix((.43, .27, .14), (.58, .41, .24), smooth(.3, .8, r_ + .3 * (noise(H, W, 5, 5, 2) - .5))); c = mix(c, (.70, .50, .45), .7 * np.exp(-((r_ - .27 - wav) / .018) ** 2))
c = mix(c, (.03, .02, .022), .92 * np.exp(-((r_ - .845 - wav) / .022) ** 2)); c = mix(c, (.80, .60, .54), .8 * np.exp(-((r_ - .888 - wav) / .016) ** 2)); c = mix(c, (.60, .46, .28), .7 * smooth(.90, .94, r_)); c = eye(c, .50, .42, 27, W, H, 1)
vn = veins(W, H, fan((0, .14), [(.80, .10), (.96, .30), (.97, .50), (.88, .72), (.68, .90), (.42, .96), (.20, .84)], .04)); c = c * (1 - .15 * vn[..., None]); sc = scales(W, H, 13); put(480, 0, c * sc[..., None], a, 1.2 * vn + .5 * sc)
# ---- the small moth's wings
W, H = 224, 140; u, v = grid(W, H); a = outline([(0, .55), (.2, .28), (.55, .12), (.9, .06), (1.0, .14), (.96, .5), (.88, .86), (.6, .95), (.25, .88), (0, .74)], W, H); q = u + .12 * (v - .5) + .018 * np.sin(v * 34) + .02 * (noise(H, W, 9, 7, 4) - .5)
c = mix((.30, .255, .20), (.46, .41, .34), noise(H, W, 12, 8, 6)); 
for x, s_ in ((.22, .012), (.44, .012), (.68, .013), (.86, .016)): c = mix(c, (.085, .070, .055), .8 * np.exp(-((q - x) / s_) ** 2)); c = mix(c, (.60, .55, .46), .55 * np.exp(-((q - x - .026) / s_) ** 2))
d = np.abs(np.hypot((u - .56) * 1.6, (v - .42) * 1.0) - .10); c = mix(c, (.66, .60, .48), .8 * smooth(.035, .015, d)); sc = scales(W, H, 15); put(800, 0, c * sc[..., None], a, .7 * sc)
W, H = 224, 180; u, v = grid(W, H); a = outline([(0, .05), (.3, .0), (.75, .06), (.97, .28), (.9, .62), (.6, .92), (.3, .94), (.08, .55), (0, .25)], W, H); r_ = np.hypot(u, v - .1); c = mix((.50, .45, .37), (.27, .23, .18), smooth(.45, .95, r_)); sc = scales(W, H, 17); put(800, 140, c * sc[..., None], a, .7 * sc)
# ---- a dragonfly's wings: a skin like glass (a: how thick), a net of veins, a dark cell before the tip
def glass(x, y, W, H, P, seed):
    u, v = grid(W, H); a = outline(P, W, H); long = fan((0, .45), [(1, .12), (.99, .3), (.97, .5), (.9, .72), (.75, .88), (.5, .93), (.3, .86)], .03); net = np.zeros((H, W), np.float32)
    g = np.random.default_rng(seed); n = 520; pts = np.stack([g.random(n), g.random(n)], 1); yy, xx = np.mgrid[0:H, 0:W]; tree = __import__("scipy.spatial", fromlist=["cKDTree"]).cKDTree(pts * (W, H)); d, _ = tree.query(np.stack([xx.ravel(), yy.ravel()], 1), k=2); net = smooth(1.7, .4, (d[:, 1] - d[:, 0]).reshape(H, W))
    lead = nd.gaussian_filter((a > .5).astype(np.float32) - nd.binary_erosion(a > .5, iterations=2), .6); vn = np.clip(np.maximum(np.maximum(veins(W, H, long, 1.3), .55 * net), 1.2 * lead), 0, 1) * a
    spot = np.where((np.abs(u - .86) < .035) & (v < .5) & (nd.distance_transform_edt(a > .5) < 9), 1, 0).astype(np.float32); spot = nd.gaussian_filter(spot, .7); film = .5 + .5 * np.sin(9 * noise(H, W, 5, 3, seed) + np.array([0, 2.1, 4.2])[:, None, None]); film = np.moveaxis(film, 0, -1).astype(np.float32)
    c = mix(np.array((.36, .40, .42), np.float32) * (.75 + .5 * film), (.030, .022, .016), vn); c = mix(c, (.10, .045, .02), spot); put(x, y, c, np.clip(a * (.20 + .70 * vn + .7 * spot), 0, 1), 1.5 * vn)
glass(0, 320, 768, 128, [(0, .42), (.06, .25), (.3, .10), (.6, .05), (.88, .10), (.985, .30), (.99, .52), (.90, .78), (.66, .93), (.36, .90), (.10, .68), (0, .58)], 21)
glass(0, 448, 768, 160, [(0, .30), (.06, .16), (.3, .06), (.6, .05), (.88, .12), (.985, .34), (.97, .56), (.84, .78), (.56, .93), (.26, .97), (.08, .78), (0, .55)], 23)
# ---- fur, laid back along the body (u along it)
W = H = 256; u, v = grid(W, H); f = np.zeros((H, W), np.float32)
for k in range(5200): x, y, l = rng.integers(0, W), rng.integers(0, H), rng.integers(9, 26); t = np.arange(l); f[(y + (t * rng.uniform(-.22, .22)).astype(int)) % H, (x + t) % W] = rng.uniform(.25, 1)
f = nd.gaussian_filter(f, (.5, 1.0)); f /= f.max(); c = mix((.20, .115, .06), (.60, .44, .28), np.clip(f * 1.5, 0, 1)); c = mix(c, (.75, .60, .48), .35 * smooth(.10, .0, u)); put(768, 320, c, np.ones((H, W), np.float32), 2.4 * f)
# ---- the dragonfly's body: u along, v round it from the back (.5: the back's ridge)
W, H = 512, 96; u, v = grid(W, H); seg = np.abs(((u * 10) % 1) - .5) * 2; c = mix((.020, .024, .030), (.055, .20, .30), smooth(.32, .12, np.abs(v - .5)) * smooth(.96, .72, seg) * .9); c = mix(c, (.42, .46, .16), .8 * smooth(.05, .02, np.abs(np.abs(v - .5) - .22)) * smooth(.9, .7, seg)); put(0, 608, c * (.8 + .3 * noise(H, W, 60, 12, 31))[..., None], np.ones((H, W), np.float32), -2.0 * smooth(.88, 1, seg))
# ---- a cricket's: rings, a paler belly, wing covers with a comb of veins
W, H = 256, 160; u, v = grid(W, H); seg = np.abs(((u * 9) % 1) - .5) * 2; c = mix((.045, .030, .018), (.16, .105, .055), smooth(.35, .0, np.abs(v - .5)) * .7 + .3 * noise(H, W, 40, 20, 33)); c = mix(c, (.012, .009, .006), .7 * smooth(.82, 1, seg)); comb = .5 + .5 * np.sin((u * 1.6 + v) * 90); put(512, 608, c * (.85 + .25 * comb)[..., None], np.ones((H, W), np.float32), comb - 1.5 * smooth(.85, 1, seg))
W = H = 128; u, v = grid(W, H); put(768, 576, mix((.020, .015, .010), (.09, .06, .035), noise(H, W, 24, 24, 35)), np.ones((H, W), np.float32), noise(H, W, 40, 40, 36)) # legs, feelers
hx = np.sin(u * W * .9) * np.sin(v * H * .9 + (np.floor(u * W * .286) % 2) * 1.57); put(896, 576, mix((.030, .055, .045), (.10, .16, .12), .5 + .5 * hx), np.ones((H, W), np.float32), 1.4 * hx) # eyes

near = nd.distance_transform_edt(alpha < .12, return_indices=True)[1]; full = np.where((alpha < .12)[..., None], rgb[near[0], near[1]], rgb)
img = np.clip(full, 0, 1); img = np.where(img < .0031308, img * 12.92, 1.055 * np.maximum(img, 1e-6) ** (1 / 2.4) - .055)
gy, gx = np.gradient(nd.gaussian_filter(hgt, .7)); k = .6; nz = 1 / np.sqrt(1 + (gx * k) ** 2 + (gy * k) ** 2); nn = np.stack([-gx * k * nz * .5 + .5, -gy * k * nz * .5 + .5], -1)
A = Image.fromarray((np.dstack([img, alpha]) * 255 + .5).clip(0, 255).astype(np.uint8)); M = Image.fromarray((np.dstack([nn[..., 0]] * 3 + [nn[..., 1]]) * 255 + .5).astype(np.uint8)) # (as tex.js slopes reads them)
A, M = A.crop((0, 0, N, 768)), M.crop((0, 0, N, 768)) # (nothing lies below)
A.save(f"{OUT}/insects.png"); M.save(f"{OUT}/insects-n.png"); A.resize((512, 384), Image.LANCZOS).save(f"{OUT}/insects1.png"); M.resize((512, 384), Image.LANCZOS).save(f"{OUT}/insects1-n.png")
bg = Image.new("RGB", A.size, (120, 130, 140)); bg.paste(A, (0, 0), A); bg.save(f"{OUT}/look.jpg", quality=90)
