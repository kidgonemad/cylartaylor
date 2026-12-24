# Cylar Taylor's cabin (kidgonemad/cylartaylor): the silver laptop on the desk
# under the left window, a file of its own (its lit screen is house.js's).
#   BLEND_OUT=... BLEND_DL=... python laptop.py [sheet size, 0: only look] [samples]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, math, bpy, bmesh, random
import numpy as np
from kit import D, C, Vector, Matrix
from pieces import *
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 0; K.start(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
def letters(g, c, r, h):
    x, y, seed = g.sep(g.st); q = lambda v, o: g.math("FLOOR", g.math("MULTIPLY", v, 900)); wn = g.n("TexWhiteNoise", {"Vector": g.n("CombineXYZ", {0: q(x, 0), 1: q(y, 0), 2: seed})}).outputs[0]
    f = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(g.math("ABSOLUTE", g.math("ADD", x, .0022)), .0022, .0019), g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", y, .0025)), .0019, .0016)), g.ramp(wn, .42, .46)); return g.mix(g.math("MULTIPLY", f, .75), c, (.45, .45, .43, 1)), r, h
plastic_ = stuff("plastic", None, rough=.42, wear=.35, bare=(.2, .19, .17), edge=.0012, dirt=.5, dust=.35); key_ = stuff("key", None, rough=.5, wear=.3, bare=(.1, .1, .1), edge=.001, dirt=.6, hook=letters); dark_ = stuff("dark", None, rough=.85, wear=0, dirt=.3, dust=.2); alu_ = stuff("alu", None, rough=.36, rvar=.1, wear=.5, bare=(.6, .6, .6), edge=.001, dirt=.4)
metal_ = stuff("metal", None, rough=.32, rvar=.3, wear=.7, bare=(.85, .74, .55), edge=.0015, dirt=.9, dust=.12)
import pieces; pieces.metal_, pieces.dark_ = metal_, dark_
STEEL = (.52, .50, .46); things = []
def laptop():
    global things
    AL, y0, cz = (.40, .40, .405), .7868, -4.35; x0, x1 = -3.742, -3.500; mx = (x0 + x1) / 2; top = .8030
    # the lower half: a tray, the keys' well let into its top
    out = K.rounded([(x0, -.170), (x1, -.170), (x1, .170), (x0, .170)], .011, 4); well = K.rounded([(-3.7335, -.146), (-3.6245, -.146), (-3.6245, .146), (-3.7335, .146)], .003, 2)
    F = lambda o, y: T((0, y, cz)) @ Matrix.Rotation(PI / 2, 4, "X") # (plate(axis z) lies in x, -z)
    things.append(put(K.plate("base", [out], .0066, 0, None, .0022, "z"), alu_, AL, 0, F(0, y0 + .0068 + .0006))); things.append(put(K.plate("deck", [out, well], .0012, 0, None, .0005, "z"), alu_, AL, 0, F(0, top - .0012)))
    pad = K.rounded([(-3.604, -.052), (-3.521, -.052), (-3.521, .052), (-3.604, .052)], .003, 3); things.append(put(K.plate("pad", [pad], .0004, 0, None, .0002, "z"), alu_, (.33, .33, .335), 0, F(0, top + .0001))); things.append(put(K.plate("line", [K.inset(pad, -.0006)], .0002, 0, None, 0, "z"), dark_, (.03, .03, .03), 0, F(0, top - .0001)))
    things.append(bx((-3.679, .8008, cz), (.110, .0006, .294), plastic_, (.02, .02, .021), 0, .0001, seg=1))
    def key(x, z, w, d, k):
        o = K.box("k", -d / 2, d / 2, 0, .0024, -w / 2, w / 2, None, .0009, 2); m = o.data
        things.append(put(o, key_, shade((.021, .021, .023), .1), 0, T((x, .8012, z)), st=lambda v, n: (v.x, v.z, k) if n.y > .7 else (9, 9, 0)))
    rows = [(-3.7265, .0085, [1] * 14), (-3.7105, .0158, [1] * 13 + [1.6]), (-3.6918, .0158, [1.5] + [1] * 12 + [1.1]), (-3.6731, .0158, [1.8] + [1] * 11 + [1.8]), (-3.6544, .0158, [2.3] + [1] * 10 + [2.3]), (-3.6357, .0158, [1, 1, 1, 1.3, 5.4, 1.3, 1, 1, 1, 1])]
    for i, (x, d, W) in enumerate(rows): # (he sits at +x: the left end of a row is at +z)
        u = .2876 / sum(W); z = cz + .1438
        for j, w in enumerate(W): key(x, z - w * u / 2, w * u - .0028, d, i * 20 + j + 1 if w < 3 else 0); z -= w * u
    for z in (cz - .157, cz + .157): # the grilles beside the keys
        for i in range(9): things.append(la([(0, 0), (.0011, 0), (0, .0001)], (-3.725 + i * .012, top + .00005, z), dark_, (.03, .03, .03), 6))
    for s, L in ((1, ((-3.722, .0095, .0035), (-3.704, .009, .0028), (-3.688, .009, .0028), (-3.664, .0036, .0036))), (-1, ((-3.722, .013, .0052), (-3.698, .009, .0028), (-3.676, .0036, .0036)))):
        for x, w, h in L:
            zz = cz + s * .1700; things.append(bx((x, .7945, zz), (w + .0011, h + .0011, .0006), metal_, STEEL, 0, .0002, metal=1, seg=1)); things.append(bx((x, .7945, zz + s * .0002), (w, h, .0006), dark_, (.012, .012, .013), 0, .0002, seg=1))
    for a in (x0 + .018, x1 - .018):
        for b in (-.15, .15): things.append(la([(0, 0), (.0065, 0), (.007, .0008), (.007, .0024), (0, .0024)], (a, .7852, cz + b), dark_, (.018, .018, .018), 16))
    things.append(bx((x1 - .0006, top - .0006, cz), (.004, .0022, .040), dark_, (.10, .10, .10), 2, .0008)) # the thumb's notch
    # the lid: about the screen's own middle (house.js: turned a quarter, leaned back .25)
    M = T((-3.768, .902, cz)) @ Matrix.Rotation(.25, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "Y") # (x to the reader's right, y up it, z out of it)
    rr = lambda w, a, b, r: K.rounded([(-w, a), (w, a), (w, b), (-w, b)], r, 4); L = lambda n, loops, half, z, b: put(K.plate(n, loops, half, 0, None, b, "z"), {"lid": alu_, "gum": dark_}.get(n, plastic_), {"lid": AL, "gum": (.016, .016, .016)}.get(n, (.014, .014, .015)), 0, M @ T((0, 0, z)))
    things.append(L("lid", [rr(.170, -.1105, .1145, .010)], .0029, -.0043, .0014)); things.append(L("bezel", [rr(.1675, -.108, .112, .008), rr(.1535, -.0985, .0985, .002)], .0011, -.0004, .0003)); things.append(L("gum", [rr(.1688, -.1092, .1133, .009), rr(.1672, -.1077, .1117, .008)], .0012, .0001, .0005))
    things.append(put(K.lathe("eye", [(0, 0), (.0016, 0), (0, .0002)], None, 10, "z"), dark_, (.05, .05, .07), 0, M @ T((0, .1055, .0008))))
    q = M @ Vector((0, -.1105, -.0042))
    for z in (-.105, .105): things.append(put(K.lathe("hinge", [(0, -.034), (.0040, -.034), (.0046, -.033), (.0046, .033), (.0040, .034), (0, .034)], None, 16, "z"), alu_, (.12, .12, .125), 2, T((q.x + .0012, q.y - .0002, cz + z))))

# ---- the notebook's covers and leaves, the pencil (the two written pages are house.js's) ----
laptop(); o = K.join("laptop", things, 40); o.data.transform(TURNED); o.name = o.data.name = "laptop"; print("laptop", K.tris(o), "triangles", flush=True)
if SIZE == 0:
    from PIL import Image
    I = []
    for i, (e, a, l) in enumerate((((-2.9, 4.05, 1.25), (-3.68, 4.35, .84), 50), ((-3.2, 4.7, 1.15), (-3.65, 4.35, .82), 45))): f = f"{K.OUT}/lap{i}.png"; K.look(f, e, a, l, (760, 560), sun=(.6, -.35, .75), samples=6); I.append(Image.open(f).convert("RGB"))
    w = Image.new("RGB", (1520, 560)); [w.paste(q, (i * 760, 0)) for i, q in enumerate(I)]; w.save(f"{K.OUT}/lap-look.jpg", quality=86); sys.exit()
K.layout(o, lambda p, n: .3 if n[2] < -.7 else 1.0); K.sheet(o, "laptop", SIZE)
for a in ("g", "st", "t", "metal"): o.data.attributes.remove(o.data.attributes[a])
K.save("laptop", [o], float(os.environ.get("PHONE", "1"))); K.pack("laptop", (SIZE, SIZE // 2))
