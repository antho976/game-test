"""Run in the editor. Imports Mara's outfit (made by Art/Characters/Mara/1..4) with the cloth materials Elias already uses.
Expects ELIAS_WORK to hold fbx/outfit.fbx and tex/T_Mara_*.png."""
import unreal, os
WORK = os.environ.get("ELIAS_WORK") or "__WORK__"; ROOT = "/Game/Characters/Mara/Outfit"; TEX = ROOT + "/Textures"; SHARED = "/Game/Characters/Elias/Outfit"
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); C = unreal.TextureCompressionSettings
SKEL = "/Game/Characters/MetaHumanCommon/Female/Medium/NormalWeight/Body/metahuman_base_skel"


def task(file, dest, name, options=None):
    t = unreal.AssetImportTask(); t.filename = file; t.destination_path = dest; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False
    if options: t.options = options
    tools.import_asset_tasks([t]); return unreal.load_asset(f"{dest}/{name}")


SETS = {"Jumper": ("M_EliasCloth", "T_Fabric_Knit_N", dict(WeaveTiling=40, WeaveStrength=0, CreaseTiling=2, CreaseStrength=.15, Fuzz=.75, FuzzBrightness=.32)), "Trousers": ("M_EliasCloth", "T_Fabric_Twill_N", dict(WeaveTiling=170, WeaveStrength=.3, CreaseTiling=3, CreaseStrength=.35, Fuzz=.5)), "Feet": ("M_EliasSolid", None, {}), "Hardware": ("M_EliasSolid", None, {})}
MI = {}
for s, (parent, weave, nums) in SETS.items():
    for k, comp, srgb in (("BC", C.TC_DEFAULT, True), ("N", C.TC_NORMALMAP, False), ("ORM", C.TC_MASKS, False)):
        t = task(f"{WORK}/tex/T_Mara_{s}_{k}.png", TEX, f"T_Mara_{s}_{k}"); t.set_editor_property("compression_settings", comp); t.set_editor_property("srgb", srgb)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if k == "N" else unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("virtual_texture_streaming", False); t.set_editor_property("flip_green_channel", False)
    name = "MI_Mara_" + s; path = f"{ROOT}/{name}"; i = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(name, ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, unreal.load_asset(f"{SHARED}/{parent}"))
    for p, k in (("BaseColor", "BC"), ("Normal", "N"), ("ORM", "ORM")): MEL.set_material_instance_texture_parameter_value(i, p, unreal.load_asset(f"{TEX}/T_Mara_{s}_{k}"))
    if weave: MEL.set_material_instance_texture_parameter_value(i, "Weave", unreal.load_asset(f"{SHARED}/Textures/{weave}"))
    for k, v in nums.items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    if s == "Hardware": MEL.set_material_instance_vector_parameter_value(i, "Glow", unreal.LinearColor(.25, 3.2, 3.6, 1))
    MEL.update_material_instance(i); MI[s] = i

o = unreal.FbxImportUI(); o.import_mesh = True; o.import_as_skeletal = True; o.import_materials = False; o.import_textures = False; o.import_animations = False; o.create_physics_asset = False; o.skeleton = unreal.load_asset(SKEL); o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; o.automated_import_should_detect_type = False
d = o.skeletal_mesh_import_data
for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, normal_generation_method=unreal.FBXNormalGenerationMethod.MIKK_T_SPACE, update_skeleton_reference_pose=False, use_t0_as_ref_pose=False, convert_scene=True).items(): d.set_editor_property(k, v)
mesh = task(f"{WORK}/fbx/outfit.fbx", ROOT, "SKM_Mara_Outfit", o); new = []
for m in mesh.get_editor_property("materials"): k = str(m.get_editor_property("material_slot_name")); new.append(unreal.SkeletalMaterial(material_interface=MI[k.replace("M_Mara_", "").split("_")[0]], material_slot_name=k))
mesh.set_editor_property("materials", new); lods = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); lods.regenerate_lod(mesh, 4, True, False)
EAL.save_directory(ROOT, only_if_is_dirty=False, recursive=True); b = mesh.get_bounds()
(mesh.get_editor_property("skeleton").get_name(), [m.get_editor_property("material_interface").get_name() for m in new], str(b.origin)[-70:], str(b.box_extent)[-70:], [lods.get_num_verts(mesh, i) for i in range(lods.get_lod_count(mesh))])
