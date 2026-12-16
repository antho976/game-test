"""blender -b --python Art/Animation/giant_body.py      grows the giant's body round his bones (giant.py) out of muscle shapes, weights it, and saves
Saved/AnimFbx/giant/giant.fbx, body.npz and two pictures. x is his left, y behind him, z up, centimetres."""
import bpy, json, math, os, sys
import numpy as np
import openvdb as vdb

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "Saved/AnimFbx/giant"); VOX = 1.6
B = {b["name"]: b for b in json.load(open(OUT + "/bones.json"))["bones"]}; J = {k: np.array(v["at"], float) for k, v in B.items()}
V = lambda *a: np.array(a, float); L = []          # (kind, bone, data, blend)


def cap(bone, a, b, ra, rb, k=7): L.append(("cap", bone, (np.array(a, float), np.array(b, float), ra, rb), k))
def egg(bone, c, r, k=9, rot=(0, 0, 0)):
    x, y, z = np.radians(rot); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    L.append(("egg", bone, (np.array(c, float), np.array(r, float), V(0, 0, 1)[:, None] * 0 + np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])), k))


pel, s1, s2, s3, s4, s5, nk, hd = (J[n] for n in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "head"))
# ---- trunk: a barrel of a chest on a hanging belly
egg("pelvis", pel + V(0, 4, 2), (43, 34, 30)); egg("spine_01", s1 + V(0, -10, 2), (45, 41, 30), 14); egg("spine_02", s2 + V(0, -13, 2), (47, 45, 32), 14); egg("spine_03", s3 + V(0, -7, 6), (51, 43, 34), 14)
egg("spine_04", s4 + V(0, 2, 4), (58, 43, 36), 14); egg("spine_05", s5 + V(0, 6, 6), (62, 41, 34), 14); egg("spine_05", s5 + V(0, 24, 24), (50, 28, 26), 14)      # the hump
cap("neck_01", s5 + V(0, 2, 12), hd + V(0, 6, 4), 31, 21, 10)
for q in (-1, 1):
    S = lambda *a: V(a[0] * q, *a[1:]); s = "l" if q > 0 else "r"; j = lambda n: J[f"{n}_{s}"]
    egg("spine_05", s5 + S(27, -29, 0), (29, 17, 22), 7, (12, 0, 14 * q)); egg("spine_04", s4 + S(38, 18, 6), (25, 22, 36), 9, (0, 10 * q, 0)); egg("spine_03", s3 + S(42, 2, 2), (15, 27, 24), 9)
    egg("clavicle_" + s, s5 + S(40, 12, 28), (34, 24, 19), 9, (0, 24 * q, 0)); egg("pelvis", pel + S(22, 25, -8), (24, 21, 24), 9)
    # ---- arm: short thick upper arm, heavier forearm, shovel of a hand
    up, lo, ha = j("upperarm"), j("lowerarm"), j("hand"); d = lo - up; f = ha - lo; side = np.cross(d / np.linalg.norm(d), V(0, 1, 0)); w = J["upperarm_" + s]
    egg("upperarm_" + s, up + d * .1 + S(5, 0, 5), (30, 31, 33), 9, (0, -30 * q, 0)); cap("upperarm_" + s, up, lo, 27, 20); cap("upperarm_" + s, up + d * .35 + V(0, -11, 0), up + d * .78 + V(0, -10, 0), 14, 12, 6); cap("upperarm_" + s, up + d * .3 + V(0, 12, 2), up + d * .8 + V(0, 10, 2), 15, 11, 6)
    cap("lowerarm_" + s, lo, ha, 24, 18); egg("lowerarm_" + s, lo + V(0, 7, 0), (15, 14, 15), 6); cap("lowerarm_" + s, lo + f * .12 + S(8, 4, 2), lo + f * .6 + S(5, 2, 0), 20, 15, 6); cap("lowerarm_" + s, lo + f * .15 + S(-6, -6, 0), lo + f * .55 + S(-3, -3, 0), 18, 13, 6)
    for n, rad in (("thumb", 9.5), ("index", 9), ("middle", 9.2), ("ring", 8.6), ("pinky", 7.6)):
        a, b, c = (J[f"{n}_0{m}_{s}"] for m in (1, 2, 3)); tip = c + (c - b) * 1.05; cap("hand_" + s, ha + (a - ha) * .2, a, 15 if n != "thumb" else 13, rad + 1.6, 5)
        for m, (x, y, r0, r1) in enumerate(((a, b, rad + .9, rad), (b, c, rad + .3, rad - .6), (c, tip, rad, rad - 2))): cap(f"{n}_0{m + 1}_{s}", x, y, r0, r1, 2.2)
    # ---- leg: short and thick, a flat wide foot
    th, ca, fo, ba = j("thigh"), j("calf"), j("foot"), j("ball"); cap("thigh_" + s, th + V(0, 2, 2), ca, 33, 21, 10); cap("thigh_" + s, th + S(8, -12, -12), ca + S(2, -9, 16), 20, 13, 8); cap("thigh_" + s, th + S(2, 14, -18), ca + S(0, 8, 18), 19, 13, 8); egg("calf_" + s, ca + V(0, -9, 1), (14, 11, 14), 6)
    cap("calf_" + s, ca, fo, 20, 15, 8); egg("calf_" + s, ca + (fo - ca) * .33 + S(0, 11, 0), (17, 15, 26), 8); cap("foot_" + s, fo + V(0, 4, -3), fo * V(1, 1, 0) + V(0, 12, 10), 15, 12, 7); cap("foot_" + s, fo + V(0, -6, -2), ba + V(0, 0, 12), 15, 12.5, 8)
    for t, (x, ln, rad) in enumerate(((-15, 20, 9), (-3, 18, 7.5), (8, 14, 7), (17, 9, 6.2))): cap("ball_" + s, ba + S(x * .8, 2, 10), ba + S(x * 1.1, -ln, rad - .5 + 2), 10, rad, 3.5); cap("foot_" + s, fo + S(0, -8, -6), ba + S(x * .8, 2, 10), 12, 10, 6)
    # ---- face: low skull, a shelf of a brow, cheekbones, a jaw that sticks out, tusks
    egg("head", hd + S(10, -27, 13), (11, 7, 5), 2.5, (14, 6 * q, 24 * q)); egg("head", hd + S(16, -19, 1), (8, 8, 6), 3.5, (0, -18 * q, 0)); cap("head", hd + S(20, 2, 3), hd + S(33, 14, 8), 6, 1.6, 3)
    egg("head", hd + S(13, -16, -15), (9, 13, 9), 5); cap("head", hd + S(9.5, -36, -17), hd + S(11.5, -42, -7), 4.2, 3.2, 2); cap("head", hd + S(11.5, -42, -7), hd + S(12.5, -42, 5), 3.2, 1.0, 1)
    cap("neck_01", s5 + S(22, 8, 22), hd + S(12, 8, 2), 15, 9, 8); cap("spine_05", s5 + S(6, -30, 14), s5 + S(40, -18, 24), 8, 9, 5)
