# Fonts and the two broadcast materials for Source/GameTest/GTScreens.*. Run with Tools/ue.py (editor open).
import unreal, os

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
DEST, lib, assets, mel = "/Game/Screens", unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
P, log = unreal.MaterialProperty, []

# ---- fonts: one face asset each. The code finds them by name.
for f in sorted(os.listdir(ROOT + "Art/Fonts")):
    if not f.endswith(".ttf"): continue
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = ROOT + "Art/Fonts/" + f, DEST + "/Fonts", True, True, True
    assets.import_asset_tasks([t]); log.append(f"{f}: {list(t.imported_object_paths)}")

# ---- a screen that carries the channel. The picture is stored as a display shows it, so it is turned back to light here.
blank = DEST + "/RT_Blank"     # what a screen holds before the channel is put on it: black, in the same storage
if lib.does_asset_exist(blank): blank = lib.load_asset(blank)
else: blank = assets.create_asset("RT_Blank", DEST, unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew())
for k, v in dict(size_x=16, size_y=16, render_target_format=unreal.TextureRenderTargetFormat.RTF_RGBA8, clear_color=unreal.LinearColor(0, 0, 0, 1)).items(): blank.set_editor_property(k, v)
lib.save_loaded_asset(blank)
path = DEST + "/M_Broadcast"     # has_pixel_animation further down: the picture moves though the glass does not, so old frames must not smear over it
if lib.does_asset_exist(path): m = lib.load_asset(path); mel.delete_all_material_expressions(m)
else: m = assets.create_asset("M_Broadcast", DEST, unreal.Material, unreal.MaterialFactoryNew())
y = 0
def e(cls, x=-900, **props):
    global y
    n = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y); y += 130
    for k, v in props.items(): n.set_editor_property(k, v)
    return n
def num(name, v): return e("ScalarParameter", parameter_name=name, default_value=v)
def code(src, size, **pins):
    n = e("Custom", x=-300, code=src, output_type=getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{size}")); ins = []
    for k in pins: i = unreal.CustomInput(); i.set_editor_property("input_name", k); ins.append(i)
    n.set_editor_property("inputs", ins)
    for k, v in pins.items(): mel.connect_material_expressions(v[0] if isinstance(v, tuple) else v, v[1] if isinstance(v, tuple) else "", n, k)
    return n
uv, at, size, cells = e("TextureCoordinate"), e("VectorParameter", parameter_name="PictureAt", default_value=unreal.LinearColor(0, 0, 1, 1)), num("Wall", 0), e("VectorParameter", parameter_name="Lamps", default_value=unreal.LinearColor(192, 108, 0, 0))
p = code("return (UV - At.xy) / At.zw;", 2, UV=uv, At=(at, "RGBA"))
# A wall of lamps shows one colour per lamp; a glass screen shows the picture as it is.
u = code("float2 q = saturate(UV); return lerp(q, (floor(q * N.xy) + .5) / N.xy, Wall);", 2, UV=p, N=(cells, "RGBA"), Wall=size)
pic = e("TextureSampleParameter2D", x=-600, parameter_name="Picture", texture=blank, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, sampler_source=unreal.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
mel.connect_material_expressions(u, "", pic, "UVs")
light = code("""
float3 c = pow(max(C, 0), 2.2) + float3(.0020, .0026, .0028);
// Wall: round lamps with dark between them, melting into an even tone once they are smaller than a pixel.
float2 g = UV * N.xy; float w = max(fwidth(g.x), fwidth(g.y)); float d = length(frac(g) - .5); float lamp = lerp(smoothstep(.46, .30, d) * 2.0, 1, saturate(w * 1.6 - .3));
// Glass: the fine grid of the panel, gone in the same way from across the room.
float2 h = UV * float2(1024, 576); float v = max(fwidth(h.x), fwidth(h.y)); float2 l = frac(h); float panel = lerp(step(.14, l.x) * step(.14, l.y) * 1.3, 1, saturate(v * 2 - .2));
float inside = step(0, UV.x) * step(UV.x, 1) * step(0, UV.y) * step(UV.y, 1);
return c * lerp(panel, lamp, Wall) * inside * Glow * Power;""", 3, C=(pic, "RGB"), UV=p, N=(cells, "RGBA"), Wall=size, Glow=num("Glow", 1), Power=num("GlowPower", 9))
mel.connect_material_property(light, "", P.MP_EMISSIVE_COLOR)
mel.connect_material_property(e("Constant3Vector", constant=unreal.LinearColor(.004, .005, .006, 1)), "", P.MP_BASE_COLOR)
mel.connect_material_property(num("Rough", .11), "", P.MP_ROUGHNESS)
m.set_editor_property("has_pixel_animation", True); mel.recompile_material(m); lib.save_loaded_asset(m)

def inst(name, nums={}, **vecs):
    q = f"{DEST}/{name}"; i = lib.load_asset(q) if lib.does_asset_exist(q) else assets.create_asset(name, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, m)
    for k, v in nums.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
    for k, v in vecs.items(): mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v))
    mel.update_material_instance(i); lib.save_loaded_asset(i); log.append(name)
# SM_Screen is mapped in metres round its middle: 1.351 by 0.771.
inst("MI_BroadcastFlat", dict(GlowPower=9), PictureAt=(-.6755, .6145, 1.351, .771))
# Any plane with plain 0 to 1 mapping, such as /Engine/BasicShapes/Plane.
inst("MI_BroadcastTower", dict(GlowPower=30, Wall=1, Rough=.5))
" | ".join(log)
