# The sheets everything at the railway crossing wears (crossing.py), painted
# layer by layer the way the things themselves were made, and worn for a
# reason: steel, red primer, white enamel, screened black; then sun, rain, a
# boy's air gun, a ladder. Scans (Poly Haven, CC0): rough_wood, beam_wall_01,
# rust_coarse_01, rusty_metal_02, rusty_metal_04, lichen_rock, moss_wood,
# concrete_wall_008, weathered_brown_planks. The letters are Overpass (SIL OFL
# 1.1), drawn after the highway alphabet.
#   python crosssheet.py <folder of the scans> <Overpass 700 .ttf> <out> sign|wood|iron [size]
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.spatial import cKDTree

# where everything lies on its sheet: x, y (from the top left corner), width, height, in metres; the sheet's own width
SIGN = dict(M=1.9, RF=(.01, .01, 1.24, .24), CF=(.01, .26, 1.24, .24), RB=(.01, .51, 1.24, .24), CB=(.01, .76, 1.24, .24), P1=(.01, 1.01, 1.58, .435), P2=(.01, 1.455, 1.58, .435),
            MP=(1.27, .01, .616, .98), TF=(1.61, 1.01, .27, .21), TB=(1.61, 1.23, .27, .21), IRON=(1.61, 1.45, .14, .21), STRIP=(1.61, 1.67, .06, .22), END=(1.76, 1.45, .13, .13), EARTH=(1.68, 1.67, .10, .22), STRAW=(1.79, 1.59, .10, .30))
BL, BW, PW, PH, PDOWN = 1.22, .229, .116, 2.96, .14 # (a blade's length and width; the post's width, height, and how much of it shows in its hole)
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, 1) ** (1 / 2.4) - .055)
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
A = lambda *c: np.array(c, np.float32)

class Sheet:
    def __init__(s, src, M, T): s.src, s.M, s.T, s.px = src, M, T, T / M; s.col = np.full((T, T, 3), .12, np.float32); s.rou = np.full((T, T), .9, np.float32); s.nor = np.zeros((T, T, 3), np.float32); s.nor[..., 2] = 1; s.pics = {}
    def pic(s, n, k, res, size, turn=0):
        """A scan as size (metres) says it is, in the sheet's own fineness. c: linear."""
        key = (n, k, size, turn)
        if key not in s.pics:
            im = Image.open(f"{s.src}/{n}-{k}-{res}.jpg").convert("L" if k in "rh" else "RGB"); z = round(size * s.px); a = np.asarray(im.resize((z, z), Image.LANCZOS), np.float32) / 255; a = a * 2 - 1 if k == "n" else lin(a) if k == "c" else a
            for _ in range(turn):
                a = np.rot90(a).copy()
                if k == "n": a = np.stack([-a[..., 1], a[..., 0], a[..., 2]], -1)
            s.pics[key] = a
        return s.pics[key]
    def fill(s, a, h, w, dx=0, dy=0): z = a.shape; return np.take(np.take(a, (np.arange(h) + int(dy)) % z[0], 0), (np.arange(w) + int(dx)) % z[1], 1)
    def size(s, w, h): return round(h * s.px), round(w * s.px)
    def put(s, cell, c, r, H=None, n=None, deep=1.0):
        """c, r and the height H (metres) or a relief n into the cell; what goes over the cell's edge is left away, the gutter wears the edge."""
        x, y = round(cell[0] * s.px), round(cell[1] * s.px); h, w = c.shape[:2]; N = np.zeros((h, w, 3), np.float32); N[..., 2] = 1
        if n is not None: N[..., :2] += n[..., :2] / np.maximum(n[..., 2:], .3) * deep
        if H is not None: gy, gx = np.gradient(H * s.px); N[..., 0] -= gx; N[..., 1] += gy
        N /= np.linalg.norm(N, axis=2, keepdims=True); g = max(4, round(.004 * s.px)); y0, x0 = max(0, y - g), max(0, x - g); y1, x1 = min(s.T, y + h + g), min(s.T, x + w + g); iy, ix = np.clip(np.arange(y0, y1) - y, 0, h - 1), np.clip(np.arange(x0, x1) - x, 0, w - 1)
        for to, a in ((s.col, np.clip(c, .004, .85)), (s.rou, np.clip(r, .08, 1)), (s.nor, N)): to[y0:y1, x0:x1] = a[iy][:, ix]
    def save(s, out, name):
        u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(np.dstack([u8(srgb(s.col)), u8(s.rou)])).save(f"{out}/{name}.png", compress_level=1); Image.fromarray(u8(s.nor * .5 + .5)).save(f"{out}/{name}-n.png", compress_level=1); print(name, s.T, "%.0f dots a metre" % s.px)
def N(h, w, size, o=4, seed=0, wide=1.0, rough=.55):
    """Noise about 0, one for its spread; features of that many dots, wide times as wide as high."""
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32)
    for k in range(o):
        a, b = h / size * 2 ** k, w / size / wide * 2 ** k; ga, gb = min(h, math.ceil(a) + 3), min(w, math.ceil(b) + 3); g = r.standard_normal((ga, gb)).astype(np.float32)
        im = Image.fromarray(g).resize((max(w, round(w * gb / max(b, 1e-6))) if gb < w else w, max(h, round(h * ga / max(a, 1e-6))) if ga < h else h), Image.BICUBIC, ) if max(w * gb / b, h * ga / a) < 9000 else Image.fromarray(g).resize((w, h), Image.BICUBIC)
        out += np.asarray(im)[:h, :w] * rough ** k
    return (out - out.mean()) / (out.std() + 1e-6)
