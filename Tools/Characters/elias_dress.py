"""Run in the editor after elias_build.py and elias_outfit.py. Makes the playable look: /Game/Characters/Elias/BP_Elias.
His covered skin is removed from a copy of the body mesh, so it can never show through the clothes."""
import unreal
ROOT = "/Game/Characters/Elias"; EAL = unreal.EditorAssetLibrary; V = unreal.Vector; A, SEL, ED = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshSelection, unreal.GeometryScript_MeshEdits; log = []
src = unreal.load_asset(f"{ROOT}/Built/Elias/Body/SKM_MHC_Elias_BodyMesh"); dst = f"{ROOT}/Outfit/SKM_Elias_Hands"
if EAL.does_asset_exist(dst): EAL.delete_asset(dst)
EAL.duplicate_asset(src.get_path_name().split(".")[0], dst); body = unreal.load_asset(dst); count = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(body); T = unreal.GeometryScriptMeshSelectionType.TRIANGLES; OP = unreal.GeometryScriptCombineSelectionMode
for lod in range(count):
    m = unreal.DynamicMesh(); A.copy_mesh_from_skeletal_mesh(src, m, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(lod_index=lod, lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL)); before = m.get_triangle_count(); keep = []
    for s in (1, -1):                                    # each hand, and the wrist as far up as the cuff can show
        plane = lambda o, n: SEL.select_mesh_elements_with_plane(m, o, n, T, False, 1)
        r = [plane(V(50.8 * s, 16.3, 108) - V(50.3 * s, 61.6, -60.5) * .082, V(50.3 * s, 61.6, -60.5)), plane(V(38 * s, 0, 0), V(s, 0, 0))]; r = [x[-1] if isinstance(x, tuple) else x for x in r]; c = SEL.combine_mesh_selections(r[0], r[1], OP.INTERSECTION); keep.append(c[-1] if isinstance(c, tuple) else c)
    k = SEL.combine_mesh_selections(keep[0], keep[1], OP.ADD); k = k[-1] if isinstance(k, tuple) else k; k = SEL.invert_mesh_selection(m, k, False); k = k[-1] if isinstance(k, tuple) else k; ED.delete_selected_triangles_from_mesh(m, k, False); o = unreal.GeometryScriptCopyMeshToAssetOptions(); o.enable_recompute_normals = False; o.enable_recompute_tangents = False; o.replace_materials = False; o.use_original_vertex_order = False; o.emit_transaction = False
    x = A.copy_mesh_to_skeletal_mesh(m, body, o, unreal.GeometryScriptMeshWriteLOD(lod_index=lod)); log.append(f"lod {lod}: {before} -> {m.get_triangle_count()} {x[-1] if isinstance(x, tuple) else x}")
EAL.save_loaded_asset(body)

# Eyebrow strands are too fine and pale to read from the game camera
G = f"{ROOT}/Built/Elias/Grooms/"; MEL = unreal.MaterialEditingLibrary; g = unreal.load_asset(G + "Eyebrows_M_Thick"); new = []
for r in g.get_editor_property("hair_groups_rendering"): s = r.get_editor_property("geometry_settings"); s.set_editor_property("hair_width", .0150); s.set_editor_property("hair_width_override", True); r.set_editor_property("geometry_settings", s); new.append(r)
g.set_editor_property("hair_groups_rendering", new); EAL.save_loaded_asset(g)
for n in ("MI_WI_Eyebrows_M_Thick_Hair", "MI_WI_Eyebrows_M_Thick_Facial_Hair"): m = unreal.load_asset(G + n); MEL.set_material_instance_scalar_parameter_value(m, "hairMelanin", .90); MEL.set_material_instance_scalar_parameter_value(m, "WhiteAmount", .04); MEL.update_material_instance(m); EAL.save_loaded_asset(m)

path = f"{ROOT}/BP_Elias"
if EAL.does_asset_exist(path): EAL.delete_asset(path)
EAL.duplicate_asset(f"{ROOT}/Built/Elias/BP_Elias", path); bp = unreal.load_asset(path); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); L = unreal.SubobjectDataBlueprintFunctionLibrary; outfit = unreal.load_asset(f"{ROOT}/Outfit/SKM_Elias_Outfit")
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    c = L.get_object(L.get_data(h))
    if isinstance(c, unreal.SkeletalMeshComponent) and c.get_name().startswith("Body"): c.set_skeletal_mesh_asset(body); handle = h
p = unreal.AddNewSubobjectParams(); p.parent_handle = handle; p.new_class = unreal.SkeletalMeshComponent; p.blueprint_context = bp; h, why = sub.add_new_subobject(p); sub.rename_subobject(h, unreal.Text("Torso")); t = L.get_object(L.get_data(h)); t.set_skeletal_mesh_asset(outfit); t.set_editor_property("use_attach_parent_bound", True)      # "Torso" is the name MetaHuman links to the body's pose
unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp); log.append(f"{t.get_name()} {why}"); log

# Simpler versions for distance: the full outfit is about 138,000 triangles
lods = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); ok = lods.regenerate_lod(outfit, 4, True, False); EAL.save_loaded_asset(outfit); log.append(f"outfit levels of detail: {ok} {[lods.get_num_verts(outfit, i) for i in range(lods.get_lod_count(outfit))]}"); log