egg("head", hd + V(0, 2, 11), (21, 25, 17), 7); egg("head", hd + V(0, -26, 13), (17, 8, 5), 3); egg("head", hd + V(0, -20, -11), (19, 19, 11), 5); egg("head", hd + V(0, -36, -17), (14, 8, 6.5), 4); cap("head", hd + V(0, -28, 9), hd + V(0, -35, 1), 4, 6.5, 2.5)
for q in (-1, 1): egg("head", hd + V(5 * q, -33, 0), (4.5, 4.5, 3.5), 2)
CUT = [("egg", hd + V(q * 9, -32, 7), V(5.5, 6, 3.2), 1.5) for q in (-1, 1)] + [("egg", hd + V(0, -42, -9), V(7.5, 12, 2), 1.2), ("egg", hd + V(-3.4, -40, -1.5), V(1.8, 3, 1.5), 1), ("egg", hd + V(3.4, -40, -1.5), V(1.8, 3, 1.5), 1)]      # sockets and mouth


def dist(kind, d, p):
    if kind == "cap":
        a, b, ra, rb = d; ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-6), 0, 1); return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    c, r, M = d; q = (p - c) @ M; k = np.linalg.norm(q / r, axis=-1); g = np.linalg.norm(q / (r * r), axis=-1); return k * (k - 1) / np.maximum(g, 1e-6)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