def over(c, k, *col): k = np.clip(k, 0, 1)[..., None]; return c * (1 - k) + (col[0] if hasattr(col[0], "shape") else A(*col)) * k
def times(c, k, *col): k = np.clip(k, 0, 1)[..., None]; return c * (1 - k * (1 - A(*col)))
def craze(h, w, cell, seed, wide=1.3):
    """Distance (in dots) to the nearest line of a net of fine cracks, and each island's own number."""
    r = np.random.default_rng(seed); ny, nx = int(h / cell) + 3, int(w / cell / wide) + 3; gy, gx = np.mgrid[-1:ny - 1, -1:nx - 1]; p = np.stack([(gy + r.uniform(0, 1, gy.shape)) * cell, (gx + r.uniform(0, 1, gx.shape)) * cell * wide], -1).reshape(-1, 2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); wob = cell * .16; q = np.stack([yy + wob * N(h, w, cell * .7, 3, seed + 1), xx + wob * N(h, w, cell * .7, 3, seed + 2)], -1).reshape(-1, 2); t = cKDTree(p / A(1, wide)); d, i = t.query(q / A(1, wide), k=2, workers=-1); return ((d[:, 1] - d[:, 0]) * .5).reshape(h, w).astype(np.float32), np.modf(np.abs(np.sin(i[:, 0] * 12.9898 + 4.1)) * 43758.5453)[0].reshape(h, w).astype(np.float32)
def runs(src, px, ang=0.0, length=.12, seed=0, wander=.004):
    """What runs down from src, down being ang (radians, clockwise) off the picture's own: narrow trails, each as long as it will."""
    h, w = src.shape; q = 2 if max(h, w) > 900 else 1; c, s = math.cos(ang), math.sin(ang); R = math.ceil(math.hypot(h, w) / q); vv, uu = (np.mgrid[0:R, 0:R].astype(np.float32) - R / 2) * q; wob = wander * px * N(R, R, .07 * px / q, 3, seed + 5)
    X, Y = uu * c + vv * s, -uu * s + vv * c; S = map_coordinates(src, [Y + h / 2, X + w / 2], order=1, mode="constant"); r = np.random.default_rng(seed); far = np.asarray(Image.fromarray(r.random((1, max(4, int(R * q / px / .0028))), np.float32)).resize((R, 1), Image.BICUBIC))[0]; far2 = np.asarray(Image.fromarray(r.random((1, max(4, int(R * q / px / .011))), np.float32)).resize((R, 1), Image.BICUBIC))[0]
    keep = np.exp(-1 / (length * px / q * np.clip(.12 + 1.5 * far * far2 * 1.7, .06, 2.4))); O = np.zeros_like(S); run = S[0] * 0
    for y in range(R): run = np.maximum(S[y], run * keep); O[y] = run
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) - A(h / 2, w / 2)[:, None, None]; u, v = xx * c - yy * s, xx * s + yy * c; at = [v / q + R / 2, u / q + R / 2]; at[1] = at[1] + map_coordinates(wob, at, order=1) / q
    return map_coordinates(O, at, order=1, mode="constant").astype(np.float32)
def words(h, w, px, font, list_):
    """Letters: [(text, middle x, middle y, height of a capital, overall width, turn)] in metres from the top left corner; twice as fine, then drawn together."""
    q = 2; im = Image.new("L", (w * q, h * q)); f = ImageFont.truetype(font, 600)
    for t, x, y, hi, wide, turn in list_:
        b = f.getbbox(t); k = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(k).text((-b[0], -b[1]), t, 255, font=f); k = k.resize((round(wide * px * q), round(hi * px * q)), Image.LANCZOS)
        if turn: k = k.rotate(turn, Image.BICUBIC, expand=True)
        im.paste(255, (round(x * px * q - k.width / 2), round(y * px * q - k.height / 2)), k)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
def lichen(h, w, px, spots, seed):
    """Crusts that grow outward from a point: how thick, and which kind (0 grey-green, 1 ochre)."""
    r = np.random.default_rng(seed); out, kind = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32); n1, n2 = N(h, w, .0045 * px, 4, seed + 1), N(h, w, .0012 * px, 2, seed + 2)
    for x, y, rad in spots:
        x0, x1, y0, y1 = [int(np.clip(v, 0, m)) for v, m in ((x * px - rad * px * 1.7, w), (x * px + rad * px * 1.7, w), (y * px - rad * px * 1.7, h), (y * px + rad * px * 1.7, h))]
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.hypot(xx - x * px, yy - y * px) / px / rad + .13 * n1[y0:y1, x0:x1] + .05 * n2[y0:y1, x0:x1]; k = sm(d, 1, .86) * (.45 + .55 * sm(d, .2, .8)) * (1 - .75 * sm(n1[y0:y1, x0:x1] + (d < .55) * .9, 1.0, 1.7)); put = k > out[y0:y1, x0:x1]; out[y0:y1, x0:x1] = np.where(put, k, out[y0:y1, x0:x1]); kind[y0:y1, x0:x1] = np.where(put, float(r.random() < .25), kind[y0:y1, x0:x1])
    return out, kind
def crusted(c, r, H, L, kind, h, w, px, seed):
    n = N(h, w, .0016 * px, 3, seed)[..., None]; a = A(.29, .315, .245) * (1 + .22 * n); b = A(.36, .20, .045) * (1 + .22 * n); return over(c, L * .94, a * (1 - kind[..., None]) + b * kind[..., None]), r * (1 - L) + .95 * L, H + .0007 * L * (1 + .35 * n[..., 0])

