# The map on the wall: Montana's own mountains and rivers under old ink. Heights: USGS 3DEP; rivers and lakes:
# USGS National Map hydrography (both public domain), brought onto the outline of desk2/map.js (Albers).
#   python3 map.py mt.tif hydro.png ink.png out  (out.png, out-n.png: a sheet for wear)  ink.png: outline and name, drawn by a page with drawMap's old lines
#         mt.tif: 3DEP exportImage, -119.5,42.5..-101.5,50.5, 2700x1500 F32
#                                                  hydro.png: USGSHydroCached tiles z 7, x 21..27, y 43..47
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as I
W, H = 2048, 1338; CX, CY, KK = (193.3 + 376.9) / 2, (39 + 155.7) / 2, 1005 * .8 / 183.6 * W / 1005 # (as drawMap lays the outline)
E = np.asarray(Image.open(sys.argv[1]), np.float32); E = np.where(E < -100, np.nan, E); HY = np.asarray(Image.open(sys.argv[2]).convert("RGBA"), np.float32) / 255
r = math.radians; n = (math.sin(r(29.5)) + math.sin(r(45.5))) / 2; c = math.cos(r(29.5)) ** 2 + 2 * n * math.sin(r(29.5)); q = lambda p: np.sqrt(c - 2 * n * np.sin(np.radians(p))) / n
s = np.array([1.29993422e+03, 2.86256745e-01, 4.97861704e+02, 3.32494568e+02])
def onto(lo, la): th = n * np.radians(lo + 96); x, y = q(la) * np.sin(th), -(q(37.5) - q(la) * np.cos(th)); return ((s[0] * x + s[1] * y + s[2] - CX) * KK + W / 2, (s[0] * y - s[1] * x + s[3] - CY) * KK + H / 2)
Y, X = np.mgrid[0:H, 0:W].astype(float); u, v = (X + .5 - W / 2) / KK + CX - s[2], (Y + .5 - H / 2) / KK + CY - s[3]; d = s[0] ** 2 + s[1] ** 2; x, y = (s[0] * u - s[1] * v) / d, (s[1] * u + s[0] * v) / d; b = y + q(37.5); rho = np.hypot(x, b); LO = np.degrees(np.arctan2(x, b) / n) - 96; LA = np.degrees(np.arcsin((c - (rho * n) ** 2) / (2 * n)))
hole = np.isnan(E); E0 = np.where(hole, 900, E); px, py = (LO + 119.5) * 150, (50.5 - LA) * 187.5; Z = I.map_coordinates(I.gaussian_filter(E0, .7), [py, px], order=1, mode="nearest"); land = 1 - I.map_coordinates(hole.astype(np.float32), [py, px], order=1, mode="nearest")
print("no heights:", round(float(hole.mean()), 3), Z.min(), Z.max())
gy, gx = np.gradient(Z); k = .017; hs = 0
for az, w in ((315, .62), (270, .2), (0, .18)): a = r(az); L = np.array([math.sin(a) * .72, -math.cos(a) * .72, .69]); hs = hs + w * np.clip((-gx * k * L[0] - gy * k * L[1] + L[2]) / np.sqrt(1 + (gx * k) ** 2 + (gy * k) ** 2), 0, 1.2)
hs = hs / .69; g = np.random.default_rng(4); nz = lambda sg: (lambda a: (a - a.mean()) / a.std())(I.gaussian_filter(g.standard_normal((H, W)), sg, mode="reflect"))
paper = np.array((.80, .70, .52)) * (1 + .028 * nz(70) + .016 * nz(14) + .013 * nz(1.2) + .012 * nz((.8, 7)))[..., None]
st = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1)); lay = lambda *P: np.stack([np.interp(Z, [p[0] for p in P], [p[1][i] for p in P]) for i in range(3)], -1)
tint = lay((500, (.80, .86, .72)), (900, (.90, .92, .74)), (1300, (.99, .93, .74)), (1800, (.95, .80, .60)), (2400, (.86, .67, .50)), (3000, (.93, .84, .74)), (3700, (1.04, 1.02, .98)))
C = paper * (1 + (tint / .9 - 1) * .85 * land[..., None]); C *= (1 + (np.clip(hs, .25, 1.45) - 1) * .78 * land)[..., None] ** np.array((.9, 1.0, 1.1))
P2 = 2 ** 7 * 256; hx = (LO + 180) / 360 * P2 - 21 * 256; hy = (1 - np.arcsinh(np.tan(np.radians(LA))) / math.pi) / 2 * P2 - 43 * 256; A = HY[..., 3] * (1 - st(.86, .97, HY[..., 0])); # (without the white round the names)
big = lambda a: I.map_coordinates(a, [hy - .5, hx - .5], order=1, mode="nearest"); a = np.clip(big(A) * 1.25, 0, 1); lum = big(HY[..., :3].mean(-1) * A) / np.maximum(big(A), 1e-3)
blue = np.array((.20, .33, .37)); lake = np.array((.42, .53, .52)); ink = np.where((lum > .8)[..., None], lake, blue); C = C * (1 - a[..., None] * .82) + ink * a[..., None] * .82
im = Image.fromarray((np.clip(C, 0, 1) * 255).astype(np.uint8)); big_ = im.resize((W * 2, H * 2), Image.LANCZOS); D = ImageDraw.Draw(big_); F = "/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf"; f = lambda k, z: ImageFont.truetype(F % k, z * 2); INK = (62, 34, 20)
for lo in range(-120, -100): # the graticule, hair fine
    D.line([tuple(2 * t for t in onto(lo, la)) for la in np.arange(42, 51.01, .25)], fill=(120, 92, 62), width=1)
