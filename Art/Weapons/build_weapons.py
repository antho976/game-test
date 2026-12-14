"""Builds the prototype weapons and pickups, exports FBX and renders a preview sheet.

  blender -b --factory-startup -P Art/Weapons/build_weapons.py -- <output folder>

Metres. Every held weapon has its grip at the origin and points along +X, with +Z up.
"""
import bpy, math, os, random, sys
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

#            colour                metal rough
MATS = {
    "Gunmetal": ((0.035, 0.037, 0.042), 0.9, 0.42),
    "Polymer":  ((0.018, 0.018, 0.020), 0.0, 0.62),
    "Steel":    ((0.42, 0.42, 0.43), 1.0, 0.30),
    "Rust":     ((0.16, 0.072, 0.035), 0.45, 0.82),
    "Tape":     ((0.075, 0.07, 0.062), 0.0, 0.9),
    "Wood":     ((0.13, 0.062, 0.028), 0.0, 0.6),
    "Brass":    ((0.62, 0.40, 0.13), 1.0, 0.33),
    "Card":     ((0.20, 0.155, 0.095), 0.0, 0.88),
    "White":    ((0.62, 0.62, 0.58), 0.0, 0.55),
    "Red":      ((0.42, 0.018, 0.015), 0.0, 0.5),
    "Green":    ((0.02, 0.20, 0.07), 0.0, 0.5),
    "Worn":     ((0.30, 0.295, 0.285), 1.0, 0.36),   # bare steel where the finish has rubbed off the edges
}
for name, (c, m, r) in MATS.items():
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = m, r


def finish(o, mat, bevel=0.0, segments=2):
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials[mat])
    if bevel:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method, mod.angle_limit = bevel, segments, "ANGLE", math.radians(35)
        mod.harden_normals = True
        if mat == "Gunmetal" and bevel > 0.0008: o.data.materials.append(bpy.data.materials["Worn"]); mod.material = 1
    for p in o.data.polygons: p.use_smooth = True
    return o


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def prism(profile, width, mat, bevel=0.0, y=0.0, segments=2):
    """Extrudes an X/Z outline (counter-clockwise) to a given width, centred on y."""
    n = len(profile)
    v = [(x, y - width / 2, z) for x, z in profile] + [(x, y + width / 2, z) for x, z in profile]
    f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    return finish(mesh("part", v, f), mat, bevel, segments)


def box(size, at, mat, bevel=0.0, rot=(0, 0, 0)):
    x, y, z = (s / 2 for s in size)
    o = prism([(-x, -z), (x, -z), (x, z), (-x, z)], size[1], mat, bevel)
    o.location, o.rotation_euler = at, rot
    return o


def tube(a, b, radius, mat, sides=24, inner=0.0, bevel=0.0, radius2=None):
    """A cylinder from a to b; hollow when inner is set."""
    a, b = Vector(a), Vector(b)
    length = (b - a).length
    r2 = radius if radius2 is None else radius2
    ring = lambda r, z: [(r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), z) for i in range(sides)]
    rings = [ring(radius, 0), ring(r2, length)] + ([ring(inner, length), ring(inner, 0)] if inner else [])
    v = [p for r in rings for p in r]
    quad = lambda p, q: [[p * sides + i, p * sides + (i + 1) % sides, q * sides + (i + 1) % sides, q * sides + i] for i in range(sides)]
    if inner: f = quad(0, 1) + quad(1, 2) + quad(2, 3) + quad(3, 0)
    else: f = quad(0, 1) + [list(range(sides))[::-1], list(range(sides, 2 * sides))]
    o = finish(mesh("part", v, f), mat, bevel)
    o.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return o


def cut(target, cutter):
    mod = target.modifiers.new("Cut", "BOOLEAN")
    mod.object, mod.operation, mod.solver = cutter, "DIFFERENCE", "EXACT"
    # Cut before the bevel so the new edges get one too.
    target.modifiers.move(len(target.modifiers) - 1, 0)
    cutter["cutter"] = True