# ---- painted steel -----------------------------------------------------------------
def rusted(S, h, w, dx, dy, dark=1.0): # (rust that has been wet and dry a thousand times: scan, scaled to its true brightness)
    a = S.fill(S.pic("rust_coarse_01", "c", "2k", .9), h, w, dx, dy); b = S.fill(S.pic("rusty_metal_04", "c", "2k", .8), h, w, dy, dx); k = .5 + .22 * N(h, w, .03 * S.px, 4, int(dx) % 91); c = a * np.clip(k, 0, 1)[..., None] + b * (1 - np.clip(k, 0, 1))[..., None] * .8; g = c.mean(2, keepdims=True); c = g * .25 + c * .75; return np.clip(c / c.mean() * .085 * dark, .006, .5)
def enamel(S, w_, h_, font, text, ang, seed, bolts=(), pellets=(), hole=(), scrapes=(), wear=0.0, corner=.012, dull=0.0, bent=(), shield=None):
    """One sign plate's face: its steel, primer, white enamel and screened letters; ang: how the plate is turned (radians, against the clock) as it hangs."""
    px = S.px; h, w = S.size(w_, h_); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / px; rng = np.random.default_rng(seed); qx, qy = np.abs(xx - w_ / 2) - (w_ / 2 - corner), np.abs(yy - h_ / 2) - (h_ / 2 - corner); e = corner - (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)) # (e: metres from the edge)
    big, mid, fine, tiny = N(h, w, .19 * px, 4, seed), N(h, w, .034 * px, 4, seed + 1), N(h, w, .0062 * px, 4, seed + 2), N(h, w, .0016 * px, 2, seed + 3)
    up = (xx - w_ / 2) * math.sin(ang) - (yy - h_ / 2) * math.cos(ang) # (how high up on the sign)
    # what let go of the paint: the edge, the knocks, the bolts, the ladder
    q = 1.55 * np.exp(-np.maximum(e, 0) / .0026) + .46 * np.exp(-np.maximum(e, 0) / .010) + .20 * mid + .17 * fine + .13 * big + wear; H = np.zeros((h, w), np.float32); knock = np.zeros((h, w), np.float32); bloom = np.zeros((h, w), np.float32); wet = np.zeros((h, w), np.float32)
    for x, y, r, k in pellets: d = np.hypot(xx - x, yy - y); H -= r * .33 * k * np.exp(-(d / (r * .62)) ** 2) - r * .05 * k * np.exp(-((d - r * 1.05) / (r * .3)) ** 2); own = rng.uniform(.8, 1.25); knock = np.maximum(knock, 1.9 * k * np.exp(-(d / (r * .78 * own)) ** 2) + .5 * k * np.exp(-(d / (r * 1.9)) ** 2) * (1 + .5 * fine)); bloom = np.maximum(bloom, k * np.exp(-(d / (r * 2.5 * own) + .10 * mid) ** 2)); wet = np.maximum(wet, k * sm(d, r * 1.3, r * .5))
    for x, y, r in bolts: d = np.hypot(xx - x, yy - y); knock = np.maximum(knock, 1.5 * sm(d + .0012 * fine, r * 1.25, r * .9)); bloom = np.maximum(bloom, np.exp(-(np.maximum(d - r, 0) / (.013 + .004 * mid)) ** 2)); wet = np.maximum(wet, sm(d, r * 1.5, r * 1.1) * 1.2); H -= .0006 * np.exp(-((d - r) / .004) ** 2)
    for x, y, r in hole: d = np.hypot(xx - x, yy - y); knock = np.maximum(knock, 2.2 * sm(d + .001 * fine, r * 2.1, r * 1.2)); bloom = np.maximum(bloom, 1.2 * np.exp(-(d / (r * 4.2) + .1 * mid) ** 2)); wet = np.maximum(wet, 1.3 * sm(d, r * 1.4, r)); H += .0011 * np.exp(-((d - r * 1.15) / (r * .35)) ** 2)
    cut = np.zeros((h, w), np.float32); shine = np.zeros((h, w), np.float32)
    for x0, y0, x1, y1, wd, deep in scrapes:
        L = math.hypot(x1 - x0, y1 - y0); tx, ty = (x1 - x0) / L, (y1 - y0) / L; t, o = (xx - x0) * tx + (yy - y0) * ty, -(xx - x0) * ty + (yy - y0) * tx + .0011 * np.sin((xx + yy) * 23 + x0 * 40); k = sm(np.abs(o) + .0003 * fine, wd, wd * .35) * sm(t, 0, .012) * sm(t, L, L * .72) * sm(.55 * N(h, w, .012 * px, 3, seed + int(x0 * 997)) + deep * 1.6, -.2, .7); cut = np.maximum(cut, k * deep); H -= .00012 * k
    for x, y, rx, k in bent: q += k * np.exp(-(((xx - x) / rx) ** 2 + ((yy - y) / (rx * .7)) ** 2)) * (.7 + .5 * mid)
    q = np.maximum(q, knock) + .35 * knock; q = np.maximum(q, cut * 1.3 + q * .4); bare = sm(q, 1.02, 1.10); prim = sm(q, .80, .84) # (gone to the primer; gone to the steel)
    crack, isle = craze(h, w, .0075 * px, seed + 30); net = sm(.7 * big + .5 * mid + .9 * sm(up, -.2, .4), .25, 1.4); lines = sm(crack, .00042 * px + .35, 0) * net; lift = net * sm(isle + .25 * mid, .80, .9) * sm(q, .1, .5); prim = np.maximum(prim, lift * .8)
    # white, chalked by the sun, yellowed under what is left of its varnish
    c = A(.63, .615, .555) * (1 + .045 * mid + .03 * fine + .035 * tiny)[..., None]; amber = sm(.75 * big + .45 * mid + .15 * fine, -.35, 1.25); c = times(c, amber * .85, .97, .84, .56); chalk = sm(-.5 * big + .5 * mid + .8 * sm(up, -.3, .4), .1, 1.2); c = over(c, chalk * .42, .70, .695, .67); r = .50 + .30 * chalk - .10 * amber + .03 * fine
    ink = np.zeros((h, w), np.float32)
    if text:
        ink = words(h, w, px, font, text); ink = sm(gaussian_filter(ink, .0005 * px) + .035 * fine + .02 * tiny, .44, .56); thin = sm(.55 * mid + .5 * big + .42 * fine + 1.0 * (chalk - .35), .75, 2.0) # (black that has gone to charcoal, its pinholes letting the white through)
        pin = sm(tiny * .6 + fine * .7 + .7 * thin, 1.55, 1.95); k = ink * (1 - .62 * thin) * (1 - .85 * pin); c = over(c, k, *(A(.030, .030, .031) * 1)); c = c + (ink * (1 - pin) * (.018 + .045 * chalk + .02 * thin))[..., None] * A(1, .98, .94); r = r * (1 - ink) + (.62 + .22 * chalk) * ink; H += .00004 * ink
    c = times(c, lines * .72, .34, .29, .22); H -= .00007 * lines + .00005 * net * sm(crack, .0012 * px, 0)
    # rust that has crept out from under, and what the rain took down from it; soot and dust in the same tracks
    creep = sm(q, .52, .84) * .75; stain = np.maximum(creep * sm(mid + fine * .6, -1.2, 1.3), bloom * .95); src = np.clip(np.maximum(wet, bare * .55 * sm(fine + mid, -.2, 1.2)), 0, 1.3); trail = runs(src, px, -ang, .15, seed + 40) * (.75 + .25 * sm(fine, -1, 1)); trail2 = gaussian_filter(trail, .0016 * px)
    c = times(c, stain * .9, .78, .46, .20); c = over(c, stain ** 2 * .42, .21, .078, .022); c = times(c, trail2 * 1.0, .82, .56, .30); c = over(c, trail ** 1.6 * .55, .165, .062, .020); r = np.maximum(r, .72 * np.clip(stain + trail, 0, 1))
    edge = sm(e, .008, 0) * (up > np.percentile(up, 30)); film = runs(np.clip(edge * sm(N(h, w, .02 * px, 3, seed + 8), -.3, 1.4), 0, 1), px, -ang, .10, seed + 41); c = times(c, film * .8, .56, .53, .47); low = sm(.5 * big - .6 * sm(up, -.45, .1) + .35 * mid, -.5, .9); c = times(c, low * .55 + dull, .66, .65, .55) # (dirt from below the edge down, grey where it is seldom washed)
    alg = sm(.7 * mid + .4 * big + .3 * fine + 1.6 * sm(up, -.12, -.46) + .8 * sm(e, .014, .002), 1.35, 2.5); c = over(c, alg * .50, .105, .125, .045); r = np.maximum(r, .85 * alg)
    # down to the primer, and down to the steel
    c = over(c, prim, A(.170, .066, .040) * (1 + .16 * mid + .12 * fine)[..., None] * (1 - .35 * sm(q, .92, 1.06))[..., None]); r = r * (1 - prim) + .80 * prim; ru = rusted(S, h, w, 311 * seed, 173 * seed, 1.05) * (1 + .15 * fine)[..., None]; c = over(c, bare, ru); r = r * (1 - bare) + .86 * bare; c = over(c, sm(cut, .75, 1.0) * sm(tiny + fine, -.2, 1) * .5, .30, .285, .265)
    for x, y, rr in hole: d = np.hypot(xx - x, yy - y); c = over(c, sm(d, rr * 1.02, rr * .9), .006, .006, .007)
    H += .00011 * (1 - prim) + .00005 * (1 - bare) + .00010 * gaussian_filter(bare * fine, .6) + .000012 * fine + .00022 * big * .6; under = gaussian_filter(prim, .0011 * px) * (1 - prim); c = times(c, under * .5, .55, .48, .42) # (the paint's own thickness and its shadow line)
    # crusts, along the edges that stay wet longest
    spots = []
    while len(spots) < 26 * w_ * h_ / .28:
        x, y = rng.uniform(0, w_), rng.uniform(0, h_); i = min(h - 1, int(y * px)), min(w - 1, int(x * px))
        if rng.random() < .10 + 1.2 * float(e[i] < .02) * float(low[i] + .2) and (e[i] < .045): spots.append((x, y, .0022 + .0085 * rng.random() ** 2.6))
    L, kd = lichen(h, w, px, spots, seed + 60); return crusted(c, r, H, L * sm(q, 1.6, .9), kd, h, w, px, seed + 70)
