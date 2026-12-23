# The range across the lake: Lake McDonald, Montana, as it stands seen from
# Apgar, out of the US Geological Survey's elevation data (3DEP, public
# domain), cut down to the faces that show and coloured for a night with the
# moon where the page has it. python3 range.py out.bin (fetches the data once)
import sys, os, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage as nd
URL = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=-114.40,48.38,-113.40,48.90&bboxSR=4326&imageSR=4326&size=1200,940&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image"
DEM = os.environ.get("DEM", "dem1.tif")
if not os.path.exists(DEM): urllib.request.urlretrieve(URL, DEM)
a = np.array(Image.open(DEM)).astype(float); H, W = a.shape
DEG = 1 / 1200; LON0 = -114.40; LAT1 = 48.64 + 0.5 * H * DEG; LAT, LON, R, LAKE = 48.535, -113.985, 6371000, 961.0
BEAR, UP = np.radians(45), 2.3
def height(e, n):  # metres east and north of the shore
    la, lo = LAT + np.degrees(n / R), LON + np.degrees(e / R / np.cos(np.radians(LAT)))
    return nd.map_coordinates(a, [(LAT1 - la) / DEG - .5, (lo - LON0) / DEG - .5], order=1, mode="nearest") - LAKE
az = np.radians(np.arange(-104, 104.01, 0.32)); r = np.geomspace(900, 33000, 118); A, D = np.meshgrid(az, r)
E, N = D * np.sin(BEAR + A), D * np.cos(BEAR + A)
h = height(E, N)
d = 45.0; gx, gy = (height(E + d, N) - height(E - d, N)) / (2 * d), (height(E, N + d) - height(E, N - d)) / (2 * d)
n = np.dstack([-gx * 1.2, -gy * 1.2, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
mb, me = BEAR + np.radians(19.3), np.radians(18.8); m = np.array([np.sin(mb) * np.cos(me), np.cos(mb) * np.cos(me), np.sin(me)])
lit = np.clip((n * m).sum(2), 0, 1); clear = np.ones_like(h)
for s in np.geomspace(150, 9000, 26): clear = np.minimum(clear, np.clip(1 - (height(E + m[0] * s / np.cos(me), N + m[1] * s / np.cos(me)) - h - s * np.tan(me)) / 60, 0, 1))
lit *= clear
# what stands there: forest to about 1,900 m, rock over it, snow lying high up where it is not too steep
el = h + LAKE; rough = nd.gaussian_filter(np.random.default_rng(3).normal(size=h.shape), 1.5); rough /= rough.std()
steep = 1 - n[..., 2]; snow = np.clip((el - 1820 + rough * 90) / 260, 0, 1) * np.clip(1.25 - steep * 2.3, 0, 1); rock = np.clip((el - 1640 + rough * 120) / 240, 0, 1)
mix = lambda p, q, k: p + (np.array(q) - p) * k[..., None]
base = mix(mix(np.zeros(h.shape + (3,)) + [.0005, .0008, .0012], [.0013, .0016, .0023], rock), [.0085, .0105, .0155], snow)
glow = mix(mix(np.zeros(h.shape + (3,)) + [.0022, .003, .0038], [.0095, .0115, .015], rock), [.125, .145, .185], snow)
col = base * (1 + .12 * rough[..., None]) + glow * lit[..., None]
haze = 1 - np.exp(-(D - 900) / 27000); low = np.exp(-np.maximum(h, 0) / 420)
haze = np.clip(haze + low * .42 * np.clip(D / 9000, 0, 1), 0, .93)
col = col + (np.array([.0031, .0042, .0074]) - col) * haze[..., None]
# as the eye has it: the heights drawn up a little, the near hill on the right held down
e = np.degrees(np.arctan2((h - D ** 2 / (2 * R) * .87) * UP, D)); e = np.where(e > 11, 11 + (e - 11) * .22, e)
rw = 228 + 1180 * ((D - 900) / (33000 - 900)) ** .62; y = np.tan(np.radians(e)) * rw
x, z = -np.sin(A) * rw, np.cos(A) * rw  # (+x is on the visitor's left)
top = np.maximum.accumulate(e, axis=0); top = np.vstack([np.full((1, e.shape[1]), -9), top[:-1]])
show = e > np.maximum(top - .12, .5)
keep = show.copy()
faces = []; I = np.arange(h.size).reshape(h.shape)
for i in range(h.shape[0] - 1):
    s = show[i, :-1] | show[i, 1:] | show[i + 1, :-1] | show[i + 1, 1:]; j = np.where(s)[0]
    p, q, u, v = I[i, j], I[i, j + 1], I[i + 1, j], I[i + 1, j + 1]; faces += [np.stack([p, q, u], 1), np.stack([q, v, u], 1)]
F = np.concatenate(faces); used, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3)
P = np.stack([x, y, z], 2).reshape(-1, 3)[used]; C = col.reshape(-1, 3)[used]
C = np.clip(np.sqrt(np.clip(C, 0, 1) / .16) * 255, 0, 255).round().astype("uint8")  # (root coded: 1 is 0.16)
if len(P) > 65535: raise SystemExit("too many corners")
with open(sys.argv[1], "wb") as f:
    f.write(np.array([len(P), len(F) * 3], "uint32").tobytes()); f.write((P * 20).round().astype("int16").tobytes()); f.write(F.astype("uint16").tobytes()); f.write(C.tobytes())
print(len(P), "corners", len(F), "faces", os.path.getsize(sys.argv[1]) // 1000, "kB", "highest", e.max().round(1), "at moon", e[:, np.argmin(abs(az - np.radians(19.3)))].max().round(1))
if len(sys.argv) > 2:  # a look at it
    from PIL import ImageDraw
    im = Image.new("RGB", (1664, 420), (15, 18, 26)); dr = ImageDraw.Draw(im); X = lambda t: (np.degrees(np.arctan2(-t[0], t[2])) + 104) * 8; Y = lambda t: 400 - np.degrees(np.arctan2(t[1], np.hypot(t[0], t[2]))) * 20
    for k in np.argsort(-np.hypot(P[F[:, 0], 0], P[F[:, 0], 2])):
        c = (C[F[k]].mean(0) / 255) ** 2 * .16; c = tuple(int(min(255, (v * 18) ** .45 * 255)) for v in c); dr.polygon([(X(P[i]), Y(P[i])) for i in F[k]], fill=c)
    im.save(sys.argv[2])
