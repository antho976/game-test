"""Run by export.py in background Blender: poses the real armature and writes one FBX for each clip, then reads each back to check it."""
import json, sys
import bpy
import numpy as np
from mathutils import Matrix
job, body = sys.argv[sys.argv.index("--") + 1:][:2]


def read(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p); return [o for o in bpy.data.objects if o not in before]


for src, out in json.load(open(job)):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 30; d = np.load(src); names = [str(n) for n in d["names"]]; ix = {n.lower(): i for i, n in enumerate(names)}; T = len(d["gr"])
    new = read(body); arm = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o is not arm: bpy.data.objects.remove(o)
    arm.parent = None; arm.matrix_world = Matrix.Scale(.01, 4)          # bones in cm under a centimetre object, which is what the game's own files have
    arm.name = "root"; arm.animation_data_clear(); bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    # The rest pose of this person: same turns for every MetaHuman, other lengths.
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones: b.use_connect = False
    mats = {}
    for b in arm.data.edit_bones:
        m = b.matrix.copy(); m.translation = d["rest_p"][ix[b.name.lower()]]; mats[b.name] = (m, b.length)
    for b in arm.data.edit_bones: m, l = mats[b.name]; b.matrix = m; b.length = l
    bpy.ops.object.mode_set(mode="OBJECT")
    rest = {b.name: np.array(b.matrix_local) for b in arm.data.bones}; R = np.zeros((T, len(names), 4, 4)); R[..., 3, 3] = 1; act = bpy.data.actions.new(out.split("/")[-1][:-4]); slot = act.slots.new("OBJECT", "root"); arm.animation_data_create(); arm.animation_data.action = act; arm.animation_data.action_slot = slot
    bag = act.layers.new("l").strips.new(type="KEYFRAME").channelbag(slot, ensure=True); pose = {}
    for b in arm.data.bones:
        i = ix[b.name.lower()]; D = np.zeros((T, 4, 4)); D[:, 3, 3] = 1; D[:, :3, :3] = d["gr"][:, i] @ d["rest_r"][i].T; D[:, :3, 3] = d["gp"][:, i] - np.einsum("tij,j->ti", D[:, :3, :3], d["rest_p"][i]); pose[b.name] = D @ rest[b.name]
    for b in arm.data.bones:
        if b.parent: L = np.linalg.inv(np.linalg.inv(rest[b.parent.name]) @ rest[b.name]) @ np.linalg.inv(pose[b.parent.name]) @ pose[b.name]
        else: L = np.linalg.inv(rest[b.name]) @ pose[b.name]
        pb = arm.pose.bones[b.name]; pb.rotation_mode = "QUATERNION"; q = np.array([Matrix(m).to_quaternion() for m in L]); p = L[:, :3, 3]
        for t in range(1, T): q[t] *= np.sign(np.dot(q[t], q[t - 1])) or 1
        for path, v in (("rotation_quaternion", q), ("location", p)):
            if path == "location" and np.abs(v).max() < 1e-3: continue
            for c in range(v.shape[1]):
                fc = bag.fcurves.new(f'pose.bones["{b.name}"].{path}', index=c); fc.keyframe_points.add(T); co = np.stack([np.arange(T), v[:, c]], -1).ravel().astype(np.float32); fc.keyframe_points.foreach_set("co", co); fc.update()
    s.frame_start, s.frame_end = 0, T - 1
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"ARMATURE"}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0, bake_anim_force_startend_keying=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; a = next(o for o in read(out) if o.type == "ARMATURE"); worst = 0; first = int(round(a.animation_data.action.frame_range[0]))
    for t in (0, T // 2, T - 1):
        bpy.context.scene.frame_set(first + t)
        for n in ("pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r", "index_03_r"): worst = max(worst, np.linalg.norm(np.array((a.matrix_world @ a.pose.bones[n].matrix).translation) * 100 - d["gp"][t, ix[n]]))
    print(f"FBX {out.split('AnimFbx/')[1]} frames={T - 1} read back within {worst:.3f} cm", flush=True)
