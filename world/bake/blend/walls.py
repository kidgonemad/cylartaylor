# The log walls of the house (walls.js puts them up): peeled logs in saddle
# notches, lime mortar, gables cut to the roof, a footing of field stone,
# casings and shutters.
#   walls.py log | bits   the two sheets, drawn strip by strip over scans
#                         (Poly Haven rough_wood, rock_boulder_dry, rock_boulder_cracked, rough_plaster_03: CC0)
#   walls.py ship         packs both again
#   walls.py save         the shapes, computer's and phone's; every log wears a stretch of a strip
# A sheet holds 1024 dots to the metre at 4096. Also needs scipy.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, numpy as np, math
from kit import D, C
what = sys.argv[1]; SIZE = int(os.environ.get("SIZE", 4096)); PX = 1024; N = 4096
# where things lie on the sheets, in dots from the top: (row, height)
STRIPS = 7; ROW = 512; ENDS = (3584, 512)          # log sheet: seven strips of 4 m, eight sawn ends
BOARD = [(0, 224), (224, 224), (448, 224), (672, 224)]; PAINT = [(896, 224), (1120, 224)]
MORT = [(1344 + 128 * i, 128) for i in range(4)]; STONE = (1856, 512); IRON = (2880, 128); BED = (3008, 512) # (STONE: two rows of eight)

def ship(name): # (only the logs' colour goes out at full size: files small enough for a phone)
    from PIL import Image
    B = os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu"; os.chmod(B, 0o755); run = []; log = name == "walls-log"
    for tail, sizes, q in (("", (4096 if log else 2048, 2048 if log else 1536), (75, 85) if log else (130, 85)), ("-n", (2048, 1536 if log else 1024), (130, 105) if log else (120, 170))):
        im = Image.open(f"{K.OUT}/{name}{tail}.png")
        for t, z, k in zip(("", "1"), sizes, q):
            f = f"{K.OUT}/{name}{tail}-{z}.png"; (im if z == im.width else Image.merge(im.mode, [c.resize((z, z), Image.LANCZOS) for c in im.split()])).save(f, compress_level=1); o = f"{K.WORLD}/textures/built/{name}{tail}{t}.ktx2"
            run.append((o, K.subprocess.Popen([B, "-ktx2", "-mipmap", "-comp_level", "2", "-q", str(k), "-output_file", o, *(["-linear", "-separate_rg_to_color_alpha"] if tail else ["-mip_srgb"]), "-file", f], stdout=K.subprocess.DEVNULL)))
    for o, p in run: print(os.path.basename(o), "FAILED" if p.wait() else os.path.getsize(o) >> 10, "KB", flush=True)
