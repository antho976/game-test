# A knitted balaclava with an opening for the eyes, for the people who have no face of their own yet. Made from the shape of the head it is worn on:
# a piece with the eyes and the skin round them (SKM_Eyes), and over it the wool (SKM_Balaclava):
# the skin alone, the ears and the face smoothed under the wool, and everything moved out by its thickness.
# Run without a window: Tools/engine-slot.sh $UE/Binaries/Linux/UnrealEditor-Cmd GameTest.uproject -run=pythonscript -script=Tools/Editor/make_balaclava.py -EnablePlugins=GeometryScripting -AllowCommandletRendering -RenderOffscreen -unattended
import unreal
OUT = "/Game/Characters/Extras"; HEAD = "/Game/Characters/Elias/Built/Elias/Face/SKM_MHC_Elias_FaceMesh"
lib, tools, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
say = lambda *a: unreal.log_warning("BALACLAVA " + " ".join(str(x) for x in a))
A, M, Q, S, D, N, O, C = (getattr(unreal, "GeometryScript_" + n) for n in ("AssetUtils", "Materials", "MeshQueries", "MeshSelection", "MeshDeformers", "Normals", "MeshModeling", "NewAssetUtils"))
head = unreal.load_asset(HEAD); LOD = 1

def part(*numbers):
    """Parts of the head. They are numbered as they are drawn: 0 the skin, 2 and 3 the eyes."""
    m = unreal.DynamicMesh(); lod = unreal.GeometryScriptMeshReadLOD(); lod.lod_index = LOD; lod.lod_type = unreal.GeometryScriptLODType.RENDER_DATA
    A.copy_mesh_from_skeletal_mesh(head, m, unreal.GeometryScriptCopyMeshFromAssetOptions(), lod)
    for i in range(20):
        if i not in numbers: M.delete_triangles_by_material_id(m, i)
    return m
def box(m):
    b = Q.get_mesh_bounding_box(m); return b.min, b.max

eyes = [box(part(s)) for s in (2, 3)]; say("eyes", eyes)
mid = [sum((lo.to_tuple()[k] + hi.to_tuple()[k]) / 2 for lo, hi in eyes) / 2 for k in range(3)]; say("between the eyes", mid)
EX, EY, EZ = mid
wool = part(0); loops = lambda: next(x for x in (lambda v: v if isinstance(v, (tuple, list)) else [v])(Q.get_num_open_border_loops(wool)) if isinstance(x, int) and not isinstance(x, bool)); say("skin", wool.get_triangle_count(), "open edges", Q.get_num_open_border_edges(wool), "in loops", loops())
# The head as it is drawn is cut open along the seams of its texture. Sewn shut first, or smoothing pulls a slit open down the back of the wool.
w = unreal.GeometryScriptWeldEdgesOptions(); w.set_editor_property("tolerance", .01); w.set_editor_property("only_unique_pairs", False)
unreal.GeometryScript_MeshRepair.weld_mesh_edges(wool, w); say("sewn: open edges", Q.get_num_open_border_edges(wool), "in loops", loops())

def smooth(a, b, times):
    got = S.select_mesh_elements_in_box(wool, unreal.Box(unreal.Vector(*a), unreal.Vector(*b)), unreal.GeometryScriptMeshSelectionType.VERTICES)
    sel = next(x for x in (got if isinstance(got, (tuple, list)) else [got]) if isinstance(x, unreal.GeometryScriptMeshSelection))
    o = unreal.GeometryScriptIterativeMeshSmoothingOptions(); o.num_iterations = times; o.alpha = .5
    D.apply_iterative_smoothing_to_mesh(wool, sel, o)
for side in (-1, 1):
    x = sorted((EX + side * 6.4, EX + side * 13))
    smooth((x[0], EY - 18, EZ - 8), (x[1], EY - 5.5, EZ + 6), 160)         # the ears lie flat under it
smooth((EX - 5, EY - 4, EZ - 11.5), (EX + 5, EY + 9, EZ - 2.6), 14)        # nose, lips and chin show through, softly
# Only what the opening shows is kept of the head itself: nothing can come through the wool.
face = part(0, 2, 3, 4, 5, 6)
got = S.select_mesh_elements_in_box(face, unreal.Box(unreal.Vector(EX - 7.2, EY - 7, EZ - 2.5), unreal.Vector(EX + 7.2, EY + 9, EZ + 2.5)), unreal.GeometryScriptMeshSelectionType.TRIANGLES, True, 1)
E_ = unreal.GeometryScript_MeshEdits; E_.delete_selected_triangles_from_mesh(face, next(x for x in (got if isinstance(got, (tuple, list)) else [got]) if isinstance(x, unreal.GeometryScriptMeshSelection))); say("eyes piece", face.get_triangle_count())
smooth((EX - 20, EY - 30, EZ - 40), (EX + 20, EY + 20, EZ + 30), 3)
o = unreal.GeometryScriptMeshOffsetOptions(); o.offset_distance = .38; o.fixed_boundary = False; O.apply_mesh_offset(wool, o)
N.recompute_normals(wool, unreal.GeometryScriptCalculateNormalsOptions())

