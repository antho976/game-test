"""Run in the editor after elias_retarget.py. Makes what the pawn needs on top of the single clips: the fall loop, and
the standing and crouching blend spaces, which play Elias's own clips."""
import unreal
ROOT = "/Game/Characters/Elias"; MANNY = "/Game/Characters/Mannequins/Anims"; EAL = unreal.EditorAssetLibrary
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"); body = unreal.load_asset(ROOT + "/Built/Elias/Body/SKM_MHC_Elias_BodyMesh"); rtg = unreal.load_asset(ROOT + "/Rig/RTG_MannyToElias"); log = []


def transfer(folder, name):
    data = EAL.find_asset_data(f"{MANNY}/{folder}/{name}"); i = unreal.IKRetargetBatchOperationInputs()
    i.assets_to_retarget = [data]; i.source_mesh = manny; i.target_mesh = body; i.ik_retarget_asset = rtg; i.target_path = f"{ROOT}/Anims/{folder}"; i.include_referenced_assets = False; i.overwrite_existing_files = True; i.retain_additive_flags = True
    EAL.make_directory(i.target_path); unreal.IKRetargetBatchOperation.run_batch_retarget(i); return unreal.load_asset(f"{ROOT}/Anims/{folder}/{name}")


fall = transfer("Unarmed/Jump", "MM_Fall_Loop"); EAL.save_loaded_asset(fall); log.append(str(fall and fall.get_path_name()))
for folder, name in (("Unarmed", "BS_Idle_Walk_Run"), ("Moves", "BS_MM_CrouchStrafe")):
    source = unreal.load_asset(f"{MANNY}/{folder}/{name}").get_editor_property("sample_data"); blend = transfer(folder, name); samples = []
    for s in source:
        own = unreal.load_asset(s.get_editor_property("animation").get_path_name().split(".")[0].replace(MANNY, ROOT + "/Anims")); assert own, s.get_editor_property("animation").get_path_name()
        s = s.copy(); s.set_editor_property("animation", own); samples.append(s)
    blend.set_editor_property("sample_data", samples); EAL.save_loaded_asset(blend)
    log.append(f"{blend.get_path_name()} {blend.get_editor_property('skeleton').get_name() if False else ''} {[(x.get_editor_property('animation').get_path_name().split('/Anims/')[0], str(x.get_editor_property('is_valid'))) if False else x.get_editor_property('animation').get_path_name().split('.')[-1] for x in blend.get_editor_property('sample_data')][:4]}")
"\n".join(log)
