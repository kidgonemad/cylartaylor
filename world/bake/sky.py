# The night over the lake as it really stands: the sky over Flathead Lake,
# Montana, on 25 November 2026 at half past seven in the evening, two days
# after full moon. The page looks north-east (as bake/pano.py), so the moon has
# just come up over the range and the north lies to the left.
#   python3 sky.py <folder with near.npy and d3-celestial's data> <world>
# The stars: Hipparcos, through d3-celestial (BSD-3-Clause, LICENSE beside this
# file names it), with the planets that were up; the Milky Way: its outlines
# from there, softened, with the count of the stars laid in; the moon: NASA's
# LRO wide angle mosaic (public domain).
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import astronomy as A
D, WORLD = sys.argv[1:3]; MOON = np.array([-.35, .36, 1.]); MOON /= np.linalg.norm(MOON); BEAR = 45.
obs = A.Observer(47.88, -114.03, 890); t = A.Time.Make(2026, 11, 26, 2, 30, 0)
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
R = A.Rotation_EQJ_HOR(t, obs).rot; R = np.array(R).T # (to north, west, up)
def page(e): # J2000 -> the page: +z north-east, +x to the visitor's left, y up
    h = e @ R.T; az = np.arctan2(-h[..., 1], h[..., 0]) - math.radians(BEAR); r = np.hypot(h[..., 0], h[..., 1]); return np.stack([-np.sin(az) * r, h[..., 2], np.cos(az) * r], -1)
def eq(ra, dec): ra, dec = np.radians(ra), np.radians(dec); return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)
def vec(b): v = A.GeoVector(b, t, True); return np.array([v.x, v.y, v.z])
e = A.Equator(A.Body.Moon, t, obs, False, True); mt = page(eq(e.ra * 15, e.dec)); print("the moon, really", np.round(mt, 3), "here", np.round(MOON, 3), "apart", round(math.degrees(math.acos(mt @ MOON)), 2), "deg")
# (the last few degrees between that moon and the page's: the whole sky turned by them)
ax = np.cross(mt, MOON); s, c = np.linalg.norm(ax), mt @ MOON; ax /= s; Kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); T = np.eye(3) + s * Kx + (1 - c) * Kx @ Kx
here = lambda q: page(q) @ T.T

# ---- the stars
F = json.load(open(f"{D}/stars.8.json"))["features"]
P = [(*f["geometry"]["coordinates"], f["properties"]["mag"], float(f["properties"]["bv"] or .6)) for f in F]; a = np.array(P, float)
for b, m, bv in ((A.Body.Jupiter, None, .85), (A.Body.Saturn, None, 1.), (A.Body.Mars, None, 1.4), (A.Body.Venus, None, .8)):
    v = unit(vec(b)); m = A.Illumination(b, t).mag; a = np.vstack([a, [math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(v[2])), m, bv]]); print(b, round(m, 1), "up" if here(v)[1] > 0 else "down")
d = here(eq(a[:, 0], a[:, 1])); up = (d[:, 1] > -.01) & (a[:, 2] < 7.4) & (d @ MOON < math.cos(.047)); d, m, bv = d[up], a[up, 2], a[up, 3]; o = np.argsort(m); d, m, bv = d[o], m[o], bv[o]
out = np.zeros(len(d), dtype=[("d", "<i2", 3), ("m", "u1"), ("c", "u1")]); out["d"] = np.round(d * 32767); out["m"] = np.clip((m + 3) * 20, 0, 255); out["c"] = np.clip((bv + .4) * 100, 0, 255)
open(f"{WORLD}/models/stars-sky.bin", "wb").write(out.tobytes()); print("stars", len(d), out.nbytes >> 10, "KB")

# ---- the Milky Way, all round and from the skyline to overhead
W, H = 1440, 720; sky = np.zeros((H, W), np.float32); S = 2 # (first on the sky's own grid)
for k, f in enumerate(json.load(open(f"{D}/mw.json"))["features"]):
    lay = np.zeros((H * S, W * S), bool)
    for poly in f["geometry"]["coordinates"]:
        for ring in poly: # (inside is what an odd number of them go round; one that runs all round the sky is closed over the pole)
            r = np.array(ring); lon = np.unwrap(np.radians(r[:, 0])); x = (np.degrees(lon) + 180) / 360 * W * S; y = (90 - r[:, 1]) / 180 * H * S
            if abs(x[-1] - x[0]) > W * S / 2: x = np.r_[x, x[-1], x[0]]; y = np.r_[y, 0, 0]
            im = Image.new("L", (W * S, H * S)); g = ImageDraw.Draw(im)
            for dx in range(-2, 3): g.polygon(list(zip(x + dx * W * S, y)), fill=255)
            lay ^= np.asarray(im) > 0
    im = Image.fromarray(np.uint8(lay) * 255)
    sky += nd.gaussian_filter(np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255, 11 + 2 * k, mode=("nearest", "wrap")) * (.55 + .3 * k)
