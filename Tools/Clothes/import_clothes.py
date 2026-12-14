"""Run in the editor through import.sh. Brings in the folded outfit of one character (fold.py, paint.py) and dresses it in the
fabric material made here. The old outfit stays where it was; shirt, boots, shoes and metal keep their materials from it."""
import unreal, os
WORK, WHO = "__WORK__", "__WHO__"; ROOT = "/Game/Characters/Clothes"; HOME = f"{ROOT}/{WHO}"; OLD = f"/Game/Characters/{WHO}/Outfit"; FAB = "/Game/Characters/Elias/Outfit/Textures"
EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); P = unreal.MaterialProperty; C = unreal.TextureCompressionSettings; T = unreal.MaterialSamplerType
SKEL = "/Game/Characters/MetaHumanCommon/Female/Medium/NormalWeight/Body/metahuman_base_skel"; D = WORK + "/" + WHO.lower()


def task(file, dest, name, options=None):
    t = unreal.AssetImportTask(); t.filename = file; t.destination_path = dest; t.destination_name = name; t.automated = True; t.replace_existing = True; t.save = False
    if options: t.options = options
    tools.import_asset_tasks([t]); return unreal.load_asset(f"{dest}/{name}")


def master():
    """Woven or knitted cloth: baked folds for standing and for bent limbs, the weave on top, loose fibres catching the light."""
    path = f"{ROOT}/M_Cloth"
    if EAL.does_asset_exist(path): return unreal.load_asset(path)
    m = tools.create_asset("M_Cloth", ROOT, unreal.Material, unreal.MaterialFactoryNew()); m.set_editor_property("used_with_skeletal_mesh", True); m.set_editor_property("used_with_morph_targets", True); m.set_editor_property("two_sided", True); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLOTH)
    y = [0]
    def n(c, **k):
        y[0] += 160; e = MEL.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), -1600 + (y[0] // 1600) * 260 % 1500, y[0] % 1600)
        for a, b in k.items(): e.set_editor_property(a, b)
        return e
    def link(a, b, i, o=""): assert MEL.connect_material_expressions(a[0] if isinstance(a, tuple) else a, a[1] if isinstance(a, tuple) else o, b, i), (a, b.get_name(), i)
    def op(c, a, b): e = n(c); link(a, e, "A"); link(b, e, "B"); return e
    def num(p, v): return n("ScalarParameter", parameter_name=p, default_value=v)
    def mix(a, b, t): e = n("LinearInterpolate"); link(a, e, "A"); link(b, e, "B"); link(t, e, "Alpha"); return e
    def tex(p, asset, kind, uv=None):
        t = n("TextureSampleParameter2D", parameter_name=p, texture=unreal.load_asset(asset), sampler_type=kind)
        if uv: link(uv, t, "UVs")
        return t
    def rgb(t): return (t, "RGB")
    def call(f, **k):
        e = n("MaterialFunctionCall", material_function=unreal.load_asset(f))
        for a, b in k.items(): link(b, e, a)
        return e
    one = n("Constant", r=1.0); flat = n("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)); uv = n("TextureCoordinate")
    bc = tex("BaseColor", f"{HOME}/T_{WHO}_Trousers_BC", T.SAMPLERTYPE_COLOR); nm = tex("Normal", f"{HOME}/T_{WHO}_Trousers_N", T.SAMPLERTYPE_NORMAL); nb = tex("NormalBent", f"{HOME}/T_{WHO}_Trousers_Bent", T.SAMPLERTYPE_NORMAL); orm = tex("ORM", f"{HOME}/T_{WHO}_Trousers_ORM", T.SAMPLERTYPE_MASKS); limbs = tex("Limbs", f"{HOME}/T_{WHO}_Trousers_Limbs", T.SAMPLERTYPE_MASKS)
    bend = n("VectorParameter", parameter_name="Bend", default_value=unreal.LinearColor(0, 0, 0, 0), use_custom_primitive_data=True, primitive_data_index=0)
    much = None
    for k in "RGBA": a = op("Multiply", (limbs, k), (bend, k)); much = op("Add", much, a) if much else a
    much1 = n("Saturate"); link(much, much1, ""); folds = mix(rgb(nm), rgb(nb), much1); strong = num("FoldStrength", 1.0); sxy = n("ComponentMask", r=True, g=True, b=False, a=False); link(folds, sxy, ""); sz = n("ComponentMask", r=False, g=False, b=True, a=False); link(folds, sz, ""); sxy = op("Multiply", sxy, strong); big = n("AppendVector"); link(sxy, big, "A"); link(sz, big, "B")
    weave = tex("Weave", f"{FAB}/T_Fabric_Canvas_N", T.SAMPLERTYPE_NORMAL, op("Multiply", uv, num("WeaveTiling", 200))); BLEND = "/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals"
    n1 = call(BLEND, BaseNormal=big, AdditionalNormal=mix(flat, rgb(weave), num("WeaveStrength", .6)))
    crease = tex("Creases", f"{FAB}/T_Fabric_Creases_N", T.SAMPLERTYPE_NORMAL, op("Multiply", uv, num("CreaseTiling", 3))); n2 = call(BLEND, BaseNormal=n1, AdditionalNormal=mix(flat, rgb(crease), num("CreaseStrength", .3)))
    MEL.connect_material_property(n2, "", P.MP_NORMAL)
    # between the threads it is darker: the weave's slope stands in for its depth
    slope = op("Subtract", one, (weave, "B")); deep = n("Saturate"); link(op("Multiply", slope, num("ThreadShade", 2.5)), deep, ""); shade = op("Subtract", one, op("Multiply", deep, num("ThreadDark", .45)))
    wet = num("Wetness", 0.0); dark = mix(one, num("WetDarkening", .52), wet); col = op("Multiply", op("Multiply", op("Multiply", rgb(bc), n("VectorParameter", parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))), shade), dark)
    MEL.connect_material_property(col, "", P.MP_BASE_COLOR); MEL.connect_material_property(mix((orm, "G"), num("WetRoughness", .34), wet), "", P.MP_ROUGHNESS); MEL.connect_material_property(op("Multiply", (orm, "R"), shade), "", P.MP_AMBIENT_OCCLUSION); MEL.connect_material_property(num("Specular", .35), "", P.MP_SPECULAR)
    MEL.connect_material_property(op("Multiply", col, num("FuzzBrightness", .4)), "", P.MP_SUBSURFACE_COLOR); MEL.connect_material_property(num("Fuzz", .45), "", P.MP_CUSTOM_DATA0); MEL.recompile_material(m); return m


TOP = dict(Elias="Jacket").get(WHO, "Jumper"); SETS = {TOP: None, "Trousers": None}
LOOK = {"Elias": {"Jacket": ("Canvas", dict(WeaveTiling=210, WeaveStrength=.8, CreaseTiling=3.2, CreaseStrength=.55, Fuzz=.35, ThreadDark=.40)), "Trousers": ("Twill", dict(WeaveTiling=190, WeaveStrength=.8, CreaseTiling=3, CreaseStrength=.4, Fuzz=.25, ThreadDark=.45))},
        "Lily": {"Jumper": ("Knit", dict(WeaveTiling=95, WeaveStrength=.8, CreaseTiling=2, CreaseStrength=.1, Fuzz=.6, FuzzBrightness=.5, ThreadDark=.5)), "Trousers": ("Twill", dict(WeaveTiling=150, WeaveStrength=.8, CreaseTiling=3, CreaseStrength=.2, Fuzz=.25, ThreadDark=.45))},
        "Mara": {"Jumper": ("Knit", dict(WeaveTiling=95, WeaveStrength=.8, CreaseTiling=2, CreaseStrength=.1, Fuzz=.6, FuzzBrightness=.5, ThreadDark=.5)), "Trousers": ("Twill", dict(WeaveTiling=150, WeaveStrength=.8, CreaseTiling=3, CreaseStrength=.2, Fuzz=.25, ThreadDark=.45))}}[WHO]
for s in SETS:
    for k, file, comp, srgb in (("BC", f"idle/tex/T_{WHO}_{s}_BC", C.TC_DEFAULT, True), ("N", f"idle/tex/T_{WHO}_{s}_N", C.TC_NORMALMAP, False), ("Bent", f"bent/tex/T_{WHO}_{s}_N", C.TC_NORMALMAP, False), ("ORM", f"idle/tex/T_{WHO}_{s}_ORM", C.TC_MASKS, False), ("Limbs", f"idle/tex/T_{WHO}_{s}_Limbs", C.TC_MASKS, False)):
        t = task(f"{D}/{file}.png", HOME, f"T_{WHO}_{s}_{k}"); t.set_editor_property("compression_settings", comp); t.set_editor_property("srgb", srgb); t.set_editor_property("virtual_texture_streaming", False); t.set_editor_property("flip_green_channel", False)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if k in ("N", "Bent") else unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
cloth = master(); MI = {}
for s in SETS:
    path = f"{HOME}/MI_{WHO}_{s}"; i = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(f"MI_{WHO}_{s}", HOME, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, cloth); weave, nums = LOOK[s]
    for p, k in (("BaseColor", "BC"), ("Normal", "N"), ("NormalBent", "Bent"), ("ORM", "ORM"), ("Limbs", "Limbs")): MEL.set_material_instance_texture_parameter_value(i, p, unreal.load_asset(f"{HOME}/T_{WHO}_{s}_{k}"))
    MEL.set_material_instance_texture_parameter_value(i, "Weave", unreal.load_asset(f"{FAB}/T_Fabric_{weave}_N"))
    for k, v in nums.items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    MEL.update_material_instance(i); MI[s] = i
if WHO == "Elias":                                       # the people in the street wear his jacket in other colours
    for name, tint in (("MI_CoatA", (.34, .40, .50)), ("MI_CoatB", (1.05, .72, .48)), ("MI_CoatC", (.55, .56, .50))):
        path = f"{HOME}/{name}"; i = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(name, HOME, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, MI["Jacket"]); MEL.set_material_instance_vector_parameter_value(i, "Tint", unreal.LinearColor(*tint, 1)); MEL.update_material_instance(i)
o = unreal.FbxImportUI(); o.import_mesh = True; o.import_as_skeletal = True; o.import_materials = False; o.import_textures = False; o.import_animations = False; o.create_physics_asset = False; o.skeleton = unreal.load_asset(SKEL); o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH; o.automated_import_should_detect_type = False
d = o.skeletal_mesh_import_data
for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, normal_generation_method=unreal.FBXNormalGenerationMethod.MIKK_T_SPACE, update_skeleton_reference_pose=False, use_t0_as_ref_pose=False, convert_scene=True, import_morph_targets=True).items(): d.set_editor_property(k, v)
mesh = task(f"{D}/outfit.fbx", HOME, f"SKM_{WHO}_Clothes", o); new = []
for m in mesh.get_editor_property("materials"):
    k = str(m.get_editor_property("material_slot_name")); s = k.replace(f"M_{WHO}_", "").split("_")[0]; new.append(unreal.SkeletalMaterial(material_interface=MI.get(s) or unreal.load_asset(f"{OLD}/MI_{WHO}_{s}"), material_slot_name=k))
mesh.set_editor_property("materials", new); lods = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); lods.regenerate_lod(mesh, 4, True, False)
EAL.save_directory(ROOT, only_if_is_dirty=False, recursive=True)
(mesh.get_editor_property("skeleton").get_name(), [m.get_editor_property("material_interface").get_name() for m in new], [x.get_name() for x in mesh.get_editor_property("morph_targets")], [lods.get_num_verts(mesh, i) for i in range(lods.get_lod_count(mesh))], str(mesh.get_bounds().box_extent)[-60:])
