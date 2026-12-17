"""In the editor: sed s/@NAME/Lizard/ Art/Animation/creature_clip.py | python3 Tools/ue.py -      tracks become /Game/Characters/<name>/Anims/<letter>_<clip>."""
import unreal, json, glob, os
N = "@NAME"; D = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + f"AnimFbx/{N.lower()}/"; HOME = "/Game/Characters/" + N; EAL = unreal.EditorAssetLibrary; mesh = unreal.load_asset(f"{HOME}/SKM_{N}"); log = []
for f in sorted(glob.glob(D + "*_tracks.json")):
    d = json.load(open(f)); path = f"{HOME}/Anims/{N[0]}_{d['name']}"; n = d["frames"]
    if EAL.does_asset_exist(path): seq = unreal.load_asset(path)
    else: k = unreal.AnimSequenceFactory(); k.set_editor_property("target_skeleton", mesh.get_editor_property("skeleton")); k.set_editor_property("preview_skeletal_mesh", mesh); seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"{N[0]}_" + d["name"], HOME + "/Anims", unreal.AnimSequence, k)
    c = seq.get_editor_property("controller"); c.open_bracket("Giant", False); c.remove_all_bone_tracks(False); c.set_frame_rate(unreal.FrameRate(30, 1), False); c.set_number_of_frames(unreal.FrameNumber(n), False)
    for b, t in d["bones"].items(): assert c.add_bone_curve(b, False) and c.set_bone_track_keys(b, [unreal.Vector(*x) for x in t["p"]], [unreal.Quat(*x) for x in t["q"]], [unreal.Vector(1, 1, 1)] * (n + 1), False), b
    c.close_bracket(False); EAL.save_loaded_asset(seq); o = unreal.AnimPoseEvaluationOptions(); o.set_editor_property("optional_skeletal_mesh", mesh); p = unreal.AnimPoseExtensions.get_anim_pose_at_frame(seq, (n + 1) // 2, o)
    log.append(f"{d['name']} {n} off by {max((unreal.AnimPoseExtensions.get_bone_pose(p, b, unreal.AnimPoseSpaces.WORLD).translation - unreal.Vector(*w)).length() for b, w in d['check'].items()):.2f} cm")
"\n".join(log)
