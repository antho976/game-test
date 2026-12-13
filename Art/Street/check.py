"""Is the way clear? Lists everything that reaches into the 1.6 m wide path between 0.15 and 2.1 m above the road, and what leaves the ground.
  blender -b --factory-startup -P Art/Street/check.py"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); bpy.ops.wm.read_factory_settings(use_empty=True)
import street_kit, ground
LIB = HERE + "/../../Saved/StreetShots/lib/"; V = {}; tot = 0
for p in json.load(open(HERE + "/../../Saved/StreetFbx/room.json")):
    n = p["mesh"]
    if not n: continue
    if n not in V:
        with bpy.data.libraries.load(LIB + n + ".blend") as (a, b): b.objects = list(a.objects)
        o = b.objects[0]; v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); V[n] = (v.reshape(-1, 3), o["tris"])
    v, t = V[n]; tot += t; r = [math.radians(x) for x in p["rot"]]; M = np.array(Matrix.Translation(p["at"]) @ Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[0], 4, "X") @ Matrix.Scale(p.get("scale", 1), 4)); w = v @ M[:3, :3].T + M[:3, 3]
    s = w[(w[:, 0] > 12.3) & (w[:, 0] < 80) & (w[:, 2] > 2.3) & (w[:, 2] < 4.6)]
    if len(s) and n[9:13] not in ("Road", "Wire"):
        d = ground.to_path(s); h = s[:, 2] - ground.ground(s); m = (d < .8) & (h > .15) & (h < 2.1)
        if m.any(): q = s[m]; print("IN THE WAY", n, p["at"], int(m.sum()), "reaches", round(float(.8 - d[m].min()), 2), "m in at", q[d[m].argmin()].round(2))
    if any(k in n for k in ("Car", "Bus", "Truck", "Case", "Shoes", "Barricade", "Slab", "Traffic")): lo = w[w[:, 2].argmin()]; g = float(ground.ground([lo])[0]) if ground.KR < lo[1] < ground.KL else float(ground.pave_z([lo])[0]); abs(lo[2] - g) > .12 and print("height", n, p["at"], "lowest", round(float(lo[2] - g), 2))
print("triangles placed", tot, "unique", sum(t for _, t in V.values()), "meshes", len(V)); print("\n".join(f"{n} {t}" for n, (_, t) in sorted(V.items())) if "list" in sys.argv else "")
