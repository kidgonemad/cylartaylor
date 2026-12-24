# The one sheet everything of wood and iron about the yard wears (yard.py): cut
# from scans (Poly Haven, CC0: rough_wood, pine_bark, bark_brown_02,
# weathered_brown_planks, wood_peeling_paint_weathered, rusty_metal_02) and the
# four sawn ends of ../ends.py; 2.4 m across. The crossing sign's two boards are
# painted on it: white lead over grey wood, black letters, both flaking.
#   python yardsheet.py <folder of the scans> <folder of the ends> <out> [size]
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
SRC, ENDS, OUT = sys.argv[1:4]; T = int(sys.argv[4]) if len(sys.argv) > 4 else 4096; M = 2.4; PX = T / M
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, 1) ** (1 / 2.4) - .055)
rng = np.random.default_rng(3); col = np.full((T, T, 3), .2, np.float32); rou = np.full((T, T), .9, np.float32); nor = np.zeros((T, T, 3), np.float32); nor[..., 2] = 1
def pic(n, k, res, size, turn=False):
    """A scan as size (metres) says it is, in the sheet's own fineness."""
    im = Image.open(f"{SRC}/{n}-{k}-{res}.jpg").convert("L" if k in "rh" else "RGB"); z = round(size * PX); a = np.asarray(im.resize((z, z), Image.LANCZOS), np.float32) / 255
    if k == "n": a = a * 2 - 1
    if turn:
        a = np.rot90(a).copy()
        if k == "n": a = np.stack([-a[..., 1], a[..., 0], a[..., 2]], -1)
    return a
def fill(a, w, h, dx=0, dy=0): z = a.shape[0]; return np.take(np.take(a, (np.arange(h) + dy) % z, 0), (np.arange(w) + dx) % z, 1)
def at(x, y, w, h): x0, x1 = round(x * PX), round((x + w) * PX); y0, y1 = T - round((y + h) * PX), T - round(y * PX); return slice(y0, y1), slice(x0, x1)
def tint(c, mean, sat=1.0, warm=(1, 1, 1), flat=1.0):
    c = lin(c); g = c.mean(2, keepdims=True); c = g + (c - g) * sat; m = c.mean(); c = m * (np.maximum(c, 1e-4) / m) ** flat; return np.clip(c * mean / c.mean() * np.array(warm), .004, .85)
def put(cell, c, r, n, deep=1.0):
    s = at(*cell); h, w = s[0].stop - s[0].start, s[1].stop - s[1].start; q = fill(n, w, h).copy(); q[..., :2] *= deep; col[s] = fill(c, w, h); rou[s] = fill(r, w, h); nor[s] = q / np.linalg.norm(q, axis=2, keepdims=True); return s
def noise(h, w, s, o=4, seed=0):
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32)
    for k in range(o):
        a, b = max(2, int(h / s * 2 ** k)), max(2, int(w / s * 2 ** k)); out += np.asarray(Image.fromarray(r.random((min(a, h), min(b, w)), np.float32)).resize((w, h), Image.BICUBIC)) * .5 ** k
    return (out - out.min()) / (out.max() - out.min())
rw = {k: pic("rough_wood", k, "4k", 1.2) for k in "crnh"}
put((0, 0, .85, 2.4), tint(rw["c"], .24, .42, (1.0, 1, .985)), np.clip(rw["r"] * .35 + .62, 0, 1), rw["n"], 1.25)
bp = {k: pic("weathered_brown_planks", k, "2k", .9) for k in "crn"}
s = at(1.0, 0, .45, 1.15); h, w = s[0].stop - s[0].start, s[1].stop - s[1].start # (oak that has held water: the same wood, brown and closer)
rb = {k: pic("rough_wood", k, "4k", .8) for k in "crn"}; put((1.0, 0, .45, 1.15), tint(rb["c"], .15, 1.5, (1.24, .98, .74), .9), np.clip(rb["r"] * .4 + .5, 0, 1), rb["n"], .9)
put((1.45, 0, .45, 1.15), tint(rb["c"][::-1, ::-1], .34, 1.2, (1.18, 1.0, .74), .62), np.clip(rb["r"] * .2 + .75, 0, 1), rb["n"][::-1, ::-1] * np.array((-1, -1, 1)), 1.1)
pb = {k: pic("pine_bark", k, "2k", .62) for k in "crn"}; put((1.9, 0, .5, 1.15), tint(pb["c"], .105, .45, (1.05, 1, .94)), np.clip(pb["r"] * .3 + .68, 0, 1), pb["n"], 1.2)
ir = {k: pic("rusty_metal_02", k, "2k", .55) for k in "crn"}; q_ = lin(ir["c"]); q_ = np.clip((q_[..., 0] - q_[..., 2]) / (q_.mean(2) + .02) * 1.1, 0, 1)[..., None]; ir["c"] = srgb(np.clip(lin(ir["c"]) * (.30 + .85 * q_), 0, 1)) # (what has not rusted is black, not grey)
put((.85, 0, .15, 2.4), tint(ir["c"], .062, .8, (1.05, 1, .95)), np.clip(ir["r"] * .5 + .38, 0, 1), ir["n"], 1.0)
# the sawn ends, each on its own; all round them the wood they were cut in
def end(i, x, y, d, own):
    s = at(x, y, d, d); h, w = s[0].stop - s[0].start, s[1].stop - s[1].start; im = np.asarray(Image.open(f"{ENDS}/end{i}.png").resize((w, h), Image.LANCZOS), np.float32) / 255; c = lin(im[..., :3]); yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; rr = np.hypot(xx, yy)
    g = c.mean(2, keepdims=True); c = (g + (c - g) * 1.15) * np.array(own); rim = np.clip((rr - .90) / .04, 0, 1)[..., None]; c = c * (1 - rim) + np.array((.055, .04, .028)) * rim * (.6 + .8 * noise(h, w, 14, 3, i))[..., None]; col[s] = np.clip(c, .004, .85); rou[s] = .9
    z = gaussian_filter(im[..., 3], .6); gy, gx = np.gradient(z); k = 26 * d * PX / 1024; n = np.stack([-gx * k, gy * k, np.ones_like(z)], -1); nor[s] = n / np.linalg.norm(n, axis=2, keepdims=True)
