"""Run in the editor. Transfers the mannequin animations the pawn uses to Elias's own skeleton and proportions:
/Game/Characters/Mannequins/Anims/... becomes /Game/Characters/Elias/Anims/... with the same names."""
import unreal
ROOT = "/Game/Characters/Elias"; RIG = ROOT + "/Rig"; EAL = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); S = unreal.RetargetSourceOrTarget
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"); body = unreal.load_asset(ROOT + "/Built/Elias/Body/SKM_MHC_Elias_BodyMesh")


def asset(name, kind, factory): return unreal.load_asset(f"{RIG}/{name}") if EAL.does_asset_exist(f"{RIG}/{name}") else tools.create_asset(name, RIG, kind, factory)


def rig(name, mesh):
    r = asset(name, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory()); c = unreal.IKRigController.get_controller(r); c.set_skeletal_mesh(mesh); a = c.apply_auto_generated_retarget_definition(); b = c.apply_auto_fbik(); return r, [str(x.chain_name) for x in c.get_retarget_chains()], a, b


a, ca, *_ = rig("IK_Manny", manny); b, cb, *_ = rig("IK_Elias", body)
assert sorted(ca) == sorted(cb), (ca, cb)
r = asset("RTG_MannyToElias", unreal.IKRetargeter, unreal.IKRetargetFactory()); c = unreal.IKRetargeterController.get_controller(r); c.set_ik_rig(S.SOURCE, a); c.set_ik_rig(S.TARGET, b); c.set_preview_mesh(S.SOURCE, manny); c.set_preview_mesh(S.TARGET, body)
if not c.get_num_retarget_ops(): c.add_default_ops()
c.assign_ik_rig_to_all_ops(S.SOURCE, a); c.assign_ik_rig_to_all_ops(S.TARGET, b); c.auto_map_chains(unreal.AutoMapChainType.EXACT, True); c.auto_align_all_bones(S.TARGET); EAL.save_directory(RIG, only_if_is_dirty=False)


def transfer(folder):
    """One folder of the mannequin set, with every sequence, blend space and montage in it."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry(); base = "/Game/Characters/Mannequins/Anims/"; found = [x for x in reg.get_assets_by_path(base + folder, recursive=False) if str(x.asset_class_path.asset_name) == "AnimSequence"]
    if not found: return folder, 0
    i = unreal.IKRetargetBatchOperationInputs(); i.assets_to_retarget = found; i.source_mesh = manny; i.target_mesh = body; i.ik_retarget_asset = r; i.target_path = f"{ROOT}/Anims/{folder}"; i.include_referenced_assets = False; i.overwrite_existing_files = True; i.retain_additive_flags = True
    EAL.make_directory(i.target_path); out = unreal.IKRetargetBatchOperation.run_batch_retarget(i); EAL.save_directory(i.target_path); return folder, len(found), len(out)


FOLDERS = ["Unarmed", "Unarmed/Walk", "Unarmed/Jog", "Unarmed/Attack", "Moves", "Pistol"]
[transfer(f) for f in FOLDERS]
