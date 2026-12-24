# What every Blender script here starts from: an empty scene in metres, scanned
# surfaces (Poly Haven, CC0) laid on from three sides and worn by one rule
# (bare at the edges, dirt in the corners, runs down from the top), a bake of
# all of it into one sheet per object, and the file the page reads (built.js).
#   pip install bpy==5.3.1 numpy pillow (Python 3.13); npm i --prefix /tmp/blend-node @gltf-transform/core
#   @gltf-transform/extensions @gltf-transform/functions meshoptimizer basisu@1.16.3
#   K.start(); o = K.box(...); K.sheet(o, "car", 4096); K.pack("car"); K.save("car", [o])
# Blender: x along, y back, z up. The page: x along, y up, z = -y (glTF turns it).
import sys; sys.dont_write_bytecode = True
import bpy, bmesh, os, json, math, subprocess, urllib.request
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); WORLD = os.path.join(HERE, "../..")
DL = os.environ.get("BLEND_DL", "/tmp/blend-dl"); os.makedirs(DL, exist_ok=True)
OUT = os.environ.get("BLEND_OUT", "/tmp/blend-out"); os.makedirs(OUT, exist_ok=True)
C = bpy.context; D = bpy.data

def start(samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = C.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = samples; s.cycles.use_denoising = False
    s.view_settings.view_transform = "Standard"; s.render.bake.margin = 12; s.render.bake.use_clear = True
    s.world = D.worlds.new("w"); return s

# ---- shapes ---------------------------------------------------------------
def mesh(name, verts, faces, mat=None):
    m = D.meshes.new(name); m.from_pydata([tuple(v) for v in verts], [], faces); m.update()
    o = D.objects.new(name, m); C.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
def box(name, x0, x1, y0, y1, z0, z1, mat=None, bevel=0.0, seg=2):
    o = mesh(name, [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)
    if bevel: mod(o, "BEVEL", width=bevel, segments=seg, limit_method="ANGLE")
    return o
def sweep(name, outline, a, b, mat=None, up=(0, 0, 1), caps=True):
    """A rolled section (outline: [(u, v)] in metres, anticlockwise) from a to b."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); up = Vector(up); u = d.cross(up).normalized() if abs(d.dot(up)) < .99 else Vector((1, 0, 0)); v = u.cross(d); n = len(outline)
    V = [p + u * q[0] + v * q[1] for p in (a, b) for q in outline]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + ([tuple(range(n))[::-1], tuple(range(n, 2 * n))] if caps else [])
    o = mesh(name, V, F, mat); fix(o); return o
def tube(name, pts, r, mat=None, sides=10, smooth=True):
    """A rod or pipe through points (bends rounded by giving more points)."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "3D"; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.bevel_depth = r; c.bevel_resolution = max(0, sides // 4 - 1); c.use_fill_caps = True
    o = D.objects.new(name, c); C.scene.collection.objects.link(o); o = real(o)
    if mat: o.data.materials.clear(); o.data.materials.append(mat)
    if smooth: o.data.shade_smooth()
    return o
def lathe(name, prof, mat=None, sides=48, axis="y", at=(0, 0, 0)):
    """Turned: prof = [(radius, along)] from one end to the other."""
    V, F = [], []; n = len(prof)
    for k in range(sides):
        a = 2 * math.pi * k / sides
        for r, h in prof:
            p = (r * math.cos(a), h, r * math.sin(a)); p = p if axis == "y" else (h, p[0], p[2]) if axis == "x" else (p[0], p[2], h)
            V.append(tuple(p[i] + at[i] for i in range(3)))
    for k in range(sides):
        for i in range(n - 1): F.append((k * n + i, k * n + i + 1, (k + 1) % sides * n + i + 1, (k + 1) % sides * n + i))
    o = mesh(name, V, F, mat); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.holes_fill(b, edges=b.edges); b.to_mesh(o.data); fix(o); return o
def fix(o):
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
def mod(o, kind, **k):
    m = o.modifiers.new(kind, kind)
    for a, v in k.items(): setattr(m, a, v)
    return m
def real(o):
    """Modifiers and curves made into plain mesh."""
    g = C.evaluated_depsgraph_get(); m = D.meshes.new_from_object(o.evaluated_get(g)); n = D.objects.new(o.name, m); n.matrix_world = o.matrix_world.copy(); C.scene.collection.objects.link(n); D.objects.remove(o); return n
def join(name, L, angle=35):
    """One object of many, sharp where faces meet at more than angle."""
    L = [real(o) for o in L]; bpy.ops.object.select_all(action="DESELECT")
    for o in L: o.select_set(True)
    C.view_layer.objects.active = L[0]; bpy.ops.object.join(); o = L[0]; o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(angle)); mod(o, "WEIGHTED_NORMAL", keep_sharp=True); return real(o)
def copy(o, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    n = o.copy(); n.location = at; n.rotation_euler = rot; n.scale = scale; C.scene.collection.objects.link(n); return n
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)

# ---- surfaces -------------------------------------------------------------
UA = {"User-Agent": "asset-fetch/1.0"}
def _get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
def scan(name, res="2k"):
    """Poly Haven texture -> {c, r, n, h} as image datablocks."""
    j = os.path.join(DL, name + ".json")
    if not os.path.exists(j): open(j, "wb").write(_get("https://api.polyhaven.com/files/" + name))
    d = json.load(open(j)); o = {}
    for k, names in dict(c=("Diffuse", "diffuse", "coll1", "col_1"), r=("Rough", "rough"), n=("nor_gl",), h=("Displacement", "disp")).items():
        q = next((q for q in names if q in d), None)
        if not q: continue
        f = os.path.join(DL, f"{name}-{k}-{res}.jpg")
        if not os.path.exists(f): open(f, "wb").write(_get(d[q][res]["jpg"]["url"]))
        o[k] = D.images.load(f, check_existing=True)
        if k != "c": o[k].colorspace_settings.name = "Non-Color"
    return o
class G:
    """A short hand for shader nodes."""
    def __init__(s, name): s.m = D.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
    def n(s, kind, ins=None, **k):
        q = s.t.nodes.new("ShaderNode" + kind)
        for a, v in k.items(): setattr(q, a, v)
        for a, v in (ins or {}).items():
            i = q.inputs[a]
            if hasattr(v, "is_output"): s.t.links.new(v, i)
            elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], i)
            else: i.default_value = v
        return q
    def math(s, op, a, b=0.0, c=None, clamp=False): return s.n("Math", {0: a, 1: b, **({2: c} if c is not None else {})}, operation=op, use_clamp=clamp).outputs[0]
    def ramp(s, x, a, b): return s.n("MapRange", {"Value": x, "From Min": a, "From Max": b}, interpolation_type="SMOOTHSTEP").outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        q = s.t.nodes.new("ShaderNodeMix"); q.data_type = "RGBA"; q.blend_type = mode; I = [i for i in q.inputs if i.enabled]
        for i, v in zip(I, (f, a, b)):
            if hasattr(v, "is_output"): s.t.links.new(v, i)
            else: i.default_value = v
        return [o for o in q.outputs if o.enabled][0]
    def noise(s, size, detail=6, stretch=(1, 1, 1), rough=.55, seed=0.0):
        p = s.n("Mapping", {"Vector": s.pos, "Scale": tuple(k / size for k in stretch), "Location": (seed * 13.1, seed * 7.7, seed * 3.3)}); return s.n("TexNoise", {"Vector": p, "Scale": 1.0, "Detail": detail, "Roughness": rough}).outputs[0]
    def tri(s, img, size, blend=.25, turn=(0, 0, 0)):
        p = s.n("Mapping", {"Vector": s.pos, "Scale": (1 / size,) * 3, "Rotation": turn}); q = s.n("TexImage", {"Vector": p}, projection="BOX", projection_blend=blend); q.image = img; return q.outputs[0]