def join(name):
    parts = [o for o in bpy.context.collection.objects if not o.get("done")]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    solid = []
    for o in parts:
        if o.get("cutter"): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        n = bpy.data.objects.new("baked", me)
        solid.append(n)
    for o in parts: bpy.data.objects.remove(o)
    for o in solid: bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in solid: o.select_set(True)
    bpy.context.view_layer.objects.active = solid[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    o["done"] = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    return o


def pistol(part="all"):
    """A compact service pistol. Grip centre at the origin. The slide and the magazine also come by themselves: in his hand they move."""
    w = 0.027
    if part in ("all", "slide"):
        slide = prism([(-0.048, 0.052), (0.128, 0.052), (0.131, 0.056), (0.131, 0.071), (0.124, 0.080), (-0.045, 0.080), (-0.050, 0.074), (-0.050, 0.056)], w, "Gunmetal", 0.0016, segments=2)
        for i in range(7):
            for side in (-1, 1): cut(slide, box((0.0022, 0.004, 0.022), (-0.042 + i * 0.0052, side * w / 2, 0.067), "Gunmetal", rot=(0, 0.2, 0)))
        for i in range(4):
            for side in (-1, 1): cut(slide, box((0.0022, 0.004, 0.018), (0.104 + i * 0.0052, side * w / 2, 0.066), "Gunmetal", rot=(0, 0.2, 0)))
        cut(slide, box((0.034, 0.014, 0.012), (0.034, -0.010, 0.077), "Gunmetal"))      # ejection port, on his right
        cut(slide, tube((0.10, 0, 0.066), (0.15, 0, 0.066), 0.0078, "Gunmetal"))
        cut(slide, box((0.0022, 0.0008, 0.010), (0.060, w / 2, 0.066), "Gunmetal"))
        box((0.0055, 0.0034, 0.0062), (0.119, 0, 0.0828), "Gunmetal", 0.0006); tube((0.1158, 0, 0.0842), (0.1163, 0, 0.0842), 0.0011, "White", 12)      # front sight, with its dot
        for side in (-1, 1): box((0.008, 0.0062, 0.0062), (-0.041, side * 0.0062, 0.0828), "Gunmetal", 0.0006); tube((-0.0453, side * 0.0062, 0.0838), (-0.0449, side * 0.0062, 0.0838), 0.0010, "White", 12)
        box((0.010, 0.0022, 0.0030), (0.013, -0.0126, 0.0725), "Steel", 0.0005)         # extractor
    if part in ("all", "frame"):
        tube((0.02, 0, 0.066), (0.1335, 0, 0.066), 0.0070, "Steel", inner=0.0046, bevel=0.0005)
        tube((0.06, 0, 0.0555), (0.1295, 0, 0.0555), 0.0032, "Steel", 14, bevel=0.0004)   # the rod under the barrel
        box((0.032, 0.012, 0.009), (0.034, -0.0075, 0.0745), "Steel", 0.001)            # chamber, seen through the port
        prism([(-0.050, 0.030), (0.020, 0.030), (0.034, 0.036), (0.122, 0.036), (0.124, 0.051), (-0.050, 0.051), (-0.058, 0.047), (-0.056, 0.041)], 0.025, "Polymer", 0.002, segments=3)  # frame
        for i in range(3): box((0.006, 0.027, 0.003), (0.084 + i * 0.011, 0, 0.0365), "Polymer", 0.0006)                    # rail
        grip = prism([(-0.050, 0.036), (0.006, 0.036), (0.003, 0.018), (-0.004, -0.010), (-0.014, -0.066), (-0.064, -0.066), (-0.060, -0.040), (-0.054, -0.014), (-0.053, 0.014)], 0.029, "Polymer", 0.0058, segments=4)
        for r in range(9):
            for side in (-1, 1):
                z = 0.012 - r * 0.0082
                cut(grip, box((0.032, 0.0022, 0.0026), (-0.027 - r * 0.0017, side * 0.0146, z), "Polymer"))
        for r in range(6): cut(grip, box((0.0030, 0.016, 0.0026), (-0.0545 - r * 0.0012, 0, 0.004 - r * 0.0105), "Polymer"))       # ribs down the back
        if part == "frame": cut(grip, box((0.036, 0.020, 0.10), (-0.030, 0, -0.045), "Polymer", rot=(0, 0.21, 0)))                  # the well, empty while he reloads
        # Trigger guard, swept along a curve.
        path = [(0.004, 0.033), (0.004, 0.012), (0.012, 0.004), (0.030, 0.002), (0.046, 0.006), (0.051, 0.018), (0.050, 0.036)]
        for a, b in zip(path, path[1:]): tube((a[0], 0, a[1]), (b[0], 0, b[1]), 0.0034, "Polymer", 12)
        for a in path[1:-1]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.0034, location=(a[0], 0, a[1])); finish(bpy.context.object, "Polymer")
        prism([(0.020, 0.034), (0.027, 0.034), (0.026, 0.024), (0.030, 0.012), (0.026, 0.011), (0.020, 0.022)], 0.008, "Steel", 0.0012)  # trigger
        prism([(-0.052, 0.054), (-0.046, 0.054), (-0.048, 0.070), (-0.056, 0.074), (-0.059, 0.070)], 0.007, "Steel", 0.001)   # hammer
        for side in (-1, 1): box((0.022, 0.003, 0.005), (-0.020, side * 0.0135, 0.044), "Steel", 0.0008)                      # slide stop
        for side in (-1, 1): tube((0.004, side * 0.0128, 0.0415), (0.004, side * 0.0136, 0.0415), 0.0021, "Steel", 12); tube((0.030, side * 0.0122, 0.043), (0.030, side * 0.0131, 0.043), 0.0017, "Steel", 12)   # pins
        tube((-0.004, -0.0150, 0.0245), (-0.004, 0.0150, 0.0245), 0.0036, "Gunmetal", 14, bevel=0.0005)                      # magazine release
    if part in ("all", "mag"):
        prism([(-0.066, -0.074), (-0.012, -0.074), (-0.013, -0.066), (-0.065, -0.066)], 0.030, "Polymer", 0.002)             # magazine base
        if part == "mag":
            prism([(-0.062, -0.067), (-0.017, -0.067), (0.000, 0.030), (-0.044, 0.030)], 0.0205, "Gunmetal", 0.0012)
            tube((-0.037, 0, 0.0335), (-0.024, 0, 0.0345), 0.0047, "Brass", 16, bevel=0.0004); tube((-0.024, 0, 0.0345), (-0.012, 0, 0.0358), 0.0044, "Brass", 16, radius2=0.0018)
    return join({"all": "SM_GT_Pistol", "frame": "SM_GT_PistolFrame", "slide": "SM_GT_PistolSlide", "mag": "SM_GT_PistolMag"}[part])


