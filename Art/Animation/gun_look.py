"""Run by Blender in the background: blender -b --factory-startup -P Art/Animation/gun_look.py -- scene.npz out_prefix [samples]
scene.npz: meshes m<k>_v [T, n, 3] or [n, 3], m<k>_f, m<k>_c (colour, 4 = with roughness), cams [C, 8] (eye, look at, lens as angle across, picture), frames; pictures one after the other."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; z = np.load(a[0], allow_pickle=True); spp = int(a[2]) if len(a) > 2 else 12; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; W, H = [int(x) for x in z["size"]]
s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 3; s.render.resolution_x, s.render.resolution_y = W, H; s.render.image_settings.file_format = "PNG"; s.render.use_persistent_data = True; s.render.threads_mode = "FIXED"; s.render.threads = 10
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .45, .5, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .7; s.view_settings.view_transform = "AgX"; obs = []
for k in range(100):
    if f"m{k}_v" not in z: break
    v = z[f"m{k}_v"]; f = z[f"m{k}_f"]; c = z[f"m{k}_c"]; v0 = v if v.ndim == 2 else v[0]; me = bpy.data.meshes.new(f"m{k}"); me.from_pydata((v0 * .01).tolist(), [], f.tolist()); me.update(); o = bpy.data.objects.new(f"m{k}", me); s.collection.objects.link(o); me.shade_smooth() if c[5] else None
    m = bpy.data.materials.new(f"m{k}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c[:3], 1); b.inputs["Roughness"].default_value = c[3]; b.inputs["Metallic"].default_value = c[4]; me.materials.append(m); obs.append((me, v))
for at, e, size in ((z["light"][0], 14, .8), (z["light"][1], 6, 1.)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; o = bpy.data.objects.new("l", l); o.location = Vector(at * .01); o.rotation_euler = (Vector(z["light"][2] * .01) - o.location).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); s.collection.objects.link(co); s.camera = co; cam.clip_start = .01; n = 0; cam.sensor_fit = "HORIZONTAL"
for t in z["frames"]:
    for me, v in obs:
        if v.ndim == 3: me.vertices.foreach_set("co", (v[int(t)] * .01).astype(np.float32).ravel()); me.update()
    for c in z["cams"]:
        co.location = Vector(c[:3] * .01); co.rotation_euler = (Vector(c[3:6] * .01) - co.location).to_track_quat("-Z", "Y").to_euler(); cam.angle = math.radians(c[6]); s.render.filepath = f"{a[1]}{n:04d}.png"; bpy.ops.render.render(write_still=True); n += 1