lo, hi = V(min(v[0] for v in J.values()) - 45, -150, -6), V(max(v[0] for v in J.values()) + 45, 110, 430); n = np.ceil((hi - lo) / VOX).astype(int); D = np.full(n, 60., np.float32); axes = [lo[i] + VOX * np.arange(n[i]) for i in range(3)]
for kind, bone, d, k in L:
    c = np.array([d[0] - d[2], d[1] - d[3], d[0] + d[2], d[1] + d[3]]) if kind == "cap" else np.array([d[0] - d[1].max(), d[0] + d[1].max()]); a = np.maximum(((c.min(0) - 26 - lo) / VOX).astype(int), 0); b = np.minimum(((c.max(0) + 26 - lo) / VOX).astype(int) + 1, n)
    s = tuple(slice(x, y) for x, y in zip(a, b)); p = np.stack(np.meshgrid(*[axes[i][s[i]] for i in range(3)], indexing="ij"), -1).astype(np.float32); D[s] = smin(D[s], dist(kind, d, p), k)
P_ = np.stack(np.meshgrid(*axes, indexing="ij"), -1).astype(np.float32)
for _, c, r, k in CUT: D = -smin(-D, dist("egg", (c, r, np.eye(3)), P_), k)
w = lambda f, a: np.sin(P_[..., 0] * f + a) * np.sin(P_[..., 1] * f * 1.13 + a * 2) * np.sin(P_[..., 2] * f * .91 + a * 3); D += .9 * w(.11, 1.3) + .45 * w(.23, 4.1) + .22 * w(.51, 2.2)      # nothing on a body is smooth
D = np.maximum(D, -(P_[..., 2] - .2)); g = vdb.FloatGrid(60.); g.copyFromArray(D.astype(np.float32)); pts, quads = g.convertToQuads(0.); pts = pts * VOX + lo; print("points", len(pts), "quads", len(quads))

me = bpy.data.meshes.new("Giant"); me.from_pydata(pts.tolist(), [], quads[:, ::-1].tolist()); ob = bpy.data.objects.new("Giant", me); bpy.ops.wm.read_factory_settings(use_empty=True) if False else None
for o in list(bpy.data.objects):
    if o is not ob: bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = .01; sc.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
# loose crumbs away, then fewer faces
import bmesh
bm = bmesh.new(); bm.from_mesh(me); seen = set(); parts = []
for v in bm.verts:
    if v in seen: continue
    todo, part = [v], []
    seen.add(v)
    while todo:
        x = todo.pop(); part.append(x)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y not in seen: seen.add(y); todo.append(y)
    parts.append(part)
parts.sort(key=len); print("parts", [len(p) for p in parts][-4:]); [bmesh.ops.delete(bm, geom=p, context="VERTS") for p in parts[:-1]]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
m = ob.modifiers.new("s", "SMOOTH"); m.factor, m.iterations = .5, 2; bpy.ops.object.modifier_apply(modifier="s"); m = ob.modifiers.new("t", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier="t")
if len(me.polygons) > 120000: m = ob.modifiers.new("d", "DECIMATE"); m.ratio = 120000 / len(me.polygons); bpy.ops.object.modifier_apply(modifier="d")
for p in me.polygons: p.use_smooth = True
v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); print("faces", len(me.polygons), "size", v.min(0).round(), v.max(0).round())

