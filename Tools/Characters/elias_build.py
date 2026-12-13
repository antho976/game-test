"""Rigs MHC_Elias, downloads its skin textures (both on Epic's MetaHuman service, signed in) and assembles the game-ready character."""
import unreal
mh = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
c = unreal.load_asset("/Game/Characters/Elias/MHC_Elias")
if not mh.is_object_added_for_editing(c): mh.try_add_object_to_edit(c)
rig = unreal.MetaHumanCharacterAutoRiggingRequestParams()
rig.blocking, rig.report_progress, rig.rig_type = True, False, unreal.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES
mh.request_auto_rigging(c, rig)
tex = unreal.MetaHumanCharacterTextureRequestParams()
tex.blocking, tex.report_progress = True, False
mh.request_texture_sources(c, tex)
unreal.EditorAssetLibrary.save_loaded_asset(c)
ready = mh.can_build_meta_human(c)
if ready:
    p = unreal.MetaHumanCharacterEditorBuildParameters()
    p.pipeline_type, p.pipeline_quality = unreal.MetaHumanDefaultPipelineType.OPTIMIZED, unreal.MetaHumanQualityLevel.HIGH
    p.absolute_build_path, p.common_folder_path = "/Game/Characters/Elias/Built", "/Game/Characters/MetaHumanCommon"
    p.name_override = "Elias"
    mh.build_meta_human(c, p)
f"textures {c.has_high_resolution_textures}, ready {ready}"
