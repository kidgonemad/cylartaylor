# Cylar Taylor's cabin (kidgonemad/cylartaylor): the laptop on the desk under
# the left window. The shape is the laptop of vibe2vibe.it, (c) 2026 DVERSO
# STUDIO S.R.L., all rights reserved, used here with the studio's permission
# (world/laptop/NOTICE); what it is made of and the sheet it wears are done
# here, so that this room's lamps and fire fall on it. Its lit screen is
# laptop.js's.
#   V2V_LAPTOP=laptop.glb V2V_FONT=inter-500.woff BLEND_OUT=... BLEND_DL=... python laptop.py [sheet size, 0: only look] [samples]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, json, struct
import numpy as np
from kit import D, C, Vector, Matrix
from pieces import *
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
AT = (-3.62, .7872, -4.35) # where it stands: its left to right runs along -z, its front edge looks to +x
shell_ = stuff("shell", None, rough=.40, rvar=.16, wear=.25, bare=(.16, .16, .165), edge=.0011, dirt=.35, dust=.10)
pad_ = stuff("pad", None, rough=.30, rvar=.22, wear=.2, bare=(.12, .12, .125), edge=.0008, dirt=.3, dust=.06)
key_ = stuff("key", None, rough=.52, rvar=.2, wear=.3, bare=(.05, .05, .052), edge=.0009, dirt=.5, dust=.10)
glass_ = stuff("glass", None, rough=.15, rvar=.12, wear=0, dirt=.12, dust=.05); rubber_ = stuff("rubber", None, rough=.7, dirt=.6)

