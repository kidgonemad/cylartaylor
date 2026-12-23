# Whole spruce boughs, put together from the needled twigs of the scanned fir
# (Poly Haven, CC0; photographed one by one by one):
# a stem, some twenty side shoots either way, each a scanned twig at a third to
# a half of its size, the lower ones in the shade of the upper.
# python3 -I bough.py twigs.png twigs-n.png out-dir  -> fir.png, fir-n.png (2 x 2 boughs, each 1 m by 0.625 m)
import sys, math, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy.ndimage import gaussian_filter as blur
src, srcn, out = sys.argv[1:4]
A = np.asarray(Image.open(src).convert("RGBA"), np.float32) / 255; T = A.shape[0] // 3
N = np.asarray(Image.open(srcn).convert("RGB").resize((A.shape[1], A.shape[0]), Image.BICUBIC), np.float32) / 127.5 - 1
SIZE = {0: (0.873, 0.737), 1: (0.707, 0.649), 2: (1.019, 0.862), 6: (0.235, 0.0914)}  # metres
ROOT = {0: (0.01, 0.23), 1: (0.01, 0.60), 2: (0.01, 0.49), 6: (0.02, 0.49)}  # where each springs from, as a share of its tile
W, H, SS = 1536, 960, 1  # a bough's picture
def tile(k):
    x, y = (k % 3) * T, (k // 3) * T
    a = A[y:y + T, x:x + T]; n = N[y:y + T, x:x + T]
    return np.dstack([a[..., :3] * a[..., 3:], a[..., 3:], n[..., :2] * a[..., 3:]])  # premultiplied: r g b a nx ny
TILES = {k: tile(k) for k in SIZE}
def turned(k, length, ang, flip, thin=1.0):
    """One twig brought to its length and turned: its six planes, and where its root is."""
    s = length / SIZE[k][0]; w, h = max(4, round(SIZE[k][0] * s * W * SS)), max(4, round(SIZE[k][1] * s * thin * W * SS)); t = TILES[k]
    if flip: t = t[::-1].copy(); t[..., 5] *= -1
    rx, ry = ROOT[k]; ry = 1 - ry if flip else ry
    pl = [Image.fromarray(t[..., i]).resize((w, h), Image.LANCZOS if w < T else Image.BICUBIC).rotate(math.degrees(ang), Image.BICUBIC, expand=True) for i in range(6)]
    r = np.dstack([np.asarray(p, np.float32) for p in pl]); r[..., 3] = r[..., 3].clip(0, 1)
    c, d = math.cos(ang), math.sin(ang); nx, ny = r[..., 4].copy(), r[..., 5].copy(); r[..., 4], r[..., 5] = nx * c - ny * d, nx * d + ny * c
    x, y = (rx - 0.5) * w, (0.5 - ry) * h; px, py = x * c - y * d, x * d + y * c
    return r, (r.shape[1] / 2 + px, r.shape[0] / 2 - py)
def lay(C, r, at, x, y, tone, deep):
    """Laid over what is there, which goes dark close under it."""
    x0, y0 = round(x - at[0]), round(y - at[1]); h, w = r.shape[:2]; m = 26 * SS
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(C.shape[1], x0 + w + m), min(C.shape[0], y0 + h + m)
    if X1 <= X0 or Y1 <= Y0: return
    p = np.zeros((Y1 - Y0, X1 - X0, 6), np.float32); sx, sy = max(0, X0 - x0), max(0, Y0 - y0); ox, oy = max(0, x0 - X0), max(0, y0 - Y0)
    hh, ww = min(h - sy, p.shape[0] - oy), min(w - sx, p.shape[1] - ox); p[oy:oy + hh, ox:ox + ww] = r[sy:sy + hh, sx:sx + ww]
    sh = blur(p[..., 3], 9 * SS, truncate=2.5)[..., None]
    c = C[Y0:Y1, X0:X1]; c[..., :3] *= 1 - deep * np.minimum(1, sh * 1.5); a = p[..., 3:4]; p[..., :3] *= np.asarray(tone, np.float32); C[Y0:Y1, X0:X1] = c * (1 - a) + p
def bough(seed, hang):
    R = np.random.default_rng(seed); C = np.zeros((H * SS, W * SS, 6), np.float32); m = W * SS
    bend = R.uniform(-0.05, 0.05); at = lambda t: (0.012 + 0.93 * t, 0.3125 + bend * 4 * t * (1 - t) * 0.5 + 0.012 * math.sin(t * 9 + seed))
    slope = lambda t: math.atan2(at(t + 0.01)[1] - at(t - 0.01)[1], at(t + 0.01)[0] - at(t - 0.01)[0])
    def shoot(t, side, L, a, tone, deep, k=None):
        # (one in three is a single finger, its needles pressed to it)
        k = (6 if R.random() < 0.36 else 1 if R.random() < 0.45 else 2) if k is None else k; r, o = turned(k, L, a, R.random() < 0.5, min(1.0, 0.145 / L) if k == 6 else 0.8); x, y = at(t); v = tone * R.uniform(0.82, 1.14); g = R.uniform(-0.035, 0.035)
        lay(C, r, o, x * m, H * SS - (y + 0.0) * m, (v * (1 + g), v, v * (1 - g)), deep)
    long_ = lambda t: 0.325 * (1 - t) ** 0.72 * min(1, 0.42 + 2.6 * t) + 0.055
    # below: a sparser, darker row
    for i in range(6):
        t = 0.05 + 0.75 * (i + R.uniform(0, 0.8)) / 6
        for s in (-1, 1): shoot(t, s, long_(t) * R.uniform(0.6, 0.9), slope(t) + s * math.radians(R.uniform(48, 72)), 0.3, 0.25)
    # the stem
    I = Image.new("L", (W * SS, H * SS)); D = ImageDraw.Draw(I)
    for i in range(90):
        a, b = at(i / 90), at((i + 1.4) / 90); D.line([a[0] * m, H * SS - a[1] * m, b[0] * m, H * SS - b[1] * m], fill=255, width=max(2, round((0.0085 * (1 - i / 90) + 0.0022) * m)))
    a = np.asarray(I.filter(ImageFilter.GaussianBlur(0.7)), np.float32)[..., None] / 255; C[:] = C * (1 - a) + np.dstack([a * 0.2, a * 0.145, a * 0.1, a, a * 0, a * 0.2])
    order = [(0.03 + 0.87 * (i + 0.5 * (s > 0) + R.uniform(-0.25, 0.25)) / 9, s) for i in range(9) for s in (-1, 1)]; R.shuffle(order)
    for t, s in sorted(order, key=lambda q: q[0] + R.uniform(-0.15, 0.15)):
        t = min(0.95, max(0.02, float(t))); shoot(t, s, long_(t) * (R.uniform(0.95, 1.25) if R.random() < 0.55 else R.uniform(0.5, 0.85)), slope(t) + s * math.radians(R.uniform(34, 62) - 14 * t), R.uniform(0.72, 1.1) + 0.3 * t, 0.62)
    for i in range(9): t = 0.04 + 0.9 * i / 9; shoot(t, 1, R.uniform(0.1, 0.15), slope(t) + math.radians(R.uniform(-28, 28)), 0.95, 0.3, 6)
    shoot(0.9, 1, 0.155, slope(0.9), 1.16, 0.3, 2); shoot(0.72, 1, 0.24, slope(0.72) + 0.05, 1.05, 0.35, 1)
    return C
B = [bough(s, 0) for s in (11, 23, 37, 58)]; print("cover", [round(float((b[..., 3] > 0.35).mean()), 3) for b in B])
G = np.vstack([np.hstack(B[:2]), np.hstack(B[2:])]); al = G[..., 3].clip(0, 1)
c = G[..., :3] / np.maximum(al, 1e-3)[..., None]
# bled out past the edge, so no rim of another colour shows small
w = (al > 0.5).astype(np.float32); cur = c * w[..., None]; res = cur.copy(); have = w > 0
for r in (2, 4, 8, 16, 32, 64):
    f = lambda z: blur(z, r, truncate=2); bw = f(w); new = ~have & (bw > 0.004)
    if new.any(): res[new] = (np.dstack([f(cur[..., i]) for i in range(3)]) / np.maximum(bw, 1e-6)[..., None])[new]; have |= new
res[~have] = cur.sum((0, 1)) / w.sum()
Image.fromarray((np.dstack([res, al]).clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(out + "/fir.png", compress_level=2)
n = G[..., 4:6] / np.maximum(al, 0.25)[..., None]; q = np.maximum(1, np.sqrt((n * n).sum(-1)) / 0.95)[..., None]; n = n / q
Image.fromarray(((np.dstack([n * 0.85, n[..., :1] * 0]) * 0.5 + 0.5).clip(0, 1) * 255 + 0.5).astype(np.uint8)).resize((W, H), Image.LANCZOS).save(out + "/fir-n.png")