end(0, 1.0, 1.66, .70, (.62, .56, .48))
for i, (x, y) in enumerate(((1.71, 1.67), (2.05, 1.67), (1.71, 2.03), (2.05, 2.03))): end((1, 2, 3, 0)[i], x, y, .33, ((.92, .84, .70), (.70, .64, .55), (.86, .74, .58), (.60, .56, .50))[i])
# the sign's boards
pp = {k: pic("wood_peeling_paint_weathered", k, "2k", .9) for k in "ch"}; rh = {k: pic("rough_wood", k, "4k", .9, True) for k in "crn"}
def board(y, words, seed):
    s = at(1.0, y, 1.24, .24); h, w = s[0].stop - s[0].start, s[1].stop - s[1].start; c = lin(fill(pp["c"], w, h, 700 * seed, 330 * seed)); blue = gaussian_filter(c[..., 2] / (c.sum(2) + 1e-4), PX / 1400) # (where that paint still holds)
    q = (blue - .33) * 2.6 + (noise(h, w, 420, 4, seed) - .5) * 1.5 + .92; yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(yy, h - yy), np.minimum(xx, w - xx)) / PX; q -= .55 * np.exp(-edge / .012); q -= .5 * np.exp(-np.hypot(xx - w / 2, yy - h / 2) / PX / .03)
    hold = np.clip((q - .1) / .1, 0, 1); im = Image.new("L", (w * 2, h * 2)); g = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", int(h * 2 * .80))
    for t, cx, wide in words: # (cut from a stencil's drawing, filled in by hand)
        b = f.getbbox(t); k = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(k).text((4 - b[0], 4 - b[1]), t, 255, font=f); k = k.resize((int(wide * PX * 2), int(.158 * PX * 2)), Image.LANCZOS); im.paste(k, (int(cx * PX * 2 - k.width / 2), h - k.height // 2))
    ink = np.asarray(im.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(PX / 1200)), np.float32) / 255; ink = np.clip((ink - .5 + (noise(h, w, 30, 3, seed + 5) - .5) * .35) * 5 + .5, 0, 1); ink *= np.clip((q - .22) / .12, 0, 1) # (the black went first)
    wood = tint(fill(rh["c"], w, h, 90 * seed, 400), .17, .7); dirt = noise(h, w, 260, 5, seed + 9); run = np.asarray(Image.fromarray(rng.random((1, max(2, w // 14)), np.float32)).resize((w, h), Image.BICUBIC)); grain = lin(fill(rh["c"], w, h, 90 * seed, 400)).mean(2); grain = np.clip(grain / grain.mean(), .3, 1.6)
    white = np.array((.58, .575, .545)) * (.62 + .5 * dirt)[..., None] * (.80 + .20 * run)[..., None] * (.55 + .45 * np.clip(grain, 0, 1))[..., None]; black = np.array((.022, .021, .020)) * (.8 + 1.2 * dirt)[..., None]; p = white * (1 - ink[..., None]) + black * ink[..., None]
    rust = np.exp(-np.abs(xx - w / 2) / PX / .022) * np.clip((yy - h * .45) / (h * .55), 0, 1) * (.4 + .6 * run); p = p * (1 - .75 * rust[..., None]) + np.array((.16, .06, .02)) * .75 * rust[..., None]
    lip = np.clip(1 - np.abs(q - .13) / .10, 0, 1) * (1 - hold * .5); col[s] = np.clip((p * hold[..., None] + wood * (1 - hold[..., None])) * (1 - .45 * lip * (1 - hold))[..., None], .004, .85); rou[s] = .58 * hold + .92 * (1 - hold) + .1 * (dirt - .5)
    z = hold * .9; gy, gx = np.gradient(z); n = fill(rh["n"], w, h, 90 * seed, 400).copy(); n[..., :2] *= (.45 + .75 * (1 - hold))[..., None]; n[..., 0] -= gx * 1.6; n[..., 1] += gy * 1.6; nor[s] = n / np.linalg.norm(n, axis=2, keepdims=True)
board(1.16, [("RAILROAD", .62, 1.10)], 1); board(1.41, [("CROSS", .24, .43), ("ING", 1.02, .30)], 2)
u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
Image.fromarray(np.dstack([u8(srgb(col)), u8(rou)])).save(f"{OUT}/yard.png", compress_level=1); Image.fromarray(u8(nor * .5 + .5)).save(f"{OUT}/yard-n.png", compress_level=1); print("sheet", T, "%.0f dots a metre" % PX)
