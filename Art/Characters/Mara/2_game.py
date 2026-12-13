"""Turns Mara's sculpted clothes into the game mesh: fewer polygons, seams where they are sewn, weights from her body.
Writes b/game.blend, fbx/outfit.fbx and the few body measurements 4_paint.py needs."""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Elias")]
from cast import *
from gamemesh import *
WHO = globals().get("WHO") or "Mara"                   # Lily's 2_game.py sets this; shoes, chip and ring are only used if they are there
p = Person(); k = p.k; rig = p.rig; bones(rig); skin = whole_skin(p.body, p.head, p.rigs); low = {}; J = list(p.arm); np.savez(f"{WORK}/tex/body.npz", arm=p.arm, chest=p.chest)
with bpy.data.libraries.load(f"{WORK}/b/clothes.blend") as (src, dst): dst.objects = [n for n in src.objects if n in ("Jumper", "Hem", "Collar", "CuffL", "CuffR", "Trousers", "Sock", "ShoeUpper", "ShoeRim", "ShoeSole", "ChipGasket", "ChipShell", "ChipLight", "Ring")]
D = {o.name: o for o in dst.objects}; assert {"Jumper", "Hem", "Collar", "CuffL", "CuffR", "Trousers", "Sock"} <= set(D), sorted(D)
for o in D.values(): bpy.context.collection.objects.link(o)


def number(o, name, v):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", np.broadcast_to(np.asarray(v, dtype=np.float32), len(o.data.vertices)).copy())


def baked(o): o.data.attributes["layer"].data.foreach_set("value", np.ones(len(o.data.polygons), dtype=np.int32))


# ---- one smooth set of hip weights for trousers and jumper, so the jumper always stays outside
t0 = D["Trousers"]; c = coords(t0); Wt = spread(t0, calfonly(skin(c)), 10); hip = smoothstep(.70 * k, .84 * k, c[:, 2]); Wt += (spread(t0, Wt, 70) - Wt) * hip[:, None]
# In front, just under the hip joint, the cloth goes fully with the thigh: when she sits, the hem lies over her lap.
lap = .92 * smoothstep(p.pelvis[2] + .035 * k, p.pelvis[2] - .055 * k, c[:, 2]) * smoothstep(p.pelvis[1] + .05 * k, p.pelvis[1] - .04 * k, c[:, 1]) * smoothstep(p.crotch - .16 * k, p.crotch - .04 * k, c[:, 2]); left = smoothstep(-.05 * k, .05 * k, c[:, 0])
Wt *= (1 - lap)[:, None]; Wt[:, IDX["thigh_l"]] += lap * left; Wt[:, IDX["thigh_r"]] += lap * (1 - left); Wt = spread(t0, Wt, 26); hips = sampler(t0, Wt)
waist = lambda c: smoothstep(p.pelvis[2] + .12 * k, p.pelvis[2] - .01 * k, c[:, 2])

