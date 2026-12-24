# The record player on the shelf, an automatic of the seventies that changes
# records by itself, with its amplifier and two loudspeakers. No maker's name.
# models/player.glb: one sheet (player); shapes part0..part8 by what moves
# together (deck.js turns them), and the smoked cover (deck.js draws it).
# A corner's colour says how much it glows (red) and whether it is bare metal (alpha).
#   python player.py [sheet size, 0: only look] [samples]
# Written in the PAGE's axes. Lengths marked "deck.js" stand there too.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh
import numpy as np
from kit import D, C, Vector, Matrix
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import pieces
from pieces import *
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4); PHONE = float(os.environ.get("PHONE", ".5"))
V3 = Vector
# ---- where things are (deck.js) ----
SX, SZ, PLATE = -3.15, -8.815, 1.007        # the spindle, the mat's top
PX, PY, PZ = -2.970, 1.037, -8.9033         # the arm's pivot
REACH, DROP = .2195, .0195                  # the needle: so far out from the pivot, so far under it
REST_R, LEDGE, THICK = .205, 1.073, .0034   # where it rests (metres from the spindle), what the waiting records lie on, a record
TOP = .8778                                 # the shelf
X0, X1, Z0, Z1 = -3.335, -2.905, -8.985, -8.640; Y0, Y1 = .8895, .9765; DECK = .9790
DIST = math.hypot(SX - PX, SZ - PZ); to_s = math.atan2(SZ - PZ, SX - PX)
REST = math.acos((DIST ** 2 + REACH ** 2 - REST_R ** 2) / (2 * DIST * REACH)); PHI = to_s - REST
E_ = V3((math.cos(PHI), 0, math.sin(PHI))); S_ = V3((-math.sin(PHI), 0, math.cos(PHI))) # (along the arm, and in towards the records)
ARM = T((PX, PY, PZ)) @ Matrix(((E_.x, 0, S_.x, 0), (0, 1, 0, 0), (E_.z, 0, S_.z, 0), (0, 0, 0, 1)))
BETA = math.asin((REACH ** 2 + .066 ** 2 - DIST ** 2) / (2 * REACH * .066)) # (the head's bend: true to the groove at two radii)

