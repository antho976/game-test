"""Grows a creature's clay body round its bones out of muscle shapes: one skin, weights from the same shapes, an .fbx, body.npz and pictures. Runs inside Blender.
Taken from giant_body.py, for any skeleton. A shape is ("cap", bone, (a, b, radius a, radius b), blend) or ("egg", bone, (middle, half sizes, turn), blend)."""
import bpy, json, math, mathutils, os
import numpy as np
import openvdb as vdb

V = lambda *a: np.array(a, float)
def turned(rot):
    x, y, z = np.radians(rot); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def dist(kind, d, p):
    if kind == "cap":
        a, b, ra, rb = d; ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-6), 0, 1); return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    c, r, M = d; q = (p - c) @ M; k = np.linalg.norm(q / r, axis=-1); g = np.linalg.norm(q / (r * r), axis=-1); return k * (k - 1) / np.maximum(g, 1e-6)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def grow(NAME, OUT, B, L, CUT, CAMS, room, VOX=1.6, FACES=120000, BALLS=(), SOFT=0, FINE=("toe", "foot", "head", "jaw")):
    """B: {bone: dict(at, parent)}; room: how far the skin may be from a bone (cm) in x, y, z. BALLS: (bone, middle, radius), put in after the skin is grown and before the cuts would eat them: eyes."""
    J = {k: np.array(b["at"], float) for k, b in B.items()}; pts_ = np.array(list(J.values())); lo, hi = pts_.min(0) - room, pts_.max(0) + room; lo[2] = -6; UV = float((hi - lo).max()) * 1.05
    n = np.ceil((hi - lo) / VOX).astype(int); D = np.full(n, 60., np.float32); axes = [lo[i] + VOX * np.arange(n[i]) for i in range(3)]
    for kind, bone, d, k in L:
        c = np.array([d[0] - d[2], d[1] - d[3], d[0] + d[2], d[1] + d[3]]) if kind == "cap" else np.array([d[0] - d[1].max(), d[0] + d[1].max()]); a = np.maximum(((c.min(0) - 26 - lo) / VOX).astype(int), 0); b = np.minimum(((c.max(0) + 26 - lo) / VOX).astype(int) + 1, n)
        s = tuple(slice(x, y) for x, y in zip(a, b)); p = np.stack(np.meshgrid(*[axes[i][s[i]] for i in range(3)], indexing="ij"), -1).astype(np.float32); D[s] = smin(D[s], dist(kind, d, p), k)
    P_ = np.stack(np.meshgrid(*axes, indexing="ij"), -1).astype(np.float32)
    for kind, d, k in CUT: D = -smin(-D, dist(kind, d, P_), k)
    w = lambda f, a: np.sin(P_[..., 0] * f + a) * np.sin(P_[..., 1] * f * 1.13 + a * 2) * np.sin(P_[..., 2] * f * .91 + a * 3); D += .9 * w(.11, 1.3) + .45 * w(.23, 4.1) + .22 * w(.51, 2.2)      # nothing on a body is smooth
    
    for _, c, r in BALLS: D = np.minimum(D, np.linalg.norm(P_ - np.float32(c), axis=-1) - r)
    D = np.maximum(D, -(P_[..., 2] - .2)); g = vdb.FloatGrid(60.); g.copyFromArray(D.astype(np.float32)); pts, quads = g.convertToQuads(0.); pts = pts * VOX + lo; print("points", len(pts), "quads", len(quads))

    me = bpy.data.meshes.new(NAME); me.from_pydata(pts.tolist(), [], quads[:, ::-1].tolist()); ob = bpy.data.objects.new(NAME, me);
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
    if len(me.polygons) > FACES: m = ob.modifiers.new("d", "DECIMATE"); m.ratio = FACES / len(me.polygons); bpy.ops.object.modifier_apply(modifier="d")
    for p in me.polygons: p.use_smooth = True
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); print("faces", len(me.polygons), "size", v.min(0).round(), v.max(0).round())

    # ---- which bone carries which point: whichever shapes it lies in, softened along the skin
    names = list(B); W = np.zeros((len(v), len(names)), np.float32); far = np.full((len(v), len(names)), 1e3, np.float32)
    for kind, bone, d, k in L: i = names.index(bone); far[:, i] = np.minimum(far[:, i], dist(kind, d, v))
    far -= far.min(1, keepdims=True); W = np.exp(-far / 3.2); W[W < .02] = 0
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); cnt = np.bincount(E.ravel(), minlength=len(v))[:, None]
    for _ in range(14):
        S = np.zeros_like(W); np.add.at(S, E[:, 0], W[E[:, 1]]); np.add.at(S, E[:, 1], W[E[:, 0]]); W = .5 * W + .5 * S / cnt
    if SOFT:          # big joints need a wide fold, fingers and jaws a narrow one
        wide = np.array([not n.startswith(FINE) for n in names])[W.argmax(1)]; U = W.copy()
        for _ in range(SOFT):
            S = np.zeros_like(U); np.add.at(S, E[:, 0], U[E[:, 1]]); np.add.at(S, E[:, 1], U[E[:, 0]]); U = .4 * U + .6 * S / cnt
        g_ = wide.astype(np.float32)[:, None]
        for _ in range(12): S = np.zeros_like(g_); np.add.at(S, E[:, 0], g_[E[:, 1]]); np.add.at(S, E[:, 1], g_[E[:, 0]]); g_ = .5 * g_ + .5 * S / cnt
        W = W * (1 - g_) + U * g_
    top = np.argsort(-W, 1)[:, :4]; keep = np.take_along_axis(W, top, 1); keep /= keep.sum(1, keepdims=True)

    arm = bpy.data.armatures.new(NAME + "Bones"); ao = bpy.data.objects.new("Armature", arm); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT"); root = arm.edit_bones.new("root"); root.head, root.tail = (0, 0, 0), (0, 0, 20)
    for n_ in names: e = arm.edit_bones.new(n_); e.head = J[n_]; e.tail = J[n_] + V(0, 0, 12)
    for n_ in names: arm.edit_bones[n_].parent = arm.edit_bones[B[n_]["parent"] or "root"]
    bpy.ops.object.mode_set(mode="OBJECT")
    for i, n_ in enumerate(names):
        vg = ob.vertex_groups.new(name=n_)
        for c in range(4):
            for x in np.nonzero((top[:, c] == i) & (keep[:, c] > .01))[0]: vg.add([int(x)], float(keep[x, c]), "REPLACE")
    ob.parent = ao; ob.modifiers.new("a", "ARMATURE").object = ao
    me.uv_layers.new(name="UVMap"); mat = bpy.data.materials.new("Skin"); me.materials.append(mat); bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    uv = np.empty((len(me.loops), 2), np.float32); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); uv[:] = v[li][:, [0, 2]] / UV + .5; me.uv_layers[0].data.foreach_set("uv", uv.ravel())      # one piece while he is grey: every cut in the map shows as a line on the skin
    ao.select_set(True); bpy.context.view_layer.objects.active = ao
    T = np.empty(len(me.polygons) * 3, np.int32); me.polygons.foreach_get("vertices", T); np.savez_compressed(OUT + "/body.npz", v=v, t=T.reshape(-1, 3), bones=names, who=top, how=keep)
    bpy.ops.export_scene.fbx(filepath=OUT + "/" + NAME.lower() + ".fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, use_armature_deform_only=False, armature_nodetype="NULL", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", global_scale=1.0)
    # ---- pictures
    mid = (v.min(0) + v.max(0)) / 2; size = float(np.ptp(v, axis=0).max())
    def lamp(at, e, s):
        l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e * (size / 400) ** 2, s; o = bpy.data.objects.new("l", l); o.location = mid + V(*at) * size / 400; o.rotation_euler = (mathutils.Vector(mid) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    lamp((420, -350, 440), 2.6e6, 120); lamp((-600, -200, 100), 4e5, 300); lamp((-250, 450, 420), 2.4e6, 160); mat.use_nodes = True; mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .155, .14, 1); mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6; w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.color = (.05, .05, .06)
    cam = bpy.data.cameras.new("c"); cam.lens, cam.clip_end = 50, 9000; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.device = "CPU"; sc.render.resolution_x, sc.render.resolution_y = 1300, 720
    for k, (at, look) in enumerate(CAMS): co.location = at; co.rotation_euler = (mathutils.Vector(look) - co.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{OUT}/look{k}.png"; bpy.ops.render.render(write_still=True)
