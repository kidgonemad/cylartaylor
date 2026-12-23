# The range across the lake as one long picture: Lake McDonald, Montana, seen
# from Apgar, out of the US Geological Survey's heights (3DEP) and its aerial
# photographs (both public domain), under this page's own moon.
# python3 pano.py range.webp look.jpg   (dem.py and img.py fetch the data)
import sys, glob, math
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ThreadPoolExecutor
Image.MAX_IMAGE_PIXELS = None
W0, W1, S0, N1, K = -114.40, -113.40, 48.38, 48.90, 4
# (the server keeps pixels square and gives more to the north and south than was asked: that is cut off)
rows = [np.hstack([np.asarray(Image.open(f"t{i}{j}.tif"), np.float32)[234:1170] for i in range(K)]) for j in range(K - 1, -1, -1)]
a = np.vstack(rows); H, W = a.shape; a = np.where(a < 500, 961, a)
Z = 13; n2 = 2 ** Z; tx0, tx1, ty0, ty1 = 1492, 1515, 2816, 2834
im = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
for y in range(ty0, ty1 + 1):
    for x in range(tx0, tx1 + 1):
        im[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = np.asarray(Image.open(f"im/{y}_{x}.jpg").convert("RGB"))
LAT, LON, R, LAKE = 48.535, -113.985, 6371000., 961.; BEAR, UP = math.radians(45), 2.3
C0 = math.cos(math.radians(LAT))
def ll(e, n): return LAT + np.degrees(n / R), LON + np.degrees(e / R / C0)
def dem(A, e, n):
    la, lo = ll(e, n); return nd.map_coordinates(A, [(N1 - la) / (N1 - S0) * H - .5, (lo - W0) / (W1 - W0) * W - .5], order=1, mode="nearest", output=np.float32)
photo = (im.astype(np.float32) / 255) ** 2.2
ph = [photo[..., i] for i in range(3)]
def pic(A, e, n):
    la, lo = ll(e, n); y = (1 - np.arcsinh(np.tan(np.radians(la))) / np.pi) / 2 * n2 - ty0; x = (lo + 180) / 360 * n2 - tx0
    return nd.map_coordinates(A, [y * 256 - .5, x * 256 - .5], order=1, mode="nearest", output=np.float32)
# slopes on the heights' own grid, and how much sky each place sees
my, mx = (N1 - S0) / H * math.pi / 180 * R, (W1 - W0) / W * math.pi / 180 * R * C0
gy, gx = np.gradient(a); gx, gy = gx / mx, -gy / my
def occl(s): b = nd.gaussian_filter(a, s); return np.clip((a - b) / (s * 9.), -1, 1)
with ThreadPoolExecutor(3) as ex: o1, o2, o3, gx, gy = ex.map(lambda f: f(), [lambda: occl(4), lambda: occl(16), lambda: occl(55), lambda: nd.gaussian_filter(gx, .6), lambda: nd.gaussian_filter(gy, .6)])
hollow = np.clip(.62 + .3 * o1 + .45 * o2 + .5 * o3, .12, 1.25).astype(np.float32); del o1, o2, o3
lum = photo @ np.array([.3, .55, .15], np.float32); lm = nd.gaussian_filter(lum, 14); detail = np.clip(lum / (lm + .01), .3, 2.4)
green = (photo[..., 1] * 2 - photo[..., 0] - photo[..., 2]) / (lum + .02)
mb, me = BEAR + math.radians(19.3), math.radians(18.8); m = np.array([math.sin(mb) * math.cos(me), math.cos(mb) * math.cos(me), math.sin(me)])
SS = 2; PW, PH = 8192, 576; w, h = PW * SS, PH * SS; EL0, EL1 = -.9, 13.73
D = np.geomspace(700, 33000, 3600).astype(np.float32); drop = D ** 2 / (2 * R) * .87
rowe = np.linspace(EL1, EL0, h, endpoint=False) + (EL0 - EL1) / h / 2
def hsh(i, j, k): s = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return (s - np.floor(s)).astype(np.float32)
def trees(e, n, hh, d):  # a wood of spires on whatever is forest: how far above the ground the crowns are here
    rag = hsh(np.floor(e / 1.3), np.floor(n / 1.3), 6); out = np.zeros_like(hh); cell = np.float32(11.)
    i, j = np.floor(e / cell), np.floor(n / cell)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            ii, jj = i + di, j + dj; cx, cy = (ii + hsh(ii, jj, 1)) * cell, (jj + hsh(ii, jj, 2)) * cell; t = 11 + 15 * hsh(ii, jj, 3); r = np.hypot(e - cx, n - cy)
            up = np.clip(1 - r / (1.5 + t * .125), 0, 1) ** (.75 + .5 * hsh(ii, jj, 4)); out = np.maximum(out, t * up * (.8 + .28 * rag))
    return out
def band(k0, k1):
    az = np.radians(-104 + 208 * (np.arange(k0, k1) + .5) / w)[:, None]; s, c = np.sin(BEAR + az), np.cos(BEAR + az)
    E, N = D * s, D * c; g = dem(a, E, N); hh = g - LAKE
    wood = np.clip((1880 + 120 * (hsh(np.floor(E / 300), np.floor(N / 300), 5) - .5) - g) / 120, 0, 1) * (pic(lum, E, N) < .16) * (hh > 3)
    near = D < 15000; T = np.zeros_like(g); T[:, near] = trees(E[:, near], N[:, near], hh[:, near], D) * wood[:, near] / UP * 1.5
    e = np.degrees(np.arctan2((hh + T - drop) * UP, D)); e = np.where(e > 9, 9 + 4.6 * (1 - np.exp(-(e - 9) / 6.5)), e); top = np.maximum.accumulate(e, axis=1)
    idx = np.stack([np.searchsorted(top[i], rowe) for i in range(k1 - k0)]); sky = idx >= len(D); idx = np.minimum(idx, len(D) - 1)
    d = D[idx]; E, N = d * s, d * c; t = np.take_along_axis(T, idx, 1); wd = np.take_along_axis(wood, idx, 1); hh = np.take_along_axis(hh, idx, 1)
    nx, ny = -dem(gx, E, N) * 1.35, -dem(gy, E, N) * 1.35; q = np.sqrt(nx * nx + ny * ny + 1); nx, ny, nz = nx / q, ny / q, 1 / q
    lit = np.clip(nx * m[0] + ny * m[1] + nz * m[2], 0, 1)
    for st in np.geomspace(60, 9000, 22): lit *= np.clip(1 - (dem(a, E + m[0] * st / math.cos(me), N + m[1] * st / math.cos(me)) - LAKE - hh - st * math.tan(me)) / (10 + st * .012), 0, 1)
    ho, de, gr, lu = dem(hollow, E, N), pic(detail, E, N), pic(green, E, N), pic(lum, E, N); el = hh + LAKE; steep = 1 - nz
    rough = np.clip(de - 1, -.7, 1.2)
    snow = np.clip((el - 1790 + rough * 120) / 230, 0, 1) * np.clip(1.5 - steep * 2.6 + rough * .25, 0, 1) * np.clip(1.3 - wd * 1.2, 0, 1); rock = np.clip((el - 1640) / 220 + (lu > .16) * .7, 0, 1) * (1 - wd * .7)
    mix = lambda p, q, k: p + (np.array(q, np.float32) - p) * k[..., None]
    base = mix(mix(np.zeros(hh.shape + (3,), np.float32) + [.0006, .0010, .0013], [.0021, .0025, .0035], rock), [.0115, .0140, .0205], snow)
    glow = mix(mix(np.zeros(hh.shape + (3,), np.float32) + [.0036, .0048, .0058], [.016, .019, .0245], rock), [.150, .172, .215], snow)
    crown = np.clip(t * UP / 1.5 / 20, 0, 1); own = .6 + .8 * hsh(np.floor(E / 11), np.floor(N / 11), 7); shade = np.where(wd > .3, (.25 + 1.4 * crown) * own * (.75 + .3 * de), .55 + .5 * de)[..., None]
    col = (base * ho[..., None] ** 1.3 * 1.15 + glow * lit[..., None] * np.clip(ho, .4, 1.2)[..., None]) * shade
    hz = 1 - np.exp(-(d - 700) / 30000); low = np.exp(-np.maximum(hh, 0) / 380); hz = np.clip(hz * .85 + low * .42 * np.clip(d / 9000, 0, 1), 0, .93)
    col = col + (np.array([.0034, .0046, .0080]) - col) * hz[..., None]
    return np.dstack([np.where(sky[..., None], 0, col), ~sky]).transpose(1, 0, 2).astype(np.float32)
B = 256; out = np.zeros((h, w, 4), np.float32)
def job(k): out[:, k:k + B] = band(k, k + B); return k
with ThreadPoolExecutor(3) as ex: list(ex.map(job, range(0, w, B)))
o = out.reshape(PH, SS, PW, SS, 4).mean((1, 3)); al = o[..., 3:]; c = o[..., :3] / np.maximum(al, 1e-3)
for y in range(PH - 2, -1, -1): c[y] = np.where(al[y] > .02, c[y], c[y + 1])  # (the sky's side of the edge takes the ridge's colour)
np.save("pano.npy", np.dstack([c, al]).astype(np.float32))
# (kept as brightness alone, fourth-root coded, as an ordinary picture: the small texture formats turn ground this dark to blots; night.js tints it)
g8 = np.clip(np.clip(c @ np.array([.25, .6, .15]), 0, 1) / .16, 0, 1) ** .25 * 255
xx = np.arange(PW) / PW * 8192; far = np.clip((xx - 2610) / 30, 0, 1) * np.clip((2960 - xx) / 40, 0, 1)  # (one snowfield that only just clears a wooded ridge stood there like a tent: in cloud shadow)
g8 = g8 - far * np.maximum(g8 - 92, 0) * .8
save = lambda g, q, f: Image.fromarray(np.dstack([g, g, g, q]).round().astype(np.uint8)).save(f, quality=90, alpha_quality=90, method=6)
save(g8, al[..., 0] * 255, sys.argv[1]); half = lambda x: x.reshape(PH // 2, 2, PW // 2, 2).mean((1, 3)); save(half(g8), half(al[..., 0]) * 255, sys.argv[1].replace(".webp", "1.webp"))
v = (np.clip(c * 16, 0, 1) ** .45) * al + (1 - al) * np.array([.12, .15, .25]); Image.fromarray((v * 255).astype(np.uint8)).save(sys.argv[2], quality=92)
print("ridge highest", rowe[::SS][np.argmax(al[..., 0] > .5, axis=0).min()].round(2), "low", rowe[::SS][np.argmax(al[..., 0] > .5, axis=0).max()].round(2))