# ---- drawn faces: the deck's, the amplifier's, the meters' ----
MM = 6; rs = np.random.RandomState(5)
F = lambda s, bold=0: ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf" % ("Bold" if bold else "Regular"), int(s * MM))
def soft(h, w, n, seed=0): # (a slow cloud, 0..1)
    q = np.random.RandomState(seed).rand(max(2, h // n + 2), max(2, w // n + 2)); a = np.asarray(Image.fromarray((q * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255; return a
def cloud(h, w, n, seed=0): return .55 * soft(h, w, n, seed) + .3 * soft(h, w, max(2, n // 3), seed + 1) + .15 * soft(h, w, max(2, n // 9), seed + 2)
def brushed(w, h, seed, colour):
    """Metal brushed from side to side: long fine lines, scratches across them, a cloud of handling. -> colour, roughness, height"""
    q = np.random.RandomState(seed); L = q.rand(h, w // 60 + 2); L = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), np.float32) / 255; L = .6 * L + .4 * np.repeat(q.rand(h, 1), w, 1)
    k = cloud(h, w, 240, seed); s = Image.new("L", (w, h), 0); d = ImageDraw.Draw(s)
    for i in range(150):
        x, y, a, l = q.rand() * w, q.rand() * h, q.normal(0, .5) if q.rand() < .7 else q.rand() * 3, 20 + 260 * q.rand() ** 3; b = q.normal(0, .25); P = [(x + l * t * math.cos(a + b * t), y + l * t * math.sin(a + b * t)) for t in np.linspace(0, 1, 9)]; d.line(P, fill=int(60 + 150 * q.rand() ** 2), width=1)
    s = np.asarray(s.filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255
    lum = .90 + .20 * (L - .5) + .16 * (k - .5) + .32 * s; c = np.dstack([lum * v for v in colour]); r = .33 + .16 * (L - .5) + .22 * (k - .45) + .2 * s; ht = .5 + .32 * (L - .5) - .35 * s
    return c, r, ht
def ink(img, col, c, r, gone=None, ht=None):
    a = np.asarray(img, np.float32)[..., None] / 255
    if gone is not None: a = a * np.clip(gone, 0, 1)[..., None]
    c[:] = c * (1 - a) + np.array(col, np.float32) * a; r[:] = r * (1 - a[..., 0]) + .5 * a[..., 0]
def keep(name, c, r, ht):
    g = np.clip(c, 0, 1); g = np.where(g <= .0031308, g * 12.92, 1.055 * g ** (1 / 2.4) - .055); f = f"{K.OUT}/{name}"
    Image.fromarray((g * 255 + .5).astype(np.uint8)).save(f + "-c.png"); Image.fromarray((np.clip(np.dstack([r, ht, ht]), 0, 1) * 255 + .5).astype(np.uint8)).save(f + "-r.png"); return f
def text(d, x, y, s, size, bold=0, a="mm", f=235): d.text((x * MM, y * MM), s, font=F(size, bold), fill=f, anchor=a)
PW, PH_ = X1 - X0 - .016, Z1 - Z0 - .016; PLX, PLZ = X0 + .008, Z0 + .008 # (the plate and its back left corner)
SEL, PILOT = (X0 + .040, Z1 - .040), (X0 + .0885, Z1 - .0215); SIZER, START = (-2.9335, -8.690), (-2.9335, -8.752); CUE, SKATE = (-2.926, -8.822), (-2.9285, -8.868)
def deck_art():
    w, h = int(PW * 1000 * MM), int(PH_ * 1000 * MM); c, r, ht = brushed(w, h, 3, (.60, .588, .56)); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); at = lambda p: ((p[0] - PLX) * 1000, (p[1] - PLZ) * 1000)
    x, y = at(SEL)
    for k, s in enumerate(("OFF", "33", "45", "78")):
        a = math.radians(-150 + k * 40); text(d, x + 21.5 * math.cos(a), y + 21.5 * math.sin(a), s, 4.2 if k else 3.4, 1); d.line([((x + q * math.cos(a)) * MM, (y + q * math.sin(a)) * MM) for q in (15.2, 17.2)], fill=235, width=3)
    text(d, x, y + 21.5, "SPEED", 3.0)
    x, y = at(SIZER)
    for k, s in enumerate(("12", "10", "7")): text(d, x + 9.5, y - 8 + k * 8, s, 3.3, 1)
    x, y = at(START); text(d, x + 1, y - 14.5, "STOP", 2.9, 1); text(d, x + 1, y + 14.5, "START", 2.9, 1)
    x, y = at(CUE); text(d, x + 1.5, y + 15.5, "CUE", 2.9, 1)
    x, y = at(SKATE)
    for k in range(7): a = math.radians(-220 + k * 43); d.line([((x + q * math.cos(a)) * MM, (y + q * math.sin(a)) * MM) for q in (10.4, 12.0 if k % 2 else 12.8)], fill=235, width=3)
    # a hair of a line round the plate, and the arm's scale by its rest
    d.rounded_rectangle([5 * MM, 5 * MM, w - 5 * MM, h - 5 * MM], 5 * MM, outline=200, width=2)
    gone = .75 + 1.1 * cloud(h, w, 60, 9); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X /= MM; Y /= MM
    for p, q, k in ((START, 13, .75), (SEL, 24, .35), (CUE, 12, .6)): u = at(p); f = np.exp(-(((X - u[0]) ** 2 + (Y - u[1]) ** 2) / q ** 2)); gone -= k * f * cloud(h, w, 30, 11) * 1.6; r -= .07 * f; c *= (1 + .07 * f)[..., None] # (rubbed by fingers: the print thinner, the metal smoother)
    ink(im, (.035, .032, .03), c, r, gone)
    # what a wipe leaves: a dull film to the back and round the platter, a drip that ate the metal, pits
    b = at((SX, SZ)); q = np.hypot(X - b[0], Y - b[1]); film = np.clip(.75 - Y / 330, 0, 1) * cloud(h, w, 120, 21) + .8 * np.exp(-((q - 158) / 5) ** 2) * cloud(h, w, 50, 22); c *= (1 - .30 * film)[..., None]; c += np.array((.10, .08, .055)) * (film * .35)[..., None]; r += .3 * film
    for x, y, s in ((52, 268, 8), (57, 281, 3.4), (330, 300, 5), (180, 9, 4)): k = np.hypot(X - x, (Y - y) * 1.1) + 2.4 * (cloud(h, w, 30, int(x)) - .5); f = np.exp(-((k - s) / .8) ** 2) * .5 + (k < s) * .16; c *= (1 - f[..., None] * np.array((.4, .48, .6))); r += .25 * f
    p = (np.random.RandomState(8).rand(h // 4, w // 4) > .9994) * 255; p = np.asarray(Image.fromarray(p.astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255; p = np.clip(p * 2.4, 0, 1) * (cloud(h, w, 90, 31) > .5); c *= (1 - .6 * p)[..., None]; r += .3 * p; ht -= .8 * p
    return keep("deck", c, r, ht)
AX, AY, AZ, AW, AH, AD = -2.405, .4962, -8.702, .410, .138, .285 # (the amplifier: its middle, its foot, its face)
WIN = (56, 20, 222, 78); VU = ((97, 48.5), (181, 48.5)); KN = {"sel": (252, 40, 13), "vol": (344, 57, 22), "bass": (240, 104, 10), "treb": (272, 104, 10), "bal": (304, 104, 10)}; TOG = (72, 98, 124, 150, 176); PWR, JACK = (28, 38), (28, 100)
def amp_art():
    w, h = int(AW * 1000 * MM), int(AH * 1000 * MM); c, r, ht = brushed(w, h, 13, (.64, .60, .51)); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for (k, (x, y, q)), s in zip(KN.items(), ("INPUT", "VOLUME", "BASS", "TREBLE", "BALANCE")):
        text(d, x, y + q + (8 if q > 12 else 6.5), s, 3.2 if q > 12 else 2.8, 1); n = {"sel": 5, "vol": 21}.get(k, 11)
        for i in range(n): a = math.radians(-225 + 270 * i / (n - 1)); d.line([((x + v * math.cos(a)) * MM, (y + v * math.sin(a)) * MM) for v in (q + 1.8, q + (3.8 if i % 5 == 0 else 3.0))], fill=235, width=3)
    for i, s in enumerate(("PHONO", "TUNER", "AUX", "TAPE")): a = math.radians(-225 + 270 * i / 4); text(d, 252 + 22 * math.cos(a), 40 + 20 * math.sin(a), s, 2.2)
    for x, s in zip(TOG, ("LOUD", "MONO", "FILTER", "TAPE", "SPKRS")): text(d, x, 117, s, 2.6, 1)
    text(d, *(PWR[0], PWR[1] + 20), "POWER", 2.8, 1); text(d, JACK[0], JACK[1] + 13, "PHONES", 2.6, 1); text(d, VU[0][0], 84, "LEFT", 2.6, 1); text(d, VU[1][0], 84, "RIGHT", 2.6, 1); d.line([(228 * MM, 12 * MM), (228 * MM, 126 * MM)], fill=120, width=2)
    gone = .75 + 1.1 * cloud(h, w, 50, 41); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); X /= MM; Y /= MM; f = np.exp(-((np.hypot(X - 344, Y - 57) - 27) / 9) ** 2) * cloud(h, w, 40, 42); gone -= .9 * f; r -= .1 * f; ink(im, (.03, .027, .024), c, r, gone)
    film = np.clip(1.25 - np.minimum(np.minimum(X, 410 - X), np.minimum(Y, 138 - Y)) / 9, 0, 1) * cloud(h, w, 40, 43); c *= (1 - .45 * film)[..., None]; r += .25 * film; f = np.exp(-(np.hypot(X - 372, Y - 88) / 11) ** 2) * (cloud(h, w, 18, 44) > .5); c *= (1 - .22 * f)[..., None]
    # the meters' window: black, two lit faces in it
    m = Image.new("L", (w, h), 0); q = ImageDraw.Draw(m); q.rounded_rectangle([v * MM for v in WIN], 3 * MM, fill=255); ink(m, (.012, .011, .010), c, r); a = np.asarray(m, np.float32) / 255; r[:] = r * (1 - a) + .16 * a; ht[:] = ht * (1 - a) + .5 * a
    face = Image.new("L", (w, h), 0); q = ImageDraw.Draw(face); dark = Image.new("L", (w, h), 0); e = ImageDraw.Draw(dark); red = Image.new("L", (w, h), 0); g = ImageDraw.Draw(red)
    for x, y in VU:
        q.rounded_rectangle([(x - 36) * MM, (y - 23) * MM, (x + 36) * MM, (y + 23) * MM], 2 * MM, fill=255); cx, cy = x, y + 30
        for i, s in enumerate(("20", "10", "7", "5", "3", "1", "0", "1", "2", "3")):
            u = math.radians(-90 + (-46, -29, -20, -11, -1, 11, 18, 26, 35, 45)[i]); z = g if i > 6 else e; z.line([((cx + v * math.cos(u)) * MM, (cy + v * math.sin(u)) * MM) for v in (37, 41 if i % 2 else 42.5)], fill=255, width=4); text(z, cx + 45.6 * math.cos(u), cy + 45.6 * math.sin(u), s, 3.6, 1)
        for z, a0, a1 in ((e, -136, -72), (g, -72, -45)): z.arc([(cx - 37) * MM, (cy - 37) * MM, (cx + 37) * MM, (cy + 37) * MM], a0, a1, fill=255, width=3 if z is e else 9)
        text(e, x, y + 9, "VU", 6.5, 1)
    ink(face, (.62, .47, .24), c, r); a = np.asarray(face, np.float32) / 255
    for x, y in VU: f = a * np.exp(-(((X - x) / 34) ** 2 + ((Y - y - 16) / 26) ** 2)) * (np.abs(X - x) < 37); c += f[..., None] * np.array((.30, .22, .10)); f = a * (np.abs(X - x) < 37) * np.clip((np.maximum(np.abs(X - x) / 36, np.abs(Y - y) / 23) - .8) * 5, 0, 1); c *= (1 - .5 * f)[..., None]
    ink(dark, (.03, .022, .015), c, r); ink(red, (.42, .03, .015), c, r); r[:] = r * (1 - a) + .2 * a
    return keep("ampface", c, r, ht), a

# ---- what it is made of ----
def drawn(f, at, size, depth):
    """A drawn face laid on from above (deck) or from before (amplifier): replaces colour, roughness, adds its relief."""
    I = [D.images.load(f + t) for t in ("-c.png", "-r.png")]; I[1].colorspace_settings.name = "Non-Color"
    def hook(g, c, r, h):
        s = g.sep(g.pos); a = g.math("DIVIDE", g.math("SUBTRACT", s[0], at[0]), size[0]); b = g.math("ADD", 1.0, g.math("DIVIDE", g.math("ADD", s[1], at[1]), size[1])) if at[2] == "y" else g.math("DIVIDE", g.math("SUBTRACT", s[2], at[1]), size[1])
        v = g.n("CombineXYZ", {0: a, 1: b}); q = [g.n("TexImage", {"Vector": v}, extension="EXTEND") for _ in I]
        for t, i in zip(q, I): t.image = i
        z = g.sep(q[1].outputs[0]); return g.mix(1.0, q[0].outputs[0], g.grey(g.math("ADD", .85, g.math("MULTIPLY", g.mid, .28))), "MULTIPLY"), z[0], g.math("ADD", h, g.math("MULTIPLY", z[1], depth))
    return hook
def ribs(g, c, r, h):
    """The mat: rings of fine ribs with plain bands between, dust lying in them, a shine where records have turned."""
    p = g.sep(g.n("VectorMath", {0: g.pos, 1: (SX, -SZ, 0)}, operation="SUBTRACT").outputs[0]); d = g.math("POWER", g.math("ADD", g.math("POWER", p[0], 2), g.math("POWER", p[1], 2)), .5)
    band = g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("DIVIDE", g.math("SUBTRACT", d, .030), .0232)), .5)), .43, .41), g.ramp(d, .1425, .142)); band = g.math("MULTIPLY", band, g.ramp(d, .0305, .031))
    w = g.math("ADD", .5, g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", d, 2 * PI / .0024)), .5)); low = g.math("MULTIPLY", band, g.math("SUBTRACT", 1.0, w)); h = g.math("SUBTRACT", h, g.math("MULTIPLY", low, .0006))
    c = g.mix(g.math("MULTIPLY", low, g.math("MULTIPLY", g.ramp(g.mid, .3, .75), .75)), c, (.17, .145, .115, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(g.fine, .66, .72), .5), c, (.25, .22, .18, 1)); return c, g.math("ADD", r, g.math("MULTIPLY", low, .2)), h
def strobe(g, c, r, h):
    """The rim's dots, standing a hair proud: three rows, a little closer from row to row."""
    p = g.sep(g.n("VectorMath", {0: g.pos, 1: (SX, -SZ, .9845)}, operation="SUBTRACT").outputs[0]); a = g.math("ADD", g.math("DIVIDE", g.math("ARCTAN2", p[1], p[0]), 2 * PI), .5); f = 0.0
    side = g.ramp(g.math("POWER", g.math("ADD", g.math("POWER", p[0], 2), g.math("POWER", p[1], 2)), .5), .1500, .1508)
    for k, (n, y) in enumerate(((180, .0030), (188, .0068), (196, .0106))):
        u = g.math("SUBTRACT", g.math("FRACT", g.math("MULTIPLY", a, n)), .5); u = g.math("MULTIPLY", u, 2 * PI * .1525 / n); w = g.math("SUBTRACT", p[2], y); f = g.math("MAXIMUM", f, g.ramp(g.math("POWER", g.math("ADD", g.math("POWER", u, 2), g.math("POWER", w, 2)), .5), .00160, .00110))
    f = g.math("MULTIPLY", f, side); low = g.math("MULTIPLY", g.math("MULTIPLY", side, g.ramp(p[2], .0128, .0124)), g.math("SUBTRACT", 1.0, f)); c = g.mix(g.math("MULTIPLY", low, .82), c, (.035, .033, .031, 1)); return c, g.math("ADD", r, g.math("MULTIPLY", low, .2)), g.math("ADD", h, g.math("MULTIPLY", f, .0004))
def oiled(g, c, r, h):
    """Oil finish: thirsty and pale where a hand comes and along the front, rings, a dent or two, fine scratches."""
    s = g.noise(.010, 2, (.07, 1, 1), seed=5); f = g.math("MULTIPLY", g.ramp(s, .72, .75), g.ramp(g.big, .4, .6)); c = g.mix(g.math("MULTIPLY", f, .3), c, (.45, .28, .16, 1))
    dry = g.math("MULTIPLY", g.ramp(g.math("ADD", g.mid, g.math("MULTIPLY", g.big, .7)), .85, 1.15), .22); c = g.mix(dry, c, (.22, .145, .092, 1)); v = g.n("TexVoronoi", {"Vector": g.pos, "Scale": 21.0}).outputs[0]
    return c, g.math("ADD", r, g.math("MULTIPLY", dry, .4)), g.math("SUBTRACT", g.math("SUBTRACT", h, g.math("MULTIPLY", f, .0001)), g.math("MULTIPLY", g.ramp(v, .13, .02), .0007))
def tweed(g, c, r, h):
    """Speaker cloth: thick and thin yarn, brown with a pale fleck, gone paler where the sun came and dusty in its weave."""
    x, y, _ = g.sep(g.g); P = .0017; X, Y = (g.math("MULTIPLY", q, PI / P) for q in (x, y)); a, b = (g.math("ABSOLUTE", g.math("SINE", q)) for q in (X, Y)); ov = g.math("GREATER_THAN", g.math("MULTIPLY", g.math("SINE", X), g.math("SINE", Y)), 0.0); t = g.math("ADD", g.math("MULTIPLY", a, ov), g.math("MULTIPLY", b, g.math("SUBTRACT", 1.0, ov)))
    cell = lambda q: g.math("FLOOR", g.math("DIVIDE", q, P)); wn = lambda a, b, s: g.n("TexWhiteNoise", {"Vector": g.n("CombineXYZ", {0: a, 1: b, 2: s})}).outputs[0]; run = g.math("FLOOR", g.math("DIVIDE", y, .011)); warp, weft = wn(cell(x), run, 1.0), wn(g.math("FLOOR", g.math("DIVIDE", x, .013)), cell(y), 2.0)
    own = g.math("ADD", g.math("MULTIPLY", warp, ov), g.math("MULTIPLY", weft, g.math("SUBTRACT", 1.0, ov))); c = g.mix(g.math("MULTIPLY", ov, .72), c, (.066, .042, .024, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(own, .82, .88), .7), c, (.33, .25, .15, 1)); c = g.mix(g.math("MULTIPLY", g.ramp(own, .20, .12), .7), c, (.05, .032, .02, 1))
    return g.mix(1.0, c, g.grey(g.math("ADD", .38, g.math("MULTIPLY", t, .70))), "MULTIPLY"), r, g.math("ADD", h, g.math("MULTIPLY", t, .00045))
def smear(g, c, r, h): # (finger marks on what is smooth)
    f = g.math("MULTIPLY", g.ramp(g.noise(.016, 3, seed=9), .5, .66), .16); return c, g.math("ADD", r, f), h
art = deck_art(); aface, lit = amp_art()
wood_ = stuff("walnut", "black_walnut_veneer_01", .42, sat=.35, deep=2.7, rough=.40, wear=.6, bare=(.30, .185, .105), dirt=.7, edge=.0016, dust=.4, hook=oiled, relief=.0004)
deck_ = stuff("deck", None, rough=.35, wear=.6, bare=(.72, .71, .69), edge=.0012, dirt=.8, dust=.12, hook=drawn(art, (PLX, PLZ, "y"), (PW, PH_), .00010)); face_ = stuff("face", None, rough=.35, wear=.5, bare=(.74, .71, .64), edge=.0012, dirt=.6, hook=drawn(aface, (AX - AW / 2, AY, "z"), (AW, AH), .00008))
alu_ = stuff("alu", None, rough=.30, rvar=.2, wear=.5, bare=(.74, .73, .71), edge=.0008, dirt=.8, hook=smear); chrome_ = stuff("chrome", None, rough=.20, rvar=.25, wear=.3, bare=(.72, .66, .55), edge=.0008, dirt=.95, hook=smear); rim_ = stuff("rim", None, rough=.30, wear=.4, dirt=.6, bare=(.74, .73, .71), edge=.0008, hook=strobe)
mat_ = stuff("mat", None, rough=.72, wear=.25, dirt=.4, bare=(.09, .085, .08), edge=.001, dust=.25, hook=ribs); black_ = stuff("black", None, rough=.36, rvar=.2, wear=.45, bare=(.17, .16, .145), edge=.0008, dirt=.5, dust=.35, hook=smear); dark_ = stuff("dark", None, rough=.85, wear=0, dirt=.3, dust=.2); rubber_ = stuff("rubber", None, rough=.8, wear=.4, bare=(.07, .065, .06), dirt=.5, dust=.4)
cloth_ = stuff("cloth", None, rough=.95, wear=.35, bare=(.36, .30, .22), edge=.003, dirt=.5, dust=.2, hook=tweed); wire_ = stuff("wire", None, rough=.5, wear=.1, dirt=.4, dust=.5); plain_ = stuff("plain", None, rough=.3, wear=.1, dirt=.2)
metal_ = chrome_; pieces.metal_, pieces.dark_ = chrome_, dark_
WAL, ALU, CHR, BLK = (.088, .054, .034), (.60, .59, .565), (.60, .585, .555), (.024, .022, .021)
PART = {k: [] for k in range(9)} # 0 stands, 1 platter, 2 the arm's yoke, 3 the arm, 4 what steadies the waiting records, 5 the cue lever, 6 the arm's lift, 7 and 8 the meters' needles
def add(k, o, den=1.0, glow=0.0):
    for q in o if isinstance(o, list) else [o]:
        if q.data.materials[0].name in ("deck", "face", "alu", "rim"): a = np.zeros(len(q.data.polygons), np.int32); q.data.attributes["metal"].data.foreach_get("value", a); q.data.attributes["metal"].data.foreach_set("value", a * 2) # (brushed: half a metal, or the room is too dim to show it)
        q.data.attributes.new("den", "FLOAT", "FACE").data.foreach_set("value", [den] * len(q.data.polygons)); q.data.attributes.new("glow", "FLOAT", "FACE").data.foreach_set("value", [glow] * len(q.data.polygons)); PART[k].append(q)
def knob(k, at, r, h, axis, m, tint, turn=0, metal=0, n=44, cap=None, den=1.7, line=(.04, .035, .03)):
    """A turned knob: a skirt, a knurled side, a dished top with its mark."""
    M = T(at) @ {"y": Matrix(), "z": Matrix.Rotation(PI / 2, 4, "X")}[axis] @ Matrix.Rotation(turn, 4, "Y"); L = [(0, .0), (.98, 0), (1.0, .05), (1.0, .13), (.93, .17), (.93, .20), (.92, .86), (.885, .95), (.84, 1.0), (.76, 1.0), (.72, .965), (0, .945)]; V = []; q = len(L)
    for i in range(n):
        a = 2 * PI * i / n
        for j, (u, y) in enumerate(L): f = 1 - (.045 if i % 2 and 5 <= j <= 7 else 0); V.append((r * u * f * math.cos(a), h * y, r * u * f * math.sin(a)))
    o = K.mesh("k", V, [(i * q + j, i * q + j + 1, (i + 1) % n * q + j + 1, (i + 1) % n * q + j) for i in range(n) for j in range(q - 1)]); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); b.to_mesh(o.data); b.free(); K.fix(o); add(k, put(o, m, tint, 1, M, metal=metal), den)
    add(k, put(K.box("p", r * .25, r * .90, h * .93, h * 1.012, -r * .045, r * .045, None, r * .02, 1), plain_, line, M=M), den)

# ---- the plinth: four walnut boards mitred at the corners, a lip, a plate let in, feet ----
def plinth():
    t = .017; b = .0016; x, z = (X0 + X1) / 2, (Z0 + Z1) / 2
    for k, (L, W) in enumerate(((X1 - X0, Z1 - Z0), (Z1 - Z0, X1 - X0)) * 2): # (a board's outside is L long, its inside two thicknesses less)
        g = .00012; prof = [(0, Y0 + .004), (.0012, Y0), (t, Y0), (t, Y1 - .003), (.0095, Y1 - .003), (.0095, Y1), (.0022, Y1), (.0006, Y1 - .0008), (0, Y1 - .0024)]; n = len(prof); V = [(s * (L / 2 - d - g), y, W / 2 - d) for s in (-1, 1) for d, y in prof]
        o = K.mesh("side", V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]); K.fix(o); add(0, put(o, wood_, shade(WAL, .10), 0, T((x, 0, z)) @ Matrix.Rotation(k * PI / 2, 4, "Y")), 1.5 if k == 0 else .9 if k in (1, 3) else .4)
    add(0, bx((x, Y0 + .003, z), (X1 - X0 - .03, .004, Z1 - Z0 - .03), dark_, (.03, .022, .016), 0, .0005), .15)
    for a in (X0 + .045, X1 - .045):
        for c in (Z0 + .045, Z1 - .045): add(0, la([(0, 0), (.0165, 0), (.0185, .0015), (.0185, .0045), (.0165, .0062), (.0165, .0078), (.0150, .0095), (.0150, .0125), (0, .0125)], (a, TOP, c), rubber_, (.020, .019, .018), 28), .7)
    out = K.rounded([(PLX, PLZ), (PLX + PW, PLZ), (PLX + PW, PLZ + PH_), (PLX, PLZ + PH_)], .007, 5); P = K.plate("plate", [[(a, -b) for a, b in out]], .0021, 0, None, .0008, "z") # (lies in x, -z)
    add(0, put(P, deck_, (1, 1, 1), 0, T((0, DECK - .0021, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))), metal=1), 1.9)
    for a in (PLX + .013, PLX + PW - .013):
        for c in (PLZ + .013, PLZ + PH_ - .013): s = screw((a, DECK - .0001, c), .0034, "y", CHR); add(0, s, 1.6)
    # the platter's well: a dark ring under its rim; the shaft
    add(0, la([(.030, DECK + .0002), (.1540, DECK + .0002), (.1548, DECK + .0007), (.1560, DECK + .0007), (.1566, DECK)], (SX, 0, SZ), black_, (.03, .028, .026), 96), .8)
    # hinges for the cover: steel leaves on the back edge, a barrel, a spring tongue
    for a in (X0 + .070, X1 - .070):
        add(0, la([(0, -.017), (.0036, -.017), (.0040, -.0164), (.0040, .0164), (.0036, .017), (0, .017)], (a, .9850, HZ), chrome_, CHR, 14, axis="x", metal=1), .8); add(0, bx((a, .9803, HZ + .006), (.030, .0022, .014), chrome_, CHR, 0, .0007, metal=1), .8); add(0, bx((a, .985 + .010, HZ - .0052), (.028, .022, .0022), chrome_, CHR, 0, .0007, (.42, 0, 0), metal=1), .6)
        for s in (-1, 1): add(0, screw((a + s * .010, .9814, HZ + .008), .0022, "y", CHR, .0008), .8)
