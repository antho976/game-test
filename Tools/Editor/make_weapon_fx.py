# Turns Art/Weapons/Textures into the materials for bullet holes, blood, chips, smoke and muzzle fire, in /Game/Weapons/Fx. Run with Tools/ue.py.
import unreal, os
text = open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Editor/import_home.py").read()
ONLY = []; exec(text[:text.index("\nCOLOUR = ")])                # its helpers: Mat, run_task, tex
DEST, TEX = "/Game/Weapons/Fx", ROOT + "Art/Weapons/Textures/"
BM, MD, TL = unreal.BlendMode, unreal.MaterialDomain, unreal.TranslucencyLightingMode
for f in sorted(os.listdir(TEX)):
    n = f[:-4]; kind = n[-1]; run_task(TEX + f, DEST + "/Textures"); t = lib.load_asset(f"{DEST}/Textures/{n}")
    t.set_editor_property("srgb", kind == "D"); t.set_editor_property("compression_settings", C.TC_NORMALMAP if kind == "N" else C.TC_BC7 if kind == "D" else C.TC_MASKS); lib.save_loaded_asset(t)
own = lambda n: lib.load_asset(f"{DEST}/Textures/T_{n}")


class Fx(Mat):
    """Mat, but kept beside the pictures."""
    def __init__(self, name, **props):
        path = f"{DEST}/{name}"
        if lib.does_asset_exist(path): self.m = lib.load_asset(path); mel.delete_all_material_expressions(self.m)
        else: self.m = assets.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
        for k, v in props.items(): self.m.set_editor_property(k, v)
        self.y = 0