for la in range(43, 51): D.line([tuple(2 * t for t in onto(lo, la)) for lo in np.arange(-120, -100.9, .25)], fill=(120, 92, 62), width=1)
def town(name, lo, la, z=19, cap=False, side=1, dy=0):
    x_, y_ = onto(lo, la); x_, y_ = x_ * 2, y_ * 2; q_ = 9 if cap else 6; D.ellipse((x_ - q_, y_ - q_, x_ + q_, y_ + q_), fill=(236, 214, 170), outline=INK, width=3)
    if cap: D.ellipse((x_ - 3, y_ - 3, x_ + 3, y_ + 3), fill=INK)
    D.text((x_ + side * 16, y_ + dy * 2), name, font=f("Bold" if cap else "Regular", z), fill=INK, anchor="lm" if side > 0 else "rm", stroke_width=3, stroke_fill=(214, 186, 140))
for t in (("Billings", -108.50, 45.78, 22), ("Missoula", -113.99, 46.87, 22, False, 1, -10), ("Bozeman", -111.04, 45.68, 21), ("Great Falls", -111.30, 47.50, 22), ("Helena", -112.04, 46.59, 24, True), ("Butte", -112.53, 46.00, 21, False, -1), ("Kalispell", -114.31, 48.20, 21), ("Havre", -109.68, 48.55, 19), ("Glasgow", -106.64, 48.20, 19), ("Miles City", -105.84, 46.41, 19), ("Glendive", -104.71, 47.11, 19, False, -1), ("Livingston", -110.56, 45.66, 17, False, 1, 14), ("Dillon", -112.64, 45.22, 18), ("Whitefish", -114.34, 48.41, 17, False, 1, -10), ("Browning", -113.01, 48.56, 17), ("Red Lodge", -109.25, 45.19, 17), ("Hamilton", -114.16, 46.25, 17), ("Libby", -115.55, 48.39, 17), ("Wolf Point", -105.64, 48.09, 17, False, 1, 8), ("Sidney", -104.16, 47.72, 17, False, -1), ("Hardin", -107.61, 45.73, 17), ("Roundup", -108.54, 46.45, 17), ("Shelby", -111.86, 48.51, 17)): town(*t)
def spread(text, lo, la, z, gap, turn=0, col=(96, 62, 38)): # names of ranges and neighbours, letters set wide
    ft = f("Italic", z); w = sum(D.textlength(ch, ft) + gap for ch in text); t_ = Image.new("RGBA", (int(w) + 20, z * 4), (*col, 0)); td = ImageDraw.Draw(t_); x_ = 10
    for ch in text: td.text((x_, z * 2), ch, font=ft, fill=(*col, 215), anchor="lm"); x_ += D.textlength(ch, ft) + gap
    t_ = t_.rotate(turn, Image.BICUBIC, expand=True); a_, b_ = onto(lo, la); big_.paste(t_, (int(a_ * 2 - t_.width / 2), int(b_ * 2 - t_.height / 2)), t_)