HZ = -8.978 # (the hinges' line)
def rail(k, P, r, m, tint, n=8, den=1, **q): add(k, tu(P, r, m, tint, n, **q), den)

# ---- the platter: cast and turned, its rim milled with dots, the rubber mat ----
def platter():
    add(1, la([(.02, .9835), (.1490, .9835), (.1512, .9842), (.1525, .9856), (.1525, .9968), (.1521, .9976), (.1512, .9982), (.1485, .9990), (.02, .9990)], (SX, 0, SZ), rim_, ALU, 128, metal=1), 1.5)
    add(1, la([(.0215, .9990), (.1455, .9990), (.1462, .9998), (.1462, 1.0058), (.1452, PLATE), (.1430, PLATE), (.0300, PLATE - .0002), (.0285, PLATE - .0012), (.0215, PLATE - .0012)], (SX, 0, SZ), mat_, (.030, .028, .027), 128), 1.1)
    add(1, la([(.0050, .999), (.0050, PLATE - .0008), (.0190, PLATE - .0006), (.0212, PLATE - .0010), (.0216, PLATE - .0018), (.0216, .999)], (SX, 0, SZ), alu_, ALU, 48, metal=1), 1.0)

# ---- the tall spindle with its three fingers; the arm over the waiting records ----
def spindle():
    add(0, la([(0, .990), (.0036, .990), (.0036, LEDGE - .0085), (.0040, LEDGE - .0075), (.0040, LEDGE - .0015), (.0034, LEDGE), (.0034, 1.1040), (.0030, 1.1075), (.0018, 1.1098), (0, 1.1105)], (SX, 0, SZ), chrome_, CHR, 18, metal=1), 1.4)
    for k in range(3): a = k * 2 * PI / 3 + .4; d = V3((math.cos(a), 0, math.sin(a))); add(0, bx(V3((SX, LEDGE - .0030, SZ)) + d * .0045, (.0032, .0052, .0014), alu_, ALU, 1, .0005, (0, -a, 0), metal=1), 1.2)
