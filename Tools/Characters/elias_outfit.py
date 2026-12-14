"""Run in the editor. Imports Elias's outfit (made by Art/Characters/Elias/0..7) and builds its materials.
Expects ELIAS_WORK to hold fbx/outfit.fbx and tex/T_Elias_*.png."""
import unreal, os
WORK = os.environ.get("ELIAS_WORK") or "__WORK__"; ROOT = "/Game/Characters/Elias/Outfit"; TEX = ROOT + "/Textures"
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); P = unreal.MaterialProperty; C = unreal.TextureCompressionSettings
SKEL = "/Game/Characters/MetaHumanCommon/Female/Medium/NormalWeight/Body/metahuman_base_skel"


def task(file, dest, name, options=None):
    t = unreal.AssetImportTask(); t.filename = file; t.destination_path = dest; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False
    if options: t.options = options
    tools.import_asset_tasks([t]); return unreal.load_asset(f"{dest}/{name}")


for s in ("Jacket", "Trousers", "Shirt", "Boots", "Hardware"):
    for k, comp, srgb in (("BC", C.TC_DEFAULT, True), ("N", C.TC_NORMALMAP, False), ("ORM", C.TC_MASKS, False)):
        t = task(f"{WORK}/tex/T_Elias_{s}_{k}.png", TEX, f"T_Elias_{s}_{k}"); t.set_editor_property("compression_settings", comp); t.set_editor_property("srgb", srgb)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if k == "N" else unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property("virtual_texture_streaming", False); t.set_editor_property("flip_green_channel", False)
FAB = "/MetaHumanCharacter/Optional/Clothing/Common/Materials/Textures/Clothing/"; found = {a.split("/")[-1].split(".")[0]: a for a in EAL.list_assets("/MetaHumanCharacter/Optional/Clothing/Common", recursive=True)}
for src, dst in (("micro_weave_plain_normal", "T_Fabric_Canvas_N"), ("micro_weave_denim_N", "T_Fabric_Twill_N"), ("micro_knit_front_N", "T_Fabric_Knit_N"), ("crease_a_tileable_N", "T_Fabric_Creases_N")):
    if not EAL.does_asset_exist(f"{TEX}/{dst}"): EAL.duplicate_asset(found[src].split(".")[0], f"{TEX}/{dst}")
    d = unreal.load_asset(f"{TEX}/{dst}"); d.set_editor_property("virtual_texture_streaming", False)


def master(name, cloth):
    path = f"{ROOT}/{name}"; m = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(name, ROOT, unreal.Material, unreal.MaterialFactoryNew()); MEL.delete_all_material_expressions(m)
    m.set_editor_property("used_with_skeletal_mesh", True); m.set_editor_property("used_with_morph_targets", True); m.set_editor_property("two_sided", cloth)
    if cloth: m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLOTH)
    n = lambda c, x, y: MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
    def link(a, o, b, i): assert MEL.connect_material_expressions(a, o, b, i), (a.get_name(), o, b.get_name(), i)
    def tex(p, default, kind, y):
        t = n("TextureSampleParameter2D", -1400, y); t.set_editor_property("parameter_name", p); t.set_editor_property("texture", unreal.load_asset(f"{TEX}/{default}")); t.set_editor_property("sampler_type", kind); return t
    def num(p, v, y, x=-1400): e = n("ScalarParameter", x, y); e.set_editor_property("parameter_name", p); e.set_editor_property("default_value", v); return e
    def op(c, a, ao, b, bo, x, y): e = n(c, x, y); link(a, ao, e, "A"); link(b, bo, e, "B"); return e
    T = unreal.MaterialSamplerType; bc = tex("BaseColor", "T_Elias_Jacket_BC", T.SAMPLERTYPE_COLOR, -600); nm = tex("Normal", "T_Elias_Jacket_N", T.SAMPLERTYPE_NORMAL, 0); orm = tex("ORM", "T_Elias_Jacket_ORM", T.SAMPLERTYPE_MASKS, 600)
    wet = num("Wetness", 0.0, 1000); one = n("Constant", -1400, 1150); one.set_editor_property("r", 1.0)
    dark = n("LinearInterpolate", -700, -500); link(one, "", dark, "A"); k = num("WetDarkening", .52 if cloth else .8, 1250); link(k, "", dark, "B"); link(wet, "", dark, "Alpha"); col = op("Multiply", bc, "RGB", dark, "", -500, -600)
    MEL.connect_material_property(col, "", P.MP_BASE_COLOR); ro = n("LinearInterpolate", -700, 600); link(orm, "G", ro, "A"); w = num("WetRoughness", .34 if cloth else .16, 1350); link(w, "", ro, "B"); link(wet, "", ro, "Alpha"); MEL.connect_material_property(ro, "", P.MP_ROUGHNESS)
    MEL.connect_material_property(orm, "R", P.MP_AMBIENT_OCCLUSION); MEL.connect_material_property(orm, "B", P.MP_METALLIC)
    if cloth:
        uv = n("TextureCoordinate", -1900, 250); tl = num("WeaveTiling", 60, 350, -1900); u2 = op("Multiply", uv, "", tl, "", -1700, 300); d = tex("Weave", "T_Fabric_Canvas_N", T.SAMPLERTYPE_NORMAL, 300); link(u2, "", d, "UVs")
        flat = n("Constant3Vector", -1100, 420); flat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 0)); st = num("WeaveStrength", .6, 500); l = n("LinearInterpolate", -900, 300); link(flat, "", l, "A"); link(d, "RGB", l, "B"); link(st, "", l, "Alpha")
        b = n("MaterialFunctionCall", -600, 100); b.set_editor_property("material_function", unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals")); link(nm, "RGB", b, "BaseNormal"); link(l, "", b, "AdditionalNormal")
        ct = num("CreaseTiling", 3, 700, -1900); u3 = op("Multiply", uv, "", ct, "", -1700, 700); cr = tex("Creases", "T_Fabric_Creases_N", T.SAMPLERTYPE_NORMAL, 1700); link(u3, "", cr, "UVs"); cs = num("CreaseStrength", .5, 1900); l2 = n("LinearInterpolate", -900, 1700); link(flat, "", l2, "A"); link(cr, "RGB", l2, "B"); link(cs, "", l2, "Alpha")
        b2 = n("MaterialFunctionCall", -400, 200); b2.set_editor_property("material_function", unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals")); link(b, "", b2, "BaseNormal"); link(l2, "", b2, "AdditionalNormal"); MEL.connect_material_property(b2, "", P.MP_NORMAL)
        fz = num("FuzzBrightness", .18, 1500); fc = op("Multiply", col, "", fz, "", -400, 1500); MEL.connect_material_property(fc, "", P.MP_SUBSURFACE_COLOR); fa = num("Fuzz", .45, 1600); MEL.connect_material_property(fa, "", P.MP_CUSTOM_DATA0)
    else:
        MEL.connect_material_property(nm, "RGB", P.MP_NORMAL); gl = n("VectorParameter", -900, 1500); gl.set_editor_property("parameter_name", "Glow"); gl.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0))
        # only the chip's small lamp is a saturated orange, so it can be picked out by colour
        sub = n("Subtract", -900, 1300); link(bc, "R", sub, "A"); link(bc, "B", sub, "B"); th = n("Constant", -1100, 1400); th.set_editor_property("r", .80); s2 = op("Subtract", sub, "", th, "", -700, 1300); g = n("Constant", -900, 1420); g.set_editor_property("r", 20.0); s3 = op("Multiply", s2, "", g, "", -500, 1300); sat = n("Saturate", -350, 1300); link(s3, "", sat, ""); e = op("Multiply", sat, "", gl, "", -200, 1400); MEL.connect_material_property(e, "", P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); return m


