# Imports Saved/HomeFbx and Art/Home/Textures into /Game/Home and builds the materials. Run with Tools/ue.py.
# ONLY (optional, set by Tools/import-home.sh): mesh names to import; "materials" for just the materials.
import unreal, os, json

ONLY = globals().get("ONLY") or []
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC, TEX, DEST = ROOT + "Saved/HomeFbx/", ROOT + "Art/Home/Textures/", "/Game/Home"
lib, assets, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
P, C = unreal.MaterialProperty, unreal.TextureCompressionSettings
log = []


def run_task(path, dest, options=None):
    t = unreal.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = path, dest, True, True, False
    if options: t.options = options
    assets.import_asset_tasks([t])


# ---------------------------------------------------------------- textures
def textures():
    for f in sorted(os.listdir(TEX)):
        n = f.rsplit(".", 1)[0]
        if not n.startswith("T_"): continue
        run_task(TEX + f, DEST + "/Textures"); t = lib.load_asset(f"{DEST}/Textures/{n}")
        kind = n.rsplit("_", 1)[-1]; col = kind in ("D", "E")
        t.set_editor_property("srgb", col)
        t.set_editor_property("compression_settings", C.TC_NORMALMAP if kind == "N" else C.TC_DEFAULT if col else C.TC_BC7 if n in ("T_RainDrops", "T_RainRuns", "T_Wear_M") else C.TC_MASKS)
        t.set_editor_property("max_texture_size", 1024 if n not in ("T_Concrete_D", "T_Concrete_N", "T_Floor_D", "T_Floor_N", "T_Print_D") else 2048)
        lib.save_loaded_asset(t)
    log.append("textures")


tex = lambda n: lib.load_asset(f"{DEST}/Textures/T_{n}")
DEFAULT = {"D": "/Engine/EngineResources/WhiteSquareTexture", "N": "/Engine/EngineMaterials/DefaultNormal", "M": "/Engine/EngineResources/WhiteSquareTexture"}


def pin_named(k):
    i = unreal.CustomInput(); i.set_editor_property("input_name", k); return i