def worn(name, coat=(.3, .3, .3), under="rusty_metal_02", over=None, size=1.0, wear=.5, dirt=.5, runs=.5, edge=.006, rough=.5, metal=0.0, relief=.6, foot=None, seed=0.0, colour=None):
    """Paint (or, coat None, the bare scan) over a scanned metal or wood, worn
    by one rule: let go at the edges and in patches, stained round about, runs
    down from above, dirt in the corners and up from the foot (foot: z up to
    which the road's dirt reaches). over: a second scan whose grain the paint
    shows. colour(g, c, bare) may paint on more (numbers, stripes)."""
    g = G(name); g.pos = g.n("NewGeometry").outputs["Position"]; u = scan(under)
    nrm = g.n("NewGeometry").outputs["Normal"]; bev = g.n("Bevel", {"Radius": edge}, samples=6)
    near = g.math("SUBTRACT", 1.0, g.n("VectorMath", {0: nrm, 1: bev.outputs[0]}, operation="DOT_PRODUCT").outputs["Value"]); near = g.ramp(near, .008, .16) # (how near an edge)
    shut = g.math("SUBTRACT", 1.0, g.n("AmbientOcclusion", {"Distance": .22}, samples=8).outputs["AO"]) # (how shut in)
    big, mid, fine = g.noise(1.3, seed=seed), g.noise(.21, seed=seed + 1), g.noise(.018, 3, seed=seed + 2); run = g.noise(.3, 5, (6, 6, .35), seed=seed + 3)
    uc = g.tri(u["c"], size); c, r = uc, g.tri(u["r"], size) if "r" in u else .8; met = metal
    if coat is not None:
        v = g.math("ADD", g.math("ADD", g.math("MULTIPLY", big, .5), g.math("MULTIPLY", mid, .42)), g.math("ADD", g.math("MULTIPLY", run, .3), g.math("ADD", g.math("MULTIPLY", near, .34), g.math("MULTIPLY", fine, .1))))
        lim = .98 - .32 * wear; bare = g.ramp(v, lim, lim + .035); stain = g.ramp(v, lim - .2, lim + .02)
        p = (*coat, 1); pc = g.mix(g.math("MULTIPLY", big, .55), p, tuple(.55 * k + .45 * (sum(coat) / 3 * 1.15) for k in coat) + (1,)); pc = g.mix(1.0, pc, g.n("CombineColor", {i: g.math("ADD", .72, g.math("MULTIPLY", mid, .5)) for i in range(3)}).outputs[0], "MULTIPLY")
        if over: o = scan(over); pc = g.mix(.6, pc, g.tri(o["c"], size), "MULTIPLY")
        if colour: pc = colour(g, pc, bare)
        pc = g.mix(g.math("MULTIPLY", stain, .7), pc, (.16, .07, .03, 1), "MULTIPLY"); weep = g.math("MULTIPLY", g.ramp(run, .56, .8), g.math("MULTIPLY", g.ramp(big, .42, .64), runs)); pc = g.mix(weep, pc, (.105, .043, .018, 1))
        c = g.mix(bare, pc, uc); r = g.math("ADD", g.math("MULTIPLY", bare, .34), g.math("ADD", rough, g.math("MULTIPLY", mid, .18)), clamp=True); met = metal
        h = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, bare), .0011), g.math("MULTIPLY", g.math("MULTIPLY", fine, bare), .0014))
    else: h = g.math("MULTIPLY", g.tri(u["h"], size) if "h" in u else fine, .004); c = g.mix(g.math("MULTIPLY", near, wear), c, (.5, .47, .43, 1), "SCREEN")
    d = g.math("MULTIPLY", g.ramp(g.math("ADD", shut, g.math("MULTIPLY", mid, .35)), .3, .85), dirt)
    if foot is not None: z = g.n("SeparateXYZ", {0: g.pos}).outputs[2]; d = g.math("MAXIMUM", d, g.math("MULTIPLY", g.ramp(g.math("ADD", z, g.math("MULTIPLY", g.math("SUBTRACT", run, .5), -1.6)), foot, foot - 1.1), min(1.0, dirt + .25)))
    c = g.mix(d, c, (.046, .038, .029, 1)); r = g.math("ADD", r, g.math("MULTIPLY", d, .35), clamp=True)
    c = g.mix(1.0, c, g.n("CombineColor", {i: g.math("SUBTRACT", 1.0, g.math("MULTIPLY", shut, .62)) for i in range(3)}).outputs[0], "MULTIPLY") # (its own soft shade)
    nn = g.n("Bump", {"Strength": relief, "Distance": 1.0, "Height": h, "Normal": bev.outputs[0]}); b = g.n("BsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": met, "Normal": nn.outputs[0]}); g.n("OutputMaterial", {"Surface": b.outputs[0]}); return g.m

