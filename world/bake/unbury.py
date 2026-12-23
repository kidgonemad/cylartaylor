# After yard.py: a probe that ended up inside something solid (the lowest floor stands 0.16 m over the ground, and the
# railway's ballast, a stone or a log is higher) saw no light at all, and what lies on top of it came out black. Such a
# probe takes the word of the one over it. (Only near the ground, and not at the house: under its porch it is dark by right.)
# python3 unbury.py light/yard.bin 256 192 ; python3 unbury.py light/yard1.bin 128 96
import sys, numpy as np
f, nx, nz = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
b = np.frombuffer(open(f, "rb").read(), np.uint8).reshape(4, 8, nz, nx, 4).astype(np.float32); E = lambda k: (b[0, k, ..., :3].mean(-1) / 255) ** 2
x = np.arange(nx) * 80 / nx - 40 + 40 / nx; z = np.arange(nz) * 60 / nz - 32 + 30 / nz; free = 1.0 - ((np.abs(x)[None] < 5.4) & (z[:, None] > -10.4) & (z[:, None] < 0.6))
for k in (1, 0):
    up, own = E(k + 1), E(k); r = own / np.maximum(up, 1e-4); w = np.where(up > 0.02, np.clip((0.5 - r) / 0.2, 0, 1), 0) * free
    print(f, "floor", k, "buried", round(float((w > 0.5).mean()) * 100, 1), "%"); b[:, k] = b[:, k] * (1 - w[None, ..., None]) + b[:, k + 1] * w[None, ..., None]
open(f, "wb").write(np.round(b).clip(0, 255).astype(np.uint8).tobytes())
