# The guitar's finish, all of it on one sheet: the spruce top in two halves of
# one board with its burst, ring and guard; the back; a strip each of
# fingerboard, neck and side. Fourth channel: how rough. Veneers: Poly Haven, CC0.
# (side.json and guard.json: body(512) and guard(240) out of guitar.js)
# python3 guitar.py out.png   -> 2048 x 2048, and look.jpg
import sys, os, io, json, urllib.request
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
def veneer(k):
    f = k + ".jpg"
    if not os.path.exists(f):
        H = {"User-Agent": "Mozilla/5.0"}; d = json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + k, headers=H), timeout=30)); d = d.get("Diffuse") or d.get("diffuse") or d.get("coll1")
        open(f, "wb").write(urllib.request.urlopen(urllib.request.Request(d["2k"]["jpg"]["url"], headers=H), timeout=60).read())
    return (np.asarray(Image.open(f).convert("RGB"), np.float32) / 255) ** 2.2
PX = 2560; W, H = 1024, 1306; y, x = np.mgrid[0:H, 0:W]; X, Y = (x + .5) / PX - .2, .51 - (y + .5) / PX * (.51 / (H / PX))  # metres
r = np.random.default_rng(5)
def soft(sy, sx, shape=(H, W)): n = nd.gaussian_filter(r.normal(size=shape), (sy, sx)); return (n / n.std()).astype(np.float32)
# the body's line, the same as guitar.js draws it
SIDE = np.array(json.load(open("side.json"))); poly = [((px + .2) * PX * 4, (.51 - py) / .51 * H * 4) for px, py in SIDE]
m = Image.new("L", (W * 4, H * 4), 0); ImageDraw.Draw(m).polygon(poly, fill=255); inside = np.asarray(m.resize((W, H), Image.BOX)) > 127
rim = nd.distance_transform_edt(inside) / PX  # metres in from the edge
# the top: years a hair apart by the seam, wider toward the rim, a mirror of itself
u = np.abs(X); wave = nd.gaussian_filter(r.normal(size=(H, 1)), (90, 0)); wave /= wave.std(); wv = nd.gaussian_filter(r.normal(size=(H, 160)), (60, 6)); wv = nd.zoom(wv / wv.std(), (1, 3.3), order=1)[:H, :528]; u = u + wave * .0005 + np.take_along_axis(wv, np.clip((u * PX).astype(int), 0, 527), 1) * .00025
step = np.clip(r.normal(.00125, .0003, 400), .0006, .0024) * np.linspace(.85, 1.7, 400); edge = np.concatenate([[0], np.cumsum(step)]); i = np.clip(np.searchsorted(edge, u) - 1, 0, 399); t = np.clip((u - edge[i]) / step[i], 0, 1); hard = r.uniform(.45, 1, 400)[i]
late = np.where(t < .82, (t / .82) ** 3.4, (1 - t) / .18) * hard
half = soft(7, .6, (H, 528)); fib = np.take_along_axis(half, np.clip((u * PX).astype(int), 0, 527), 1); silk = np.take_along_axis(soft(1.1, 6, (H, 528)), np.clip((u * PX).astype(int), 0, 527), 1); broad = np.take_along_axis(soft(140, 16, (H, 528)), np.clip((u * PX).astype(int), 0, 527), 1)
c = np.array([.60, .345, .115]) * np.ones((H, W, 1)); c = c * (1 - np.array([.36, .47, .62]) * late[..., None] * .85) * (1 + .055 * fib + .05 * np.clip(silk, -.5, 2.5) * (soft(60, 60) > -.2) + .05 * broad)[..., None]
c *= (1 - .35 * np.exp(-(X / .00035) ** 2))[..., None]  # the seam
b = np.clip((rim + .006 * soft(80, 80)) / .078, 0, 1); b = b * b * (3 - 2 * b)
c = c * (np.array([.20, .055, .02]) + (1 - np.array([.20, .055, .02])) * b[..., None] ** np.array([.8, 1.15, 1.5])); e = np.clip(rim / .03, 0, 1) ** 1.3; c = c * (.12 + .88 * e)[..., None]
R = .17 + .012 * soft(2, 2) + .03 * np.clip(soft(70, 70), 0, 3)
def put(mask, col, rough=None):
    global c, R
    k = np.clip(mask, 0, 1); c = c + (np.array(col) - c) * k[..., None]
    if rough is not None: R = R + (rough - R) * k