class Mat:
    """A material built from a few custom-code nodes."""
    def __init__(self, name, **props):
        path = f"{DEST}/Materials/{name}"
        if lib.does_asset_exist(path): self.m = lib.load_asset(path); mel.delete_all_material_expressions(self.m)
        else: self.m = assets.create_asset(name, DEST + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
        for k, v in props.items(): self.m.set_editor_property(k, v)
        self.y = 0
    def e(self, cls, x=-900, **props):
        n = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), x, self.y); self.y += 130
        for k, v in props.items(): n.set_editor_property(k, v)
        return n
    def num(self, name, v, prim=None):
        n = self.e("ScalarParameter", parameter_name=name, default_value=v)
        if prim is not None: n.set_editor_property("use_custom_primitive_data", True); n.set_editor_property("primitive_data_index", prim)
        return n
    def col(self, name, v): return self.e("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v, 1))
    def tex(self, name, default, uv, sampler):
        n = self.e("TextureSampleParameter2D", x=-600, parameter_name=name, texture=default, sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + sampler), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        mel.connect_material_expressions(uv, "", n, "UVs"); return n
    def code(self, code, out, **inputs):
        """inputs: name=(node, output pin) or node."""
        n = self.e("Custom", x=-250, code=code, output_type=getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{out}"), inputs=[pin_named(k) for k in inputs])
        for k, v in inputs.items():
            v, pin = v if isinstance(v, tuple) else (v, "")
            if not mel.connect_material_expressions(v, pin, n, k): raise RuntimeError(f"pin {k} {pin}")
        return n
    def out(self, node, prop, pin=""):
        if not mel.connect_material_property(node, pin, prop): raise RuntimeError(f"out {prop}")
    def done(self): mel.recompile_material(self.m); lib.save_loaded_asset(self.m); return self.m


COLOUR = """
float l = dot(D, float3(.3,.59,.11)) / max(Lum, .01);
float3 c = lerp(D * Tint, Tint * lerp(1, l, Contrast), Recolor);
c *= 1 + (VC.b - .5) * Vary;
c *= 1 + (W.b - .5) * Blotch;
float g = saturate(1 - WP.z / 45) * .8 + saturate((WP.z - 225) / 45) * .35;
float d = saturate(saturate(VC.g * 1.3) * Dirt + g * Grime * saturate(W.b * 1.6 - .2) + Dust * saturate(W.a * 1.4 - .2) * .5);
c = lerp(c, c * DirtTint, d);
float w = saturate(smoothstep(1 - Wear, 1.12 - Wear, VC.r * (W.b * .55 + W.a * .75 + .12)) + W.g * Scratch);
return lerp(c, WearTint, w);"""
ROUGH = """
float g = saturate(1 - WP.z / 45) * .8;
float d = saturate(saturate(VC.g * 1.3) * Dirt + g * Grime * W.b);
float r = lerp(RMin, RMax, saturate(R));
r += (W.r - .42) * Smear + (W.a - .3) * Dust * .5;
float w = saturate(smoothstep(1 - Wear, 1.12 - Wear, VC.r * (W.b * .55 + W.a * .75 + .12)) + W.g * Scratch);
r = lerp(r + d * .22, WearRough, w);
return clamp(r, .035, 1);"""
METAL = """
float w = saturate(smoothstep(1 - Wear, 1.12 - Wear, VC.r * (W.b * .55 + W.a * .75 + .12)) + W.g * Scratch);
float d = saturate(saturate(VC.g * 1.3) * Dirt);
return lerp(Metal * (1 - d * .6), WearMetal, w);"""


def surface(name, cloth=False, book=None, **props):
    """The one material almost everything uses."""
    m = Mat(name, **props); uv0 = m.e("TextureCoordinate", x=-1500)
    scale = m.num("Tiles", 1.0); uv = m.e("Multiply", x=-1200); mel.connect_material_expressions(uv0, "", uv, "A"); mel.connect_material_expressions(scale, "", uv, "B")
    wt = m.num("WearTiles", .85); uvw = m.e("Multiply", x=-1200); mel.connect_material_expressions(uv0, "", uvw, "A"); mel.connect_material_expressions(wt, "", uvw, "B")
    white, flat = lib.load_asset(DEFAULT["D"]), lib.load_asset(DEFAULT["N"])
    D, N, M, W = m.tex("Colour", white, uv, "COLOR"), m.tex("Bump", flat, uv, "NORMAL"), m.tex("Masks", tex("Plaster_M"), uv, "MASKS"), m.tex("WearMap", tex("Wear_M"), uvw, "LINEAR_COLOR")
    vc, wp = m.e("VertexColor"), m.e("WorldPosition")
    n = lambda k, v: m.num(k, v)
    wear, scr, dirt, dust, grime = n("Wear", .35), n("Scratch", .0), n("Dirt", .5), n("Dust", .15), n("Grime", 0)
    base = m.code(COLOUR, 3, D=(D, "RGB"), W=(W, "RGBA"), VC=(vc, ""), WP=wp, Tint=m.col("Tint", (1, 1, 1)), Lum=n("Lum", .5), Contrast=n("Contrast", 1), Recolor=n("Recolor", 0), Vary=n("Vary", .1), Blotch=n("Blotch", .25),
                  Dirt=dirt, Grime=grime, Dust=dust, DirtTint=m.col("DirtTint", (.42, .36, .28)), Wear=wear, Scratch=scr, WearTint=m.col("WearTint", (.4, .4, .4)))
    rough = m.code(ROUGH, 1, R=(M, "G"), W=(W, "RGBA"), VC=(vc, ""), WP=wp, RMin=n("RMin", 0), RMax=n("RMax", 1), Smear=n("Smear", .2), Dirt=dirt, Grime=grime, Dust=dust, Wear=wear, Scratch=scr, WearRough=n("WearRough", .4))
    bump = m.code("return normalize(float3(N.xy * Amount, max(N.z, .01)));", 3, N=(N, "RGB"), Amount=n("BumpAmount", 1))
    m.out(bump, P.MP_NORMAL); m.out(rough, P.MP_ROUGHNESS); m.out(M, P.MP_AMBIENT_OCCLUSION, "R")
    glow = m.code("return C * Glow * Power * (.35 + .65 * dot(D, .333) / max(Lum, .01));", 3, C=m.col("GlowTint", (0, 0, 0)), Glow=n("Glow", 0), Power=n("GlowPower", 0), D=(D, "RGB"), Lum=n("Lum", .5)) if cloth == "lamp" else None
    m.out(base, P.MP_BASE_COLOR)
    if glow: m.out(glow, P.MP_EMISSIVE_COLOR)
    if cloth:
        m.out(m.code("return B * Back + Fuzz;", 3, B=base, Back=n("Through", .5), Fuzz=m.col("Fuzz", (0, 0, 0))), P.MP_SUBSURFACE_COLOR)
        if cloth is True: m.out(n("ClothAmount", .7), P.MP_CUSTOM_DATA1 if False else P.MP_CUSTOM_DATA0)
    else: m.out(m.code(METAL, 1, W=(W, "RGBA"), VC=(vc, ""), Metal=n("Metal", 0), WearMetal=n("WearMetal", 0), Dirt=dirt, Wear=wear, Scratch=scr), P.MP_METALLIC); m.out(n("Specular", .5), P.MP_SPECULAR)
    return m.done()


def materials():
    SM, BM = unreal.MaterialShadingModel, unreal.BlendMode
    made = {"Surface": surface("M_Home"), "Cloth": surface("M_HomeCloth", cloth=True, shading_model=SM.MSM_CLOTH, two_sided=True), "Sheer": surface("M_HomeSheer", cloth="lamp", shading_model=SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True)}

    # Tiles: the glaze is thin at the edges, each tile its own batch.
    m = Mat("M_HomeTile"); uv = m.e("TextureCoordinate", u_tiling=1 / .6, v_tiling=1 / .6); N, M, uvw = m.tex("Bump", tex("Tile_N"), uv, "NORMAL"), m.tex("Masks", tex("Tile_M"), uv, "MASKS"), m.e("TextureCoordinate", u_tiling=.9, v_tiling=.9); W = m.tex("WearMap", tex("Wear_M"), uvw, "LINEAR_COLOR"); wp = m.e("WorldPosition")
    grease = "float g = saturate(exp(-pow((WP.x - 322) / 46, 2)) * exp(-max(0, WP.z - 92) / 34) * (W.b * 1.5 + W.a * .6));"
    m.out(m.code(grease + "float3 c = Glaze * (.80 + .42 * T.g) * lerp(1, float3(.80,.74,.62), T.b * .8); c = lerp(Grout * (.6 + .8 * W.b), c, T.r); return lerp(c, c * float3(.55,.42,.24), g * .75);", 3, T=(M, "RGB"), W=(W, "RGBA"), WP=wp, Glaze=m.col("Glaze", (.60, .57, .49)), Grout=m.col("Grout", (.16, .145, .125))), P.MP_BASE_COLOR)
    m.out(m.code(grease + "return lerp(.85, saturate(.07 + W.r * .16 + T.g * .05 + g * .35), T.r);", 1, T=(M, "RGB"), W=(W, "RGBA"), WP=wp), P.MP_ROUGHNESS); m.out(m.code("return normalize(float3(N.xy * .55, N.z));", 3, N=(N, "RGB")), P.MP_NORMAL); made["Tile"] = m.done()

    # Print: a window onto one part of the sheet. Book spines pick theirs by the object's own number.
    m = Mat("M_HomePrint"); uv0 = m.e("TextureCoordinate"); n = m.num
    at = m.code("float2 p = float2((UV.x - U0) / US, 1 - ((1 - UV.y) - V0) / VS); p.x = lerp(p.x, frac(p.x), Wrap); return (float2(RX, RY) + saturate(p) * float2(RW, RH)) / 2048;", 2, UV=uv0, U0=n("U0", 0), V0=n("V0", 0), US=n("US", 1), VS=n("VS", 1), Wrap=n("Wrap", 0), RX=n("RX", 0), RY=n("RY", 0), RW=n("RW", 2048), RH=n("RH", 2048))
    D = m.tex("Sheet", tex("Print_D"), at, "COLOR"); vc = m.e("VertexColor"); W = m.tex("WearMap", tex("Wear_M"), uv0, "LINEAR_COLOR")
    m.out(m.code("return D * Dim * lerp(1, float3(.6,.52,.42), saturate(VC.g * .8));", 3, D=(D, "RGB"), VC=(vc, ""), Dim=n("Dim", .8)), P.MP_BASE_COLOR); m.out(m.code("return saturate(Rough + (W.r - .4) * .2);", 1, W=(W, "RGBA"), Rough=n("Rough", .6)), P.MP_ROUGHNESS); made["Print"] = m.done()
    m = Mat("M_HomeBook"); uv0 = m.e("TextureCoordinate"); which = m.num("Book", 0, prim=0)
    at = m.code("float2 s = float2((floor(Book + .5) + lerp(.04, .96, UV.x)) * 102, UV.y * 1000); float2 c = float2((floor(Book + .5) + .5) * 102, 985); return lerp(c, s, Spine) / 2048;", 2, UV=uv0, Book=which, Spine=m.num("Spine", 1))
    D = m.tex("Sheet", tex("Print_D"), at, "COLOR"); D.set_editor_property("mip_value_mode", unreal.TextureMipValueMode.TMVM_MIP_LEVEL) if False else None
    uvw = m.e("TextureCoordinate", u_tiling=3, v_tiling=3); W = m.tex("WearMap", tex("Wear_M"), uvw, "LINEAR_COLOR"); L = m.tex("Weave", tex("Linen_N"), m.e("TextureCoordinate", u_tiling=5, v_tiling=5), "NORMAL"); vc = m.e("VertexColor")
    m.out(m.code("float w = saturate(VC.r * (W.b + W.a * .8) - .35); return lerp(D * (.62 + .25 * W.b), float3(.45,.40,.32), w * .8) * lerp(1, .55, VC.g);", 3, D=(D, "RGB"), W=(W, "RGBA"), VC=(vc, "")), P.MP_BASE_COLOR)
    m.out(m.code("return saturate(.55 + (W.r - .4) * .25);", 1, W=(W, "RGBA")), P.MP_ROUGHNESS); m.out(m.code("return normalize(float3(N.xy * .5, N.z));", 3, N=(L, "RGB")), P.MP_NORMAL); made["Book"] = m.done()

    # Things that give light.
    m = Mat("M_HomeGlow"); made["Glow"] = m
    m.out(m.col("Tint", (.02, .02, .02)), P.MP_BASE_COLOR); m.out(m.num("Rough", .4), P.MP_ROUGHNESS); m.out(m.num("Metal", 0), P.MP_METALLIC); t = m.e("Time")
    m.out(m.code("float b = lerp(1, smoothstep(.90, .96, sin(T * 2.1)), Blink); return C * Glow * Power * b;", 3, C=m.col("GlowTint", (1, .5, .2)), Glow=m.num("Glow", 1), Power=m.num("GlowPower", 1), Blink=m.num("Blink", 0), T=t), P.MP_EMISSIVE_COLOR); made["Glow"] = m.done()
    m = Mat("M_HomeScreen"); uv0, t = m.e("TextureCoordinate"), m.e("Time"); W = m.tex("WearMap", tex("Wear_M"), m.e("TextureCoordinate", u_tiling=.8, v_tiling=.8), "LINEAR_COLOR")
    m.out(m.e("Constant3Vector", constant=unreal.LinearColor(.004, .005, .006, 1)), P.MP_BASE_COLOR); m.out(m.code("return .09 + W.r * .05 + W.a * .07;", 1, W=(W, "RGBA")), P.MP_ROUGHNESS)
    m.out(m.code("""
float2 p = float2(UV.x / 1.35, (UV.y - 1) / .77); float3 c = 0; float a = 0;
for (int i = 0; i < 5; i++) { float k = i * 1.7; float y = .16 * sin(p.x * (2.1 + i * .6) + T * (.10 + i * .03) + k) + .10 * sin(p.x * 5.3 - T * .13 + k * 2) + (i - 2) * .11; float d = abs(p.y - y); a = .0022 / (d * d * 26 + .004); c += a * lerp(float3(.10,.42,.46), float3(.95,.42,.14), saturate(i / 4.0 * .9 + p.x * .5)); }
c = c * .55 + float3(.010,.030,.036) * (1.2 - length(p));
float2 px = frac(UV * float2(900, 900)); c *= .72 + .28 * step(.12, px.x) * step(.12, px.y); float roll = .94 + .06 * sin((UV.y * 9 + T * 1.3));
return c * roll * Glow * Power;""", 3, UV=uv0, T=t, Glow=m.num("Glow", 1), Power=m.num("GlowPower", 9)), P.MP_EMISSIVE_COLOR); made["Screen"] = m.done()

    # Glass you can hold: dark where you look through it, bright at the rims.
    thin = dict(blend_mode=BM.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m = Mat("M_HomeGlass", **thin); f = m.e("Fresnel", exponent=2.4, base_reflect_fraction=.02); W = m.tex("WearMap", tex("Wear_M"), m.e("TextureCoordinate", u_tiling=2, v_tiling=2), "LINEAR_COLOR"); vc = m.e("VertexColor")
    m.out(m.code("return Tint * (1 + VC.r);", 3, Tint=m.col("Tint", (.02, .025, .024)), VC=(vc, "")), P.MP_BASE_COLOR); m.out(m.code("return .03 + W.r * Smear;", 1, W=(W, "RGBA"), Smear=m.num("Smear", .10)), P.MP_ROUGHNESS); m.out(m.num("Specular", .7), P.MP_SPECULAR)
    m.out(m.code("return saturate(Body + F * Rim + VC.r * .10 + W.r * .02);", 1, F=f, VC=(vc, ""), W=(W, "RGBA"), Body=m.num("Body", .06), Rim=m.num("Rim", .55)), P.MP_OPACITY); made["Glass"] = m.done()

    # The window: drops land, sit and dry; heavier ones run. They bend the city behind them.
    m = Mat("M_HomeRainGlass", refraction_method=unreal.RefractionMode.RM_PIXEL_NORMAL_OFFSET, **thin); uv0, t = m.e("TextureCoordinate"), m.e("Time")
    u1 = m.e("TextureCoordinate", u_tiling=1 / .42, v_tiling=1 / .42); u2 = m.e("TextureCoordinate", u_tiling=1 / .27, v_tiling=1 / .27); u3 = m.code("return float2(UV.x / .62, UV.y / 1.15 - 0);", 2, UV=uv0)
    A, B, R = m.tex("Drops", tex("RainDrops"), u1, "LINEAR_COLOR"), m.tex("DropsFine", tex("RainDrops"), u2, "LINEAR_COLOR"), m.tex("Runs", tex("RainRuns"), u3, "LINEAR_COLOR")
    wet = m.code("""
float la = frac(A.b * 3.7 + T * .035), lb = frac(B.b * 5.3 + T * .06);
float a = A.a * smoothstep(0, .015, la) * smoothstep(1, .75, la), b = B.a * smoothstep(0, .02, lb) * smoothstep(1, .55, lb);
float lane = R.a; float head = frac(UV.y * .55 - T * (.05 + lane * .09) * 1 + lane * 7.3); float tail = pow(head, 5) * step(head, .985); float bead = smoothstep(.955, .985, head) * step(head, .995);
float r = R.b * saturate(tail * .8 + bead) * step(.35, frac(lane * 9.1 + floor(T * .05 + lane)));
float2 n = (A.rg * 2 - 1) * a + (B.rg * 2 - 1) * b * .7 * (1 - a) + (R.rg * 2 - 1) * r * 1.1;
return float4(n, saturate(max(a, max(b * .8, r))), r);""", 4, A=(A, "RGBA"), B=(B, "RGBA"), R=(R, "RGBA"), T=t, UV=uv0)
    nor = m.code("return normalize(float3(W.xy * .95, 1));", 3, W=wet)
    m.out(nor, P.MP_NORMAL); m.out(m.e("Constant3Vector", constant=unreal.LinearColor(.004, .006, .007, 1)), P.MP_BASE_COLOR); m.out(m.code("return lerp(.05, .02, W.z);", 1, W=wet), P.MP_ROUGHNESS)
    m.out(m.code("return lerp(.045, .16, W.z);", 1, W=wet), P.MP_OPACITY); m.out(m.code("return 1 + .42 * W.z;", 1, W=wet), P.MP_REFRACTION); m.out(m.num("Specular", .6), P.MP_SPECULAR)
    # A drop is a small lens: it holds the bright skyline upside down in its lower half.
    m.out(m.code("float up = saturate(-W.y * 1.5 + .05); return W.z * (Sky * up * up + float3(1,.45,.18) * .25 * saturate(W.x * 1.6 - .6)) * Power;", 3, W=wet, Sky=m.col("Sky", (.34, .62, .74)), Power=m.num("DropPower", 2.2)), P.MP_EMISSIVE_COLOR); made["RainGlass"] = m.done()

    m = Mat("M_HomeWater", **thin); uv0, t = m.e("TextureCoordinate"), m.e("Time"); u = m.code("return float2(UV.x * 9 + T * .02 * Pool, UV.y * lerp(2.2, 9, Pool) + T * lerp(2.6, .05, Pool));", 2, UV=uv0, T=t, Pool=m.num("Pool", 0)); N = m.tex("Bump", tex("Concrete_N"), u, "NORMAL"); f = m.e("Fresnel", exponent=2.5, base_reflect_fraction=.06)
    m.out(m.e("Constant3Vector", constant=unreal.LinearColor(.02, .03, .03, 1)), P.MP_BASE_COLOR); m.out(m.num("Rough", .04), P.MP_ROUGHNESS); m.out(m.code("return normalize(float3(N.xy * 1.6, 1));", 3, N=(N, "RGB")), P.MP_NORMAL); m.out(m.code("return saturate(.10 + F * .6);", 1, F=f), P.MP_OPACITY); m.out(m.num("Specular", .9), P.MP_SPECULAR); made["Water"] = m.done()

    # Falling rain: sheets of streaks, far cheaper than particles.
    m = Mat("M_HomeRainfall", blend_mode=BM.BLEND_ADDITIVE, shading_model=SM.MSM_UNLIT, two_sided=True); uv0, t = m.e("TextureCoordinate"), m.e("Time")
    m.out(m.code("""
float3 c = 0;
for (int i = 0; i < 3; i++) { float s = Dense * (1 + i * .55); float x = (UV.x + UV.y * (.030 + .012 * i)) * s; float k = floor(x); float h = frac(sin(k * 12.9898 + i * 41.3) * 43758.547); float h2 = frac(h * 91.7);
 float y = frac(UV.y * (1.3 + h) * Long + h * 17 - T * (2.3 + h2 * 1.1) * Fall); float w = abs(frac(x) - .5); float l = .10 + .16 * h2; c += smoothstep(.16, .0, w) * smoothstep(0, l, y) * smoothstep(l * 1.12, l, y) * step(.45, h2) * (.5 + .5 * h); }
float2 e = min(UV, 1 - UV); return Tint * c * Power * saturate(e.x * 8) * saturate(e.y * 5);""", 3, UV=uv0, T=t, Dense=m.num("Dense", 90), Long=m.num("Long", 1.2), Fall=m.num("Fall", 1), Tint=m.col("Tint", (.5, .72, .80)), Power=m.num("Power", .06)), P.MP_EMISSIVE_COLOR); made["Rainfall"] = m.done()

    # Towers: lit rooms behind dark glass.
    m = Mat("M_HomeFacade"); uv0 = m.e("TextureCoordinate"); E = m.tex("Rooms", tex("City_E"), uv0, "COLOR"); D = m.tex("Colour", tex("Concrete_D"), m.e("TextureCoordinate", u_tiling=6, v_tiling=12), "COLOR"); wp, t = m.e("WorldPosition"), m.e("Time")
    m.out(m.code("return lerp(D * float3(.16,.17,.17), float3(.006,.008,.010), A);", 3, D=(D, "RGB"), A=(E, "A")), P.MP_BASE_COLOR); m.out(m.code("return lerp(.62, .10, A);", 1, A=(E, "A")), P.MP_ROUGHNESS)
    m.out(m.code("float2 c = floor(UV * float2(16, 32)); float h = frac(sin(dot(c, float2(12.98, 78.23))) * 43758.5); return E * Power * (.6 + .8 * h) * step(.02, frac(h * 7 + T * .004));", 3, E=(E, "RGB"), UV=uv0, T=t, Power=m.num("Power", 20)), P.MP_EMISSIVE_COLOR); made["Facade"] = m.done()

    # Night sky behind the towers: the city's own light caught in low cloud, drifting slowly.
    m = Mat("M_HomeSky", blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, shading_model=SM.MSM_UNLIT, two_sided=True, use_translucency_vertex_fog=False)    # translucent only so the fog leaves it alone
    m.out(m.num("Opacity", 1), P.MP_OPACITY); uv0, t = m.e("TextureCoordinate"), m.e("Time")
    c1 = m.e("TextureCoordinate", u_tiling=1.3, v_tiling=.9); c2 = m.e("TextureCoordinate", u_tiling=3.1, v_tiling=2.3); d1 = m.code("return UV + float2(T * .0011, 0);", 2, UV=c1, T=t); d2 = m.code("return UV + float2(T * .0023, T * .0004);", 2, UV=c2, T=t)
    A, B = m.tex("CloudA", tex("Wear_M"), d1, "LINEAR_COLOR"), m.tex("CloudB", tex("Wear_M"), d2, "LINEAR_COLOR")
    m.out(m.code("float h = saturate(1 - UV.y); float c = saturate(A.b * .7 + B.b * .45 - .15); float low = exp(-h * 3.4); float3 col = lerp(float3(.012,.020,.028), float3(.10,.125,.130), low) + float3(.16,.085,.040) * exp(-h * 6.5); return col * lerp(.45, 1.5, c) * Power;", 3, UV=uv0, A=(A, "RGBA"), B=(B, "RGBA"), Power=m.num("Power", 6)), P.MP_EMISSIVE_COLOR); made["Sky"] = m.done()

    # Leaves: cut out of the sheet, light comes through them.
    m = Mat("M_HomeLeaf", blend_mode=unreal.BlendMode.BLEND_MASKED, shading_model=SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True); uv0 = m.e("TextureCoordinate"); D, N, M, A = m.tex("Colour", tex("Leaves_D"), uv0, "COLOR"), m.tex("Bump", tex("Leaves_N"), uv0, "NORMAL"), m.tex("Masks", tex("Leaves_M"), uv0, "MASKS"), m.tex("Cut", tex("LeavesCut_M"), uv0, "MASKS")
    m.out(m.code("return lerp(dot(D, float3(.3,.59,.11)), D, .82) * Dim;", 3, D=(D, "RGB"), Dim=m.num("Dim", .62)), P.MP_BASE_COLOR); m.out(m.code("return D * float3(.75,.95,.30) * .5;", 3, D=(D, "RGB")), P.MP_SUBSURFACE_COLOR)
    m.out(m.code("return saturate(M.g * .8 + .08);", 1, M=(M, "RGB")), P.MP_ROUGHNESS); m.out(N, P.MP_NORMAL, "RGB"); m.out(A, P.MP_OPACITY_MASK, "R"); made["Leaf"] = m.done()

    # ---- what each named slot looks like. Numbers are linear colour.
    S = lambda t=None, size=1.0, **k: dict(parent="Surface", tex=t, Tiles=1 / size, **k)
    F = lambda t, size, **k: dict(parent="Cloth", tex=t, Tiles=1 / size, Wear=0, **k)
    steel, bone = (.50, .50, .49), (.46, .43, .36)
    SLOTS = {
        "PlantLeaf": dict(parent="Leaf"), "PlantPot": S("Pot", 1.0, Tint=(.62, .56, .52), Recolor=.1, RMin=.55, RMax=.95, Wear=0, Dirt=.4, BumpAmount=1.0),
        "Concrete": S("Concrete", 2.16, Tint=(.80, .80, .76), Vary=0, Blotch=.35, Grime=.55, Dirt=0, Wear=.12, WearTint=(.30, .29, .27), WearRough=.9, RMin=.25, RMax=1.0, BumpAmount=1.25, WearTiles=.28),
        "FloorConcrete": S("Concrete", 2.16, Tint=(.42, .42, .41), Vary=0, Blotch=.6, Dirt=0, Wear=0, RMin=.05, RMax=.8, Smear=.5, WearTiles=.3),
        "Plaster": S("Plaster", 2.0, Tint=(.50, .47, .41), Recolor=.65, Lum=.42, Vary=0, Blotch=.22, Grime=.65, Dirt=0, Wear=.1, WearTint=(.30, .28, .25), WearRough=.9, RMin=.35, RMax=.95, BumpAmount=1.5, Smear=.12, WearTiles=.30),
        "Floor": S("Floor", 2.03, Tint=(.90, .84, .80), Recolor=.04, Lum=.16, Vary=0, Blotch=.45, Dirt=0, Wear=0, RMin=.12, RMax=.80, Smear=.30, Dust=.25, Scratch=.12, WearTint=(.16, .11, .07), WearRough=.6, WearTiles=.42, BumpAmount=1.3),
        "SkirtPaint": S("Plaster", 2.0, Tint=(.075, .080, .074), Recolor=1, Lum=.42, Contrast=.4, RMin=.25, RMax=.6, Wear=.55, WearTint=(.20, .15, .10), Grime=.8, DirtTint=(1.8, 1.6, 1.3), BumpAmount=.35),
        "SteelPaint": S("PaintedMetal", 1.0, Tint=(.13, .135, .12), Recolor=1, Lum=.06, Contrast=.45, RMin=.28, RMax=.75, Wear=.55, WearTint=(.26, .24, .21), WearMetal=.8, WearRough=.42, BumpAmount=.5, Scratch=.15),
        "DoorPaint": S("PaintedMetal", 1.0, Tint=(.048, .066, .052), Recolor=1, Lum=.06, Contrast=.9, RMin=.20, RMax=.80, Wear=.62, WearTint=(.30, .27, .23), WearMetal=.8, WearRough=.40, BumpAmount=.8, Scratch=.25, Grime=.5),
        "CabinetPaint": S("PaintedMetal", 1.0, Tint=(.040, .066, .054), Recolor=1, Lum=.06, Contrast=.8, RMin=.16, RMax=.75, Wear=.60, WearTint=(.36, .33, .29), WearMetal=.9, WearRough=.36, BumpAmount=.55, Smear=.30, Scratch=.22, Vary=.22),
        "ShadePaint": S("Plaster", .5, Tint=(.028, .045, .038), Recolor=1, Lum=.42, Contrast=.2, RMin=.15, RMax=.45, Wear=.5, WearTint=(.45, .36, .24), WearMetal=1, WearRough=.35, BumpAmount=.12, Smear=.25),
        "ShadeInside": S("Plaster", .5, Tint=(.78, .74, .64), Recolor=1, Lum=.42, Contrast=.15, RMin=.2, RMax=.5, Wear=0, BumpAmount=.12),
        "RadiatorPaint": S("Plaster", .35, Tint=(.40, .375, .31), Recolor=1, Lum=.42, Contrast=.5, RMin=.22, RMax=.6, Wear=.42, WearTint=(.16, .10, .06), WearMetal=.3, WearRough=.7, Dirt=1.1, BumpAmount=.7),
        "Enamel": S("Plaster", .7, Tint=(.36, .34, .275), Recolor=1, Lum=.42, Contrast=.12, RMin=.10, RMax=.26, Wear=.33, WearTint=(.10, .07, .05), WearRough=.7, BumpAmount=.10, Smear=.22, Dirt=.8, Vary=0),
        "FridgeLiner": S("Plaster", .5, Tint=(.56, .58, .56), Recolor=1, Lum=.42, Contrast=.1, RMin=.28, RMax=.45, Wear=0, BumpAmount=.08, Dirt=.5),
        "Plastic": S("Plaster", .2, Tint=(.50, .48, .42), Recolor=1, Lum=.42, Contrast=.1, RMin=.30, RMax=.5, Wear=.15, WearTint=(.6, .58, .5), BumpAmount=.15, Dirt=1.1),
        "RedPlastic": S("Plaster", .2, Tint=(.36, .035, .02), Recolor=1, Lum=.42, Contrast=.2, RMin=.35, RMax=.55, Wear=.4, WearTint=(.45, .15, .11), BumpAmount=.15),
        "BlackSteel": S("Plaster", .4, Tint=(.022, .022, .023), Recolor=1, Lum=.42, Contrast=.5, Metal=.35, RMin=.30, RMax=.62, Wear=.52, WearTint=(.24, .22, .19), WearMetal=1, WearRough=.38, BumpAmount=.45, Smear=.25, Scratch=.18),
        "CastIron": S("Concrete", .5, Tint=(.028, .027, .026), Recolor=1, Lum=.30, Contrast=.4, Metal=.6, RMin=.38, RMax=.7, Wear=.35, WearTint=(.12, .11, .10), WearMetal=1, WearRough=.35, BumpAmount=.5, Smear=.45),
        "Steel": S("Plaster", .3, Tint=steel, Recolor=1, Lum=.42, Contrast=.2, Metal=1, RMin=.24, RMax=.5, Wear=.3, WearTint=(.6, .6, .58), WearMetal=1, WearRough=.25, BumpAmount=.15, Smear=.35, Scratch=.2, Dirt=1.2),
        "Chrome": S("Plaster", .3, Tint=(.60, .60, .60), Recolor=1, Lum=.42, Contrast=.05, Metal=1, RMin=.05, RMax=.12, Wear=0, BumpAmount=.02, Smear=.25, Dust=.5, Dirt=1.0, WearTiles=3.0),
        "Stainless": S("Plaster", .6, Tint=(.50, .495, .48), Recolor=1, Lum=.42, Contrast=.1, Metal=1, RMin=.24, RMax=.34, Blotch=.06, Wear=.25, WearTint=(.60, .59, .57), WearMetal=1, WearRough=.22, BumpAmount=.06, Smear=.08, Scratch=.22, Dust=.06, Dirt=.5, WearTiles=1.9),
        "Copper": S("Plaster", .3, Tint=(.42, .24, .12), Recolor=1, Lum=.42, Contrast=.4, Metal=1, RMin=.25, RMax=.5, Wear=.3, WearTint=(.65, .42, .26), WearMetal=1, WearRough=.25, BumpAmount=.2, Smear=.4, Dirt=1.4),
        "Conduit": S("Plaster", .3, Tint=(.27, .27, .26), Recolor=1, Lum=.42, Contrast=.6, Metal=.85, RMin=.35, RMax=.7, Wear=0, BumpAmount=.3, Dust=.6),
        "OvenEnamel": S("Plaster", .4, Tint=(.02, .02, .021), Recolor=1, Lum=.42, RMin=.2, RMax=.5, Wear=0, BumpAmount=.2, Dirt=.5), "BlackGlass": S("Plaster", .6, Tint=(.006, .006, .007), Recolor=1, Lum=.42, Contrast=0, RMin=.04, RMax=.08, Wear=0, BumpAmount=0, Smear=.28, Scratch=.12, WearTint=(.05, .05, .05), WearRough=.3, Dust=.35, WearTiles=1.6),
        "Walnut": S("Walnut", 1.0, Tint=(.27, .19, .135), Recolor=.0, Lum=.40, Vary=.22, Blotch=.25, RMin=.12, RMax=.95, Wear=.40, WearTint=(.30, .19, .11), WearRough=.65, Smear=.30, Dust=.30, Scratch=.08, BumpAmount=1.2),
        "WoodOiled": S("Walnut", .55, Tint=(.62, .42, .27), Lum=.40, RMin=.2, RMax=1.0, Wear=.3, WearTint=(.42, .30, .19), WearRough=.8, Scratch=.6, Smear=.3, WearTiles=2.5),
        "PlyEdge": S("Walnut", .03, Tint=(.52, .40, .28), Lum=.40, RMin=.4, RMax=1.0, Wear=.2, WearTint=(.5, .4, .3), BumpAmount=.6),
        "TableWood": S("TableWood", .55, Tint=(1.55, 1.45, 1.35), Recolor=0, Lum=.06, Vary=0, Blotch=.5, RMin=.10, RMax=.75, Wear=.45, WearTint=(.21, .12, .065), WearRough=.6, Smear=.42, Scratch=.28, Dust=.2, BumpAmount=1.1, WearTiles=.9),
        "Rubber": S("Plaster", .1, Tint=(.016, .016, .016), Recolor=1, Lum=.42, RMin=.55, RMax=.9, Wear=0, BumpAmount=.4), "Dark": S(None, 1, Tint=(.004, .004, .004), RMin=.9, RMax=.9, Wear=0), "PageEdge": S("Walnut", .02, Tint=(.50, .45, .34), Recolor=.9, Lum=.40, Contrast=.35, RMin=.8, RMax=.9, Wear=0, BumpAmount=.5, Dirt=.5),
        "CeramicBone": S("Plaster", .4, Tint=(.56, .52, .43), Recolor=1, Lum=.42, Contrast=.3, RMin=.12, RMax=.28, Wear=.30, WearTint=(.22, .14, .08), WearRough=.7, BumpAmount=.25, Smear=.16, Dirt=.7), "CeramicDark": S("Plaster", .25, Tint=(.035, .055, .052), Recolor=1, Lum=.42, Contrast=1.4, RMin=.16, RMax=.40, Wear=.55, WearTint=(.26, .15, .07), WearRough=.45, BumpAmount=.5, Smear=.2),
        "Fracture": S("Concrete", .12, Tint=(.62, .58, .50), Recolor=1, Lum=.30, Contrast=.3, RMin=.7, RMax=1.0, Wear=0, BumpAmount=.4),
        "CityDark": S("Concrete", 8, Tint=(.02, .022, .024), Recolor=1, Lum=.3, Wear=0, RMin=.3, RMax=.6), "CityConcrete": S("Concrete", 6, Tint=(.09, .092, .09), Recolor=1, Lum=.3, Wear=0, RMin=.3, RMax=.7), "CityGround": S("Concrete", 20, Tint=(.012, .013, .015), Recolor=1, Lum=.3, Wear=0, RMin=.05, RMax=.3),
        "SofaWool": F("Wool", .27, Tint=(.125, .098, .072), Recolor=.85, Lum=.16, Blotch=.30, RMin=.6, RMax=1.0, Fuzz=(.030, .025, .020), BumpAmount=1.3, WearTiles=.7, Dirt=.55), "SofaPiping": F("Wool", .27, Tint=(.055, .042, .032), Recolor=1, Lum=.16, RMin=.7, RMax=1, Fuzz=(.015, .012, .01)),
        "Waffle": F("Waffle", .28, Tint=(.46, .235, .050), Recolor=.8, Lum=.40, RMin=.6, RMax=1.0, Fuzz=(.07, .038, .010), BumpAmount=1.6, Blotch=.2), "Scarf": F("Wool", .27, Tint=(.19, .050, .026), Recolor=1, Lum=.16, RMin=.7, RMax=1, Fuzz=(.05, .014, .008), BumpAmount=1.4),
        "LinenRust": F("Linen", .27, Tint=(.23, .085, .038), Recolor=1, Lum=.38, RMin=.6, RMax=1.0, Fuzz=(.035, .014, .007), BumpAmount=1.4), "Towel": F("Waffle", .20, Tint=(.50, .47, .40), Recolor=1, Lum=.40, RMin=.7, RMax=1, Fuzz=(.05, .05, .04), BumpAmount=1.5),
        "Rug": F("Rug", .33, Tint=(.40, .345, .255), Recolor=.85, Lum=.68, RMin=.8, RMax=1.0, Fuzz=(.05, .042, .03), BumpAmount=1.8, Blotch=.55, WearTiles=.45), "RugFringe": F("Linen", .05, Tint=(.36, .30, .22), Recolor=1, Lum=.38, RMin=.8, RMax=1, Fuzz=(.03, .025, .02)),
        "Curtain": dict(parent="Sheer", tex="Linen", Tiles=1 / .27, Tint=(.20, .195, .165), Recolor=1, Lum=.38, RMin=.7, RMax=1.0, Wear=0, BumpAmount=1.2, Through=.55, Blotch=.2, Dirt=.3), "LampLinen": dict(parent="Sheer", tex="Linen", Tiles=1 / .2, Tint=(.52, .44, .32), Recolor=1, Lum=.38, RMin=.7, RMax=1, Wear=0, BumpAmount=1.0, Through=.6, GlowTint=(1, .50, .20), GlowPower=5.5, Glow=1),
        "Tile": dict(parent="Tile"), "BookSpine": dict(parent="Book", Spine=1), "BookCover": dict(parent="Book", Spine=0),
        "PrintPoster": dict(parent="Print", U0=-.2525, V0=-.3525, US=.505, VS=.705, RX=10, RY=1034, RW=700, RH=1000, Dim=.75, Rough=.7), "PrintPage": dict(parent="Print", RX=1385, RY=1350, RW=345, RH=440, Dim=.72, Rough=.85), "Print31": dict(parent="Print", U0=-.05, V0=-.05, US=.1, VS=.1, RX=1380, RY=1040, RW=300, RH=300, Dim=.7, Rough=.5),
        "PrintMalt": dict(parent="Print", US=.1062, VS=.065, Wrap=1, RX=730, RY=1040, RW=620, RH=300, Rough=.55), "PrintSalt": dict(parent="Print", US=.1367, VS=.036, Wrap=1, RX=730, RY=1360, RW=620, RH=300, Rough=.3), "PrintCoffee": dict(parent="Print", US=.1477, VS=.122, Wrap=1, RX=730, RY=1680, RW=620, RH=300, Rough=.4),
        "Glass": dict(parent="Glass", Tint=(.09, .11, .105), Body=.15, Rim=.9, Smear=.12), "ShelfGlass": dict(parent="Glass", Tint=(.10, .16, .15), Body=.12), "PictureGlass": dict(parent="Glass", Body=.03, Rim=.35, Smear=.06), "OvenGlass": dict(parent="Glass", Tint=(.008, .008, .008), Body=.62, Rim=.3), "BottleGlass": S("Plaster", .3, Tint=(.030, .0115, .0028), Recolor=1, Lum=.42, Contrast=.1, RMin=.05, RMax=.10, Wear=.1, WearTint=(.10, .05, .02), BumpAmount=.05, Smear=.10, Specular=.75, Dust=.15), "AmberGlass": S("Plaster", .3, Tint=(.075, .024, .004), Recolor=1, Lum=.42, Contrast=.1, RMin=.06, RMax=.12, Wear=0, BumpAmount=.05, Smear=.12, Specular=.7),
        "WindowGlass": dict(parent="RainGlass"), "Water": dict(parent="Water", Pool=0), "WaterPool": dict(parent="Water", Pool=1), "Facade": dict(parent="Facade"), "Screen": dict(parent="Screen"),
        "Bulb": dict(parent="Glow", Tint=(.5, .42, .3), GlowTint=(1, .52, .20), GlowPower=110, Rough=.15), "Strip": dict(parent="Glow", Tint=(.5, .5, .48), GlowTint=(1, .74, .48), GlowPower=38), "FridgeBulb": dict(parent="Glow", Tint=(.5, .5, .5), GlowTint=(.80, .95, 1), GlowPower=26, Glow=0), "Tube": dict(parent="Glow", Tint=(.6, .6, .6), GlowTint=(.82, 1, .92), GlowPower=40),
        "Coil": dict(parent="Glow", Tint=(.025, .023, .022), GlowTint=(1, .13, .018), GlowPower=14, Glow=0, Metal=.6, Rough=.5), "Led": dict(parent="Glow", GlowTint=(.25, 1, .5), GlowPower=2.2), "Beacon": dict(parent="Glow", GlowTint=(1, .05, .02), GlowPower=260, Blink=1), "SignTeal": dict(parent="Glow", GlowTint=(.10, .80, .78), GlowPower=70), "SignRust": dict(parent="Glow", GlowTint=(1, .26, .06), GlowPower=80), "TrainLight": dict(parent="Glow", GlowTint=(1, .72, .40), GlowPower=30),
    }
    for slot, k in SLOTS.items():
        k = dict(k); path = f"{DEST}/Materials/MI_{slot}"; parent = made[k.pop("parent")]; t = k.pop("tex", None)
        mi = lib.load_asset(path) if lib.does_asset_exist(path) else assets.create_asset("MI_" + slot, DEST + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.clear_all_material_instance_parameters(mi); mel.set_material_instance_parent(mi, parent)
        if t: [mel.set_material_instance_texture_parameter_value(mi, p, tex(f"{t}_{s}")) for p, s in (("Colour", "D"), ("Bump", "N"), ("Masks", "M"))]
        for p, v in k.items():
            if isinstance(v, tuple): mel.set_material_instance_vector_parameter_value(mi, p, unreal.LinearColor(*v, 1))
            else: mel.set_material_instance_scalar_parameter_value(mi, p, float(v))
        mel.update_material_instance(mi); lib.save_loaded_asset(mi)
    log.append(f"{len(SLOTS)} materials")
    return SLOTS


def meshes(names):
    bad = []
    for n in names:
        ui = unreal.FbxImportUI(); ui.import_mesh, ui.import_materials, ui.import_textures, ui.import_as_skeletal = True, False, False, False
        d = ui.static_mesh_import_data; d.combine_meshes, d.auto_generate_collision, d.one_convex_hull_per_ucx = True, True, True
        d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
        own = b"UCX_" in open(SRC + n + ".fbx", "rb").read()        # collision shapes made in Blender
        # The flag has to be right BEFORE the import: the physics data is built during it, and a mesh still marked
        # "complex as simple" gets no hulls built. Changing the flag afterwards does not rebuild them.
        old = lib.load_asset(f"{DEST}/Meshes/{n}") if lib.does_asset_exist(f"{DEST}/Meshes/{n}") else None
        if old and own: old.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        run_task(SRC + n + ".fbx", DEST + "/Meshes", ui); mesh = lib.load_asset(f"{DEST}/Meshes/{n}")
        if not mesh: bad.append(n); continue
        for i, s in enumerate(mesh.static_materials):
            mi = lib.load_asset(f"{DEST}/Materials/MI_{s.material_slot_name}")
            if mi: mesh.set_material(i, mi)
            else: bad.append(f"{n}:{s.material_slot_name}")
        sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        body = mesh.get_editor_property("body_setup")
        if own and sub.get_convex_collision_count(mesh) == 0: bad.append(n + ": lost its collision")
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        if not own: sub.remove_collisions(mesh); body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); n += "*"
        lib.save_loaded_asset(mesh); done.append(n)
    log.append(f"{len(done)} meshes; problems: {bad}")


def sounds():
    """Saved/HomeSounds, made by Art/Home/make_sounds.py. Names without a number at the end are loops."""
    src = ROOT + "Saved/HomeSounds/"
    for f in sorted(os.listdir(src)):
        n = f[:-4]; run_task(src + f, DEST + "/Sounds"); w = lib.load_asset(f"{DEST}/Sounds/{n}")
        w.set_editor_property("looping", not n[-1].isdigit()); lib.save_loaded_asset(w)
    log.append(f"{len(os.listdir(src))} sounds")


done = []
# Nothing may be drawing these assets while they change: rebuilding a material the open level uses can crash the engine.
unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
if not ONLY: textures()
if not ONLY or "materials" in ONLY: materials()
if not ONLY or "sounds" in ONLY: sounds()
if ONLY == ["textures"]: textures()
names = [f[:-4] for f in sorted(os.listdir(SRC)) if f.endswith(".fbx")]
if ONLY and "meshes" not in ONLY: names = [n for n in names if n in ONLY or any(n.startswith(("SM_" + o, o)) and o != "materials" for o in ONLY)]
if names: meshes(names)
" | ".join(log)