for t in (("BITTERROOT RANGE", -114.75, 46.35, 15, 10, -62), ("LEWIS RANGE", -113.35, 48.28, 14, 7, -52), ("BIG BELT MTS", -111.35, 46.75, 13, 5, -48), ("ABSAROKA RANGE", -110.05, 45.25, 13, 7, -12), ("LITTLE BELT MTS", -110.55, 46.80, 13, 4, -28), ("IDAHO", -115.4, 44.55, 26, 40, 4), ("WYOMING", -108.2, 44.35, 26, 44, -3), ("CANADA", -110.4, 49.55, 26, 60, -2)): spread(*t)
C = np.asarray(big_.resize((W, H), Image.LANCZOS), np.float32) / 255
m = np.minimum(np.minimum(X, W - 1 - X), np.minimum(Y, H - 1 - Y)); rim = 46; keep = (m > rim)[..., None]; C = np.where(keep, C, paper * 1.03) # the margin, its neat line and its ticks
for a_, b_ in ((rim - 3, rim + 1), (rim - 14, rim - 12)): C = np.where(((m >= a_) & (m < b_))[..., None], C * .0 + np.array((.26, .15, .09)), C)
tick = (m >= rim - 12) & (m < rim - 3); alongx = (np.minimum(X, W - 1 - X) > np.minimum(Y, H - 1 - Y)); C = np.where((tick & np.where(alongx, (np.floor(LO * 2) % 2 == 0), (np.floor(LA * 2) % 2 == 0)))[..., None], np.array((.30, .18, .11)), C)
q_ = np.asarray(Image.open(sys.argv[3]).convert("RGBA").resize((W, H)), np.float32) / 255; ia = q_[..., 3:] * (.86 + .10 * np.clip(nz(2.2), -1.5, 1)[..., None]); C = C * (1 - ia) + q_[..., :3] * ia # (ink that did not take everywhere)
HT = .9 * nz(.9) * .02 + .35 * nz(60) + .16 * nz(22)
# the years: folds, a softened middle to each, sun at the edges, two rings of a cup, foxing
for at, ax in ((W * .25, X), (W * .5, X), (W * .75, X), (H * .5, Y)): t_ = ax - at + 1.5 * nz(40); C = C * (1 - .20 * np.exp(-(t_ / 1.6) ** 2) + .10 * np.exp(-((t_ - 3.2) / 2.2) ** 2) - .05 * np.exp(-(t_ / 26) ** 2) + .035 * np.sign(np.sin(at)) * np.clip(t_ / 60, -1, 1) * np.exp(-(t_ / 120) ** 2))[..., None]; HT = HT + 1.6 * np.exp(-np.abs(t_) / 34) * np.sign(math.sin(at * 3.1)); worn = np.exp(-(t_ / 2.6) ** 2) * st(.4, 1.6, nz(9)); C = C * (1 - .6 * worn[..., None]) + .6 * worn[..., None] * np.array((.90, .84, .70))
C *= (1 - .22 * np.exp(-m / 60) * (1 + .3 * nz(30)))[..., None] ** np.array((.7, 1, 1.5)); fox = st(2.3, 3.2, nz(5)) * .35 + st(1.9, 3, nz(22)) * .16; C = C * (1 - fox[..., None] * np.array((.35, .6, .85)))
for cx, cy, rr in ((W * .885, H * .80, 88), (W * .905, H * .825, 90)): t_ = np.hypot(X - cx, Y - cy) - rr + 1.5 * nz(24); C *= (1 - (.26 * np.exp(-(t_ / 3) ** 2) + .05 * (t_ < 0)) * st(-1.6, .6, nz(34)))[..., None] ** np.array((.7, 1.1, 1.6))
C = np.clip(C, 0, 1); H4 = 1336; rough = np.clip(.80 + .05 * nz(6) - .10 * ia[..., 0], .5, 1); K_ = lambda *P: np.stack(P, -1)
Image.fromarray((np.dstack([C, rough])[1:1 + H4] * 255).astype(np.uint8), "RGBA").save(sys.argv[4] + ".png")
gy, gx = np.gradient(HT); N_ = np.dstack([-gx * 1.3, gy * 1.3, np.ones_like(gx)]); N_ /= np.linalg.norm(N_, axis=-1, keepdims=True); Image.fromarray(((N_[1:1 + H4] * .5 + .5) * 255).astype(np.uint8), "RGB").resize((1024, 668), Image.LANCZOS).save(sys.argv[4] + "-n.png")