# ---- the wool
name = "M_Balaclava"; p = f"{OUT}/Materials/{name}"
if lib.does_asset_exist(p): m = lib.load_asset(p); mel.delete_all_material_expressions(m)
else: m = tools.create_asset(name, OUT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
for k, v in dict(blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, tangent_space_normal=False, used_with_skeletal_mesh=True).items(): m.set_editor_property(k, v)
E = lambda c, x, y: mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + c), x, y)
def code(text, out, inputs, x, y):
    e = E("Custom", x, y); e.set_editor_property("code", text); e.set_editor_property("output_type", getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % out))
    ins = []
    for n in inputs: i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    e.set_editor_property("inputs", ins)
    for n, (src, pin) in inputs.items(): mel.connect_material_expressions(src, pin, e, n)
    return e
at = E("PreSkinnedPosition", -1400, 0); P = E("VertexInterpolator", -1200, 0); mel.connect_material_expressions(at, "", P, "")
# How far from the edge of the opening, in centimetres.
d = code(f"float2 q = abs(float2(P.x - ({EX:.3f}), P.z - ({EZ - .15:.3f}) - .035 * (P.x - ({EX:.3f})) * (P.x - ({EX:.3f})) * -.3)) - float2(5.5, 1.75) + 1.55; float d = length(max(q, 0)) + min(max(q.x, q.y), 0) - 1.55; float low = P.z - ({EZ - 18.5:.3f}) + .12 * P.y; return min(P.y > {EY - 5:.3f} ? d : 10, low);", 1, {"P": (P, "")}, -950, 0)
h = code(f"""float a = atan2(P.x - ({EX:.3f}), P.y - ({EY - 9:.3f})) * 9.0;
float f = saturate(1.6 - 3.2 * max(fwidth(a), fwidth(P.z)) / .80);
float rib = pow(.5 + .5 * cos(6.2832 * a / .80), .7), row = .5 + .5 * cos(6.2832 * (P.z / .48 + .5 * rib));
float knit = lerp(.55, rib * (.78 + .22 * row), f);
float hem = .5 + .5 * cos(6.2832 * (D - .12) / .34);
return lerp(.35 + .75 * hem, knit, smoothstep(.45, .62, D));""", 1, {"P": (P, ""), "D": (d, "")}, -700, 150)
wp, vn, cam = E("WorldPosition", -950, 420), E("VertexNormalWS", -950, 520), E("CameraVectorWS", -950, 620)
n = code("float3 x = ddx(W), y = ddy(W), r1 = cross(y, N), r2 = cross(N, x); float k = dot(x, r1); if (abs(k) < 1e-9) return N; float3 g = sign(k) * .085 * (ddx(H) * r1 + ddy(H) * r2); return normalize(abs(k) * N - g);", 3, {"W": (wp, ""), "N": (vn, ""), "H": (h, "")}, -420, 420)
tint = E("VectorParameter", -700, -220); tint.set_editor_property("parameter_name", "Tint"); tint.set_editor_property("default_value", unreal.LinearColor(.034, .035, .038, 1))
col = code("float3 c = T * lerp(.35, 1.15, H) * lerp(.5, 1, saturate(D / .16)); return c * (1 + 1.6 * pow(1 - saturate(dot(N, V)), 3));", 3, {"T": (tint, ""), "H": (h, ""), "D": (d, ""), "N": (vn, ""), "V": (cam, "")}, -420, -160)
hole = code("return D * 7 + .333;", 1, {"D": (d, "")}, -420, 60); rough = E("Constant", -420, 240); rough.set_editor_property("r", .94); spec = E("Constant", -420, 300); spec.set_editor_property("r", .22)
for e, w in ((col, "BASE_COLOR"), (hole, "OPACITY_MASK"), (rough, "ROUGHNESS"), (spec, "SPECULAR"), (n, "NORMAL")): mel.connect_material_property(e, "", getattr(unreal.MaterialProperty, "MP_" + w))
mel.recompile_material(m); lib.save_loaded_asset(m)
for k, t in (("A", (.042, .037, .032)), ("B", (.046, .047, .032)), ("C", (.052, .038, .027))):
    q = f"{OUT}/Materials/MI_Balaclava{k}"; mi = lib.load_asset(q) if lib.does_asset_exist(q) else tools.create_asset("MI_Balaclava" + k, OUT + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, m); mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*t, 1)); mel.update_material_instance(mi); lib.save_loaded_asset(mi)

# ---- as a thing to wear
def worn(mesh, name, looks):
    """Saved as something to wear: it follows the body by the names of its bones."""
    dst = f"{OUT}/{name}"
    if lib.does_asset_exist(dst): lib.delete_asset(dst)
    o = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); o.set_editor_property("enable_recompute_tangents", True); o.set_editor_property("use_mesh_bone_proportions", True); o.set_editor_property("materials", looks)
    C.create_new_skeletal_mesh_asset_from_mesh(mesh, head.skeleton, dst, o); made = unreal.load_asset(dst); lib.save_loaded_asset(made); say("made", made.get_name(), [(str(x.material_slot_name), x.material_interface.get_name() if x.material_interface else None) for x in made.materials])
worn(wool, "SKM_Balaclava", {"Wool": m})
slot = {str(x.material_slot_name): x.material_interface for x in head.materials}; look = lambda n: slot[n + "_shader_shader"]; first = look("head_LOD1")
# In the order of the numbers; 1, the teeth, is not there but keeps its place until the numbers are closed up.
got = M.compact_material_i_ds(face, [first, look("teeth"), look("eyeLeft"), look("eyeRight"), look("eyeshell"), look("eyelashes"), look("eyeEdge")]); left = next(x for x in got if isinstance(x, (list, unreal.Array))); say("left", [x.get_name() for x in left])
worn(face, "SKM_Eyes", {f"M{i}": x for i, x in enumerate(left)}); say("DONE")
