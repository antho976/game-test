"""Turns the sculpted clothes into the game mesh: fewer polygons, UV seams where a tailor would sew, weights from his body.
Writes b/game.blend (low and high pieces) and fbx/outfit.fbx."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from gamemesh import *
reset(); body, head, rigs = import_body(); rig = [r for r in rigs if "ring_01_l" in r.data.bones][0]
with bpy.data.libraries.load(f"{WORK}/b/details.blend") as (src, dst): dst.objects = [n for n in src.objects if n not in ("Body", "Head", "Jacket") and not n.startswith(("SKM_", "root"))]
D = {o.name: o for o in dst.objects}
for o in D.values(): bpy.context.collection.objects.link(o)
BOOT = load("boots", "BootUpper", "BootWelt", "BootMidsole", "BootOutsole", "BootTread", "BootEyelets", "BootLaces")
bone = lambda n: np.array(rig.matrix_world @ rig.data.bones[n].head_local)
bones(rig)


# ---- his body's weights
skin = whole_skin(body, head, rigs)

HARD = [(n, o, o["kind"]) for n, o in D.items() if o.get("kind") in ("metal", "chip", "led", "gold")]

# ---- hips: trousers and jacket take their weights from one shared, smooth field, so the outer layer always stays outside
t0 = D["Trousers"]; c = coords(t0); Wt = spread(t0, calfonly(skin(c)), 10); hip = smoothstep(.70, .84, c[:, 2]); Wt = Wt + (spread(t0, Wt, 70) - Wt) * hip[:, None]; hips = sampler(t0, Wt)

# ---- jacket
J = [bone("upperarm_l"), bone("lowerarm_l"), bone("hand_l")]
jk = D["JacketSheet"]; high(jk, "Jacket"); reduce(plain(jk), 21000); c = coords(jk); Wj = move(skin(c), neckish, "spine_05")
arm = Wj[:, [i for i, n in enumerate(NAMES) if n.endswith(("_l", "_r")) and n.startswith(("upperarm", "lowerarm", "hand", "wrist", "thumb", "index", "middle", "ring", "pinky"))]].sum(1)
arm = spread(jk, arm[:, None], 12)[:, 0]; jk.data.attributes.new("arm", "FLOAT", "POINT").data.foreach_set("value", arm - .5); print("GAME armhole", seam(jk, arm - .5))
a = get(jk, "arm"); a[np.abs(a) < 1e-5] = 0; print("GAME sleeve seams", seam(jk, armfield(coords(jk), a, J), a >= 0)); a = get(jk, "arm"); a[np.abs(a) < 1e-5] = 0
print("GAME side seams", seam(jk, coords(jk)[:, 1] - .012, a <= 0))
c = coords(jk); fa, fs, fx, fy = faces(jk, get(jk, "arm")), faces(jk, armfield(c, get(jk, "arm"), J)), faces(jk, c[:, 0]), faces(jk, c[:, 1] - .012); panels(jk, [(3 + (s > 0) + 2 * (x > 0)) if a > 0 else (0 if y > 0 else 1 + (x > 0)) for a, s, x, y in zip(fa, fs, fx, fy)]); straighten(jk); needles(jk); open_edges(jk, 2)
c = coords(jk); Wj = spread(jk, move(skin(c), neckish, "spine_05"), 10); ARM = [i for i, n in enumerate(NAMES) if n.startswith(("upperarm", "lowerarm", "hand", "wrist"))]
# Arm or body, with little in between: a wide blend stretches into a wing when the arm goes up. Only the back of the
# shoulder stays soft, because the aiming camera looks right at it.
A = Wj[:, ARM].sum(1); back = smoothstep(.00, .05, c[:, 1]); B = smoothstep(.16, .84, A) * (1 - back) + A * back; rest = np.delete(np.arange(len(NAMES)), ARM); Wj[:, ARM] *= (B / A.clip(1e-5))[:, None]; Wj[:, rest] *= ((1 - B) / (1 - A).clip(1e-5))[:, None]; empty = Wj.sum(1) < .5; Wj[empty] = move(skin(c[empty]), neckish, "spine_05"); Wj = spread(jk, Wj, 3); Wj = spread(jk, Wj, 24, back)
k = (smoothstep(1.10, .97, c[:, 2]) * (1 - Wj[:, ARM].sum(1)).clip(0, 1) * (np.abs(c[:, 0]) < .30))[:, None]; Wj = Wj * (1 - k) + hips(c) * k
Wj /= Wj.sum(1, keepdims=True).clip(1e-6); print('GAME loose points', int((Wj.sum(1) < .5).sum()), 'not numbers', int(np.isnan(Wj).any(1).sum())); atjk = sampler(jk, Wj); jk["w"] = 0; WEIGHT = {"JacketSheet": Wj}
cloth = [jk]
for n, o in D.items():
    if o.get("kind") != "cloth": continue
    if n == "Collar": high(o, "Collar"); reduce(plain(o), 5200); sharp(o, 50, 2)
    else: plain(o)
    if "grid" in o:
        nu, nv = o["grid"]; N = nu * nv; border = lambda i: i < N and (i % nu in (0, nu - 1) or i // nu in (0, nv - 1)); mark(o, lambda e: all(border(i) for i in e.vertices) and (e.vertices[0] // nu == e.vertices[1] // nu or e.vertices[0] % nu == e.vertices[1] % nu), 2)
        k = len(o.data.vertices); corner = {0, nu - 1, N - 1, N - nu}; mark(o, lambda e: len(corner & set(e.vertices)) == 1 and max(e.vertices) >= N, 0, True)
    elif n.startswith("Cuff"): mark(o, lambda e: all(i // 56 in (2,) for i in e.vertices) or all(i // 56 == 5 for i in e.vertices), 2); mark(o, lambda e: all(i % 56 == 0 for i in e.vertices), 0, True)
    elif n == "Placket": sharp(o, 50, 2)
    elif n.startswith("ZipTape"): sharp(o, 50)
    WEIGHT[o.name] = atjk(coords(o)); cloth.append(o)
unwrap(cloth)
for o in (jk, D["Collar"]): o.data.attributes["layer"].data.foreach_set("value", np.ones(len(o.data.polygons), dtype=np.int32))
for o in cloth: give(o, WEIGHT[o.name])
sheet = dup(jk, "JacketEdges"); low = {}

# The inside of the jacket shows only near its open edges: give those a second layer and leave the rest open.
jk.data.attributes.remove(jk.data.attributes["arm"]); nf = len(jk.data.polygons); m = jk.modifiers.new("s", "SOLIDIFY"); m.thickness = .0022; m.offset = -1; m.use_rim = True; apply(jk)
bm = bmesh.new(); bm.from_mesh(jk.data); bm.faces.ensure_lookup_table(); from mathutils.kdtree import KDTree
sb = bmesh.new(); sb.from_mesh(sheet.data); E = [(e.verts[0].co + e.verts[1].co) / 2 for e in sb.edges if e.is_boundary]; sb.free(); kd = KDTree(len(E)); [kd.insert(p, i) for i, p in enumerate(E)]; kd.balance()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if nf <= f.index < 2 * nf and kd.find(f.calc_center_median())[2] > .085], context="FACES"); K = bm.edges.layers.int["kind"]; Y = bm.faces.layers.int["layer"]
for f in bm.faces:
    if f.index >= nf:
        f[Y] = 2
        for e in f.edges:
            if all(g.index >= nf for g in e.link_faces): e[K] = 0
bm.to_mesh(jk.data); bm.free(); low["Jacket"] = joined(cloth, "Jacket"); pack(low["Jacket"], 4096)

# ---- trousers
tr = D["Trousers"]; high(tr, "Trousers"); reduce(plain(tr), 17000); c = coords(tr)
seam(tr, c[:, 0], c[:, 2] > .70); seam(tr, legfield(coords(tr))); c = coords(tr); panels(tr, [(x > 0) + 2 * (y > 0) for x, y in zip(faces(tr, c[:, 0]), faces(tr, legfield(c)))]); needles(tr); open_edges(tr, 2)

# What the jacket always covers is left out; the front stays because the jacket hangs open there.
bm = bmesh.new(); bm.from_mesh(tr.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > .925 and not (f.calc_center_median().y < -.03 and abs(f.calc_center_median().x) < .085)], context="FACES"); bm.to_mesh(tr.data); bm.free()
tr.data.attributes["layer"].data.foreach_set("value", np.ones(len(tr.data.polygons), dtype=np.int32)); unwrap([tr]); give(tr, hips(coords(tr))); low["Trousers"] = joined([tr], "Trousers"); pack(tr, 4096)

# ---- shirt: only what shows in the jacket opening
sh = D["Shirt"]; high(sh, "Shirt"); bm = bmesh.new(); bm.from_mesh(plain(sh).data)
def hidden(p):
    x, v, h = neck_space(np.array(p))
    if v > .02 and h < -.012: return True               # behind the neck the jacket always covers it
    return not ((abs(p.x) < .125 and p.y < .0) or (math.hypot(x / .096, v / .100) < 1.35 and p.z > 1.42))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if hidden(f.calc_center_median())], context="FACES"); bm.to_mesh(sh.data); bm.free(); biggest(sh); reduce(sh, 6500); seam(sh, coords(sh)[:, 1] - .012); panels(sh, [int(y > 0) for y in faces(sh, coords(sh)[:, 1] - .012)]); open_edges(sh, 2)
sh.data.attributes["layer"].data.foreach_set("value", np.ones(len(sh.data.polygons), dtype=np.int32)); unwrap([sh]); c = coords(sh); k = smoothstep(1.40, 1.30, c[:, 2])[:, None]; give(sh, spread(sh, spread(sh, move(skin(c), neckish, "spine_05"), 8) * (1 - k) + atjk(c) * k, 6)); low["Shirt"] = joined([sh], "Shirt"); pack(sh, 2048)

# ---- boots: one is unwrapped, the other is its mirror image
up = BOOT[0]; h = high(up, "BootUpper", 0); cu = coords(up); lowpart = cu[cu[:, 2] < .05]; mid_ = (lowpart.min(0) + lowpart.max(0)) / 2
for o in BOOT[1:5]:                                      # the sole follows the upper closely instead of standing out like a tray
    q = coords(o); span = (q.max(0) - q.min(0)) / 2; goal = (lowpart.max(0) - lowpart.min(0)) / 2 + (.0065 if o.name == "BootWelt" else .0050); k = np.minimum(1, goal / span); q[:, :2] = mid_[:2] + (q[:, :2] - (q.max(0) + q.min(0))[:2] / 2) * k[:2]; print("GAME sole", o.name, k[:2]); set_coords(o, q)
bl = {"BootUpper": 9000, "BootLaces": 5200, "BootEyelets": 1700, "BootTread": 4200}; F0, B0, C0 = bone("foot_l"), bone("ball_l"), bone("calf_l")
for o in BOOT:
    n = o.name
    if n == "BootLaces": high(o, n)
    plain(o); o["part"] = n
    if n in bl: reduce(o, bl[n])
    if n == "BootUpper":
        c = coords(o); mid = np.median(c[:, 0]); back = np.interp(c[:, 2], [.02, .30], [.0, .0]); print("GAME boot", c.min(0), c.max(0), "ankle", F0, "ball", B0); half = lambda c: c[:, 0] - np.interp(c[:, 1], [B0[1] - .08, B0[1], F0[1] + .06], [B0[0] + .004, B0[0], F0[0]]); seam(o, half(c)); panels(o, [int(x > 0) for x in faces(o, half(coords(o)))]); needles(o); open_edges(o, 0)
    else: o["smart"] = 1
    c = coords(o); z = c[:, 2]; ball = smoothstep(B0[1] + .030, B0[1] - .020, c[:, 1]) * smoothstep(.16, .10, z); calf = smoothstep(F0[2] + .01, F0[2] + .10, z) * (1 - ball)
    W = np.zeros((len(c), len(NAMES)), dtype=np.float32); W[:, IDX["ball_l"]] = ball; W[:, IDX["calf_l"]] = calf; W[:, IDX["foot_l"]] = 1 - ball - calf; give(o, W)
    a = o.data.attributes.new("part", "FLOAT", "POINT"); a.data.foreach_set("value", np.full(len(c), float([x.name for x in BOOT].index(n)), dtype=np.float32))
for o in BOOT:
    if o.name in ("BootUpper", "BootLaces"): o.data.attributes["layer"].data.foreach_set("value", np.ones(len(o.data.polygons), dtype=np.int32))
unwrap(BOOT); b = low["Boots"] = joined(BOOT, "Boots"); pack(b, 2048)

# ---- buttons, zip, chip, ring
hw_ = []
for n, o, k in HARD:
    plain(o); o["smart"] = 1; c = coords(o)
    if k in ("chip", "led"): W = only("head", len(c))
    elif k == "gold": W = only("ring_01_l", len(c))
    elif n == "ZipTeeth": W = np.repeat(atjk(c.reshape(-1, 8, 3).mean(1)), 8, 0)
    else: W = np.repeat(atjk(c.mean(0)[None]), len(c), 0)
    give(o, W); a = o.data.attributes.new("part", "FLOAT", "POINT"); a.data.foreach_set("value", np.full(len(c), {"metal": 0., "chip": 1., "led": 2., "gold": 3.}[k] + (.5 if n == "ZipTeeth" else 0) + (.25 if n == "ChipPlate" else 0), dtype=np.float32)); hw_.append(o)
teeth = [o for o in hw_ if o.name == "ZipTeeth"][0]; rest = [o for o in hw_ if o is not teeth]; unwrap(rest); h = joined(rest, "Hardware"); pack(h, 1024)
uv = np.empty(len(h.data.loops) * 2, dtype=np.float32); h.data.uv_layers[0].data.foreach_get("uv", uv); h.data.uv_layers[0].data.foreach_set("uv", uv * .95)
teeth.data.uv_layers.new(name=h.data.uv_layers[0].name); n = len(teeth.data.loops); teeth.data.uv_layers[0].data.foreach_set("uv", (np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (n // 4, 1)) * .025 + .965).astype(np.float32).ravel())      # every tooth shares one patch
low["Hardware"] = joined([h, teeth], "Hardware")

total = 0
for n, o in low.items():
    m = bpy.data.materials.new("M_Elias_" + n); o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    o.data.update(); o.data.calc_loop_triangles(); total += len(o.data.loop_triangles) * (2 if n == "Boots" else 1); active(o)
    if n in ("Hardware", "Boots"): bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
print("GAME total triangles", total)
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/game.blend")

# ---- export on his own skeleton
R = dup(low["Boots"], "BootsR"); c = coords(R); c[:, 0] *= -1; set_coords(R, c); R.data.flip_normals()
for g in R.vertex_groups: g.name = g.name[:-2] + "_r"
parts = [low[n] for n in ("Jacket", "Trousers", "Shirt", "Hardware", "Boots")] + [R]; copies = [dup(o, o.name + "_x") for o in parts]
for o in copies:
    for a in [a.name for a in o.data.attributes if a.name in ("kind", "panel", "layer", "part", "arm")]: o.data.attributes.remove(o.data.attributes[a])
out = joined(copies, "SKM_Elias_Outfit"); out.data.uv_layers[0].name = "UVMap"; none = sum(sum(q.weight for q in v.groups) < .9 for v in out.data.vertices); print("GAME points without weights", none); assert not none; print("GAME materials", [m.name for m in out.data.materials], "bones", len(out.vertex_groups))
out.data.transform(rig.matrix_world.inverted()); out.parent = rig; m = out.modifiers.new("Armature", "ARMATURE"); m.object = rig
for o in bpy.context.selected_objects: o.select_set(False)
out.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=f"{WORK}/fbx/outfit.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, use_armature_deform_only=False, armature_nodetype="NULL", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE")
bpy.ops.wm.save_as_mainfile(filepath=f"{WORK}/b/export.blend")
