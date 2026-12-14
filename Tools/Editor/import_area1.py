# Imports the first area (Saved/Area1Fbx, Art/Area1) into /Game/Area1. Run through Tools/import-area1.sh [textures|materials|meshes|names...]
# Slots the area borrows keep their look from /Game/After and /Game/Home. What stands in the rain gets its wet look: MI_Wet_<slot>,
# the same settings on M_Area1Wet, put on by the map builder.
import unreal, json, os, re, fnmatch, hashlib
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); WANT = list(globals().get("ONLY") or []); ONLY = []
home, sets = (open(f"{ROOT}Tools/Editor/{n}.py").read() for n in ("import_home", "import_set"))
borrow = "next((lib.load_asset(f'{d}/Materials/MI_{s.material_slot_name}') for d in (DEST, '/Game/After', '/Game/Home') if lib.does_asset_exist(f'{d}/Materials/MI_{s.material_slot_name}')), None)"
a = home.index("mi = lib.load_asset(f\"{'/Game/Screens'"); b = home.index(")", home.index("material_slot_name}\")", a)) + 1
home = home[:a] + "mi = " + borrow + home[b:]
exec(compile(home[:home.index("\ndone = []")], "import_home", "exec"))
HOME, DEST, SRC, TEX, KIT = "/Game/Home", "/Game/Area1", f"{ROOT}Saved/Area1Fbx/", f"{ROOT}Art/Area1/Textures/", "Area1"; done = []
tex = lambda n: lib.load_asset(f"{HOME}/Textures/T_{n}")
sets = sets.replace("for d in (DEST, HOME):", "for d in (DEST, '/Game/After', HOME):")           # textures too may come from the opening
assert "'/Game/After', HOME" in sets
exec(compile(sets[sets.index("def set_textures"):sets.index("def set_materials")] + sets[sets.index("CLEAR = ("):sets.index("names = [f")], "import_set", "exec"))
unreal.EditorLoadingAndSavingUtils.new_blank_map(False)

# How wet a spot is. Pool: water that stands, where the ground was painted low (vertex colour G) or the wear map says so. Film: the skin of water on everything else.
WET = """
float up = saturate(NW.z), low = smoothstep(Deep, Deep + .22, VC.g * .9 + (Big.b - .5) * .55 + (W.b - .5) * .22);
float pool = low * smoothstep(.93, .985, up) * Pools;
float run = saturate((Run.b * 1.3 + Run.a * .5 - .62) * 3) * (1 - up);
float film = saturate(Wet * (.45 + .55 * up + run * .6 - W.a * .25));
return float3(pool, film, run);"""
# Rings where drops land: three sheets of cells, each cell with its own moment.
RINGS = """
float2 s = 0; float2 p = WP.xy / 100;
for (int i = 0; i < 3; i++) {
  float2 q = p * (3.1 + i * 1.7) + i * 7.31, c = floor(q), f = frac(q) - .5;
  float h = frac(sin(dot(c, float2(127.1, 311.7))) * 43758.5), h2 = frac(h * 91.7);
  f -= (float2(h, h2) - .5) * .45;
  float t = frac(T * (.55 + h2 * .5) + h), r = length(f), k = (r - t * .42) * 42;
  s += f / max(r, .01) * sin(k) * exp(-k * k * .07) * (1 - t) * (1 - t) * step(h2, Rain);
}
return s * Size;"""