def casing():
    """A spent 9 mm case, open at the front."""
    tube((-0.0095, 0, 0), (0.0095, 0, 0), 0.0049, "Brass", 20, inner=0.0042, bevel=0.0003); tube((-0.0096, 0, 0), (-0.0082, 0, 0), 0.0050, "Brass", 20, bevel=0.0003); tube((-0.0097, 0, 0), (-0.0095, 0, 0), 0.0021, "Steel", 12)
    return join("SM_Casing")


def pipe():
    # A torn-off length of plumbing with an elbow at the business end. Runs along +Z from the hand.
    tube((0, 0, -0.10), (0, 0, 0.50), 0.0150, "Rust", 20, inner=0.0115, bevel=0.0012)
    tube((0, 0, 0.455), (0, 0, 0.500), 0.0200, "Rust", 8, bevel=0.0015)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.0235, location=(0, 0, 0.515)); finish(bpy.context.object, "Rust")
    tube((0, 0, 0.515), (0.052, 0, 0.515), 0.0195, "Rust", 20, inner=0.0135, bevel=0.0012)
    tube((0.044, 0, 0.515), (0.062, 0, 0.515), 0.0235, "Rust", 20, inner=0.0135, bevel=0.0015)
    tube((0, 0, 0.375), (0, 0, 0.405), 0.0190, "Steel", 6, bevel=0.0015)
    z = -0.085
    while z < 0.075:                                                                                                      # taped grip
        o = tube((0, 0, z), (0, 0, z + 0.0155), 0.0168 + random.uniform(0, 0.0011), "Tape", 20, bevel=0.001)
        o.rotation_euler.x += random.uniform(-0.05, 0.05); z += 0.0135
    return join("SM_GT_Pipe")


def knife():
    # Kitchen knife, blade along +Z from the hand, edge toward +X.
    spine, steps = [], 14
    outline = [(-0.012, 0.062), (0.018, 0.062)]
    for i in range(steps + 1):
        t = i / steps
        outline.append((0.026 - 0.036 * t ** 2.6, 0.070 + 0.175 * t))
    outline += [(-0.0115, 0.232)]
    n = len(outline)
    def width(x, z): return 0.0017 * min(1, max(0.0, (0.027 - 0.036 * max(0, (z - 0.07) / 0.175) ** 2.6 - x) / 0.016))
    v = [(x, -width(x, z), z) for x, z in outline] + [(x, width(x, z), z) for x, z in outline]
    f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    o = finish(mesh("blade", v, f), "Steel")
    for p in o.data.polygons: p.use_smooth = False
    box((0.032, 0.015, 0.012), (0.002, 0, 0.058), "Steel", 0.002)
    prism([(-0.012, -0.060), (0.010, -0.066), (0.017, -0.056), (0.012, -0.030), (0.015, 0.000), (0.012, 0.030), (0.015, 0.053), (-0.012, 0.053), (-0.014, 0.010), (-0.013, -0.030)], 0.019, "Wood", 0.005, segments=4)
    for z in (-0.042, -0.004, 0.034): tube((0, -0.0103, z), (0, 0.0103, z), 0.0032, "Brass", 14, bevel=0.0004)
    return join("SM_GT_Knife")


