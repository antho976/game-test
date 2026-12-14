"""Run in the editor:  python3 Tools/ue.py Tools/Characters/import_anims.py
Brings in the acted clips made by Art/Animation: Saved/AnimFbx/tracks/<who>/<clip>.json becomes /Game/Characters/<who>/Anims/Acts/<clip>.
The bone tracks are written straight into the animation, so no FBX axis or scale settings are involved. Each clip is read back and
compared with where the hands, feet and head should be. Run it again at any time: clips are updated in place.
Mara and Lily are skipped until their bodies exist; then run Art/Animation/make.py and export.py again first, so that the clips fit them."""
import glob, json, os, unreal
ONLY = []            # e.g. ["Elias"] or ["Elias/PickFloor"]
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "AnimFbx/tracks"; EAL = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); log = []


def body_of(who):
    p = f"/Game/Characters/{who}/Built/{who}/Body/SKM_MHC_{who}_BodyMesh"; return unreal.load_asset(p) if EAL.does_asset_exist(p) else None


def build(d, mesh):
    folder, n = f"/Game/Characters/{d['who']}/Anims/Acts", d["frames"]; path = f"{folder}/{d['name']}"; skeleton = mesh.get_editor_property("skeleton")
    if EAL.does_asset_exist(path): seq = unreal.load_asset(path)
    else:
        EAL.make_directory(folder); f = unreal.AnimSequenceFactory(); f.set_editor_property("target_skeleton", skeleton); f.set_editor_property("preview_skeletal_mesh", mesh); seq = tools.create_asset(d["name"], folder, unreal.AnimSequence, f)
    c = seq.get_editor_property("controller"); c.open_bracket("Acted clip", False)
    try:
        c.remove_all_bone_tracks(False); c.set_frame_rate(unreal.FrameRate(d["fps"], 1), False); c.set_number_of_frames(unreal.FrameNumber(n), False); one = [unreal.Vector(1, 1, 1)] * (n + 1)
        for bone, t in d["bones"].items():
            p = [unreal.Vector(*x) for x in t["p"]]; q = [unreal.Quat(*x) for x in t["q"]]; p = p * (n + 1) if len(p) == 1 else p; q = q * (n + 1) if len(q) == 1 else q
            if not (c.add_bone_curve(bone, False) and c.set_bone_track_keys(bone, p, q, one, False)): raise RuntimeError(f"{path}: {bone}")
    finally: c.close_bracket(False)
    # The tracks have this body's own proportions. Without this the engine takes them for the shared skeleton's and scales them again.
    seq.set_editor_property("retarget_source_asset", mesh)
    # Only clips that say so move the root; the game carries the body along by it.
    unreal.AnimationLibrary.set_root_motion_enabled(seq, d.get("carries", False)); EAL.save_loaded_asset(seq); return seq


def error(seq, d, mesh):
    o = unreal.AnimPoseEvaluationOptions(); o.set_editor_property("optional_skeletal_mesh", mesh); worst = 0.0
    for k in d["check"]:
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_frame(seq, k["frame"], o)
        for b, want in k.items():
            if b != "frame": worst = max(worst, (unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation - unreal.Vector(*want)).length())
    return worst


for who in sorted(os.listdir(SRC)):
    mesh = body_of(who); files = [f for f in sorted(glob.glob(f"{SRC}/{who}/*.json")) if not ONLY or any(o in f"{who}/{os.path.basename(f)[:-5]}" for o in ONLY)]
    if not files: continue
    if not mesh: log.append(f"{who}: no body yet, {len(files)} clips skipped"); continue
    for f in files:
        d = json.load(open(f)); seq = build(d, mesh); e = error(seq, d, mesh); log.append(f"{'OK ' if e < .5 else 'CHECK'} {who}/{d['name']} {d['frames'] / d['fps']:.2f} s, off by {e:.2f} cm" + ("" if d["made_on"] == "own body" else "  (made on a stand-in skeleton: run make.py and export.py again)"))
"\n".join(log)
