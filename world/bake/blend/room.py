# The shell of the room (indoors.js stands it up): the inside of the log walls
# with their mortar, the floor, the ceiling's boards, the skirting.
#   room.py log | board   the two sheets, drawn strip by strip over scans (Poly Haven rough_wood,
#                         wood_planks, hinoki_planks, brown_planks_09, rough_plaster_03, rock_boulder_dry: CC0)
#   room.py ship          packs both again
#   room.py save          the shapes, computer's and phone's
# 730 dots to the metre at 4096. Each corner carries a tone, and in its fourth part how rough it is. Also needs scipy.
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, numpy as np, math
from kit import D, C
what = sys.argv[1]; N = 4096; PX = 730; GAIN = 1.6
LOGS = [(i * 320, 320) for i in range(11)]; MORT = [(3520 + 128 * i, 128) for i in range(4)]
FLOOR = [(i * 208, 208) for i in range(10)]; CEIL = [(2080 + 176 * i, 176) for i in range(8)]; SKIRT = [(3488, 176), (3664, 176)]; IRON = (3840, 64); DARK = (3904, 64)
def ship(name):
    from PIL import Image
    B = os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu"; os.chmod(B, 0o755); run = []
    for tail, sizes, q in (("", (4096, 2048 if name == "room-log" else 2560), (90, 60 if name == "room-log" else 45)), ("-n", (2560 if name == "room-log" else 2048, 1536 if name == "room-log" else 1280), (90, 65))):
        im = Image.open(f"{K.OUT}/{name}{tail}.png")
        for t, z, k in zip(("", "1"), sizes, q):
            f = f"{K.OUT}/{name}{tail}-{z}.png"; (im if z == im.width else Image.merge(im.mode, [c.resize((z, z), Image.LANCZOS) for c in im.split()])).save(f, compress_level=1); o = f"{K.WORLD}/textures/built/{name}{tail}{t}.ktx2"
            run.append((o, K.subprocess.Popen([B, "-ktx2", "-mipmap", "-comp_level", "2", "-q", str(k), "-output_file", o, *(["-linear", "-separate_rg_to_color_alpha"] if tail else ["-mip_srgb"]), "-file", f], stdout=K.subprocess.DEVNULL)))
    for o, p in run: print(os.path.basename(o), "FAILED" if p.wait() else os.path.getsize(o) >> 10, "KB", flush=True)
if what == "ship": ship("room-log"); ship("room-board")