# ---- the sheet and the file ------------------------------------------------
def unwrap(o, angle=66, margin=.0015):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="uv"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=.6, correct_aspect=True); bpy.ops.uv.pack_islands(rotate=True, margin=margin); bpy.ops.object.mode_set(mode="OBJECT")
def sheet(o, name, size=2048, high=None, ray=.03):
    """Bake o's (or, high given, those finer objects') surface: OUT/name.png (colour, roughness as alpha), name-n.png (relief)."""
    s = C.scene; mats = [m for q in ([o] if not high else high) for m in q.data.materials]; I = {}
    if not o.data.uv_layers: unwrap(o)
    if high and not o.data.materials: o.data.materials.append(G("sheet-" + name).m)
    bpy.ops.object.select_all(action="DESELECT")
    for q in high or []: q.select_set(True)
    o.select_set(True); C.view_layer.objects.active = o
    def shoot(kind, tag, **k):
        im = I[tag] = D.images.new(name + tag, size, size, alpha=False, float_buffer=False); im.colorspace_settings.name = "sRGB" if tag == "c" else "Non-Color"
        for m in o.data.materials: q = m.node_tree.nodes.get("sheet") or m.node_tree.nodes.new("ShaderNodeTexImage"); q.name = "sheet"; q.image = im; m.node_tree.nodes.active = q
        bpy.ops.object.bake(type=kind, use_selected_to_active=bool(high), cage_extrusion=ray if high else 0, **k); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(size, size, 4)[::-1]
    metal = {}
    for m in {m.name: m for m in mats}.values(): # (metal has no plain colour to bake: it is laid aside)
        for q in m.node_tree.nodes:
            if q.type == "BSDF_PRINCIPLED" and not q.inputs["Metallic"].is_linked: metal[m.name] = q.inputs["Metallic"].default_value; q.inputs["Metallic"].default_value = 0
    c = shoot("DIFFUSE", "c", pass_filter={"COLOR"}); r = shoot("ROUGHNESS", "r"); n = shoot("NORMAL", "n", normal_space="TANGENT")
    from PIL import Image
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(u8(np.dstack([c[..., :3], r[..., :1]]))).save(f"{OUT}/{name}.png", compress_level=1); Image.fromarray(u8(n[..., :3])).save(f"{OUT}/{name}-n.png", compress_level=1)
    # from here on it wears the sheet
    g = D.materials.new(name); o.data.materials.clear(); o.data.materials.append(g)
    for p in o.data.polygons: p.material_index = 0
    print("sheet", name, size, "triangles", tris(o), flush=True)
