"""Run in the editor after mara_build.py and mara_outfit.py. Makes the finished character: /Game/Characters/Mara/BP_Mara.
Her covered skin is removed from a copy of the body mesh, so it can never show through the clothes."""
import unreal
ROOT = "/Game/Characters/Mara"; EAL = unreal.EditorAssetLibrary; V = unreal.Vector; A, SEL, ED = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshSelection, unreal.GeometryScript_MeshEdits; log = []
last = lambda x: x[-1] if isinstance(x, tuple) else x
src = unreal.load_asset(f"{ROOT}/Built/Mara/Body/SKM_MHC_Mara_BodyMesh"); dst = f"{ROOT}/Outfit/SKM_Mara_Hands"
# Her arms in the rest pose, from the middle of the upper arm to the wrist: the sleeves are pushed up, so most of the forearm shows.
ELBOW, WRIST = V(30.7, 1.2, 113.4), V(42.2, -12.9, 99.6); START = ELBOW + (WRIST - ELBOW) * .18
if EAL.does_asset_exist(dst): EAL.delete_asset(dst)
EAL.duplicate_asset(src.get_path_name().split(".")[0], dst); body = unreal.load_asset(dst); T = unreal.GeometryScriptMeshSelectionType.TRIANGLES; OP = unreal.GeometryScriptCombineSelectionMode
for lod in range(unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).get_lod_count(body)):
    m = unreal.DynamicMesh(); A.copy_mesh_from_skeletal_mesh(src, m, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(lod_index=lod, lod_type=unreal.GeometryScriptLODType.SOURCE_MODEL)); before = m.get_triangle_count(); keep = []
    for s in (1, -1):
        f = lambda v: V(v.x * s, -v.y, v.z); d = f(WRIST) - f(ELBOW); r = [last(SEL.select_mesh_elements_with_plane(m, o, n, T, False, 1)) for o, n in ((f(START), d), (V(27 * s, 0, 0), V(s, 0, 0)))]; keep.append(last(SEL.combine_mesh_selections(r[0], r[1], OP.INTERSECTION)))      # Unreal's Y runs the other way from Blender's
    k = last(SEL.invert_mesh_selection(m, last(SEL.combine_mesh_selections(keep[0], keep[1], OP.ADD)), False)); ED.delete_selected_triangles_from_mesh(m, k, False)
    o = unreal.GeometryScriptCopyMeshToAssetOptions(); o.enable_recompute_normals = False; o.enable_recompute_tangents = False; o.replace_materials = False; o.use_original_vertex_order = False; o.emit_transaction = False
    A.copy_mesh_to_skeletal_mesh(m, body, o, unreal.GeometryScriptMeshWriteLOD(lod_index=lod)); log.append(f"lod {lod}: {before} -> {m.get_triangle_count()}")
EAL.save_loaded_asset(body)

# Eyebrow strands are too fine and pale to read from a few metres away
G = f"{ROOT}/Built/Mara/Grooms/"; MEL = unreal.MaterialEditingLibrary; brows = [a.split(".")[0] for a in EAL.list_assets(G, recursive=False) if "Eyebrows" in a]
for a in brows:
    x = unreal.load_asset(a)
    if isinstance(x, unreal.GroomAsset):
        new = []
        for r in x.get_editor_property("hair_groups_rendering"): s = r.get_editor_property("geometry_settings"); s.set_editor_property("hair_width", .0115); s.set_editor_property("hair_width_override", True); r.set_editor_property("geometry_settings", s); new.append(r)
        x.set_editor_property("hair_groups_rendering", new); EAL.save_loaded_asset(x); log.append("brows " + x.get_name())
    elif isinstance(x, unreal.MaterialInstanceConstant): MEL.set_material_instance_scalar_parameter_value(x, "hairMelanin", .80); MEL.set_material_instance_scalar_parameter_value(x, "WhiteAmount", .03); MEL.update_material_instance(x); EAL.save_loaded_asset(x); log.append("brow colour " + x.get_name())

path = f"{ROOT}/BP_Mara"
if EAL.does_asset_exist(path): EAL.delete_asset(path)
EAL.duplicate_asset(f"{ROOT}/Built/Mara/BP_Mara", path); bp = unreal.load_asset(path); sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); L = unreal.SubobjectDataBlueprintFunctionLibrary
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    c = L.get_object(L.get_data(h))
    if isinstance(c, unreal.SkeletalMeshComponent) and c.get_name().startswith("Body"): c.set_skeletal_mesh_asset(body); handle = h
p = unreal.AddNewSubobjectParams(); p.parent_handle = handle; p.new_class = unreal.SkeletalMeshComponent; p.blueprint_context = bp; h, why = sub.add_new_subobject(p); sub.rename_subobject(h, unreal.Text("Torso")); t = L.get_object(L.get_data(h)); t.set_skeletal_mesh_asset(unreal.load_asset(f"{ROOT}/Outfit/SKM_Mara_Outfit")); t.set_editor_property("use_attach_parent_bound", True)      # "Torso" is the name MetaHuman links to the body's pose
unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp); log.append(f"{t.get_name()} {why}"); log