OX, OZ = SX - .125, SZ - .118
def over():
    add(0, la([(0, DECK), (.0150, DECK), (.0155, DECK + .001), (.0150, DECK + .0035), (.0105, DECK + .0055), (.0095, DECK + .009), (.0088, DECK + .040), (.0092, DECK + .042), (.0092, DECK + .046), (.0062, DECK + .047), (.0058, DECK + .040)], (OX, 0, OZ), alu_, ALU, 28, metal=1), 1.2)
    y = LEDGE + 4 * THICK; q = y + .0145 # (lies on four waiting records)
    add(4, la([(0, DECK + .012), (.0050, DECK + .012), (.0050, q + .008), (.0072, q + .009), (.0078, q + .012), (.0066, q + .0165), (.0030, q + .0185), (0, q + .0188)], (OX, 0, OZ), chrome_, CHR, 20, metal=1), 1.2)
    P = curve([(OX, q, OZ), (OX + .022, q + .001, OZ + .021), (OX + .070, q + .0035, OZ + .066), (SX - .024, q + .0015, SZ - .0225), (SX - .009, q - .0055, SZ - .0085)], 6); V = []; n = 10
    for i, p in enumerate(P): # (a flat pressed bar, thicker at its root)
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = (b - a).normalized(); s = d.cross(V3((0, 1, 0))).normalized(); u = s.cross(d); w = .0058 - .0014 * i / len(P); V += [p + s * (w * math.copysign(abs(math.cos(t)) ** .7, math.cos(t))) + u * (.0026 * math.copysign(abs(math.sin(t)) ** .7, math.sin(t))) for t in [2 * PI * j / n + .3 for j in range(n)]]
    m = len(P); o = K.mesh("bar", V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n)), tuple(range((m - 1) * n, m * n))[::-1]]); K.fix(o); add(4, put(o, black_, BLK, 0), 1.3)
    add(4, la([(.0048, y + .0001), (.0150, y + .0001), (.0172, y + .0009), (.0176, y + .0030), (.0160, y + .0062), (.0105, y + .0092), (.0062, y + .0102), (.0048, y + .0098), (.0048, y + .0001)], (SX, 0, SZ), black_, BLK, 36), 1.3)

