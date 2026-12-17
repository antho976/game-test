"""blender -b --factory-startup -P Art/Weapons/gun_parts.py -- Saved/AnimFbx/gun          the pistol
blender -b --factory-startup -P Art/Weapons/gun_parts.py -- Saved/AnimFbx/rifle rifle  the rifle (and the same with knife)
The pistol taken apart into what moves by itself, for hands that have to close on it: parts.npz (cm, x along the barrel, y to its left, z up) and, for each way
it can stand, how far every point around it is from its surface (field.npz, 2 mm apart)."""
import sys, os
import numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_weapons.py")).read().split("\nmade = [")[0]
src = src.replace('prism([(0.020, 0.034), (0.027', 'if part in ("all", "trigger"): prism([(0.020, 0.034), (0.027').replace('prism([(-0.052, 0.054), (-0.046', 'if part in ("all", "hammer"): prism([(-0.052, 0.054), (-0.046').replace('"mag": "SM_GT_PistolMag"}[part]', '"mag": "SM_GT_PistolMag"}.get(part, part)')
exec(compile(src, "build_weapons", "exec"))
from mathutils.bvhtree import BVHTree
RIFLE, KNIFE = sys.argv[-1] == "rifle", sys.argv[-1] == "knife"
for one in ("rifle",) * RIFLE + ("blade",) * KNIFE: exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), one + ".py")).read(), one, "exec"))


def alone(which):      # the two small parts sit inside the frame's block in the builder
    if which == "trigger": prism([(0.020, 0.034), (0.027, 0.034), (0.026, 0.024), (0.030, 0.012), (0.026, 0.011), (0.020, 0.022)], 0.008, "Steel", 0.0012)
    if which == "hammer": prism([(-0.052, 0.054), (-0.046, 0.054), (-0.048, 0.070), (-0.056, 0.074), (-0.059, 0.070)], 0.007, "Steel", 0.001)
    return join(which)


def pieces(o):
    """Every closed piece by itself: a point is inside the gun when it is inside any of them."""
    me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) * 100; f = np.array([t.vertices[:] for t in me.loop_triangles]); p = np.arange(len(v))
    def top(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for a, b, c in f: x, y, z = top(a), top(b), top(c); p[y] = x; p[z] = x
    r = np.array([top(a) for a in range(len(v))])[f[:, 0]]; m = np.array([t.material_index for t in me.loop_triangles]); return v, f, m, [f[r == k] for k in np.unique(r)]


out = {}; solid = {}
for n in ("frame", "bolt", "mag", "trigger") if RIFLE else ("blade", "grip") if KNIFE else ("frame", "slide", "mag", "trigger", "hammer"):
    o = rifle(n) if RIFLE else blade(n) if KNIFE else pistol(n) if n in ("frame", "slide", "mag") else alone(n); v, f, m, ps = pieces(o); out |= {n + "/v": v.astype(np.float32), n + "/f": f, n + "/m": m, n + "/mats": np.array([s.name for s in o.data.materials])}; solid[n] = (v, ps); print(n, v.min(0).round(2), v.max(0).round(2), len(f), "triangles", len(ps), "pieces")
np.savez_compressed(OUT + "/parts.npz", **out)
for n in ("frame", "bolt", "mag", "trigger") if RIFLE else ("blade", "grip") if KNIFE else ("frame", "trigger", "hammer"):      # the slide and the magazine are in the game already
    o = bpy.data.objects["SM_GT_Rifle" + n.title() if RIFLE else "SM_GT_Knife" + n.title() if KNIFE else n if n != "frame" else "SM_GT_PistolFrame"]; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; tri = o.modifiers.new("Triangles", "TRIANGULATE"); tri.keep_custom_normals = True; bpy.ops.object.modifier_apply(modifier="Triangles"); bpy.ops.export_scene.fbx(filepath=f"{OUT}/SM_GT_{'Rifle' if RIFLE else 'Knife' if KNIFE else 'View'}{n.title()}.fbx", use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False)
lo, hi, step = np.array([-11, -5, -7.] if KNIFE else [-11, -6, -17.] if RIFLE else [-11, -5, -11.]), np.array([13, 5, 7.] if KNIFE else [37, 8, 17.] if RIFLE else [17, 5, 12.]), .2; n = np.round((hi - lo) / step).astype(int) + 1; g = np.stack(np.meshgrid(*[lo[k] + step * np.arange(n[k]) for k in range(3)], indexing="ij"), -1).reshape(-1, 3); fields = dict(lo=lo, step=step)
def field(name):
    best = np.full(len(g), 99.); v, ps = solid[name]
    for f in ps:
        a, b = v[f].reshape(-1, 3).min(0), v[f].reshape(-1, 3).max(0); away = np.linalg.norm(np.maximum(np.maximum(a - g, g - b), 0), axis=1); ids = np.flatnonzero(away < np.minimum(best, 4.)); t = BVHTree.FromPolygons([tuple(x) for x in v], [tuple(x) for x in f])
        for i in ids:
            q, nr, _, d = t.find_nearest(tuple(g[i])); s = -d if (g[i] - np.array(q)) @ np.array(nr) < 0 and (g[i] >= a).all() and (g[i] <= b).all() else d
            if s < best[i]: best[i] = s
    return best.reshape(n).astype(np.float32)
for k in solid: fields[k] = field(k); print("field", k, (fields[k] < 0).mean().round(4))
np.savez_compressed(OUT + "/field.npz", **fields)
