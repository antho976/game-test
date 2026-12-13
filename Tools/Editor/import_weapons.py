# Imports Saved/WeaponsFbx into /Game/Weapons/Models and gives every slot a material. Run with Tools/ue.py.
import unreal, os

DEST = "/Game/Weapons/Models"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved/WeaponsFbx")
lib, assets, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary

MATS = {  # colour, metallic, roughness: the same numbers as build_weapons.py
    "Gunmetal": ((0.035, 0.037, 0.042), 0.9, 0.42), "Polymer": ((0.018, 0.018, 0.020), 0.0, 0.62), "Steel": ((0.42, 0.42, 0.43), 1.0, 0.30),
    "Rust": ((0.16, 0.072, 0.035), 0.45, 0.82), "Tape": ((0.075, 0.07, 0.062), 0.0, 0.9), "Wood": ((0.13, 0.062, 0.028), 0.0, 0.6),
    "Brass": ((0.62, 0.40, 0.13), 1.0, 0.33), "Card": ((0.20, 0.155, 0.095), 0.0, 0.88), "White": ((0.62, 0.62, 0.58), 0.0, 0.55),
    "Red": ((0.42, 0.018, 0.015), 0.0, 0.5), "Green": ((0.02, 0.20, 0.07), 0.0, 0.5),
    "GreyFloor": ((0.10, 0.105, 0.11), 0.0, 0.75), "GreyWall": ((0.20, 0.205, 0.21), 0.0, 0.85), "Cover": ((0.26, 0.17, 0.08), 0.0, 0.8),
    "Locker": ((0.05, 0.12, 0.16), 0.3, 0.5), "Door": ((0.30, 0.10, 0.03), 0.2, 0.5), "Dark": ((0.012, 0.012, 0.016), 0.0, 0.95),
}

master_path = DEST + "/M_GT_Simple"
if lib.does_asset_exist(master_path):
    master = lib.load_asset(master_path)
else:
    master = assets.create_asset("M_GT_Simple", DEST, unreal.Material, unreal.MaterialFactoryNew())
    for i, (name, cls, prop) in enumerate([("Color", unreal.MaterialExpressionVectorParameter, unreal.MaterialProperty.MP_BASE_COLOR),
                                           ("Metallic", unreal.MaterialExpressionScalarParameter, unreal.MaterialProperty.MP_METALLIC),
                                           ("Roughness", unreal.MaterialExpressionScalarParameter, unreal.MaterialProperty.MP_ROUGHNESS)]):
        e = mel.create_material_expression(master, cls, -350, i * 200)
        e.set_editor_property("parameter_name", name)
        mel.connect_material_property(e, "", prop)
    mel.recompile_material(master)

made = {}
for name, (c, m, r) in MATS.items():
    path = f"{DEST}/MI_GT_{name}"
    mi = lib.load_asset(path) if lib.does_asset_exist(path) else assets.create_asset("MI_GT_" + name, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*c, 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", m)
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", r)
    made[name] = mi

out = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".fbx"): continue
    ui = unreal.FbxImportUI()
    ui.import_mesh, ui.import_materials, ui.import_textures, ui.import_as_skeletal = True, False, False, False
    ui.static_mesh_import_data.combine_meshes = True
    ui.static_mesh_import_data.auto_generate_collision = False
    ui.static_mesh_import_data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = os.path.join(SRC, f), DEST, f[:-4]
    t.automated, t.replace_existing, t.save, t.options = True, True, True, ui
    assets.import_asset_tasks([t])
    mesh = lib.load_asset(f"{DEST}/{f[:-4]}")
    slots = [str(s.material_slot_name) for s in mesh.static_materials]
    for i, s in enumerate(slots):
        if s in made: mesh.set_material(i, made[s])
    b = mesh.get_bounding_box()
    out.append(f"{f[:-4]}: slots {slots}, size {b.max - b.min}, min {b.min}")
lib.save_directory(DEST, only_if_is_dirty=False)
"\n".join(out)