def steelback(S, w_, h_, ang, seed, pellets=(), bolts=(), hole=()):
    """Its back: grey primer that never saw the sun, the dents standing out of it."""
    px = S.px; h, w = S.size(w_, h_); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / px; e = np.minimum(np.minimum(xx, w_ - xx), np.minimum(yy, h_ - yy)); big, mid, fine, tiny = N(h, w, .16 * px, 4, seed), N(h, w, .03 * px, 4, seed + 1), N(h, w, .006 * px, 4, seed + 2), N(h, w, .0016 * px, 2, seed + 3); H = np.zeros((h, w), np.float32)
    q = 1.4 * np.exp(-e / .003) + .85 * np.exp(-e / .02) + .26 * mid + .22 * fine + .30 * big; kn = np.zeros((h, w), np.float32)
    for x, y, r, k in pellets: d = np.hypot(xx - (w_ - x), yy - y); H += r * .30 * k * np.exp(-(d / (r * .66)) ** 2); kn = np.maximum(kn, 1.3 * k * np.exp(-(d / (r * .7)) ** 2))
    for x, y, r in list(bolts) + list(hole): d = np.hypot(xx - (w_ - x), yy - y); kn = np.maximum(kn, 1.3 * sm(d, r * 1.8, r * .9))
    q = np.maximum(q, kn); bare = sm(q, .78, .95); c = A(.135, .142, .138) * (1 + .06 * mid + .05 * fine + .04 * tiny)[..., None]; c = times(c, sm(big, -.6, 1.5) * .6, .80, .78, .68); tr = runs(np.clip(bare * sm(mid, -.5, 1), 0, 1), px, -ang, .14, seed + 4); c = times(c, sm(q, .45, .8) * .8, .74, .46, .24); c = over(c, tr * .5, .15, .062, .024); c = over(c, bare, rusted(S, h, w, 97 * seed, 411 * seed, 1.0)); r = .62 + .05 * fine + .25 * bare
    for x, y, rr in hole: c = over(c, sm(np.hypot(xx - (w_ - x), yy - y), rr * 1.02, rr * .9), .006, .006, .007)
    g = sm(.7 * mid + .5 * big + .3 * fine + 1.1 * sm(e, .02, 0), 1.3, 2.4); c = over(c, g * .6, .10, .12, .045); H += .00008 * (1 - bare) + .0001 * bare * fine + .00003 * fine; return c, np.maximum(r, .9 * g), H