def pack(name, sizes=(2048, 1024), q=(210, 235)):
    """OUT/name.png and name-n.png -> textures/built/name.ktx2, name-n.ktx2 (sizes[0]) and name1, name-n1 (sizes[1], the phone's)."""
    from PIL import Image
    os.makedirs(WORLD + "/textures/built", exist_ok=True); B = os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu"; os.chmod(B, 0o755); run = []
    for tail, kind in (("", ["-mip_srgb"]), ("-n", ["-linear", "-separate_rg_to_color_alpha"])):
        im = Image.open(f"{OUT}/{name}{tail}.png"); ch = im.split()
        for t, z in zip(("", "1"), sizes):
            f = f"{OUT}/{name}{tail}{t}-{z}.png"; (im if z == im.width else Image.merge(im.mode, [c.resize((z, z), Image.LANCZOS) for c in ch])).save(f, compress_level=1); o = f"{WORLD}/textures/built/{name}{tail}{t}.ktx2"
            run.append((o, subprocess.Popen([B, "-ktx2", "-mipmap", "-comp_level", "2", "-q", str(q[bool(tail)]), "-output_file", o, *kind, "-file", f], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
    for o, p in run: t = p.communicate()[0]; print(os.path.basename(o), os.path.getsize(o) >> 10 if p.returncode == 0 else "FAILED " + t[-300:], "KB", flush=True)
def save(file, objs, phone=.45, *slip):
    """models/<file>.glb and <file>1.glb (the phone's, phone: share of the triangles). Objects keep their names, sheets are the material names."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    f = f"{OUT}/{file}.glb"; bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_materials="EXPORT", export_image_format="NONE")
    print(file, sum(tris(o) for o in objs), "triangles", subprocess.run(["node", f"{HERE}/pack.mjs", f, f"{WORLD}/models/{file}", str(phone), *map(str, slip)], capture_output=True, text=True))
def look(path, eye, at, lens=50, size=(720, 480), sun=(-.35, -.5, .8), samples=6):
    """A quick picture in plain light, to judge the shape before it goes in."""
    s = C.scene; cam = D.objects.new("cam", D.cameras.new("cam")); cam.data.lens = lens; cam.location = eye; cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(cam); s.camera = cam
    l = D.objects.new("sun", D.lights.new("sun", "SUN")); l.data.energy = 3; l.data.angle = .05; l.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler(); s.collection.objects.link(l)
    s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .42, .55, 1); s.render.resolution_x, s.render.resolution_y = size; n = s.cycles.samples; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.filepath = path; bpy.ops.render.render(write_still=True); s.cycles.samples = n; s.cycles.use_denoising = False; D.objects.remove(cam); D.objects.remove(l)

# ---- castings and plates: an outline with rounded corners, holes in it, made a slab ----
def rounded(P, r, n=3):
    """P = [(x, z)] or [(x, z, own radius)] -> the outline with its corners rounded."""
    out = []; N = len(P)
    for i in range(N):
        a, p, b = P[i - 1], P[i], P[(i + 1) % N]; q = p[2] if len(p) > 2 else r
        da, db = (math.hypot(a[0] - p[0], a[1] - p[1]), math.hypot(b[0] - p[0], b[1] - p[1])); q = min(q, da * .45, db * .45)
        t = abs(math.atan2((p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0]), (p[0] - a[0]) * (b[0] - p[0]) + (p[1] - a[1]) * (b[1] - p[1])))
        if t < .3: out.append((p[0], p[1])); continue # (hardly a corner)
        s = (p[0] + (a[0] - p[0]) / da * q, p[1] + (a[1] - p[1]) / da * q); e = (p[0] + (b[0] - p[0]) / db * q, p[1] + (b[1] - p[1]) / db * q)
        for k in range(n + 1): t = k / n; out.append(tuple((1 - t) ** 2 * s[j] + 2 * t * (1 - t) * p[j] + t * t * e[j] for j in (0, 1)))
    return out
def inset(P, w):
    A = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))); s = 1 if A > 0 else -1; out = []
    for i in range(len(P)):
        a, b = P[i - 1], P[(i + 1) % len(P)]; dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz) or 1; out.append((P[i][0] - dz / l * w * s, P[i][1] + dx / l * w * s))
    return out
def plate(name, loops, half, y, m, bev=.006, axis="y"):
    """Loops (the first the outside, the rest holes) as a slab of that half thickness about y (or, axis z, lying at that height)."""
    c = D.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = half - bev; c.bevel_depth = bev; c.bevel_resolution = 0; c.offset = -bev
    for L in loops:
        s = c.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, L): p.co = (*q, 0, 1)
    o = D.objects.new(name, c); C.scene.collection.objects.link(o)
    if axis == "y": o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, y, 0)
    else: o.location = (0, 0, y)
    C.view_layer.update(); o = real(o); o.data.materials.clear(); o.data.materials.append(m); return o

def savetoned(file, objs, packer="pack.mjs", *share):
    """As save(), with the tone each corner carries (the active colour) in the file as well."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    f = f"{OUT}/{file}.glb"; bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_materials="EXPORT", export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    print(file, subprocess.run(["node", f"{HERE}/{packer}", f, f"{WORLD}/models/{file}", *map(str, share)], capture_output=True, text=True).stdout)

def packs(sizes, big=(170, 170), small=(120, 130)):
    """As pack(), many sheets at once, the phone's pressed harder: {name: (computer's size, phone's size[, phone's size for the relief])}; sheets not baked are left alone."""
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(WORLD + "/textures/built", exist_ok=True); B = os.environ.get("NODE_DIR", "/tmp/blend-node") + "/node_modules/basisu/bin/linux/x64/basisu"; os.chmod(B, 0o755); jobs = []
    for name, two in sizes.items():
        for tail, kind in (("", ["-mip_srgb"]), ("-n", ["-linear", "-separate_rg_to_color_alpha"])):
            if not os.path.exists(f"{OUT}/{name}{tail}.png"): continue
            im = Image.open(f"{OUT}/{name}{tail}.png"); ch = im.split()
            for t, z, q in zip(("", "1"), (two[0], two[2] if tail and len(two) > 2 else two[1]), (big, small)):
                z = min(z, im.width); f = f"{OUT}/{name}{tail}{t}-{z}.png"; (im if z == im.width else Image.merge(im.mode, [c.resize((z, z), Image.LANCZOS) for c in ch])).save(f, compress_level=1); jobs.append((f"{WORLD}/textures/built/{name}{tail}{t}.ktx2", f, q[bool(tail)], kind))
    def one(j): o, f, q, kind = j; p = subprocess.run([B, "-ktx2", "-mipmap", "-comp_level", "1", "-q", str(q), "-output_file", o, *kind, "-file", f], capture_output=True, text=True); return f"{os.path.basename(o)} {os.path.getsize(o) >> 10 if p.returncode == 0 else 'FAILED ' + p.stdout[-300:]} KB"
    for t in ThreadPoolExecutor(2).map(one, jobs): print(t, flush=True)

def layout(o, share, margin=.0006, angle=60, at=2048):
    """As unwrap(), but each patch of the sheet as large as it is looked at: share(middle, normal) -> 1 for what is seen, less for what hardly is. Says how fine it came out."""
    from bpy_extras.mesh_utils import mesh_linked_uv_islands
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; m = o.data
    while m.uv_layers: m.uv_layers.remove(m.uv_layers[0])
    m.uv_layers.new(name="uv"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0, area_weight=.6, correct_aspect=True); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    n = len(m.polygons); g = lambda k, w, t=np.float32: (lambda a: (m.polygons.foreach_get(k, a), a.reshape(-1, w) if w > 1 else a)[1])(np.empty(n * w, t)); mid, nor, area, per = g("center", 3), g("normal", 3), g("area", 1), g("loop_total", 1, np.int32); first = np.cumsum(per) - per
    uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); big = np.ones(n, np.float32)
    for isle in mesh_linked_uv_islands(m):
        f = np.array(isle); w = area[f] + 1e-12; k = share(np.average(mid[f], axis=0, weights=w), np.average(nor[f], axis=0, weights=w)); big[f] = k
    uv *= np.repeat(big, per)[:, None]; m.uv_layers[0].data.foreach_set("uv", uv.ravel()); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=margin); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get("uv", q); q = q.reshape(-1, 2); ua = np.array([abs(sum(q[s + i][0] * q[s + (i + 1) % c][1] - q[s + (i + 1) % c][0] * q[s + i][1] for i in range(c))) / 2 for s, c in zip(first, per)]); d = np.sqrt(ua / np.maximum(area, 1e-12)) * at; s = big >= 1
    print("layout", o.name, "texels per metre at", at, "where it is seen:", int(np.average(d[s], weights=area[s])), "filled", round(float(ua.sum()), 2), flush=True)
def save_shares(file, objs, *shares):
    """As save(), the phone's share of the triangles told sheet by sheet: "cloth-rug=.3" (shares.mjs)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    f = f"{OUT}/{file}.glb"; bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_materials="EXPORT", export_image_format="NONE")
    q = subprocess.run(["node", f"{HERE}/shares.mjs", f, f"{WORLD}/models/{file}", *shares], capture_output=True, text=True); print(q.stdout, q.stderr[-800:], flush=True)
