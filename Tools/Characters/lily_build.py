"""Rigs MHC_Lily (joints and blend shapes, so she can lip-sync), downloads her skin textures (both on Epic's MetaHuman
service, signed in) and assembles the game-ready character in /Game/Characters/Lily/Built."""
import unreal
NAME = "Lily"; ROOT = f"/Game/Characters/{NAME}"
mh = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); c = unreal.load_asset(f"{ROOT}/MHC_{NAME}")
if not mh.is_object_added_for_editing(c): mh.try_add_object_to_edit(c)
rig = unreal.MetaHumanCharacterAutoRiggingRequestParams(); rig.blocking, rig.report_progress, rig.rig_type = True, False, unreal.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES; mh.request_auto_rigging(c, rig)
tex = unreal.MetaHumanCharacterTextureRequestParams(); tex.blocking, tex.report_progress = True, False; mh.request_texture_sources(c, tex); unreal.EditorAssetLibrary.save_loaded_asset(c)
ready = mh.can_build_meta_human(c)
if ready:
    p = unreal.MetaHumanCharacterEditorBuildParameters(); p.pipeline_type, p.pipeline_quality = unreal.MetaHumanDefaultPipelineType.OPTIMIZED, unreal.MetaHumanQualityLevel.HIGH
    p.absolute_build_path, p.common_folder_path, p.name_override = f"{ROOT}/Built", "/Game/Characters/MetaHumanCommon", NAME; mh.build_meta_human(c, p); unreal.EditorAssetLibrary.save_directory(ROOT, only_if_is_dirty=False, recursive=True)
f"textures {c.has_high_resolution_textures}, ready {ready}"