# ---- the post ------------------------------------------------------------------------
def oldpost(S, font):
    """The post's four sides laid out side by side (front, its left, back, its right as one walks round), standing: height PH + PDOWN, top at the top. -> colour, dull, height, relief"""
    px = S.px; W, HT = S.P[3], PH + PDOWN; h, w = round(HT * px), round(W * px); side = W / 4; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / px; z = PH - yy; f = np.minimum(3, (xx / side).astype(int)); u = xx - f * side - side / 2 # (u: across a side from its middle, as one looks at it)
    k = S.pic("rough_wood", "c", "4k", 1.15); c, n, r = np.zeros((h, w, 3), np.float32), np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32); sw = math.ceil(w / 4) + 2
    for i, (dx, dy) in enumerate(((.10, .22), (.66, .75), (.34, .5), (.86, .05))):
        a, b = round(i * side * px), min(w, round((i + 1) * side * px)); c[:, a:b] = S.fill(k, h, b - a, dx * px, dy * px); n[:, a:b] = S.fill(S.pic("rough_wood", "n", "4k", 1.15), h, b - a, dx * px, dy * px); r[:, a:b] = S.fill(S.pic("rough_wood", "r", "4k", 1.15), h, b - a, dx * px, dy * px)
    g = c.mean(2, keepdims=True); c = (g + (c - g) * .55) * (.235 / c.mean()); c = .235 * np.maximum(c / .235, .02) ** 1.12; c = c / np.sqrt(1 + (c / .46) ** 2); big, mid, fine = N(h, w, .22 * px, 4, 5, .5), N(h, w, .035 * px, 4, 6, .6), N(h, w, .006 * px, 3, 7, .5); fib = N(h, w, .05 * px, 4, 8, .045); H = np.zeros((h, w), np.float32); c *= (1 + .10 * big + .07 * mid + .08 * fib)[..., None]; r = np.clip(.72 + .3 * r, 0, 1)
    # checks: long cracks that open along the grain, each wandering a little, dark and deep
    rng = np.random.default_rng(12); deep = np.zeros((h, w), np.float32)
    for i in range(4):
        for _ in range(9):
            x0, z0, L, wd = rng.uniform(-.045, .045), rng.uniform(.1, 2.9), rng.uniform(.15, 1.1), rng.uniform(.0006, .0026); t = np.clip((z - z0) / (L / 2), -1, 1); line = x0 + .006 * np.sin(z * 3.1 + _ * 2 + i) + .0016 * np.sin(z * 19 + _); o = np.abs(u - line) + (f != i) * 9; wt = wd * np.sqrt(np.maximum(1 - t * t, 1e-6)); k_ = sm(o + .0003 * fine * (t * t < .97), wt, wt * .2); deep = np.maximum(deep, k_); H -= .0012 * k_ * min(1, wd / .0015)
    c = times(c, deep * .9, .16, .14, .12)
    # rot and wet from the ground up, green on the side away from the sun; silver where the sun has it
    foot = sm(z + .06 * mid + .10 * big, .52, .02); c = times(c, foot * .8, .42, .39, .33); moss = sm(.8 * mid + .5 * big + .35 * fine + 1.9 * sm(z, .8, .0) + .55 * (f == 0) + .5 * (f == 1) - .4 * (f == 2), 1.9, 2.9); mc = S.fill(S.pic("moss_wood", "c", "2k", .8), h, w, 40, 90); mg = mc.mean(2, keepdims=True); mc = (mg + (mc - mg) * .5); mc = mc / mc.mean() * .052 * A(1.02, 1.0, .82); c = over(c, moss * .80, mc); H += .0013 * moss * (1 + .5 * fine); r = np.maximum(r, .95 * moss)
    alg = sm(.6 * mid + .8 * big + 1.1 * sm(z, 1.6, .2) + .5 * (f < 2), 1.2, 2.6); c = over(c, alg * .34, .085, .098, .045); c = times(c, sm(z, 2.80, 2.95) * .55, .55, .52, .48)
    fr = f == 0 # ---- its front: an older sign was here
    for ang in (.60, -.60): # (two blades, laid flatter than the new ones: the wood they covered is paler and browner, a line of paint and dirt along their edges)
        o = (z - 2.36) * math.cos(ang) - u * math.sin(ang) + .0012 * fine; k_ = sm(np.abs(o), .096, .0935) * fr; c = over(c, k_ * .46, c * A(1.42, 1.22, .96)); ln = np.exp(-((np.abs(o) - .0965) / .0016) ** 2) * fr * sm(mid + .8 * fine, -.9, .8); c = over(c, ln * .75, .46, .45, .41); H += .0002 * ln; c = times(c, np.exp(-((np.abs(o) - .101) / .004) ** 2) * fr * .6, .5, .46, .4)
    src = np.zeros((h, w), np.float32)
    for x, y, rad in ((.018, 2.39, .0062), (-.02, 2.33, .0062)): d = np.hypot(u - x, z - y) + (f != 0) * 9; c = over(c, sm(d, rad, rad * .8), .012, .010, .008); H -= .004 * sm(d, rad, rad * .6); c = times(c, sm(d, rad * 2.4, rad) * .6, .5, .36, .26); src = np.maximum(src, sm(d, rad * 1.4, rad) * .9)
    # below the new sign's bolts, and round nails whose notices have gone (a corner of paper still under one)
    for x, y in ((.0, 2.41), (.0, 2.05), (.0, 1.835)): src = np.maximum(src, sm(np.abs(u - x), .02, .008) * sm(np.abs(z - y), .012, .004) * fr)
    for i, x, y in ((0, -.03, 1.48), (0, .034, 1.475), (0, -.028, 1.21), (0, .03, 1.22), (0, .012, 1.40), (1, .01, 1.52), (3, -.02, 1.35), (3, .025, 1.6), (2, .01, 1.2), (2, -.03, 1.72)):
        d = np.hypot(u - x, z - y) + (f != i) * 9; c = over(c, sm(d, .0042, .0032), .10, .042, .018); H += .0008 * sm(d, .0045, .002); c = times(c, sm(d, .012, .003) * .7, .5, .38, .3); src = np.maximum(src, sm(d, .005, .003))
    for x, y, a, b, t in ((-.027, 1.47, .017, .013, .3), (.031, 1.21, .012, .016, -.4)):
        X, Y = (u - x) * math.cos(t) + (z - y) * math.sin(t), -(u - x) * math.sin(t) + (z - y) * math.cos(t); k_ = sm(np.maximum(np.abs(X) / a, np.abs(Y) / b) + .16 * mid + .05 * fine, 1.0, .93) * fr; c = over(c, k_ * .92, A(.40, .36, .27) * (1 + .08 * mid + .1 * fine)[..., None]); H += .0002 * k_
    ST = (.004, .56, 1.52, .0255) # ---- the reflecting strip: middle, foot, top, half its width; its lower part has let go and hangs (crossing.py), glue and dirt where it was
    o = np.abs(u - ST[0] - .0015 * np.sin(z * 3)); there = sm(o, ST[3], ST[3] - .0006) * fr * sm(z, ST[2], ST[2] - .0008); on = there * sm(z + .012 * mid + .004 * fine, ST[1] + .335, ST[1] + .345); glue = there * sm(z, ST[1], ST[1] + .002) * (1 - on); c = over(c, glue * (.34 + .2 * sm(mid + fine, -.5, 1.2)), .30, .27, .19); H += .00012 * glue
    hx = np.abs(((xx * 150 + yy * 86) % 1) - .5) + np.abs(((xx * 150 - yy * 86) % 1) - .5); sc = A(.47, .475, .46) * (.90 + .16 * hx + .05 * mid)[..., None]; sc = times(sc, sm(.7 * big + .7 * mid + .3 * fine, .1, 1.6) * .8, .60, .56, .44); cr, _ = craze(h, w, .010 * px, 77, .5); sc = times(sc, sm(cr, .0004 * px + .4, 0) * sm(mid, -.6, .8) * .8, .35, .3, .24); ch = sm(o, ST[3] - .0065, ST[3]) * 1.0 + .5 * fine + .45 * mid; on = on * (1 - sm(ch, 1.25, 1.5)); c = over(c, on, sc); r = r * (1 - on) + .40 * on; H = H * (1 - .75 * on) + .00035 * on; n[..., :2] *= (1 - .8 * on)[..., None]
    tr = np.zeros((h, w), np.float32)
    for i in range(4): a, b = round(i * side * px), min(w, round((i + 1) * side * px)); tr[:, a:b] = runs(src[:, a:b], px, 0, .20, 50 + i)
    c = times(c, tr * .85, .52, .33, .20); c = over(c, tr ** 2 * .4, .085, .033, .013)
    spots = [(x, y, .003 + .013 * v ** 2.2) for x, y, v in rng.random((70, 3)) * A(W, 2.6, 1)]; L, kd = lichen(h, w, px, spots, 91); return (*crusted(c, r, H, L * (1 - on) * sm(z, .2, .5), kd, h, w, px, 92), n * A(1.15, 1.15, 1))