# ---- the arm ----
def arm():
    A = ARM; h2 = REACH - .046 * math.cos(BETA), -.046 * math.sin(BETA); LEN = math.hypot(*h2); G = A @ Matrix.Rotation(-math.atan2(h2[1], h2[0]), 4, "Y") # (along the tube)
    # its base: a round foot with a knurled ring that sets its height; the yoke turns on it, two uprights with a pointed screw each
    add(0, la([(0, DECK), (.0285, DECK), (.0292, DECK + .0010), (.0288, DECK + .0032), (.0255, DECK + .0048), (.0245, DECK + .0052), (.0245, DECK + .0125), (.0238, DECK + .0132), (.0205, DECK + .0136), (.0200, DECK + .0190), (.0190, DECK + .0200), (0, DECK + .0200)], (PX, 0, PZ), alu_, ALU, 56, metal=1), 1.3)
    for i in range(48): a = 2 * PI * i / 48; add(0, bx((PX + .02455 * math.cos(a), DECK + .0089, PZ + .02455 * math.sin(a)), (.0010, .0062, .0014), black_, BLK, 1, .0003, (0, -a, 0), seg=1), .6)
    y = DECK + .0203; add(2, la([(0, y), (.0182, y), (.0188, y + .0008), (.0186, y + .0034), (.0170, y + .0044), (0, y + .0046)], (PX, 0, PZ), black_, BLK, 40), 1.2)
    for s in (-1, 1):
        up = K.plate("up", [K.rounded([(-.0085, y + .003 - PY), (.0085, y + .003 - PY), (.0062, .0058), (-.0062, .0058)], .003, 4)], .0016, 0, None, .0006, "z"); add(2, put(up, black_, BLK, 1, G @ T((0, 0, s * .0152))), 1.4)
        add(2, put(K.lathe("piv", [(0, 0), (.0036, 0), (.0038, .0006), (.0036, .0024), (.0026, .0030), (.0012, .0030), (.0012, .0022), (0, .0022)], None, 18, "z"), chrome_, CHR, 2, G @ T((0, 0, s * .0166)) @ Matrix.Diagonal((1, 1, s, 1)), metal=1), 1.4)
        add(3, put(K.lathe("pin", [(0, .0088), (.0016, .0088), (.0016, .0120), (.0003, .0139), (0, .0139)], None, 10, "z"), chrome_, CHR, 2, G @ Matrix.Diagonal((1, 1, s, 1)), metal=1), .8)
    # the body between the points, tube, collar
    b = K.box("hub", -.0125, .0125, -.0085, .0085, -.0092, .0092, None, .0030, 4); add(3, put(b, black_, BLK, 0, G), 1.5); H = lambda p, m, t, n=20, k=3, den=1.4, **q: add(k, put(K.lathe("a", p, None, n, "x"), m, t, 0, G, **q), den)
    H([(.0075, .0122), (.0075, .0150), (.0062, .0165), (.0052, .0175), (.0046, .0180), (.0046, LEN - .021), (.0046, LEN - .0205)], alu_, (.66, .65, .63), 22, metal=1); H([(.0046, LEN - .0208), (.0063, LEN - .0205), (.0067, LEN - .0195), (.0067, LEN - .0085), (.0063, LEN - .0075), (.0050, LEN - .0070), (.0048, LEN + .002), (0, LEN + .002)], black_, BLK, 24)
    for i in range(16): a = 2 * PI * i / 16; add(3, put(K.box("n", LEN - .0190, LEN - .0092, .0063, .0070, -.0005, .0005, None, .0002, 1), black_, BLK, 0, G @ Matrix.Rotation(a, 4, "X")), .7)
    # behind: a rubber sleeve, the threaded stub, the weight with its scale ring
    H([(0, -.0120), (.0056, -.0120), (.0056, -.0165), (.0036, -.0170)] + [(.0036 if i % 2 else .0032, -.0172 - i * .0011) for i in range(28)] + [(0, -.0482)], chrome_, CHR, 16, metal=1); H([(.0040, -.0222), (.0125, -.0222), (.0132, -.0228), (.0132, -.0272), (.0125, -.0276), (.0040, -.0276)], black_, BLK, 40); H([(.0040, -.0280), (.0146, -.0280), (.0153, -.0288), (.0153, -.0318), (.0149, -.0322), (.0149, -.0332), (.0153, -.0336), (.0153, -.0472), (.0144, -.0482), (.0110, -.0484), (.0104, -.0476), (.0040, -.0474)], alu_, (.42, .41, .39), 48, metal=1)
    for i in range(20): a = 2 * PI * i / 20; add(3, put(K.box("m", -.0238 if i % 5 else -.0252, -.0226, .01305, .01332, -.00025, .00025), plain_, (.62, .58, .48), 0, G @ Matrix.Rotation(a, 4, "X")), .8)
    # the head: a cast shell with slots, a cartridge with its pins and four wires, the needle on its thin rod
    Q = A @ T((REACH, -DROP, 0)) @ Matrix.Rotation(-BETA, 4, "Y"); hd = lambda o, m, t, a=0, den=2.2, **q: add(3, put(o, m, t, a, Q, **q), den); LIFT = DROP
    shell = K.plate("shell", [K.rounded([(-.0440, -.0045), (-.0375, -.0088), (.0050, -.0088), (.0085, -.0060), (.0085, .0060), (.0050, .0088), (-.0375, .0088), (-.0440, .0045)], .0025, 3)] + [K.rounded([(-.0150, s * .0045), (-.0150, s * .0067), (.0040, s * .0067), (.0040, s * .0045)], .001, 2) for s in (-1, 1)], .0011, 0, None, .0004, "z"); turn = Matrix.Rotation(PI / 2, 4, "X"); add(3, put(shell, black_, BLK, 0, Q @ T((0, LIFT - .0012, 0)) @ turn), 2.2)
    for s in (-1, 1): hd(K.box("wall", -.0372, .0050, LIFT - .0042, LIFT - .0002, s * .0088 - .0007, s * .0088 + .0007, None, .0005, 2), black_, BLK)
    add(3, put(K.lathe("neck", [(0, -.0500), (.0046, -.0500), (.0046, -.0425), (.0054, -.0415), (.0052, -.0385), (.0030, -.0350), (0, -.0350)], None, 20, "x"), black_, BLK, 0, Q @ T((0, LIFT, 0))), 1.6)
    hd(K.box("cart", -.0145, .0055, LIFT - .0140, LIFT - .0026, -.0072, .0072, None, .0009, 2), black_, (.055, .05, .046)); hd(K.box("front", .0052, .0060, LIFT - .0128, LIFT - .0050, -.0058, .0058, None, .0003, 1), plain_, (.52, .45, .30)); hd(K.box("holder", -.0085, .0045, LIFT - .0162, LIFT - .0138, -.0036, .0036, None, .0008, 2), plain_, (.42, .09, .035))
    for s in (-1, 1): hd(K.lathe("scr", [(0, LIFT + .0014), (.0017, LIFT + .0014), (.0019, LIFT + .0009), (.0019, LIFT - .0002), (0, LIFT - .0002)], None, 14, "y", (-.0055, 0, s * .0056)), chrome_, CHR, 1, metal=1)
    for (a, b), col in zip(((-.0045, .0030), (-.0015, .0062), (.0015, .0062), (.0045, .0030)), ((.45, .04, .025), (.05, .22, .07), (.05, .10, .35), (.55, .52, .46))): z = a; hd(K.tube("w", curve([(-.0146, LIFT - .0062 if abs(z) < .003 else LIFT - .0100, z), (-.0185, LIFT - .0066 if abs(z) < .003 else LIFT - .0104, z * 1.1), (-.0250, LIFT - .0078, z * 1.25), (-.0320, LIFT - .0045, z * .8), (-.0365, LIFT - .0030, z * .5)], 4), .00042, None, 6), wire_, col, 1, 1.0)
    hd(K.tube("rod", [(-.0075, .0040, 0), (-.0004, .0010, 0)], .00036, None, 8), alu_, (.75, .74, .72), 0, metal=1); hd(K.lathe("tip", [(0, 0), (.00012, .0002), (.00034, .0009), (.00034, .0014), (0, .0015)], None, 10), plain_, (.5, .5, .48), 1)
    hd(K.tube("finger", curve([(-.0060, LIFT - .0010, -.0086), (-.0060, LIFT + .0004, -.0120), (-.0050, LIFT + .0004, -.0165), (-.0030, LIFT + .0026, -.0215), (-.0022, LIFT + .0056, -.0236)], 4), .0010, None, 8), chrome_, CHR, 0, 1.6, metal=1)
    # its rest: a post with a fork and a latch; the lift under it, a curved rail
    R0 = G @ T((.110, 0, 0)); p = R0 @ V3((0, 0, 0)); up = .110 * math.sin(PITCH0); add(0, la([(0, DECK), (.0072, DECK), (.0076, DECK + .0010), (.0060, DECK + .0024), (.0036, DECK + .0036), (.0034, PY + up - .0130), (0, PY + up - .0130)], (p.x, 0, p.z), black_, BLK, 20), 1.2)
    fork = curve([(0, .0052, -.0068), (0, -.0010, -.0066), (0, -.0062, -.0046), (0, -.0078, 0), (0, -.0062, .0046), (0, -.0010, .0066), (0, .0040, .0070)], 4); V = []
    for i, q in enumerate(fork): a, b = fork[max(0, i - 1)], fork[min(len(fork) - 1, i + 1)]; d = (b - a).normalized(); nrm = V3((0, -d.z, d.y)); V += [q + V3((sx * .0036, 0, 0)) + nrm * (sn * .0011) for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    n = len(fork); o = K.mesh("fork", V, [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j) for i in range(n - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(range(4 * n - 4, 4 * n))[::-1]]); K.fix(o); K.mod(o, "BEVEL", width=.0005, segments=2, limit_method="ANGLE", angle_limit=.9); add(0, put(o, black_, BLK, 0, R0 @ T((0, up, 0))), 1.6); add(0, put(K.box("stem", -.0024, .0024, up - .0136, up - .0076, -.0024, .0024, None, .0006), black_, BLK, 1, R0), 1)
    # (the rail follows the tube on its way in: a piece of a circle round the pivot)
    a0 = math.atan2((G @ V3((1, 0, 0)) - V3((PX, PY, PZ))).z, (G @ V3((1, 0, 0)) - V3((PX, PY, PZ))).x); P = [(PX + .046 * math.cos(a0 - .12 + .085 * i), LIFTY, PZ + .046 * math.sin(a0 - .12 + .085 * i)) for i in range(11)]; add(6, tu(P, .0019, rubber_, (.03, .028, .027), 8), 1.2)
    p = V3(P[5]); add(6, la([(0, .985), (.0022, .985), (.0022, LIFTY - .001), (0, LIFTY - .001)], (p.x, 0, p.z), chrome_, CHR, 12, metal=1), 1); add(0, la([(0, DECK), (.0062, DECK), (.0064, DECK + .0008), (.0046, DECK + .003), (.0040, DECK + .013), (.0024, DECK + .0135)], (p.x, 0, p.z), black_, BLK, 18), 1)
PITCH0 = .0137; LIFTY = PY - .0046 - .0019 - .0008 # (deck.js: LIFT raises it to the tube)

# ---- on the deck: speed, size, start, cue, anti-skate, the little lamp ----
def controls():
    add(0, la([(0, DECK), (.0142, DECK), (.0146, DECK + .0006), (.0142, DECK + .0014), (0, DECK + .0014)], (SEL[0], 0, SEL[1]), black_, BLK, 40), 1); knob(0, (SEL[0], DECK + .0014, SEL[1]), .0130, .0125, "y", alu_, ALU, math.radians(110), 1)
    # two sliding levers in their slots
    for (x, z), s, half in ((SIZER, -.008, .011), (START, -.001, .010)):
        add(0, bx((x, DECK + .0001, z), (.0042, .0004, 2 * half + .004), dark_, (.008, .007, .006), 2, .0001, seg=1), 1.4)
        add(0, put(K.plate("lv", [K.rounded([(-.0036, -.0052), (.0036, -.0052), (.0030, .0052), (-.0030, .0052)], .0018, 3)], .0034, 0, None, .0011, "z"), black_ if s < -.005 else alu_, BLK if s < -.005 else ALU, 1, T((x, DECK + .0072, z + s)) @ Matrix.Rotation(PI / 2, 4, "X"), metal=0 if s < -.005 else 1), 1.7); add(0, bx((x, DECK + .002, z + s), (.0020, .0050, .0060), chrome_, CHR, 1, .0004, metal=1), 1)
    # the cue lever on its little block (part 5 tips about the block's pin)
    x, z = CUE
    for s in (-1, 1): add(0, bx((x + s * .0046, DECK + .0046, z), (.0024, .0092, .0110), black_, BLK, 1, .0010, seg=3), 1.4)
    add(0, la([(0, -.0066), (.0013, -.0066), (.0013, .0066), (0, .0066)], (x, DECK + .0062, z), chrome_, CHR, 10, axis="x", metal=1), 1); add(5, tu(curve([(x, DECK + .0062, z), (x, DECK + .0100, z + .010), (x, DECK + .0128, z + .022)], 4), .0014, chrome_, CHR, 10, metal=1), 1.4); add(5, la([(0, -.004), (.0026, -.004), (.0030, -.003), (.0030, .003), (.0026, .004), (0, .004)], (x, DECK + .0062, z), chrome_, CHR, 14, axis="x", metal=1), 1)
    add(5, put(K.lathe("grip", [(0, -.0015), (.0021, -.0012), (.0027, .001), (.0032, .007), (.0030, .0092), (.0018, .0102), (0, .0104)], None, 16, "z"), black_, BLK, 2, T((x, DECK + .0128, z + .022)) @ Matrix.Rotation(-.2, 4, "X")), 1.6)
    knob(0, (SKATE[0], DECK, SKATE[1]), .0082, .0080, "y", alu_, ALU, 2.3, 1, 32)
    x, z = PILOT; add(0, la([(.0034, DECK), (.0054, DECK), (.0056, DECK + .0005), (.0050, DECK + .0016), (.0036, DECK + .0019), (.0034, DECK + .001)], (x, 0, z), chrome_, CHR, 24, metal=1), 1.5); add(0, la([(.0036, DECK + .0008), (.0034, DECK + .0024), (.0022, DECK + .0038), (0, DECK + .0044)], (x, 0, z), plain_, (.85, .22, .016), 20), 1.5, 1.0)

# ---- the cover: smoked acrylic, open; not in the sheet ----
COVER = []
def cover():
    h, t, a = .080, .0030, math.radians(62); x0, x1, d = X0 + .001, X1 - .001, Z1 - Z0 - .010; b = bmesh.new(); r = .004
    # (closed it lies x0..x1, 0..h, 0 at the hinge .. d to the front)
    out = K.box("c", x0, x1, 0, h, 0, d, None, 0); m = bmesh.new(); m.from_mesh(out.data); bmesh.ops.delete(m, geom=[f for f in m.faces if all(abs(v.co.y) < 1e-6 for v in f.verts)], context="FACES"); m.to_mesh(out.data); m.free(); K.fix(out)
    K.mod(out, "BEVEL", width=r, segments=4, limit_method="ANGLE"); K.mod(out, "SOLIDIFY", thickness=t, offset=-1, use_even_offset=True); o = K.real(out); K.fix(o)
    uv = o.data.uv_layers.new(name="uv").data # (its own flat measures: what lies on it runs with them)
    for p in o.data.polygons:
        q = [abs(k) for k in p.normal]; i = q.index(max(q))
        for l in p.loop_indices: v = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = ((v.x - x0) / d, v.z / d) if i == 1 else ((v.x - x0) / d, v.y / d) if i == 2 else (v.z / d, v.y / d)
    o.data.transform(T((0, .985, HZ)) @ Matrix.Rotation(-a, 4, "X")); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35)); COVER.append(o)

