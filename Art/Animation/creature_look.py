"""blender -b --python Art/Animation/creature_look.py -- job.npz      one picture per frame of a moving skin, from one camera that can follow. Headless, on the processor."""
import bpy, math, mathutils, sys
import numpy as np
d = np.load(sys.argv[sys.argv.index("--") + 1]); v, t, cam, look, out, W, H, N = d["v"], d["t"], d["cam"], d["look"], str(d["out"]), int(d["w"]), int(d["h"]), int(d["samples"])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; me = bpy.data.meshes.new("m"); me.from_pydata(v[0].tolist(), [], t.tolist()); me.update(); ob = bpy.data.objects.new("m", me); sc.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
def mat(name, c, r):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
me.materials.append(mat("skin", (.2, .19, .165), .6)); f = bpy.data.meshes.new("f"); s = 4000; f.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new("f", f); f.materials.append(mat("floor", (.11, .115, .125), .9)); sc.collection.objects.link(fo)
for k in range(-12, 13):          # lines on the floor, one metre apart: without them nobody sees a foot slide
    for a in (0, 1): m = bpy.data.meshes.new("l"); q = k * 100; c = [(q - 1, -s, .1), (q + 1, -s, .1), (q + 1, s, .1), (q - 1, s, .1)] if a else [(-s, q - 1, .1), (s, q - 1, .1), (s, q + 1, .1), (-s, q + 1, .1)]; m.from_pydata(c, [], [(0, 1, 2, 3)]); m.materials.append(mat("l", (.2, .21, .22), .9)); sc.collection.objects.link(bpy.data.objects.new("l", m))
if "man" in d.files: x, y = d["man"]; m = bpy.ops.mesh.primitive_cylinder_add(radius=20, depth=150, location=(x, y, 75)); bpy.context.object.data.materials.append(mat("man", (.35, .12, .06), .7)); bpy.ops.mesh.primitive_uv_sphere_add(radius=13, location=(x, y, 167)); bpy.context.object.data.materials.append(mat("man2", (.35, .12, .06), .7))
sun = bpy.data.lights.new("s", "SUN"); sun.energy, sun.angle = 3.2, .12; so = bpy.data.objects.new("s", sun); so.rotation_euler = (math.radians(42), math.radians(18), math.radians(35)); sc.collection.objects.link(so); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .46, .52, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
c = bpy.data.cameras.new("c"); c.lens, c.clip_end = float(d["lens"]), 20000; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = N; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.use_persistent_data = True
for k in range(len(v)):
    me.vertices.foreach_set("co", v[k].astype(np.float32).ravel()); me.update(); co.location = cam[k]; co.rotation_euler = (mathutils.Vector(look[k]) - co.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{out}_{k:04d}.png"; bpy.ops.render.render(write_still=True)