def milepost(S, font):
    """A concrete post of four sides, once whitewashed: its number sunk and painted, corners knocked off to the stones in it, iron coming through."""
    px = S.px; h, w = S.size(*S.lay["MP"][2:]); W, HT = S.lay["MP"][2:]; side = W / 4; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / px; z = HT - yy - .06; f = np.minimum(3, (xx / side).astype(int)); u = xx - f * side - side / 2; e = side / 2 - np.abs(u); con = S.fill(S.pic("concrete_wall_008", "c", "2k", .7), h, w, 60, 300); con = con / con.mean() * .23
    big, mid, fine, tiny = N(h, w, .16 * px, 4, 21), N(h, w, .03 * px, 4, 22), N(h, w, .0055 * px, 4, 23), N(h, w, .0018 * px, 2, 24); c = con * (1 + .08 * mid + .10 * fine)[..., None]; H = .00016 * fine + .0001 * tiny; r = np.full((h, w), .92, np.float32)
    pop = sm(tiny + .8 * fine, 2.1, 2.7); c = times(c, pop * .8, .3, .28, .25); H -= .0009 * pop
    q = 1.0 * np.exp(-e / .007) + .28 * mid + .26 * fine + .34 * big + .9 * sm(z, .22, .0) + .3 * sm(z, .80, .9); lime = sm(q, .62, .48); ink = words(h, w, px, font, [(t, side * (i + .5), HT - .06 - y, hi, wd, 0) for i in (0, 2) for t, y, hi, wd in (("2", .70, .115, .062), ("1", .555, .115, .026), ("7", .41, .115, .062))]); ink = sm(gaussian_filter(ink, .0008 * px) + .05 * fine, .4, .6)
    c = over(c, lime * .86, A(.57, .555, .50) * (1 + .05 * mid + .05 * tiny)[..., None]); c = times(c, sm(.6 * big + .7 * mid, -.2, 1.8) * .55, .68, .65, .52); H -= .0028 * gaussian_filter(ink, .0011 * px); c = over(c, ink * sm(q + .25 * fine, .85, .55) * .88, .034, .033, .033)
    chip = sm(1.7 * np.exp(-e / .006) + .50 * mid + .32 * big + .2 * fine, 1.55, 1.75); st, isle = craze(h, w, .008 * px, 27, 1.1); agg = con * (.55 + .9 * isle)[..., None] * sm(st, 0, .0012 * px)[..., None] ** .5 * 1.1; c = over(c, chip, agg); H += chip * (-.0022 + .0011 * sm(st, 0, .002 * px))
    bar = sm(np.abs(u - .026 * np.sign(u)) + .002 * mid, .0035, .001) * sm(np.abs(z - .30), .16, .05) * (f == 1) * sm(mid, -.6, .3); crackv = sm(np.abs(u - .026 - .003 * np.sin(z * 21) - .002 * mid), .0011, .0003) * sm(np.abs(z - .34), .30, .22) * (f == 1); c = times(c, crackv * .9, .15, .12, .1); H -= .002 * crackv; tr = runs(np.clip(bar + crackv * .6 * sm(mid, 0, 1), 0, 1), px, 0, .12, 28); c = times(c, tr, .74, .42, .2); c = over(c, tr ** 2 * .5, .17, .062, .02)
    damp = sm(z + .05 * mid + .05 * big, .30, .0); c = times(c, damp * .85, .42, .40, .33); g = sm(.8 * mid + .5 * big + .3 * fine + 1.6 * sm(z, .45, 0) + .9 * sm(z, .82, .92) + .4 * (f < 2), 1.5, 2.7); c = over(c, g * .62, A(.092, .100, .052) * (1 + .22 * fine + .15 * mid)[..., None]); H += .0004 * g * fine
    rng = np.random.default_rng(29); L, kd = lichen(h, w, px, [(x, y, .003 + .016 * v ** 2.2) for x, y, v in rng.random((64, 3)) * A(W, HT * .86, 1)], 30); return crusted(c, r, H, L, kd, h, w, px, 31)