if what in ("log", "board"):
    from scipy import ndimage as I
    from PIL import Image
    r = np.random.default_rng(31 if what == "log" else 47)
    def scan(name, soft=0.0, turn=False):
        K.scan(name, "2k"); o = {}
        for k in "crh":
            f = f"{K.DL}/{name}-{k}-2k.jpg"
            if os.path.exists(f): a = np.asarray(Image.open(f).convert("RGB" if k == "c" else "L"), np.float32) / 255; o[k] = np.swapaxes(a, 0, 1) if turn else a
        o["c"] = np.where(o["c"] < .04, o["c"] / 12.9, ((o["c"] + .055) / 1.055) ** 2.4)
        return {k: I.gaussian_filter(a, (soft, soft, 0)[:a.ndim], mode="wrap") for k, a in o.items()} if soft else o
    def noise(h, w, sy, sx, oct=3):
        a = np.zeros((h, w), np.float32)
        for k in range(oct):
            y, x = max(1.0, sy / 2 ** k), max(1.0, sx / 2 ** k); g = r.random((int(h / y) + 4, max(2, int(round(w / x))))).astype(np.float32)
            Y, X = np.meshgrid(np.arange(h) / y + 1, np.arange(w) / w * g.shape[1], indexing="ij"); a += I.map_coordinates(g, [Y, X], order=3 if min(y, x) > 3 else 1, mode="grid-wrap") * .5 ** k
        a -= a.mean(); return np.clip(.5 + a / (a.std() * 5), 0, 1)
    st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    YX = lambda h: np.meshgrid(np.arange(h, dtype=np.float32), np.arange(N, dtype=np.float32), indexing="ij")
    def lay(s, Y, X, scale, rows=None, n=3, span=430):
        """A scan whose grain runs along x at (Y, X), in layers that take over from each other. rows: the scan's single boards (from, to): each layer is one of them, stretched to the strip."""
        h, w = Y.shape; T = s["c"].shape[0]; M = np.stack([noise(h, w, 110, span, 3) for _ in range(n)]); W = np.exp((M - M.max(0)) * (22 if rows is not None else 30)); W /= W.sum(0); out = {}; P = []
        for _ in range(n):
            fy, fx = r.choice((-1, 1), 2)
            if rows is not None: a, b, lo, hi = rows[r.integers(len(rows))]; t = Y / h if fy > 0 else 1 - Y / h; y = a + 4 + t * (b - a - 8)
            else: y = np.mod(r.random() * T + fy * Y * scale, T)
            x = r.random() * T + fx * X * scale
            if rows is not None: L = hi - lo; x = lo + np.abs(np.mod(x, 2 * L) - L) # (there and back between the board's own joints)
            P.append((y, np.mod(x, T)))
        for k, a in s.items(): out[k] = sum((np.stack([I.map_coordinates(a[..., i], p, order=1, mode="grid-wrap") for i in range(3)], -1) * q[..., None] if a.ndim == 3 else I.map_coordinates(a, p, order=1, mode="grid-wrap") * q) for p, q in zip(P, W))
        return out
    def boards(s): # (where a scan of boards lying along x has its joints)
        l = s["c"].mean((1, 2)); l = l / I.uniform_filter1d(l, 61, mode="wrap"); T = len(l); cut = [i for i in range(T) if l[i] < .82 and l[i] == l[max(0, i - 40):i + 41].min()]; B = []
        for a, b in zip(cut, cut[1:]):
            if not 90 < b - a < 420: continue
            q = s["c"][a + 12:b - 12].mean((0, 2)); q = q / I.uniform_filter1d(q, 81, mode="wrap"); j = np.flatnonzero(q < .87); j = [j[0]] + [v for u, v in zip(j, j[1:]) if v - u > 20] if len(j) else [0]; seg = max(((v - u, u, v) for u, v in zip(j, j[1:] + [j[0] + T])))
            if seg[0] > 500: B.append((a, b, seg[1] + 22, seg[2] - 22))
        print("boards", [(b - a, v - u) for a, b, u, v in B], flush=True); return B
    def cracks(h, L):
        """L: [(dots long, across 0..1, dots wide)] -> how deep (0..1), how near"""
        ck = np.zeros((h, N), np.float32); near = np.zeros_like(ck)
        for n, y0, wide in L:
            n = int(n); xs = np.arange(n); u = xs / n; p = y0 * h + I.gaussian_filter1d(np.cumsum(r.normal(0, .13, n)), 5) + r.uniform(-9, 9) * u; w = wide * np.sin(np.pi * u ** r.uniform(.6, 1.5)) ** .6 * (.6 + .8 * I.gaussian_filter1d(r.random(n), 9)); cx = (int(r.uniform(0, N)) + xs) % N; lo, hi = max(0, int(p.min() - 20)), min(h, int(p.max() + 20))
            if hi - lo < 4: continue
            d = np.abs(np.arange(lo, hi)[:, None] - p[None]); q = np.clip(w[None] / 2 - d + .5, 0, 1) * np.clip(w, 0, 1) * np.clip(.4 + w / 5, 0, 1); ck[lo:hi, cx] = np.maximum(ck[lo:hi, cx], q); near[lo:hi, cx] = np.maximum(near[lo:hi, cx], np.exp(-(d / 7) ** 2) * np.clip(w / 4, 0, 1))
        return ck, near
    col = np.zeros((N, N, 3), np.float32) + .1; rou = np.ones((N, N), np.float32) * .9; nor = np.zeros((N, N, 3), np.float32); nor[..., 2] = 1
    def put(row, c, ro, H, steep=1.0):
        y, h = row; dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2; n = np.dstack([-dx * steep, np.gradient(H, axis=0) * steep, np.ones_like(H)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        cav = np.clip((I.gaussian_filter(H, 6, mode=("nearest", "wrap")) - H) * .05, -.1, .32)[..., None]; col[y:y + h] = c * (1 - cav); rou[y:y + h] = ro; nor[y:y + h] = n
    def done(name):
        g = np.clip(col, 0, 1); g = np.where(g < .0031308, g * 12.92, 1.055 * g ** (1 / 2.4) - .055); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
        Image.fromarray(u8(np.dstack([g, rou]))).save(f"{K.OUT}/{name}.png", compress_level=1); Image.fromarray(u8(nor * .5 + .5)).save(f"{K.OUT}/{name}-n.png", compress_level=1); ship(name)
    def tinted(c, to, keep=.5): # (the scan's own light and dark and some of its own hue, brought to a mean colour)
        l = c.mean(-1, keepdims=True); hue = c / c.mean((0, 1)); return np.array(to) * (hue * keep + (1 - keep) * l / l.mean())

if what == "log":
    rough, pine = scan("rough_wood", .9, True), scan("wood_planks", .5); rows = boards(pine)
    TINT = [(.45, .295, .16), (.4, .25, .13), (.49, .34, .195), (.37, .228, .118), (.44, .295, .165), (.47, .305, .165), (.42, .27, .148), (.51, .355, .205), (.385, .248, .138), (.45, .285, .15), (.41, .28, .16)]
    for i, row in enumerate(LOGS): # peeled pine gone honey: facets of the drawknife, knots, checks
        h = row[1]; Y, X = YX(h); Yw = Y + 11 * (noise(h, N, 300, 700, 2) - .5); kn = np.zeros((h, N), np.float32); ring = np.zeros_like(kn); halo = np.zeros_like(kn); lift = np.zeros_like(kn)
        for _ in range(9 + i % 5):
            ky, kx, ks = r.uniform(.06, .94) * h, r.uniform(0, N), r.uniform(7, 17); dx = (X - kx + N / 2) % N - N / 2; dy = Yw - ky; d = np.hypot(dx * .82, dy); Yw = Yw - dy * .75 * np.exp(-(dx / (3.6 * ks)) ** 2 - (dy / (2.6 * ks)) ** 2); q = 1 - st(d + 3 * noise(h, N, 24, 24, 1), ks * .85, ks * 1.12); kn = np.maximum(kn, q); ring += q * (.5 + .5 * np.sin(d * 1.15 + kx)); halo = np.maximum(halo, np.exp(-(d / (2.1 * ks)) ** 2)); lift += np.exp(-(d / (1.5 * ks)) ** 2) * ks * .3
        t = lay(rough, Yw, X, 3.4); p = lay(pine, Yw, X, 1.9, rows, 4, 520); l = t["c"].mean(-1, keepdims=True); l = (l / l.mean()) ** .62; c = tinted(p["c"], TINT[i], .6) ** 1.0 * l; old = st(noise(h, N, 120, 620, 4), .5, .8)[..., None]; c = c * (1 - .3 * old * np.array((.8, 1, 1.15))); c *= (.82 + .36 * noise(h, N, 16, 800, 3))[..., None]
        bast = st(noise(h, N, 26, 420, 4), .7, .77)[..., None]; c = c * (1 - .55 * bast) + .55 * bast * np.array((.2, .112, .058)) # (strips of the inner bark the knife left)
        ck, near = cracks(h, [(r.uniform(.2, .55) * N, .5 + r.uniform(-.3, .3), r.uniform(2.6, 6.5)) for _ in range(3 + i % 3)] + [(r.uniform(60, 420), r.uniform(.03, .97), r.uniform(.7, 1.9)) for _ in range(26)])
        f = (Y / 23 + 1.9 * noise(h, N, 60, 330, 2) + .8 * noise(h, N, 40, 120, 1)); fac = np.abs((f % 1) - .5) * 2; tip = st(((X / 260 + 3 * noise(h, N, 30, 400, 1) + np.floor(f) * .37) % 1), 0, .08) # flats a finger wide, each stroke begun anew
        c = c * (1 - kn * (.5 + .3 * ring))[..., None] * (1 - .16 * halo[..., None] * np.array((.5, 1, 1.4))) * (1 - .88 * ck[..., None]) * (1 + .08 * near * (1 - ck))[..., None] * (.95 + .09 * fac)[..., None]
        put(row, c, np.clip(.56 + .16 * noise(h, N, 40, 260, 3) + .2 * bast[..., 0] + .3 * ck - .06 * fac, .4, 1), 4.5 * (t["h"] - .5) + 3.2 * fac + 1.3 * tip + lift - 9 * ck + 1.2 * kn * ring, .5); print("log", i, flush=True)
    pl, rk = scan("rough_plaster_03"), scan("rock_boulder_dry")
    for row, tone in zip(MORT, (1, .9, 1.07, .95)): # lime, pressed in with a small trowel
        h = row[1]; Y, X = YX(h); t = lay(pl, Y, X, 1.87); u = lay(rk, Y, X, 2.4); g = noise(h, N, 4, 4, 2); grit = st(noise(h, N, 7, 7, 1), .76, .85); sw = (X / 210 + 2.2 * noise(h, N, 90, 260, 2) + Y / 160) % 1; c = tinted(t["c"] ** .55, np.array((.5, .447, .355)) * tone, .4) * (.86 + .14 * u["c"].mean(-1) / u["c"].mean())[..., None] * (.86 + .28 * g)[..., None] * (.8 + .4 * noise(h, N, 70, 280, 4))[..., None] * (1 - .3 * grit)[..., None]
        ck, _ = cracks(h, [(r.uniform(80, 500), r.uniform(.2, .8), r.uniform(1, 2.2)) for _ in range(16)]); H = 5 * (t["h"] - .5) + 4 * (u["h"] - .5) + 2.4 * g + 2 * grit + 5 * sw * st(sw, 0, .06) - 7 * ck + 5 * noise(h, N, 40, 90, 3)
        for _ in range(26): x0 = int(r.uniform(0, N)); k = np.arange(h); xs = (x0 + .3 * k + I.gaussian_filter1d(np.cumsum(r.normal(0, .8, h)), 1.5)).astype(int) % N; H[k, xs] -= 5; c[k, xs] *= .45
        put(row, c, np.full((h, N), .93, np.float32), H, .5)
    done("room-log")

if what == "board":
    A, Bp, Hk = scan("wood_planks"), scan("brown_planks_09"), scan("hinoki_planks"); Gr = scan("rough_wood", .8, True); ra, rb, rh = boards(A), boards(Bp), boards(Hk); assert ra and rh, "no boards found"
    def board(row, s, rows, scale, tint, keep, rough, worn=0.0, splits=2, hard=1.0):
        h = row[1]; Y, X = YX(h); t = lay(s, Y + 5 * (noise(h, N, 120, 600, 2) - .5), X, scale, rows, 4, 700); gr = lay(Gr, Y, X, 3.1); gl = gr["c"].mean(-1, keepdims=True); gl = gl / I.gaussian_filter(gl, (30, 90, 0), mode=("nearest", "wrap", "nearest")); c = tinted(t["c"], tint, keep); c = c + .9 * (c - I.gaussian_filter(c, (1.6, 1.6, 0), mode=("nearest", "wrap", "nearest"))); c = np.clip(c, .01, 1) * gl ** (.55 if worn else .35); c *=\
            (.84 + .32 * noise(h, N, 14, 900, 3))[..., None] * (.88 + .24 * noise(h, N, 200, 420, 3))[..., None]
        ck, near = cracks(h, [(r.uniform(150, 900), r.uniform(.08, .92), r.uniform(1.4, 3.6)) for _ in range(splits)] + [(r.uniform(40, 260), r.uniform(.03, .97), r.uniform(.6, 1.4)) for _ in range(16)]); H = 5 * hard * (t["h"] - .5) + (4.5 if worn else 2.5) * np.clip(gl[..., 0] - 1, -.6, .4) - 7 * ck + 1.6 * (noise(h, N, 9, 700, 2) - .5) + 3 * (noise(h, N, 120, 300, 2) - .5); ro = rough + .16 * (noise(h, N, 50, 160, 4) - .5) + .3 * ck; c = c * (1 - .85 * ck[..., None])
        if worn: # what feet and chairs do: dents, scratches, old spills, dirt trodden into the edges
            for _ in range(int(120 * worn)): # scratches
                n = int(r.uniform(14, 260)); a = r.normal(0, .35); k = np.arange(n); y = r.uniform(0, h) + k * math.sin(a) + 3 * np.sin(k / 60 + a * 9); ok = (y > 1) & (y < h - 2); x = ((r.uniform(0, N) + k * math.cos(a))[ok] % N).astype(int); y = y[ok].astype(int); d = r.uniform(.3, 1); H[y, x] -= 2.2 * d; c[y, x] *= 1 + .3 * d * r.choice((-1, .8)); ro[y, x] += .1
            dent = np.zeros((h, N), np.float32); m = int(90 * worn); dent[r.integers(3, h - 3, m), r.integers(3, N - 3, m)] = r.uniform(.3, 1, m); dent = I.gaussian_filter(dent, 3.2) * 64; H -= 2.6 * np.clip(dent, 0, 1.2); c *= (1 - .16 * np.clip(dent, 0, 1))[..., None]
            for _ in range(7): cx, cy, R = r.uniform(0, N), r.uniform(0, h), r.uniform(16, 70); d = np.hypot((X - cx + N / 2) % N - N / 2, Y - cy) / R + .3 * (noise(h, N, 40, 40, 2) - .5); k = (1 - st(d, .7, 1)) * .1 + .16 * np.exp(-((d - .95) / .07) ** 2); c *= (1 - k * r.uniform(.4, 1.2))[..., None]; ro += .08 * k * 5
        e = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] - 13; ed = np.clip(1 - e / 22 + .8 * (noise(h, N, 20, 90, 3) - .5), 0, 1); c *= (1 - (.36 if worn else .2) * ed)[..., None]; put(row, c, np.clip(ro, .25, 1), H, .5)
    FT = [(.36, .216, .103), (.31, .184, .087), (.39, .244, .122), (.34, .202, .095), (.295, .179, .09), (.37, .225, .11), (.33, .202, .103), (.4, .253, .128), (.32, .189, .09), (.35, .221, .112)]
    for i, row in enumerate(FLOOR): board(row, *((Bp, rb, 2.8) if i % 3 == 2 and rb else (A, ra, 1.87)), FT[i], .55, .5, 1.0, 2 + i % 2); print("floor", i, flush=True)
    CT = [(.42, .279, .148), (.38, .244, .124), (.45, .302, .164), (.36, .231, .12), (.41, .265, .138), (.43, .288, .156), (.37, .242, .128), (.4, .27, .146)]
    for i, row in enumerate(CEIL): board(row, Hk, rh, 1.48, CT[i], .6, .66, 0, 1 + i % 2)
    for i, row in enumerate(SKIRT): board(row, A, ra, 1.87, [(.19, .11, .06), (.165, .098, .055)][i], .5, .5, .5, 1)
    h = IRON[1]; q = noise(h, N, 20, 40, 5)[..., None]; put(IRON, np.array((.07, .062, .056)) * (1 - st(q, .5, .7)) + st(q, .5, .7) * np.array((.16, .08, .042)), .5 + .3 * q[..., 0], 3 * q[..., 0], .4)
    h = DARK[1]; put(DARK, np.array((.05, .036, .024)) * (.5 + noise(h, N, 8, 20, 3))[..., None], np.ones((h, N), np.float32), 3 * noise(h, N, 6, 10, 2), .5); done("room-board")

if what == "save":
    X0, X1, Z0, Z1, RIDGE, EAVE, CO, L0 = -4.4, 4.4, -9.4, -2.2, 6.3, 3.3, .285, .15 # house.js: HOUSE, COURSE, LOG_R
    DOOR = (-.65, .65, 0, 2.2875); WIN = dict(front=[(1.45, 3.35, .8625, 2.2875), (-3.35, -1.45, .8625, 2.2875)], back=[(1.7, 3.1, 1.1475, 2.2875)], left=[(-5.2, -3.6, 1.005, 2.145)], right=[(-4.6, -3.2, 1.29, 2.145)])
    IN = .35; CZ = (Z0 + Z1) / 2; TAN = (RIDGE - EAVE) / 3.6; h01 = lambda *a: (math.sin(sum(v * k for v, k in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453) % 1
    HALF = lambda y: (RIDGE - .085 - y) / TAN # (half the gable's width up to the ceiling's boards)
    seed = [3.0]
    def rnd(): seed[0] += 1; return h01(seed[0], 4.4, 1.7)
    def grid(n, m): j = np.arange(m - 1); a = np.arange(n - 1)[:, None] * m; return np.stack([a + j, a + j + 1, a + m + j + 1, a + m + j], -1).reshape(-1, 4)
    class Heap:
        def __init__(s): s.V, s.F, s.U, s.C, s.n = [], [], [], [], 0
        def add(s, V, F, U, col, out):
            """out: a direction the faces must look (a vector, or one to each corner): they are turned to it. col: tone, or tone and dullness"""
            V = np.asarray(V, float).reshape(-1, 3); col = np.asarray(col, float); col = np.broadcast_to(col if col.ndim == 2 else col.reshape(1, -1), (len(V), col.shape[-1])); col = col if col.shape[1] == 4 else np.column_stack([col, np.ones(len(V))]); F = [list(f) for f in np.asarray(F, int).tolist()]; out = np.broadcast_to(np.asarray(out, float), V.shape); w = 0
            for f in F[::max(1, len(F) // 60)]: w += np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) + (np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[0]]) if len(f) > 3 else 0), out[f[0]])
            s.V.append(V); s.U.append(np.asarray(U, float).reshape(-1, 2)); s.C.append(col); s.F += [tuple(i + s.n for i in (f if w >= 0 else f[::-1])) for f in F]; s.n += len(V)
        def made(s, name, sheet):
            V, U, col = map(np.vstack, (s.V, s.U, s.C)); assert U[:, 0].min() >= 0 and U[:, 0].max() < 4 * N, (name, U[:, 0].min(), U[:, 0].max()); o = K.mesh(name, np.column_stack([V[:, 0], -V[:, 2], V[:, 1]]), s.F); m = o.data; li = np.empty(len(m.loops), int); m.loops.foreach_get("vertex_index", li)
            m.uv_layers.new(name="uv").data.foreach_set("uv", np.column_stack([U[li, 0] / N / 4, 1 - U[li, 1] / N]).ravel()); a = m.color_attributes.new("shade", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.clip(col / GAIN, 0, 1).ravel()); m.color_attributes.active_color = a
            g = D.materials.get(sheet) or D.materials.new(sheet); g.use_nodes = True; b = next(i for i in g.node_tree.nodes if i.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .8 if sheet == "room-log" else .7; m.materials.append(g); m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(50))
            if sheet == "room-board": K.mod(o, "WEIGHTED_NORMAL", keep_sharp=True); o = K.real(o); o.name = name; a = o.data.color_attributes["shade"]; o.data.color_attributes.active_color = a # (a sawn face stays flat up to its broken edge)
            return o
    class Wall:
        def __init__(s, name): s.name, s.X = name, name in ("front", "back"); s.sg = -1 if name in ("front", "right") else 1; s.face = dict(front=Z1, back=Z0, left=X0, right=X1)[name] + s.sg * IN; s.out = np.array((0, 0, s.sg) if s.X else (s.sg, 0, 0), float); s.id = "front back left right".split().index(name)
        def at(s, u, y, d): u, y, d = np.broadcast_arrays(u, y, d); o = s.face + s.sg * d; return np.stack([u, y, o] if s.X else [o, y, u], -1) # d: out into the room
    WALLS = {n: Wall(n) for n in ("front", "back", "left", "right")}
    def years(P): # smoke under the roof and over the hearth, hands and boots by the door, dust low down
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; c = np.ones(P.shape); smoke = np.clip((y - 2.4) / 3.6, 0, 1) * .2 + .34 * np.exp(-(x / 1.5) ** 2 - ((z + 9.05) / .9) ** 2) * np.clip((y - .6) / 1.6, 0, 1); c = c * (1 - smoke[..., None] * np.array((.9, 1, 1.1)))
        hand = np.exp(-((np.abs(x) - 1.0) / .32) ** 2 - ((y - 1.15) / .4) ** 2 - ((z + 2.55) / .3) ** 2) * .2; low = np.clip(1 - (y - .06) / .45, 0, 1) ** 1.6 * .26; return c * (1 - hand - low)[..., None]
    class Log:
        def __init__(s, w, k, y, p, q, slope=False):
            h = lambda j: h01(k + 1, w.id * 2.3 + .4, 7.7, j); s.w, s.k, s.y, s.p, s.q, s.slope = w, k, y, p, q, slope; s.r = .138 + .02 * (.5 + .45 * math.sin(k * math.pi + 1.1 + w.id)) + .008 * (h(1) - .5); s.taper = (h(2) - .5) * .004; s.f = [6.283 * h(j) for j in range(10, 22)]; s.bow = .003 + .006 * h(3); s.set = -.012 * h(4)
            s.row = LOGS[(k * 4 + w.id * 3 + int(h(5) * 2)) % len(LOGS)]; s.off = 200 + 3800 * h(6); s.dir = 1 if h(7) < .5 else -1; s.turn = 1 if h(8) < .5 else -1; t = .8 + .36 * h(9); s.tone = np.array((t, t * (1 - .05 * (h(22) - .3)), t * (1 - .16 * (h(23) - .4)))); s.nubs = [(p + (q - p) * h01(k, i, p, 30), (h01(k, i, p, 50) - .5) * 2, .03 + .035 * h01(k, i, p, 70)) for i in range(int((q - p) * 1.3))]
        def surf(s, u, a): # -> up, out
            f = s.f; R = s.r + s.taper * u + .003 * np.sin(u * 1.9 + f[0]) + .0045 * np.sin(2 * a + u * .4 + f[1]) + .0028 * np.sin(3 * a - u * .9 + f[2]) + .002 * np.sin(u * 6.1 + a * 2 + f[3]) + .0013 * np.sin(u * 14 + a * 5 + f[4])
            for ku, ka, ks in s.nubs: R = R + .009 * np.exp(-((u - ku) / ks) ** 2 - ((a - ka) * .145 / ks) ** 2)
            v = R * np.sin(a); lim = .128; v = np.where(np.abs(v) > lim, np.sign(v) * (lim + .013 * (1 - np.exp(-(np.abs(v) - lim) / .013))), v); return s.y + v + .004 * np.sin(u * .8 + f[5]), np.minimum(-s.r + s.set + R * np.cos(a) + s.bow * np.sin(u * .55 + f[6]), .012)
        def build(s, H, step, around):
            n = max(3, int(round((s.q - s.p) / step)) + 1); u = np.linspace(s.p, s.q, n); a = np.linspace(-1.5, 1.5, around); U, A = np.meshgrid(u, a, indexing="ij"); Y, O = s.surf(U, A); Y = np.where(np.abs(A) == 1.5, Y, Y); V = np.abs((A * .147 * PX * s.turn + 154) % 616 - 308) - 154; T = np.stack([s.off + s.dir * U * PX + (10 * PX if s.dir < 0 or s.p < 0 else 0), s.row[0] + 160 + V], -1); T[..., 0] -= math.floor(T[..., 0].min() / N) * N
            if s.slope: L = np.maximum(HALF(Y), .02); U = np.clip(U, CZ - L, CZ + L)
            P = s.w.at(U, Y, O); m = around; gap = np.clip((np.abs(A) - .62) / .5, 0, 1); c = years(P) * s.tone * (1 - .3 * gap)[..., None]; H.add(P, np.vstack([grid(n, m)]), T, c.reshape(-1, 3), s.w.out); b = P[:, [0, -1]]; H.add(b, grid(n, 2), T[:, [0, -1]], c[:, [0, -1]].reshape(-1, 3) * .5, -s.w.out) # (closed behind: no lamp shines through)
    def mortar(H, l, ups, step, end=False):
        w = l.w; p, q = l.p, l.q
        if l.y + CO > RIDGE - .3: return
        n = max(3, int(round((q - p) / step)) + 1); u = np.linspace(p, q, n); S = lambda k, f: np.sin(u * f + l.f[k]); rough = np.array([h01(l.k, w.id, i, 3) for i in range(n)]) - .5; up = next((o for o in ups if o.p <= (p + q) / 2 <= o.q), None) or Log(w, l.k + 1, l.y + CO, p, q)
        back = -.05 + .006 * S(0, 3.1) + .005 * S(1, 8.3) + .005 * rough; R = []
        for o, sg, f in ((l, 1, 4), (up, -1, 6)):
            sm = np.clip(S(f, 2.7) + .6 * S(f + 1, 6.1) + rough * .8 - .6, 0, 1); a = .98 - .2 * sm - .06 * rough; Y, O = o.surf(u, sg * a); Y2, O2 = o.surf(u, sg * (a - .1)); two = [(Y2 - sg * .012, O2 - .012), (Y - sg * .001, O + .002)]; R += two if sg > 0 else two[::-1]
        R.insert(2, ((R[1][0] + R[2][0]) / 2, back)); Y = np.array([a for a, _ in R]).T; O = np.array([b for _, b in R]).T; U = np.broadcast_to(u[:, None], Y.shape); free = ~np.any([(u >= o.p - .02) & (u <= o.q + .02) for o in ups] or [u < -99], 0) & (l.y + CO < EAVE + .1); Y = np.where(free[:, None], np.minimum(Y, l.y + CO / 2 - .012), Y)
        if l.slope or l.k >= 10: L = np.maximum(HALF(Y), .02); U = np.clip(U, CZ - L, CZ + L) if not w.X else U
        P = w.at(U, Y, O); arc = np.cumsum(np.hypot(np.diff(Y, axis=1, prepend=Y[:, :1]), np.diff(O, axis=1, prepend=O[:, :1])), 1); arc = arc - arc.mean(1, keepdims=True); row = MORT[int(h01(l.k, w.id, 9) * 4)]; t = 1.0 + .22 * h01(l.k, w.id, p, 5); c = years(P) * t * np.where(np.arange(5)[None] % 4 == 0, .6, 1.0)[..., None]; H.add(P, grid(n, 5), np.stack([l.off + (U - p) * PX, row[0] + 64 + np.clip(arc * PX, -60, 60)], -1), c.reshape(-1, 3), w.out)
    def board(H, o, A, W, T, L, w, t, row, step, tone, bev=.003, wear=None, wild=1.0, edge=13):
        """A board from o along A (L long), w wide along W about o, its face t along T from o: edges broken, cupped a little."""
        o, A, W, T = (np.array(v, float) for v in (o, A, W, T)); n = max(2, int(L / step) + 1); s = np.r_[0, np.linspace(.004, L - .004, n), L]; h = w / 2; C0 = [(-h, 0), (-h, t - bev), (-h + bev * 1.1, t)] + [(0, t)] + [(h - bev * 1.1, t), (h, t - bev), (h, 0)]; f = [6.283 * rnd() for _ in range(5)]; off = 20 + rnd() * 4000; P, U, d = [], [], 1 if rnd() < .5 else -1; k = (row[1] / 2 - 1) / (h + t); k = min(k, PX * 1.0); cup = wild * (rnd() - .4) * .0016
        for i, x in enumerate(s):
            tip = i in (0, len(s) - 1)
            for a, c in C0: e = wild * .0008 * math.sin(x * 5 + f[0] + (a > 0) * 2) * (abs(a) > h * .8); lift = wild * .0009 * math.sin(x * 2.1 + f[1]) + cup * (1 - (a / h) ** 2); P.append(o + A * x + W * (a + e) + T * ((c - bev * .8 if tip and c > t - bev * .5 else c) + (lift if c > 0 else 0))); arc = a + math.copysign(max(0, t - c), a) * (abs(a) > h - .0001 or c < t); U.append((off + x * PX, row[0] + row[1] / 2 + d * arc * k))
        P = np.array(P); m = 7; c = np.full((len(P), 4), 1.0); c[:, :3] = np.array(tone); c[:, :3] *= np.where((np.arange(len(P)) % m == 0) | (np.arange(len(P)) % m == m - 1), .35, 1)[:, None]
        if wear is not None: c = wear(P, c)
        H.add(P, grid(len(s), m), U, c, T)
        for e, i in ((-1, 0), (1, len(s) - 1)): q = P[i * m:(i + 1) * m]; H.add(q, [list(range(7))], np.stack([off + 40 * np.arange(7), np.linspace(row[0] + 60, row[0] + row[1] - 60, 7)], -1), c[i * m:(i + 1) * m] * .6, A * e)
    # the ways that are walked: door to hearth, to the desk, to the counter
    WAYS = [((0, -2.3), (.1, -4.4)), ((.1, -4.4), (0, -7.9)), ((.1, -4.4), (-2.9, -4.9)), ((-2.9, -4.9), (-2.7, -7.6)), ((.1, -4.0), (2.95, -3.9)), ((2.95, -3.9), (2.95, -5.3))]
    def walked(x, z):
        b = np.zeros(np.shape(x))
        for (ax, az), (bx, bz) in WAYS: dx, dz = bx - ax, bz - az; t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1); b = np.maximum(b, np.exp(-(np.hypot(x - ax - dx * t, z - az - dz * t) / (.34 + .06 * np.sin(x * 5 + z * 3))) ** 2))
        return b
    def feet(P, c): # worn pale and smooth where one walks, dull and dusty along the walls
        x, z = P[:, 0], P[:, 2]; k = walked(x, z); wall = np.minimum.reduce([4.05 - np.abs(x), z + 9.05, -2.55 - z]); dust = np.clip(1 - (wall + .03 * np.sin(x * 9 + z * 7)) / .32, 0, 1); ash = np.exp(-(x / .8) ** 2 - ((z + 8.0) / .45) ** 2); wet = np.exp(-(x / .75) ** 2 - ((z + 2.35) / .5) ** 2)
        c[:, :3] *= (1 + .22 * k[:, None] * np.array((1, 1, 1.04))) * (1 - .3 * wet - .22 * ash)[:, None]; g = c[:, :3].mean(1, keepdims=True); c[:, :3] = c[:, :3] * (1 - .45 * dust[:, None]) + .45 * dust[:, None] * g * np.array((.86, .92, 1.0)); c[:, 3] *= 1.05 - .22 * k + .45 * dust + .2 * wet; return c
    def nail(H, p, T, A, r):
        T = np.array(T, float); A = np.array(A, float); B = np.cross(T, A); p = np.array(p, float); q = [(-1, -.7), (1, -.8), (1.05, .7), (-.95, .75)]; V = [p + (A * a + B * b) * r * 1.15 - T * .002 for a, b in q] + [p + (A * a + B * b) * r + T * .0007 for a, b in q]; x = 10 + rnd() * 4000; H.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [(x + a * 5, IRON[0] + 32 + b * 5) for a, b in q * 2], (.7, .7, .7), np.array(V) - p); H.add(V[4:], [(0, 1, 2, 3)], [(x + a * 5, IRON[0] + 32 + b * 5) for a, b in q], (1.1, 1.1, 1.1), T)
    def timbers(H, B, fine):
        """The roof's timbers: peeled logs, two trusses pegged and strapped. They wear the walls' own strips at the walls' own size."""
        g = np.random.default_rng(12); NY = np.array((0, 1, 0), float)
        def pole(a, b, r0, r1, n, step, seam, bow=.22, sink=.34):
            """From a to b, thinner at b; seam: the way its joint in the pattern looks (where nobody sees it)."""
            a, b, seam = (np.array(v, float) for v in (a, b, seam)); L = np.linalg.norm(b - a); A = (b - a) / L; P0 = seam - A * seam.dot(A); P0 /= np.linalg.norm(P0); Q = np.cross(A, P0); m = max(4, int(L / step) + 1); u = np.linspace(0, L, m)[:, None]; w = np.linspace(0, 2 * math.pi, n + 1)[None]; f = g.uniform(0, 6.283, 9)
            r = r0 + (r1 - r0) * u / L; R = r * (1 + .035 * np.sin(2 * w + u * .5 + f[0]) + .022 * np.sin(3 * w - u * 1.1 + f[1]) + .014 * np.sin(u * 5.3 + 2 * w + f[2]) + .012 * np.cos(round(2 * math.pi * r0 / .045) * w + f[3]) * np.clip(np.sin(u * 2.2 + f[4]) + .3, 0, 1))
            for _ in range(int(L * 1.6)): ku, ka, ks = g.uniform(0, L), g.uniform(0, 6.283), g.uniform(.035, .06); R = R + .13 * r0 * np.exp(-((u - ku) / ks) ** 2 - ((np.cos(w - ka) - 1) * 5 * (r0 / .1) ** 2) ** 2)
            c = a + A * u + (P0 * np.sin(u * 1.3 + f[5]) + Q * np.sin(u * .9 + f[6])) * r0 * bow * np.sin(math.pi * u / L); P = c[:, None] + (P0 * np.cos(w)[..., None] + Q * np.sin(w)[..., None]) * R[..., None]; N_ = P0 * np.cos(w)[..., None] + Q * np.sin(w)[..., None]
            arc = (w - math.pi) * r0 * PX; row = LOGS[int(g.integers(len(LOGS)))]; V = np.abs((arc + 154) % 616 - 308) - 154; off = 200 + 3800 * g.random(); d = 1 if g.random() < .5 else -1; T = np.stack([off + d * np.broadcast_to(u, R.shape) * PX + (8 * PX if d < 0 else 0), row[0] + 160 + np.broadcast_to(V, R.shape)], -1); T[..., 0] -= math.floor(T[..., 0].min() / N) * N
            t = .72 + .22 * g.random(); up = np.broadcast_to((N_ @ NY), R.shape); tone = np.array((t, t * .96, t * (.86 + .1 * g.random()))); C_ = years(P) * tone * (1 - sink * np.clip(up, 0, 1))[..., None]; H.add(P, grid(m, n + 1), T, C_.reshape(-1, 3), np.broadcast_to(N_, P.shape).reshape(-1, 3))
        def bar(P, w, t, up):
            """Strap iron along P, w wide along up, t thick, its edges broken."""
            P = [np.array(p, float) for p in P]; up = np.array(up, float); R = []; x0 = 10 + 3000 * g.random(); s_ = np.r_[0, np.cumsum([np.linalg.norm(q - p) for p, q in zip(P, P[1:])])]; e = t * .28; O = [(-w / 2, -t / 2), (-w / 2, t / 2 - e), (-w / 2 + e, t / 2), (w / 2 - e, t / 2), (w / 2, t / 2 - e), (w / 2, -t / 2)]
            V, U, Z = [], [], []
            for i, p in enumerate(P): v = np.cross(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)], up); v /= np.linalg.norm(v); V += [p + up * a_ + v * b_ for a_, b_ in O]; U += [(x0 + s_[i] * PX, IRON[0] + 32 + a_ * PX * .9) for a_, b_ in O]; Z += [up * a_ * .4 + v * (b_ + t) for a_, b_ in O]
            B.add(V, grid(len(P), 6), U, np.tile([[.62] * 3, [.8] * 3, [1.15] * 3, [1.15] * 3, [.8] * 3, [.62] * 3], (len(P), 1)), Z)
        def knob(p, T, r, iron=True, h=.6):
            """A bolt's head or a peg's end, standing off its wood along T."""
            T = np.array(T, float); T /= np.linalg.norm(T); A = np.cross(T, (0, 1, 0) if abs(T[1]) < .9 else (1, 0, 0)); A /= np.linalg.norm(A); Bv = np.cross(T, A); k = 10 if fine else 7; w = np.arange(k + 1) * 2 * math.pi / k; V, U = [], []; row = IRON if iron else SKIRT[0]; x = 20 + 3800 * g.random()
            for q, z in ((1.0, -.3), (1.0, h * .55), (.72, h * .92), (0.0, h)): V += [np.array(p) + (A * math.cos(a_) + Bv * math.sin(a_)) * r * q + T * r * z for a_ in w]; U += [(x + math.cos(a_) * r * q * 700, row[0] + row[1] / 2 + math.sin(a_) * r * q * 700) for a_ in w]
            B.add(V, grid(4, k + 1), U, (1.0, 1.0, 1.0) if iron else (.8, .74, .66), np.array(V) - (np.array(p) - T * r))
        J = lambda x, y, z: (x, z, -y); CY, T = 5.8, 3 / 3.6; n_, st = (14, .13) if fine else (9, .3)
        for i in range(9):
            x = -3.8 + .95 * i
            for s in (-1, 1): pole(J(x, CY + s * 3.5, 6.1 - 3.5 * T), J(x, CY + s * -.03, 6.125), .066 + .006 * g.random(), .056, n_, st, NY)
        pole(J(-4.1, CY, 6.02), J(4.1, CY, 6.02), .148, .132, 18 if fine else 12, st * 1.2, NY)
        for x, s0 in ((-2.2, -1), (2.2, 1)):
            away = (s0, .2, 0); pole(J(x, 2.5, 3.35), J(x, 9.1, 3.35), .138, .124, 18 if fine else 12, st * 1.1, NY, .14); pole(J(x, CY, 3.42), J(x, CY, 5.96), .098, .09, n_, st, away, .1)
            for s in (-1, 1): pole(J(x, CY + s * 3.22, 3.40), J(x, CY + s * .02, 5.93), .088, .078, n_, st, NY, .12); pole(J(x, CY + s * .05, 3.62), J(x, CY + s * 1.49, 4.79), .062, .056, n_, st, away, .1)
            for q in (-1, 1): # straps: a stirrup from the post round the tie, a heel strap over each foot; bolts through them, pegs through the joints
                bar([J(x + q * a_, CY, z) for a_, z in ((.104, 3.93), (.105, 3.60), (.12, 3.51), (.145, 3.44), (.147, 3.30), (.125, 3.235), (.08, 3.206), (0, 3.198))], .055, .007, (0, 0, 1))
                for z in (3.88, 3.70): knob(J(x + q * .108, CY, z), (q, 0, 0), .014)
                for z in (5.62, 5.50): knob(J(x + q * .088, CY + .02 * (z > 5.55), z), (q, 0, 0), .012, False, .9)
                for s in (-1, 1):
                    d = np.array((0, -s * 3.2, 2.53)); d /= np.linalg.norm(d); c = np.array((x, CY + s * 2.93, 3.52)); side = np.cross(d, (1, 0, 0)); bar([J(*(c + side * (.10 * a_) + np.array((q * b_, 0, 0)) - np.array((0, 0, e_)))) for a_, b_, e_ in ((s, 0, 0), (s * .9, .06, 0), (s * .4, .096, 0), (0, .10, .03), (0, .134, .14), (0, .146, .22), (0, .12, .285), (0, .07, .312), (0, 0, .318))], .05, .006, (0, 0, 1)); knob(J(x + q * .147, CY + s * 2.93, 3.36), (q, 0, 0), .013)
                    knob(J(x + q * .062, CY + s * 1.30, 4.66), (q, 0, 0), .011, False, .9); knob(J(x + q * .097, CY + s * .02, 3.74 - .14), (q, 0, 0), .011, False, .9)
    def build(fine):
        logs, bits, roof = Heap(), Heap(), Heap(); step, around = (.1, 14) if fine else (.18, 9); W = {n: {} for n in WALLS}
        for n, w in WALLS.items():
            a0, a1 = (X0 + .21, X1 - .21) if w.X else (Z0 + .21, Z1 - .21); holes = WIN[n] + ([DOOR] if n == "front" else []); y, k = (L0, 0) if w.X else (L0 - CO / 2, -1)
            while y < EAVE + .1:
                S = [(a0, a1)]
                for h0, h1, b, t in holes:
                    if b < y < t: S = [(p, q) for a, c in S for p, q in ((a, min(c, h0)), (max(a, h1), c)) if q - p > .04]
                W[n][k] = [Log(w, k, y, p, q) for p, q in S]; y += CO; k += 1
            while not w.X and y < RIDGE - .25: half = min(3.39, HALF(y - .14)); W[n][k] = [Log(w, k, y, CZ - half, CZ + half, True)]; y += CO; k += 1
        for n, w in WALLS.items():
            for k, L in W[n].items():
                for l in L: l.build(logs, step, around); mortar(logs, l, W[n].get(k + 1, []), step * (.7 if fine else .9))
        # the floor: wide old boards, their joints on the joists, a cut nail or two at every joist
        up = (0, 1, 0); TOP = .06; cuts = [X0 + .2]
        for lim in (-.62, .62, X1 - .2):
            a = cuts[-1]; n = max(1, round((lim - a) / .2)); g = np.array([.75 + .55 * rnd() for _ in range(n)]); cuts += list(a + np.cumsum(g / g.sum()) * (lim - a))
        JO = [Z0 + .3 + .62 * i for i in range(12)]; last = -1
        for x0, x1 in zip(cuts, cuts[1:]):
            mid = (x0 + x1) / 2; gap = .0035 + .0035 * rnd(); z = Z0 + .2; zend = Z1 + .02 if abs(mid) < .62 else Z1 - .2; js = sorted(JO[i] for i in {2 + int(rnd() * 3), 6 + int(rnd() * 4)}); ends = [z] + js + [zend]; row = int(rnd() * 9); row += row >= last; last = row
            for a, b in zip(ends, ends[1:]):
                t = .86 + .3 * rnd(); wm = rnd() - .5; board(bits, (mid, TOP - .024 + .0012 * (rnd() - .5), a + .001), (0, 0, 1), (1, 0, 0), up, b - a - .002 - .002 * rnd(), x1 - x0 - gap, .024, FLOOR[row % 10], .2 if fine else .34, (t, t * (1 + .03 * wm), t * (1 + .1 * wm)), .0026, feet); row = (row + 3) % 10
                for j in JO:
                    if a - .01 <= j <= b + .01 and abs(j - Z0 - .2) > .05:
                        off = .02 if abs(j - a) < .02 else -.02 if abs(j - b) < .02 else 0
                        for e in (-1, 1): nail(bits, (mid + e * ((x1 - x0) / 2 - .03 - .008 * rnd()), TOP + .0004, j + off + .008 * (rnd() - .5)), up, (0, 0, 1), .0034)
        bits.add([(X0 + .2, .038, Z0 + .2), (X1 - .2, .038, Z0 + .2), (X1 - .2, .038, Z1 + .02), (X0 + .2, .038, Z1 + .02)], [(0, 1, 2, 3)], [(100, DARK[0] + 10), (6000, DARK[0] + 10), (6000, DARK[0] + 54), (100, DARK[0] + 54)], (.6, .6, .6), up)
        # the ceiling, board by board up each slope, joined over the rafters
        run = 3.5; pitch = math.atan(TAN)
        for s in (1, -1):
            dn = np.array((0, -math.cos(pitch), -s * math.sin(pitch))); sl = np.array((0, -math.sin(pitch), s * math.cos(pitch))); ln = run / math.cos(pitch); g = np.array([.8 + .45 * rnd() for _ in range(24)]); g = np.r_[0, np.cumsum(g / g.sum()) * ln]; last = -1
            for a, b in zip(g, g[1:]):
                m = (a + b) / 2; c = np.array((0, RIDGE - .1, CZ)) + sl * m - dn * .012; js = sorted(X0 + .6 + .95 * i for i in {1 + int(rnd() * 3), 5 + int(rnd() * 3)}); xs = [X0 + .25] + js + [X1 - .25]; row = int(rnd() * 7); row += row >= last; last = row
                for p, q in zip(xs, xs[1:]):
                    t = .84 + .3 * rnd(); wm = rnd() - .5; sm = lambda P, c: (c.__setitem__((slice(None), slice(0, 3)), c[:, :3] * years(P)), c)[1]; board(roof, (p + .001, *(c + dn * .002 * (rnd() - .5))[1:]), (1, 0, 0), sl, dn, q - p - .003, b - a - .004 - .004 * rnd(), .022, CEIL[row % 8], .3 if fine else .6, (t, t * (1 + .02 * wm), t * (1 + .12 * wm)), .0022, sm, 1.6); row = (row + 3) % 8
            c0 = np.array((0, RIDGE - .1, CZ)) - dn * .02; roof.add([c0 + np.array((x, 0, 0)) + sl * v for x, v in ((X0 + .25, 0), (X1 - .25, 0), (X1 - .25, ln), (X0 + .25, ln))], [(0, 1, 2, 3)], [(100, DARK[0] + 10), (6000, DARK[0] + 10), (6000, DARK[0] + 54), (100, DARK[0] + 54)], (.6, .6, .6), dn)
        timbers(logs, bits, fine)
        # the skirting: a board at the logs' feet, its upper edge taken off, and a bead of dust on it
        for n, w in WALLS.items():
            a0, a1 = (X0 + IN, X1 - IN) if w.X else (Z0 + IN, Z1 - IN); al = w.at(1, 0, 0) - w.at(0, 0, 0)
            for p, q in {"front": [(a0, -.79), (.79, a1)], "back": [(a0, -1.2), (1.2, a1)]}.get(n, [(a0, a1)]):
                cut = [p] + ([p + (q - p) * (.35 + .3 * rnd())] if q - p > 4 else []) + [q]
                for a, b in zip(cut, cut[1:]):
                    t = .95 + .2 * rnd(); dusty = lambda P, c: (c.__setitem__((slice(None), slice(0, 3)), c[:, :3] * (1 + .5 * np.clip((P[:, 1:2] - .155) / .02, 0, 1))), c)[1]
                    board(bits, w.at(a + .001, .06 + .058, -.012), al, up, w.out, b - a - .002, .116, .033, SKIRT[int(rnd() * 2)], .25 if fine else .5, (t, t, t), .006, dusty, 1.5)
                    for x in np.arange(a + .12, b - .05, .62):
                        for y in (.09, .142): nail(bits, w.at(x + .01 * rnd(), y, .0214), w.out, al, .003)
        return logs, bits, roof
    def pick(L):
        K.bpy.ops.object.select_all(action="DESELECT")
        for o in L: o.select_set(True)
        C.view_layer.objects.active = L[0]
    def shade(L):
        s = C.scene; s.cycles.samples = 40; s.world.light_settings.distance = .3; s.render.bake.target = "VERTEX_COLORS"
        for o in L:
            m = o.data; keep = np.empty(len(m.vertices) * 4, np.float32); m.color_attributes["shade"].data.foreach_get("color", keep); m.color_attributes.active_color = m.color_attributes.new("ao", "FLOAT_COLOR", "POINT"); pick([o]); K.bpy.ops.object.bake(type="AO"); v = np.empty(len(keep), np.float32); m.color_attributes["ao"].data.foreach_get("color", v); v = v.reshape(-1, 4)[:, :1]; print(o.name, "shade", round(float(v.mean()), 3), flush=True); keep = keep.reshape(-1, 4); keep[:, :3] *= .4 + .6 * np.clip(v * 1.15, 0, 1); m.color_attributes.remove(m.color_attributes["ao"]); a = m.color_attributes["shade"]; a.data.foreach_set("color", keep.ravel()); m.color_attributes.active_color = a
    for tag, fine in (("room", True), ("room-1", False)):
        seed[0] = 3.0; K.start(); logs, bits, roof = build(fine); L = [logs.made("walls", "room-log"), bits.made("floor", "room-board"), roof.made("ceiling", "room-board")]; print([(o.name, K.tris(o)) for o in L], flush=True)
        if os.environ.get("AO", "1") == "1": shade(L)
        pick(L); f = f"{K.OUT}/{tag}.glb"; K.bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_apply=True, export_tangents=False, export_materials="EXPORT", export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False); print(K.subprocess.run(["node", K.HERE + "/pack.mjs", f, f"{K.WORLD}/models/{tag}", "1"], capture_output=True, text=True).stdout[-50:])
    M = K.WORLD + "/models/"; os.replace(M + "room-11.glb", M + "room1.glb"); os.remove(M + "room-1.glb"); print({f: os.path.getsize(M + f) >> 10 for f in ("room.glb", "room1.glb")})
