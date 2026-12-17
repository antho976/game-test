"""blender -b --factory-startup -P Art/Weapons/sack.py -- Saved/AnimFbx/knife      a sack of straw on a rope, to cut at. The origin is where the rope hangs."""
import os, sys, math, random
import numpy as np
OUT = sys.argv[-1]; HERE = os.path.dirname(os.path.abspath(__file__)); s = open(HERE + "/build_weapons.py").read(); exec(compile(s[:s.index("made = [")], "tools", "exec")); random.seed(5); rng = np.random.default_rng(5)
for n in ("Canvas", "Rope"): bpy.data.materials.new(n)
ROPE, LONG, A, Z = 1.25, 1.02, 56, 46
ph = rng.uniform(0, 6.28, 12); v, f = [], []
for k in range(Z + 1):
    u = k / Z; z = -ROPE - LONG * u; r = .205 * (1 - abs(2 * u - 1) ** 5.5) ** .5 * (1 + .10 * math.sin(math.pi * u) ** 2 * (u - .35)); neck = math.exp(-(u / .05) ** 2); r = max(r * (1 - .72 * neck), .012 if 0 < k < Z else .004)
    for tie in (.30, .68): r -= .020 * math.exp(-((u - tie) / .016) ** 2)
    for a in range(A):
        t = 2 * math.pi * a / A; fold = .012 * math.sin(9 * t + ph[0]) * math.exp(-(u / .16) ** 2) + .008 * math.sin(7 * t + ph[1]) * math.exp(-((1 - u) / .12) ** 2) + .006 * math.sin(3 * t + ph[2] + 5 * u) + .004 * math.sin(5 * t + ph[3] - 9 * u) + .0025 * math.sin(13 * t + ph[4] + 17 * u); v.append(((r + fold * min(1, r / .1)) * math.cos(t), (r + fold * min(1, r / .1)) * math.sin(t), z + .006 * math.sin(2 * t + ph[5])))
for k in range(Z):
    for a in range(A): b = (a + 1) % A; f.append([k * A + a, k * A + b, (k + 1) * A + b, (k + 1) * A + a])
f += [list(range(A))[::-1], [Z * A + a for a in range(A)]]; o = mesh("sack", v, f); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT"); finish(o, "Canvas")
for j in range(3):                                                                         # three strands
    for k in range(60): a, b = [(.0085 * math.cos(2.1 * j + q * .62), .0085 * math.sin(2.1 * j + q * .62), -q * (ROPE + .03) / 60) for q in (k, k + 1.15)]; tube(a, b, .0088, "Rope", 8)
def ring(z, r, thick, turns=1):
    bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, major_radius=r, minor_radius=thick, location=(0, 0, z)); finish(bpy.context.object, "Rope")
for z in (0, .016, .032, .048): ring(-ROPE - .032 - z, .060 + .004 * math.sin(40 * z), .0095)
for tie in (.30, .68): [ring(-ROPE - LONG * tie - d, .196, .0085) for d in (-.008, .008)]
o = join("SM_GT_Sack")
for layer in list(o.data.uv_layers): o.data.uv_layers.remove(layer)
uv = o.data.uv_layers.new(name="UV")
for p in o.data.polygons:
    for i in p.loop_indices: c = o.data.vertices[o.data.loops[i].vertex_index].co; uv.data[i].uv = (math.atan2(c.y, c.x) * .9, c.z * 3)
tri = o.modifiers.new("T", "TRIANGULATE"); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="T")
bpy.ops.export_scene.fbx(filepath=OUT + "/SM_GT_Sack.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False); print("sack", len(o.data.polygons), [round(x, 3) for x in o.dimensions])