# ---- the amplifier in the shelf's bay ----
def amp():
    x0, x1, y0, y1 = AX - AW / 2, AX + AW / 2, AY, AY + AH; zf, zb = AZ, AZ - AD; pt = lambda p: (x0 + p[0] / 1000, y1 - p[1] / 1000); t = .013
    for s in (-1, 1): add(0, bx((AX + s * (AW / 2 + t / 2 + .0008), (y0 + y1) / 2, (zf + zb) / 2 + .001), (t, AH + .004, AD + .002), wood_, shade(WAL, .1), 2, .0018, seg=3), .9)
    add(0, bx((AX, y1 + .0082, (zf + zb) / 2 + .001), (AW + 2 * t + .0016, .0120, AD + .002), wood_, shade(WAL, .1), 0, .0022, seg=3), .8); add(0, bx((AX, (y0 + y1) / 2, (zf + zb) / 2 - .006), (AW - .002, AH - .004, AD - .02), dark_, (.03, .027, .024), 0, .001), .12)
    for i in range(12): add(0, bx((AX - .09 + i * .0164, y1 + .01425, zb + .10), (.0050, .0004, .070), dark_, (.006, .005, .005), 2, .0001, seg=1), .5)
    f = K.plate("face", [K.rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .002, 3)], .0020, 0, None, .0007, "z"); add(0, put(f, face_, (1, 1, 1), 0, T((0, 0, zf - .0020)), metal=1), 1.9)
    # (the lit window is laid on it: paint, not metal)
    a, b = pt(WIN[:2]), pt(WIN[2:]); add(0, put(K.box("win", a[0], b[0], b[1], a[1], 0, .0005), face_, (1, 1, 1), 0, T((0, 0, zf - .0001))), 2.0)
    for x, y in VU: c, e = pt((x - 35.4, y - 22.4)), pt((x + 35.4, y + 22.4)); add(0, put(K.box("vu", c[0], e[0], e[1], c[1], 0, .0002), face_, (1, 1, 1), 0, T((0, 0, zf + .0005))), 2.2, .42)
    rim = [(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]), (a[0], a[1])]
    for p, q in zip(rim, rim[1:]): add(0, tu([(*p, zf + .0004), (*q, zf + .0004)], .0011, alu_, ALU, 8, metal=1), 1)
    for k, (x, y) in zip((7, 8), VU): c = pt((x, y + 21)); add(k, put(K.box("n", -.00030, .00030, .0004, .0345, 0, .0003), plain_, (.02, .015, .012), 1, T((c[0], c[1], zf + .0010))), 1.5)
    for (k, (x, y, r)), turn in zip(KN.items(), (2.6, .55, 1.2, 1.9, 1.62)): c = pt((x, y)); knob(0, (*c, zf), r / 1000, .017 if k != "vol" else .021, "z", alu_, (.62, .59, .52), -turn, 1, 56 if k == "vol" else 40)
    for i, x in enumerate(TOG):
        c = pt((x, 104)); add(0, put(K.lathe("nut", [(0, 0), (.0046, 0), (.0046, .0016), (.0034, .0026), (0, .0026)], None, 6, "z"), chrome_, CHR, 2, T((*c, zf)), metal=1), 1); s = -1 if i in (0, 4) else 1; add(0, tu([(c[0], c[1], zf + .002), (c[0], c[1] + s * .0052, zf + .0135)], .0015, chrome_, CHR, 10, metal=1), 1); add(0, put(K.lathe("ball", [(0, -.0023), (.0016, -.0016), (.0023, 0), (.0016, .0016), (0, .0023)], None, 12, "z"), chrome_, CHR, 2, T((c[0], c[1] + s * .0053, zf + .0140)), metal=1), 1)
    c = pt(PWR); add(0, put(K.lathe("nut", [(0, 0), (.0085, 0), (.0085, .0018), (.0062, .0034), (0, .0034)], None, 28, "z"), chrome_, CHR, 2, T((*c, zf)), metal=1), 1.2); add(0, put(K.lathe("bat", [(0, 0), (.0024, 0), (.0022, .006), (.0036, .017), (.0032, .0198), (0, .0205)], None, 16, "z"), chrome_, CHR, 2, T((c[0], c[1], zf + .002)) @ Matrix.Rotation(.42, 4, "X"), metal=1), 1.4)
    c = pt(JACK); add(0, put(K.lathe("jk", [(.0034, .0006), (.0034, .0030), (.0060, .0030), (.0066, .0024), (.0066, 0)], None, 28, "z"), chrome_, CHR, 2, T((*c, zf)), metal=1), 1.3); add(0, put(K.lathe("hole", [(0, .0004), (.0036, .0004)], None, 16, "z"), dark_, (.004, .004, .004), 2, T((*c, zf))), 1)
    for a in (x0 + .03, x1 - .03):
        for b in (zf - .035, zb + .03): add(0, la([(0, 0), (.0110, 0), (.0125, .0012), (.0115, .0098), (0, .0098)], (a, AY - .0090, b), rubber_, (.02, .019, .018), 20), .5)