def instance(name, parent, **k):
    path = f"{DEST}/MI_{name}"
    mi = lib.load_asset(path) if lib.does_asset_exist(path) else assets.create_asset("MI_" + name, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.clear_all_material_instance_parameters(mi); mel.set_material_instance_parent(mi, parent)
    for p, v in k.items():
        if isinstance(v, tuple): mel.set_material_instance_vector_parameter_value(mi, p, unreal.LinearColor(*v, 1))
        elif isinstance(v, (int, float)): mel.set_material_instance_scalar_parameter_value(mi, p, float(v))
        else: mel.set_material_instance_texture_parameter_value(mi, p, v)
    mel.update_material_instance(mi); lib.save_loaded_asset(mi); return mi


CELL = "float c = floor(Cell + .5); return (clamp(P, .004, .996) + float2(fmod(c, 2), floor(c / 2))) * .5;"
# Marks on a surface. The pool spreads from a spot to its full size over Grow seconds.
m = Fx("M_Mark", material_domain=MD.MD_DEFERRED_DECAL, blend_mode=BM.BLEND_TRANSLUCENT); uv = m.e("TextureCoordinate"); t = m.e("Time")
age = m.code("return Grow > .01 ? pow(saturate((T - Born) / Grow), .45) * .86 + .14 : 1;", 1, T=t, Born=m.num("Born", 0), Grow=m.num("Grow", 0))
big = m.code("return (UV - .5) / K + .5;", 2, UV=uv, K=age); at = m.code(CELL, 2, P=big, Cell=m.num("Cell", 0))
D, N = m.tex("Colour", own("HoleStone_D"), at, "COLOR"), m.tex("Bump", own("HoleStone_N"), at, "NORMAL")
m.out(m.code("return D.rgb * Tint;", 3, D=(D, "RGBA"), Tint=m.col("Tint", (1, 1, 1))), P.MP_BASE_COLOR); m.out(m.code("return normalize(float3(N.xy * B, N.z));", 3, N=(N, "RGB"), B=m.num("BumpAmount", 1)), P.MP_NORMAL)
m.out(m.num("Rough", .9), P.MP_ROUGHNESS); m.out(m.num("Metal", 0), P.MP_METALLIC); m.out(m.num("Specular", .4), P.MP_SPECULAR)
fade = m.e("DecalLifetimeOpacity"); m.out(m.code("float2 e = step(0, P) * step(P, 1); return D.a * e.x * e.y * F * Most;", 1, D=(D, "RGBA"), P=big, F=fade, Most=m.num("Most", 1)), P.MP_OPACITY); mark = m.done()
for n, k in dict(HoleStone=dict(Rough=.95), HoleMetal=dict(Rough=.38, Metal=.85), HoleWood=dict(Rough=.85), HoleEarth=dict(Rough=.95, Specular=.2), HoleGlass=dict(Rough=.5), BloodSplat=dict(Rough=.16, Specular=.5, BumpAmount=.6), BloodPool=dict(Rough=.07, Specular=.5, BumpAmount=.5)).items():
    instance(n, mark, Colour=own(n + "_D"), Bump=own(n + "_N"), **k)

# A cut drawn by a blade: pieces laid end to end along its way, a dark gap with a frayed, lighter lip on both sides.
m = Fx("M_Slit", material_domain=MD.MD_DEFERRED_DECAL, blend_mode=BM.BLEND_TRANSLUCENT); uv = m.e("TextureCoordinate")
y = m.code("return abs(P.y * 2 - 1);", 1, P=uv); n = m.code("return frac(sin(floor(P.x * 9) * 12.99 + (P.y > .5) * 4.1) * 4375.5);", 1, P=uv)
m.out(m.code("return lerp(Gap, Lip, smoothstep(.34, .5, Y));", 3, Y=y, Gap=m.col("Gap", (.01, .008, .006)), Lip=m.col("Lip", (.4, .33, .2))), P.MP_BASE_COLOR)
m.out(m.num("Rough", .95), P.MP_ROUGHNESS); m.out(m.num("Specular", .1), P.MP_SPECULAR)
m.out(m.code("return (1 - smoothstep(.62 + N * .22, .72 + N * .26, Y)) * F;", 1, Y=y, N=n, F=m.e("DecalLifetimeOpacity")), P.MP_OPACITY); slit = m.done()
instance("SlitWood", slit, Gap=(.016, .009, .005), Lip=(.42, .27, .14)); instance("SlitCloth", slit, Gap=(.012, .010, .006), Lip=(.40, .34, .18))

# Dust, smoke and mist: one soft lump on a card, lit by the place it hangs in.
m = Fx("M_Puff", blend_mode=BM.BLEND_TRANSLUCENT, translucency_lighting_mode=TL.TLM_VOLUMETRIC_NON_DIRECTIONAL, two_sided=True); uv = m.e("TextureCoordinate")
M = m.tex("Lump", own("Puff_M"), m.code(CELL, 2, P=uv, Cell=m.num("Cell", 0)), "MASKS"); m.out(m.code("return Tint * (.75 + M.g * .5);", 3, M=(M, "RGB"), Tint=m.col("Tint", (.5, .48, .45))), P.MP_BASE_COLOR); m.out(m.num("Rough", 1), P.MP_ROUGHNESS); m.out(m.num("Specular", 0), P.MP_SPECULAR)
soft = m.e("DepthFade", fade_distance_default=9.0); mel.connect_material_expressions(m.code("return saturate(M.r * Amount);", 1, M=(M, "RGB"), Amount=m.num("Amount", 1)), "", soft, "Opacity"); m.out(soft, P.MP_OPACITY); instance("Puff", m.done())

# The fire at the muzzle: white hot at the root, orange where it ends.
m = Fx("M_Flash", blend_mode=BM.BLEND_ADDITIVE, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True); uv = m.e("TextureCoordinate")
M = m.tex("Fire", own("Flash_M"), m.code(CELL, 2, P=uv, Cell=m.num("Cell", 0)), "MASKS"); m.out(m.code("return (float3(1,.36,.07) * pow(M.r, 1.5) + float3(1,.82,.52) * M.g * 3) * Power;", 3, M=(M, "RGB"), Power=m.num("Power", 30)), P.MP_EMISSIVE_COLOR); fire = m.done()
instance("Flash", fire); instance("FlashStar", fire, Fire=own("FlashStar_M"), Power=16)

# What flies off.
m = Fx("M_Bit"); m.out(m.col("Tint", (.4, .38, .35)), P.MP_BASE_COLOR); m.out(m.num("Rough", .9), P.MP_ROUGHNESS); m.out(m.num("Metal", 0), P.MP_METALLIC); m.out(m.code("return C * Glow;", 3, C=m.col("GlowTint", (1, .5, .16)), Glow=m.num("Glow", 0)), P.MP_EMISSIVE_COLOR)
mel.set_material_usage(m.m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); bit = m.done()
for n, k in dict(BitStone=dict(Tint=(.36, .345, .32)), BitWood=dict(Tint=(.42, .28, .15)), BitEarth=dict(Tint=(.045, .034, .022)), BitGlass=dict(Tint=(.55, .62, .62), Rough=.08), Blood=dict(Tint=(.06, .0025, .0015), Rough=.15), Spark=dict(Tint=(0, 0, 0), Glow=90)).items(): instance(n, bit, **k)

f"{len(lib.list_assets(DEST))} effect assets"