def inst(s, parent, weave=None, **num):
    name = "MI_Elias_" + s; path = f"{ROOT}/{name}"; i = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(name, ROOT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, parent)
    for p, k in (("BaseColor", "BC"), ("Normal", "N"), ("ORM", "ORM")): MEL.set_material_instance_texture_parameter_value(i, p, unreal.load_asset(f"{TEX}/T_Elias_{s}_{k}"))
    if weave: MEL.set_material_instance_texture_parameter_value(i, "Weave", unreal.load_asset(f"{TEX}/{weave}"))
    for k, v in num.items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    MEL.update_material_instance(i); return i


# Built once: emptying a material that is already loaded crashes the editor. Delete the two assets first to build them again.
ready = lambda n, cloth: unreal.load_asset(f"{ROOT}/{n}") if EAL.does_asset_exist(f"{ROOT}/{n}") else master(n, cloth)
cloth, solid = ready("M_EliasCloth", True), ready("M_EliasSolid", False)
MI = {"Jacket": inst("Jacket", cloth, "T_Fabric_Canvas_N", WeaveTiling=210, WeaveStrength=.45, CreaseTiling=3.2, CreaseStrength=.55), "Trousers": inst("Trousers", cloth, "T_Fabric_Twill_N", WeaveTiling=190, WeaveStrength=.45, CreaseTiling=3, CreaseStrength=.45), "Shirt": inst("Shirt", cloth, "T_Fabric_Knit_N", WeaveTiling=60, WeaveStrength=.4, Fuzz=.6, CreaseTiling=1.5, CreaseStrength=.35), "Boots": inst("Boots", solid), "Hardware": inst("Hardware", solid)}
MEL.set_material_instance_vector_parameter_value(MI["Hardware"], "Glow", unreal.LinearColor(6, 1.6, .15, 1)); MEL.update_material_instance(MI["Hardware"])

o = unreal.FbxImportUI(); o.import_mesh = True; o.import_as_skeletal = True; o.import_materials = False; o.import_textures = False; o.import_animations = False; o.create_physics_asset = False; o.skeleton = unreal.load_asset(SKEL); o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; o.automated_import_should_detect_type = False
d = o.skeletal_mesh_import_data; d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); d.set_editor_property("normal_generation_method", unreal.FBXNormalGenerationMethod.MIKK_T_SPACE); d.set_editor_property("update_skeleton_reference_pose", False); d.set_editor_property("use_t0_as_ref_pose", False); d.set_editor_property("convert_scene", True)
mesh = task(f"{WORK}/fbx/outfit.fbx", ROOT, "SKM_Elias_Outfit", o); mats = mesh.get_editor_property("materials")
new = []
for m in mats:                                           # the list holds copies, so it is built again and set as a whole
    k = str(m.get_editor_property("material_slot_name")); new.append(unreal.SkeletalMaterial(material_interface=MI[k.replace("M_Elias_", "").split("_")[0]], material_slot_name=k))
mats = new; mesh.set_editor_property("materials", mats); lods = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); lods.regenerate_lod(mesh, 4, True, False); EAL.save_directory(ROOT, only_if_is_dirty=False, recursive=True)
b = mesh.get_bounds(); (str(mesh.get_editor_property("skeleton").get_path_name()), [str(m.get_editor_property("material_slot_name")) + " " + m.get_editor_property("material_interface").get_name() for m in mats], str(b.origin), str(b.box_extent))