def wet_master():
    """M_Home with rain on it: porous things go dark, everything gets a skin of water, low ground holds pools that ring with drops."""
    m = Mat("M_Area1Wet"); uv0 = m.e("TextureCoordinate", x=-1500); n = m.num
    def scaled(p, v): q = m.num(p, v); u = m.e("Multiply", x=-1200); mel.connect_material_expressions(uv0, "", u, "A"); mel.connect_material_expressions(q, "", u, "B"); return u
    uv, uvw = scaled("Tiles", 1.0), scaled("WearTiles", .85); white, flat = lib.load_asset(DEFAULT["D"]), lib.load_asset(DEFAULT["N"]); wear_map = tex("Wear_M"); wp, vc, nw, t = m.e("WorldPosition"), m.e("VertexColor"), m.e("VertexNormalWS"), m.e("Time")
    D, N, M, W = m.tex("Colour", white, uv, "COLOR"), m.tex("Bump", flat, uv, "NORMAL"), m.tex("Masks", tex("Plaster_M"), uv, "MASKS"), m.tex("WearMap", wear_map, uvw, "LINEAR_COLOR")
    big = m.tex("PoolMap", wear_map, m.code("return WP.xy / 900;", 2, WP=wp), "LINEAR_COLOR"); run = m.tex("RunMap", wear_map, m.code("return float2((WP.x + WP.y) / 130, WP.z / 1900);", 2, WP=wp), "LINEAR_COLOR")
    wear, scr, dirt, dust, grime = n("Wear", .35), n("Scratch", 0), n("Dirt", .5), n("Dust", .15), n("Grime", 0)
    wet = m.code(WET, 3, NW=nw, VC=(vc, ""), W=(W, "RGBA"), Big=(big, "RGBA"), Run=(run, "RGBA"), Wet=n("Wet", 1), Pools=n("Pools", 0), Deep=n("PoolDeep", .62))
    base = m.code(COLOUR.replace("return lerp(c, WearTint, w);", "c = lerp(c, WearTint, w); float l2 = dot(c, float3(.3,.59,.11)); float3 k = lerp(c, lerp(l2.xxx, c, 1.25) * Soak, S.y); return lerp(k, k * float3(.42,.43,.42), S.x);"), 3, D=(D, "RGB"), W=(W, "RGBA"), VC=(vc, ""), WP=wp, S=wet, Soak=n("Soak", .62), Tint=m.col("Tint", (1, 1, 1)), Lum=n("Lum", .5), Contrast=n("Contrast", 1), Recolor=n("Recolor", 0), Vary=n("Vary", .1), Blotch=n("Blotch", .25), Dirt=dirt, Grime=grime, Dust=dust, DirtTint=m.col("DirtTint", (.42, .36, .28)), Wear=wear, Scratch=scr, WearTint=m.col("WearTint", (.4, .4, .4)))
    rough = m.code(ROUGH.replace("return clamp(r, .035, 1);", "r = lerp(r, r * Gloss + .07, S.y); return clamp(lerp(r, .035, S.x), .035, 1);"), 1, R=(M, "G"), W=(W, "RGBA"), VC=(vc, ""), WP=wp, S=wet, Gloss=n("Gloss", .40), RMin=n("RMin", 0), RMax=n("RMax", 1), Smear=n("Smear", .2), Dirt=dirt, Grime=grime, Dust=dust, Wear=wear, Scratch=scr, WearRough=n("WearRough", .4))
    rings = m.code(RINGS, 2, WP=wp, T=t, Rain=n("Rain", .55), Size=n("RingSize", .20))
    bump = m.code("float3 a = float3(N.xy * Amount * lerp(1, .72, S.y), max(N.z, .01)); return normalize(lerp(a, float3(Rings, 1), S.x));", 3, N=(N, "RGB"), Amount=n("BumpAmount", 1), S=wet, Rings=rings)
    m.out(base, P.MP_BASE_COLOR); m.out(rough, P.MP_ROUGHNESS); m.out(bump, P.MP_NORMAL); m.out(M, P.MP_AMBIENT_OCCLUSION, "R")
    m.out(m.code(METAL.replace("return lerp(Metal * (1 - d * .6), WearMetal, w);", "return lerp(Metal * (1 - d * .6), WearMetal, w) * (1 - S.x);"), 1, S=wet, W=(W, "RGBA"), VC=(vc, ""), Metal=n("Metal", 0), WearMetal=n("WearMetal", 0), Dirt=dirt, Wear=wear, Scratch=scr), P.MP_METALLIC); m.out(n("Specular", .5), P.MP_SPECULAR)
    for u in (unreal.MaterialUsage.MATUSAGE_NANITE, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES): mel.set_material_usage(m.m, u)
    return m.done()


# What the rain does to a slot: Pools (water stands on it), Soak (how dark it goes), Gloss (how much of its roughness is left), Wet.
RAIN = {"StreetAsphalt": dict(Pools=1, Soak=.50, Gloss=.20, PoolDeep=.70), "StreetMark": dict(Pools=1, Soak=.72, Gloss=.25), "StreetMud": dict(Pools=1, Soak=.5, Gloss=.45, PoolDeep=.8), "StreetPaving": dict(Pools=1, Soak=.55, Gloss=.24, PoolDeep=.74), "StreetKerb": dict(Soak=.6, Gloss=.3),
        "Area1ConcreteCobble": dict(Pools=1, Soak=.5, Gloss=.32, PoolDeep=.80), "Area1ConcreteDock": dict(Pools=1, Soak=.5, Gloss=.4, PoolDeep=.80), "StreetWood": dict(Soak=.55, Gloss=.5), "Area1ConcreteMossy": dict(Soak=.6, Gloss=.5), "StreetRoom": dict(Wet=0), "StreetBreak": dict(Wet=.7, Gloss=.6)}


