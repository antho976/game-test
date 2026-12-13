"""blender -b --python sheet.py -- <job.npz> <out.png>   Draws poses side by side, two views, on the processor only (no window, no GPU).
The job holds verts [N,V,3] cm, faces, boxes [[cx,cy,cz,sx,sy,sz]...] and dots [N,k,3]."""
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
job, out = sys.argv[sys.argv.index("--") + 1:][:2]
D = np.load(job); V, F, boxes, dots = D["verts"] / 100, D["faces"], D["boxes"] / 100, D["dots"] / 100; views = D["views"]; step = float(D["step"]); tall = float(D["tall"]); mid = D["mid"] / 100
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = 12; s.cycles.use_denoising = False; s.cycles.max_bounces = 2; s.render.threads_mode = "FIXED"; s.render.threads = 8
def mat(n, c):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .7; return m
skin, wood, red, ground, green = mat("skin", (.55, .42, .36)), mat("wood", (.16, .22, .30)), mat("red", (.9, .03, .02)), mat("ground", (.30, .30, .31)), mat("green", (.02, .8, .1))
def add(me, at, m, rot=None):
    o = bpy.data.objects.new("o", me); o.matrix_world = Matrix.Translation(at) @ (rot or Matrix()); o.data.materials.append(m) if not o.data.materials else None; s.collection.objects.link(o); return o
def box(c, d, m, at, rot):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((*d, 1))); o.data.materials.append(m); o.matrix_world = Matrix.Translation(at) @ rot
def ball(c, r, m, at, rot):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=12, ring_count=8); o = bpy.context.object; o.data.transform(Matrix.Translation(c)); o.data.materials.append(m); o.matrix_world = Matrix.Translation(at) @ rot
N = len(V); H = tall / 100
meshes = []
for k in range(N):
    me = bpy.data.meshes.new("p"); me.from_pydata([], [], []); me.vertices.add(V.shape[1]); me.vertices.foreach_set("co", V[k].astype(np.float32).ravel()); me.loops.add(len(F) * 3); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3)); me.loops.foreach_set("vertex_index", F.ravel()); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); meshes.append(me)
for r, yaw in enumerate(views):
    rot = Matrix.Rotation(np.radians(float(yaw)), 4, "Z")
    for k in range(N):
        at = Vector((k * step, 0, -r * (H + .12))); off = at - rot @ Vector((mid[0], mid[1], 0))
        add(meshes[k], off, skin, rot)
        for b in boxes: box(Vector(b[:3]), b[3:], wood, off, rot)
        for j, d in enumerate(dots[k]):
            if np.isfinite(d).all(): ball(Vector(d), .022, red if j == 0 else green, off, rot)
    bpy.ops.mesh.primitive_cube_add(size=1); g = bpy.context.object; g.data.transform(Matrix.Diagonal((N * step + 2, 1.6, .02, 1))); g.location = ((N - 1) * step / 2, 0, -r * (H + .12) - .011); g.data.materials.append(ground)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; c = bpy.data.objects.new("c", cam); s.collection.objects.link(c); s.camera = c
rows = len(views); hh = rows * (H + .12); ww = N * step; tilt = np.radians(80); c.rotation_euler = (tilt, 0, 0); cen = Vector(((N - 1) * step / 2, 0, H - hh / 2 + .02)); c.location = cen + Vector((0, -20 * np.sin(tilt), 20 * np.cos(tilt)))
px = float(D["px"]); s.render.resolution_x = int(ww * px); s.render.resolution_y = int(hh * px); cam.ortho_scale = max(ww, hh)
sun = bpy.data.lights.new("s", "SUN"); sun.energy = 3.2; sun.angle = .3; so = bpy.data.objects.new("s", sun); so.rotation_euler = (.75, .35, .4); s.collection.objects.link(so)
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.5, .53, .6, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .7
s.view_settings.view_transform = "Standard"; s.render.filepath = out; bpy.ops.render.render(write_still=True)