def ammo():
    tray = box((0.078, 0.052, 0.030), (0, 0, 0.015), "Card", 0.0015)
    cut(tray, box((0.072, 0.046, 0.03), (0, 0, 0.026), "Card"))
    lid = box((0.078, 0.050, 0.002), (0, 0.041, 0.047), "Card", 0.0005, rot=(math.radians(62), 0, 0))
    box((0.079, 0.0006, 0.012), (0, -0.0262, 0.016), "Red")
    for i in range(6):
        for j in range(4):
            if random.random() < 0.18: continue
            x, y = -0.030 + i * 0.012, -0.0165 + j * 0.011
            tube((x, y, 0.011), (x, y, 0.027), 0.0046, "Brass", 12, bevel=0.0004)
            tube((x, y, 0.027), (x, y, 0.034), 0.0043, "Brass", 12, radius2=0.0018)
    tube((0.052, -0.030, 0.0046), (0.058, -0.013, 0.0046), 0.0046, "Brass", 12, bevel=0.0004)
    return join("SM_GT_Ammo")


def medkit():
    box((0.24, 0.16, 0.052), (0, 0, 0.026), "White", 0.008)
    box((0.24, 0.16, 0.030), (0, 0, 0.070), "White", 0.008)
    box((0.232, 0.152, 0.006), (0, 0, 0.054), "Polymer")
    box((0.070, 0.022, 0.002), (0, 0, 0.0855), "Green"); box((0.022, 0.070, 0.002), (0, 0, 0.0856), "Green")
    for x in (-0.07, 0.07): box((0.026, 0.008, 0.030), (x, -0.082, 0.056), "Steel", 0.0015)
    for x in (-0.045, 0.045): tube((x, -0.080, 0.062), (x, -0.104, 0.062), 0.005, "Polymer", 12)
    tube((-0.05, -0.104, 0.062), (0.05, -0.104, 0.062), 0.0065, "Polymer", 14, bevel=0.001)
    return join("SM_GT_Medkit")


made = [pistol(), pipe(), knife(), ammo(), medkit()]; parts = [pistol("frame"), pistol("slide"), pistol("mag"), casing()]
for o in made + parts:
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, o.name + ".fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False)
    d = o.dimensions
    print(f"MADE {o.name}: {sum(len(p.vertices) - 2 for p in o.data.polygons)} tris, {d.x*100:.1f} x {d.y*100:.1f} x {d.z*100:.1f} cm, slots {[m.name for m in o.data.materials]}")

# Preview sheet.
for o in parts: o.hide_render = True
scene = bpy.context.scene
for o, at, rot, k in zip(made, [(-0.26, 0, 0.10), (0.06, 0, -0.02), (0.22, 0, 0.0), (-0.27, 0, -0.14), (0.40, 0, -0.12)],
                         [(0, 0, 0.35), (0, math.radians(62), 0.3), (0, math.radians(20), 0.35), (0.35, 0, 0.5), (0.5, 0, 0.5)], [1.5, 0.75, 1.1, 1.5, 0.8]):
    o.location, o.rotation_euler, o.scale = at, rot, (k, k, k)
world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.17, 0.19, 1)
def light(at, energy, size):
    l = bpy.data.lights.new("L", "AREA"); l.energy, l.size = energy, size
    o = bpy.data.objects.new("L", l); o.location = at; o.rotation_euler = (Vector((0, 0, 0)) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); scene.collection.objects.link(o)
light((-1, -1.4, 1.4), 45, 0.8); light((1.4, -0.8, 0.5), 22, 0.5); light((0, 1.0, 1.0), 30, 0.6)
cam = bpy.data.cameras.new("C"); co = bpy.data.objects.new("C", cam); cam.lens = 62
co.location = (0.06, -1.75, 0.28); co.rotation_euler = (Vector((0.06, 0, 0)) - co.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(co); scene.camera = co
scene.render.engine = "CYCLES"; scene.cycles.samples = 48; scene.cycles.use_denoising = True; scene.cycles.device = "CPU"
scene.render.resolution_x, scene.render.resolution_y = 1500, 800
scene.view_settings.exposure = 0.6
scene.render.filepath = os.path.join(OUT, "preview.png")
bpy.ops.render.render(write_still=True)