F = json.load(open(f"{D}/stars.14.json"))["features"]; q = np.array([(*f["geometry"]["coordinates"], f["properties"]["mag"]) for f in F], float); q = q[q[:, 2] > 7.5]
n = np.histogram2d(90 - q[:, 1], q[:, 0], bins=(H, W), range=((0, 180), (-180, 180)))[0]; n /= np.maximum(np.sin(np.radians((np.arange(H) + .5) / 4)), .05)[:, None]
n = nd.gaussian_filter(n, 6, mode=("nearest", "wrap")); n = n / n.mean()
rng = np.random.default_rng(4); V = rng.standard_normal((160,) * 3); V = [nd.gaussian_filter(V, z, mode="wrap") for z in (.8, 1.6, 3.2)]; V = sum(v / v.std() * a for v, a in zip(V, (.45, .7, .8)))
Q = eq((np.arange(W) + .5) / 4 - 180, 0 * np.arange(W))[None] * np.cos(np.radians(90 - (np.arange(H) + .5) / 4))[:, None, None]; Q[..., 2] = np.sin(np.radians(90 - (np.arange(H) + .5) / 4))[:, None]
fine = nd.map_coordinates(V, [(Q[..., i] * 78 + 80) for i in range(3)], order=1, mode="grid-wrap")
glow = sky * (.55 + .45 * np.clip(n, .3, 2.6)) * np.clip(1 + .3 * fine, .35, 2)
w, h = 1024, 256; az = ((np.arange(w) + .5) / w - .5) * 2 * np.pi; al = (1 - (np.arange(h) + .5) / h) * np.pi / 2; AZ, AL = np.meshgrid(az, al)
p = np.stack([np.sin(AZ) * np.cos(AL), np.sin(AL), np.cos(AZ) * np.cos(AL)], -1); back = p @ T # (u = 0.5 + atan(x, z) / 2 pi, v from overhead down)
hor = back; az2 = np.arctan2(-hor[..., 0], hor[..., 2]) + math.radians(BEAR); rr = np.hypot(hor[..., 0], hor[..., 2]); e = np.stack([np.cos(az2) * rr, -np.sin(az2) * rr, hor[..., 1]], -1) @ R
ra, de = np.degrees(np.arctan2(e[..., 1], e[..., 0])), np.degrees(np.arcsin(np.clip(e[..., 2], -1, 1)))
m = nd.map_coordinates(glow, [(90 - de) / 180 * H - .5, (ra + 180) / 360 * W - .5], order=1, mode="grid-wrap"); m /= np.percentile(m, 99.7)
Image.fromarray(np.uint8(np.clip(m, 0, 1) ** .6 * 255)).save(f"{WORLD}/textures/milk.webp", quality=88)

# ---- the moon's face, as it hangs there: up is up
near = np.load(f"{D}/near.npy").astype(np.float32); X0, K, PW, PH = 24576, 16, 109164, 54582; near[near < 1] = near[near > 1].mean()
N = 1024; y, x = np.mgrid[0:N, 0:N]; u = (x + .5) / N * 2 - 1; v = 1 - (y + .5) / N * 2; u, v = u * 1.02, v * 1.02; r2 = u * u + v * v; w_ = np.sqrt(np.clip(1 - r2, 0, 1))
O = unit(vec(A.Body.Moon)); zen = np.array([0., 0., 1.]) @ R # (from here to the moon; straight up, in J2000)
U = unit(zen - (zen @ O) * O); L = np.cross(O, U) # (right, as one looks at it)
n3 = u[..., None] * L + v[..., None] * U - w_[..., None] * O
axis = A.RotationAxis(A.Body.Moon, t); po = eq(axis.ra * 15, axis.dec); nd_ = unit(np.cross([0, 0, 1.], po)); s_ = math.radians(axis.spin); x0 = nd_ * math.cos(s_) + np.cross(po, nd_) * math.sin(s_); y0 = np.cross(po, x0)
lat = np.degrees(np.arcsin(np.clip(n3 @ po, -1, 1))); lon = np.degrees(np.arctan2(n3 @ y0, n3 @ x0)); print("the middle of its face", round(float(lon[N // 2, N // 2]), 1), round(float(lat[N // 2, N // 2]), 1))
img = nd.map_coordinates(near, [np.clip((90 - lat) / 180 * PH / K, 0, near.shape[0] - 2), np.clip(((lon + 180) / 360 * PW - X0) / K, 0, near.shape[1] - 2)], order=1)
sun = unit(vec(A.Body.Sun) - vec(A.Body.Moon)); mu0 = np.clip(n3 @ sun, 0, 1); f = 2 * mu0 / (mu0 + w_ + 1e-3) * np.where(mu0 > 0, 1, 0) # (dust throws light back: bright to the rim)
img = np.clip((img / np.percentile(img[r2 < .9], 97)), 0, 1.25) ** 1.35 * np.clip(f, 0, 1.35) ** .8 * np.clip((1 - np.sqrt(r2)) / .012, 0, 1)
print("lit", round(float((mu0[r2 < 1] > 0).mean()), 2)); Image.fromarray(np.uint8(np.clip(img / 1.2, 0, 1) ** (1 / 2.2) * 255)).save(f"{WORLD}/textures/moon.webp", quality=90)
