"""In the editor: python3 Tools/ue.py Art/Animation/gun_import.py      the guns' loose parts and the first-person clips become /Game/Weapons/View.
ONLY = "rifle" leaves the others as they are: an import rewrites files nobody changed."""
import unreal, json, glob, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "AnimFbx/"; ONLY = globals().get("ONLY") or os.environ.get("ONLY", "rifle"); ALL = dict(gun=("ViewFrame", "ViewTrigger", "ViewHammer"), rifle=("RifleFrame", "RifleBolt", "RifleMag", "RifleTrigger"), knife=("KnifeBlade", "KnifeGrip", "Sack")); OTHER = dict(Canvas="/Game/After/Materials/MI_HideCanvas", Rope="/Game/War/Materials/MI_WarRope"); D = ROOT + ONLY + "/"; HOME = "/Game/Weapons/View"; EAL = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); log = []
if ONLY == "knife":      # ground steel, cleaner than a gun's
    OTHER["Steel"] = "/Game/Weapons/View/MI_GT_Blade"; blade = unreal.load_asset(OTHER["Steel"]) or tools.create_asset("MI_GT_Blade", HOME, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); mel = unreal.MaterialEditingLibrary; mel.set_material_instance_parent(blade, unreal.load_asset("/Game/Weapons/Models/M_GT_Simple")); mel.set_material_instance_vector_parameter_value(blade, "Color", unreal.LinearColor(.60, .60, .62, 1)); [mel.set_material_instance_scalar_parameter_value(blade, k, v) for k, v in dict(Metallic=1, Roughness=.36, Wear=.4).items()]; mel.update_material_instance(blade); EAL.save_loaded_asset(blade)
for n in ALL[ONLY]:
    ui = unreal.FbxImportUI(); ui.import_mesh, ui.import_materials, ui.import_textures, ui.import_as_skeletal = True, False, False, False; ui.static_mesh_import_data.combine_meshes = True; ui.static_mesh_import_data.auto_generate_collision = n == "Sack"; ui.static_mesh_import_data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    t = unreal.AssetImportTask(); t.filename = f"{D}SM_GT_{n}.fbx"; t.destination_path = HOME; t.destination_name = "SM_GT_" + n; t.automated = t.replace_existing = t.save = True; t.options = ui; tools.import_asset_tasks([t]); m = unreal.load_asset(f"{HOME}/SM_GT_{n}")
    for i, s in enumerate(m.static_materials):
        mi = unreal.load_asset(OTHER.get(str(s.material_slot_name), f"/Game/Weapons/Models/MI_GT_{s.material_slot_name}"))
        if mi: m.set_material(i, mi)
    b = m.get_bounding_box(); EAL.save_loaded_asset(m); log.append(f"{n} {[str(s.material_slot_name) for s in m.static_materials]} {b.min} {b.max}")
mesh = unreal.load_asset("/Game/Characters/Elias/Built/Elias/Body/SKM_MHC_Elias_BodyMesh"); sk = mesh.get_editor_property("skeleton"); A = unreal.AnimationLibrary
for f in sorted(glob.glob(D + "tracks/*.json")):
    d = json.load(open(f)); n = d["frames"]; path = f"{HOME}/Anims/V_{d['name']}"
    if EAL.does_asset_exist(path): seq = unreal.load_asset(path)
    else: k = unreal.AnimSequenceFactory(); k.set_editor_property("target_skeleton", sk); k.set_editor_property("preview_skeletal_mesh", mesh); seq = tools.create_asset("V_" + d["name"], HOME + "/Anims", unreal.AnimSequence, k)
    c = seq.get_editor_property("controller"); c.open_bracket("View", False)
    try:
        c.remove_all_bone_tracks(False); c.set_frame_rate(unreal.FrameRate(d["fps"], 1), False); c.set_number_of_frames(unreal.FrameNumber(n), False); one = [unreal.Vector(1, 1, 1)] * (n + 1)
        for b, t in d["bones"].items():
            p = [unreal.Vector(*x) for x in t["p"]]; q = [unreal.Quat(*x) for x in t["q"]]; p = p * (n + 1) if len(p) == 1 else p; q = q * (n + 1) if len(q) == 1 else q; assert c.add_bone_curve(b, False) and c.set_bone_track_keys(b, p, q, one, False), b
    finally: c.close_bracket(False)
    A.remove_all_curve_data(seq); times = [k / d["fps"] for k in range(n + 1)]
    for name, v in d["curves"].items(): A.add_curve(seq, name, unreal.RawCurveTrackTypes.RCT_FLOAT, False); A.add_float_curve_keys(seq, name, times, v)
    seq.set_editor_property("retarget_source_asset", mesh); EAL.save_loaded_asset(seq); o = unreal.AnimPoseEvaluationOptions(); o.set_editor_property("optional_skeletal_mesh", mesh); p = unreal.AnimPoseExtensions.get_anim_pose_at_frame(seq, d["at"], o)
    log.append(f"{d['name']} {n} off by {max((unreal.AnimPoseExtensions.get_bone_pose(p, b, unreal.AnimPoseSpaces.WORLD).translation - unreal.Vector(*w)).length() for b, w in d['check'].items()):.3f} cm, curves {[str(x) for x in A.get_animation_curve_names(seq, unreal.RawCurveTrackTypes.RCT_FLOAT)]}")
"\n".join(log)
