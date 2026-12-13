"""Run in the editor. Exports his body and head as FBX, the form the clothes in Art/Characters/Elias are tailored on.
Replace __WORK__ with the ELIAS_WORK folder first."""
import unreal
out=[]
B="/Game/Characters/Elias/Built/Elias/"
for p,n in ((B+"Body/SKM_MHC_Elias_BodyMesh","body"),(B+"Face/SKM_MHC_Elias_FaceMesh","face")):
    m=unreal.load_asset(p); t=unreal.AssetExportTask(); t.object=m; t.filename=f"__WORK__/fbx/{n}.fbx"
    o=unreal.FbxExportOption(); o.level_of_detail=False; o.collision=False; o.export_morph_targets=False; o.ascii=False
    t.options=o; t.automated=True; t.prompt=False; t.replace_identical=True
    out.append((unreal.Exporter.run_asset_export_task(t), m.skeleton.get_path_name(), [str(x.material_slot_name) for x in m.materials], unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(m)))
str(out)
