# The fine grain laid over the built things close up (../grain.js): a quarter of
# a metre of it, 512 dots across, running on without a seam. Red: weathered wood,
# its grain along x (cut from Poly Haven's rough_wood, CC0); green: grit, for
# stone, mortar, bark and rust; blue: leather. Each lies about the middle grey,
# so that it fades to nothing with distance.
#   python grain.py <rough_wood-c-4k.jpg> <out.webp>
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, distance_transform_edt
from scipy.spatial import cKDTree
N = 512; rng = np.random.default_rng(5); W = dict(mode="wrap")
def seamless(a, m):
    """m more dots each way than needed, laid over the start."""
    w = np.linspace(0, 1, m); w = w * w * (3 - 2 * w); a = a.copy(); a[:m] = a[:m] * w[:, None] + a[-m:] * (1 - w[:, None]); a = a[:-m]; a[:, :m] = a[:, :m] * w + a[:, -m:] * (1 - w); return a[:, :-m]
def even(a, s, k=.17): a = a - G(a, s, **W); a = a / (np.sqrt(G(a * a, s * 1.5, **W)) + 1e-3); return np.clip(.5 + a * k / 1.0 * .75, 0, 1)
im = np.asarray(Image.open(sys.argv[1]).convert("L"), np.float32) / 255; z = im.shape[0]; px = round(.25 / 1.2 * z); m = px // 5
x, y = int(.50 * z), int(.10 * z); c = im[y:y + px + m, x:x + px + m]; wood = seamless(c, m); wood = np.asarray(Image.fromarray(wood).resize((N, N), Image.LANCZOS)).T; wood = even(wood, 16)
def noise(s): return (lambda a: (a - a.mean()) / a.std())(G(rng.random((N, N)), s, **W))
P = rng.random((5200, 2)) * N; T = cKDTree(np.concatenate([P + (i, j) for i in (-N, 0, N) for j in (-N, 0, N)])); q = np.stack(np.mgrid[:N, :N], -1).reshape(-1, 2) + .5; d, i = T.query(q, k=2); val = rng.normal(size=len(P))[i[:, 0] % len(P)].reshape(N, N)
grit = even(.55 * G(val, .7, **W) + .5 * noise(1.0) + .6 * noise(2.6) + .5 * noise(6), 20)
P = rng.random((7000, 2)) * N
for _ in range(3): # (evened out: hides have pores that keep their distance)
    T = cKDTree(np.concatenate([P + (i, j) for i in (-N, 0, N) for j in (-N, 0, N)])); d, k = T.query(q, k=1); k = k % len(P); D = q - P[k]; D -= np.round(D / N) * N; P = (P + np.stack([np.bincount(k, D[:, a], len(P)) for a in (0, 1)], -1) / np.maximum(1, np.bincount(k, minlength=len(P)))[:, None]) % N
T = cKDTree(np.concatenate([P + (i, j) for i in (-N, 0, N) for j in (-N, 0, N)])); d, k = T.query(q, k=2); edge = (d[:, 1] - d[:, 0]).reshape(N, N); hide = G(np.clip(edge / 2.6, 0, 1) + .12 * noise(5), .6, **W); hide = even(hide, 24, .15)
u8 = lambda a: (a * 255 + .5).astype(np.uint8); o = np.dstack([u8(a - a.mean() + .5 if 0 else np.clip(a - a.mean() + .5, 0, 1)) for a in (wood, grit, hide)]); Image.fromarray(o).save(sys.argv[2], quality=88, method=6); Image.fromarray(np.hstack([o[..., k] for k in range(3)])).save(sys.argv[2].replace(".webp", "-look.jpg")); print([round(float(o[..., k].std()), 1) for k in range(3)])
