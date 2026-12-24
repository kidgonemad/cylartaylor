# To judge a piece before it goes into the room: in its sheet, by lamplight.
import kit as K, bpy
from kit import D, C
from mathutils import Vector
def wear(o, name):
    m = o.data.materials[0]; m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); q = t.nodes.new("ShaderNodeTexImage"); q.image = D.images.load(f"{K.OUT}/{name}.png"); q.image.alpha_mode = "CHANNEL_PACKED"; t.links.new(q.outputs[0], b.inputs["Base Color"]); t.links.new(q.outputs[1], b.inputs["Roughness"])
    e = t.nodes.new("ShaderNodeTexImage"); e.image = D.images.load(f"{K.OUT}/{name}-n.png"); e.image.colorspace_settings.name = "Non-Color"; n = t.nodes.new("ShaderNodeNormalMap"); t.links.new(e.outputs[0], n.inputs["Color"]); t.links.new(n.outputs[0], b.inputs["Normal"])
def board(name, V, lamp=(0, 5.3, 2.5), size=(640, 480), samples=14, cols=2, fill=.25):
    from PIL import Image
    s = C.scene; l = D.objects.new("lamp", D.lights.new("lamp", "AREA")); l.data.energy = 55; l.data.size = .5; l.data.color = (1, .82, .62); l.location = lamp; l.rotation_euler = (Vector(V[0][1]) - Vector(lamp)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(l)
    s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (.9, .75, .6, 1); s.world.node_tree.nodes["Background"].inputs[1].default_value = fill; s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 3
    W = Image.new("RGB", (size[0] * cols, size[1] * -(-len(V) // cols)))
    for i, (e, a, mm) in enumerate(V):
        cam = D.objects.new("cam", D.cameras.new("cam")); cam.data.lens = mm; cam.data.clip_start = .02; cam.location = e; cam.rotation_euler = (Vector(a) - Vector(e)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(cam); s.camera = cam; f = f"{K.OUT}/look-{name}-{i}.png"; s.render.filepath = f; bpy.ops.render.render(write_still=True); W.paste(Image.open(f).convert("RGB"), (i % cols * size[0], i // cols * size[1]))
    W.save(f"{K.OUT}/look-{name}.jpg", quality=90); s.cycles.use_denoising = False