# ---- jumper
ju = D["Jumper"]; high(ju, "Jumper"); bands = [D[n] for n in ("Hem", "Collar", "CuffL", "CuffR")]; reduce(plain(ju), 19000); c = coords(ju)
ARM = [i for i, n in enumerate(NAMES) if n.startswith(("upperarm", "lowerarm", "hand", "wrist", "thumb", "index", "middle", "ring", "pinky"))]
W = move(skin(c), neckish, "spine_05"); arm = spread(ju, W[:, ARM].sum(1)[:, None], 90)[:, 0]; number(ju, "arm", arm - .5); print("GAME armhole", seam(ju, arm - .5))
a = get(ju, "arm"); a[np.abs(a) < 1e-5] = 0; seam(ju, armfield(coords(ju), a, J, .10), a >= 0); a = get(ju, "arm"); a[np.abs(a) < 1e-5] = 0; side = p.arm[0][1] - .008; seam(ju, coords(ju)[:, 1] - side, a <= 0); c = coords(ju); fa = faces(ju, get(ju, "arm"))
panels(ju, [(2 + (s > 0) + 2 * (x > 0)) if a > 0 else int(y > 0) for a, s, x, y in zip(fa, faces(ju, armfield(c, get(ju, "arm"), J, .10)), faces(ju, c[:, 0]), faces(ju, c[:, 1] - side))]); straighten(ju); needles(ju); open_edges(ju, 2)
# Knitwear gives, so arm and body blend widely. Near the neck it follows the skin under it, or the skin would come through.
c = coords(ju); W = spread(ju, skin(c), 22); near = smoothstep(p.neck_c[2] - .10 * k, p.neck_c[2] - .02 * k, c[:, 2]) * (np.abs(c[:, 0]) < .13 * k); W += (skin(c) - W) * near[:, None]; W = spread(ju, W, 3)
f = (waist(c) * (1 - W[:, ARM].sum(1)).clip(0, 1))[:, None]; W = W * (1 - f) + hips(c) * f
W /= W.sum(1, keepdims=True).clip(1e-6); atju = sampler(ju, W); baked(ju); number(ju, "part", 0)
WB = {}
for b in bands:                                          # a line round the middle of each band carries the ribs' spacing
    M, n = b["ring"]; plain(b); mark(b, lambda e: all(v // n == 4 for v in e.vertices), 3); mark(b, lambda e: all(v % n == 0 for v in e.vertices), 0, True); q = coords(b).reshape(M, n, 3)
    w = atju(q[:4].mean(0)).astype(np.float32); R = w.copy()
    for _ in range(4): R = (np.roll(R, 1, 0) + 2 * R + np.roll(R, -1, 0)) / 4
    WB[b.name] = atju(coords(b)) if b.name.startswith("Hem") else np.tile(R, (M, 1)); number(b, "part", 1)      # the hem moves exactly as the cloth it is sewn to
unwrap([ju, *bands]); give(ju, W); [give(b, WB[b.name]) for b in bands]; ju.data.attributes.remove(ju.data.attributes["arm"]); low["Jumper"] = joined([ju, *bands], "Jumper"); pack(low["Jumper"], 4096)

# ---- trousers: what the jumper always covers is left out
tr = D["Trousers"]; high(tr, "Trousers"); reduce(plain(tr), 13000); c = coords(tr); seam(tr, c[:, 0], c[:, 2] > p.crotch - .06 * k); seam(tr, legfield(coords(tr))); c = coords(tr)
panels(tr, [(x > 0) + 2 * (y > 0) for x, y in zip(faces(tr, c[:, 0]), faces(tr, legfield(c)))]); needles(tr); open_edges(tr, 2)
bm = bmesh.new(); bm.from_mesh(tr.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > p.pelvis[2] + .035 * k], context="FACES"); bm.to_mesh(tr.data); bm.free()
baked(tr); unwrap([tr]); give(tr, hips(coords(tr))); low["Trousers"] = joined([tr], "Trousers"); pack(tr, 2048)

# ---- house shoe and sock: the left one is laid out, the right one is its mirror image
F, B0 = p.leg[2], p.leg[3]; feet = []
for i, (n, tris) in enumerate((("ShoeUpper", 3600), ("ShoeRim", 0), ("ShoeSole", 0), ("Sock", 2600))):
    if n not in D: continue
    o = D[n]; plain(o)
    if n in ("ShoeUpper", "Sock"): high(o, n); reduce(o, tris); c = coords(o); mid = np.interp(c[:, 1], [B0[1], F[1]], [B0[0], F[0]]); seam(o, c[:, 0] - mid); c = coords(o); panels(o, [int(x > 0) for x in faces(o, c[:, 0] - np.interp(c[:, 1], [B0[1], F[1]], [B0[0], F[0]]))]); needles(o); open_edges(o, 2); baked(o)
    else: o["smart"] = 1
    c = coords(o); ball = smoothstep(B0[1] + .028 * k, B0[1] - .018 * k, c[:, 1]); calf = smoothstep(F[2] + .01, F[2] + .09 * k, c[:, 2]) * (1 - ball); W = np.zeros((len(c), len(NAMES)), dtype=np.float32); W[:, IDX["ball_l"]], W[:, IDX["calf_l"]], W[:, IDX["foot_l"]] = ball, calf, 1 - ball - calf; give(o, W); number(o, "part", i); feet.append(o)
unwrap(feet); low["Feet"] = joined(feet, "Feet"); pack(low["Feet"], 2048)

# ---- chip and ring
hard = []
for n, v, b in (("ChipGasket", 0, "head"), ("ChipShell", 1, "head"), ("ChipLight", 2, "head"), ("Ring", 3, "ring_01_l")):
    if n not in D: continue
    o = D[n]; plain(o); o["smart"] = 1; give(o, only(b, len(o.data.vertices))); number(o, "part", v); hard.append(o)
if hard: unwrap(hard); low["Hardware"] = joined(hard, "Hardware"); pack(low["Hardware"], 512)

total = 0
for n, o in low.items():
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new(f"M_{WHO}_{n}"))
    for q in o.data.polygons: q.use_smooth = True; q.material_index = 0
    o.data.update(); o.data.calc_loop_triangles(); total += len(o.data.loop_triangles) * (2 if n == "Feet" else 1); active(o)
    if n in ("Hardware", "Feet"): bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
print("GAME total triangles", total); bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/game.blend")

# ---- export on her own skeleton
R = dup(low["Feet"], "FeetR"); c = coords(R); c[:, 0] *= -1; set_coords(R, c); R.data.flip_normals()
for g in R.vertex_groups: g.name = g.name[:-2] + "_r"
copies = [dup(o, o.name + "_x") for o in [*low.values(), R]]
for o in copies:
    for a in [a.name for a in o.data.attributes if a.name in ("kind", "panel", "layer", "part")]: o.data.attributes.remove(o.data.attributes[a])
out = joined(copies, f"SKM_{WHO}_Outfit"); out.data.uv_layers[0].name = "UVMap"; none = sum(sum(q.weight for q in v.groups) < .9 for v in out.data.vertices); print("GAME points without weights", none, "materials", [m.name for m in out.data.materials]); assert not none
out.data.transform(rig.matrix_world.inverted()); out.parent = rig; m = out.modifiers.new("Armature", "ARMATURE"); m.object = rig
for o in bpy.context.selected_objects: o.select_set(False)
out.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=f"{WORK}/fbx/outfit.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, use_armature_deform_only=False, armature_nodetype="NULL", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