b = open(os.environ["V2V_LAPTOP"], "rb").read(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]
def acc(i):
    a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; T_ = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]; c = {"SCALAR": 1, "VEC3": 3}[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", 0) or np.dtype(T_).itemsize * c
    return np.stack([np.frombuffer(B, T_, c, o + k * st) for k in range(a["count"])])
p = J["meshes"][next(q for q in J["nodes"] if q["name"] == "Laptop_1")["mesh"]]["primitives"][0]; P = acc(p["attributes"]["POSITION"]).astype(float); I = acc(p["indices"]).ravel().reshape(-1, 3)
# loose parts, corners that lie on one another made one
_, one = np.unique(P.round(5), axis=0, return_inverse=True); one = one.ravel(); V = np.zeros((one.max() + 1, 3)); V[one] = P; I = one[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
par = list(range(len(V)))
def root(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for t in I: par[root(t[1])] = root(t[0]); par[root(t[2])] = root(t[0])
part = {}
for t in I: part.setdefault(root(t[0]), []).append(t)
W = lambda q: (AT[0] + q[2], AT[1] + q[1], AT[2] - q[0])
ROWS = ["esc F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 .", "` 1 2 3 4 5 6 7 8 9 0 - = delete", "tab Q W E R T Y U I O P [ ] \\", "caps A S D F G H J K L ; ' return", "shift Z X C V B N M , . / shift", "fn control option command _ command option \u2190 \u2191 \u2193 \u2192"]
things, keys = [], []
for t in part.values():
    t = np.array(t); ids, j = np.unique(t, return_inverse=True); q = V[ids]; lo, hi = q.min(0), q.max(0); d = hi - lo; mid = (lo + hi) / 2
    o = K.mesh("p", [W(v) for v in q], [tuple(int(k) for k in f) for f in j.reshape(-1, 3)])
    key = d[1] < .0012 and d[2] < .018 and lo[1] > .0112 and hi[2] < .012
    if key: keys.append((mid[0], mid[2], d[0], d[2], hi[1]))
    kind = (key_, (.0125, .0125, .0135)) if key else \
        (shell_, (.034, .034, .037)) if (d[0] > .34 and (d[2] > .2 or lo[1] < .014)) else \
        (glass_, (.0045, .0045, .005)) if d[0] > .34 else \
        (pad_, (.030, .030, .033)) if abs(d[0] - .15) < .002 and d[2] > .08 else \
        (key_, (.009, .009, .010)) if d[0] > .27 and d[2] > .1 else \
        (rubber_, (.02, .02, .02)) if hi[1] < .001 else \
        (rubber_, (.018, .018, .019)) if d[0] > .25 else \
        (glass_, (.012, .012, .03)) if d[0] < .004 else (shell_, (.022, .022, .024))
    things.append(put(o, kind[0], kind[1], 0))
print(len(things), "parts", len(keys), "keys", flush=True)
o = K.join("laptop", things, 32); o.data.transform(TURNED); K.fix(o) if False else None; o.name = o.data.name = "laptop"; print("laptop", K.tris(o), "triangles", flush=True)
if SIZE == 0:
    from PIL import Image
    L = []
    for i, (e, a, l) in enumerate((((-2.9, 4.05, 1.25), (-3.65, 4.35, .86), 50), ((-3.15, 4.75, 1.15), (-3.68, 4.35, .84), 45), ((-4.3, 4.8, 1.2), (-3.75, 4.35, .88), 45))): f = f"{K.OUT}/lap{i}.png"; K.look(f, e, a, l, (760, 560), sun=(.6, -.35, .75), samples=8); L.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (2280, 560)); [w.paste(q, (i * 760, 0)) for i, q in enumerate(L)]; w.save(f"{K.OUT}/lap-look.jpg", quality=86); sys.exit()
K.layout(o, lambda p, n: .22 if n[2] < -.7 else .55 if n[0] < -.3 else 1.0, at=SIZE)
# where each key's top lies on the sheet: from metres (to the right, towards the typist) to texels
m = o.data; uv = m.uv_layers[0].data; where = []
rows = {}
for k in keys: rows.setdefault(round(k[1], 3) if k[1] < -.012 else 0, []).append(k)
for z, names in zip(sorted(rows), ROWS):
    L = sorted(rows[z], key=lambda k: (k[0], k[1])); names = names.split(" ")
    if z == 0: L = sorted(rows[z], key=lambda k: (round(k[0], 2), k[1]))
    print(z, len(L), len(names), flush=True)
    for k, name in zip(L, names):
        X, Y = [], []
        for f in m.polygons:
            c = f.center; x, zz = -(-c.y - AT[2]) , c.x - AT[0]
            if f.normal.z > .9 and abs(c.z - AT[1] - k[4]) < .0004 and abs(x - k[0]) < k[2] / 2 and abs(zz - k[1]) < k[3] / 2:
                for l in f.loop_indices: v = m.vertices[m.loops[l].vertex_index].co; X.append((v.y + AT[2], v.x - AT[0], 1)); Y.append((uv[l].uv[0] * SIZE, (1 - uv[l].uv[1]) * SIZE))
        if name not in "_." and len(X) > 2: where.append((name, k, np.linalg.lstsq(np.array(X), np.array(Y), rcond=None)[0].T))
K.sheet(o, "laptop", SIZE)
from PIL import Image, ImageDraw, ImageFont
im = Image.open(f"{K.OUT}/laptop.png"); ch = list(im.split()); mask = np.zeros((SIZE, SIZE), np.float32)
for name, k, A in where:
    q = 40000; w, h = int(k[2] * q), int(k[3] * q); t = Image.new("L", (w, h), 0); g = ImageDraw.Draw(t); long = len(name) > 1 and name[0] != "F"
    f = ImageFont.truetype(os.environ["V2V_FONT"], int(q * (.0026 if name[0] == "F" and len(name) > 1 else .0029 if long else .0062)))
    if long: right = k[0] > .03 and name != "command" and name != "option"; g.text((w - .0022 * q if right else .0022 * q, h - .0022 * q), name, 255, f, anchor="rs" if right else "ls")
    else: g.text((w / 2, h / 2), name, 255, f, anchor="mm")
    # texel -> metres -> this little picture
    M = np.vstack([A, (0, 0, 1)]); inv = np.linalg.inv(M); S_ = np.array([[q, 0, w / 2 - k[0] * q], [0, q, h / 2 - k[1] * q], [0, 0, 1]]) @ inv
    big = 4; Z = S_ @ np.array([[1 / big, 0, 0], [0, 1 / big, 0], [0, 0, 1]]); c = A @ (k[0], k[1], 1); r = int(max(np.hypot(*A[:, 0]) * k[2], np.hypot(*A[:, 1]) * k[3]) * .75) + 3; x0, y0 = int(c[0]) - r, int(c[1]) - r
    Z = Z @ np.array([[1, 0, x0 * big], [0, 1, y0 * big], [0, 0, 1]]); u = t.transform((2 * r * big, 2 * r * big), Image.AFFINE, tuple(Z[:2].ravel()), Image.BILINEAR).resize((2 * r, 2 * r), Image.BOX)
    a0, b0 = max(0, x0), max(0, y0); s = np.asarray(u, np.float32)[b0 - y0:, a0 - x0:] / 255; e = mask[b0:b0 + s.shape[0], a0:a0 + s.shape[1]]; np.maximum(e, s[:e.shape[0], :e.shape[1]], out=e)
a = np.asarray(im).astype(np.float32); a[..., :3] = a[..., :3] * (1 - mask[..., None]) + np.array([176, 176, 172]) * mask[..., None]; Image.fromarray(a.astype(np.uint8)).save(f"{K.OUT}/laptop.png", compress_level=1)
for q in ("g", "st", "t", "metal"): o.data.attributes.remove(o.data.attributes[q])
K.save("laptop", [o], float(os.environ.get("PHONE", "1"))); K.pack("laptop", (SIZE, SIZE // 2))