# ---- which bone carries which point: whichever shapes it lies in, softened along the skin
names = list(B); W = np.zeros((len(v), len(names)), np.float32); far = np.full((len(v), len(names)), 1e3, np.float32)
for kind, bone, d, k in L: i = names.index(bone); far[:, i] = np.minimum(far[:, i], dist(kind, d, v))
far -= far.min(1, keepdims=True); W = np.exp(-far / 3.2); W[W < .02] = 0
E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); cnt = np.bincount(E.ravel(), minlength=len(v))[:, None]
for _ in range(14):
    S = np.zeros_like(W); np.add.at(S, E[:, 0], W[E[:, 1]]); np.add.at(S, E[:, 1], W[E[:, 0]]); W = .5 * W + .5 * S / cnt
top = np.argsort(-W, 1)[:, :4]; keep = np.take_along_axis(W, top, 1); keep /= keep.sum(1, keepdims=True)

arm = bpy.data.armatures.new("GiantBones"); ao = bpy.data.objects.new("Armature", arm); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT"); root = arm.edit_bones.new("root"); root.head, root.tail = (0, 0, 0), (0, 0, 20)
for n_ in names: e = arm.edit_bones.new(n_); e.head = J[n_]; e.tail = J[n_] + V(0, 0, 12)
for n_ in names: arm.edit_bones[n_].parent = arm.edit_bones[B[n_]["parent"] or "root"]
bpy.ops.object.mode_set(mode="OBJECT")
for i, n_ in enumerate(names):
    vg = ob.vertex_groups.new(name=n_)
    for c in range(4):
        for x in np.nonzero((top[:, c] == i) & (keep[:, c] > .01))[0]: vg.add([int(x)], float(keep[x, c]), "REPLACE")
ob.parent = ao; ob.modifiers.new("a", "ARMATURE").object = ao
me.uv_layers.new(name="UVMap"); mat = bpy.data.materials.new("Skin"); me.materials.append(mat); bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
uv = np.empty((len(me.loops), 2), np.float32); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); uv[:] = v[li][:, [0, 2]] / 450 + .5; me.uv_layers[0].data.foreach_set("uv", uv.ravel())      # one piece while he is grey: every cut in the map shows as a line on the skin
ao.select_set(True); bpy.context.view_layer.objects.active = ao
T = np.empty(len(me.polygons) * 3, np.int32); me.polygons.foreach_get("vertices", T); np.savez_compressed(OUT + "/body.npz", v=v, t=T.reshape(-1, 3), bones=names, who=top, how=keep)
bpy.ops.export_scene.fbx(filepath=OUT + "/giant.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, use_armature_deform_only=False, armature_nodetype="NULL", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", global_scale=1.0)
# ---- pictures
def lamp(at, e, s):
    l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e, s; o = bpy.data.objects.new("l", l); o.location = at; import mathutils; o.rotation_euler = (mathutils.Vector((0, -20, 220)) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
lamp((420, -350, 640), 2.6e6, 120); lamp((-600, -200, 200), 2.5e5, 300); lamp((-250, 450, 520), 3e6, 160); mat.use_nodes = True; mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .155, .14, 1); mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6; w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.color = (.05, .05, .06)
cam = bpy.data.cameras.new("c"); cam.lens, cam.clip_end = 50, 5000; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.device = "CPU"; sc.render.resolution_x, sc.render.resolution_y = 700, 800
import mathutils
for k, (at, look) in enumerate((((260, -900, 230), (0, -10, 185)), ((-900, 60, 230), (0, -10, 185)), (tuple(hd + V(120, -250, 10)), tuple(hd + V(0, -5, -14))))):
    co.location = at; co.rotation_euler = (mathutils.Vector(look) - co.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{OUT}/look{k}.png"; bpy.ops.render.render(write_still=True)