band = lambda d, a, w: np.clip((w / 2 + .5 / PX - np.abs(d - a)) * PX, 0, 1)
IV, BK = [.62, .50, .29], [.008, .006, .005]
for a, w, q in ((.0036, .0009, BK), (.0045, .0009, IV), (.0053, .0008, BK)): put(band(rim, a, w), q)  # the lines let in along the binding
d = np.hypot(X, Y - .335); an = np.arctan2(Y - .335, X)
for a, w, q in ((.0532, .0007, BK), (.0541, .0011, IV), (.0550, .0007, BK)): put(band(d, a, w), q)
tw = ((an / 6.2832 * 150 + (d - .0592) / .0066 * 1.6 * np.sign(d - .0592)) % 1); her = np.where(tw < .5, 1., 0.); her = nd.gaussian_filter(her, .6); mk = band(d, .0592, .0066); put(mk, [.02, .011, .006]); put(mk * her, [.43, .25, .09])  # herringbone
for a, w, q in ((.0634, .0007, BK), (.0643, .0011, IV), (.0652, .0007, BK)): put(band(d, a, w), q)
# the guard: tortoiseshell, a bright bevel, its shadow on the wood
G = np.array(json.load(open("guard.json"))); g = Image.new("L", (W * 4, H * 4), 0); ImageDraw.Draw(g).polygon([((px + .2) * PX * 4, (.51 - py) / .51 * H * 4) for px, py in G], fill=255); gm = np.asarray(g.resize((W, H), Image.BOX)) / 255.; gi = nd.distance_transform_edt(gm > .5) / PX
c *= (1 - .55 * np.clip(nd.gaussian_filter(gm, 5) - gm, 0, 1))[..., None]
v = soft(26, 15) * .6 + soft(11, 9) * .45 + soft(4, 4) * .2; tort = np.array([.022, .008, .004]) + np.clip(v * .75 + .1, 0, 1.6)[..., None] * np.array([.20, .055, .012]); c = c + (tort - c) * gm[..., None]; R = np.where(gm > .5, .11 + .02 * np.clip(soft(20, 20), 0, 2), R); put(gm * np.clip(1 - gi / .0009, 0, 1), [.26, .13, .06])
# what the years did: a pick's strokes under the ring, dents, a dull bloom where an arm lay, fine checks in the lacquer
s = Image.new("L", (W * 2, H * 2), 0); D = ImageDraw.Draw(s)
for _ in range(150):
    px, py = r.normal(.012, .034), r.normal(.272, .02); a = r.normal(1.2, .28); l = abs(r.normal(.012, .008)); D.line([((px + .2) * PX * 2, (.51 - py) * PX * 2), ((px + .2 + np.cos(a) * l) * PX * 2, (.51 - py - np.sin(a) * l) * PX * 2)], fill=int(r.uniform(30, 150)), width=1)
for _ in range(90): px, py = r.uniform(-.18, .18), r.uniform(.01, .49); q = r.uniform(1, 4); D.ellipse([(px + .2) * PX * 2 - q, (.51 - py) * PX * 2 - q, (px + .2) * PX * 2 + q, (.51 - py) * PX * 2 + q], fill=int(r.uniform(20, 110)))
s = np.asarray(s.resize((W, H), Image.BOX)) / 255. * (d > .055) * (1 - gm * .6); c = c * (1 - .5 * s[..., None]) + np.array([.42, .27, .12]) * .35 * s[..., None]; R = R + .35 * s
ck = Image.new("L", (W * 2, H * 2), 0); D = ImageDraw.Draw(ck)
for _ in range(34):
    px, py, a = r.uniform(-.17, .17), r.uniform(.02, .3), r.normal(0, .35); P = []
    for k in range(26): P.append(((px + .2) * PX * 2, (.51 - py) * PX * 2)); a += r.normal(0, .1); px += np.cos(a) * .003; py += np.sin(a) * .003
    D.line(P, fill=int(r.uniform(40, 120)), width=1)
c *= (1 - .3 * np.asarray(ck.resize((W, H), Image.BOX)) / 255.)[..., None]; R += .22 * np.exp(-((X - .13) ** 2 / .0016 + (Y - .13) ** 2 / .004))
br = np.clip(1 - np.maximum(np.abs(X) - .078, np.abs(Y - .155) - .015) / .008, 0, 1) ** 2; c *= (1 - .4 * br)[..., None]
front = np.dstack([c, np.clip(R, .06, 1)])
# the back, and the strips
rose = veneer("rosewood_veneer1"); a = np.asarray(nd.zoom(rose[200:200 + 1500, 60:60 + 560], (H / 1500, 512 / 560, 1), order=1)); back = np.concatenate([a[:, ::-1], a], 1)[:H, :W] * np.array([.52, .40, .36]); back = back * (np.array([.3, .2, .16]) + (1 - np.array([.3, .2, .16])) * (b ** .8)[..., None]); back *= (1 - .8 * band(np.abs(X), .003, .001) - .4 * np.exp(-(X / .0004) ** 2))[..., None]; back = np.dstack([back, np.clip(.15 + .012 * soft(2, 2) + .03 * np.clip(soft(60, 60), 0, 3), 0, 1)])
sap = veneer("sapele_veneer_02"); O = np.zeros((2048, 2048, 4), np.float32); O[:H, :W], O[:H, W:] = front, back; O[H:1312] = O[H - 1:H]
f = sap[100:300] * np.array([.16, .13, .13]); pore = nd.gaussian_filter(r.normal(size=(200, 2048)), (.6, 14)); pore /= pore.std(); f = f * (1 - .5 * np.clip(pore - .9, 0, 1))[..., None] * (1 + .35 * nd.zoom(r.normal(size=(12, 30)), (200 / 12, 2048 / 30), order=3)[..., None][:200, :2048].clip(-1.4, 1.4) * .6); O[1312:1512, :, :3] = f; O[1312:1512, :, 3] = np.clip(.42 + .1 * np.clip(pore, 0, 2), 0, 1)
n = sap[600:840] * np.array([.36, .23, .19]); O[1512:1752, :, :3] = n; O[1512:1752, :, 3] = .24 + .03 * soft(3, 3, (240, 2048))
q = nd.zoom(rose[300:596].transpose(0, 1, 2), 1, order=1)[:296]; q = rose[:, 300:596].transpose(1, 0, 2) * np.array([.5, .38, .34]); O[1752:2048, :, :3] = q; O[1752:2048, :, 3] = .16 + .02 * soft(3, 3, (296, 2048))
A = O[..., :3].clip(0, 1); A = np.where(A < .0031308, A * 12.92, 1.055 * np.maximum(A, 1e-6) ** (1 / 2.4) - .055); Image.fromarray((np.dstack([A, O[..., 3].clip(0, 1)]) * 255 + .5).astype(np.uint8)).save(sys.argv[1], compress_level=1); Image.fromarray((A * 255).astype(np.uint8)).save("look.jpg", quality=92)