# ---- the loudspeakers: veneered boxes, cloth stretched over a frame ----
def speaker(x, z, ry, sag):
    w, h, d = .176, .322, .205; M = T((x, TOP + .0040, z)) @ Matrix.Rotation(ry, 4, "Y"); t = .013; tint = shade(WAL, .12); B = lambda c, s, m, tn, a=0, b=.0016, den=1, **k: add(0, put(K.box("b", c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2, None, b, 3), m, tn, a, M, **k), den)
    for s in (-1, 1): B((s * (w - t) / 2, h / 2, 0), (t, h, d), wood_, shade(tint, .05), 1, .0020, .8); B((0, h / 2 + s * (h - t) / 2, 0), (w - 2 * t - .0003, t, d - .0006), wood_, shade(tint, .06), 0, .0014, .8 if s > 0 else .3)
    B((0, h / 2, -d / 2 + .009), (w - 2 * t, h - 2 * t, .008), dark_, (.05, .03, .018), 1, .0005, .2); W, H = w / 2 - t - .0022, h / 2 - t - .0022; f = d / 2 - .0085
    b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=18, y_segments=30, size=1) # (the cloth: turned over its frame's edge, hollow between, slacker in one corner)
    for v in b.verts:
        a, c = v.co.x, v.co.y; e = max(abs(a), abs(c)); e2 = 1 - (1 - min(1, (1 - abs(a)) * 9)) ** 2 if abs(a) > abs(c) * .5 else 1; roll = min(1, (1 - abs(a)) * W / .005, (1 - abs(c)) * H / .005); roll = 1 - (1 - max(0, roll)) ** 2
        v.co = (a * W, h / 2 + c * H, f + .0052 * roll - .0030 * (1 - a ** 4) * (1 - c ** 6) - sag * math.exp(-((a - .5) ** 2 + (c + .6) ** 2) * 5) * roll)
    m = D.meshes.new("cl"); b.to_mesh(m); b.free(); o = D.objects.new("cl", m); C.scene.collection.objects.link(o); add(0, put(o, cloth_, (.150, .098, .052), 1, M), 1.15); B((0, h / 2, f - .006), (w - 2 * t - .0008, h - 2 * t - .0008, .008), dark_, (.012, .011, .010), 1, .0003, .3)
    for sx in (-1, 1):
        for sz in (-1, 1): add(0, put(K.lathe("ft", [(0, 0), (.0075, 0), (.0080, .001), (.0075, .0042), (0, .0042)], None, 14, "y", (sx * (w / 2 - .02), -.0040, sz * (d / 2 - .02))), rubber_, (.02, .019, .018), 1, M), .4)
    return M
def speakers(): speaker(-3.452, -8.800, .10, .0012); speaker(-2.790, -8.800, -.08, .0030)

