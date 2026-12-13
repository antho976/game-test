# The people in the background wear Elias's finished clothes with their faces covered, until there are models of their own.
# This gives them the mannequin's rifle walk, run and falls on his skeleton, and their cloth. Run with Tools/ue.py, after import-set.sh materials.
import unreal
OUT = "/Game/Characters/Extras"; EL = "/Game/Characters/Elias"; lib, tools, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
manny, body, rtg = (unreal.load_asset(p) for p in ("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple", EL + "/Built/Elias/Body/SKM_MHC_Elias_BodyMesh", EL + "/Rig/RTG_MannyToElias")); reg = unreal.AssetRegistryHelpers.get_asset_registry(); log = []
for folder, want in (("Rifle", ("MF_Rifle_Idle_ADS",)), ("Rifle/Jog", ("MF_Rifle_Jog_Fwd",)), ("Rifle/Walk", ("MF_Rifle_Walk_Fwd",)), ("Death", ("MM_Death_Front_01",)), ("Unarmed", ("MM_Idle",)), ("Unarmed/Walk", ("MF_Unarmed_Walk_Fwd",)), ("Unarmed/Jog", ("MF_Unarmed_Jog_Fwd",))):
    found = [x for x in reg.get_assets_by_path("/Game/Characters/Mannequins/Anims/" + folder, recursive=False) if str(x.asset_name) in want]
    i = unreal.IKRetargetBatchOperationInputs(); i.assets_to_retarget = found; i.source_mesh = manny; i.target_mesh = body; i.ik_retarget_asset = rtg; i.target_path = f"{OUT}/Anims/{folder}"; i.include_referenced_assets = False; i.overwrite_existing_files = True; i.retain_additive_flags = True
    lib.make_directory(i.target_path); log.append(len(unreal.IKRetargetBatchOperation.run_batch_retarget(i))); lib.save_directory(i.target_path)
cloth = lib.load_asset("/Game/Home/Materials/M_HomeCloth")
T = lambda t, s: lib.load_asset(f"/Game/Home/Textures/T_{t}_{s}")
for name, t, tiles, tint in (("Mask", "Wool", 9, (.018, .018, .019)), ("CoatA", "Wool", 5, (.030, .036, .042)), ("CoatB", "Linen", 5, (.085, .052, .030)), ("CoatC", "Wool", 5, (.050, .052, .038))):
    p = f"{OUT}/Materials/MI_{name}"; mi = lib.load_asset(p) if lib.does_asset_exist(p) else tools.create_asset("MI_" + name, OUT + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); mel.set_material_instance_parent(mi, cloth)
    for a, s in (("Colour", "D"), ("Bump", "N"), ("Masks", "M")): mel.set_material_instance_texture_parameter_value(mi, a, T(t, s))
    for a, v in dict(Tiles=tiles, Recolor=1, Lum=.16 if t == "Wool" else .38, RMin=.7, RMax=1, Dirt=.5, Wear=0, BumpAmount=1.2, Blotch=.4).items(): mel.set_material_instance_scalar_parameter_value(mi, a, v)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*tint, 1)); mel.set_material_instance_vector_parameter_value(mi, "Fuzz", unreal.LinearColor(*(c * .25 for c in tint), 1)); mel.update_material_instance(mi); lib.save_loaded_asset(mi)
str(log)
