"""Pictures into the packed files the page reads (KTX2, Basis ETC1S).
  python3 -I bots/ktx.py scan <polyhaven name> <set name> [--turn] [--res 2k|4k]
      -> world/textures/pbr/<set>-c.ktx2 (colour, roughness in alpha) -n (relief: x as grey, y as alpha) -h (height, 1024), each also as ...1 (1024) for phones
  python3 -I bots/ktx.py file <in.png> <out name under world/textures, no ending> srgb|linear|relief [quality 1..255]
Every file's rows run bottom up (flipped here, as surface.js expects)."""
import sys, os, json, subprocess, urllib.request, io, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
D = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(D, "../world/textures/"); T = os.path.join(D, "dl/"); os.makedirs(T, exist_ok=True)
B = os.path.join(D, "node_modules/basisu/bin/linux/x64/basisu")
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()
def pack(img, rel, kind, q=200):
    p = T + rel.replace("/", "_") + ".png"; img.save(p, compress_level=1); o = W + rel + ".ktx2"; os.makedirs(os.path.dirname(o), exist_ok=True)
    a = [B, "-ktx2", "-mipmap", "-comp_level", "2", "-q", str(q), "-output_file", o] + (["-mip_srgb"] if kind == "srgb" else ["-linear"]) + (["-separate_rg_to_color_alpha"] if kind == "relief" else []) + ["-file", p]
    r = subprocess.run(a, capture_output=True, text=True)
    print(rel, os.path.getsize(o) // 1000 if r.returncode == 0 and os.path.exists(o) else "FAILED " + r.stdout[-300:], "KB")
im = lambda a: Image.fromarray((np.clip(a, 0, 255) + .5).astype(np.uint8))
if sys.argv[1] == "scan":
    name, out = sys.argv[2:4]; res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "2k"
    d = json.loads(get("https://api.polyhaven.com/files/" + name))
    def part(*ks):
        k = next((k for k in ks if k in d), None)
        if not k: return None
        f = T + f"{name}-{k}-{res}.jpg"
        if not os.path.exists(f): open(f, "wb").write(get(d[k][res]["jpg"]["url"]))
        return Image.open(f)
    c = part("Diffuse", "diffuse", "Color", "color"); s = c.size; A = lambda i: np.asarray(i.convert("RGB").resize(s, Image.LANCZOS), np.float32); G = lambda i: np.asarray(i.convert("L").resize(s, Image.LANCZOS), np.float32)
    C, N = A(c), A(part("nor_gl")); r = part("Rough", "rough"); ao = part("AO", "ao"); h = part("Displacement", "disp")
    R = G(r) if r else np.full(s[::-1], 204, np.float32)
    if ao: C = C * (G(ao) / 255)[..., None] ** .7
    H = im(G(h) if h else C.mean(2))
    if "--turn" in sys.argv: # (so the grain runs up the picture)
        C, N, R = [np.rot90(x, 1).copy() for x in (C, N, R)]; N[..., 0], N[..., 1] = 255 - N[..., 1].copy(), N[..., 0].copy(); H = H.rotate(90, expand=True)
    F = Image.FLIP_TOP_BOTTOM; cc, nn = im(np.dstack([C, R])).transpose(F), im(np.dstack([N[..., 0], N[..., 1], N[..., 0] * 0])).transpose(F)
    for t, z, q, qn in (("", 2048, 200, 235), ("1", 1024, 170, 200)):
        pack(cc.resize((z, z), Image.LANCZOS), f"pbr/{out}-c{t}", "srgb", q); pack(nn.resize((z, z), Image.LANCZOS), f"pbr/{out}-n{t}", "relief", qn)
    pack(H.transpose(F).resize((1024, 1024), Image.LANCZOS), f"pbr/{out}-h", "linear", 200)
else:
    pack(Image.open(sys.argv[2]).transpose(Image.FLIP_TOP_BOTTOM), sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 200)