# ---- cords: the player's two screened leads and its earth, twisted off to the amplifier; the loudspeakers' flex; all down through a ring in the shelf ----
HOLE = (-2.618, -8.995)
def cords():
    hx, hz = HOLE; y = TOP; add(0, la([(.0105, y - .030), (.0105, y + .0012), (.0118, y + .0022), (.0150, y + .0020), (.0160, y + .0004)], (hx, 0, hz), chrome_, (.50, .37, .18), 30, metal=1), 1); add(0, la([(0, y + .0005), (.0106, y + .0005)], (hx, 0, hz), dark_, (.006, .005, .005), 16), .3)
    for k, (dz, col, r) in enumerate(((0, (.030, .028, .027), .0021), (.0045, (.045, .042, .040), .0021), (.0100, (.055, .13, .05), .0012))):
        wob = lambda t: .0028 * math.sin(t * 9 + k * 2.1); P = [(-2.946 + k * .004, .915, Z0 + .002), (-2.938 + k * .003, .905, Z0 - .016), (-2.922, y + .006 + (k == 2) * .002, -9.018 + dz), (-2.893, y + r, -8.992 + dz + wob(0)), (-2.84, y + r, -8.968 + dz * 1.3 + wob(1)), (-2.76, y + r, -8.966 + dz + wob(2)), (-2.69, y + r, -8.978 + dz + wob(3)), (hx - .020, y + r + .0024, hz + .003 + dz * .4), (hx - .003, y + .0035, hz + dz * .3), (hx + .001, y - .012, hz), (hx + .002, y - .05, hz + .004)]
        rail(0, curve(P, 6), r, wire_, col, 8, .9)
        rail(0, curve([(hx + .002, y - .045, hz), (hx + .010 + k * .006, .78, -8.99), (hx + .02 + k * .012, .70, -8.997), (AX - .15 + k * .02, .63, -9.004), (AX - .14 + k * .02, .585, AZ - AD - .004)], 6), r, wire_, col, 8, .4)
    for side, P in ((0, [(-3.452, .93, -8.915), (-3.448, .90, -8.945), (-3.43, y + .003, -8.985), (-3.36, y + .0016, -9.006), (-3.2, y + .0016, -9.012), (-3.05, y + .0016, -9.004), (-2.93, y + .0016, -9.024), (-2.85, y + .0016, -9.006), (-2.70, y + .0016, -9.000), (hx - .017, y + .0040, hz - .003), (hx - .004, y - .004, hz - .003), (hx - .003, y - .04, hz - .003)]), (1, [(-2.790, .93, -8.912), (-2.782, .905, -8.935), (-2.75, y + .002, -8.950), (-2.70, y + .0016, -8.958), (-2.655, y + .0016, -8.972), (hx - .012, y + .0042, hz + .012), (hx + .002, y - .006, hz + .005), (hx + .003, y - .04, hz + .004)])):
        for q in (-1, 1): rail(0, [p + V3((0, .0001 * q, .0011 * q)) for p in curve(P, 6)], .0012, wire_, (.30, .24, .15) if q > 0 else (.24, .10, .05), 6, .7) # (two cores side by side)
    # the mains lead: out at the back, over the shelf's left end and down
    rail(0, curve([(-3.24, .905, Z0 + .002), (-3.246, .895, Z0 - .014), (-3.29, y + .003, -9.022), (-3.38, y + .003, -9.030), (-3.50, y + .003, -9.038), (-3.585, y + .0035, -9.040), (-3.602, .84, -9.044), (-3.612, .55, -9.046), (-3.64, .25, -9.044), (-3.66, .075, -9.030)], 6), .0030, wire_, (.032, .024, .019), 8, .5)

plinth(); platter(); spindle(); over(); arm(); controls(); cover(); amp(); speakers(); cords()
objs = []
for k, L in PART.items():
    o = K.join(f"part{k}", L, 38); o.data.name = o.name; o.data.attributes.new("part", "INT", "FACE").data.foreach_set("value", [k] * len(o.data.polygons)); o.data.transform(TURNED); print(o.name, K.tris(o), flush=True); objs.append(o)
cv = COVER[0]; cv.data.transform(TURNED); cv.name = cv.data.name = "cover"; cm = D.materials.new("cover"); cv.data.materials.clear(); cv.data.materials.append(cm); print("cover", K.tris(cv))
if SIZE == 0:
    # (five records and the cover as they will stand, only to look at)
    disc = K.G("vinyl"); q = disc.n("BsdfPrincipled", {"Base Color": (.012, .012, .012, 1), "Roughness": .25}); disc.n("OutputMaterial", {"Surface": q.outputs[0]})
    for k in range(5 if os.environ.get("DISCS", "1") == "1" else 1): z = PLATE + (k + .5) * THICK if k < 1 else LEDGE + (k - .5) * THICK; r = K.lathe("d", [(0, -.0016), (.1505, -.0014), (.1508, 0), (.1505, .0014), (0, .0016)], disc.m, 96, "z", (SX, -SZ, z))
    gl = K.G("smoke"); mix = gl.n("MixShader", {0: .3}); gl.t.links.new(gl.n("BsdfTransparent", {"Color": (.45, .42, .4, 1)}).outputs[0], mix.inputs[1]); gl.t.links.new(gl.n("BsdfGlossy", {"Roughness": .08}).outputs[0], mix.inputs[2]); gl.n("OutputMaterial", {"Surface": mix.outputs[0]}); cv.data.materials.clear(); cv.data.materials.append(gl.m)
    V = [((-2.5, 7.75, 1.5), (-3.08, 8.86, 1.0), 45), ((-2.75, 8.35, 1.25), (-3.03, 8.82, 1.0), 45), ((-3.02, 8.52, 1.075), (-3.01, 8.70, 1.015), 40), ((-3.12, 8.80, 1.17), (-2.955, 8.90, 1.02), 45), ((-2.40, 8.0, .75), (-2.405, 8.8, .57), 50), ((-3.20, 8.45, 1.18), (-3.20, 8.70, .98), 45)]; I = []
    pick = [int(k) for k in os.environ.get("V", "012345")]
    for i in pick: e, a, l = V[i]; f = f"{K.OUT}/pl{i}.png"; K.look(f, e, a, l, (800, 560), sun=(.5, -.45, .75), samples=8); I.append(Image.open(f).convert("RGB"))
    n = min(3, len(I)); w = Image.new("RGB", (800 * n, 560 * -(-len(I) // n))); [w.paste(q, (i % n * 800, i // n * 560)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/player-look.jpg", quality=88); sys.exit()
o = K.join("player", objs, 38); me = o.data; n = len(me.polygons)
get = lambda k, t=np.float32: (lambda a: (me.attributes[k].data.foreach_get("value", a), a)[1])(np.empty(n, t)); den, glow, metal, part = get("den"), get("glow"), get("metal", np.int32), get("part", np.int32)
# laid out: each piece as large as it is looked at
bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name="uv"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=.6, correct_aspect=True); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); per = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", per); uv *= np.repeat(den, per)[:, None]; me.uv_layers[0].data.foreach_set("uv", uv.ravel()) # (pieces are apart, so each scales as a whole)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=.0007); bpy.ops.object.mode_set(mode="OBJECT")
me.uv_layers[0].data.foreach_get("uv", uv2 := np.empty(len(me.loops) * 2, np.float32)); uv = uv2.reshape(-1, 2); area = np.empty(n, np.float32); me.polygons.foreach_get("area", area); st = np.cumsum(per) - per; ua = np.array([abs(sum(uv[s + i][0] * uv[s + (i + 1) % c][1] - uv[s + (i + 1) % c][0] * uv[s + i][1] for i in range(c))) / 2 for s, c in zip(st, per)]); d = np.sqrt(ua / np.maximum(area, 1e-12)) * 2048
print("texels per metre at 2048, plate-like pieces (den > 1.8):", int(np.median(d[den > 1.8])), "all by area:", int(np.average(d, weights=area)), "filled", round(float(ua.sum()), 2), flush=True)
K.sheet(o, "player", SIZE)
col = me.color_attributes.new("tone", "BYTE_COLOR", "CORNER"); a = np.zeros((len(me.loops), 4), np.float32); a[:, 0] = np.repeat(glow, per); a[:, 3] = np.repeat(np.array((0, .9, .5))[metal], per); a[:, 1] = 1; col.data.foreach_set("color", a.ravel()); me.color_attributes.active_color = col
out = []
for k in PART:
    q = o.copy(); q.data = me.copy(); C.scene.collection.objects.link(q); q.name = q.data.name = f"part{k}"; b = bmesh.new(); b.from_mesh(q.data); L = b.faces.layers.int["part"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[L] != k], context="FACES"); b.to_mesh(q.data); b.free(); out.append(q)
D.objects.remove(o); m = out[0].data.materials[0]; m.use_nodes = True; cm.use_nodes = True
for q, c in ((m, .2), (cm, .8)):
    k = next((x for x in q.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if not k: k = q.node_tree.nodes.new("ShaderNodeBsdfPrincipled"); e = q.node_tree.nodes.new("ShaderNodeOutputMaterial"); q.node_tree.links.new(k.outputs[0], e.inputs[0])
    k.inputs["Base Color"].default_value = (c, .5, .5, 1)
for q in out:
    for a in ("g", "st", "t", "metal", "den", "glow", "part"): q.data.attributes.remove(q.data.attributes[a])
K.savetoned("player", out + [cv], "pack.mjs", PHONE, os.environ.get("SLIP", ".0006"))
K.packs({"player": (min(SIZE, 4096), min(SIZE, 2048), 1024)}, big=(200, 200), small=(135, 110))
