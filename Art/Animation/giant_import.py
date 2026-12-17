"""In the editor: python3 Tools/ue.py Art/Animation/giant_import.py      brings in the giant's body and writes how his bones stand at rest."""
import unreal, json
D = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "AnimFbx/giant/"; HOME = "/Game/Characters/Giant"; EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
o = unreal.FbxImportUI(); o.automated_import_should_detect_type = False; o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; o.import_as_skeletal = True; o.import_mesh = True; o.import_animations = False; o.import_materials = False; o.import_textures = False; o.create_physics_asset = False
o.skeletal_mesh_import_data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
t = unreal.AssetImportTask(); t.filename = D + "giant.fbx"; t.destination_path = HOME; t.destination_name = "SKM_Giant"; t.automated = True; t.replace_existing = True; t.save = True; t.options = o; tools.import_asset_tasks([t]); mesh = unreal.load_asset(HOME + "/SKM_Giant"); sk = mesh.get_editor_property("skeleton")
if not EAL.does_asset_exist(HOME + "/M_Giant"):
    m = tools.create_asset("M_Giant", HOME, unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("used_with_skeletal_mesh", True); P = unreal.MaterialProperty
    def n(c, x, y, **k):
        e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y); [e.set_editor_property(a, b) for a, b in k.items()]; return e
    ref = n("PreSkinnedPosition", -900, 0); big = n("Noise", -600, 0, scale=.02, levels=4, output_min=0., output_max=1.); fine = n("Noise", -600, 300, scale=.25, levels=3, output_min=0., output_max=1.); [MEL.connect_material_expressions(ref, "", e, "Position") for e in (big, fine)]
    a, b = n("Constant3Vector", -600, -300, constant=unreal.LinearColor(.052, .050, .043)), n("Constant3Vector", -600, -200, constant=unreal.LinearColor(.15, .135, .112)); c = n("LinearInterpolate", -300, -200); [MEL.connect_material_expressions(x, "", c, y) for x, y in ((a, "A"), (b, "B"), (big, "Alpha"))]
    MEL.connect_material_property(c, "", P.MP_BASE_COLOR); lo, hi = n("Constant", -600, 500, r=.5), n("Constant", -600, 560, r=.85); q = n("LinearInterpolate", -300, 400); [MEL.connect_material_expressions(x, "", q, y) for x, y in ((lo, "A"), (hi, "B"), (fine, "Alpha"))]; MEL.connect_material_property(q, "", P.MP_ROUGHNESS); MEL.recompile_material(m); EAL.save_loaded_asset(m)
ms = mesh.get_editor_property("materials"); [x.set_editor_property("material_interface", unreal.load_asset(HOME + "/M_Giant")) for x in ms]; mesh.set_editor_property("materials", ms); EAL.save_loaded_asset(mesh)
pose = unreal.AnimPoseExtensions.get_reference_pose(sk); out = {}
for b in unreal.AnimPoseExtensions.get_bone_names(pose):
    g = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD); out[str(b)] = dict(p=[g.translation.x, g.translation.y, g.translation.z], q=[g.rotation.x, g.rotation.y, g.rotation.z, g.rotation.w], s=[g.scale3d.x, g.scale3d.y, g.scale3d.z])
json.dump(out, open(D + "engine_rest.json", "w")); b = mesh.get_bounds(); str((len(out), list(out)[:4], out["hand_l"], out["root"], b.box_extent))