if what == "ship": ship("walls-log"); ship("walls-bits")
if what in ("log", "bits"):
    from scipy import ndimage as I
    from PIL import Image
    import urllib.request
    r = np.random.default_rng(11 if what == "log" else 23)
    def scan(name, res="2k"):
        K.scan(name, res); o = {}
        for k in "crh":
            f = f"{K.DL}/{name}-{k}-{res}.jpg"
            if os.path.exists(f): a = np.asarray(Image.open(f).convert("RGB" if k == "c" else "L"), np.float32) / 255; o[k] = a
        o["c"] = np.where(o["c"] < .04, o["c"] / 12.9, ((o["c"] + .055) / 1.055) ** 2.4); return o
    def noise(h, w, sy, sx, oct=3):
        """Soft noise 0..1, features sy by sx dots, running on over the sides."""
        a = np.zeros((h, w), np.float32)
        for k in range(oct):
            y, x = max(1.0, sy / 2 ** k), max(1.0, sx / 2 ** k); gh, gw = int(h / y) + 4, max(2, int(round(w / x))); g = r.random((gh, gw)).astype(np.float32)
            Y, X = np.meshgrid(np.arange(h) / y + 1, np.arange(w) / w * gw, indexing="ij"); a += I.map_coordinates(g, [Y, X], order=3 if min(y, x) > 3 else 1, mode="grid-wrap") * .5 ** k
        a -= a.mean(); return np.clip(.5 + a / (a.std() * 5), 0, 1)
    st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    def lay(s, Y, X, scale):
        """The scan at (Y, X) dots, grain along x, in three layers so that it does not come again."""
        H = s["c"].shape[0]; h, w = Y.shape; M = [noise(h, w, 150, 420, 3) for _ in range(3)]; M = np.stack(M); W = np.exp((M - M.max(0)) * 38); W /= W.sum(0); out = {}
        P = [(r.random() * H, r.random() * H, r.choice((-1, 1)), r.choice((-1, 1))) for _ in range(3)]
        for k, a in s.items():
            o = 0
            for (oy, ox, fy, fx), q in zip(P, W): # (scan's grain runs down: turned)
                c = [np.mod(ox + fx * X * scale, H), np.mod(oy + fy * Y * scale, H)]
                o = o + (np.stack([I.map_coordinates(a[..., i], c, order=1, mode="grid-wrap") for i in range(3)], -1) * q[..., None] if a.ndim == 3 else I.map_coordinates(a, c, order=1, mode="grid-wrap") * q)
            out[k] = o
        return out
    def timber(h, w, s, tint, grey, checks=3, knots=6, adze=0.0, scale=2.0, fine=26):
        """One strip: grain that parts round the knots, drying checks, axe facets. -> colour, roughness, height (dots)"""
        Y, X = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij"); Yw = Y + 14 * (noise(h, w, 400, 900, 2) - .5); kn = np.zeros((h, w), np.float32); ring = np.zeros_like(kn); lift = np.zeros_like(kn)
        for _ in range(knots):
            ky, kx, ks = r.uniform(.08, .92) * h, r.uniform(0, w), r.uniform(9, 24) * min(1, h / 320); dx = (X - kx + w / 2) % w - w / 2; dy = Yw - ky; d = np.hypot(dx * .8, dy)
            Yw = Yw - dy * .75 * np.exp(-(dx / (3.6 * ks)) ** 2 - (dy / (2.6 * ks)) ** 2); q = 1 - st(d + 3 * noise(h, w, 30, 30, 1), ks * .85, ks * 1.15); kn = np.maximum(kn, q); ring += q * (.5 + .5 * np.sin(d * .95 + kx)); lift += np.exp(-(d / (1.5 * ks)) ** 2) * ks * .3
        t = lay(s, Yw, X, scale); H = (t["h"] - .5) * 5; ck = np.zeros((h, w), np.float32); near = np.zeros_like(ck)
        def crack(x0, L, y0, wide):
            n = int(L); xs = np.arange(n); u = xs / n; path = y0 + np.cumsum(r.normal(0, .16, n)) * .8 + r.uniform(-14, 14) * u; path = I.gaussian_filter1d(path, 5) + 1.6 * np.repeat(r.random(n // 60 + 1), 60)[:n]
            ww = wide * np.sin(np.pi * u ** r.uniform(.6, 1.5)) ** .6 * (.65 + .7 * I.gaussian_filter1d(r.random(n), 9)); cx = ((x0 + xs) % w).astype(int); lo, hi = max(0, int(path.min() - 24)), min(h, int(path.max() + 24))
            if hi - lo < 4: return
            d = np.abs(np.arange(lo, hi)[:, None] - path[None]); q = np.clip((ww[None] / 2 - d) + .5, 0, 1) * np.clip(ww, 0, 1); ck[lo:hi, cx] = np.maximum(ck[lo:hi, cx], q * np.clip(.45 + ww / 6, 0, 1)); near[lo:hi, cx] = np.maximum(near[lo:hi, cx], np.exp(-(d / 9) ** 2) * np.clip(ww / 4, 0, 1))
        for i in range(checks): crack(r.uniform(0, w), r.uniform(.25, .6) * w, h * (.5 + r.uniform(-.3, .3)), r.uniform(3.2, 8.5))
        for i in range(fine): crack(r.uniform(0, w), r.uniform(70, 520), r.uniform(.03, .97) * h, r.uniform(.8, 2.4))
        lum = t["c"].mean(-1, keepdims=True); m = lum.mean(); c = (lum / m) ** 1.25; pat = noise(h, w, 170, 700, 4); pat = st(pat + grey - .5, .3, .72)[..., None]
        silver = np.array((.235, .218, .192)); c = c * (np.array(tint) * (1 - pat) + silver * pat); c *= (.72 + .56 * noise(h, w, 24, 900, 3))[..., None] * (.84 + .32 * noise(h, w, 260, 380, 3))[..., None]
        c = c * (1 - kn[..., None] * (.52 + .3 * ring[..., None])) * (1 - .9 * ck[..., None]) * (1 + .14 * near[..., None] * (1 - ck[..., None])); stain = st(noise(h, w, 90, 260, 4), .66, .82)[..., None]; c = c * (1 - .42 * stain)
        if adze: H += adze * 5 * np.abs(((X / 118 + 1.3 * noise(h, w, 130, 500, 2) + .2 * Y / 60) % 1) - .35) # (flat facets left by the broad axe, each with its ridge)
        H = H + lift - 11 * ck + kn * 1.2 * ring + 3.5 * (noise(h, w, 40, 500, 3) - .5); ro = np.clip(.74 + .2 * (1 - t.get("r", lum[..., 0] * 0 + .5)) + .1 * pat[..., 0] + .1 * ck, .5, 1); return c, ro, H
    col = np.zeros((N, N, 3), np.float32) + .1; rou = np.ones((N, N), np.float32) * .9; nor = np.zeros((N, N, 3), np.float32); nor[..., 2] = 1
    def put(y, h, x, w, c, ro, H, steep=1.0, wrap=True):
        dx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 if wrap else np.gradient(H, axis=1); dy = np.gradient(H, axis=0); n = np.dstack([-dx * steep, dy * steep, np.ones_like(H)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        cav = np.clip((I.gaussian_filter(H, 7, mode=("nearest", "wrap")) - H) * .05, -.12, .35)[..., None]; col[y:y + h, x:x + w] = c * (1 - cav); rou[y:y + h, x:x + w] = ro; nor[y:y + h, x:x + w] = n
    def done(name):
        g = np.clip(col, 0, 1); g = np.where(g < .0031308, g * 12.92, 1.055 * g ** (1 / 2.4) - .055); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
        Image.fromarray(u8(np.dstack([g, rou]))).save(f"{K.OUT}/{name}.png", compress_level=1); Image.fromarray(u8(nor * .5 + .5)).save(f"{K.OUT}/{name}-n.png", compress_level=1); ship(name)
    wood = scan("rough_wood")

if what == "log":
    TINT = [(.20, .128, .08), (.165, .105, .068), (.225, .15, .094), (.15, .1, .068), (.19, .126, .084), (.21, .134, .08), (.175, .122, .086)]; GREY = [.5, .66, .4, .74, .56, .46, .85]
    for i in range(STRIPS): put(i * ROW, ROW, 0, N, *timber(ROW, N, wood, TINT[i], GREY[i], checks=4 + i % 3, knots=8 + i % 4, adze=(0, 0, .8, 0, 1, 0, 0)[i]), steep=.55); print("strip", i, flush=True)
    for i in range(8): # the ends: rings round an own middle, checks from the heart out, saw or axe marks
        n = 512; Y, X = np.mgrid[0:n, 0:n].astype(np.float32); Y, X = (Y - 256) / 232, (X - 256) / 232; ox, oy = r.uniform(-.16, .16, 2); a = np.arctan2(Y - oy, X - ox); rad = np.hypot(X, Y); ho = np.hypot(X - ox * (1 - rad), Y - oy * (1 - rad)); wob = noise(n, n, 130, 130, 3) - .5; q = ho + .05 * wob + .012 * np.sin(3 * a + i) + .01 * np.sin(5 * a)
        k = r.uniform(20, 32); ph = (q * k + 1.1 * np.interp(q, np.linspace(0, 1.4, 40), r.random(40))) % 1; ring = ph ** 3; c = np.zeros((n, n, 3), np.float32) + np.array((.225, .165, .105)) * r.uniform(.62, 1.2); c *= (1 - .68 * ring)[..., None] * (.75 + .5 * noise(n, n, 7, 7, 2))[..., None]; g = st(noise(n, n, 120, 120, 4), .3, .7)[..., None]; f = r.uniform(.45, .95); c = c * (1 - f * g) + f * g * np.array((.17, .158, .14)) * (1 - .4 * ring)[..., None]
        ck = np.zeros((n, n), np.float32); H = -1.6 * ring + 2.5 * wob
        for j in range(r.integers(5, 10)):
            t0 = r.uniform(-math.pi, math.pi); big = j < 2; L0, L1 = (0, 1.1) if j == 0 else (r.uniform(0, .5), r.uniform(.6, 1.1)); da = (a - t0 - .12 * np.sin(q * 6 + j) * .6 + math.pi) % (2 * math.pi) - math.pi; d = np.abs(da) * q * 232; w = (r.uniform(4, 9) if big else r.uniform(1.2, 3)) * np.clip((q - L0) * 5, 0, 1) * np.clip((L1 - q) * 5, 0, 1) * (.4 + q); ck = np.maximum(ck, np.clip(w / 2 - d + .5, 0, 1) * np.clip(w, 0, 1))
        s = X * math.cos(i * 2.1) + Y * math.sin(i * 2.1); s2 = np.hypot(X - 3 * math.cos(i), Y - 3 * math.sin(i)); H += (1.1 * np.sin(s2 * 130 + 3 * wob) if i % 2 else 6 * np.abs(((s * 3.1 + wob) % 1) - .4)); H -= 14 * ck; rim = st(rad, .86, .99)[..., None]; c = c * (1 - .92 * ck[..., None]) * (1 - .45 * rim); put(ENDS[0], n, i * 512, n, c, np.clip(.86 + .1 * noise(n, n, 30, 30, 2), 0, 1), H, .5, False)
    done("walls-log")

if what == "bits":
    for i, (y, h) in enumerate(BOARD): put(y, h, 0, N, *timber(h, N, wood, [(.15, .092, .055), (.13, .088, .058), (.17, .11, .066), (.12, .08, .054)][i], [.6, .8, .5, .9][i], checks=3, knots=9, fine=30, scale=2.2), steep=.5)
    for y, h in PAINT: # an old green, let go along the grain and at the edges
        c, ro, H = timber(h, N, wood, (.15, .1, .065), .8, checks=2, knots=7, fine=26, scale=2.2); e = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] / 40; v = noise(h, N, 13, 240, 4) * .55 + noise(h, N, 90, 420, 4) * .5 + .2 * np.clip(1 - e, 0, 1) - .012 * H; bare = st(v, .56, .62); g = np.array((.066, .083, .068)) * (.7 + .6 * noise(h, N, 60, 300, 4))[..., None]; g = g * (.72 + .28 * (c / c.mean((0, 1)))); put(y, h, 0, N, g * (1 - bare[..., None]) + c * bare[..., None], ro * .5 + .5 * (.62 + .3 * bare), H + 1.2 * (1 - bare), .5)
    pl, rk, rc = scan("rough_plaster_03"), scan("rock_boulder_dry"), scan("rock_boulder_cracked")
    def lime(h, tone):
        Y, X = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(N, dtype=np.float32), indexing="ij"); t = lay(pl, Y, X, 1.33); u = lay(rk, Y, X, 1.8); g = noise(h, N, 5, 5, 2); grit = st(noise(h, N, 9, 9, 1), .74, .84); c = np.zeros((h, N, 3), np.float32) + np.array((.37, .345, .29)) * tone; c *= (.55 + .45 * u["c"].mean(-1) / u["c"].mean())[..., None] * (.8 + .4 * g)[..., None] * (.7 + .6 * noise(h, N, 90, 330, 4))[..., None]; c = c * (1 - .35 * grit[..., None])
        H = 7 * (t["h"] - .5) + 9 * (u["h"] - .5) + 4 * g + 3 * grit + 9 * (noise(h, N, 40, 70, 3) - .5); ck = np.zeros((h, N), np.float32)
        for _ in range(16): # cracks across it and along
            x0, n = r.uniform(0, N), int(h * 1.4) if r.random() < .6 else int(r.uniform(120, 500)); al = n < h * 1.5; m = np.arange(n); wob = np.cumsum(r.normal(0, .9, n)); px, py = (x0 + I.gaussian_filter1d(wob, 2) + .25 * m, m - 4.) if al else (x0 + m, h * r.uniform(.2, .8) + I.gaussian_filter1d(wob, 2))
            for a in (0, 1): yy = np.clip(py + (0 if al else a), 0, h - 1).astype(int); ck[yy, ((px + (a if al else 0)) % N).astype(int)] = 1
        ck = np.clip(I.gaussian_filter(ck, .8, mode=("nearest", "wrap")) * 1.7, 0, 1); return c * (1 - .75 * ck[..., None]), np.full((h, N), .95, np.float32), H - 7 * ck
    for (y, h), t in zip(MORT, (1, .84, 1.08, .92)): put(y, h, 0, N, *lime(h, t), steep=.55)
    put(BED[0], BED[1], 0, N, *lime(BED[1], .55), steep=.6)
    TONE = [(.2, .19, .175), (.15, .148, .145), (.2, .178, .148), (.13, .125, .115), (.18, .16, .14), (.165, .17, .17), (.175, .15, .13), (.145, .14, .125)]
    for i in range(16): # field stones: seen from in front, moss and earth below
        n = 512; Y, X = np.mgrid[0:n, 0:n].astype(np.float32); s = rk if i % 3 else rc; t = lay(s, Y, X, 1.5); l = t["c"] / t["c"].mean(); l = l * .45 + .55 * l.mean(-1, keepdims=True); c = l ** 1.1 * np.array(TONE[(i * 5) % 8]); H = 34 * (t["h"] - .5) + 10 * (noise(n, n, 110, 110, 3) - .5)
        m = noise(n, n, 60, 60, 5) + .3 * np.linspace(-1, 1, n)[:, None]; g = st(m, .55, .75); c = c * (1 - .75 * g[..., None]) + .75 * g[..., None] * np.array((.06, .075, .028)) * (.6 + .8 * noise(n, n, 6, 6, 2))[..., None]; li = st(noise(n, n, 34, 34, 4), .74, .8)[..., None]; c = c * (1 - .55 * li) + .55 * li * np.array((.27, .275, .22)); put(STONE[0] + 512 * (i // 8), n, (i % 8) * 512, n, c, np.full((n, n), .9, np.float32), H + 5 * g, .5, False)
    h = IRON[1]; q = noise(h, N, 30, 60, 5); c = np.array((.035, .032, .03)) * (1 - st(q, .45, .65))[..., None] + st(q, .45, .65)[..., None] * np.array((.11, .05, .024)) * (.6 + .8 * noise(h, N, 6, 6, 2))[..., None]; put(IRON[0], h, 0, N, c, .55 + .4 * q, 4 * q + 2 * noise(h, N, 8, 8, 2), .5)
    done("walls-bits")

if what == "save":
    X0, X1, Z0, Z1, RIDGE, EAVE, CO, L0 = -4.4, 4.4, -9.4, -2.2, 6.3, 3.3, .285, .15 # house.js: HOUSE, COURSE, LOG_R
    DOOR = (-.65, .65, 0, 2.2875); WIN = dict(front=[(1.45, 3.35, .8625, 2.2875), (-3.35, -1.45, .8625, 2.2875)], back=[(1.7, 3.1, 1.1475, 2.2875)], left=[(-5.2, -3.6, 1.005, 2.145)], right=[(-4.6, -3.2, 1.29, 2.145)])
    GAIN = 1.6; h01 = lambda *a: (math.sin(sum(v * k for v, k in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453) % 1
    class Heap:
        """Corners, faces, places on the sheet and shade, gathered."""
        def __init__(s): s.V, s.F, s.U, s.C, s.n = [], [], [], [], 0
        def add(s, V, F, U, col, flip=False):
            """V: corners (page's metres), F: faces of 3 or 4 corners, U: each corner's dot on the sheet (along, down), col: shade 0..GAIN each"""
            V = np.asarray(V, float).reshape(-1, 3); c = np.asarray(col, float); c = np.broadcast_to(c if c.ndim == 2 else c.reshape(1, 3), (len(V), 3)); F = np.asarray(F, int); s.V.append(V); s.U.append(np.asarray(U, float).reshape(-1, 2)); s.C.append(c); s.F += [tuple(f[::-1] if flip else f) for f in (F + s.n).tolist()]; s.n += len(V)
        def made(s, name, sheet):
            V, U, col = map(np.vstack, (s.V, s.U, s.C)); o = K.mesh(name, np.column_stack([V[:, 0], -V[:, 2], V[:, 1]]), s.F); m = o.data; li = np.empty(len(m.loops), int); m.loops.foreach_get("vertex_index", li)
            u = m.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.column_stack([U[li, 0] / N / 4, 1 - U[li, 1] / N]).ravel()) # (along: a quarter, walls.js makes it whole)
            a = m.color_attributes.new("shade", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.column_stack([np.clip(col / GAIN, 0, 1), np.ones(len(col))]).ravel()); m.color_attributes.active_color = a
            g = D.materials.get(sheet) or D.materials.new(sheet); g.use_nodes = True; q = g.node_tree; b = next(i for i in q.nodes if i.type == "BSDF_PRINCIPLED"); k = q.nodes.new("ShaderNodeVertexColor"); k.layer_name = "shade"; b.inputs["Roughness"].default_value = .8 if sheet == "walls-log" else .7; q.links.new(k.outputs[0], b.inputs["Base Color"]); m.materials.append(g)
            m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(48)); return o
    def grid(n, m, ring=False): # n rows of m
        j = np.arange(m if ring else m - 1); a = np.arange(n - 1)[:, None] * m; return np.stack([a + j, a + (j + 1) % m, a + m + (j + 1) % m, a + m + j], -1).reshape(-1, 4)

    class Wall:
        def __init__(s, name): # u along (x or z), out of the house, up
            s.name, s.X = name, name in ("front", "back"); s.sg = 1 if name in ("front", "right") else -1; s.face = dict(front=Z1, back=Z0, left=X0, right=X1)[name]; s.flip = (s.sg > 0) != s.X
        def at(s, u, y, d): # d: metres out from the wall's outer line
            u, y, d = np.broadcast_arrays(u, y, d); o = s.face + s.sg * d; return np.stack([u, y, o] if s.X else [o, y, u], -1)
    WALLS = {n: Wall(n) for n in ("front", "back", "left", "right")}
    def weather(w, P): # what the weather does to a place: under the porch and the eaves dry and brown, low down black-green, over the hearth sooty
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; wob = .06 * np.sin(x * 5.1 + z * 4.3) + .04 * np.sin(x * 13.7 - z * 11.9); low = np.clip(1 - (y + wob) / .55, 0, 1) ** 1.3; dry = np.exp(-((y - 3.35) / .45) ** 2) * .28
        c = np.ones(P.shape); c *= (1 - dry)[..., None]; c = c * (1 - .55 * low[..., None]) * (1 + low[..., None] * np.array((-.12, .1, -.14)))
        if w.name == "back": c = c * (1 - .3 * np.exp(-(x / .9) ** 2) * np.clip((y - 1) / 2.4, 0, 1))[..., None]
        if w.name == "front": c = c * np.array((1.1, 1.0, .9))
        return c
    HALF = lambda y: (RIDGE + .035 - y) / ((RIDGE - EAVE) / 3.6) # (half the gable's width under the roof's boards)
    CZ = (Z0 + Z1) / 2

    class Log:
        def __init__(s, w, k, y, p, q, ends, slope=False):
            h = lambda j: h01(k + 1, w.face + w.X * 3.3, round(p * 7) + 40, j); s.w, s.k, s.y, s.p, s.q, s.ends, s.slope, s.h = w, k, y, p, q, ends, slope, h; whole = lambda j: h01(k + 1, w.face + w.X * 3.3, 7.7, j) # (one trunk either side of an opening)
            thick = .5 + .5 * math.sin(k * math.pi + 1.2) * .9; s.r = .137 + .02 * thick + .008 * (whole(1) - .5); s.taper = (whole(2) - .5) * .0045; s.f = [6.283 * whole(j) for j in range(10, 22)]; s.bow = .004 + .007 * whole(3); s.set = -.002 - .012 * whole(4)
            s.strip = int((k * 3 + (w.X * 2 + (w.sg > 0)) * 2 + int(whole(5) * 2)) % STRIPS); s.off = 4096 * whole(6); s.dir = 1 if whole(7) < .5 else -1; s.turn = 1 if whole(8) < .5 else -1; t = .74 + .5 * whole(9); s.tone = np.array((t * (1 + .1 * (whole(22) - .5)), t, t * (1 - .16 * (whole(23) - .5)))); s.nubs = [(p + (q - p) * h(30 + i), (h(50 + i) - .5) * 2.4, .035 + .035 * h(70 + i)) for i in range(int((q - p) * 1.1))]
        def rad(s, u, a):
            f = s.f; R = s.r + s.taper * u + .0035 * np.sin(u * 1.9 + f[0]) + .0045 * np.sin(2 * a + u * .4 + f[1]) + .003 * np.sin(3 * a - u * .9 + f[2]) + .0022 * np.sin(u * 6.1 + a * 2 + f[3]) + .0014 * np.sin(u * 14 + a * 5 + f[4])
            for ku, ka, ks in s.nubs: R = R + .011 * np.exp(-((u - ku) / ks) ** 2 - ((a - ka) * .145 / ks) ** 2)
            return R
        def surf(s, u, a): # -> up, out
            f = s.f; R = s.rad(u, a); v = R * np.sin(a); lim = .128; v = np.where(np.abs(v) > lim, np.sign(v) * (lim + .013 * (1 - np.exp(-(np.abs(v) - lim) / .013))), v); return s.y + v + .004 * np.sin(u * .8 + f[5]), -s.r + s.set + R * np.cos(a) + s.bow * np.sin(u * .55 + f[6])
        def uv(s, u, a, fold=True):
            v = a * .147 * PX * s.turn; v = np.abs((v + 236) % 944 - 472) - 236 if fold else v; return np.stack([s.base + s.dir * u * PX, np.full(np.shape(v), s.strip * ROW + 256.) + v], -1)
        def build(s, H, step, around):
            w = s.w; lo, hi = s.p - .02, s.q + .02; s.base = s.off - s.dir * (lo - .6 if s.dir > 0 else hi + .6) * PX
            n = max(3, int(round((hi - lo) / step)) + 1); u = np.linspace(lo, hi, n); a = np.r_[np.linspace(-1.72, 1.72, around)]; U, A = np.meshgrid(u, a, indexing="ij"); Y, O = s.surf(U, A)
            if s.slope: L = np.maximum(HALF(Y), .02); U = np.clip(U, CZ - L, CZ + L)
            P = w.at(U, Y, O); m = around; F = np.vstack([grid(n, m), np.stack([np.arange(n - 1) * m + m - 1, np.arange(n - 1) * m, np.arange(1, n) * m, np.arange(1, n) * m + m - 1], -1)]); shade = weather(w, P) * s.tone
            gap = np.clip((np.abs(A) - .62) / .5, 0, 1); shade = shade * (1 - .38 * gap)[..., None]
            H.add(P, F, s.uv(U, A), shade.reshape(-1, 3), not w.flip)
            for e, over in zip((-1, 1), s.ends):
                if over: s.end(H, step, around, e, over)
        def end(s, H, step, around, e, over):
            """The log run on past the corner, whole, and its cut end."""
            w = s.w; c = s.p if e < 0 else s.q; h = lambda j: s.h(j + (90 if e < 0 else 120)); a0 = c; a1 = c + e * over; m = around + 5; a = np.linspace(-math.pi, math.pi, m + 1)[:-1]; n = max(4, int(round(over / step * 1.2)) + 2); tilt = (h(1) - .5) * .16, (h(2) - .5) * .12
            u = np.linspace(a0 - e * .05, a1, n)[:, None] + 0 * a[None]; A = np.broadcast_to(a, u.shape); Y, O = s.surf(u, A); u = u + (np.linspace(0, 1, n)[:, None] ** 2) * e * (np.sin(a) * tilt[0] + np.cos(a) * tilt[1]) * s.r; P = w.at(u, Y, O); near = np.clip(np.abs(u - c) / .09, 0, 1); shade = weather(w, P) * s.tone * (.6 + .4 * near)[..., None]; a2 = np.r_[a, math.pi]; pad = lambda q: np.concatenate([q, q[:, :1]], 1)
            uu = pad(u); H.add(pad(P), grid(n, m + 1), s.uv(uu, np.broadcast_to(a2, uu.shape)), pad(shade).reshape(-1, 3), w.flip == (e < 0))
            # the end: a worn rim, then the cut
            y0, o0 = Y[-1].mean(), O[-1].mean(); rho = np.array((1, .955, .86, .45, 0.)); push = np.array((0, .009, .014, .015 + .008 * h(3), .015 + .01 * h(4))); k = int(h(5) * 8); spin = h(6) * 6.283; G = []; T = []
            for q, d in zip(rho, push): jag = (.0025 * np.sin(a * 5 + h(7) * 9) if 0 < q < 1 else 0); G.append(w.at(u[-1] + e * (d + jag), y0 + (Y[-1] - y0) * q, o0 + (O[-1] - o0) * q)); ra = min(q, .985) * 232; T.append(np.stack([k * 512 + 256 + ra * np.cos(a + spin), ENDS[0] + 256 + ra * np.sin(a + spin)], -1))
            G = np.array(G); wet = weather(w, G) * (.82 + .4 * h(8)); wet[0] *= .75; H.add(G, grid(len(rho), m, True), np.array(T), wet.reshape(-1, 3), w.flip == (e < 0))

    def courses(a0, a1, y0, top, holes):
        y, k = y0, 0
        while y < top:
            S = [(a0, a1)]
            for h0, h1, b, t in holes:
                if b < y < t: S = [(p, q) for a, c in S for p, q in ((a, min(c, h0)), (max(a, h1), c)) if q - p > .04]
            yield k, y, S; y += CO; k += 1
    def build(fine):
        logs, bits = Heap(), Heap(); step, around = (.1, 15) if fine else (.17, 11); LOGS = {n: {} for n in WALLS}
        for n, w in WALLS.items():
            a0, a1 = (X0, X1) if w.X else (Z0, Z1); holes = WIN[n] + ([DOOR] if n == "front" else [])
            for k, y, S in courses(a0, a1, L0 if w.X else L0 + CO / 2, EAVE + .1, holes):
                for p, q in S:
                    ov = []
                    for e, c, lim in ((-1, p, a0), (1, q, a1)):
                        o = .25 + .15 * h01(k, w.face, e, w.X); top = not w.X and y + L0 > 2.95
                        if top: o = min(o, .26)
                        if not w.X and y + L0 > 3.05: o = 0
                        if n == "right" and e > 0 and k < 3: o = .19 + .01 * k # (the rain barrel stands there)
                        ov.append(o if abs(c - lim) < 1e-6 else 0)
                    LOGS[n].setdefault(k, []).append(Log(w, k, y, p, q, ov))
            if not w.X:
                y, k = L0 + CO / 2 + CO * 11, 11
                while y < RIDGE - .25: half = min(3.6, HALF(y - .14)); LOGS[n][k] = [Log(w, k, y, CZ - half, CZ + half, (0, 0), True)]; y += CO; k += 1
        for n, w in WALLS.items():
            for k, L in LOGS[n].items():
                for l in L:
                    l.build(logs, step * (.8 if n == "front" else 1), around + (2 if n == "front" else 0)); mortar(bits, l, LOGS[n].get(k + 1, []), step * (.75 if fine else .9))
        footing(bits, fine); shut = trim(bits, fine); return logs, bits, shut
    def mortar(H, l, ups, step):
        w = l.w; p, q = l.p, l.q
        if l.k == 11 and w.X or l.y + CO > RIDGE - .25: return
        n = max(3, int(round((q - p) / step)) + 1); u = np.linspace(p - .01, q + .01, n); S = lambda k, f: np.sin(u * f + l.f[k]) # its own unevenness
        rough = np.array([h01(l.k, w.face, i, 3) for i in range(n)]) - .5; up = next((o for o in ups if o.p <= (p + q) / 2 <= o.q), None) or Log(w, l.k + 1, l.y + CO, p, q, (0, 0))
        back = -.066 + .008 * S(0, 3.1) + .006 * S(1, 8.3) + .007 * rough; hole = np.clip((S(2, 2.3) + S(3, 3.9) * .8 - 1.45) * 4, 0, 1); back = np.maximum(back - .03 * hole, -.084) # (the room's own mortar begins at -.1)
        def edge(o, sg, f): # where it meets a log; smeared out over it here and there
            sm = np.clip(S(f, 2.7) + .6 * S(f + 1, 6.1) + rough * .8 - .5, 0, 1); a = 1.06 - .32 * sm - .12 * rough; Y, O = o.surf(u, sg * a); Y2, O2 = o.surf(u, sg * (a - .1)); return (Y - sg * .001, O + .002 - .012 * hole), (Y2 - sg * .012, O2 - .012), sm
        e1, i1, s1 = edge(l, 1, 4); e2, i2, s2 = edge(up, -1, 6); mid = lambda t: (e1[0] * (1 - t) + e2[0] * t, back + .003 * np.sin(u * 17 + t * 9))
        R = [i1, e1, mid(.3), mid(.7), e2, i2]; Y = np.array([a for a, _ in R]).T; O = np.array([b for _, b in R]).T; U = np.broadcast_to(u[:, None], Y.shape)
        free = ~np.any([(u >= o.p - .02) & (u <= o.q + .02) for o in ups] or [u < -99], 0) & (l.y + CO < EAVE + .1); Y = np.where(free[:, None], np.minimum(Y, l.y + CO / 2 - .025), Y) # (under a window: struck off below its sill)
        if l.slope or l.k >= 10 and not w.X: L = np.maximum(HALF(Y), .02); U = np.clip(U, CZ - L, CZ + L)
        P = w.at(U, Y, O); arc = np.cumsum(np.hypot(np.diff(Y, axis=1, prepend=Y[:, :1]), np.diff(O, axis=1, prepend=O[:, :1])), 1); arc = arc - arc.mean(1, keepdims=True); k = int(h01(l.k, w.face, 9) * 4); t = (.85 + .3 * h01(l.k, w.face, p, 5)); sh = weather(w, P) * t * 1.55; sh = sh * np.where(np.arange(6)[None] % 5 == 0, .55, 1.0)[..., None] * (1 - .5 * hole)[:, None, None]
        H.add(P, grid(n, 6), np.stack([l.off + (U - p) * PX + 30, MORT[k][0] + 64 + np.clip(arc * PX, -60, 60)], -1), sh.reshape(-1, 3), not w.flip)

    # ---- boards, nails, stones
    seed = [1.0]
    def rnd(): seed[0] += 1; return h01(seed[0], 5.5, 2.2)
    def board(H, o, A, W, T, L, w, t, fine, rows=BOARD, tone=1.0, bev=.006, wild=1.0, w1=None):
        """A sawn board: from o along A (L long), w wide along W about o, t thick along T from o."""
        o, A, W, T = (np.array(v, float) for v in (o, A, W, T)); A, W, T = (v / np.linalg.norm(v) for v in (A, W, T)); n = max(3, int(L / (.16 if fine else .3)) + 2); s = np.r_[0, np.linspace(.006, L - .006, n), L]; b = bev; h = w / 2
        C0 = [(-h, 0), (-h, t - b), (-h + b * .45, t - b * .3), (-h + b * 1.2, t), (0, t), (h - b * 1.2, t), (h - b * .45, t - b * .3), (h, t - b), (h, 0)]; f = [6.283 * rnd() for _ in range(6)]; row = rows[int(rnd() * len(rows)) % len(rows)]; off = rnd() * 4096; P, U = [], []; mid = sum(row) - row[1] / 2; ln = 0; arcs = np.cumsum([0] + [math.dist(C0[i], C0[i + 1]) for i in range(8)]); arcs -= arcs[4]
        for i, x in enumerate(s):
            tip = i in (0, len(s) - 1); k = 1 - (.006 / h if tip else 0); g = 1 if w1 is None else 1 + (w1 / w - 1) * x / L
            for (a, c), r in zip(C0, arcs):
                e = wild * .0022 * (math.sin(x * 7 + f[0] + (a > 0) * 2) + .7 * math.sin(x * 19 + f[1] + (a > 0) * 4)) * (abs(a) > h * .8); cup = wild * .0016 * math.sin(x * 2.3 + f[2]) + wild * .0012 * (abs(a) / h) ** 2; P.append(o + A * x + W * (a * k * g + e) + T * (c * (.86 if tip and c > 0 else 1) + (cup if c > 0 else 0))); U.append((off + x * PX, mid + np.clip(r * PX * min(1, 100 / (arcs[8] * PX)), -106, 106)))
        m = 9; F = grid(len(s), m).tolist(); fl = np.dot(np.cross(W, T), A) < 0; P = np.array(P); tt = tone * (.8 + .4 * rnd()); sh = np.full((len(P), 3), tt) * (1 + .06 * (rnd() - .5) * np.array((1, 0, -1))); sh = sh * np.where((np.arange(len(P)) % 9 == 0) | (np.arange(len(P)) % 9 == 8), .7, 1)[:, None]; H.add(P, F, U, sh, not fl)
        for i, back in ((0, True), (len(s) - 1, False)): q = P[i * m:(i + 1) * m]; H.add(q, [tuple(range(9))], np.stack([off + 40 * np.arange(9) / 9, np.linspace(mid - 60, mid + 60, 9)], -1), sh[i * m:(i + 1) * m] * .7, bool(back) != fl)
    def nail(H, p, T, r=.006): # a cut nail's head, driven not quite home
        T = np.array(T, float); a = np.cross(T, (0.3, 1, .2)); a /= np.linalg.norm(a); b = np.cross(T, a); an = np.arange(6) * math.pi / 3 + rnd() * 3; p = np.array(p) ; R = [p + (a * math.cos(t) + b * math.sin(t)) * r for t in an]; V = R + [q + T * .003 - (q - p) * .25 for q in R] + [p + T * .0042]; c = IRON[0] + 60; x = rnd() * 4000; H.add(V, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], [(x + 5 * math.cos(i), c + 5 * math.sin(i)) for i in range(13)], (1, 1, 1)); H.add(V, [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)], [(x + 5 * math.cos(i), c + 5 * math.sin(i)) for i in range(13)], (1.2, 1.2, 1.2))
    def trim(H, fine):
        def casing(w, a0, a1, y0, y1, door=False):
            out = w.at(0, 0, 1) - w.at(0, 0, 0); al = w.at(1, 0, 0) - w.at(0, 0, 0); P = lambda u, y, d: w.at(u, y, d); up = np.array((0, 1, 0)); sw = .165 if door else .145; c = (a0 + a1) / 2; hw = a1 - a0
            for e, s in ((a0, -1), (a1, 1)):
                x = e + s * (sw / 2 - .012); lo = .0 if door else y0 - .015; board(H, P(x, lo, -.03), up, al, out, y1 + .012 - lo, sw, .066, fine); board(H, P(e + s * .012, lo, -.17), up, out, al * -s, y1 - lo, .335, .034, fine, tone=.8)
                for y in np.arange(lo + .12, y1, .42): [nail(H, P(x + d + .008 * (rnd() - .5), y + .02 * (rnd() - .5), .0365), out) for d in (-.045, .045)]
            board(H, P(a0, y1 - .008, -.17), al, out, -up, hw, .335, .03, fine, tone=.7) # (the head's lining)
            ov = .2 if door else .17; hh = .19 if door else .165; board(H, P(a0 - ov, y1 + hh / 2 - .004, -.03), al, up, out, hw + 2 * ov, hh, .079, fine)
            for u in (a0 - ov + .07, a0 - .04, c, a1 + .04, a1 + ov - .07): [nail(H, P(u, y1 + hh / 2 + d, .0495), out) for d in (-.045, .045)]
            sl = np.array(out) * 1 - up * .2; board(H, P(a0 - ov - .035, y1 + hh - .001, .03), al, sl, up + out * .2, hw + 2 * ov + .07, .16, .026, fine) # (the drip board)
            if not door:
                sl = out - up * .17; board(H, P(a0 - .19, y0 - .045, .035), al, sl, up + out * .17, hw + .38, .27, .05, fine, bev=.009); board(H, P(a0 - .13, y0 - .115, -.03), al, up, out, hw + .26, .1, .062, fine, tone=.85)
                for u in np.linspace(a0 - .06, a1 + .06, 4): nail(H, P(u, y0 - .115, .0325), out)
        F = WALLS["front"]; casing(F, *DOOR, door=True)
        for n, w in WALLS.items():
            for o in WIN[n]: casing(w, *o)
        # the plank shutters, each on two strap hinges, folded back on the logs
        shut = Heap(); up = np.array((0, 1., 0)); out = np.array((0, 0, 1.))
        for s in (-1, 1):
            G = shut if s < 0 else H; Wd, y0, H1, x, z = .61, .86, 1.43, s * 3.47, -2.16; al = np.array((s, 0, 0.)); e = 0; ws = np.array([.9 + .25 * rnd() for _ in range(4)]); ws *= Wd / ws.sum()
            for k in ws: board(G, (x + s * (e + k / 2), y0 + .012 * rnd(), z - .013), up, al, out, H1 - .02 * rnd(), k - .007, .026, fine, rows=PAINT, bev=.004); e += k
            for y in (y0 + .2, y0 + H1 - .2):
                board(G, (x + s * .035, y, z + .012), al, up, out, Wd - .07, .115, .026, fine, rows=PAINT, tone=.95)
                board(G, (x - s * .004, y, z + .0375), al, up, out, .44, .046, .0055, fine, rows=[IRON], bev=.0015, wild=.4, tone=1.3, w1=.024)
                for u in (.06, .16, .28, .39): nail(G, (x + s * u, y + .004 * (rnd() - .5), z + .043), out, .008)
                for a, b, r in ((-.034, .034, .0125), (-.05, -.034, .009), (.034, .046, .009)): # the eye round its pin
                    t = np.arange(8) * math.pi / 4; V = [(x - s * .012 + r * math.cos(q), y + v, z + .031 + r * math.sin(q)) for v in (a, b) for q in t]; Q = [(300 + 6 * i, IRON[0] + 40 + 40 * j) for j in (0, 1) for i in range(8)]; G.add(V, grid(2, 8, True), Q, (1.1, 1.1, 1.1), True); G.add(V[8:], [(0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7)], Q[8:], (1.1, 1.1, 1.1), True)
                board(H, (x - s * .012, y, -2.21), al * -1, up, out, .075, .034, .062, fine, rows=[IRON], bev=.0015, wild=.3) # the pin's plate, on the casing
            d = np.array((s * (Wd - .16), H1 - .54, 0)); board(G, np.array((x + s * .08, y0 + .27, z + .012)), d, np.cross(d, out), out, np.linalg.norm(d), .105, .025, fine, rows=PAINT, tone=.95)
            for i in range(4): u = Wd * (i + .5) / 4; [nail(G, (x + s * u, y + dy, z + .0385), out, .0055) for y in (y0 + .2, y0 + H1 - .2) for dy in (-.036, .036)]
        return shut
    def footing(H, fine):
        """Field stones in a bed of mortar under all four walls."""
        M, J = (24, 10) if fine else (18, 8)
        def stone(w, u, y, a, b, d, base, k):
            # a boulder let into its bed: round the back as well, so from above it is a stone and not a shell; faces where it split
            t = np.arange(M) * 2 * math.pi / M; f = [6.283 * rnd() for _ in range(5)]; sq = 2.2 + .9 * rnd(); R = (np.abs(np.cos(t)) ** sq + np.abs(np.sin(t)) ** sq) ** (-1 / sq) * (1 + .06 * np.sin(2 * t + f[0]) + .05 * np.sin(3 * t + f[1]) + .035 * np.sin(5 * t + f[2])); V, U, sh = [], [], []; mx = 1 if rnd() < .5 else -1; tn = .8 + .45 * rnd(); lean = (rnd() - .5) * .3, .12 + .2 * rnd()
            g_ = np.random.default_rng(int(abs(u) * 9973 + abs(y) * 977) + k); cutp = [(g_.uniform(0, 6.283), g_.uniform(.5, .95), g_.uniform(.45, .9)) for _ in range(4)]; d *= 1.18; ring = lambda q: (np.sin(q) ** .82, np.sign(np.cos(q)) * abs(np.cos(q)) ** .8)
            for q in np.linspace(0, 1, J) ** .92 * 2.05:
                r, c = ring(q); e = np.cos(t) * R * r; g = np.sin(t) * R * r; top_ = np.full(M, 9.0)
                for h, l, k_ in cutp: top_ = np.minimum(top_, 1.02 - k_ * np.maximum(0, e * math.cos(h) + g * math.sin(h) - (1 - l)))
                D_ = d * np.minimum(c, top_) * (1 + .10 * np.sin(e * 3 + f[3]) + .08 * np.sin(g * 4 + f[4]) + lean[0] * e - lean[1] * g) if c > 0 else np.full(M, d * c); lump = 1 + .035 * np.sin(e * 7 + f[1] + 3 * c) * np.sin(g * 6 + f[2]) + .02 * np.sin(e * 15 + g * 11 + f[0]); P = w.at(u + e * a * lump, y + g * b * lump, base + D_ * lump); V.append(P)
                m_ = 205 * q / 2.05; U.append(np.stack([(k % 8) * 512 + 256 + mx * np.cos(t) * R * m_, STONE[0] + 512 * (k // 8) + 256 - np.sin(t) * R * m_], -1)); sh.append(weather(w, P) ** .6 * tn * (1 if q < 1.5 else .7))
            H.add(np.array(V), grid(J, M, True), np.array(U).reshape(-1, 2), np.array(sh).reshape(-1, 3), not w.flip)
        for n, w in WALLS.items():
            a0, a1 = (X0 - .05, X1 + .05) if w.X else (Z0 - .3, Z1 + .17); top = .1 if w.X else .165; out = .035 if w.X else .055; parts = [(a0, -.82), (.82, a1)] if n == "front" else [(a0, a1)]
            for p, q in parts:
                m = max(4, int((q - p) / (.12 if fine else .22))); u = np.linspace(p, q, m); prof = [(top + .045, -.14), (top + .012, -.035), (top - .03, .012), (.06, .03), (-.35, .06)]; Y = np.array([[y + .012 * math.sin(x * 5 + i) + .008 * math.sin(x * 13 + 2 * i) for i, (y, _) in enumerate(prof)] for x in u]); O = np.array([[o + out - .035 + .009 * math.sin(x * 7.3 + i * 2) + .006 * math.sin(x * 19 + i) for i, (_, o) in enumerate(prof)] for x in u]); P = w.at(u[:, None], Y, O); H.add(P, grid(m, 5), np.stack([np.broadcast_to(u[:, None] - p, Y.shape) * PX, BED[0] + 20 + np.broadcast_to(np.array((0, 110, 160, 260, 440)), Y.shape)], -1), (weather(w, P) ** .7).reshape(-1, 3), w.flip)
                for i in range(2): e = u[0] if i == 0 else u[-1]; s = -1 if i == 0 else 1; V = np.vstack([P[0 if i == 0 else -1], w.at(e, np.array((-.35, top + .045)), -.3)]); H.add(V, [tuple(range(7))], np.stack([4000 + V[:, 0] * 200, BED[0] + 250 - V[:, 1] * 300], -1), (.7, .7, .7), (s > 0) == w.flip)
                x = p + .02; k = int(rnd() * 16)
                while x < q - .05:
                    a = min(.09 + .15 * rnd() ** 1.3, (q - x) / 2 + .02); b = (.075 if w.X else .095) + .03 * rnd(); d = .055 + .05 * rnd(); stone(w, x + a, top - b * .92 + .02 * (rnd() - .5), a, b, d, out - .03, k % 16); k += 5; x += 2 * a + .012 + .02 * rnd()
                x = p - .1 * rnd()
                while x < q - .05: a = .13 + .14 * rnd(); a = min(a, (q - x) / 2 + .03); stone(w, x + a, -.1 + .03 * rnd() - (.03 if w.X else 0), a, .1 + .03 * rnd(), .1 + .05 * rnd(), out - .01, k % 16); k += 3; x += 2 * a + .02 + .03 * rnd()
    def shade(L): # each corner's own soft shade: how shut in it stands among the rest
        s = C.scene; s.cycles.samples = 40; s.world.light_settings.distance = .3; g = K.mesh("ground", [(-9, 14, 0), (9, 14, 0), (9, -2, 0), (-9, -2, 0)], [(0, 3, 2, 1)]); s.render.bake.target = "VERTEX_COLORS"
        for o in L:
            m = o.data; a = m.color_attributes["shade"]; keep = np.empty(len(m.vertices) * 4, np.float32); a.data.foreach_get("color", keep); q = m.color_attributes.new("ao", "FLOAT_COLOR", "POINT"); m.color_attributes.active_color = q; bpy_sel([o]); K.bpy.ops.object.bake(type="AO"); v = np.empty(len(m.vertices) * 4, np.float32); m.color_attributes["ao"].data.foreach_get("color", v); v = v.reshape(-1, 4)[:, :1]; print(o.name, "shade", float(v.mean()), flush=True)
            keep = keep.reshape(-1, 4); keep[:, :3] *= .38 + .62 * np.clip(v * 1.15, 0, 1); m.color_attributes.remove(m.color_attributes["ao"]); a = m.color_attributes["shade"]; a.data.foreach_set("color", keep.ravel()); m.color_attributes.active_color = a; m.color_attributes.render_color_index = 0
        D.objects.remove(g); s.render.bake.target = "IMAGE_TEXTURES"
    def bpy_sel(L):
        K.bpy.ops.object.select_all(action="DESELECT")
        for o in L: o.select_set(True)
        C.view_layer.objects.active = L[0]
    for tag, fine in (("walls", True), ("walls-1", False)):
        K.start(); logs, bits, shut = build(fine); L = [logs.made("logs", "walls-log"), bits.made("bits", "walls-bits"), shut.made("shutter", "walls-bits")]; print([(o.name, K.tris(o)) for o in L], flush=True)
        if os.environ.get("AO", "1") == "1": shade(L)
        bpy_sel(L); f = f"{K.OUT}/{tag}.glb"; K.bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_apply=True, export_tangents=False, export_materials="EXPORT", export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False)
        print(K.subprocess.run(["node", K.HERE + "/pack.mjs", f, f"{K.WORLD}/models/{tag}", "1"], capture_output=True, text=True).stdout[-60:])
    M = K.WORLD + "/models/"; os.replace(M + "walls-11.glb", M + "walls1.glb"); os.remove(M + "walls-1.glb"); print({f: os.path.getsize(M + f) >> 10 for f in ("walls.glb", "walls1.glb")})
