"""In the editor: sed s/@NAME/Lizard/ Art/Animation/creature_import.py | python3 Tools/ue.py -      brings in a grown body and writes how its bones stand at rest."""
import unreal, json
N = "@NAME"; D = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + f"AnimFbx/{N.lower()}/"; HOME = "/Game/Characters/" + N; EAL = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
o = unreal.FbxImportUI(); o.automated_import_should_detect_type = False; o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; o.import_as_skeletal = True; o.import_mesh = True; o.import_animations = False; o.import_materials = False; o.import_textures = False; o.create_physics_asset = False
o.skeletal_mesh_import_data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
t = unreal.AssetImportTask(); t.filename = D + N.lower() + ".fbx"; t.destination_path = HOME; t.destination_name = "SKM_" + N; t.automated = True; t.replace_existing = True; t.save = True; t.options = o; tools.import_asset_tasks([t]); mesh = unreal.load_asset(f"{HOME}/SKM_{N}"); sk = mesh.get_editor_property("skeleton")
ms = mesh.get_editor_property("materials"); [x.set_editor_property("material_interface", unreal.load_asset("/Game/Characters/Giant/M_Giant")) for x in ms]; mesh.set_editor_property("materials", ms); EAL.save_loaded_asset(mesh)          # the grey clay
pose = unreal.AnimPoseExtensions.get_reference_pose(sk); out = {}
for b in unreal.AnimPoseExtensions.get_bone_names(pose):
    g = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD); out[str(b)] = dict(p=[g.translation.x, g.translation.y, g.translation.z], q=[g.rotation.x, g.rotation.y, g.rotation.z, g.rotation.w], s=[g.scale3d.x, g.scale3d.y, g.scale3d.z])
json.dump(out, open(D + "engine_rest.json", "w")); b = mesh.get_bounds(); str((len(out), list(out)[:4], out["head"], out.get("root"), b.box_extent))
