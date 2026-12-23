# SPDX-License-Identifier: AGPL-3.0-only
# Puts bake/firs.mjs's (or spruces.mjs's) tiles in one sheet: python3 bake/spruces.py <folder of raw tiles> <folder for the sheet> [tile width] [name's ending]
import json, sys
import numpy as np
from PIL import Image
raw, out = sys.argv[1:3]
TW = int(sys.argv[3]) if len(sys.argv) > 3 else 256
TH, COLS, END = TW * 3, 8, sys.argv[4] if len(sys.argv) > 4 else ""
info = json.load(open(f"{raw}/info.json")); N = len(info); ROWS = -(-N // COLS)
C, D = np.zeros((TH * ROWS, TW * COLS, 4), np.float32), np.zeros((TH * ROWS, TW * COLS, 3), np.float32)
def small(a, k): return a.reshape(TH, k, TW, k, -1).mean((1, 3))
def fit(im):  # to a whole number of the tile's own size
    return im if im.height % TH == 0 else im.resize((TW * 2, TH * 2), Image.BOX)
def spread(rgb, a, steps=6):  # colour run out past the edges, so no dark rim is blended in
    rgb, w = rgb * a, a.copy()
    for _ in range(steps):
        s, t = rgb.copy(), w.copy()
        for ax in (0, 1):
            for d in (-1, 1): s += np.roll(rgb, d, ax); t += np.roll(w, d, ax)
        fill = w[..., :1] < 1e-3
        rgb = np.where(fill, s / 5, rgb); w = np.where(fill, t / 5, w)
    m = rgb.sum((0, 1)) / max(w.sum(), 1e-6)
    return np.where(w > 1e-4, rgb / np.maximum(w, 1e-4), m)
for i in range(N):
    c = np.asarray(fit(Image.open(f"{raw}/c{i}.png").convert("RGBA"))).astype(np.float32) / 255
    n = np.asarray(fit(Image.open(f"{raw}/n{i}.png").convert("RGBA"))).astype(np.float32) / 255
    k = c.shape[0] // TH
    a = small(c[..., 3:], k); lin = small((c[..., :3] ** 2.2) * c[..., 3:], k) / np.maximum(a, 1e-4)
    v = small((n[..., :3] * 2 - 1) * n[..., 3:], k); v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-4)
    y, x = (i // COLS) * TH, (i % COLS) * TW
    C[y:y+TH, x:x+TW, :3] = np.clip(spread(lin, a), 0, 1) ** (1 / 2.2)
    C[y:y+TH, x:x+TW, 3:] = np.clip((a - 0.06) * 1.35, 0, 1)
    D[y:y+TH, x:x+TW] = np.clip(spread(v, a) * 0.5 + 0.5, 0, 1)
im = lambda a: Image.fromarray((a * 255 + 0.5).astype(np.uint8))
im(C).save(f"{out}/forest{END}.webp", quality=93, alpha_quality=95, method=6, exact=True)
im(D).resize((TW * COLS // 2, TH * ROWS // 2), Image.LANCZOS).save(f"{out}/forest{END}-n.webp", quality=90, method=6)
json.dump({"TW": TW, "TH": TH, "COLS": COLS, "W": TW * COLS, "H": TH * ROWS, "trees": info}, open(f"{out}/forest{END}.json", "w"), separators=(",", ":"))
