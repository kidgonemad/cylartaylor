# The sawn ends of logs that have stood in the weather: four of them, each with
# its own years, splits and stains. Colour, and in the fourth channel height.
# python3 ends.py out_prefix   -> four pngs, and look.jpg lit from the side
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
S = 1024; y, x = np.mgrid[0:S, 0:S]; X, Y = (x + .5) / S * 2 - 1, 1 - (y + .5) / S * 2; X, Y = X * 1.02, Y * 1.02
def noise(r, s, amp=1.):  # soft noise of a grain s pixels wide
    n = nd.zoom(r.normal(size=(int(S / s) + 4,) * 2), s, order=3)[:S, :S]; return n / n.std() * amp
def ang(a, b): return np.abs((a - b + np.pi) % (2 * np.pi) - np.pi)
def make(seed):
    r = np.random.default_rng(seed); d, an = np.hypot(X, Y), np.arctan2(Y, X)
    hx, hy = r.uniform(-.16, .16, 2); k = np.clip(1 - d, 0, 1); e = np.hypot(X - hx * k, Y - hy * k)
    for h in range(2, 9): e = e * (1 + r.normal() * .02 / h ** .6 * np.cos(h * an + r.uniform(0, 6.3)))
    e = e + noise(r, 90, .006) + noise(r, 26, .0022) + noise(r, 9, .0008)
    # its years: wide when it was young, narrow later, good and bad ones; each pale and then a dark hard line
    w = np.exp(r.normal(size=70) * .38) * np.linspace(1.7, .75, 70); edge = np.concatenate([[0], np.cumsum(w)]); edge = edge / edge[46]; dark = r.uniform(.35, 1, 71)
    i = np.clip(np.searchsorted(edge, e) - 1, 0, 69); t = np.clip((e - edge[i]) / (edge[i + 1] - edge[i]), 0, 1); late = t ** 3.2 * (1 - nd.gaussian_filter((t < .06).astype(float), .8) * .3) * dark[i]
    ray = nd.gaussian_filter(r.normal(size=(2400, 40)), (1.1, 1.6)); ray /= ray.std(); ray = nd.map_coordinates(ray, [((an / 6.2832) % 1) * 2399, np.clip(e, 0, 1) * 38], order=1)
    pore = nd.gaussian_filter(r.normal(size=(S, S)), .7); pore /= pore.std()
    sap = np.clip((e - .62 + noise(r, 120, .03)) / .08, 0, 1)
    a0 = r.uniform(0, 3.14); u, v = X * np.cos(a0) + Y * np.sin(a0), -X * np.sin(a0) + Y * np.cos(a0); arc = np.hypot(u - 2.6, v) * r.uniform(34, 46); saw = np.sin(arc * 6.28 + noise(r, 200, .8)) * (.5 + .5 * np.clip(noise(r, 150), -1, 1))
    saw2 = nd.map_coordinates(nd.gaussian_filter(r.normal(size=4000), 1.2), [np.clip(np.hypot(u - 2.6, v) / 4 * 3999, 0, 3999)], order=1) * 2
    # splits, along the rays: one or two right through, many short; open widest near the bark
    crack = np.zeros((S, S)); wob = noise(r, 60, .035) + noise(r, 14, .010) + noise(r, 5, .004)
    def split(a, f, to, wd):
        dd = ang(an + wob * np.clip(e * 1.5, .3, 1) / np.maximum(e, .08) * .5, a) * e; g = np.clip((e - f) / max(to - f, .01), 0, 1); on = (e > f - .02) & (ang(an, a) < 1.2) & (e < to + .03)
        wide = wd * np.where(to > .95, g ** .7, np.sin(np.pi * g) ** .6) + .0007; return np.clip(1.25 - dd / wide, 0, 1) * on * np.clip((e - f) / .03, 0, 1) * np.clip((to + .03 - e) / .03, 0, 1)
    main = r.uniform(0, 6.28); crack = np.maximum(crack, split(main, .0, 1.1, r.uniform(.012, .024)))
    if r.random() < .7: crack = np.maximum(crack, split(main + r.uniform(1.7, 4.2), .02, r.uniform(.6, 1.1), r.uniform(.005, .011)))
    for _ in range(46):
        f = r.uniform(.08, .85); crack = np.maximum(crack, split(r.uniform(0, 6.28), f, min(f + r.exponential(.2) + .06, 1.1), r.uniform(.0012, .0048)) * r.uniform(.45, 1))
    # colour
    c = np.array([.46, .325, .195]) * np.ones((S, S, 1)); c = c + (np.array([.38, .215, .115]) - c) * (1 - sap)[..., None] * .75; c = c * (1 - .58 * late[..., None] * np.array([.8, 1, 1.12]))
    c *= (1 + .085 * ray + .07 * pore)[..., None]
    grey = np.clip(.5 + noise(r, 210, .16) + noise(r, 40, .07) + .1 * saw, .12, .88)[..., None]; L = (c @ np.array([.3, .55, .15]))[..., None]; c = c + (L * np.array([1.06, 1.0, .9]) - c) * grey; c *= .86 + .22 * grey
    stain = np.clip(noise(r, 130) * .5 + noise(r, 34) * .35 + (e - .55) * .9 - .35, 0, 1)[..., None]; c = c * (1 - .5 * stain * np.array([.92, 1, 1.04]))
    mould = np.clip(noise(r, 7) - 1.5, 0, 1) * np.clip(noise(r, 90) + .2, 0, 1); c *= (1 - .55 * mould)[..., None]
    c *= (1 - .2 * np.clip(1 - e / .06, 0, 1))[..., None]; halo = nd.gaussian_filter(crack, 5); c *= (1 - .3 * np.clip(halo * 1.6, 0, 1))[..., None]
    c = c * (1 - .93 * crack[..., None] ** .8)
    rim = np.clip((d - .952 + noise(r, 30, .008) + noise(r, 8, .004)) / .012, 0, 1); bark = np.array([.105, .076, .055]) * np.clip(1 + .35 * noise(r, 5) + .2 * pore, .3, 2)[..., None]; c = c + (bark - c) * rim[..., None]
    h = .5 + .075 * late + .035 * saw + .03 * saw2 + .02 * ray + .02 * pore + noise(r, 160, .03); h = h * (1 - crack) + (h - .5) * crack; h = h + (.42 + .08 * noise(r, 8) - h) * rim - .12 * np.exp(-((d - .95) / .008) ** 2)
    return np.clip(c, 0, 1), np.clip(h, 0, 1)
P = []
for n, s in enumerate((3, 8, 21, 34)):
    c, h = make(s); s8 = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    Image.fromarray((np.dstack([s8, h]) * 255 + .5).astype(np.uint8)).save(f"{sys.argv[1]}{n}.png", compress_level=1)
    g = nd.gaussian_filter(h, .7); gx, gy = np.gradient(g, axis=1) * 26, -np.gradient(g, axis=0) * 26; N = np.dstack([-gx, -gy, np.ones_like(g)]); N /= np.linalg.norm(N, axis=2, keepdims=True); l = np.array([-.75, .45, .55]); l /= np.linalg.norm(l)
    v = c * (np.clip(N @ l, 0, 1)[..., None] * 2.2 + .25); v[np.hypot(X, Y) > 1] = .02; P.append(np.clip(v, 0, 1) ** (1 / 2.2))
Image.fromarray((np.vstack([np.hstack(P[:2]), np.hstack(P[2:])]) * 255).astype(np.uint8)).save("look.jpg", quality=92)