def area_materials():
    master = lambda n: lib.load_asset(f"{HOME}/Materials/M_Home{n if n != 'Surface' else ''}"); L = json.load(open(f"{ROOT}Art/Area1/materials.json"))
    mel.set_material_usage(master("Glow"), unreal.MaterialUsage.MATUSAGE_NANITE)
    for slot, k in L.items():
        if not k.get("reuse"): instance(slot, master(k.get("parent") or "Surface"), k.get("set"), **k.get("params", {}))
    for i, (dense, long, fall, power) in enumerate(((300, 1.9, 2.0, .30), (360, 3.4, 2.0, .20), (420, 7.0, 1.8, .16))): instance(f"Drizzle{i}", master("Rainfall"), Dense=dense, Long=long, Fall=fall, Power=power, Tint=(.55, .70, .80))
    wet, n, made = wet_master(), 0, set()
    for d in (DEST, "/Game/After", HOME):
        for p in lib.list_assets(d + "/Materials", False):
            name = p.rsplit(".", 1)[-1]; slot = name[3:]
            if not name.startswith("MI_") or slot.startswith("Wet_") or slot in made: continue
            src = lib.load_asset(p); top = src
            while isinstance(top, unreal.MaterialInstance): top = top.get_editor_property("parent")
            if not top or top.get_name() != "M_Home": continue
            made.add(slot)
            if d == HOME and slot not in USED: continue
            mi = instance("Wet_" + slot, wet); n += 1
            for q in mel.get_scalar_parameter_names(top): mel.set_material_instance_scalar_parameter_value(mi, q, mel.get_material_instance_scalar_parameter_value(src, q))
            for q in mel.get_vector_parameter_names(top): mel.set_material_instance_vector_parameter_value(mi, q, mel.get_material_instance_vector_parameter_value(src, q))
            for q in mel.get_texture_parameter_names(top): mel.set_material_instance_texture_parameter_value(mi, q, mel.get_material_instance_texture_parameter_value(src, q))
            metal = mel.get_material_instance_scalar_parameter_value(src, "Metal") > .5 or "Metal" in slot or "Car" in slot or "Paint" in slot
            for q, v in dict(dict(Soak=.92, Gloss=.5) if metal else {}, **RAIN.get(slot, {})).items(): mel.set_material_instance_scalar_parameter_value(mi, q, float(v))
            for q, f in (("Dust", .15),): mel.set_material_instance_scalar_parameter_value(mi, q, f * mel.get_material_instance_scalar_parameter_value(src, q))           # the rain has washed the dust off
            if "Car" in slot: c = mel.get_material_instance_vector_parameter_value(src, "DirtTint"); mel.set_material_instance_vector_parameter_value(mi, "DirtTint", unreal.LinearColor(c.r * .30, c.g * .30, c.b * .30, 1))
            mel.update_material_instance(mi); lib.save_loaded_asset(mi)
    log.append(f"{len(L)} materials, {n} wet ones")


USED = set()
for f in os.listdir(f"{ROOT}Art/Area1"):
    if f.endswith(".py"): USED |= set(re.findall(r'"([A-Z]\w+)"', open(f"{ROOT}Art/Area1/{f}").read()))
USED |= set(json.load(open(f"{ROOT}Art/Street/materials.json"))) | set(json.load(open(f"{ROOT}Art/Hide/materials.json")))
names = [f[:-4] for f in sorted(os.listdir(SRC)) if f.endswith(".fbx") and f != "SM_Area1Test.fbx"]
# "changed": only the models that differ from what was brought in last time. Dates say nothing after a git pull.
SEEN = f"{ROOT}Saved/Area1Fbx/imported.json"; seen = json.load(open(SEEN)) if os.path.exists(SEEN) else {}
stamp = lambda n: hashlib.md5(open(f"{SRC}{n}.fbx", "rb").read()).hexdigest()
if "changed" in WANT: names = [n for n in names if seen.get(n) != stamp(n)]
elif WANT and "meshes" not in WANT:
    asked = [p if p.startswith("SM_") else "SM_Area1" + p for p in WANT if p not in ("textures", "materials")]; lost = [p for p in asked if not fnmatch.filter(names, p)]
    if lost: raise RuntimeError(f"no such model in Saved/Area1Fbx: {lost}")
    names = [n for n in names if any(fnmatch.fnmatch(n, p) for p in asked)]
if not WANT or "textures" in WANT: set_textures()
if not WANT or "materials" in WANT: area_materials()
def solid(names):
    """An import keeps what a model had before, so film geometry is switched off first. See-through glass can't be drawn that way and would turn grey."""
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for n in names:
        m = lib.load_asset(f"{DEST}/Meshes/{n}"); n_set = m and m.get_editor_property("nanite_settings")
        if m and n_set.get_editor_property("enabled"): n_set.set_editor_property("enabled", False); sub.set_nanite_settings(m, n_set, True); lib.save_loaded_asset(m)
    nanite(names)

if names:
    meshes(names); solid(names); seen.update({n: stamp(n) for n in names}); json.dump(seen, open(SEEN, "w")); empty = [n for n in names if not (m := lib.load_asset(f"{DEST}/Meshes/{n}")) or not m.get_num_triangles(0)]
    log.append(f"EMPTY, nothing to draw: {empty}" if empty else "none empty")
" | ".join(log)