def sign(S, font):
    S.lay = SIGN; S.P = SIGN["P1"]; rng = np.random.default_rng(4); W, h_ = BL, BW; D = math.pi / 4
    bolt = lambda: [(W / 2 - .027, h_ / 2 - .027, .0135), (W / 2 + .027, h_ / 2 + .027, .0135)]
    shot = lambda n, cx, cy, s, seed: [(float(np.clip(a, .02, W - .02)), float(np.clip(b, .015, h_ - .015)), .0026 + .0018 * c, .55 + .45 * d) for a, b, c, d in (lambda r: zip(r.normal(cx, s, n), r.normal(cy, s * .55, n), r.random(n), r.random(n)))(np.random.default_rng(seed))]
    small = [(x, y, .0032) for x in (.05, W - .05) for y in (h_ / 2,)]
    # the letters: five inches high and more, words well apart from the bolts
    CP = shot(9, .93, .12, .085, 9) + shot(5, .22, .11, .10, 10); RP = shot(12, .27, .12, .075, 11) + shot(4, .98, .1, .09, 14); CH, RH = [(.835, .072, .0042)], [(.171, .168, .0042)]
    def cell(key, a, w, h): # (a plate lies in the middle of its patch)
        x, y, cw, ch = SIGN[key]; S.put((x + (cw - w) / 2, y + (ch - h) / 2, w, h), a[0], a[1], a[2])
    cell("CF", enamel(S, W, h_, font, [("CROSSING", W / 2, h_ / 2, .134, 1.085, 0)], D, 3, [(W - x, y, r) for x, y, r in bolt()] + small, CP, CH, [(.60, .035, .80, .215, .0016, .95), (.625, .03, .815, .20, .0009, .6), (.575, .06, .74, .216, .0007, .5), (.08, .17, .31, .13, .0011, .8), (1.02, .02, 1.16, .10, .0007, .55)], .02, bent=[(1.19, .03, .05, .5)]), W, h_)
    cell("RF", enamel(S, W, h_, font, [("RAIL", .262, h_ / 2, .134, .395, 0), ("ROAD", W - .262, h_ / 2, .134, .425, 0)], -D, 8, bolt() + small, RP, RH, [(.86, .20, 1.13, .06, .0013, .9), (.885, .206, 1.12, .085, .0007, .55), (.33, .02, .40, .18, .0008, .6)], .07, bent=[(.03, .20, .07, .7)]), W, h_)
    cell("CB", steelback(S, W, h_, -D, 13, CP, small, CH), W, h_); cell("RB", steelback(S, W, h_, D, 14, RP, small, RH), W, h_)
    tw, th = .26, .20; cell("TF", enamel(S, tw, th, font, [("1", tw / 2, .067, .082, .031, 0), ("TRACK", tw / 2, .153, .044, .190, 0)], 0, 17, [(tw / 2 + .034, .013, .0062), (tw / 2 - .034, th - .013, .0062)], [(.21, .06, .0032, 1.0), (.06, .13, .003, .8), (.232, .15, .0028, .7)], (), [(.02, .05, .12, .035, .0007, .7)], .05, .010), tw, th); cell("TB", steelback(S, tw, th, 0, 18, [(.21, .06, .0032, 1.0), (.06, .13, .003, .8)], [(tw / 2 + .034, .013, .0062), (tw / 2 - .034, th - .013, .0062)]), tw, th)
    c, r, H, n = oldpost(S, font); turn = lambda a: np.rot90(a, 1) # (it lies on its side: its top to the left)
    c, r, H, n = turn(c), turn(r), turn(H), turn(n); n = np.stack([-n[..., 1], n[..., 0], n[..., 2]], -1); m = round(1.55 * S.px); ov = round(.03 * S.px)
    for key, a, b in (("P1", 0, m + ov), ("P2", m, c.shape[1])): S.put(SIGN[key][:2], c[:, a:b], r[:, a:b], H[:, a:b], n[:, a:b])
    S.put(SIGN["MP"], *milepost(S, font))
    # small things: black iron, the strip's own skin, the post's sawn top, earth, dead grass
    h, w = S.size(*SIGN["IRON"][2:]); i = rusted(S, h, w, 500, 800, .62); S.put(SIGN["IRON"], i, np.full((h, w), .82), .0004 * N(h, w, .004 * S.px, 4, 2))
    h, w = S.size(*SIGN["STRIP"][2:]); yy, xx = np.mgrid[0:h, 0:w] / S.px; hx = np.abs(((xx * 150 + yy * 86) % 1) - .5) + np.abs(((xx * 150 - yy * 86) % 1) - .5); m_, f_ = N(h, w, .03 * S.px, 4, 3), N(h, w, .005 * S.px, 3, 4); cr, _ = craze(h, w, .009 * S.px, 5); front = times(A(.45, .455, .44) * (.9 + .16 * hx + .06 * m_)[..., None], sm(cr, .8, 0) * .8 + .3 * sm(m_, 0, 1.5), .4, .35, .28); back = A(.27, .24, .165) * (1 + .15 * m_ + .15 * f_)[..., None]; S.put(SIGN["STRIP"], np.where((xx < SIGN["STRIP"][2] / 2)[..., None], front, back), np.where(xx < .03, .42, .9), .0001 * f_)
    h, w = S.size(*SIGN["END"][2:]); yy, xx = np.mgrid[0:h, 0:w] / S.px; X, Y = xx - .025, yy - .10; R = np.hypot(X, Y) + .0016 * N(h, w, .03 * S.px, 3, 6); T_ = np.arctan2(Y, X); ring = .5 + .5 * np.sin(R * 2100 + 5 * np.sin(R * 90)); f_ = N(h, w, .004 * S.px, 4, 7); cr = np.zeros((h, w), np.float32)
    for a, wd, r0 in ((-.5, .02, .02), (-.95, .035, .03), (-1.3, .015, .05), (-.2, .018, .045), (-.72, .012, .07)): cr = np.maximum(cr, sm(np.abs(T_ - a + .02 * np.sin(R * 160)) * R, wd * .10, 0) * sm(R, r0, r0 + .02))
    e_ = A(.175, .165, .150) * (.62 + .5 * ring ** 2 + .13 * f_)[..., None]; e_ = times(e_, cr, .12, .1, .09); gr = sm(N(h, w, .03 * S.px, 4, 9) + .4 * f_, .2, 1.4); e_ = over(e_, gr * .6, .075, .09, .03); S.put(SIGN["END"], e_, np.full((h, w), .94), .0007 * ring - .0025 * cr + .0004 * gr * f_)
    h, w = S.size(*SIGN["EARTH"][2:]); a, b, d = N(h, w, .02 * S.px, 4, 10), N(h, w, .005 * S.px, 4, 11), N(h, w, .002 * S.px, 2, 12); st, isle = craze(h, w, .007 * S.px, 13, 1.1); peb = (isle > .78) * sm(st, 0, .0015 * S.px); e_ = A(.055, .043, .031) * np.clip(1 + .22 * a + .3 * b + .2 * d, .3, 2.2)[..., None]; e_ = over(e_, peb * .8, A(.12, .115, .10) * (.6 + 2 * (isle[..., None] - .78) * 4)); S.put(SIGN["EARTH"], e_, np.full((h, w), .95), .0011 * b + .0006 * d + .002 * peb)
    h, w = S.size(*SIGN["STRAW"][2:]); yy, xx = np.mgrid[0:h, 0:w] / S.px; k = N(h, w, .06 * S.px, 4, 14, .04); hue = np.repeat(np.repeat(np.random.default_rng(3).random((1, 10, 1)), h, 0), math.ceil(w / 10), 1)[:, :w]; e_ = (A(.25, .20, .105) * (1 - hue) + A(.12, .125, .05) * hue) * (1 + .22 * k)[..., None] * (.35 + .75 * sm(yy, .30, .10))[..., None]; S.put(SIGN["STRAW"], e_, np.full((h, w), .8), .0002 * k)

if __name__ == "__main__":
    src, font, out, which = sys.argv[1:5]; T = int(sys.argv[5]) if len(sys.argv) > 5 else 4096
    lay = dict(sign=SIGN)[which]; S = Sheet(src, lay["M"], T); globals()[which](S, font); S.save(out, "cross-" + which)
